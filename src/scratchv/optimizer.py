"""在生成目标代码之前改写 IR。"""

from .ir import IRInstruction, IRProgram


def fold_constants(program: IRProgram) -> IRProgram:
    """把两个操作数都已知的整数加法或乘法改写成常量指令。"""

    constants: dict[str, int] = {}
    optimized: list[IRInstruction] = []

    for instruction in program.instructions:
        if instruction.operation == "const":
            literal, = instruction.operands
            constants[instruction.result] = int(literal)
        elif instruction.operation in {"add", "mul"}:
            left, right = instruction.operands
            if left in constants and right in constants:
                left_value = constants[left]
                right_value = constants[right]
                if instruction.operation == "add":
                    value = left_value + right_value
                else:
                    value = left_value * right_value

                # 保留结果名并记录它的值，后续运算既能引用它，也能继续折叠。
                constants[instruction.result] = value
                instruction = IRInstruction(instruction.result, "const", (str(value),))

        optimized.append(instruction)

    return IRProgram(tuple(optimized), program.target, program.result)


def eliminate_common_subexpressions(program: IRProgram) -> IRProgram:
    """从前往后扫描 IR，让重复的纯计算复用第一次计算的结果。"""

    # 表达式 -> 已保留的结果名，例如 ("add", ("%0", "%1")) 对应 "%2"。
    expressions: dict[tuple[str, tuple[str, ...]], str] = {}
    # 被删掉的结果名 -> 应当引用的结果名，例如 "%3" 对应 "%2"。
    replacements: dict[str, str] = {}
    kept: list[IRInstruction] = []

    for instruction in program.instructions:
        # 先改输入，再判断运算是否重复。这样上游加法合并后，下游乘法也能合并。
        operands = tuple(replacements.get(name, name) for name in instruction.operands)
        operation = instruction.operation
        if operation in {"const", "add", "mul", "matmul"}:
            # 操作数的顺序有意义，例如 x @ W 和 W @ x 是不同的矩阵乘法。
            key = (operation, operands)
            if key in expressions:
                replacements[instruction.result] = expressions[key]
                continue
            expressions[key] = instruction.result

        kept.append(IRInstruction(instruction.result, operation, operands))

    # 如果最终输出本身是被合并的节点，也要把它指向保留下来的结果。
    result = replacements.get(program.result, program.result)
    return IRProgram(tuple(kept), program.target, result)


def eliminate_dead_code(program: IRProgram) -> IRProgram:
    """从最终结果反向追踪依赖，删去用不到且没有副作用的指令。"""

    needed = {program.result}
    kept: list[IRInstruction] = []
    # 只允许删除已知的纯操作。未来新增的操作可能写内存或产生输出。
    pure_operations = {"input", "const", "add", "mul", "matmul"}

    for instruction in reversed(program.instructions):
        if instruction.result not in needed and instruction.operation in pure_operations:
            continue

        kept.append(instruction)
        # 只有保留下来的指令才需要它依赖的临时值。
        needed.update(instruction.dependencies())

    # 扫描时从后往前收集，返回时恢复原来的定义顺序。
    kept.reverse()
    return IRProgram(tuple(kept), program.target, program.result)

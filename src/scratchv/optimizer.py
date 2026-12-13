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
        # 只有保留下来的指令才需要它的输入。变量名 a 和字面量 6 都没有 % 前缀。
        for operand in instruction.operands:
            if operand.startswith("%"):
                needed.add(operand)

    # 扫描时从后往前收集，返回时恢复原来的定义顺序。
    kept.reverse()
    return IRProgram(tuple(kept), program.target, program.result)

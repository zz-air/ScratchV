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

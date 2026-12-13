"""定义线性中间表示（IR），并将语法树转换成 IR 指令。"""

from dataclasses import dataclass

from .parser import Assignment, Expression, Integer, Name


@dataclass(frozen=True)
class IRInstruction:
    """一条 IR 指令，记录生成的临时值、操作名和操作数。"""

    result: str
    operation: str
    operands: tuple[str, ...]

    def dependencies(self) -> set[str]:
        """找出这条指令依赖的临时值。a + a 读取两次 a，但只等一个结果。"""

        return {name for name in self.operands if name.startswith("%")}


@dataclass(frozen=True)
class IRProgram:
    """按执行顺序保存指令，以及赋值目标和最终结果所在的临时值。"""

    instructions: tuple[IRInstruction, ...]
    target: str
    result: str


def lower_to_ir(assignment: Assignment) -> IRProgram:
    """把一棵赋值语法树拆成线性指令，保证使用临时值之前已经生成它。"""

    instructions: list[IRInstruction] = []
    inputs: dict[str, str] = {}

    def emit(operation: str, *operands: str) -> str:
        """追加一条指令，返回给这条指令的结果分配的临时名。"""

        result = f"%{len(instructions)}"
        instructions.append(IRInstruction(result, operation, operands))
        return result

    def lower_expression(expression: Expression) -> str:
        """翻译一个表达式，返回保存它的值的临时名。"""

        if isinstance(expression, Name):
            # 同一个输入名只声明一次，例如 a + a 会两次引用同一个临时值。
            if expression.value not in inputs:
                inputs[expression.value] = emit("input", expression.value)
            return inputs[expression.value]
        if isinstance(expression, Integer):
            return emit("const", expression.value)

        # 先生成左右子树的指令，再生成使用它们结果的运算指令。
        left = lower_expression(expression.left)
        right = lower_expression(expression.right)
        operation = {"+": "add", "*": "mul", "@": "matmul"}[expression.operator]
        return emit(operation, left, right)

    result = lower_expression(assignment.expression)
    return IRProgram(tuple(instructions), assignment.target, result)


def format_instruction(
    instruction: IRInstruction, shapes: dict[str, tuple[int, ...]] | None = None
) -> str:
    """把单条指令转成文本，供线性 IR 和计算图共用。"""

    operands = ", ".join(instruction.operands)
    line = f"{instruction.result} = {instruction.operation} {operands}"
    if shapes is not None:
        line += f"  # shape={shapes[instruction.result]}"
    return line


def format_ir(program: IRProgram, shapes: dict[str, tuple[int, ...]] | None = None) -> str:
    """逐行打印 IR。提供形状表时，在每条指令后标出结果的形状。"""

    lines = [format_instruction(instruction, shapes) for instruction in program.instructions]
    lines.append(f"{program.target} = {program.result}")
    return "\n".join(lines)

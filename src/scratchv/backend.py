"""为当前支持的简单加法生成 RISC-V 汇编。"""

from .parser import BinaryExpression, Name, Parser


def compile_operation(operation: str) -> str:
    if operation != "add":
        raise ValueError(f"Unsupported operation: {operation}")

    return "add a0, a0, a1\nret"


def compile_assignment(tokens: list[tuple[str, str]]) -> str:
    expression = Parser(tokens).parse_assignment().expression
    # 当前后端只会为两个变量相加生成汇编，先检查树是否符合这个形状。
    if (
        not isinstance(expression, BinaryExpression)
        or expression.operator != "+"
        or not isinstance(expression.left, Name)
        or not isinstance(expression.right, Name)
    ):
        raise ValueError("Assembly generation currently supports only: result = left + right")

    if expression.left.value == expression.right.value:
        raise ValueError("Use two distinct input names for now")

    return compile_operation("add")

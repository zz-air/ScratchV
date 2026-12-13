"""定义抽象语法树节点，并把 Token 解析成语法树。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Name:
    """变量名节点，例如 Name("a")。"""

    value: str


@dataclass(frozen=True)
class Integer:
    """整数字面量节点，value 保留源码文本，例如 "12"。"""

    value: str


@dataclass(frozen=True)
class BinaryExpression:
    """有两个操作数的运算节点，left 和 right 可以是更小的表达式。"""

    operator: str
    left: Expression
    right: Expression


Expression = Name | Integer | BinaryExpression


@dataclass(frozen=True)
class Assignment:
    """一条赋值语句，记录等号左侧的目标名和右侧的表达式树。"""

    target: str
    expression: Expression


class Parser:
    """按赋值、加法、乘法和基本表达式这几层规则，把 Token 组装成 AST。"""

    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        """保存 Token 列表，把读取位置放在第一个 Token 上。"""

        self.tokens = tokens
        self.position = 0

    def peek(self) -> tuple[str, str]:
        """查看当前 Token 的类型和原文，保持位置不动。读完时返回 EOF。"""

        if self.position == len(self.tokens):
            return "EOF", ""
        return self.tokens[self.position]

    def consume(self, expected_kind: str) -> str:
        """检查当前 Token 的类型。匹配时前进一格并返回原文，否则报错。"""

        kind, value = self.peek()
        if kind != expected_kind:
            found = "end of input" if kind == "EOF" else repr(value)
            raise ValueError(f"Expected {expected_kind}, found {found}")
        self.position += 1
        return value

    def parse_assignment(self) -> Assignment:
        """读取完整的“名字 = 表达式”，检查有无多余 Token，再返回赋值节点。"""

        target = self.consume("IDENTIFIER")
        self.consume("EQUALS")
        expression = self.parse_sum()
        kind, value = self.peek()
        if kind != "EOF":
            raise ValueError(f"Unexpected token {value!r} after the expression")
        return Assignment(target, expression)

    def parse_sum(self) -> Expression:
        """读取一个或多个由 + 连接的项，返回从左到右组成的表达式树。"""

        # 加号两边各读完一项乘法，让乘法先形成子树。
        left = self.parse_product()
        while self.peek()[0] == "PLUS":
            operator = self.consume("PLUS")
            right = self.parse_product()
            left = BinaryExpression(operator, left, right)
        return left

    def parse_product(self) -> Expression:
        """按从左到右的顺序解析同一优先级的 * 和 @。"""

        left = self.parse_atom()
        while self.peek()[0] in {"STAR", "MATMUL"}:
            operator = self.consume(self.peek()[0])
            right = self.parse_atom()
            left = BinaryExpression(operator, left, right)
        return left

    def parse_atom(self) -> Expression:
        """读取一个名字、整数或括号表达式，返回对应的节点。"""

        kind, value = self.peek()
        if kind == "IDENTIFIER":
            return Name(self.consume("IDENTIFIER"))
        if kind == "INTEGER":
            return Integer(self.consume("INTEGER"))
        if kind == "LPAREN":
            # 括号里可以是一整段表达式，读完后把它作为外层的一项。
            self.consume("LPAREN")
            expression = self.parse_sum()
            self.consume("RPAREN")
            return expression

        found = "end of input" if kind == "EOF" else repr(value)
        raise ValueError(f"Expected a name, integer, or '(', found {found}")


def format_expression(expression: Expression) -> str:
    if isinstance(expression, BinaryExpression):
        left = format_expression(expression.left)
        right = format_expression(expression.right)
        return f"({expression.operator} {left} {right})"
    return expression.value

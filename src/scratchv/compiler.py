from __future__ import annotations

import argparse
from dataclasses import dataclass


def tokenize(source: str) -> list[tuple[str, str]]:
    tokens = []
    symbols = {"=": "EQUALS", "+": "PLUS", "*": "STAR", "(": "LPAREN", ")": "RPAREN"}
    position = 0

    while position < len(source):
        char = source[position]
        start = position
        position += 1

        if char.isspace():
            continue

        if char.isalpha() or char == "_":
            # 连续读完名字里的字符，让 price2 成为一个 Token。
            while position < len(source) and (
                source[position].isalnum() or source[position] == "_"
            ):
                position += 1
            tokens.append(("IDENTIFIER", source[start:position]))
        elif char.isdecimal():
            while position < len(source) and source[position].isdecimal():
                position += 1
            tokens.append(("INTEGER", source[start:position]))
        elif char in symbols:
            tokens.append((symbols[char], char))
        else:
            raise ValueError(f"Unexpected character {char!r} at position {start + 1}")

    return tokens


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
        """读取一个或多个由 * 连接的基本表达式，返回组成的表达式树。"""

        left = self.parse_atom()
        while self.peek()[0] == "STAR":
            operator = self.consume("STAR")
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse arithmetic and compile a simple RISC-V addition.")
    parser.add_argument("source", nargs="?", default="c = a + b")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--tokens", action="store_true", help="show the tokens")
    output.add_argument("--ast", action="store_true", help="show the syntax tree")
    args = parser.parse_args()

    try:
        tokens = tokenize(args.source)
        if args.tokens:
            for kind, value in tokens:
                print(f"{kind:<10} {value}")
        elif args.ast:
            assignment = Parser(tokens).parse_assignment()
            print(f"(= {assignment.target} {format_expression(assignment.expression)})")
        else:
            print(compile_assignment(tokens))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

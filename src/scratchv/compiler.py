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
    value: str


@dataclass(frozen=True)
class Integer:
    value: str


@dataclass(frozen=True)
class BinaryExpression:
    operator: str
    left: Expression
    right: Expression


Expression = Name | Integer | BinaryExpression


@dataclass(frozen=True)
class Assignment:
    target: str
    expression: Expression


class Parser:
    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self.tokens = tokens
        self.position = 0

    def peek(self) -> tuple[str, str]:
        if self.position == len(self.tokens):
            return "EOF", ""
        return self.tokens[self.position]

    def consume(self, expected_kind: str) -> str:
        kind, value = self.peek()
        if kind != expected_kind:
            found = "end of input" if kind == "EOF" else repr(value)
            raise ValueError(f"Expected {expected_kind}, found {found}")
        self.position += 1
        return value

    def parse_assignment(self) -> Assignment:
        target = self.consume("IDENTIFIER")
        self.consume("EQUALS")
        expression = self.parse_sum()
        kind, value = self.peek()
        if kind != "EOF":
            raise ValueError(f"Unexpected token {value!r} after the expression")
        return Assignment(target, expression)

    def parse_sum(self) -> Expression:
        left = self.parse_product()
        while self.peek()[0] == "PLUS":
            operator = self.consume("PLUS")
            right = self.parse_product()
            left = BinaryExpression(operator, left, right)
        return left

    def parse_product(self) -> Expression:
        left = self.parse_atom()
        while self.peek()[0] == "STAR":
            operator = self.consume("STAR")
            right = self.parse_atom()
            left = BinaryExpression(operator, left, right)
        return left

    def parse_atom(self) -> Expression:
        kind, value = self.peek()
        if kind == "IDENTIFIER":
            return Name(self.consume("IDENTIFIER"))
        if kind == "INTEGER":
            return Integer(self.consume("INTEGER"))
        if kind == "LPAREN":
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

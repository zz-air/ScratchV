"""提供 ScratchV 命令行入口，并兼容原先从本文件导入的函数和类型。"""

import argparse
import sys
from pathlib import Path

if not __package__:
    # 直接运行 compiler.py 时，Python 没有包上下文。将 src 加入搜索路径，
    # 让下面的相对导入和作为模块运行时一样能找到各阶段。
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "scratchv"

from .backend import compile_assignment, compile_operation
from .ir import IRInstruction, IRProgram, format_ir, lower_to_ir
from .lexer import tokenize
from .optimizer import eliminate_dead_code, fold_constants
from .parser import Assignment, BinaryExpression, Expression, Integer, Name, Parser, format_expression

__all__ = [
    "Assignment",
    "BinaryExpression",
    "Expression",
    "IRInstruction",
    "IRProgram",
    "Integer",
    "Name",
    "Parser",
    "compile_assignment",
    "compile_operation",
    "eliminate_dead_code",
    "fold_constants",
    "format_expression",
    "format_ir",
    "lower_to_ir",
    "main",
    "tokenize",
]


def main() -> None:
    """读取命令行参数，显示 Token、AST、原始或优化后的 IR，或汇编。"""

    parser = argparse.ArgumentParser(description="Parse arithmetic and compile a simple RISC-V addition.")
    parser.add_argument("source", nargs="?", default="c = a + b")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--tokens", action="store_true", help="show the tokens")
    output.add_argument("--ast", action="store_true", help="show the syntax tree")
    output.add_argument("--ir", action="store_true", help="show the intermediate representation")
    output.add_argument("--folded-ir", action="store_true", help="show IR after constant folding only")
    output.add_argument("--opt-ir", action="store_true", help="show IR after folding and dead code elimination")
    args = parser.parse_args()

    try:
        tokens = tokenize(args.source)
        if args.tokens:
            for kind, value in tokens:
                print(f"{kind:<10} {value}")
        elif args.ast:
            assignment = Parser(tokens).parse_assignment()
            print(f"(= {assignment.target} {format_expression(assignment.expression)})")
        elif args.ir or args.folded_ir or args.opt_ir:
            assignment = Parser(tokens).parse_assignment()
            program = lower_to_ir(assignment)
            if args.folded_ir or args.opt_ir:
                program = fold_constants(program)
            if args.opt_ir:
                program = eliminate_dead_code(program)
            print(format_ir(program))
        else:
            print(compile_assignment(tokens))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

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
from .graph import format_dag
from .ir import IRInstruction, IRProgram, format_ir, lower_to_ir
from .lexer import tokenize
from .optimizer import eliminate_common_subexpressions, eliminate_dead_code, fold_constants
from .parser import Assignment, BinaryExpression, Expression, Integer, Name, Parser, format_expression
from .shapes import infer_shapes, parse_shapes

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
    "eliminate_common_subexpressions",
    "eliminate_dead_code",
    "fold_constants",
    "format_expression",
    "format_ir",
    "lower_to_ir",
    "main",
    "tokenize",
]


def main() -> None:
    """读取命令行参数，显示 Token、AST、IR、计算图或汇编。"""

    parser = argparse.ArgumentParser(description="Parse arithmetic and compile a simple RISC-V addition.")
    parser.add_argument("source", nargs="?", default="c = a + b")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--tokens", action="store_true", help="show the tokens")
    output.add_argument("--ast", action="store_true", help="show the syntax tree")
    output.add_argument("--ir", action="store_true", help="show the intermediate representation")
    output.add_argument("--dag", action="store_true", help="show dependency levels and a topological order")
    output.add_argument("--folded-ir", action="store_true", help="show IR after constant folding only")
    output.add_argument("--cse-ir", action="store_true", help="show IR after common subexpression elimination only")
    output.add_argument("--opt-ir", action="store_true", help="show IR after folding, CSE and dead code elimination")
    parser.add_argument("--shapes", help='annotate IR with input shapes, e.g. "x=2x3 W=3x4 bias=4"')
    args = parser.parse_args()
    show_program = args.ir or args.dag or args.folded_ir or args.cse_ir or args.opt_ir
    if args.shapes is not None and not show_program:
        parser.error("--shapes requires --ir, --dag, --folded-ir, --cse-ir or --opt-ir")

    try:
        tokens = tokenize(args.source)
        if args.tokens:
            for kind, value in tokens:
                print(f"{kind:<10} {value}")
        elif args.ast:
            assignment = Parser(tokens).parse_assignment()
            print(f"(= {assignment.target} {format_expression(assignment.expression)})")
        elif show_program:
            assignment = Parser(tokens).parse_assignment()
            program = lower_to_ir(assignment)
            if args.folded_ir or args.opt_ir:
                program = fold_constants(program)
            if args.cse_ir or args.opt_ir:
                program = eliminate_common_subexpressions(program)
            if args.opt_ir:
                program = eliminate_dead_code(program)
            shapes = None
            if args.shapes is not None:
                shapes = infer_shapes(program, parse_shapes(args.shapes))
            if args.dag:
                print(format_dag(program, shapes))
            else:
                print(format_ir(program, shapes))
        else:
            print(compile_assignment(tokens))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

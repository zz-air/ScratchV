import unittest

from src.scratchv.ir import IRInstruction, IRProgram, lower_to_ir
from src.scratchv.lexer import tokenize
from src.scratchv.optimizer import fold_constants
from src.scratchv.parser import Parser


def make_ir(source: str) -> IRProgram:
    """用项目正常的前端生成待优化 IR。"""

    assignment = Parser(tokenize(source)).parse_assignment()
    return lower_to_ir(assignment)


class ConstantFoldingTests(unittest.TestCase):
    """验证常量折叠的改写规则和适用边界。"""

    def test_replaces_constant_multiply_and_keeps_runtime_add(self):
        """只替换乘法，同时保留原 IR 和加法对旧结果名的引用。"""

        original = make_ir("c = a + 2 * 3")
        optimized = fold_constants(original)

        self.assertEqual(original.instructions[3].operation, "mul")
        self.assertEqual(optimized.instructions[3], IRInstruction("%3", "const", ("6",)))
        self.assertEqual(optimized.instructions[4], original.instructions[4])
        self.assertEqual((optimized.target, optimized.result), ("c", "%4"))

    def test_uses_new_constant_in_later_instruction(self):
        """让后面的乘法复用刚折叠出的加法结果。"""

        optimized = fold_constants(make_ir("c = (2 + 3) * 4"))

        self.assertEqual(optimized.instructions[2], IRInstruction("%2", "const", ("5",)))
        self.assertEqual(optimized.instructions[-1], IRInstruction("%4", "const", ("20",)))

    def test_keeps_multiply_with_runtime_input(self):
        """未提供运行时输入的具体值时，保留原来的乘法指令。"""

        original = make_ir("c = a * 3")

        self.assertEqual(fold_constants(original), original)

import unittest

from src.scratchv.ir import lower_to_ir
from src.scratchv.lexer import tokenize
from src.scratchv.optimizer import eliminate_dead_code, fold_constants
from src.scratchv.parser import Parser
from src.scratchv.shapes import broadcast_shape, infer_shapes, matmul_shape, parse_shapes


class ShapeTests(unittest.TestCase):
    """通过正常前端构建矩阵乘加图，检查形状推断和错误处理。"""

    def setUp(self):
        """每个用例都从相同的小型线性层开始。"""

        assignment = Parser(tokenize("y = x @ W + bias")).parse_assignment()
        self.program = lower_to_ir(assignment)

    def test_matmul_then_bias(self):
        """先推断矩阵乘的输入和输出，再检查每一行共享的偏置。"""

        shapes = infer_shapes(self.program, parse_shapes("x=2x3 W=3x4 bias=4"))
        self.assertEqual(self.program.instructions[2].operation, "matmul")
        self.assertEqual(self.program.instructions[4].operands, ("%2", "%3"))
        self.assertEqual(shapes["%2"], (2, 4))
        self.assertEqual(shapes["%3"], (4,))
        self.assertEqual(shapes[self.program.result], (2, 4))

    def test_optimized_graph_preserves_shape(self):
        """原来的两个优化仍能处理包含矩阵乘和整数常量的 IR。"""

        assignment = Parser(tokenize("y = x @ W + 2 * 3")).parse_assignment()
        original = lower_to_ir(assignment)
        optimized = eliminate_dead_code(fold_constants(original))
        shapes = infer_shapes(optimized, parse_shapes("x=8x3 W=3x4"))
        self.assertEqual(shapes[optimized.result], (8, 4))
        self.assertEqual(len(optimized.instructions), 5)

    def test_invalid_matmul(self):
        """分别检查矩阵的内维不匹配和输入不是二维矩阵的情况。"""

        with self.assertRaisesRegex(ValueError, "3 != 5"):
            matmul_shape((2, 3), (5, 4))
        with self.assertRaisesRegex(ValueError, "2D"):
            matmul_shape((3,), (3, 4))

    def test_broadcast(self):
        """检查两边都需要扩展、标量广播和偏置长度错误。"""

        self.assertEqual(broadcast_shape((2, 1), (1, 4)), (2, 4))
        self.assertEqual(broadcast_shape((), (2, 4)), (2, 4))
        with self.assertRaisesRegex(ValueError, "Cannot broadcast"):
            infer_shapes(self.program, parse_shapes("x=2x3 W=3x4 bias=3"))

    def test_shape_declarations(self):
        """重复、遗漏、拼错或格式不正确的输入声明应该明确报错。"""

        for text in ("", "x=2x", "x=0x3", "x=2x3 x=3x4", "x=-2x3", "x"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_shapes(text)
        with self.assertRaisesRegex(ValueError, "Missing shape for input bias"):
            infer_shapes(self.program, parse_shapes("x=2x3 W=3x4"))
        with self.assertRaisesRegex(ValueError, "Unused input shapes: z"):
            infer_shapes(self.program, parse_shapes("x=2x3 W=3x4 bias=4 z=2"))

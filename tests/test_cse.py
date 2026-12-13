import unittest

from src.scratchv.graph import topological_layers
from src.scratchv.ir import IRInstruction, IRProgram, lower_to_ir
from src.scratchv.lexer import tokenize
from src.scratchv.optimizer import eliminate_common_subexpressions, eliminate_dead_code, fold_constants
from src.scratchv.parser import Parser
from src.scratchv.shapes import infer_shapes


def make_ir(source: str) -> IRProgram:
    """通过正常前端生成供 CSE 测试使用的 IR。"""

    return lower_to_ir(Parser(tokenize(source)).parse_assignment())


class CommonSubexpressionTests(unittest.TestCase):
    """检查哪些表达式可以合并，以及合并后引用是否仍然有效。"""

    def test_cascading_replacements(self):
        """课堂练习中先合并加法，改写输入后才能发现重复乘法。"""

        instructions = (
            IRInstruction("%0", "input", ("a",)),
            IRInstruction("%1", "input", ("b",)),
            IRInstruction("%2", "input", ("c",)),
            IRInstruction("%3", "add", ("%0", "%1")),
            IRInstruction("%4", "add", ("%0", "%1")),
            IRInstruction("%5", "mul", ("%3", "%2")),
            IRInstruction("%6", "mul", ("%4", "%2")),
            IRInstruction("%7", "add", ("%5", "%6")),
        )
        original = IRProgram(instructions, "y", "%7")
        optimized = eliminate_common_subexpressions(original)
        expected = instructions[:4] + (instructions[5], IRInstruction("%7", "add", ("%5", "%5")))

        self.assertEqual(optimized, IRProgram(expected, "y", "%7"))
        self.assertEqual(eliminate_common_subexpressions(optimized), optimized)

    def test_shared_matmul_preserves_shapes_and_dependencies(self):
        """两个分支复用矩阵乘，输出形状仍然相同。"""

        original = make_ir("y = (x @ W) + (x @ W)")
        optimized = eliminate_common_subexpressions(original)
        self.assertEqual(optimized.instructions[-1].operands, ("%2", "%2"))
        self.assertEqual(topological_layers(optimized), [["%0", "%1"], ["%2"], ["%4"]])
        shapes = infer_shapes(optimized, {"x": (2, 3), "W": (3, 4)})
        self.assertEqual(shapes[optimized.result], (2, 4))

    def test_distinct_operations_and_inputs(self):
        """不同权重、操作数顺序或运算类型都要分开保留。"""

        for source in ("y = x @ W1 + x @ W2", "y = x @ W + W @ x", "y = x * W + x @ W"):
            with self.subTest(source=source):
                original = make_ir(source)
                self.assertEqual(eliminate_common_subexpressions(original), original)

    def test_replaced_output(self):
        """最终结果指向重复指令时，输出名也必须更新。"""

        original = make_ir("y = a + b")
        duplicate = IRInstruction("%3", "add", ("%0", "%1"))
        program = IRProgram(original.instructions + (duplicate,), "y", "%3")
        self.assertEqual(eliminate_common_subexpressions(program), original)

    def test_combines_with_folding_and_dce(self):
        """常量折叠使两边相同，CSE 合并常量和加法，DCE 清理无用值。"""

        original = make_ir("y = (a + 2 * 3) * (a + 6)")
        shared = eliminate_common_subexpressions(fold_constants(original))
        optimized = eliminate_dead_code(shared)
        self.assertEqual([i.operation for i in optimized.instructions], ["input", "const", "add", "mul"])
        self.assertEqual(optimized.instructions[-1].operands, ("%4", "%4"))

    def test_keeps_unknown_operations(self):
        """假设有打印指令，两次相同的打印都需要保留，并使用改写后的输入。"""

        original = make_ir("y = a + b")
        instructions = original.instructions + (
            IRInstruction("%3", "add", ("%0", "%1")),
            IRInstruction("%4", "print", ("%2",)),
            IRInstruction("%5", "print", ("%3",)),
        )
        optimized = eliminate_common_subexpressions(IRProgram(instructions, "y", "%2"))
        self.assertEqual(optimized.instructions[-2:], (
            IRInstruction("%4", "print", ("%2",)),
            IRInstruction("%5", "print", ("%2",)),
        ))

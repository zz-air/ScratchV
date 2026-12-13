import unittest

from src.scratchv.graph import build_graph, topological_layers
from src.scratchv.ir import IRInstruction, IRProgram, lower_to_ir
from src.scratchv.lexer import tokenize
from src.scratchv.optimizer import eliminate_dead_code, fold_constants
from src.scratchv.parser import Parser


class GraphTests(unittest.TestCase):
    """验证分支、共享输入和异常依赖的处理。"""

    def test_shared_input_and_merge(self):
        """两个矩阵乘共用 x，最后的加法需要等待两边。"""

        tree = Parser(tokenize("y = (x @ W1) + (x @ W2)")).parse_assignment()
        program = lower_to_ir(tree)
        users, indegree = build_graph(program)

        self.assertEqual(users["%0"], ["%2", "%4"])
        self.assertEqual(indegree["%5"], 2)
        self.assertEqual(
            topological_layers(program),
            [["%0", "%1", "%3"], ["%2", "%4"], ["%5"]],
        )

    def test_same_input_twice(self):
        """计算 a + a 时只需要等待一次 a，指令仍保留两个操作数。"""

        tree = Parser(tokenize("y = a + a")).parse_assignment()
        program = lower_to_ir(tree)
        users, indegree = build_graph(program)

        self.assertEqual(users["%0"], ["%1"])
        self.assertEqual(indegree["%1"], 1)
        self.assertEqual(topological_layers(program), [["%0"], ["%1"]])
        self.assertEqual(program.instructions[1].operands, ("%0", "%0"))

    def test_out_of_order_after_optimization(self):
        """即使指令倒序、临时名跳号，也要按依赖关系排序。"""

        tree = Parser(tokenize("y = a + 2 * 3")).parse_assignment()
        program = eliminate_dead_code(fold_constants(lower_to_ir(tree)))
        shuffled = IRProgram(program.instructions[::-1], program.target, program.result)

        self.assertEqual(topological_layers(shuffled), [["%3", "%0"], ["%4"]])

    def test_cycle_after_ready_input(self):
        """输入就绪后，两个相互等待的运算仍然无法完成。"""

        instructions = (
            IRInstruction("%0", "input", ("x",)),
            IRInstruction("%1", "add", ("%0", "%2")),
            IRInstruction("%2", "mul", ("%1", "%0")),
        )
        with self.assertRaisesRegex(ValueError, "cycle"):
            topological_layers(IRProgram(instructions, "y", "%2"))

    def test_invalid_definitions(self):
        """区分重复定义、操作数缺失和最终结果缺失。"""

        source = IRInstruction("%0", "input", ("x",))
        addition = IRInstruction("%1", "add", ("%0", "%9"))
        with self.assertRaisesRegex(ValueError, "Duplicate definition of %0"):
            build_graph(IRProgram((source, source), "y", "%0"))
        with self.assertRaisesRegex(ValueError, "undefined value %9"):
            build_graph(IRProgram((source, addition), "y", "%1"))
        with self.assertRaisesRegex(ValueError, "Undefined output %1"):
            build_graph(IRProgram((source,), "y", "%1"))

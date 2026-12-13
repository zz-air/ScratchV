import unittest

from src.scratchv.ir import IRInstruction, IRProgram, lower_to_ir
from src.scratchv.lexer import tokenize
from src.scratchv.optimizer import eliminate_dead_code, fold_constants
from src.scratchv.parser import Parser


class DeadCodeEliminationTests(unittest.TestCase):
    """检查常量折叠后的清理，以及有共享依赖和副作用的情况。"""

    def test_removes_folded_inputs_and_unused_branch(self):
        """复现课堂练习，两个输入都需要，但它们的乘积没有被使用。"""

        instructions = (
            IRInstruction("%0", "input", ("a",)),
            IRInstruction("%1", "input", ("b",)),
            IRInstruction("%2", "const", ("2",)),
            IRInstruction("%3", "const", ("3",)),
            IRInstruction("%4", "const", ("6",)),
            IRInstruction("%5", "mul", ("%0", "%1")),
            IRInstruction("%6", "add", ("%0", "%4")),
            IRInstruction("%7", "mul", ("%6", "%1")),
        )
        original = IRProgram(instructions, "c", "%7")
        expected = tuple(instructions[i] for i in (0, 1, 4, 6, 7))

        self.assertEqual(eliminate_dead_code(original), IRProgram(expected, "c", "%7"))

    def test_only_final_constant_survives(self):
        """连续折叠后，最终的常量即使没有其他指令引用也必须保留。"""

        tree = Parser(tokenize("c = (2 + 3) * 4")).parse_assignment()
        folded = fold_constants(lower_to_ir(tree))
        final = IRInstruction("%4", "const", ("20",))

        self.assertEqual(eliminate_dead_code(folded), IRProgram((final,), "c", "%4"))
        self.assertEqual(len(folded.instructions), 5)

    def test_keeps_both_branches_and_shared_input(self):
        """两个分支都通向最终结果时，保留两支以及它们共用的 a。"""

        tree = Parser(tokenize("y = (a + b) * (a + d)")).parse_assignment()
        program = lower_to_ir(tree)

        self.assertEqual(eliminate_dead_code(program), program)

    def test_drops_an_entire_unused_chain(self):
        """无用的加法不能让只有它使用的乘法和常量也被保留下来。"""

        source = IRInstruction("%0", "input", ("a",))
        instructions = (
            source,
            IRInstruction("%1", "const", ("2",)),
            IRInstruction("%2", "mul", ("%0", "%1")),
            IRInstruction("%3", "add", ("%2", "%0")),
        )
        program = IRProgram(instructions, "y", "%0")

        self.assertEqual(eliminate_dead_code(program), IRProgram((source,), "y", "%0"))

    def test_preserves_unknown_operations_and_their_inputs(self):
        """用假想的打印指令模拟副作用，检查打印用到的值也会保留。"""

        instructions = (
            IRInstruction("%0", "input", ("a",)),
            IRInstruction("%1", "const", ("2",)),
            IRInstruction("%2", "print", ("%1",)),
        )
        program = IRProgram(instructions, "y", "%0")

        self.assertEqual(eliminate_dead_code(program), program)

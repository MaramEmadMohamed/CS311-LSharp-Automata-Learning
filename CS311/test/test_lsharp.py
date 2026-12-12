"""Unit tests for the L# implementation.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lsharp import LSharpLearner, LStarLearner, MealyMachine, Teacher, random_mealy
from lsharp.tree import ObservationTree


def door_controller() -> MealyMachine:
    """Two-state door controller used in run_demo.py."""
    return MealyMachine(
        inputs=("coin", "push"),
        outputs=("beep", "open", "reject", "alarm"),
        n=2,
        initial=0,
        delta={
            (0, "coin"): (1, "beep"),
            (0, "push"): (0, "alarm"),
            (1, "coin"): (1, "reject"),
            (1, "push"): (0, "open"),
        },
    )


class TestMealyMachine(unittest.TestCase):
    def test_run_produces_expected_outputs(self):
        machine = door_controller()
        self.assertEqual(machine.run(("coin",)), ("beep",))
        self.assertEqual(machine.run(("coin", "push")), ("beep", "open"))
        self.assertEqual(machine.run(("push",)), ("alarm",))
        self.assertEqual(machine.run(("coin", "coin", "push")), ("beep", "reject", "open"))

    def test_random_machines_are_minimal(self):
        rng = random.Random(1)
        for _ in range(10):
            machine = random_mealy(6, 2, 2, rng)
            self.assertTrue(machine.is_minimal())
            self.assertEqual(len(machine.reachable_states()), machine.n)

    def test_equivalence_check_finds_a_counterexample(self):
        machine = door_controller()
        other = door_controller()
        other.delta[(0, "push")] = (0, "open")      # change one output
        counterexample = machine.counterexample(other)
        self.assertIsNotNone(counterexample)
        self.assertNotEqual(machine.run(counterexample), other.run(counterexample))


class TestObservationTree(unittest.TestCase):
    def test_shared_prefixes_are_stored_once(self):
        tree = ObservationTree(("a", "b"))
        tree.feed(("a", "b"), ("0", "1"))
        tree.feed(("a",), ("0",))
        self.assertEqual(tree.size(), 3)            # root, a, ab

    def test_apartness_witness(self):
        # Two nodes that both define the input "a", with different outputs.
        tree = ObservationTree(("a", "b"))
        tree.feed(("a", "a"), ("0", "1"))
        tree.feed(("b", "a"), ("0", "0"))
        node_a = tree.node_at(("a",))
        node_b = tree.node_at(("b",))
        self.assertEqual(tree.witness(node_a, node_b), ("a",))
        self.assertTrue(tree.apart(node_a, node_b))

    def test_apartness_needs_a_common_input(self):
        # The two nodes have no input in common, so nothing tells them apart.
        tree = ObservationTree(("a", "b"))
        tree.feed(("a",), ("0",))
        tree.feed(("b",), ("1",))
        self.assertFalse(tree.apart(tree.node_at(("a",)), tree.node_at(("b",))))

    def test_nodes_with_equal_outputs_are_not_apart(self):
        tree = ObservationTree(("a",))
        tree.feed(("a",), ("0",))
        tree.feed(("a", "a"), ("0", "0"))
        self.assertFalse(tree.apart(tree.node_at(("a",)), tree.node_at(("a", "a"))))


class TestLearners(unittest.TestCase):
    def test_lsharp_learns_door_controller(self):
        target = door_controller()
        teacher = Teacher(target)
        hypothesis = LSharpLearner(target.inputs, target.outputs, teacher).learn()
        self.assertEqual(hypothesis.n, 2)
        self.assertIsNone(target.counterexample(hypothesis))

    def test_lsharp_learns_random_machines(self):
        rng = random.Random(2026)
        for (n, k, o) in [(3, 2, 2), (5, 2, 2), (7, 3, 2), (9, 3, 3)]:
            for _ in range(5):
                target = random_mealy(n, k, o, rng)
                teacher = Teacher(target)
                hypothesis = LSharpLearner(target.inputs, target.outputs, teacher).learn()
                self.assertIsNone(target.counterexample(hypothesis),
                                  f"wrong model for n={n}, k={k}")
                self.assertEqual(hypothesis.n, target.n)
                self.assertTrue(hypothesis.is_minimal())

    def test_lstar_learns_random_machines(self):
        rng = random.Random(11)
        for _ in range(5):
            target = random_mealy(5, 2, 2, rng)
            teacher = Teacher(target)
            hypothesis = LStarLearner(target.inputs, target.outputs, teacher).learn()
            self.assertIsNone(target.counterexample(hypothesis))

    def test_lsharp_uses_fewer_symbols_than_lstar(self):
        """The paper's main practical claim, checked on one small machine."""
        rng = random.Random(99)
        target = random_mealy(8, 3, 2, rng)
        teacher_sharp = Teacher(target)
        LSharpLearner(target.inputs, target.outputs, teacher_sharp).learn()
        teacher_star = Teacher(target)
        LStarLearner(target.inputs, target.outputs, teacher_star).learn()
        self.assertLess(teacher_sharp.symbols, teacher_star.symbols)


if __name__ == "__main__":
    unittest.main()

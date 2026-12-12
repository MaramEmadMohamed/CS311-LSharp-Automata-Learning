"""Mealy machines: the model class learned by L#.

A Mealy machine is a deterministic finite automaton with output: every
transition carries an output symbol. It is the natural model for a reactive
system with inputs I and outputs O, and it is the machine model used in the
paper.
"""

from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field


@dataclass
class MealyMachine:
    """A complete deterministic Mealy machine.

    Attributes:
        inputs:  tuple of input symbols.
        outputs: tuple of output symbols.
        n:       number of states, numbered 0 .. n-1.
        initial: initial state.
        delta:   (state, input) -> (next state, output).
    """

    inputs: tuple
    outputs: tuple
    n: int
    initial: int
    delta: dict = field(default_factory=dict)

    # ------------------------------------------------------------------ run
    def run(self, word) -> tuple:
        """Output sequence produced by ``word``, starting in the initial state."""
        state = self.initial
        out = []
        for i in word:
            state, o = self.delta[(state, i)]
            out.append(o)
        return tuple(out)

    def state_after(self, word) -> int:
        """State reached after reading ``word`` from the initial state."""
        state = self.initial
        for i in word:
            state = self.delta[(state, i)][0]
        return state

    # ------------------------------------------------------------ properties
    def reachable_states(self) -> set:
        """Breadth-first search from the initial state."""
        seen = {self.initial}
        queue = deque([self.initial])
        while queue:
            q = queue.popleft()
            for i in self.inputs:
                p, _ = self.delta[(q, i)]
                if p not in seen:
                    seen.add(p)
                    queue.append(p)
        return seen

    def is_reachable(self) -> bool:
        return len(self.reachable_states()) == self.n

    def partition(self):
        """Moore-style partition refinement.

        Two states end up in the same block exactly when no input word can
        tell them apart, i.e. when they are behaviourally equivalent.
        """
        blocks = [set(range(self.n))]
        changed = True
        while changed:
            changed = False
            new_blocks = []
            for block in blocks:
                groups = {}
                for q in block:
                    signature = tuple(
                        (self.delta[(q, i)][1], self._block_of(blocks, self.delta[(q, i)][0]))
                        for i in self.inputs
                    )
                    groups.setdefault(signature, set()).add(q)
                new_blocks.extend(groups.values())
                if len(groups) > 1:
                    changed = True
            blocks = new_blocks
        return blocks

    @staticmethod
    def _block_of(blocks, state):
        for index, block in enumerate(blocks):
            if state in block:
                return index
        raise KeyError(state)

    def is_minimal(self) -> bool:
        """True when the machine is reachable and has no two equivalent states."""
        return self.is_reachable() and len(self.partition()) == self.n

    # ----------------------------------------------------- equivalence check
    def counterexample(self, other: "MealyMachine"):
        """Exact equivalence query.

        Breadth-first search in the product machine. Returns the shortest word
        on which the two machines produce different outputs, or None when they
        are equivalent. This is exactly what an ideal teacher answers.
        """
        start = (self.initial, other.initial)
        seen = {start}
        queue = deque([(start, ())])
        while queue:
            (q1, q2), word = queue.popleft()
            for i in self.inputs:
                p1, o1 = self.delta[(q1, i)]
                p2, o2 = other.delta[(q2, i)]
                if o1 != o2:
                    return word + (i,)
                pair = (p1, p2)
                if pair not in seen:
                    seen.add(pair)
                    queue.append((pair, word + (i,)))
        return None

    def to_dot(self, name="M") -> str:
        """Graphviz description, handy for the README and for debugging."""
        lines = [f"digraph {name} {{", "  rankdir=LR;", "  node [shape=circle];",
                 "  start [shape=point];", f"  start -> {self.initial};"]
        for q in range(self.n):
            lines.append(f'  {q} [label="{q}"];')
        for (q, i), (p, o) in sorted(self.delta.items()):
            lines.append(f'  {q} -> {p} [label="{i}/{o}"];')
        lines.append("}")
        return "\n".join(lines)


def random_mealy(n: int, k: int, o: int, rng: random.Random) -> MealyMachine:
    """Generate a random *minimal* Mealy machine with n states, k inputs and
    o outputs. Machines that are not minimal are rejected and redrawn."""
    inputs = tuple(f"i{x}" for x in range(k))
    outputs = tuple(str(x) for x in range(o))
    for _ in range(5000):
        delta = {}
        for q in range(n):
            for i in inputs:
                delta[(q, i)] = (rng.randrange(n), rng.choice(outputs))
        machine = MealyMachine(inputs=inputs, outputs=outputs, n=n, initial=0, delta=delta)
        if machine.is_minimal():
            return machine
    raise RuntimeError("could not generate a minimal machine, try another seed")

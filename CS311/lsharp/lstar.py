"""Angluin's L* algorithm, used as the baseline for the experiments.

This is the classical observation-table algorithm (Angluin, 1987) adapted to
Mealy machines: a table row for a prefix ``s`` records, for every suffix ``e``
in the set E, the outputs produced while reading ``e`` after ``s``. Rows are the
learner's guess at the Nerode equivalence classes; the table is kept closed and
consistent, and every counterexample adds its suffixes to E.

The paper compares L# with L*, TTT and ADT. Here we compare with L* only, which
is enough to reproduce the main qualitative claim.
"""

from __future__ import annotations

from .mealy import MealyMachine


class LStarLearner:
    """Observation-table learner for Mealy machines."""

    def __init__(self, inputs, outputs, teacher, max_steps: int = 10000):
        self.inputs = tuple(inputs)
        self.outputs = tuple(outputs)
        self.teacher = teacher
        self.max_steps = max_steps
        self.S = [()]        # prefix-closed set of access sequences
        self.E = []          # suffix-closed set of distinguishing suffixes
        self._cache = {(): ()}
        self.steps = 0

    # ------------------------------------------------------------ queries
    def _run(self, word):
        """Cached output query."""
        if word not in self._cache:
            self._cache[word] = self.teacher.output_query(word)
        return self._cache[word]

    def _cell(self, s, e):
        """Outputs produced by suffix ``e`` when it is read after prefix ``s``."""
        outputs = self._run(s + e)
        return outputs[len(s):]

    def _row(self, s):
        return tuple(self._cell(s, e) for e in self.E)

    # -------------------------------------------------------------- table
    def _close_and_consistency(self):
        """Return True when the table had to be changed."""
        rows = {self._row(s) for s in self.S}
        for s in list(self.S):
            for i in self.inputs:
                t = s + (i,)
                if self._row(t) not in rows:
                    self.S.append(t)
                    return True

        for s1 in self.S:
            for s2 in self.S:
                if s1 == s2 or self._row(s1) != self._row(s2):
                    continue
                for i in self.inputs:
                    if self._row(s1 + (i,)) != self._row(s2 + (i,)):
                        for e in self.E:
                            if self._cell(s1 + (i,), e) != self._cell(s2 + (i,), e):
                                self.E.append((i,) + e)
                                return True
                        self.E.append((i,))
                        return True
        return False

    def build_hypothesis(self):
        rows = {}
        for s in self.S:
            rows.setdefault(self._row(s), len(rows))
        delta = {}
        for s in self.S:
            source = rows[self._row(s)]
            for i in self.inputs:
                target = rows[self._row(s + (i,))]
                out = self._cell(s, (i,))[0]
                delta[(source, i)] = (target, out)
        return MealyMachine(inputs=self.inputs, outputs=self.outputs,
                            n=len(rows), initial=0, delta=delta)

    # --------------------------------------------------------------- main
    def learn(self) -> MealyMachine:
        while self.steps < self.max_steps:
            self.steps += 1
            if self._close_and_consistency():
                continue
            hypothesis = self.build_hypothesis()
            counterexample = self.teacher.equiv_query(hypothesis)
            if counterexample is None:
                return hypothesis
            # textbook counterexample handling: add every suffix to E
            for j in range(len(counterexample)):
                suffix = counterexample[j:]
                if suffix not in self.E:
                    self.E.append(suffix)
        raise RuntimeError("L* did not converge within the step limit")

    def statistics(self) -> dict:
        return {
            "steps": self.steps,
            "table_rows": len(self.S),
            "suffixes": len(self.E),
            "teacher": self.teacher.budget(),
        }

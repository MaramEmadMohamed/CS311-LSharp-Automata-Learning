"""The teacher of the learning game (Definition 3.1 of the paper).

The teacher owns the hidden Mealy machine and answers two kinds of queries:

* ``output_query(word)``  -- run ``word`` from the initial state, return outputs.
* ``equiv_query(hyp)``    -- is ``hyp`` equivalent to the hidden machine?  If
                             not, return a counterexample word.

Both queries are counted, because the number of resets (output queries) and the
number of input symbols sent are the two metrics used in the paper's
experiments.
"""

from __future__ import annotations


class Teacher:
    """A minimally adequate teacher backed by a known Mealy machine."""

    def __init__(self, machine):
        self.machine = machine
        self.output_queries = 0     # "resets" in the paper's terminology
        self.symbols = 0            # total input symbols sent to the system
        self.equiv_queries = 0

    def output_query(self, word) -> tuple:
        """Answer OutputQuery(word) and charge it to the budget."""
        self.output_queries += 1
        self.symbols += len(word)
        return self.machine.run(word)

    def equiv_query(self, hypothesis):
        """Answer EquivQuery(hypothesis).

        Returns None when the hypothesis is correct, otherwise a counterexample.
        The counterexample is computed exactly (product construction), so no
        randomness is involved and experiments are reproducible.
        """
        self.equiv_queries += 1
        return self.machine.counterexample(hypothesis)

    def budget(self) -> dict:
        return {
            "output_queries": self.output_queries,
            "symbols": self.symbols,
            "equiv_queries": self.equiv_queries,
        }

    def reset_budget(self):
        self.output_queries = 0
        self.symbols = 0
        self.equiv_queries = 0

"""The L# learning algorithm (Algorithm 1, 2 and 3 of the paper).

The learner keeps an observation tree, a basis S of states that are already
known to be distinct, and the frontier F of states one step behind S. Four
rules are applied until the teacher accepts the hypothesis:

    (R1) move an isolated frontier state into the basis,
    (R2) complete a basis state that misses an input transition,
    (R3) split a frontier state that is still compatible with two basis states,
    (R4) build a hypothesis, check it, and ask the teacher.

The rules are tried in this order, which is the "strategic" variant of the
paper: equivalence queries are postponed as long as possible.
"""

from __future__ import annotations

from collections import deque

from .mealy import MealyMachine
from .tree import ObservationTree


class LSharpLearner:
    """Active learner for Mealy machines based on apartness."""

    def __init__(self, inputs, outputs, teacher, strategic: bool = True,
                 max_steps: int = 200000):
        self.inputs = tuple(inputs)
        self.outputs = tuple(outputs)
        self.teacher = teacher
        self.strategic = strategic
        self.max_steps = max_steps

        self.tree = ObservationTree(self.inputs)
        self.basis = [self.tree.root]      # S, initially just the root
        self.steps = 0
        self.rule_counts = {"R1": 0, "R2": 0, "R3": 0, "R4": 0}

    # ------------------------------------------------------------- helpers
    def _query(self, word):
        """Ask one output query and store the answer in the observation tree."""
        outputs = self.teacher.output_query(word)
        self.tree.feed(word, outputs)

    def frontier(self):
        """F: the non-basis successors of basis states (immediate children)."""
        in_basis = set(self.basis)
        seen = set()
        result = []
        for q in self.basis:
            for _, child in q.children.values():
                if child not in in_basis and child not in seen:
                    seen.add(child)
                    result.append(child)
        return result

    def _isolated(self, node) -> bool:
        """A frontier state is isolated when it is apart from every basis state."""
        return all(self.tree.apart(node, s) for s in self.basis)

    # --------------------------------------------------------------- rules
    def rule_r1(self, frontier) -> bool:
        for q in frontier:
            if self._isolated(q):
                self.basis.append(q)
                self.rule_counts["R1"] += 1
                return True
        return False

    def rule_r2(self) -> bool:
        for q in self.basis:
            for i in self.inputs:
                if i not in q.children:
                    self._query(self.tree.access(q) + (i,))
                    self.rule_counts["R2"] += 1
                    return True
        return False

    def rule_r3(self, frontier) -> bool:
        for q in frontier:
            compatible = [s for s in self.basis if not self.tree.apart(q, s)]
            if len(compatible) >= 2:
                r, r2 = compatible[0], compatible[1]
                witness = self.tree.witness(r, r2)
                self._query(self.tree.access(q) + witness)
                self.rule_counts["R3"] += 1
                return True
        return False

    # --------------------------------------------------------- hypothesis
    def build_hypothesis(self, frontier):
        """BuildHypothesis: guess, for every frontier state, the basis state it
        is equivalent to, and read a Mealy machine off the observation tree."""
        index = {node: k for k, node in enumerate(self.basis)}
        merge = {}
        for node in frontier:
            partner = next((s for s in self.basis if not self.tree.apart(node, s)), None)
            if partner is None:
                raise RuntimeError("isolated frontier state: rule (R1) should fire first")
            merge[node] = partner

        delta = {}
        for q in self.basis:
            for i in self.inputs:
                if i not in q.children:
                    raise RuntimeError("incomplete basis: rule (R2) should fire first")
                out, child = q.children[i]
                target = child if child in index else merge[child]
                delta[(index[q], i)] = (index[target], out)
        return MealyMachine(inputs=self.inputs, outputs=self.outputs,
                            n=len(self.basis), initial=0, delta=delta)

    def check_consistency(self, hypothesis):
        """Algorithm 2: is there a functional simulation from the observation
        tree into the hypothesis?  If not, return a word that leads to a conflict."""
        seen = {(self.tree.root.id, hypothesis.initial)}
        queue = deque([(self.tree.root, hypothesis.initial)])
        while queue:
            node, state = queue.popleft()
            if self.tree.apart(node, self.basis[state]):
                return self.tree.access(node)
            for symbol, (_, child) in node.children.items():
                nxt = hypothesis.delta[(state, symbol)][0]
                key = (child.id, nxt)
                if key not in seen:
                    seen.add(key)
                    queue.append((child, nxt))
        return None

    def conflict_prefix(self, hypothesis, counterexample):
        """Shortest prefix of the counterexample that already leads to a conflict."""
        for j in range(len(counterexample) + 1):
            prefix = counterexample[:j]
            node = self.tree.node_at(prefix)
            if node is None:
                continue
            if self.tree.apart(node, self.basis[hypothesis.state_after(prefix)]):
                return prefix
        return counterexample

    def proc_counter_ex(self, hypothesis, sigma, depth: int = 0):
        """Algorithm 3: shrink a conflict word until it names the frontier state
        that caused the conflict, using binary search over its length."""
        if depth > 500 or not sigma:
            return
        nodes = [self.tree.node_at(sigma[:j]) for j in range(len(sigma) + 1)]
        if any(n is None for n in nodes):
            return
        r = nodes[-1]
        in_basis = set(self.basis)
        frontier = set(self.frontier())
        if r in in_basis or r in frontier:
            return

        rho_len = next((j for j, n in enumerate(nodes) if n in frontier), None)
        if rho_len is None:
            return

        middle = (rho_len + len(sigma)) // 2
        middle = max(rho_len, min(middle, len(sigma) - 1))
        sigma1, sigma2 = sigma[:middle], sigma[middle:]
        q = hypothesis.state_after(sigma)
        q1 = hypothesis.state_after(sigma1)
        r1 = nodes[middle]

        eta = self.tree.witness(self.basis[q], r)
        if eta is not None:
            self._query(self.tree.access(self.basis[q1]) + sigma2 + eta)

        if self.tree.apart(self.basis[q1], r1):
            self.proc_counter_ex(hypothesis, sigma1, depth + 1)
        else:
            self.proc_counter_ex(hypothesis, self.tree.access(self.basis[q1]) + sigma2,
                                 depth + 1)

    # ---------------------------------------------------------------- main
    def learn(self) -> MealyMachine:
        """Run the learning game until the teacher accepts the hypothesis."""
        while self.steps < self.max_steps:
            self.steps += 1
            frontier = self.frontier()
            if self.rule_r1(frontier):
                continue
            if self.rule_r2():
                continue
            if self.rule_r3(frontier):
                continue

            hypothesis = self.build_hypothesis(frontier)
            self.rule_counts["R4"] += 1
            conflict = self.check_consistency(hypothesis)
            if conflict is not None:
                self.proc_counter_ex(hypothesis, conflict)
                continue

            counterexample = self.teacher.equiv_query(hypothesis)
            if counterexample is None:
                return hypothesis
            # The counterexample is a run of the hidden machine, so it may leave
            # the observation tree. Asking for it once puts the whole run into
            # the tree, which is what ProcCounterEx needs to binary search it.
            if self.tree.node_at(counterexample) is None:
                self._query(counterexample)
            self.proc_counter_ex(hypothesis, self.conflict_prefix(hypothesis, counterexample))
        raise RuntimeError("learning did not converge within the step limit")

    def statistics(self) -> dict:
        return {
            "steps": self.steps,
            "rule_counts": dict(self.rule_counts),
            "basis_size": len(self.basis),
            "tree": self.tree.statistics(),
            "teacher": self.teacher.budget(),
        }

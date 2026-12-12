"""The observation tree: the central data structure of L#.

Every answer the teacher gives is stored in one tree-shaped partial Mealy
machine. Nodes are states of that tree; an edge is labelled ``input/output``.
The empty word is the root, so a node's access sequence is simply the path of
inputs from the root to it.

The tree also stores the *apartness* relation of the paper: two nodes are apart
when some input word is defined for both and makes their outputs differ. The
word that shows this is the witness of the apartness pair.
"""

from __future__ import annotations

import sys

sys.setrecursionlimit(20000)


class Node:
    """One node of the observation tree."""

    __slots__ = ("id", "parent", "in_edge", "children", "depth")

    def __init__(self, node_id: int, parent=None, in_edge=None):
        self.id = node_id
        self.parent = parent
        self.in_edge = in_edge          # the input symbol that leads here
        self.children = {}              # input -> (output, Node)
        self.depth = 0 if parent is None else parent.depth + 1

    def __repr__(self):
        return f"Node({self.id})"


class ObservationTree:
    """Tree-shaped partial Mealy machine plus apartness queries."""

    def __init__(self, inputs):
        self.inputs = tuple(inputs)
        self.root = Node(0)
        self.nodes = [self.root]
        self._next_id = 1
        self._witness_cache = {}
        self.resets = 0          # number of output queries answered
        self.symbols = 0         # number of input symbols sent

    # ------------------------------------------------------------- building
    def _new_node(self, parent, in_edge):
        node = Node(self._next_id, parent, in_edge)
        self._next_id += 1
        self.nodes.append(node)
        return node

    def feed(self, word, outputs) -> Node:
        """Store the result of one output query ``word`` with answer ``outputs``.

        Because every query starts at the initial state and the tree is a cache,
        shared prefixes are never stored twice. Returns the last node of the run.
        """
        if len(word) != len(outputs):
            raise ValueError("word and output sequence must have the same length")
        node = self.root
        for symbol, out in zip(word, outputs):
            step = node.children.get(symbol)
            if step is None:
                child = self._new_node(node, symbol)
                node.children[symbol] = (out, child)
                node = child
            else:
                stored_out, child = step
                if stored_out != out:
                    # The teacher is deterministic, so this can never happen.
                    raise AssertionError("inconsistent observation tree")
                node = child
        self.resets += 1
        self.symbols += len(word)
        self._witness_cache.clear()      # the tree grew: old results may change
        return node

    # -------------------------------------------------------------- reading
    def node_at(self, word) -> Node:
        """The node reached by ``word``, or None if it is not in the tree."""
        node = self.root
        for symbol in word:
            step = node.children.get(symbol)
            if step is None:
                return None
            node = step[1]
        return node

    def access(self, node: Node) -> tuple:
        """Access sequence of a node: the inputs on the path from the root."""
        word = []
        while node.parent is not None:
            word.append(node.in_edge)
            node = node.parent
        word.reverse()
        return tuple(word)

    def defined_inputs(self, node: Node) -> set:
        return set(node.children)

    # ------------------------------------------------------------ apartness
    def witness(self, p: Node, q: Node):
        """Witness of ``p # q``: an input word defined for both nodes whose
        outputs differ. Returns None when the nodes are not apart."""
        if p is q:
            return None
        key = (p.id, q.id) if p.id < q.id else (q.id, p.id)
        if key in self._witness_cache:
            return self._witness_cache[key]
        result = None
        for symbol, (out_p, child_p) in p.children.items():
            step_q = q.children.get(symbol)
            if step_q is None:
                continue
            out_q, child_q = step_q
            if out_p != out_q:
                result = (symbol,)
                break
            deeper = self.witness(child_p, child_q)
            if deeper is not None:
                result = (symbol,) + deeper
                break
        self._witness_cache[key] = result
        return result

    def apart(self, p: Node, q: Node) -> bool:
        return self.witness(p, q) is not None

    # --------------------------------------------------------------- output
    def size(self) -> int:
        return len(self.nodes)

    def statistics(self) -> dict:
        return {
            "nodes": len(self.nodes),
            "edges": sum(len(n.children) for n in self.nodes),
            "output_queries": self.resets,
            "symbols": self.symbols,
        }

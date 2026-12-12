"""Small demonstration of the L# learner on a hand-made Mealy machine.

The machine models a simplified door controller with three states:

    locked   -- coin  / beep    --> unlocked
    unlocked -- push  / open    --> locked
    unlocked -- coin  / reject  --> unlocked
    locked   -- push  / alarm   --> locked

Run it with:
    python run_demo.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lsharp import LSharpLearner, MealyMachine, Teacher


def door_controller() -> MealyMachine:
    """The hidden machine the learner has to discover."""
    inputs = ("coin", "push")
    outputs = ("beep", "open", "reject", "alarm")
    delta = {
        (0, "coin"): (1, "beep"),
        (0, "push"): (0, "alarm"),
        (1, "coin"): (1, "reject"),
        (1, "push"): (0, "open"),
    }
    return MealyMachine(inputs=inputs, outputs=outputs, n=2, initial=0, delta=delta)


def main():
    target = door_controller()
    print("Hidden machine (never shown to the learner):")
    print(target.to_dot("hidden"))
    print()

    print("Some sample runs of the hidden machine:")
    for word in [(), ("coin",), ("coin", "push"), ("push",), ("coin", "coin", "push")]:
        print(f"  input {word!s:<28} -> output {target.run(word)}")
    print()

    teacher = Teacher(target)
    learner = LSharpLearner(target.inputs, target.outputs, teacher)
    hypothesis = learner.learn()

    print("Learned machine:")
    for (q, i), (p, o) in sorted(hypothesis.delta.items()):
        print(f"  state {q} --{i}/{o}--> state {p}")
    print()

    stats = learner.statistics()
    print("Learning statistics:")
    print(f"  states in the learned model : {hypothesis.n}")
    print(f"  output queries (resets)     : {stats['teacher']['output_queries']}")
    print(f"  input symbols sent          : {stats['teacher']['symbols']}")
    print(f"  equivalence queries         : {stats['teacher']['equiv_queries']}")
    print(f"  nodes in the observation tree: {stats['tree']['nodes']}")
    print(f"  rule applications           : {stats['rule_counts']}")
    print()

    counterexample = target.counterexample(hypothesis)
    print(f"Are the two machines equivalent? {counterexample is None}")


if __name__ == "__main__":
    main()

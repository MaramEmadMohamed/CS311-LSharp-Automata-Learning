"""Reproduction of the paper's comparison between L# and L*.

For a range of random minimal Mealy machines we learn the model twice, once
with L# and once with L*, and record how many output queries (resets), input
symbols and equivalence queries each learner needed. Every run is checked: the
learned machine must be equivalent to the hidden one.

Usage:
    python experiments.py            # writes results/experiments.csv
    python experiments.py --seeds 30
"""

from __future__ import annotations

import argparse
import csv
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lsharp import LSharpLearner, LStarLearner, Teacher, random_mealy


def run_one(n, k, o, seed):
    """Learn one random machine with both algorithms and return one result row."""
    rng = random.Random(seed)
    target = random_mealy(n, k, o, rng)

    teacher = Teacher(target)
    lsharp = LSharpLearner(target.inputs, target.outputs, teacher)
    hyp_sharp = lsharp.learn()
    sharp_ok = target.counterexample(hyp_sharp) is None

    teacher_star = Teacher(target)
    lstar = LStarLearner(target.inputs, target.outputs, teacher_star)
    hyp_star = lstar.learn()
    star_ok = target.counterexample(hyp_star) is None

    return {
        "n": n,
        "k": k,
        "o": o,
        "seed": seed,
        "sharp_ok": sharp_ok,
        "star_ok": star_ok,
        "sharp_output_queries": teacher.output_queries,
        "star_output_queries": teacher_star.output_queries,
        "sharp_symbols": teacher.symbols,
        "star_symbols": teacher_star.symbols,
        "sharp_equiv_queries": teacher.equiv_queries,
        "star_equiv_queries": teacher_star.equiv_queries,
        "sharp_tree_nodes": lsharp.tree.size(),
        "sharp_states": hyp_sharp.n,
        "star_states": hyp_star.n,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--out", default="results/experiments.csv")
    args = parser.parse_args()

    configurations = [(4, 2, 2), (6, 2, 2), (8, 3, 2), (10, 3, 2), (12, 3, 3), (15, 4, 2)]
    rows = []
    for (n, k, o) in configurations:
        for seed in range(args.seeds):
            rows.append(run_one(n, k, o, seed))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"{'n':>3} {'k':>2} {'L# queries':>11} {'L* queries':>11} "
          f"{'L# symbols':>11} {'L* symbols':>11} {'L# eq':>6} {'L* eq':>6} {'correct':>8}")
    print("-" * 78)
    for (n, k, o) in configurations:
        subset = [r for r in rows if (r["n"], r["k"], r["o"]) == (n, k, o)]
        mean = lambda key: statistics.mean(r[key] for r in subset)
        correct = all(r["sharp_ok"] and r["star_ok"] for r in subset)
        print(f"{n:>3} {k:>2} {mean('sharp_output_queries'):>11.1f} "
              f"{mean('star_output_queries'):>11.1f} {mean('sharp_symbols'):>11.1f} "
              f"{mean('star_symbols'):>11.1f} {mean('sharp_equiv_queries'):>6.1f} "
              f"{mean('star_equiv_queries'):>6.1f} {str(correct):>8}")
    print(f"\n{len(rows)} runs written to {args.out}")


if __name__ == "__main__":
    main()

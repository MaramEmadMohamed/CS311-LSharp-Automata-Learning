# L#: Active Learning of Mealy Machines Based on Apartness

A Python implementation of the L# learning algorithm from:

> F. Vaandrager, B. Garhewal, J. Rot, T. Wißmann,
> **"A New Approach for Active Automata Learning Based on Apartness"**,
> TACAS 2022, Lecture Notes in Computer Science, vol. 13243, pp. 223–243, Springer.
> DOI: [10.1007/978-3-030-99524-9_12](https://doi.org/10.1007/978-3-030-99524-9_12)

Course: CS311 Introduction to Theoretical Computer Science, individual final project.

## What the program does

The program learns the behaviour of an unknown **Mealy machine** by asking
queries, exactly as in the paper:

* **output query**: send a word of inputs, observe the word of outputs;
* **equivalence query**: ask whether the current hypothesis is correct, and if
  not, receive a counterexample.

The learner keeps an **observation tree** (a tree-shaped partial Mealy machine
that caches every answer), a **basis** S of states that are already proven to be
distinct, and the **apartness** relation between tree nodes. Four rules are
applied until the teacher accepts the hypothesis:

| Rule | When | What it does |
| ---- | ---- | ------------ |
| R1 | a frontier state is apart from every basis state | move it into the basis |
| R2 | a basis state has no transition for some input | ask `access(q)·i` |
| R3 | a frontier state is compatible with two basis states | ask `access(q)·σ`, where σ is a witness of their apartness |
| R4 | basis complete, no isolated frontier state | build a hypothesis, check consistency, ask the teacher |

## Files

```
lsharp/mealy.py     Mealy machines: run, reachability, minimisation, exact equivalence check
lsharp/tree.py      observation tree, apartness relation and witnesses
lsharp/teacher.py   the teacher of the learning game (query counters)
lsharp/learner.py   the L# algorithm: rules R1–R4, CheckConsistency, ProcCounterEx
lsharp/lstar.py     Angluin's L*, used as a baseline in the experiments
run_demo.py         learns a small door controller and prints the result
experiments.py      L# vs L* on random machines, writes results/experiments.csv
tests/              unit tests
```

## How to run

```bash
pip install -r requirements.txt      # no external libraries are needed
python run_demo.py                   # small demo with sample input and output
python -m unittest discover -s tests -v
python experiments.py --seeds 10     # comparison table, about 2 seconds
```

Python 3.9 or newer. The project uses only the standard library.

## Sample input and output

```
$ python run_demo.py
Some sample runs of the hidden machine:
  input ('coin',)                    -> output ('beep',)
  input ('coin', 'push')             -> output ('beep', 'open')
  input ('push',)                    -> output ('alarm',)

Learned machine:
  state 0 --coin/beep--> state 1
  state 0 --push/alarm--> state 0
  state 1 --coin/reject--> state 1
  state 1 --push/open--> state 0

Learning statistics:
  output queries (resets)     : 7
  input symbols sent          : 14
  equivalence queries         : 2
  nodes in the observation tree: 8
  rule applications           : {'R1': 1, 'R2': 3, 'R3': 3, 'R4': 2}
```

## Experiment results

Mean values over 10 random minimal machines per row (`python experiments.py`):

| states n | inputs k | L# output queries | L* output queries | L# symbols | L* symbols |
| --- | --- | --- | --- | --- | --- |
| 4 | 2 | 16.0 | 24.5 | 51.9 | 91.4 |
| 6 | 2 | 27.0 | 47.0 | 102.1 | 208.9 |
| 8 | 3 | 70.0 | 129.4 | 285.7 | 594.1 |
| 10 | 3 | 93.5 | 185.4 | 413.5 | 947.6 |
| 12 | 3 | 106.3 | 188.5 | 474.4 | 984.2 |
| 15 | 4 | 216.9 | 409.6 | 1007.0 | 2037.3 |

L# needs roughly half the resets and half the input symbols of L*, but slightly
more equivalence queries. This matches the qualitative conclusion of the paper:
L# saves data during the learning phase, while the testing phase (equivalence
queries) dominates the total cost.

## Reference

Vaandrager, F., Garhewal, B., Rot, J., Wißmann, T.: *A New Approach for Active
Automata Learning Based on Apartness.* In: Fisman, D., Rosu, G. (eds.) TACAS
2022. LNCS, vol. 13243, pp. 223–243. Springer, Cham (2022).
https://doi.org/10.1007/978-3-030-99524-9_12

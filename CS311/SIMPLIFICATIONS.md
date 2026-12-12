# Simplifications and differences from the paper

The paper's main algorithm is implemented in full: the observation tree, the
apartness relation with witnesses, the four rules (R1)–(R4), the hypothesis
construction, the consistency check (Algorithm 2) and the counterexample
processing with binary search (Algorithm 3).

What is simplified or different:

1. **Adaptive distinguishing sequences (Section 3.5) are not implemented.**
   The paper's `L#_ADS` variant replaces the output queries in rules (R2) and
   (R3) by an adaptive distinguishing sequence computed from the observation
   tree, using the expected-reward function E(U). This implementation runs the
   base algorithm with the strategic rule order of Definition 3.13
   (`L#` with rules tried in the order R1, R2, R3, R4). This is why the
   implementation needs more resets than the paper's `L#_ADS`, and why the
   comparison with L* shows the same qualitative result but not the same
   numbers.

2. **The teacher answers equivalence queries exactly.** The paper implements
   equivalence queries by conformance testing with Hybrid-ADS, which is random
   and therefore approximate. Here the counterexample is computed exactly by a
   breadth-first search in the product of the hypothesis and the hidden machine
   (`MealyMachine.counterexample`). This makes every experiment reproducible,
   and it means the reported numbers contain no testing phase at all, whereas
   the paper reports learning and testing separately.

3. **Random machines instead of AutomataWiki models.** The paper learns the
   SSH, TCP, TLS and BankCard models from AutomataWiki (up to 66 states and 13
   inputs). This implementation uses randomly generated minimal Mealy machines
   with 4 to 15 states, 2 to 4 inputs and 2 to 3 outputs, which is enough to
   compare the two algorithms and to test correctness, but it is not the same
   benchmark set.

4. **Only L* is used as a baseline.** The paper also compares with the LearnLib
   implementations of TTT, ADT and Rivest–Schapire L*. Here L* is implemented
   from scratch in `lsharp/lstar.py` with the textbook counterexample handling
   (all suffixes of the counterexample are added to E), which is weaker than
   Rivest–Schapire's binary search. So L* looks somewhat worse here than in the
   paper.

5. **One extra output query when a counterexample leaves the tree.** The
   counterexample returned by the teacher is a run of the hidden machine and may
   pass through states that the observation tree has never seen. Before
   `ProcCounterEx` runs, the learner asks for that word once, so that the whole
   run is stored in the tree and the binary search of Algorithm 3 has defined
   transitions to work with. The paper does not need this step because its
   counterexamples come from conformance testing, which already performs output
   queries on the system.

6. **Mealy machines only.** The paper is written for Mealy machines; DFAs and
   Moore machines are not covered, and the extensions mentioned in the
   conclusion (register automata, symbolic automata, weighted automata) are out
   of scope.

7. **No performance engineering.** The paper's prototype is written in Rust and
   handles machines with hundreds of states. This is a plain Python
   implementation for teaching purposes: it is fast enough for machines of a few
   dozen states, but the observation tree is not pruned or stored on disk, so it
   would not scale to the 3410-state ESM benchmark mentioned in the paper.

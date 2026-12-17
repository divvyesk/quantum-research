# Q-PAIR — Section 4: Results and Discussion (draft from the runs of 17 Dec 2026)

Every number below comes from `results/results.csv`, `results/velocity.csv`, `results/scaling*.csv` and
`results/rq3_lambda_sweep.csv`, produced by the scripts in `src/` (`src/run_all.py` re-runs everything).
The generated tables, with every test, are in `results/comparison_tables.md`. Figures are in `figures/`.

**Setup in one paragraph.** All methods run on the same Instacart instances (Table 3): small 2 stores × 8 products
(16 QUBO variables, exact capacity), medium 3 × 10 (59 variables, 29 slack) and large 5 × 50 (425 variables,
175 slack). Parameters are estimated from 3.06 million prior orders of 162,633 users; plans are scored on
each user's later (train-set) order: 32,755, 35,244 and 59,927 held-out orders. QAOA, SQA and SA solve the
same QUBO with the same penalty weights; the exact ILP and the best-seller rule use the original model.
SA and SQA: OpenJij, 1,000 reads × 1,000 sweeps, seeds 0–9, SQA with 16 Trotter slices (best of 4/8/16).
QAOA: Qiskit 2.6 / Qiskit Optimization 0.7, ideal statevector sampler, 10,000 shots, COBYLA (≤300 iterations),
p = 1, 2, 3, seeds 0–4, no repair; CVaR-QAOA (α = 0.1, p = 3) as a supplement. Exact: PuLP + CBC, 600 s limit.
Machine: Apple M1 (8 cores), 8 GB RAM, macOS 26.6.2, Python 3.11.15. Run times were measured with nothing
else running. QAOA ran on a simulator and SQA on a classical computer, so neither result comes from quantum hardware.

---

## 4.1 The five factors

### Efficiency: complete-basket fill rate (Fig. `fill_rate.png`, `split_rate.png`)

| Tier | Exact ILP (λ = 1) | Exact, λ = 0 (no pairs) | Best-seller | SA (10 seeds) | SQA (10 seeds) | QAOA p = 1 (5 seeds) |
|---|---|---|---|---|---|---|
| Small | 62.0% | 62.0% | 62.0% | 62.0 ± 0.0% | 62.0 ± 0.0% | 61.8 ± 0.5% |
| Medium | 49.2% | 49.9% | 50.7%* | 46.8 ± 1.6% | 49.1 ± 0.6% | – |
| Large | 33.8% | 35.1% | 35.6%* | 25.2 ± 1.2% | 28.8 ± 1.4% | – |

\* infeasible: the best-seller rule leaves 2 (medium) and 13 (large) products stocked in no store, because every
store picks the same top sellers. Split-order rate = 1 − fill rate for every feasible plan.

* Among feasible plans that use co-purchase pairs, the exact ILP fills the most orders on every tier. On the large
  tier its plan fills 6,568 orders that SQA's best plan does not, against 4,239 the other way (McNemar, Holm-adjusted
  p = 4 × 10⁻¹¹⁰).
* SQA fills more orders than SA on the large tier (28.8% vs 25.2%, Mann-Whitney p_Holm = 0.009); on medium the
  difference (49.1% vs 46.8%) is not significant after correction (p_Holm = 0.085).

**RQ3: does modelling co-purchase raise the fill rate?** Not on these instances. With the same constraints, the
demand-only plan (λ = 0) fills more held-out orders than the co-purchase plan (λ = 1): 49.9% vs 49.2% on medium
(McNemar p_Holm = 0.002) and 35.1% vs 33.8% on large (p_Holm = 10⁻³³). The λ sweep (`rq3_lambda_fill.png`,
`results/rq3_lambda_sweep.csv`) shows why:

| Medium tier | 1-item orders (66%) | 2-item orders | 3+-item orders (11%) | All |
|---|---|---|---|---|
| λ = 0 | 60.9% | 35.3% | 14.2% | 49.9% |
| λ = 1 | 58.8% | 37.5% | 15.7% | 49.2% |

Pairs do what they are meant to do for multi-item baskets (+2.2 and +1.5 points), but they push out products
that are often bought alone, and single-item orders are 39–70% of orders. F counts an order with m candidate items
m + m(m−1)/2 times, whereas the fill rate counts it once, so maximising F over-weights large baskets. On the large tier
a small weight, λ = 0.1, ties λ = 0 (35.2% vs 35.1%, p = 0.052); larger λ lowers the fill rate steadily.
The answer to RQ3 does not depend on the solver: it is a property of the objective.

### Accuracy (Fig. `optimality_gap.png`, `success_probability_small.png`, `annealing_energy_*.png`)

| Tier | Method | Gap to exact (%) | Feasible share of samples | P(sample = optimum) |
|---|---|---|---|---|
| Small | SA | 0.00 ± 0.00 | 0.993 | 0.051 |
| Small | **SQA** | 0.00 ± 0.00 | **1.000** | **0.706** |
| Small | QAOA p = 1 / 2 / 3 | 0.26 / 0.91 / 1.33 | 0.063 / 0.046 / 0.054 | 1.2 / 0.9 / 1.0 × 10⁻⁴ |
| Small | CVaR-QAOA p = 3 | 0.55 | 0.040 | 0.8 × 10⁻⁴ |
| Small | Uniform random (control) | 2.39 ± 1.44 | 0.0085 | 1.5 × 10⁻⁵ |
| Medium | SA | 2.90 ± 1.04 | 0.931 | 0 |
| Medium | **SQA** | **0.47 ± 0.43** | **1.000** | 0.0002 |
| Large | SA | 22.21 ± 0.76 | 0.907 | 0 |
| Large | **SQA** | **10.45 ± 0.54** | **1.000** | 0 |

The exact ILP is the reference: it proves the optimum on small and medium. On large it stops at 600 s with a plan
within 1.56% of its upper bound.

* **SQA beats SA** on feasibility at every tier and on the gap at medium and large (Mann-Whitney, all p_Holm ≤ 0.009).
  On the small tier, one SQA sample is optimal with probability 0.71, against 0.05 for SA.
* **QAOA learns the constraints but not the objective.** Its probability of a feasible plan is 5–7× that of
  uniform guessing (0.046–0.063 vs 0.0085). However, the mean F of its feasible samples (0.628) equals uniform guessing (0.627).
  P(optimum) is about 5–8× uniform on average but varies 45-fold across seeds (6.6 × 10⁻⁶ to 3.0 × 10⁻⁴); 2 of the 15
  standard runs fall below uniform. With 5 seeds the smallest attainable Wilcoxon p is 0.0625, so the gain over random
  guessing is consistent in direction but not statistically proven. QAOA's best sample is close to the optimum
  mainly because 10,000 shots over only 65,536 bitstrings already contain good plans.
* Deeper circuits did not help: the gap grows from p = 1 to p = 3, because COBYLA stopped after 26–69 of its 300 allowed
  evaluations on a flat landscape (`qaoa_convergence_p*.png`). This repeats the parameter dependence reported for QAOA
  in Section 2 [25, 26].

### Computation time (Fig. `runtime_vs_size.png`, `anytime_large.png`)

| Tier | Exact ILP | SA | SQA | QAOA p = 1 / 2 / 3 |
|---|---|---|---|---|
| Small (run) | 0.05 s | 0.40 ± 0.01 s | 2.95 ± 0.41 s | 19.3 / 24.8 / 40.6 s |
| Small (time to optimum, 99%) | 0.05 s | 0.036 s | **0.011 s** | 79 / 393 / 726 s |
| Medium (run) | **0.09 s** | 1.48 ± 0.03 s | 8.93 ± 1.13 s | – |
| Large (run) | 601 s (limit) | **15.6 ± 0.1 s** | 83.8 ± 9.5 s | – |

* SA is 5–7× faster per run than SQA on every tier. Because SQA hits the optimum so much more often, its time to
  solution on the small tier is 3× shorter than SA's (0.011 vs 0.036 s).
* QAOA takes 7–14× longer than SQA per run on the small tier, and its time to solution is 4–5 orders of magnitude longer (79–726 s against 0.011 s).
* The ILP is the fastest method on small and medium, where it also proves optimality. On the large tier it hits its
  limit, but it is still better at every moment in time. Its first plan (F = 5.553 after 8.7 s) is better than every
  SA plan (F ≤ 4.45 after 15 s) and every SQA plan (F ≤ 5.05 after ~80 s).

### Velocity: re-planning time from new orders to a new plan (Fig. `velocity_stages.png`)

Mean of 3 cycles; each cycle drops the last 10% of each user's prior orders and re-runs the pipeline.

| Tier | Best-seller | Exact ILP | SA | SQA | QAOA p = 1 |
|---|---|---|---|---|---|
| Small | 12.5 s | 13.5 s | 12.9 s | 14.5 s | 38.0 s |
| Medium | 14.1 s | 14.6 s | 15.6 s | 22.1 s | – |
| Large | 16.0 s | 358.8 s | **31.7 s** | 97.3 s | – |

Loading the data (3.8 s) and re-estimating d and c (8.6–11.9 s) take 12–16 s for every method; building the QUBO
takes at most 0.01 s. On small and medium the solver makes no significant difference (Welch p_Holm ≥ 0.44). On large, SA
(31.7 s) and SQA (97.3 s) re-plan significantly faster than the ILP (358.8 s, p_Holm ≤ 0.013), but with worse plans.
On the main large instance, CBC's plan after 8.7 s was already better than every SA and SQA plan, so an ILP with a short time limit would re-plan in about the same time as SA and still give the better plan.

### Scale (Fig. `qaoa_scaling.png`, `runtime_vs_size.png` right panel)

| | Small | Medium | Large | Sweep (5 × 100) |
|---|---|---|---|---|
| QUBO variables (slack) | 16 (0) | 59 (29) | 425 (175) | 830 (330) |
| ILP variables (with linearisation) | 72 | 165 | 6,330 | 24,284 |
| QAOA statevector memory, 16 B × 2^V | 1 MB | 9.2 × 10¹⁸ B | 1.4 × 10¹²⁹ B | – |
| Largest tier solved | QAOA: small · SA, SQA: large and the 830-variable sweep · ILP: proves optimum up to 30 products (11 s), feasible plans beyond |

QAOA is limited by memory, not by the model. One evaluation takes 0.43 s at 16 qubits and 86 s at 22, a fitted growth
of 2^(1.12·q) (R² = 0.99); 8 GB of RAM ends simulation at about 28 qubits. As the sweep grows from 50 to 100 products,
the annealers' gap to the ILP widens (SA 26% → 37%, SQA 12% → 23%), while the ILP's own gap to its bound narrows
(1.6% → 0.14%).

---

## 4.2 Time and space complexity

S stores, n candidates, C capacity. QUBO variables V = S·n + S⌈log₂(C+1)⌉ + n⌈log₂S⌉ = Θ(S·n). Non-zero
couplings E = Θ(S·n² + n·S²): within a store every product pair is coupled by the co-purchase and capacity terms,
and across stores every product is coupled by coverage. R reads, T sweeps, L Trotter slices, p QAOA layers,
I optimiser iterations, M shots.

| Method | Time | Space | Reason | Measured on the sweep |
|---|---|---|---|---|
| Estimation of d, c (Layer 2) | O(U·K·21·iters + items + Σ_o b_o²) | O(S·n²) | k-means, one pass for d, one sparse product for c | 8.6–11.9 s, flat in n |
| QUBO build (Layer 3) | O(E) | O(E) | one entry per coupling | ≤ 0.01 s |
| Best-seller | O(S·n log n) | O(S·n) | sort d per store | < 1 ms |
| Exact ILP (branch and bound) | O(2^(S·n) · poly(S·n²)) worst case | O(S·n²) | DS-CAP extends the quadratic multiple knapsack problem (NP-hard); each node solves an LP with S·n²/2 linearisation variables | proof in 1.9 / 0.4 / 11 s at n = 10 / 20 / 30, time limit from n = 50 on |
| Simulated annealing | O(R·T·(V + E)) = O(R·T·S·n²) | O(V + E) | R·T sweeps of V flip proposals; an accepted flip updates ≈ n neighbours | time ∝ V^1.47 (R² = 0.99) |
| Simulated quantum annealing | O(R·T·L·(V + E)) | O(L·V + E) | the SA work on L coupled replicas | time ∝ V^1.40 (R² = 0.98), ≈ 5× SA |
| QAOA, statevector simulation | O(I·(p·(E + V)·2^V + M·V)) | O(2^V) | every gate touches all 2^V amplitudes | time ∝ 2^(1.12·V) (R² = 0.99) |
| QAOA, on quantum hardware | O(I·M·p·(E + V)) gates, depth O(p·(E + V)) | V qubits | polynomial per circuit; the unknown is how many I·M are needed when P(optimum) is small | 16 qubits: 64 two-qubit gates per layer, depth 25 / 36 / 47 for p = 1 / 2 / 3 |

The empirical exponents for SA and SQA (1.4–1.5 in V) lie below the O(V²) bound, because fewer flips are accepted as
the temperature falls. The ILP's time is capped by its limit, so a power-law fit to it is not meaningful. The jump from
11 s to the limit between 30 and 50 products is the exponential worst case showing.

---

## 4.3 Which approach performs better: the proof

Proof standard: two-sided tests at α = 0.05, Holm-corrected over the whole family of 65 tests
(`results/stats_tests.csv`). The tests are Mann-Whitney U between seeds of two solvers, McNemar's exact test on the
same held-out orders for two plans, Welch's t-test on velocity, and the one-sample Wilcoxon test for QAOA against
uniform sampling. The methodology (4.4) also sets the rule for claiming an advantage: a quantum method must beat the
best classical method on both quality and time.

| Factor | Best method | Best quantum method | Evidence |
|---|---|---|---|
| Efficiency | Exact ILP (classical) | SQA | Large: exact 33.8% vs SQA 28.8%, McNemar p_Holm = 4 × 10⁻¹¹⁰; small: all tie |
| Accuracy | Exact ILP (proved optimum on small and medium) | SQA | SQA vs SA: gap and feasibility, p_Holm ≤ 0.009 on every tier where they differ; QAOA vs SQA P(optimum): p_Holm = 0.029 |
| Computation time | Exact ILP (small, medium); SA (fastest heuristic) | SQA (time to solution, small) | SA vs SQA run time p_Holm = 0.009 on every tier; ILP's first large-tier plan at 8.7 s beats every annealer plan |
| Velocity | Tied on small and medium; SA on large | SQA | Large: SA 31.7 s, SQA 97.3 s, ILP 358.8 s (p_Holm ≤ 0.013) |
| Scale | SA and SQA (830 variables), ILP for plans | SQA | QAOA limited to 16 qubits by 2^V memory |

**Verdict.** On these instances, classical methods perform best on all five factors. The exact ILP gives the best
plans and, on small and medium, the fastest. No quantum method beats the best classical method on both quality and
time, so no quantum advantage is claimed.

The quantum-inspired method still matters. **SQA is the strongest QUBO solver.** It beats its classical counterpart SA
on accuracy and feasibility at every tier with significance, and it reaches the small-tier optimum 3× faster, at
5–7× SA's run time. Gate-based **QAOA**, simulated without noise, learns the constraints (5–7× the feasible
share of random guessing) but not the objective, and it costs 7–14× more run time than SQA, and 4–5 orders of magnitude more time to reach the optimum.

---

## 4.4 How the research gaps of Section 2.3 are addressed

| Gap (Section 2.3) | Studies | What Q-PAIR does | What the results show |
|---|---|---|---|
| **Efficiency**: no model stocks co-purchased products together across several stores | [17–24]; only [23, 24] decide stock, [23] keeps basket pairs outside the stocking model | Puts pairs c[s,k,l] directly in a multi-store stocking objective, as a QUBO, and measures the complete-basket fill rate on held-out orders | Pairs raise the fill rate of 2- and 3+-item orders (medium +2.2 and +1.5 points) but lower it overall (−0.7 points), because single-item orders dominate. This is the first measured evidence of where a pairwise objective helps and where it does not. |
| **Accuracy**: about 70% forecast accuracy [22], synthetic data [23], QAOA sensitive to parameters [25, 26] | [22, 23, 25, 26] | Real Instacart orders with a temporal hold-out; exact optimum as ground truth; 10 or 5 seeds per solver; infeasible results reported | Gaps are measured against a proved optimum (small, medium) or a bound (large, 1.56%). QAOA's P(optimum) varies 45-fold across seeds, and its gap grows with depth, quantifying the sensitivity [25, 26] reported. |
| **Speed**: exact solvers slow sharply and hit time limits [31]; fast re-planning is needed | [18, 21, 31] | Times every solver and the whole re-planning cycle (velocity), with a scaling sweep to 830 variables | CBC proves the optimum in ≤ 11 s up to 30 products, then reaches its limit (the effect seen in [31]). The annealers stay within 0.4–84 s per run but lose quality. Re-planning is dominated by data processing (12–16 s) except for the large ILP. |
| **Computation time and scale**: gate-based studies stop at 15–21 qubits [25, 26]; hybrid solvers are opaque and often uncompared [28–30]; no quantum study of retail or quick commerce | [25–31] | Open-source QAOA and SQA on the same QUBO as the classical baselines; the exact memory and time cost of QAOA measured to 22 qubits; code, seeds and machine published | QAOA's cost is measured as 2^(1.12·q), which explains the 15–21-qubit ceiling. SQA reaches 425 variables (830 in the sweep) reproducibly. Every quantum result is compared with exact and heuristic baselines and significance tests, which closes the "no classical comparison" gap of [28–30]. This is the first quantum study of quick-commerce assortment. |

RQ1 (constraint encoding) is answered in passing. The equality encoding without slack (small tier) reaches 99.5%
feasible SA samples at a penalty of 0.2 × base. The slack-based inequality encoding needs a larger penalty on medium
(0.5 × base for 95%) and never reaches 95% on large (best 94%). SA's feasible share in the main runs falls from 99.3%
to 93.1% to 90.7%, while SQA stays at 100% on every tier. This matches the observation in [31] that penalty weights
tuned on small instances do not carry over to large ones.

---

## 4.5 Errors encountered (summary of `results/errors.md`)

The log records 23 problems, each with the change it led to. The main ones were: penalties too small (infeasible
ground state) and too large (objective drowned out); the large tier never reaching 95% feasibility; QAOA running out of
memory when a statevector was built from an untranspiled ansatz; COBYLA stopping early on a shot-noisy objective; the
Ising offset missing from the QAOA energy trace; a signed, rounded CBC gap; best-seller plans that break coverage; and
run times inflated by solvers sharing the CPU, fixed by re-timing each solver alone.

## 4.6 Limitations

QAOA was simulated without noise and SQA ran on a CPU, so neither says how quantum hardware would perform. The ILP had
a 600 s limit on the large tier. Annealer settings were fixed by the methodology (1,000 sweeps, no post-processing);
more sweeps or a repair step could narrow their large-tier gap. The pair weight was fixed at λ = 1 in the main runs.
**One open discrepancy:** methodology 3.3 folds staple pairs into the demand score (d′ = d + Σ c(k, staple)), but
`src/preprocess.py` follows the execution guide, which does not; the instances were built without this folding.

## Conclusion (draft, Section 5)

On real Instacart orders, the exact ILP gave the best stocking plans. SQA was the strongest QUBO solver, clearly ahead
of classical simulated annealing in accuracy and feasibility. QAOA learned the constraints but stayed close to random
guessing on the 16-qubit tier, at a cost that doubles with every qubit. The QUBO is ready for larger, less noisy
hardware without being reformulated. Future work: run it on IBM and D-Wave devices, and use a basket-level objective
that raises the fill rate of all orders, not only multi-item ones.

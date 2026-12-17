"""Control for QAOA: draw the same number of bitstrings (10,000) uniformly at random over the
16 QUBO variables of the small tier and keep the best feasible plan.

If QAOA's best sample is no better than this, the circuit has not learned anything that plain
random guessing would not find. Same seeds as QAOA (0-4).

Run alone:  .venv/bin/python src/solvers/random_baseline.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from qubo import build_qubo, load_instance
from results import exact_reference, record_run, time_to_solution
from solvers.annealing import batch_evaluate, penalties

SHOTS = 10_000


def run_one(seed, tier="small"):
    inst = load_instance(tier)
    lam, P1, P2 = penalties(tier)
    _, var_index, _ = build_qubo(inst, lam, P1, P2)
    n = len(var_index)
    t0 = time.perf_counter()
    X = np.random.default_rng(seed).integers(0, 2, size=(SHOTS, n), dtype=np.int8)
    feas, F = batch_evaluate(X, inst, lam)
    best = int(np.flatnonzero(feas)[np.argmax(F[feas])]) if feas.any() else 0
    runtime = time.perf_counter() - t0
    S, k = len(inst["stores"]), len(inst["products"])
    xb = X[best, : S * k].reshape(S, k)
    plan = {s: [int(j) for j in np.flatnonzero(xb[s])] for s in range(S)}
    ref = exact_reference(tier)
    # exact probabilities of uniform sampling: count optimal and feasible bitstrings
    bits = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1).astype(np.int8)
    all_feas, all_F = batch_evaluate(bits, inst, lam)
    p_opt = float((all_feas & np.isclose(all_F, ref["F"], atol=1e-9)).mean())
    row = record_run(tier, "random", seed, f"uniform;shots={SHOTS}", inst, plan, runtime, lam=lam, n_vars=n,
                     feasible_share=float(all_feas.mean()), p_opt=p_opt, time_per_read_s=runtime / SHOTS,
                     tts_s=time_to_solution(runtime / SHOTS, p_opt),
                     notes=f"sample_feasible_share={feas.mean():.4f}; expected_F_feasible={all_F[all_feas].mean():.4f}")
    print(f"[random] seed {seed}: best F={row['F']:.4f} gap={row['optimality_gap_pct']:.2f}% P(opt)={p_opt:.2e}")
    return row


if __name__ == "__main__":
    for s in range(5):
        run_one(s)

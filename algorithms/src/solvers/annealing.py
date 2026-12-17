"""Step 7: simulated annealing (SA) and simulated quantum annealing (SQA) with OpenJij.

Both read the same QUBO from qubo.py with the penalty weights chosen in step 5.
SA:  openjij.SASampler,  num_reads=1000, num_sweeps=1000
SQA: openjij.SQASampler, num_reads=1000, num_sweeps=1000, trotter in {4, 8, 16} tried on the
     small tier, best kept for all tiers (saved in results/sqa_trotter.json)

Run alone:  .venv/bin/python src/solvers/annealing.py --tier all --seeds 0-9
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import openjij as oj
import pandas as pd

from qubo import ROOT, build_qubo, load_instance, n_store_vars
from results import exact_reference, record_run, time_to_solution

NUM_READS = 1000
NUM_SWEEPS = 1000
TROTTER_GRID = [4, 8, 16]


def penalties(tier):
    pc = json.load(open(ROOT / "results" / "penalty_choice.json"))[tier]
    return pc["lambda"], pc["P1"], pc["P2"]


def sample(Q, n_vars, solver, seed, trotter=8, num_reads=NUM_READS, num_sweeps=NUM_SWEEPS):
    """Return (samples as an (R, n_vars) 0/1 array, QUBO energies without offset, runtime)."""
    if solver == "sa":
        sampler, kw = oj.SASampler(), {}
    else:
        sampler, kw = oj.SQASampler(), {"trotter": trotter}
    t0 = time.perf_counter()
    resp = sampler.sample_qubo(Q, num_reads=num_reads, num_sweeps=num_sweeps, seed=seed, **kw)
    runtime = time.perf_counter() - t0
    X = np.zeros((len(resp.record.sample), n_vars), dtype=np.int8)
    X[:, list(resp.variables)] = resp.record.sample
    return X, np.asarray(resp.record.energy, dtype=float), runtime


def batch_evaluate(X, instance, lam=1.0):
    """Vectorised feasibility and F for many samples at once."""
    S, n = len(instance["stores"]), len(instance["products"])
    x = X[:, : S * n].reshape(-1, S, n).astype(float)
    held = x.sum(axis=2)
    C = np.array(instance["capacity"])
    cap_ok = (held == C).all(axis=1) if instance["capacity_mode"] == "exact" else (held <= C).all(axis=1)
    cov_ok = (x.sum(axis=1) >= 1).all(axis=1)
    d = np.array(instance["d"])
    c = np.triu(lam * np.array(instance["c"]), 1)
    F = np.einsum("rsk,sk->r", x, d) + np.einsum("rsk,skl,rsl->r", x, c, x)
    return cap_ok & cov_ok, F


def run_one(tier, solver, seed, trotter=8, save_samples=True, record=True, num_reads=NUM_READS):
    inst = load_instance(tier)
    lam, P1, P2 = penalties(tier)
    Q, var_index, offset = build_qubo(inst, lam, P1, P2)
    n_vars = len(var_index)
    X, E, runtime = sample(Q, n_vars, solver, seed, trotter, num_reads=num_reads)
    E = E + offset
    feas, F = batch_evaluate(X, inst, lam)

    ref = exact_reference(tier)
    F_opt = ref["F"] if ref else None
    if feas.any():
        best = int(np.flatnonzero(feas)[np.argmax(F[feas])])
    else:  # report the lowest-energy (infeasible) sample rather than dropping the run
        best = int(np.argmin(E))
    S, n = len(inst["stores"]), len(inst["products"])
    xb = X[best, : S * n].reshape(S, n)
    plan = {s: [int(k) for k in np.flatnonzero(xb[s])] for s in range(S)}

    p_opt = float(np.mean(feas & np.isclose(F, F_opt, rtol=0, atol=1e-9))) if F_opt is not None else None
    t_read = runtime / len(X)
    tts = time_to_solution(t_read, p_opt)
    if save_samples:
        out = ROOT / "results" / "samples"
        out.mkdir(exist_ok=True)
        pd.DataFrame({"energy": E, "feasible": feas, "F": F}).to_csv(out / f"samples_{tier}_{solver}_{seed}.csv", index=False)
    params = f"reads={len(X)};sweeps={NUM_SWEEPS}" + (f";trotter={trotter}" if solver == "sqa" else "") + f";P1={P1};P2={P2}"
    if not record:
        return {"F": float(F[best]), "feasible_share": float(feas.mean()), "p_opt": p_opt, "runtime_s": runtime}
    row = record_run(tier, solver, seed, params, inst, plan, runtime, lam=lam, n_vars=n_vars,
                     n_slack=n_vars - n_store_vars(inst), qubo_energy=float(E[best]),
                     feasible_share=float(feas.mean()), p_opt=p_opt, time_per_read_s=t_read, tts_s=tts)
    print(f"[{solver}] {tier} seed {seed}: F={row['F']:.4f} gap={row['optimality_gap_pct']}% "
          f"feasible={feas.mean():.3f} p_opt={p_opt} time={runtime:.2f}s fill={row['fill_rate']:.4f}")
    return row


def tune_trotter(seeds=range(10)):
    """Try trotter 4, 8, 16 on the small and medium tiers; keep the one with the best mean gap, then the
    highest mean probability of the optimum, then the shortest run time."""
    rows = []
    for tr in TROTTER_GRID:
        for tier in ["small", "medium"]:
            for seed in seeds:
                r = run_one(tier, "sqa", seed, trotter=tr, save_samples=False, record=False)
                ref = exact_reference(tier)["F"]
                rows.append({"trotter": tr, "tier": tier, "seed": seed, "gap_pct": (ref - r["F"]) / ref * 100,
                             "p_opt": r["p_opt"], "feasible_share": r["feasible_share"], "runtime_s": r["runtime_s"]})
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "sqa_trotter_tuning.csv", index=False)
    summary = df.groupby("trotter")[["gap_pct", "p_opt", "feasible_share", "runtime_s"]].mean()
    print(summary)
    best = summary.sort_values(["gap_pct", "p_opt", "runtime_s"], ascending=[True, False, True]).index[0]
    json.dump({"trotter": int(best), "summary": summary.reset_index().to_dict("records")},
              open(ROOT / "results" / "sqa_trotter.json", "w"), indent=2)
    print(f"chosen trotter = {best}")
    return int(best)


def chosen_trotter():
    path = ROOT / "results" / "sqa_trotter.json"
    return json.load(open(path))["trotter"] if path.exists() else tune_trotter()


def parse_seeds(text):
    if "-" in text:
        a, b = text.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(s) for s in text.split(",")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="all")
    ap.add_argument("--solver", default="both", choices=["sa", "sqa", "both"])
    ap.add_argument("--seeds", default="0-9")
    a = ap.parse_args()
    tiers = ["small", "medium", "large"] if a.tier == "all" else [a.tier]
    solvers = ["sa", "sqa"] if a.solver == "both" else [a.solver]
    tr = chosen_trotter() if "sqa" in solvers else None
    for t in tiers:
        for s in solvers:
            for seed in parse_seeds(a.seeds):
                run_one(t, s, seed, trotter=tr)

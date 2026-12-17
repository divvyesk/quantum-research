"""Step 10: velocity, the time from new order data to a new plan for every store.

A re-planning cycle is simulated by dropping the last 10% of each user's prior orders, then
  load     read the raw CSVs and drop the last 10% of prior orders
  estimate re-estimate d and c (catchments kept: a store's customers do not change overnight)
  qubo     rebuild the QUBO with the tier's chosen penalties
  solve    run the solver with its normal settings (QAOA: p = 1, seed 0, small tier only)
  decode_eval decode the plan, check constraints and evaluate on the held-out orders
Each tier is run 3 times; results/velocity.csv holds every run, and the mean is reported.
The load and estimate stages are shared by all solvers within one run and counted for each.

Run:  .venv/bin/python src/velocity.py [--runs 3]
"""

import argparse
import json
import time

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

import preprocess as pp
from evaluate import evaluate
from qubo import ROOT, build_qubo, check_feasible, load_instance
from solvers.annealing import batch_evaluate, chosen_trotter, penalties, sample
from solvers.bestseller import solve_bestseller
from solvers.exact import TIME_LIMIT, solve_exact

TIERS = ["small", "medium", "large"]


def drop_last_10pct(data):
    po = data["prior_orders"]
    n_user = po.groupby("user_id")["order_number"].transform("max")
    keep = po["order_number"] <= np.floor(0.9 * n_user)
    kept_orders = po[keep]
    items = data["prior_items"][data["prior_items"]["order_id"].isin(kept_orders["order_id"])]
    return kept_orders, items


def plan_from_sample(X, E, inst, lam):
    feas, F = batch_evaluate(X, inst, lam)
    best = int(np.flatnonzero(feas)[np.argmax(F[feas])]) if feas.any() else int(np.argmin(E))
    S, n = len(inst["stores"]), len(inst["products"])
    xb = X[best, : S * n].reshape(S, n)
    return {s: [int(k) for k in np.flatnonzero(xb[s])] for s in range(S)}


def solve(solver, tier, inst, lam, P1, P2, Q, n_vars, trotter):
    if solver == "exact":
        return solve_exact(inst, lam, TIME_LIMIT[tier])["plan"], None
    if solver == "bestseller":
        return solve_bestseller(inst), None
    if solver in ("sa", "sqa"):
        X, E, _ = sample(Q, n_vars, solver, seed=0, trotter=trotter)
        return X, E
    if solver == "qaoa_p1":
        from solvers.qaoa import MAXITER, SHOTS, quadratic_program
        from qiskit.primitives import StatevectorSampler
        from qiskit_optimization.algorithms import MinimumEigenOptimizer
        from qiskit_optimization.minimum_eigensolvers import QAOA
        from qiskit_optimization.optimizers import COBYLA
        qp = quadratic_program(Q[0], Q[1], n_vars)
        qaoa = QAOA(StatevectorSampler(default_shots=SHOTS, seed=0), COBYLA(maxiter=MAXITER), reps=1,
                    initial_point=np.random.default_rng(0).uniform(0, np.pi, 2))
        res = MinimumEigenOptimizer(qaoa).solve(qp)
        X = np.array([s.x for s in res.samples], dtype=np.int8)
        E = np.array([s.fval for s in res.samples])
        return X, E
    raise ValueError(solver)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    args = ap.parse_args()
    trotter = chosen_trotter()
    rows = []
    for run in range(args.runs):
        t0 = time.perf_counter()
        data = pp.load_raw()
        prior_orders, prior_items = drop_last_10pct(data)
        t_load = time.perf_counter() - t0
        X_dept = pp.department_shares(data)
        for tier in TIERS:
            t1 = time.perf_counter()
            S = pp.TIERS[tier]["n_stores"]
            labels = KMeans(n_clusters=S, random_state=pp.SEED, n_init=10).fit_predict(X_dept)
            inst = pp.build_instance(data, tier, labels=labels, prior_items=prior_items, prior_orders=prior_orders)
            t_est = time.perf_counter() - t1

            lam, P1, P2 = penalties(tier)
            t2 = time.perf_counter()
            Q, var_index, offset = build_qubo(inst, lam, P1, P2)
            t_qubo = time.perf_counter() - t2
            n_vars = len(var_index)

            solvers = ["exact", "bestseller", "sa", "sqa"] + (["qaoa_p1"] if tier == "small" else [])
            for solver in solvers:
                t3 = time.perf_counter()
                qarg = (Q, offset) if solver == "qaoa_p1" else Q
                out, E = solve(solver, tier, inst, lam, P1, P2, qarg, n_vars, trotter)
                t_solve = time.perf_counter() - t3
                t4 = time.perf_counter()
                plan = out if E is None else plan_from_sample(out, E, inst, lam)
                feasible, _ = check_feasible(plan, inst)
                ev = evaluate(plan, inst)
                t_dec = time.perf_counter() - t4
                uses_qubo = solver in ("sa", "sqa", "qaoa_p1")
                total = t_load + t_est + (t_qubo if uses_qubo else 0.0) + t_solve + t_dec
                rows.append({"run": run, "tier": tier, "solver": solver, "t_load_s": t_load, "t_estimate_s": t_est,
                             "t_qubo_s": t_qubo if uses_qubo else 0.0, "t_solve_s": t_solve,
                             "t_decode_eval_s": t_dec, "t_total_s": total, "feasible": feasible,
                             "fill_rate": ev["fill_rate"]})
                print(f"run {run} {tier:6} {solver:10} total {total:7.2f}s (solve {t_solve:.2f}s) "
                      f"feasible={feasible} fill={ev['fill_rate']:.4f}", flush=True)
                pd.DataFrame(rows).to_csv(ROOT / "results" / "velocity.csv", index=False)

    df = pd.DataFrame(rows)
    mean = df.groupby(["tier", "solver"]).agg(
        t_load_s=("t_load_s", "mean"), t_estimate_s=("t_estimate_s", "mean"), t_qubo_s=("t_qubo_s", "mean"),
        t_solve_s=("t_solve_s", "mean"), t_decode_eval_s=("t_decode_eval_s", "mean"),
        t_total_mean_s=("t_total_s", "mean"), t_total_sd_s=("t_total_s", "std")).reset_index()
    mean.to_csv(ROOT / "results" / "velocity_summary.csv", index=False)
    print(mean.to_string(index=False))


if __name__ == "__main__":
    main()

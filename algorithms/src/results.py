"""Shared helpers: append one row per solver run to results/results.csv and save the plan.

Every solver calls record_run(). The plan is saved to results/plans/ so that the statistics
step can re-evaluate it order by order (McNemar test) without re-running the solver.
"""

import csv
import json
import math
from datetime import datetime
from pathlib import Path

from evaluate import evaluate
from qubo import ROOT, check_feasible, objective_F

RESULTS = ROOT / "results" / "results.csv"
PLANS = ROOT / "results" / "plans"
COLUMNS = ["timestamp", "tier", "solver", "seed", "params", "n_vars", "n_slack", "F", "qubo_energy",
           "feasible", "feasible_share", "p_opt", "optimality_gap_pct", "fill_rate", "split_rate",
           "unfillable_rate", "runtime_s", "time_per_read_s", "tts_s", "notes"]


def exact_reference(tier):
    """F of the exact ILP for this tier (lambda = 1), or None if it has not been run yet."""
    path = ROOT / "results" / "exact_reference.json"
    if not path.exists():
        return None
    return json.load(open(path)).get(tier)


def gap_pct(F, tier):
    ref = exact_reference(tier)
    if ref is None or F is None or (isinstance(F, float) and math.isnan(F)):
        return None
    return (ref["F"] - F) / ref["F"] * 100


def time_to_solution(t_read, p_opt, target=0.99):
    """Time to find the optimum with 99% confidence: t_read * ln(1 - 0.99) / ln(1 - p_opt)."""
    if p_opt is None or p_opt <= 0:
        return math.inf
    if p_opt >= 1:
        return t_read
    return t_read * math.log(1 - target) / math.log(1 - p_opt)


def record_run(tier, solver, seed, params, instance, plan, runtime_s, lam=1.0, n_vars=None, n_slack=0,
               qubo_energy=None, feasible_share=None, p_opt=None, time_per_read_s=None, tts_s=None, notes=""):
    """Evaluate the plan, append a row to results.csv, save the plan, and return the row."""
    feasible, reasons = check_feasible(plan, instance)
    F = objective_F(plan, instance, lam)
    ev = evaluate(plan, instance)
    if reasons:
        notes = (notes + "; " if notes else "") + "infeasible: " + ", ".join(reasons)
    row = {
        "timestamp": datetime.now().isoformat(timespec="seconds"), "tier": tier, "solver": solver, "seed": seed,
        "params": params, "n_vars": n_vars, "n_slack": n_slack, "F": F, "qubo_energy": qubo_energy,
        "feasible": feasible, "feasible_share": feasible_share, "p_opt": p_opt,
        "optimality_gap_pct": gap_pct(F, tier) if lam == 1.0 else None,
        "fill_rate": ev["fill_rate"], "split_rate": ev["split_rate"], "unfillable_rate": ev["unfillable_rate"],
        "runtime_s": runtime_s, "time_per_read_s": time_per_read_s, "tts_s": tts_s, "notes": notes,
    }
    RESULTS.parent.mkdir(exist_ok=True)
    new = not RESULTS.exists()
    with open(RESULTS, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        w.writerow(row)
    PLANS.mkdir(exist_ok=True)
    with open(PLANS / f"{tier}_{solver}_{seed}.json", "w") as f:
        json.dump({str(s): ks for s, ks in plan.items()}, f)
    return row

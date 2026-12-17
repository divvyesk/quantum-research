"""Step 6a: exact integer programming on the ORIGINAL model (not the QUBO), with PuLP + CBC.

The quadratic term is linearised with w[s,k,l] <= x[s,k], w[s,k,l] <= x[s,l] for every pair with
c[s,k,l] > 0. Because the objective is maximised and c >= 0, these two constraints are enough.

Run alone:  .venv/bin/python src/solvers/exact.py --tier all
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pulp

from qubo import ROOT, load_instance
from results import record_run

TIME_LIMIT = {"small": 600, "medium": 600, "large": 600}


def parse_cbc_gap(log_path):
    """Relative gap (bound - incumbent) / incumbent in %, from CBC's last 'best possible' line.

    CBC's own 'Gap:' line is signed (negative for maximisation) and rounded to 2 decimals,
    so the gap is recomputed from the incumbent and the bound instead.
    """
    text = Path(log_path).read_text(errors="ignore")
    m = re.findall(r"best objective (-?[0-9.eE+-]+) \(best possible (-?[0-9.eE+-]+)\)", text)
    if not m:
        return None
    obj, bound = (abs(float(v)) for v in m[-1])
    return (bound - obj) / obj * 100


def bound_from_log(log_path):
    m = re.findall(r"best possible (-?[0-9.eE+-]+)", Path(log_path).read_text(errors="ignore"))
    return abs(float(m[-1])) if m else None


def solve_exact(instance, lam=1.0, time_limit=600, log_path=None):
    d = np.array(instance["d"])
    c = lam * np.array(instance["c"])
    S, n = d.shape
    C = instance["capacity"]

    prob = pulp.LpProblem("DS_CAP", pulp.LpMaximize)
    x = {(s, k): pulp.LpVariable(f"x_{s}_{k}", cat="Binary") for s in range(S) for k in range(n)}
    w = {(s, k, l): pulp.LpVariable(f"w_{s}_{k}_{l}", cat="Binary")
         for s in range(S) for k in range(n) for l in range(k + 1, n) if c[s, k, l] > 0}

    prob += (pulp.lpSum(d[s, k] * x[s, k] for s in range(S) for k in range(n))
             + pulp.lpSum(c[s, k, l] * w[s, k, l] for (s, k, l) in w))
    for (s, k, l), v in w.items():
        prob += v <= x[s, k]
        prob += v <= x[s, l]
    for s in range(S):
        held = pulp.lpSum(x[s, k] for k in range(n))
        prob += (held == C[s]) if instance["capacity_mode"] == "exact" else (held <= C[s])
    for k in range(n):
        prob += pulp.lpSum(x[s, k] for s in range(S)) >= 1

    solver = pulp.PULP_CBC_CMD(msg=log_path is not None, timeLimit=time_limit, logPath=str(log_path) if log_path else None)
    t0 = time.perf_counter()
    prob.solve(solver)
    runtime = time.perf_counter() - t0

    plan = {s: [k for k in range(n) if (x[s, k].value() or 0) > 0.5] for s in range(S)}
    # sol_status 1 = optimal, 2 = feasible solution found but not proven optimal (time limit)
    status = {1: "optimal", 2: "time_limit_feasible"}.get(prob.sol_status, pulp.LpStatus[prob.status])
    gap = 0.0 if status == "optimal" else (parse_cbc_gap(log_path) if log_path else None)
    n_ilp_vars = len(x) + len(w)
    return {"plan": plan, "F": float(pulp.value(prob.objective)), "status": status, "gap_pct": gap,
            "runtime_s": runtime, "n_ilp_vars": n_ilp_vars, "n_constraints": len(prob.constraints)}


def run(tier, lam=1.0, solver_name="exact"):
    inst = load_instance(tier)
    log = ROOT / "results" / f"exact_{tier}{'' if lam == 1.0 else '_lambda' + str(lam)}_cbc_log.txt"
    out = solve_exact(inst, lam, TIME_LIMIT[tier], log_path=log)
    if lam == 1.0:  # write the reference first, so this row's own gap is computed against it
        ref_path = ROOT / "results" / "exact_reference.json"
        ref = json.load(open(ref_path)) if ref_path.exists() else {}
        ref[tier] = {"F": out["F"], "status": out["status"], "gap_pct": out["gap_pct"],
                     "upper_bound": bound_from_log(log) if out["status"] != "optimal" else out["F"],
                     "runtime_s": out["runtime_s"], "plan": {str(s): v for s, v in out["plan"].items()}}
        json.dump(ref, open(ref_path, "w"), indent=2)
    notes = f"status={out['status']}; cbc_gap_pct={out['gap_pct']}; ilp_vars={out['n_ilp_vars']}; constraints={out['n_constraints']}"
    row = record_run(tier, solver_name, 0, f"lambda={lam};time_limit={TIME_LIMIT[tier]}", inst, out["plan"],
                     out["runtime_s"], lam=1.0, n_vars=out["n_ilp_vars"], notes=notes)
    print(f"[{solver_name}] {tier}: F={out['F']:.4f} status={out['status']} gap={out['gap_pct']} "
          f"time={out['runtime_s']:.2f}s fill={row['fill_rate']:.4f}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="all")
    ap.add_argument("--lam", type=float, default=1.0)
    a = ap.parse_args()
    for t in (["small", "medium", "large"] if a.tier == "all" else [a.tier]):
        run(t, a.lam, "exact" if a.lam == 1.0 else f"exact_lambda{a.lam:g}")

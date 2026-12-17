"""Step 6b: best-seller rule. Each store stocks its C_s candidates with the highest d[s,k],
ignoring co-purchase and the coverage constraint (that is what a store does without optimisation).

Run alone:  .venv/bin/python src/solvers/bestseller.py --tier all
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from qubo import load_instance
from results import record_run


def solve_bestseller(instance):
    d = np.array(instance["d"])
    plan = {}
    for s in range(d.shape[0]):
        order = np.argsort(-d[s], kind="stable")
        plan[s] = sorted(int(k) for k in order[: instance["capacity"][s]])
    return plan


def run(tier):
    inst = load_instance(tier)
    t0 = time.perf_counter()
    plan = solve_bestseller(inst)
    dt = time.perf_counter() - t0
    row = record_run(tier, "bestseller", 0, "top C_s by d", inst, plan, dt, n_vars=0)
    print(f"[bestseller] {tier}: F={row['F']:.4f} feasible={row['feasible']} fill={row['fill_rate']:.4f} {row['notes']}")
    return plan


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="all")
    a = ap.parse_args()
    for t in (["small", "medium", "large"] if a.tier == "all" else [a.tier]):
        run(t)

"""Step 11: run steps 6-10 (plus the scaling experiment and the statistics) for all tiers in order.

Run:  .venv/bin/python src/run_all.py [--fresh] [--skip velocity,scaling,...]
--fresh deletes results/results.csv and the exact reference first, so every row comes from this run.
Steps 4-5 (preprocess.py, check_qubo.py) are prerequisites; this script stops if their outputs are missing.
"""

import argparse
import subprocess
import sys
import time

from qubo import ROOT

PY = sys.executable
REQUIRED = [ROOT / "data" / "instances" / f"{t}.json" for t in ("small", "medium", "large")] + \
           [ROOT / "results" / "penalty_choice.json"]

STEPS = [
    ("exact", ["src/solvers/exact.py", "--tier", "all"]),
    ("exact_lambda0", ["src/solvers/exact.py", "--tier", "all", "--lam", "0"]),
    ("bestseller", ["src/solvers/bestseller.py", "--tier", "all"]),
    ("random", ["src/solvers/random_baseline.py"]),
    ("annealing", ["src/solvers/annealing.py", "--tier", "all", "--seeds", "0-9"]),
    ("qaoa", ["src/solvers/qaoa.py", "--reps", "1,2,3", "--seeds", "0-4"]),
    ("qaoa_cvar", ["src/solvers/qaoa.py", "--reps", "3", "--seeds", "0-4", "--aggregation", "0.1"]),
    ("rq3", ["src/rq3_analysis.py"]),
    ("velocity", ["src/velocity.py", "--runs", "3"]),
    ("scaling", ["src/scaling.py"]),
    ("figures", ["src/make_figures.py"]),
    ("stats", ["src/stats_tests.py"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--skip", default="")
    a = ap.parse_args()
    missing = [str(p.relative_to(ROOT)) for p in REQUIRED if not p.exists()]
    if missing:
        sys.exit(f"Missing inputs: {', '.join(missing)}. Run src/preprocess.py --tier all and src/check_qubo.py first.")
    if a.fresh:
        for p in [ROOT / "results" / "results.csv", ROOT / "results" / "exact_reference.json"]:
            p.unlink(missing_ok=True)
    skip = set(filter(None, a.skip.split(",")))
    t_all = time.perf_counter()
    for name, cmd in STEPS:
        if name in skip:
            print(f"--- skip {name}")
            continue
        print(f"\n=== {name}: {' '.join(cmd)}", flush=True)
        t0 = time.perf_counter()
        r = subprocess.run([PY, *cmd], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(f"step {name} failed with exit code {r.returncode}")
        print(f"=== {name} done in {time.perf_counter() - t0:.1f} s", flush=True)
    print(f"\nAll steps done in {time.perf_counter() - t_all:.1f} s")


if __name__ == "__main__":
    main()

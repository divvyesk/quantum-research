"""Scaling experiment (scale factor and empirical Big O). Not one of the three paper tiers.

Part A, annealers and exact ILP: 5 stores x n candidates, n in {10, 20, 30, 50, 75, 100},
  C_s = 0.4 n (at most), penalty P = 0.1 x base (the large tier's choice, no new sweep).
  SA and SQA: 100 reads, 1000 sweeps, seeds 0-2 (time per read is what scales).
  Exact: CBC with a 300 s limit; its incumbent is the reference for the gap.
Part B, QAOA simulation cost: 2 stores x n candidates, n in {3, ..., 11} -> 6 to 22 qubits.
  Time of one p = 1 circuit evaluation (statevector + 10,000 shots, as in step 8) and the
  statevector memory 16 bytes x 2^qubits.

Writes results/scaling.csv and results/scaling_qaoa.csv.
Run:  .venv/bin/python src/scaling.py [--part A|B|both]
"""

import argparse
import time

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

import preprocess as pp
from qubo import ROOT, build_qubo, penalty_base
from solvers.annealing import batch_evaluate, chosen_trotter, sample
from solvers.exact import solve_exact

SIZES_A = [10, 20, 30, 50, 75, 100]
SIZES_B = [3, 4, 5, 6, 7, 8, 9, 10, 11]
SEEDS = [0, 1, 2]
READS = 100
P_MULT = 0.1
EXACT_LIMIT = 300


def make_instances(data, X_dept, S, sizes, cap_fn, mode):
    labels = KMeans(n_clusters=S, random_state=pp.SEED, n_init=10).fit_predict(X_dept)
    ranking = pp.rank_products(data["prior_items"])
    out = {}
    for n in sizes:
        name = f"scale_S{S}_n{n}"
        pp.TIERS[name] = {"n_stores": S, "n_candidates": n, "capacity": cap_fn(n), "capacity_mode": mode}
        out[n] = pp.build_instance(data, name, labels=labels, ranking=ranking)
    return out


def part_a(data, X_dept):
    trotter = chosen_trotter()
    insts = make_instances(data, X_dept, 5, SIZES_A, lambda n: int(round(0.4 * n)), "max")
    log_dir = ROOT / "results" / "scaling_logs"
    log_dir.mkdir(exist_ok=True)
    rows = []
    for n, inst in insts.items():
        ex = solve_exact(inst, 1.0, EXACT_LIMIT, log_path=log_dir / f"exact_n{n}.txt")
        rows.append({"n_products": n, "solver": "exact", "seed": 0, "n_vars": ex["n_ilp_vars"],
                     "runtime_s": ex["runtime_s"], "F": ex["F"], "feasible_share": 1.0, "status": ex["status"],
                     "gap_vs_exact_pct": 0.0, "cbc_gap_pct": ex["gap_pct"]})
        print(f"n={n:3} exact  {ex['runtime_s']:8.2f}s F={ex['F']:.4f} {ex['status']} gap={ex['gap_pct']}", flush=True)
        P = P_MULT * penalty_base(inst)
        Q, vi, off = build_qubo(inst, 1.0, P, P)
        for solver in ["sa", "sqa"]:
            for seed in SEEDS:
                X, E, rt = sample(Q, len(vi), solver, seed, trotter, num_reads=READS)
                feas, F = batch_evaluate(X, inst)
                bestF = float(F[feas].max()) if feas.any() else float("nan")
                rows.append({"n_products": n, "solver": solver, "seed": seed, "n_vars": len(vi), "runtime_s": rt,
                             "F": bestF, "feasible_share": float(feas.mean()), "status": "",
                             "gap_vs_exact_pct": (ex["F"] - bestF) / ex["F"] * 100, "cbc_gap_pct": None})
                print(f"n={n:3} {solver:5} seed {seed} {rt:8.2f}s F={bestF:.4f} feas={feas.mean():.2f} "
                      f"gap={(ex['F'] - bestF) / ex['F'] * 100:.2f}%", flush=True)
        pd.DataFrame(rows).to_csv(ROOT / "results" / "scaling.csv", index=False)


def part_b(data, X_dept):
    from qiskit import transpile
    from qiskit.circuit.library import QAOAAnsatz
    from qiskit.primitives import StatevectorSampler
    from qiskit.quantum_info import Statevector
    from qiskit_optimization.translators import to_ising
    from solvers.qaoa import BASIS, quadratic_program

    insts = make_instances(data, X_dept, 2, SIZES_B, lambda n: int(np.ceil(0.6 * n)), "exact")
    rows = []
    for n, inst in insts.items():
        P = 0.2 * penalty_base(inst)  # the small tier's choice
        Q, vi, off = build_qubo(inst, 1.0, P, P)
        q = len(vi)
        op, _ = to_ising(quadratic_program(Q, off, q))
        ans = QAOAAnsatz(op, reps=1)
        tc = transpile(ans, basis_gates=BASIS, optimization_level=1)
        bound = tc.assign_parameters([0.4, 0.7])
        times_sv, times_eval = [], []
        for _ in range(3):
            t0 = time.perf_counter()
            Statevector(bound)
            times_sv.append(time.perf_counter() - t0)
            meas = bound.copy()
            meas.measure_all()
            t0 = time.perf_counter()
            StatevectorSampler(default_shots=10_000, seed=0).run([meas]).result()
            times_eval.append(time.perf_counter() - t0)
        rows.append({"n_products": n, "qubits": q, "statevector_s": float(np.median(times_sv)),
                     "eval_10k_shots_s": float(np.median(times_eval)), "statevector_bytes": 16 * 2 ** q,
                     "two_qubit_gates": int(tc.count_ops().get("rzz", 0) + tc.count_ops().get("cx", 0)),
                     "depth": tc.depth()})
        print(rows[-1], flush=True)
        pd.DataFrame(rows).to_csv(ROOT / "results" / "scaling_qaoa.csv", index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="both", choices=["A", "B", "both"])
    a = ap.parse_args()
    data = pp.load_raw()
    X_dept = pp.department_shares(data)
    if a.part in ("B", "both"):
        part_b(data, X_dept)
    if a.part in ("A", "both"):
        part_a(data, X_dept)


if __name__ == "__main__":
    main()

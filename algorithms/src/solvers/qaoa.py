"""Step 8: QAOA on the small tier (16 qubits) with Qiskit Optimization 0.7.

The QuadraticProgram is built from the same QUBO as the annealers (qubo.py, same penalties).
Settings (methodology 3.6): expected-energy objective, COBYLA maxiter 300, depth p in {1, 2, 3},
seeds 0-4 for the random initial angles, StatevectorSampler (ideal, noiseless), no repair step.
Shots: 10,000 instead of the default 1,024, because a 1,024-shot energy estimate is noisy enough to
stop COBYLA early (results/errors.md).
Supplementary: --aggregation 0.1 runs CVaR-QAOA (mean of the best 10% of shots) for comparison.

Exact probabilities (P(optimum), P(feasible)) are computed from the final statevector of the
trained circuit, transpiled to basis gates first (see CLAUDE.md: never build a Statevector straight
from a QAOAAnsatz).

Run alone:  .venv/bin/python src/solvers/qaoa.py --reps 1,2,3 --seeds 0-4
"""

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from qiskit import transpile
from qiskit.primitives import StatevectorSampler
from qiskit.quantum_info import Statevector
from qiskit_optimization import QuadraticProgram
from qiskit_optimization.algorithms import MinimumEigenOptimizer
from qiskit_optimization.minimum_eigensolvers import QAOA
from qiskit_optimization.optimizers import COBYLA

from qubo import ROOT, build_qubo, load_instance
from results import exact_reference, record_run, time_to_solution
from solvers.annealing import batch_evaluate, penalties

MAXITER = 300
SHOTS = 10_000
BASIS = ["h", "rx", "rz", "rzz", "cx"]


def quadratic_program(Q, offset, n):
    qp = QuadraticProgram("ds_cap_small")
    for i in range(n):
        qp.binary_var(f"x{i}")
    qp.minimize(linear={f"x{i}": v for (i, j), v in Q.items() if i == j},
                quadratic={(f"x{i}", f"x{j}"): v for (i, j), v in Q.items() if i != j},
                constant=offset)
    return qp


def exact_distribution(circuit, params):
    """Probabilities of all 2^n bitstrings from the trained circuit (index bit q = variable q)."""
    bound = circuit.assign_parameters(params)
    bound = bound.remove_final_measurements(inplace=False)
    tc = transpile(bound, basis_gates=BASIS, optimization_level=0)
    return Statevector(tc).probabilities()


def circuit_stats(circuit, p):
    tc = transpile(circuit.remove_final_measurements(inplace=False), basis_gates=BASIS, optimization_level=1)
    ops = tc.count_ops()
    return {"qubits": tc.num_qubits, "depth": tc.depth(), "two_qubit_gates": int(ops.get("rzz", 0) + ops.get("cx", 0)),
            "ops": {k: int(v) for k, v in ops.items()}}


def run_one(p, seed, aggregation=None, make_figures=False, record=True, maxiter=MAXITER):
    tier = "small"
    inst = load_instance(tier)
    lam, P1, P2 = penalties(tier)
    Q, var_index, offset = build_qubo(inst, lam, P1, P2)
    n = len(var_index)
    qp = quadratic_program(Q, offset, n)

    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0, np.pi, 2 * p)
    history = []
    qaoa = QAOA(StatevectorSampler(default_shots=SHOTS, seed=seed), COBYLA(maxiter=maxiter), reps=p,
                initial_point=x0, aggregation=aggregation,
                callback=lambda count, params, value, meta: history.append(float(value)))
    t0 = time.perf_counter()
    res = MinimumEigenOptimizer(qaoa).solve(qp)
    runtime = time.perf_counter() - t0
    mres = res.min_eigen_solver_result

    # samples from the final 10,000-shot measurement, decoded with no repair
    xs = np.array([s.x for s in res.samples], dtype=np.int8)
    probs = np.array([s.probability for s in res.samples])
    feas, F = batch_evaluate(xs, inst, lam)
    if feas.any():
        best = int(np.flatnonzero(feas)[np.argmax(F[feas])])
        note = ""
    else:
        best = int(np.argmin([s.fval for s in res.samples]))
        note = "no feasible sample; lowest-energy sample reported"
    S, nn = len(inst["stores"]), len(inst["products"])
    xb = xs[best, : S * nn].reshape(S, nn)
    plan = {s: [int(k) for k in np.flatnonzero(xb[s])] for s in range(S)}

    # exact probabilities from the trained statevector
    ref = exact_reference(tier)
    pr = exact_distribution(mres.optimal_circuit, mres.optimal_point)
    bits = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1).astype(np.int8)
    all_feas, all_F = batch_evaluate(bits, inst, lam)
    is_opt = all_feas & np.isclose(all_F, ref["F"], atol=1e-9)
    p_opt = float(pr[is_opt].sum())
    p_feas = float(pr[all_feas].sum())
    exp_F_feas = float((pr[all_feas] * all_F[all_feas]).sum() / p_feas) if p_feas > 0 else float("nan")
    stats = circuit_stats(mres.optimal_circuit, p)
    t_shot = runtime / SHOTS  # training cost amortised over the final shots
    tts = time_to_solution(t_shot, p_opt)

    name = f"qaoa_p{p}" if aggregation is None else f"qaoa_cvar_p{p}"
    params = (f"p={p};maxiter={maxiter};shots={SHOTS};objective={'mean' if aggregation is None else f'cvar{aggregation}'};"
              f"evals={mres.cost_function_evals};qubits={stats['qubits']};depth={stats['depth']};"
              f"2q_gates={stats['two_qubit_gates']}")
    notes = (f"P_feasible_exact={p_feas:.4f}; expected_F_feasible={exp_F_feas:.4f}; "
             f"P_opt_uniform={is_opt.sum() / 2 ** n:.2e}; sample_feasible_share={float(probs[feas].sum()):.4f}"
             + (f"; {note}" if note else ""))
    out = {"name": name, "p": p, "seed": seed, "runtime_s": runtime, "evals": int(mres.cost_function_evals),
           "history": history, "p_opt": p_opt, "p_feasible": p_feas, "expected_F_feasible": exp_F_feas,
           "best_F": float(F[best]), "best_feasible": bool(feas[best]), "circuit": stats,
           "optimal_point": [float(v) for v in mres.optimal_point],
           "top20": sorted([{"bits": "".join(map(str, x)), "probability": float(q), "feasible": bool(f),
                             "F": float(fv), "is_opt": bool(f and abs(fv - ref["F"]) < 1e-9)}
                            for x, q, f, fv in zip(xs, probs, feas, F)], key=lambda d: -d["probability"])[:20]}
    out_dir = ROOT / "results" / "qaoa"
    out_dir.mkdir(exist_ok=True)
    json.dump(out, open(out_dir / f"{name}_seed{seed}.json", "w"), indent=1)

    if record:
        row = record_run(tier, name, seed, params, inst, plan, runtime, lam=lam, n_vars=n, n_slack=0,
                         qubo_energy=float(res.samples[best].fval), feasible_share=p_feas, p_opt=p_opt,
                         time_per_read_s=t_shot, tts_s=tts, notes=notes)
        print(f"[{name}] seed {seed}: best F={row['F']:.4f} gap={row['optimality_gap_pct']:.2f}% feasible={row['feasible']} "
              f"P(opt)={p_opt:.5f} P(feas)={p_feas:.3f} evals={mres.cost_function_evals} time={runtime:.1f}s")
    if make_figures:
        draw_figures(out, mres.optimal_circuit, ref)
    return out


def draw_figures(out, circuit, ref):
    p, name = out["p"], out["name"]
    fig_dir = ROOT / "figures"
    if p == 1 and name == "qaoa_p1":
        try:
            fig = transpile(circuit.remove_final_measurements(inplace=False), basis_gates=BASIS,
                            optimization_level=1).draw("mpl", fold=40, scale=0.5)
            fig.savefig(fig_dir / "qaoa_circuit_p1.png", dpi=200, bbox_inches="tight")
            plt.close(fig)
        except Exception as e:  # drawing is a convenience, never a reason to lose a run
            print("circuit drawing failed:", e)
    top = out["top20"]
    fig, ax = plt.subplots(figsize=(10, 4))
    colors = ["#2a9d8f" if t["is_opt"] else ("#8ab17d" if t["feasible"] else "#e76f51") for t in top]
    ax.bar(range(len(top)), [t["probability"] for t in top], color=colors)
    ax.set_xticks(range(len(top)), [t["bits"] for t in top], rotation=90, fontsize=6, family="monospace")
    ax.set_ylabel("Probability (10,000 shots)")
    ax.set_xlabel("Bitstring x[0,0..7] x[1,0..7]")
    ax.set_title(f"QAOA p={p}, seed {out['seed']}: 20 most likely bitstrings "
                 f"(green = optimum, light green = feasible, red = infeasible)\n"
                 f"exact P(optimum) = {out['p_opt']:.4%}, P(feasible) = {out['p_feasible']:.2%}", fontsize=9)
    fig.tight_layout()
    fig.savefig(fig_dir / f"{name}_hist.png" if name != f"qaoa_p{p}" else fig_dir / f"qaoa_hist_p{p}.png", dpi=300)
    plt.close(fig)


def convergence_figure():
    """Energy vs optimizer evaluation for every QAOA run, one panel per depth."""
    from qiskit_optimization.translators import to_ising

    # The callback reports the energy of the Ising operator, which omits the QUBO's constant term;
    # add it back so the curve is on the same scale as -F.
    inst = load_instance("small")
    lam, P1, P2 = penalties("small")
    Q, var_index, offset = build_qubo(inst, lam, P1, P2)
    _, ising_offset = to_ising(quadratic_program(Q, offset, len(var_index)))

    files = sorted((ROOT / "results" / "qaoa").glob("qaoa_p*_seed*.json"))
    runs = [json.load(open(f)) for f in files]
    palette = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
    for p in sorted({r["p"] for r in runs}):
        fig, ax = plt.subplots(figsize=(7, 4))
        for i, r in enumerate([r for r in runs if r["p"] == p]):
            ax.plot(np.array(r["history"]) + ising_offset, lw=1.5, color=palette[i % len(palette)],
                    label=f"seed {r['seed']} ({r['evals']} evals)")
        ref = exact_reference("small")
        ax.axhline(-ref["F"], color="k", ls="--", lw=1, label="optimal energy (−F*)")
        ax.set_xlabel("COBYLA evaluation")
        ax.set_ylabel("Expected QUBO energy (10,000 shots)")
        ax.set_title(f"QAOA convergence, small tier, p = {p}")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(ROOT / "figures" / f"qaoa_convergence_p{p}.png", dpi=300)
        plt.close(fig)


def parse_list(text):
    if "-" in text:
        a, b = text.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(s) for s in text.split(",")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", default="1,2,3")
    ap.add_argument("--seeds", default="0-4")
    ap.add_argument("--aggregation", type=float, default=None)
    a = ap.parse_args()
    for p, seed in itertools.product(parse_list(a.reps), parse_list(a.seeds)):
        run_one(p, seed, aggregation=a.aggregation, make_figures=(seed == 0))
    if a.aggregation is None:
        convergence_figure()

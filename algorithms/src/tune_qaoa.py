"""QAOA tuning on the small tier (before step 8).

Run:  .venv/bin/python src/tune_qaoa.py

The qiskit QAOA in step 8 is slow to tune (~0.4 s per evaluation) and its energy is a
1024-shot estimate. Here the same QAOA circuit is simulated exactly in numpy:
    |psi> = prod_{layer} exp(-i beta_j sum_q X_q) exp(-i gamma_j H) |+>^n
with H = the QUBO energy (diagonal). This matches qiskit's QAOAAnsatz (RX(2*beta) mixer,
exp(-i gamma H) cost layer; H differs from the Ising operator only by a constant phase).

Grid, all with COBYLA (maxiter 300):
  scale:     raw QUBO, or QUBO divided by its largest |coefficient| (argmin unchanged)
  objective: mean energy (standard QAOA) or CVaR_0.1 (mean of the best 10% of the distribution)
  init:      5 random starts (angles uniform in [0, pi]) or a linear ramp (annealing-like)
  p:         1, 2, 3
Writes results/qaoa_tuning.csv, results/qaoa_tuned.json and figures/qaoa_tuning.png.
"""

import itertools
import json
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from qubo import ROOT, build_qubo, check_feasible, decode, load_instance, objective_F, qubo_matrix

MAXITER = 300
N_RANDOM_STARTS = 5
SHOTS = 1024  # for the best-of-shots comparison with uniform random sampling
CVAR_ALPHA = 0.1


class ExactQAOA:
    def __init__(self, energies, n):
        self.E = energies
        self.n = n

    def state(self, betas, gammas, scale):
        psi = np.full(2 ** self.n, 2 ** (-self.n / 2), dtype=complex)
        Es = self.E * scale
        for b, g in zip(betas, gammas):
            psi = psi * np.exp(-1j * g * Es)
            psi = psi.reshape((2,) * self.n)
            c, s = np.cos(b), -1j * np.sin(b)
            for q in range(self.n):
                a0 = np.take(psi, 0, axis=q)
                a1 = np.take(psi, 1, axis=q)
                psi = np.stack([c * a0 + s * a1, s * a0 + c * a1], axis=q)
            psi = psi.reshape(-1)
        return psi

    def probs(self, params, scale):
        p = len(params) // 2
        return np.abs(self.state(params[:p], params[p:], scale)) ** 2  # params = [betas, gammas] as in qiskit

    def objective(self, params, scale, kind):
        pr = self.probs(params, scale)
        if kind == "mean":
            return float(pr @ self.E)
        order = np.argsort(self.E)  # CVaR: expected energy of the lowest alpha probability mass
        cum = np.cumsum(pr[order])
        k = np.searchsorted(cum, CVAR_ALPHA)
        w = pr[order][: k + 1].copy()
        w[-1] -= cum[k] - CVAR_ALPHA
        return float(w @ self.E[order][: k + 1] / CVAR_ALPHA)


def index_to_bits(idx, n):
    """Bit q of the integer index = variable q (qiskit's little-endian order)."""
    return (idx >> np.arange(n)) & 1


def linear_ramp(p, delta):
    t = (np.arange(p) + 0.5) / p
    return np.concatenate([(1 - t) * delta, t * delta])  # betas fall, gammas rise


def main():
    inst = load_instance("small")
    pc = json.load(open(ROOT / "results" / "penalty_choice.json"))["small"]
    Q, var_index, offset = build_qubo(inst, pc["lambda"], pc["P1"], pc["P2"])
    n = len(var_index)
    M = qubo_matrix(Q, n)
    bits = np.array([index_to_bits(i, n) for i in range(2 ** n)])
    E = np.einsum("bi,ij,bj->b", bits, M, bits) + offset

    feasible = np.array([check_feasible(decode(b, inst), inst)[0] for b in bits])
    Fval = np.array([objective_F(decode(b, inst), inst, pc["lambda"]) if f else np.nan for b, f in zip(bits, feasible)])
    opt = int(np.argmin(E))
    F_opt = Fval[opt]
    assert feasible[opt]
    max_coef = max(abs(v) for v in Q.values())
    print(f"small tier: {n} qubits, P = {pc['P1']:.4f}, optimum F = {F_opt:.4f}, "
          f"{feasible.sum()} feasible of {2 ** n}, max |Q coef| = {max_coef:.4f}")

    sim = ExactQAOA(E, n)
    rng_shots = np.random.default_rng(0)

    def best_of_shots(pr):
        draws = rng_shots.choice(len(pr), size=SHOTS, p=pr / pr.sum())
        Fs = Fval[draws][feasible[draws]]
        return float(np.nanmax(Fs)) if len(Fs) else np.nan

    rows = []
    # uniform random sampling baseline (what QAOA must beat)
    uni = np.full(2 ** n, 1 / 2 ** n)
    rand_best = [best_of_shots(uni) for _ in range(20)]
    rows.append({"config": "uniform random", "scale": "-", "objective": "-", "init": "-", "p": 0,
                 "P_opt": 1 / 2 ** n, "P_feasible": feasible.mean(), "expected_F_feasible": np.nanmean(Fval),
                 "best_of_1024_F": np.nanmean(rand_best), "gap_best_of_1024_pct": (F_opt - np.nanmean(rand_best)) / F_opt * 100,
                 "evals": 0, "time_s": 0.0, "params": ""})

    scales = {"raw": 1.0, "normalized": 1.0 / max_coef}
    for (sname, scale), kind, init, p in itertools.product(scales.items(), ["mean", "cvar"], ["random", "ramp"], [1, 2, 3]):
        if init == "random":
            rng = np.random.default_rng(p)
            starts = [rng.uniform(0, np.pi, 2 * p) for _ in range(N_RANDOM_STARTS)]
        else:
            starts = [linear_ramp(p, 0.75)]
        t0 = time.perf_counter()
        results = [minimize(sim.objective, x0, args=(scale, kind), method="COBYLA",
                            options={"maxiter": MAXITER, "rhobeg": 0.5}) for x0 in starts]
        best = min(results, key=lambda r: r.fun)
        dt = time.perf_counter() - t0
        pr = sim.probs(best.x, scale)
        P_feas = float(pr[feasible].sum())
        exp_F = float((pr[feasible] * Fval[feasible]).sum() / P_feas) if P_feas > 0 else np.nan
        b1024 = np.nanmean([best_of_shots(pr) for _ in range(20)])
        rows.append({"config": f"{sname}/{kind}/{init}/p={p}", "scale": sname, "objective": kind, "init": init, "p": p,
                     "P_opt": float(pr[opt]), "P_feasible": P_feas, "expected_F_feasible": exp_F,
                     "best_of_1024_F": b1024, "gap_best_of_1024_pct": (F_opt - b1024) / F_opt * 100,
                     "evals": int(sum(r.nfev for r in results)), "time_s": round(dt, 2),
                     "params": json.dumps([round(float(v), 5) for v in best.x])})
        r = rows[-1]
        print(f"{r['config']:32} P(opt)={r['P_opt']:.4f}  P(feas)={r['P_feasible']:.3f}  "
              f"best-of-1024 gap={r['gap_best_of_1024_pct']:.2f}%  evals={r['evals']}  {dt:.1f}s")

    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "qaoa_tuning.csv", index=False)

    # chosen setting: highest probability of the optimum
    tuned = df[df["p"] > 0].sort_values("P_opt", ascending=False)
    best = tuned.iloc[0]
    out = {"scale": best["scale"], "scale_factor": scales[best["scale"]], "objective": best["objective"],
           "cvar_alpha": CVAR_ALPHA if best["objective"] == "cvar" else None, "init": best["init"],
           "p": int(best["p"]), "params_beta_then_gamma": json.loads(best["params"]),
           "P_opt": best["P_opt"], "P_feasible": best["P_feasible"], "optimum_index": opt, "F_opt": F_opt}
    # best setting per p, for step 8's initial points
    out["best_per_p"] = {}
    for p in [1, 2, 3]:
        b = tuned[tuned["p"] == p].iloc[0]
        out["best_per_p"][str(p)] = {"config": b["config"], "params_beta_then_gamma": json.loads(b["params"]),
                                     "P_opt": b["P_opt"], "P_feasible": b["P_feasible"]}
    with open(ROOT / "results" / "qaoa_tuned.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nBest: {best['config']}  P(opt)={best['P_opt']:.4f}  P(feasible)={best['P_feasible']:.3f}")

    # figure: P(opt) and P(feasible) per configuration
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)
    for ax, col, label in [(axes[0], "P_opt", "Probability of the optimal plan"),
                           (axes[1], "P_feasible", "Probability of a feasible plan")]:
        for (sname, kind, init), sub in df[df["p"] > 0].groupby(["scale", "objective", "init"]):
            ax.plot(sub["p"], sub[col], marker="o", label=f"{sname} / {kind} / {init}")
        ax.axhline(df.loc[0, col], color="gray", ls="--", lw=1, label="uniform random")
        ax.set_yscale("log")
        ax.set_xticks([1, 2, 3])
        ax.set_xlabel("QAOA depth p")
        ax.set_ylabel(label)
    axes[0].legend(fontsize=7)
    fig.suptitle("QAOA tuning on the small tier (16 qubits, exact statevector, COBYLA maxiter 300)", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "qaoa_tuning.png", dpi=300)
    print("Saved results/qaoa_tuning.csv, results/qaoa_tuned.json, figures/qaoa_tuning.png")


if __name__ == "__main__":
    main()

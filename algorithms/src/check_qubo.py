"""Step 5 check: is the QUBO correct, and how large must the penalties be? (RQ1)

Run:  .venv/bin/python src/check_qubo.py [--lam 1.0]

1. Identity test: for random assignments, the QUBO energy equals -F + P1*capacity + P2*coverage
   computed directly from the model.
2. Small tier: brute-force all 2^16 assignments and confirm the minimum-energy one is feasible
   and has the highest F among feasible plans.
3. Every tier: P1 = P2 = m * base for m in [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10], where base is the largest
   single-store sum of d and lam*c. Run openjij SASampler (num_reads=200, seed=0) and record
   the share of feasible samples and the best feasible F.

Writes results/qubo_check.csv, results/penalty_choice.json and figures/penalty_feasibility.png.
"""

import argparse
import itertools
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import openjij as oj
import pandas as pd

from qubo import (ROOT, build_qubo, check_feasible, decode, load_instance, n_store_vars,
                  objective_F, penalty_base, plan_matrix, qubo_energy, qubo_matrix, slack_coefficients)

TIERS = ["small", "medium", "large"]
# The guide's grid is [0.5, 1, 2, 5, 10]; it is extended downward because feasibility
# already saturates at 0.5, so the transition would not be visible.
MULTIPLIERS = [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10]
TARGET_FEASIBLE = 0.95
FALLBACK_BAND = 0.02  # if no P reaches 95%: smallest P within 2 points of the best share
NUM_READS = 200


def direct_energy(x, var_index, instance, lam, P1, P2):
    """-F + penalties evaluated from the model, without the QUBO, for the identity test."""
    S, n = len(instance["stores"]), len(instance["products"])
    plan = decode(x, instance)
    X = plan_matrix(plan, instance)
    C = instance["capacity"]
    E = -objective_F(plan, instance, lam)
    if instance["capacity_mode"] == "exact":
        E += P1 * sum((X[s].sum() - C[s]) ** 2 for s in range(S))
        E += P2 * sum((1 - X[0, k]) * (1 - X[1, k]) for k in range(n))
    else:
        for s in range(S):
            slack = sum(a * x[var_index[("cap_slack", s, j)]] for j, a in enumerate(slack_coefficients(C[s])))
            E += P1 * (X[s].sum() + slack - C[s]) ** 2
        for k in range(n):
            slack = sum(b * x[var_index[("cov_slack", k, j)]] for j, b in enumerate(slack_coefficients(S - 1)))
            E += P2 * (X[:, k].sum() - slack - 1) ** 2
    return E


def identity_test(instance, lam, P, n_tests=500, seed=0):
    Q, var_index, offset = build_qubo(instance, lam, P, P)
    n_vars = len(var_index)
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(n_tests):
        x = rng.integers(0, 2, n_vars)
        worst = max(worst, abs(qubo_energy(Q, offset, x, n_vars) - direct_energy(x, var_index, instance, lam, P, P)))
    return worst


def brute_force_small(instance, lam, P):
    """Return (ok, F of the min-energy assignment, best feasible F, n feasible plans)."""
    Q, var_index, offset = build_qubo(instance, lam, P, P)
    n_vars = len(var_index)
    M = qubo_matrix(Q, n_vars)
    X = np.array(list(itertools.product([0, 1], repeat=n_vars)), dtype=float)
    energies = np.einsum("bi,ij,bj->b", X, M, X) + offset
    best = X[np.argmin(energies)].astype(int)
    best_plan = decode(best, instance)
    best_feasible, _ = check_feasible(best_plan, instance)

    feasible_F = [objective_F(decode(x.astype(int), instance), instance, lam)
                  for x in X if check_feasible(decode(x.astype(int), instance), instance)[0]]
    F_min_energy = objective_F(best_plan, instance, lam)
    ok = bool(best_feasible and np.isclose(F_min_energy, max(feasible_F)))
    return ok, F_min_energy, max(feasible_F), len(feasible_F)


def run_sa(Q, n_vars, seed=0, num_reads=NUM_READS):
    response = oj.SASampler().sample_qubo(Q, num_reads=num_reads, seed=seed)
    order = list(response.variables)
    samples = np.zeros((len(response.record.sample), n_vars), dtype=np.int8)
    samples[:, order] = response.record.sample
    return samples, np.asarray(response.record.energy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lam", type=float, default=1.0)
    args = ap.parse_args()
    lam = args.lam

    rows, choice = [], {}
    for tier in TIERS:
        inst = load_instance(tier)
        base = penalty_base(inst, lam)
        err = identity_test(inst, lam, base)
        print(f"\n=== {tier}: penalty base = {base:.4f}; identity test max |QUBO - model| = {err:.2e}")
        assert err < 1e-9, "QUBO does not match the model"

        bf_cache = None
        for m in MULTIPLIERS:
            P = m * base
            Q, var_index, offset = build_qubo(inst, lam, P, P)
            n_vars = len(var_index)
            n_x = n_store_vars(inst)

            bf_ok, bf_F = None, None
            if tier == "small":
                bf_ok, F_min_energy, bf_F, n_feas = brute_force_small(inst, lam, P)
                print(f"  m={m:<4} brute force over 2^{n_vars}: min-energy plan F={F_min_energy:.4f}, "
                      f"best feasible F={bf_F:.4f} ({n_feas} feasible plans) -> ok={bf_ok}")

            t0 = time.perf_counter()
            samples, energies = run_sa(Q, n_vars, seed=0)
            t_sa = time.perf_counter() - t0
            feas, Fs = [], []
            for x in samples:
                plan = decode(x, inst)
                f_ok, _ = check_feasible(plan, inst)
                feas.append(f_ok)
                if f_ok:
                    Fs.append(objective_F(plan, inst, lam))
            share = float(np.mean(feas))
            best_F = max(Fs) if Fs else float("nan")
            mean_F = float(np.mean(Fs)) if Fs else float("nan")
            print(f"  m={m:<4} P={P:.4f}  vars={n_vars} (slack {n_vars - n_x})  "
                  f"SA feasible share={share:.3f}  best/mean feasible F={best_F:.4f}/{mean_F:.4f}  ({t_sa:.2f} s)")
            rows.append({
                "tier": tier, "lambda": lam, "P_multiplier": m, "P1": round(P, 6), "P2": round(P, 6),
                "n_vars": n_vars, "n_slack": n_vars - n_x, "n_qubo_terms": len(Q),
                "feasible_share": share, "best_F": best_F, "mean_feasible_F": mean_F,
                "brute_force_ok": bf_ok, "brute_force_best_F": bf_F, "sa_time_s": round(t_sa, 3),
            })

        tier_rows = [r for r in rows if r["tier"] == tier]
        ok = [r for r in tier_rows if r["feasible_share"] >= TARGET_FEASIBLE]
        if ok:
            pick, rule = ok[0], "smallest P with >= 95% feasible SA samples"
        else:
            top = max(r["feasible_share"] for r in tier_rows)
            pick = next(r for r in tier_rows if r["feasible_share"] >= top - FALLBACK_BAND)
            rule = (f"no P reached 95% (max {top:.3f}); smallest P within "
                    f"{FALLBACK_BAND * 100:.0f} points of the best share")
        choice[tier] = {"lambda": lam, "P_multiplier": pick["P_multiplier"], "P1": pick["P1"], "P2": pick["P2"],
                        "base": base, "feasible_share": pick["feasible_share"], "met_target": bool(ok), "rule": rule}
        print(f"  -> chosen P multiplier {pick['P_multiplier']} (feasible share {pick['feasible_share']:.3f}); {rule}")

    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "qubo_check.csv", index=False)
    with open(ROOT / "results" / "penalty_choice.json", "w") as f:
        json.dump(choice, f, indent=2)

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    for tier in TIERS:
        sub = df[df["tier"] == tier]
        label = f"{tier} ({sub['n_vars'].iat[0]} vars)"
        ax.plot(sub["P_multiplier"], sub["feasible_share"] * 100, marker="o", label=label)
        ax2.plot(sub["P_multiplier"], sub["mean_feasible_F"] / sub["best_F"].max() * 100, marker="o", label=label)
        ax.plot(choice[tier]["P_multiplier"], choice[tier]["feasible_share"] * 100, "k*", ms=12)
    ax.plot([], [], "k*", ms=10, label="chosen P")
    ax.axhline(TARGET_FEASIBLE * 100, color="gray", ls="--", lw=1, label="95% target")
    for a in (ax, ax2):
        a.set_xscale("log")
        a.set_xticks(MULTIPLIERS, [str(m) for m in MULTIPLIERS])
        a.set_xlabel("Penalty weight P1 = P2 (× largest store's sum of d + λc)")
    ax.set_ylabel("Feasible SA samples (%)")
    ax.set_ylim(-3, 103)
    ax.set_title("Feasibility", fontsize=10)
    ax.legend(fontsize=8)
    ax2.set_ylabel("Mean F of feasible samples (% of best F seen)")
    ax2.set_title("Solution quality: large penalties drown the objective", fontsize=10)
    fig.suptitle(f"Penalty weight sweep (openjij SA, {NUM_READS} reads, seed 0, λ = {lam:g})", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "penalty_feasibility.png", dpi=300)
    print("\nSaved results/qubo_check.csv, results/penalty_choice.json, figures/penalty_feasibility.png")


if __name__ == "__main__":
    main()

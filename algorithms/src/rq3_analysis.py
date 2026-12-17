"""RQ3 diagnostic: does the pair weight lambda raise the complete-basket fill rate?

For every tier, solve the original model exactly for lambda in LAMBDAS (CBC; 120 s limit on the
large tier to keep the sweep affordable, 600 s elsewhere) and evaluate each plan on the held-out
orders, overall and by basket size (number of candidate items in the order: 1, 2, 3+).
Each run is also appended to results.csv as solver 'exact_lambda<value>' (lambda = 1 is 'exact').
McNemar tests compare every lambda > 0 plan with the lambda = 0 plan on the same orders.

Writes results/rq3_lambda_sweep.csv and figures/rq3_lambda_fill.png.
Run:  .venv/bin/python src/rq3_analysis.py
"""

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from evaluate import order_outcomes
from qubo import ROOT, load_instance, objective_F
from results import record_run
from solvers.bestseller import solve_bestseller
from solvers.exact import solve_exact
from stats_tests import mcnemar

TIERS = ["small", "medium", "large"]
LAMBDAS = [0.0, 0.1, 0.25, 0.5, 1.0, 2.0]
LIMIT = {"small": 600, "medium": 600, "large": 120}


def load_plan(tier, solver):
    p = json.load(open(ROOT / "results" / "plans" / f"{tier}_{solver}_0.json"))
    return {int(s): ks for s, ks in p.items()}


def main():
    (ROOT / "results" / "scaling_logs").mkdir(exist_ok=True)
    rows = []
    for tier in TIERS:
        inst = load_instance(tier)
        sizes = np.array([len(o["items"]) for o in inst["test_orders"]])
        groups = {"1 item": sizes == 1, "2 items": sizes == 2, "3+ items": sizes >= 3}
        plans = {}
        for lam in LAMBDAS:
            name = "exact" if lam == 1.0 else f"exact_lambda{lam:g}"
            existing = ROOT / "results" / "plans" / f"{tier}_{name}_0.json"
            if existing.exists():  # lambda = 0 and 1 come from the main runs
                plans[lam] = (load_plan(tier, name), "from main run")
                continue
            out = solve_exact(inst, lam, LIMIT[tier], log_path=ROOT / "results" / "scaling_logs" / f"rq3_{tier}_{lam:g}.txt")
            record_run(tier, name, 0, f"lambda={lam};time_limit={LIMIT[tier]}", inst, out["plan"], out["runtime_s"],
                       n_vars=out["n_ilp_vars"], notes=f"rq3 sweep; status={out['status']}; cbc_gap_pct={out['gap_pct']}")
            plans[lam] = (out["plan"], out["status"])
            print(f"{tier} lambda={lam}: {out['status']} {out['runtime_s']:.1f}s", flush=True)
        plans["bestseller"] = (solve_bestseller(inst), "rule")
        f0 = order_outcomes(plans[0.0][0], inst)[0]
        for key, (plan, status) in plans.items():
            filled = order_outcomes(plan, inst)[0]
            b, c, p = mcnemar(filled, f0)
            rec = {"tier": tier, "plan": "best-seller" if key == "bestseller" else f"lambda={key:g}",
                   "lambda": None if key == "bestseller" else key, "status": status,
                   "F_lambda1": objective_F(plan, inst, 1.0), "fill_rate": filled.mean(),
                   "only_this_filled": b, "only_lambda0_filled": c, "mcnemar_p_vs_lambda0": p,
                   "orders": len(filled)}
            for g, mask in groups.items():
                rec[f"fill_{g}"] = filled[mask].mean()
                rec[f"share_{g}"] = mask.mean()
            rows.append(rec)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "rq3_lambda_sweep.csv", index=False)
    print(df.to_string(index=False))

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=False)
    colors = {"1 item": "#257de0", "2 items": "#f47230", "3+ items": "#00b894"}
    for ax, tier in zip(axes, TIERS):
        g = df[(df.tier == tier) & df["lambda"].notna()].sort_values("lambda")
        x = np.arange(len(g))
        ax.plot(x, g["fill_rate"] * 100, marker="o", lw=2, color="#191919", label="all orders")
        for grp, col in colors.items():
            ax.plot(x, g[f"fill_{grp}"] * 100, marker="o", lw=1.5, color=col,
                    label=f"{grp} ({g[f'share_{grp}'].iat[0]:.0%} of orders)")
        bs = df[(df.tier == tier) & (df.plan == "best-seller")]
        ax.axhline(bs["fill_rate"].iat[0] * 100, color="#666666", ls=":", lw=1, label="best-seller, all orders")
        ax.set_xticks(x, [f"{v:g}" for v in g["lambda"]])
        ax.set_xlabel("Pair weight λ (exact ILP)")
        ax.set_ylabel("Fill rate on held-out orders (%)")
        ax.set_title(f"{tier} tier", fontsize=10)
        ax.legend(fontsize=6, frameon=False)
    fig.suptitle("RQ3: complete-basket fill rate against the co-purchase weight λ", fontsize=11)
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "rq3_lambda_fill.png", dpi=300)


if __name__ == "__main__":
    main()

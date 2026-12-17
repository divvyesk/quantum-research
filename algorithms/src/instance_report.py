"""Step 4 outputs: table of stores per tier and a co-purchase heatmap for one small-tier store.

Run:  .venv/bin/python src/instance_report.py [--store 0]
Reads data/instances/*.json; writes results/store_table.csv, results/instance_sizes.csv
and figures/copurchase_heatmap.png.
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TIERS = ["small", "medium", "large"]


def load(tier):
    with open(ROOT / "data" / "instances" / f"{tier}.json") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", type=int, default=0, help="small-tier store to draw")
    args = ap.parse_args()

    store_rows, size_rows = [], []
    for tier in TIERS:
        inst = load(tier)
        m = inst["meta"]
        S, n = len(inst["stores"]), len(inst["products"])
        for s in inst["stores"]:
            store_rows.append({
                "tier": tier, "store": s,
                "users": m["users_per_store"][s],
                "prior_orders": m["prior_orders_per_store"][s],
                "test_orders": m["test_orders_per_store"][s],
            })
        size_rows.append({
            "tier": tier, "stores": S, "candidates": n, "capacity": inst["capacity"][0],
            "capacity_mode": inst["capacity_mode"], "decision_vars": S * n,
            "test_orders": m["n_test_orders"], "build_time_s": m.get("build_time_s"),
        })
    pd.DataFrame(store_rows).to_csv(ROOT / "results" / "store_table.csv", index=False)
    sizes = pd.DataFrame(size_rows)
    sizes.to_csv(ROOT / "results" / "instance_sizes.csv", index=False)
    print(pd.DataFrame(store_rows).to_string(index=False))
    print()
    print(sizes.to_string(index=False))

    # heatmap of c for one small-tier store, with d on the diagonal shown separately
    inst = load("small")
    s = args.store
    c = np.array(inst["c"][s]) * 100
    d = np.array(inst["d"][s]) * 100
    names = [p["name"] for p in inst["products"]]
    n = len(names)

    fig, ax = plt.subplots(figsize=(8, 6.8))
    masked = np.ma.masked_where(np.eye(n, dtype=bool), c)
    im = ax.imshow(masked, cmap="Blues")
    for k in range(n):
        for l in range(n):
            if k != l:
                ax.text(l, k, f"{c[k, l]:.2f}", ha="center", va="center", fontsize=8,
                        color="white" if c[k, l] > c.max() * 0.6 else "black")
            else:
                ax.text(l, k, f"d={d[k]:.1f}", ha="center", va="center", fontsize=7, color="dimgray")
    ax.set_xticks(range(n), names, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(n), names, fontsize=8)
    ax.set_title(f"Co-purchase c[s,k,l] (% of orders), small tier, store {s}\n"
                 f"diagonal: demand d[s,k] (% of orders)", fontsize=10)
    fig.colorbar(im, ax=ax, label="% of store's prior orders containing both products")
    fig.tight_layout()
    out = ROOT / "figures" / "copurchase_heatmap.png"
    fig.savefig(out, dpi=300)
    print(f"\nSaved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Step 11b: figures for Section 4, from results.csv, velocity.csv and the scaling files.

Colours: one fixed colour per solver (validated categorical palette, slot order), so a solver
looks the same in every figure. Values are printed on bars so identity is never colour alone.

Run:  .venv/bin/python src/make_figures.py
"""

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qubo import ROOT

R, FIG = ROOT / "results", ROOT / "figures"
TIERS = ["small", "medium", "large"]
# fixed solver -> slot of the validated categorical palette
COLOR = {"exact": "#257de0", "bestseller": "#f47230", "sa": "#00b894", "sqa": "#f2a600",
         "qaoa_p1": "#ee7fac", "qaoa_p2": "#ee7fac", "qaoa_p3": "#ee7fac", "qaoa": "#ee7fac",
         "random": "#008a17", "qaoa_cvar_p3": "#6a4ce2", "exact_lambda0": "#ec4647"}
LABEL = {"exact": "Exact ILP (CBC)", "exact_lambda0": "Exact ILP, λ = 0 (no pairs)", "bestseller": "Best-seller rule",
         "sa": "Simulated annealing", "sqa": "Simulated quantum annealing", "qaoa_p1": "QAOA p = 1",
         "qaoa_p2": "QAOA p = 2", "qaoa_p3": "QAOA p = 3", "qaoa_cvar_p3": "CVaR-QAOA p = 3",
         "random": "Uniform random (control)"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e5e5e5"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True})


def load():
    df = pd.read_csv(R / "results.csv")
    for c in ["F", "optimality_gap_pct", "feasible_share", "p_opt", "fill_rate", "split_rate", "runtime_s", "n_vars"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["feasible"] = df["feasible"].astype(str) == "True"
    return df


def grouped_bars(df, metric, solvers, ylabel, title, out, pct=True):
    fig, ax = plt.subplots(figsize=(8.5, 4))
    width = 0.8 / len(solvers)
    for i, s in enumerate(solvers):
        means, sds, infeas = [], [], []
        for t in TIERS:
            g = df[(df.tier == t) & (df.solver == s)]
            means.append(g[metric].mean() * (100 if pct else 1) if len(g) else np.nan)
            sds.append(g[metric].std(ddof=1) * (100 if pct else 1) if len(g) > 1 else 0)
            infeas.append(len(g) > 0 and not g["feasible"].all())
        x = np.arange(len(TIERS)) + (i - (len(solvers) - 1) / 2) * width
        bars = ax.bar(x, means, width * 0.92, yerr=sds, color=COLOR[s], label=LABEL[s],
                      error_kw={"elinewidth": 1, "ecolor": TEXT2, "capsize": 2})
        for xi, m, bad in zip(x, means, infeas):
            if not np.isnan(m):
                ax.text(xi, m + 0.8, f"{m:.1f}" + ("*" if bad else ""), ha="center", va="bottom", fontsize=6.5, color=TEXT)
    ax.set_xticks(range(len(TIERS)), [f"{t}" for t in TIERS])
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10, color=TEXT)
    ax.legend(fontsize=7, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    ax.text(1.0, -0.32, "* plan breaks a constraint (reported, not dropped). Error bars: sd over seeds.",
            transform=ax.transAxes, ha="right", fontsize=6.5, color=TEXT2)
    fig.tight_layout()
    fig.savefig(FIG / out, dpi=300)
    plt.close(fig)


def fig_fill_split(df):
    solvers = [s for s in ["exact", "exact_lambda0", "bestseller", "sa", "sqa", "qaoa_p3"] if s in set(df.solver)]
    grouped_bars(df, "fill_rate", solvers, "Complete-basket fill rate (%)",
                 "Efficiency: share of held-out orders filled completely by the home store", "fill_rate.png")
    grouped_bars(df, "split_rate", solvers, "Split-order rate (%)",
                 "Share of held-out orders that need a second store", "split_rate.png")


def fig_gap(df):
    solvers = [s for s in ["bestseller", "sa", "sqa", "qaoa_p1", "qaoa_p2", "qaoa_p3", "qaoa_cvar_p3", "random"]
               if s in set(df.solver)]
    fig, ax = plt.subplots(figsize=(9, 4))
    xt, xl = [], []
    pos = 0
    for t in TIERS:
        for s in solvers:
            g = df[(df.tier == t) & (df.solver == s)]
            if g.empty:
                continue
            ax.scatter(np.full(len(g), pos) + np.linspace(-0.15, 0.15, len(g)), g["optimality_gap_pct"],
                       s=18, color=COLOR[s], edgecolor="white", linewidth=0.8, zorder=3)
            ax.hlines(g["optimality_gap_pct"].mean(), pos - 0.3, pos + 0.3, color=TEXT, lw=1.5, zorder=4)
            xt.append(pos)
            xl.append(f"{LABEL[s]}\n({t})")
            pos += 1
        pos += 0.7
    ax.set_xticks(xt, xl, rotation=60, ha="right", fontsize=6.5)
    ax.set_ylabel("Optimality gap vs exact ILP (%)")
    ax.axhline(0, color=TEXT2, lw=0.8)
    ax.set_title("Accuracy: optimality gap of the best feasible plan (dots = seeds, bar = mean)\n"
                 "Negative gap on the large tier: the ILP stopped at its time limit, so the heuristic beat its incumbent",
                 fontsize=9, color=TEXT)
    fig.tight_layout()
    fig.savefig(FIG / "optimality_gap.png", dpi=300)
    plt.close(fig)


def fig_runtime(df):
    sc = R / "scaling.csv"
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axes[0]
    for s in ["exact", "sa", "sqa", "qaoa_p1", "qaoa_p3"]:
        g = df[df.solver == s].groupby("tier").agg(n=("n_vars", "first"), t=("runtime_s", "mean"),
                                                    sd=("runtime_s", "std")).reindex(TIERS).dropna(subset=["t"])
        if g.empty:
            continue
        ax.errorbar(g["n"], g["t"], yerr=g["sd"].fillna(0), marker="o", ms=6, lw=2, capsize=2,
                    color=COLOR[s], label=LABEL[s], ls="--" if s == "qaoa_p3" else "-")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Model variables (QUBO vars; ILP: x + linearisation w)")
    ax.set_ylabel("Run time (s, log scale)")
    ax.set_title("Paper tiers (small / medium / large)", fontsize=10)
    ax.legend(fontsize=7, frameon=False)
    ax = axes[1]
    if sc.exists():
        s = pd.read_csv(sc)
        for solver, g in s.groupby("solver"):
            g = g.groupby("n_products").agg(t=("runtime_s", "mean"), sd=("runtime_s", "std")).reset_index()
            ax.errorbar(g["n_products"], g["t"], yerr=g["sd"].fillna(0), marker="o", ms=6, lw=2, capsize=2,
                        color=COLOR[solver], label=LABEL[solver] + (" (100 reads)" if solver != "exact" else " (300 s limit)"))
        ax.axhline(300, color=TEXT2, ls=":", lw=1)
        ax.text(10, 330, "ILP time limit", fontsize=7, color=TEXT2)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Candidate products (5 stores)")
        ax.set_ylabel("Run time (s, log scale)")
        ax.set_title("Scaling sweep, 5 stores × 10–100 products", fontsize=10)
        ax.legend(fontsize=7, frameon=False)
    fig.suptitle("Computation time vs problem size", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "runtime_vs_size.png", dpi=300)
    plt.close(fig)


def fig_qaoa_scaling():
    sq = R / "scaling_qaoa.csv"
    if not sq.exists():
        return
    q = pd.read_csv(sq)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    axes[0].plot(q["qubits"], q["eval_10k_shots_s"], marker="o", lw=2, color=COLOR["qaoa"], label="one QAOA evaluation (10,000 shots)")
    axes[0].plot(q["qubits"], q["statevector_s"], marker="o", lw=2, color=COLOR["exact"], label="statevector only")
    axes[0].set_yscale("log")
    axes[0].set_xlabel("Qubits (= QUBO variables)")
    axes[0].set_ylabel("Time (s, log scale)")
    axes[0].legend(fontsize=7, frameon=False)
    axes[0].set_title("Simulation time per circuit evaluation", fontsize=10)
    qs = np.arange(6, 41)
    axes[1].plot(qs, 16 * 2.0 ** qs / 2 ** 30, lw=2, color=COLOR["qaoa"])
    axes[1].axhline(8, color=TEXT2, ls=":", lw=1)
    axes[1].text(6.5, 10, "8 GB RAM of this laptop", fontsize=7, color=TEXT2)
    axes[1].axvline(16, color=TEXT2, ls="--", lw=0.8)
    axes[1].text(16.5, 1e-4, "small tier\n16 qubits", fontsize=7, color=TEXT2)
    axes[1].set_yscale("log")
    axes[1].set_xlabel("Qubits")
    axes[1].set_ylabel("Statevector memory (GB, log scale)")
    axes[1].set_title("Memory 16 B × 2^q: medium (59) and large (425) are out of reach", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "qaoa_scaling.png", dpi=300)
    plt.close(fig)


def fig_energy(df):
    for t in TIERS:
        fig, ax = plt.subplots(figsize=(6.5, 3.6))
        for s in ["sa", "sqa"]:
            f = R / "samples" / f"samples_{t}_{s}_0.csv"
            if not f.exists():
                continue
            e = pd.read_csv(f)
            ax.hist(e["energy"], bins=50, alpha=0.6, color=COLOR[s], label=f"{LABEL[s]} ({e['feasible'].mean():.1%} feasible)",
                    edgecolor="white", linewidth=0.5)
        ref = json.load(open(R / "exact_reference.json"))[t]["F"]
        ax.axvline(-ref, color=TEXT, ls="--", lw=1, label="−F of exact ILP plan")
        ax.set_xlabel("QUBO energy of sample")
        ax.set_ylabel("Samples (of 1,000)")
        ax.set_title(f"{t} tier: sample energies, seed 0", fontsize=10)
        ax.legend(fontsize=7, frameon=False)
        fig.tight_layout()
        fig.savefig(FIG / f"annealing_energy_{t}.png", dpi=300)
        plt.close(fig)


def fig_velocity():
    f = R / "velocity.csv"
    if not f.exists():
        return
    v = pd.read_csv(f)
    stages = [("t_load_s", "load data", "#9dc8f7"), ("t_estimate_s", "estimate d, c", "#519ced"),
              ("t_qubo_s", "build QUBO", "#1b64be"), ("t_solve_s", "solve", "#f47230"),
              ("t_decode_eval_s", "decode + evaluate", "#0e3d7e")]
    m = v.groupby(["tier", "solver"])[[s for s, _, _ in stages] + ["t_total_s"]].mean().reset_index()
    m["order"] = m["tier"].map({t: i for i, t in enumerate(TIERS)})
    m = m.sort_values(["order", "solver"])
    fig, ax = plt.subplots(figsize=(9, 4.5))
    y = np.arange(len(m))
    left = np.zeros(len(m))
    for col, lab, colr in stages:
        ax.barh(y, m[col], left=left, color=colr, label=lab, edgecolor="white", linewidth=1)
        left += m[col].to_numpy()
    for yi, tot in zip(y, m["t_total_s"]):
        ax.text(tot * 1.02, yi, f"{tot:.1f} s", va="center", fontsize=7, color=TEXT)
    ax.set_yticks(y, [f"{t} · {LABEL.get(s, s)}" for t, s in zip(m.tier, m.solver)], fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("Re-planning time from new order data to new plan (s, mean of 3 runs)")
    ax.set_title("Velocity: end-to-end re-planning time by stage", fontsize=10)
    ax.legend(fontsize=7, frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    fig.savefig(FIG / "velocity_stages.png", dpi=300)
    plt.close(fig)


def fig_qaoa_vs_random(df):
    g = df[(df.tier == "small") & (df.solver.str.startswith("qaoa") | (df.solver == "random"))]
    if g.empty:
        return
    order = [s for s in ["random", "qaoa_p1", "qaoa_p2", "qaoa_p3", "qaoa_cvar_p3", "sa", "sqa"]]
    a = df[(df.tier == "small") & df.solver.isin(order)]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for i, s in enumerate([s for s in order if s in set(a.solver)]):
        gg = a[a.solver == s]
        ax.scatter(np.full(len(gg), i) + np.linspace(-0.12, 0.12, len(gg)), gg["p_opt"], color=COLOR[s], s=22,
                   edgecolor="white", linewidth=0.8, zorder=3)
        ax.hlines(gg["p_opt"].mean(), i - 0.3, i + 0.3, color=TEXT, lw=1.5, zorder=4)
        ax.text(i, gg["p_opt"].mean() * 1.6, f"{gg['p_opt'].mean():.2e}", ha="center", fontsize=6.5, color=TEXT)
    names = [LABEL[s] for s in order if s in set(a.solver)]
    ax.set_xticks(range(len(names)), names, rotation=30, ha="right", fontsize=7)
    ax.set_yscale("log")
    ax.set_ylabel("Probability that one sample is the optimal plan")
    ax.set_title("Small tier (16 variables): success probability per sample", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "success_probability_small.png", dpi=300)
    plt.close(fig)


def fig_anytime(df):
    """Large tier: F reached against time. ILP = incumbent over time; SA/SQA = each seed's best F at its run time."""
    f = R / "exact_large_incumbents.csv"
    if not f.exists():
        return
    inc = pd.read_csv(f)
    fig, ax = plt.subplots(figsize=(7, 4))
    t = np.r_[inc["time_s"], 601]
    F = np.r_[inc["F"], inc["F"].iloc[-1]]
    ax.step(t, F, where="post", lw=2, color=COLOR["exact"], label="Exact ILP: best plan found so far")
    for s in ["sa", "sqa"]:
        g = df[(df.tier == "large") & (df.solver == s)]
        ax.scatter(g["runtime_s"], g["F"], s=30, color=COLOR[s], edgecolor="white", linewidth=0.8, zorder=3,
                   label=f"{LABEL[s]} (10 seeds, best feasible plan)")
    bound = json.load(open(R / "exact_reference.json"))["large"].get("upper_bound")
    if bound:
        ax.axhline(bound, color=TEXT2, ls=":", lw=1)
        ax.text(0.02, bound + 0.01, "ILP upper bound (no plan can exceed it)", fontsize=7, color=TEXT2,
                transform=ax.get_yaxis_transform())
    ax.set_xscale("log")
    ax.set_xlabel("Time (s, log scale)")
    ax.set_ylabel("Objective F of best plan")
    ax.set_title("Large tier (425 QUBO variables): quality reached against time", fontsize=10)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "anytime_large.png", dpi=300)
    plt.close(fig)


def main():
    df = load()
    fig_anytime(df)
    fig_fill_split(df)
    fig_gap(df)
    fig_runtime(df)
    fig_qaoa_scaling()
    fig_energy(df)
    fig_velocity()
    fig_qaoa_vs_random(df)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()

"""Statistics for Section 4: summary table, significance tests per factor, and empirical Big O.

Reads results/results.csv, results/plans/, results/velocity.csv, results/scaling*.csv.
Writes
  results/summary_table.csv   mean +- sd per tier and solver
  results/stats_tests.csv     one row per hypothesis test, with Holm-adjusted p-values
  results/complexity_fit.csv  fitted growth of run time and memory with problem size
  results/comparison_tables.md the same tables as markdown, for the paper

Tests (two-sided, alpha = 0.05, Holm correction over the whole family):
  accuracy / time   Mann-Whitney U between seeds of two stochastic solvers
  QAOA vs uniform   one-sample Wilcoxon signed-rank of P(optimum) against the uniform value
  efficiency        McNemar's exact test on the per-order fill outcomes of two plans (same orders)
  velocity          Welch t-test over the 3 re-planning runs
"""

import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from evaluate import order_outcomes
from qubo import ROOT, load_instance

R = ROOT / "results"
TIERS = ["small", "medium", "large"]
SOLVER_ORDER = ["exact", "exact_lambda0", "bestseller", "sa", "sqa", "qaoa_p1", "qaoa_p2", "qaoa_p3",
                "qaoa_cvar_p3", "random"]
FAMILY = {"exact": "classical", "exact_lambda0": "classical (ablation)", "bestseller": "classical",
          "sa": "classical", "sqa": "quantum (simulated)", "random": "control"}


def family(s):
    return "quantum (simulated)" if s.startswith("qaoa") else FAMILY.get(s, "")


def fmt(m, s, digits=4):
    if pd.isna(m):
        return "–"
    return f"{m:.{digits}f}" if pd.isna(s) or s == 0 else f"{m:.{digits}f} ± {s:.{digits}f}"


def summary(df):
    rows = []
    for (tier, solver), g in df.groupby(["tier", "solver"]):
        rec = {"tier": tier, "solver": solver, "family": family(solver), "runs": len(g),
               "n_vars": g["n_vars"].iloc[0], "n_slack": g["n_slack"].iloc[0],
               "feasible_runs": int(g["feasible"].astype(str).eq("True").sum())}
        for col in ["F", "optimality_gap_pct", "feasible_share", "p_opt", "fill_rate", "split_rate",
                    "runtime_s", "tts_s"]:
            v = pd.to_numeric(g[col], errors="coerce").replace([np.inf], np.nan)
            rec[f"{col}_mean"] = v.mean()
            rec[f"{col}_sd"] = v.std(ddof=1) if v.notna().sum() > 1 else np.nan
            if col == "tts_s":
                rec["tts_inf_runs"] = int(np.isinf(pd.to_numeric(g[col], errors="coerce")).sum())
        rows.append(rec)
    out = pd.DataFrame(rows)
    out["order"] = out["solver"].map({s: i for i, s in enumerate(SOLVER_ORDER)})
    out["tier_order"] = out["tier"].map({t: i for i, t in enumerate(TIERS)})
    return out.sort_values(["tier_order", "order"]).drop(columns=["order", "tier_order"])


def mwu(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.allclose(a, a[0]) and np.allclose(b, b[0]) and np.isclose(a[0], b[0]):
        return np.nan, 1.0  # identical constant samples: no difference to test
    r = stats.mannwhitneyu(a, b, alternative="two-sided")
    return float(r.statistic), float(r.pvalue)


def mcnemar(f1, f2):
    """Exact McNemar test on discordant pairs. Returns (b, c, p): b = only plan 1 fills, c = only plan 2."""
    b = int((f1 & ~f2).sum())
    c = int((~f1 & f2).sum())
    if b + c == 0:
        return b, c, 1.0
    return b, c, float(stats.binomtest(b, b + c, 0.5).pvalue)


def load_plan(tier, solver, seed):
    p = json.load(open(R / "plans" / f"{tier}_{solver}_{seed}.json"))
    return {int(s): ks for s, ks in p.items()}


def holm(pvals):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = running
    return adj


def tests(df):
    rows = []

    def add(factor, tier, comparison, metric, test, stat, p, mean_a, mean_b, better):
        rows.append({"factor": factor, "tier": tier, "comparison": comparison, "metric": metric, "test": test,
                     "statistic": stat, "p_value": p, "mean_a": mean_a, "mean_b": mean_b, "better": better})

    def col(tier, solver, c):
        return pd.to_numeric(df[(df.tier == tier) & (df.solver == solver)][c], errors="coerce").to_numpy()

    # ---- accuracy and computation time: SQA (quantum-inspired) vs SA (classical), every tier
    for tier in TIERS:
        for metric, lower_better, factor in [("optimality_gap_pct", True, "accuracy"),
                                             ("feasible_share", False, "accuracy"),
                                             ("p_opt", False, "accuracy"),
                                             ("runtime_s", True, "computation time"),
                                             ("fill_rate", False, "efficiency")]:
            a, b = col(tier, "sqa", metric), col(tier, "sa", metric)
            if len(a) == 0 or len(b) == 0:
                continue
            stat, p = mwu(a, b)
            ma, mb = np.nanmean(a), np.nanmean(b)
            better = "tie" if np.isclose(ma, mb) else ("SQA" if (ma < mb) == lower_better else "SA")
            add(factor, tier, "SQA vs SA", metric, "Mann-Whitney U", stat, p, ma, mb, better)

    # ---- QAOA: against the uniform-random control and against the annealers (small tier)
    qaoa = sorted(s for s in df[df.tier == "small"].solver.unique() if s.startswith("qaoa"))
    uniform_popt = col("small", "random", "p_opt")
    for s in qaoa:
        popt = col("small", s, "p_opt")
        if len(uniform_popt):
            u = uniform_popt[0]
            r = stats.wilcoxon(popt - u) if not np.allclose(popt, u) else None
            add("accuracy", "small", f"{s} vs uniform random", "p_opt", "Wilcoxon signed-rank (one-sample)",
                float(r.statistic) if r else np.nan, float(r.pvalue) if r else 1.0, popt.mean(), u,
                "QAOA" if popt.mean() > u else "uniform")
            stat, p = mwu(col("small", s, "optimality_gap_pct"), col("small", "random", "optimality_gap_pct"))
            ga, gb = col("small", s, "optimality_gap_pct").mean(), col("small", "random", "optimality_gap_pct").mean()
            add("accuracy", "small", f"{s} vs uniform random", "optimality_gap_pct", "Mann-Whitney U", stat, p, ga, gb,
                "tie" if np.isclose(ga, gb) else ("QAOA" if ga < gb else "uniform"))
        for other in ["sa", "sqa"]:
            for metric, lower_better, factor in [("p_opt", False, "accuracy"), ("runtime_s", True, "computation time")]:
                a, b = col("small", s, metric), col("small", other, metric)
                stat, p = mwu(a, b)
                better = s if (a.mean() < b.mean()) == lower_better else other
                add(factor, "small", f"{s} vs {other}", metric, "Mann-Whitney U", stat, p, a.mean(), b.mean(), better)

    # ---- efficiency (RQ3): McNemar on per-order fill outcomes, same held-out orders
    def best_seed(tier, solver):
        g = df[(df.tier == tier) & (df.solver == solver)].copy()
        g = g[g["feasible"].astype(str) == "True"]
        if g.empty:
            return None
        return int(g.loc[pd.to_numeric(g["F"]).idxmax(), "seed"])

    for tier in TIERS:
        inst = load_instance(tier)
        pairs = [("exact", "bestseller"), ("exact", "exact_lambda0"), ("sqa", "sa"), ("sqa", "exact"), ("sa", "exact")]
        if tier == "small":
            pairs += [("qaoa_p3", "exact"), ("qaoa_p3", "sqa")]
        for s1, s2 in pairs:
            seeds = []
            for s in (s1, s2):
                if df[(df.tier == tier) & (df.solver == s)].empty:
                    seeds.append(None)
                elif s in ("sa", "sqa") or s.startswith("qaoa"):
                    seeds.append(best_seed(tier, s))
                else:
                    seeds.append(0)
            if None in seeds:
                continue
            f1 = order_outcomes(load_plan(tier, s1, seeds[0]), inst)[0]
            f2 = order_outcomes(load_plan(tier, s2, seeds[1]), inst)[0]
            b, c, p = mcnemar(f1, f2)
            better = "tie" if b == c else (s1 if b > c else s2)
            add("efficiency", tier, f"{s1} (seed {seeds[0]}) vs {s2} (seed {seeds[1]})", "fill_rate",
                f"McNemar exact (only-{s1} {b}, only-{s2} {c})", float(min(b, c)), p, f1.mean(), f2.mean(), better)

    # ---- velocity: SQA vs SA and SQA vs exact, total re-planning time
    vpath = R / "velocity.csv"
    if vpath.exists():
        v = pd.read_csv(vpath)
        for tier in TIERS:
            for s1, s2 in [("sqa", "sa"), ("sqa", "exact"), ("sa", "exact")]:
                a = v[(v.tier == tier) & (v.solver == s1)]["t_total_s"].to_numpy()
                b = v[(v.tier == tier) & (v.solver == s2)]["t_total_s"].to_numpy()
                if len(a) < 2 or len(b) < 2:
                    continue
                r = stats.ttest_ind(a, b, equal_var=False)
                add("velocity", tier, f"{s1} vs {s2}", "t_total_s", "Welch t-test", float(r.statistic),
                    float(r.pvalue), a.mean(), b.mean(), s1 if a.mean() < b.mean() else s2)

    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out["p_value"].fillna(1.0))
    out["significant"] = out["p_holm"] < 0.05
    return out


def complexity_fits():
    rows = []
    sc = R / "scaling.csv"
    if sc.exists():
        s = pd.read_csv(sc)
        for solver, g in s.groupby("solver"):
            g = g.groupby("n_products").agg(runtime_s=("runtime_s", "mean"), n_vars=("n_vars", "first")).reset_index()
            fit = stats.linregress(np.log(g["n_products"]), np.log(g["runtime_s"]))
            rows.append({"solver": solver, "x": "n products (5 stores)", "model": "runtime = a * n^b",
                         "b": fit.slope, "r2": fit.rvalue ** 2, "points": len(g)})
            fit2 = stats.linregress(np.log(g["n_vars"]), np.log(g["runtime_s"]))
            rows.append({"solver": solver, "x": "model variables", "model": "runtime = a * vars^b",
                         "b": fit2.slope, "r2": fit2.rvalue ** 2, "points": len(g)})
    sq = R / "scaling_qaoa.csv"
    if sq.exists():
        q = pd.read_csv(sq)
        big = q[q["qubits"] >= 12]  # below ~12 qubits fixed overheads dominate
        for c in ["statevector_s", "eval_10k_shots_s"]:
            fit = stats.linregress(big["qubits"], np.log2(big[c]))
            rows.append({"solver": f"qaoa ({c})", "x": "qubits", "model": "runtime = a * 2^(b * qubits)",
                         "b": fit.slope, "r2": fit.rvalue ** 2, "points": len(big)})
        rows.append({"solver": "qaoa (statevector memory)", "x": "qubits", "model": "bytes = 16 * 2^qubits",
                     "b": 1.0, "r2": 1.0, "points": len(q)})
    return pd.DataFrame(rows)


def exact_incumbents(tier="large"):
    """CBC's incumbent F over time, parsed from its log, for the anytime comparison."""
    import re
    log = (R / f"exact_{tier}_cbc_log.txt").read_text(errors="ignore")
    pts = [(float(t), abs(float(f))) for f, t in
           re.findall(r"Integer solution of (-?[0-9.]+) found .*?\(([0-9.]+) seconds\)", log)]
    out = pd.DataFrame(pts, columns=["time_s", "F"])
    out.to_csv(R / f"exact_{tier}_incumbents.csv", index=False)
    return out


def markdown(summary_df, tests_df, fits):
    lines = ["# Generated comparison tables", "",
             "Produced by src/stats_tests.py from results.csv; do not edit by hand.", ""]
    lines += ["## Summary (mean ± sd over seeds)", "",
              "| tier | solver | family | runs | vars | feasible runs | F | gap % | feasible share | P(opt) | fill rate | split rate | run time s | TTS s |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in summary_df.iterrows():
        tts = fmt(r["tts_s_mean"], r["tts_s_sd"], 3)
        if r.get("tts_inf_runs", 0):
            tts += f" ({int(r['tts_inf_runs'])} runs ∞)"
        lines.append(f"| {r.tier} | {r.solver} | {r.family} | {r.runs} | {r.n_vars} | {r.feasible_runs}/{r.runs} | "
                     f"{fmt(r.F_mean, r.F_sd)} | {fmt(r.optimality_gap_pct_mean, r.optimality_gap_pct_sd, 2)} | "
                     f"{fmt(r.feasible_share_mean, r.feasible_share_sd, 3)} | {fmt(r.p_opt_mean, r.p_opt_sd, 4)} | "
                     f"{fmt(r.fill_rate_mean, r.fill_rate_sd)} | {fmt(r.split_rate_mean, r.split_rate_sd)} | "
                     f"{fmt(r.runtime_s_mean, r.runtime_s_sd, 3)} | {tts} |")
    lines += ["", "## Hypothesis tests (Holm-adjusted over all tests)", "",
              "| factor | tier | comparison | metric | test | mean A | mean B | p | p (Holm) | significant | better |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in tests_df.iterrows():
        lines.append(f"| {r.factor} | {r.tier} | {r.comparison} | {r.metric} | {r.test} | {r.mean_a:.4g} | {r.mean_b:.4g} | "
                     f"{r.p_value:.3g} | {r.p_holm:.3g} | {'yes' if r.significant else 'no'} | {r.better} |")
    if not fits.empty:
        lines += ["", "## Empirical growth (least-squares fit on log scale)", "",
                  "| solver | x | model | b | R² | points |", "|---|---|---|---|---|---|"]
        for _, r in fits.iterrows():
            lines.append(f"| {r.solver} | {r.x} | {r.model} | {r.b:.2f} | {r.r2:.3f} | {r.points} |")
    (R / "comparison_tables.md").write_text("\n".join(lines) + "\n")


def main():
    df = pd.read_csv(R / "results.csv")
    s = summary(df)
    s.to_csv(R / "summary_table.csv", index=False)
    t = tests(df)
    t.to_csv(R / "stats_tests.csv", index=False)
    f = complexity_fits()
    f.to_csv(R / "complexity_fit.csv", index=False)
    exact_incumbents("large")
    markdown(s, t, f)
    print((R / "comparison_tables.md").read_text())


if __name__ == "__main__":
    main()

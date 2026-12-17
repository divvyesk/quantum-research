"""Step 5: the Q-PAIR QUBO shared by SA, SQA and QAOA.

H(x, y) = -F(x) + P1 * capacity penalty + P2 * coverage penalty      (minimise)
F(x)    = sum_s sum_k d[s,k] x[s,k] + lam * sum_s sum_{k<l} c[s,k,l] x[s,k] x[s,l]

Small tier (2 stores, exact capacity), no slack:
    capacity  P1 * sum_s (sum_k x[s,k] - C_s)^2
    coverage  P2 * sum_k (1 - x[0,k]) (1 - x[1,k])
Medium / large tiers, binary slack with log2 encoding:
    capacity  P1 * sum_s (sum_k x[s,k] + sum_j a_j u[s,j] - C_s)^2        (slack 0..C_s)
    coverage  P2 * sum_k (sum_s x[s,k] - sum_j b_j v[k,j] - 1)^2           (slack 0..S-1)

Variables: x[s,k] first (store-major, index s*n + k), then capacity slack, then coverage slack.
"""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def load_instance(tier):
    with open(ROOT / "data" / "instances" / f"{tier}.json") as f:
        return json.load(f)


def slack_coefficients(max_value):
    """Log2 encoding of an integer in [0, max_value]: e.g. 5 -> [1, 2, 2], 20 -> [1, 2, 4, 8, 5]."""
    if max_value <= 0:
        return []
    n_bits = int(np.floor(np.log2(max_value))) + 1
    coeffs = [2 ** j for j in range(n_bits - 1)]
    coeffs.append(max_value - sum(coeffs))
    return coeffs


def _add(Q, i, j, value):
    if i > j:
        i, j = j, i
    Q[(i, j)] = Q.get((i, j), 0.0) + value


def _add_square(Q, terms, b, weight):
    """Add weight * (sum_i a_i z_i - b)^2 to Q for binary z; return the constant weight * b^2."""
    for idx, (i, a) in enumerate(terms):
        _add(Q, i, i, weight * (a * a - 2 * b * a))
        for j, a2 in terms[idx + 1:]:
            _add(Q, i, j, weight * 2 * a * a2)
    return weight * b * b


def objective_terms(instance, lam):
    """d (S x n) and c (S x n x n) as numpy arrays."""
    return np.array(instance["d"]), lam * np.array(instance["c"])


def build_qubo(instance, lam=1.0, P1=1.0, P2=1.0):
    """Return (Q as {(i, j): coeff} with i <= j, var_index {name: i}, offset)."""
    d, lc = objective_terms(instance, lam)
    S, n = d.shape
    C = instance["capacity"]
    exact = instance["capacity_mode"] == "exact"

    var_index = {}
    for s in range(S):
        for k in range(n):
            var_index[("x", s, k)] = s * n + k

    Q, offset = {}, 0.0

    # -F(x)
    for s in range(S):
        for k in range(n):
            _add(Q, var_index[("x", s, k)], var_index[("x", s, k)], -d[s, k])
            for l in range(k + 1, n):
                if lc[s, k, l] != 0:
                    _add(Q, var_index[("x", s, k)], var_index[("x", s, l)], -lc[s, k, l])

    if exact:
        assert S == 2, "the slack-free coverage penalty is written for two stores"
        for s in range(S):
            terms = [(var_index[("x", s, k)], 1) for k in range(n)]
            offset += _add_square(Q, terms, C[s], P1)
        for k in range(n):  # P2 * (1 - a)(1 - b) = P2 * (1 - a - b + ab)
            a, b = var_index[("x", 0, k)], var_index[("x", 1, k)]
            _add(Q, a, a, -P2)
            _add(Q, b, b, -P2)
            _add(Q, a, b, P2)
            offset += P2
    else:
        nxt = S * n
        for s in range(S):
            terms = [(var_index[("x", s, k)], 1) for k in range(n)]
            for j, a in enumerate(slack_coefficients(C[s])):
                var_index[("cap_slack", s, j)] = nxt
                terms.append((nxt, a))
                nxt += 1
            offset += _add_square(Q, terms, C[s], P1)
        for k in range(n):
            terms = [(var_index[("x", s, k)], 1) for s in range(S)]
            for j, b in enumerate(slack_coefficients(S - 1)):
                var_index[("cov_slack", k, j)] = nxt
                terms.append((nxt, -b))
                nxt += 1
            offset += _add_square(Q, terms, 1, P2)

    Q = {key: v for key, v in Q.items() if v != 0}
    return Q, var_index, offset


# ---------------------------------------------------------------- helpers shared by all solvers

def n_store_vars(instance):
    return len(instance["stores"]) * len(instance["products"])


def to_vector(sample, n_vars):
    """Accept a dict {index: 0/1} or a sequence and return a 0/1 numpy vector."""
    if isinstance(sample, dict):
        x = np.zeros(n_vars, dtype=np.int8)
        for i, v in sample.items():
            x[int(i)] = int(v)
        return x
    return np.asarray(sample, dtype=np.int8)


def decode(sample, instance):
    """{store: [product indices]} from a sample (only the x variables are read)."""
    S, n = len(instance["stores"]), len(instance["products"])
    x = to_vector(sample, max(S * n, len(sample)))[: S * n].reshape(S, n)
    return {s: [int(k) for k in np.flatnonzero(x[s])] for s in range(S)}


def plan_matrix(plan, instance):
    S, n = len(instance["stores"]), len(instance["products"])
    X = np.zeros((S, n), dtype=np.int8)
    for s, ks in plan.items():
        X[int(s), ks] = 1
    return X


def check_feasible(plan, instance):
    """Return (feasible, reasons). Capacity exact or <= C_s; every product in >= 1 store."""
    X = plan_matrix(plan, instance)
    C = instance["capacity"]
    reasons = []
    for s, held in enumerate(X.sum(axis=1)):
        if instance["capacity_mode"] == "exact" and held != C[s]:
            reasons.append(f"store {s} holds {held} != {C[s]}")
        elif instance["capacity_mode"] == "max" and held > C[s]:
            reasons.append(f"store {s} holds {held} > {C[s]}")
    uncovered = np.flatnonzero(X.sum(axis=0) == 0)
    if len(uncovered):
        reasons.append(f"{len(uncovered)} products not stocked anywhere")
    return len(reasons) == 0, reasons


def objective_F(plan, instance, lam=1.0):
    """F(x) of the original model."""
    d, lc = objective_terms(instance, lam)
    X = plan_matrix(plan, instance).astype(float)
    F = float((d * X).sum())
    for s in range(X.shape[0]):
        F += float(X[s] @ np.triu(lc[s], 1) @ X[s])
    return F


def qubo_matrix(Q, n_vars):
    """Dense upper-triangular matrix of Q."""
    M = np.zeros((n_vars, n_vars))
    for (i, j), v in Q.items():
        M[i, j] += v
    return M


def qubo_energy(Q, offset, sample, n_vars=None):
    n_vars = n_vars or (max(max(k) for k in Q) + 1)
    x = to_vector(sample, n_vars).astype(float)
    return float(x @ qubo_matrix(Q, n_vars) @ x + offset)


def penalty_base(instance, lam=1.0):
    """Largest single-store value of sum_k d + lam * sum_{k<l} c: the unit for penalty weights."""
    d, lc = objective_terms(instance, lam)
    return float(max(d[s].sum() + np.triu(lc[s], 1).sum() for s in range(d.shape[0])))

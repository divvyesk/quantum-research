"""Step 4: build store catchments and the three Q-PAIR instances from the Instacart data.

Run:  .venv/bin/python src/preprocess.py --tier all

For each tier this
  1. keeps users with at least 5 prior orders,
  2. clusters users into one catchment per store (k-means on department shares),
  3. removes the 3 most-ordered products as staples and takes the next n as candidates,
  4. estimates d[s,k] and c[s,k,l] from each store's prior orders,
  5. uses each user's train-set order as a held-out test order at their home store,
and saves data/instances/{tier}.json.

The functions load_raw() and build_instance() are reused by the velocity step (step 10).
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.cluster import KMeans

ROOT = Path(__file__).resolve().parents[1]

TIERS = {
    "small": {"n_stores": 2, "n_candidates": 8, "capacity": 5, "capacity_mode": "exact"},
    "medium": {"n_stores": 3, "n_candidates": 10, "capacity": 5, "capacity_mode": "max"},
    "large": {"n_stores": 5, "n_candidates": 50, "capacity": 20, "capacity_mode": "max"},
}
MIN_PRIOR_ORDERS = 5
N_STAPLES = 3
N_DEPARTMENTS = 21
SEED = 42


# ---------------------------------------------------------------- loading

def load_raw(raw_dir=ROOT / "data" / "raw"):
    """Load the Instacart files with compact dtypes and keep users with >= 5 prior orders."""
    raw_dir = Path(raw_dir)
    orders = pd.read_csv(
        raw_dir / "orders.csv",
        usecols=["order_id", "user_id", "eval_set", "order_number"],
        dtype={"order_id": "int32", "user_id": "int32", "eval_set": "category", "order_number": "int16"},
    )
    item_dtypes = {"order_id": "int32", "product_id": "int32"}
    prior_items = pd.read_csv(raw_dir / "order_products__prior.csv", usecols=["order_id", "product_id"], dtype=item_dtypes)
    train_items = pd.read_csv(raw_dir / "order_products__train.csv", usecols=["order_id", "product_id"], dtype=item_dtypes)
    products = pd.read_csv(
        raw_dir / "products.csv",
        dtype={"product_id": "int32", "aisle_id": "int16", "department_id": "int16"},
    )

    prior_orders = orders[orders["eval_set"] == "prior"]
    n_prior = prior_orders.groupby("user_id").size()
    keep_users = n_prior[n_prior >= MIN_PRIOR_ORDERS].index.to_numpy()

    prior_orders = prior_orders[prior_orders["user_id"].isin(keep_users)]
    train_orders = orders[(orders["eval_set"] == "train") & orders["user_id"].isin(keep_users)]

    # order_id -> user_id lookup array (order ids are small positive ints)
    order_user = np.full(orders["order_id"].max() + 1, -1, dtype=np.int32)
    order_user[prior_orders["order_id"].to_numpy()] = prior_orders["user_id"].to_numpy()
    prior_items = prior_items[order_user[prior_items["order_id"].to_numpy()] >= 0]

    return {
        "orders": orders,
        "prior_orders": prior_orders.reset_index(drop=True),
        "train_orders": train_orders.reset_index(drop=True),
        "prior_items": prior_items.reset_index(drop=True),
        "train_items": train_items,
        "products": products,
        "keep_users": keep_users,
        "order_user": order_user,
    }


# ---------------------------------------------------------------- features

def department_shares(data):
    """Matrix (n_users x 21): share of each user's prior items in each department."""
    users = data["keep_users"]
    dept_of = np.zeros(data["products"]["product_id"].max() + 1, dtype=np.int16)
    dept_of[data["products"]["product_id"].to_numpy()] = data["products"]["department_id"].to_numpy()

    user_index = np.full(users.max() + 1, -1, dtype=np.int32)
    user_index[users] = np.arange(len(users))

    item_user = data["order_user"][data["prior_items"]["order_id"].to_numpy()]
    item_dept = dept_of[data["prior_items"]["product_id"].to_numpy()] - 1  # 0..20
    key = user_index[item_user].astype(np.int64) * N_DEPARTMENTS + item_dept
    counts = np.bincount(key, minlength=len(users) * N_DEPARTMENTS).reshape(len(users), N_DEPARTMENTS)
    return counts / counts.sum(axis=1, keepdims=True)


def rank_products(prior_items):
    """Product ids sorted by the number of prior orders that contain them (most first)."""
    counts = prior_items.groupby("product_id")["order_id"].nunique()
    return counts.sort_values(ascending=False, kind="stable")


# ---------------------------------------------------------------- instance

def estimate_d_c(prior_items, order_store, n_stores, candidates):
    """d[s,k] = orders in s containing k / orders in s; c[s,k,l] = orders containing both / orders in s.

    order_store: Series order_id -> store for every prior order used (including orders
    with no candidate product, which still count in the denominator).
    """
    cand_index = {pid: i for i, pid in enumerate(candidates)}
    sub = prior_items[prior_items["product_id"].isin(cand_index)].drop_duplicates()
    order_ids = order_store.index.to_numpy()
    row_of = pd.Series(np.arange(len(order_ids)), index=order_ids)

    rows = row_of.loc[sub["order_id"].to_numpy()].to_numpy()
    cols = sub["product_id"].map(cand_index).to_numpy()
    M = sparse.csr_matrix((np.ones(len(rows), dtype=np.float64), (rows, cols)), shape=(len(order_ids), len(candidates)))

    store_of_row = order_store.to_numpy()
    n = len(candidates)
    d = np.zeros((n_stores, n))
    c = np.zeros((n_stores, n, n))
    n_orders = np.zeros(n_stores, dtype=int)
    for s in range(n_stores):
        Ms = M[store_of_row == s]
        N = Ms.shape[0]
        n_orders[s] = N
        d[s] = np.asarray(Ms.sum(axis=0)).ravel() / N
        co = (Ms.T @ Ms).toarray() / N
        np.fill_diagonal(co, 0.0)  # c is defined for pairs k != l only
        c[s] = co
    return d, c, n_orders


def build_instance(data, tier, labels=None, prior_items=None, prior_orders=None, ranking=None):
    """Build one tier's instance dict.

    labels: cluster label per kept user (computed here with k-means if None).
    prior_items / prior_orders: override the prior history (used by the velocity step).
    """
    cfg = TIERS[tier]
    S, n = cfg["n_stores"], cfg["n_candidates"]
    users = data["keep_users"]
    prior_items = data["prior_items"] if prior_items is None else prior_items
    prior_orders = data["prior_orders"] if prior_orders is None else prior_orders

    if labels is None:
        X = department_shares(data)
        labels = KMeans(n_clusters=S, random_state=SEED, n_init=10).fit_predict(X)
    store_of_user = pd.Series(labels, index=users)

    if ranking is None:
        ranking = rank_products(prior_items)
    staples = ranking.index[:N_STAPLES].to_numpy()
    candidates = ranking.index[N_STAPLES:N_STAPLES + n].to_numpy()

    order_store = pd.Series(store_of_user.loc[prior_orders["user_id"]].to_numpy(), index=prior_orders["order_id"].to_numpy())
    d, c, n_orders = estimate_d_c(prior_items, order_store, S, candidates)

    # held-out test orders: each user's train-set order, restricted to candidate products
    cand_index = {pid: i for i, pid in enumerate(candidates)}
    train = data["train_orders"][["order_id", "user_id"]]
    titems = data["train_items"]
    titems = titems[titems["product_id"].isin(cand_index) & titems["order_id"].isin(train["order_id"])]
    titems = titems.assign(k=titems["product_id"].map(cand_index)).merge(train, on="order_id")
    test_orders = [
        {"order_id": int(oid), "user_id": int(g["user_id"].iat[0]), "home_store": int(store_of_user.loc[g["user_id"].iat[0]]),
         "items": sorted(int(k) for k in set(g["k"]))}
        for oid, g in titems.groupby("order_id", sort=True)
    ]

    names = data["products"].set_index("product_id")["product_name"]
    users_per_store = np.bincount(labels, minlength=S)
    test_per_store = np.bincount([o["home_store"] for o in test_orders], minlength=S)

    return {
        "tier": tier,
        "stores": list(range(S)),
        "products": [{"index": i, "product_id": int(p), "name": names.loc[p]} for i, p in enumerate(candidates)],
        "capacity": [cfg["capacity"]] * S,
        "capacity_mode": cfg["capacity_mode"],
        "staples": [{"product_id": int(p), "name": names.loc[p]} for p in staples],
        "d": d.round(10).tolist(),
        "c": c.round(10).tolist(),
        "test_orders": test_orders,
        "meta": {
            "seed": SEED,
            "min_prior_orders": MIN_PRIOR_ORDERS,
            "n_users": int(len(users)),
            "users_per_store": users_per_store.tolist(),
            "prior_orders_per_store": n_orders.tolist(),
            "test_orders_per_store": test_per_store.tolist(),
            "n_train_orders_before_filter": int(len(train)),
            "n_test_orders": len(test_orders),
        },
    }


# ---------------------------------------------------------------- reporting

def print_summary(inst):
    m = inst["meta"]
    print(f"\n=== {inst['tier']}: {len(inst['stores'])} stores, {len(inst['products'])} candidates, "
          f"C_s = {inst['capacity'][0]} ({inst['capacity_mode']}) ===")
    print("Staples (always stocked, removed):", ", ".join(p["name"] for p in inst["staples"]))
    print(f"{'store':>5} {'users':>8} {'prior orders':>13} {'test orders':>12}")
    for s in inst["stores"]:
        print(f"{s:>5} {m['users_per_store'][s]:>8} {m['prior_orders_per_store'][s]:>13} {m['test_orders_per_store'][s]:>12}")
    print(f"test orders kept: {m['n_test_orders']} of {m['n_train_orders_before_filter']} "
          f"(dropped orders with no candidate product)")

    c = np.array(inst["c"])
    S, n, _ = c.shape
    triples = [(c[s, k, l], s, k, l) for s in range(S) for k in range(n) for l in range(k + 1, n)]
    triples.sort(reverse=True)
    name = [p["name"] for p in inst["products"]]
    print("10 largest c[s,k,l]:")
    for val, s, k, l in triples[:10]:
        print(f"  store {s}: {val:.4f}  {name[k]}  +  {name[l]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tier", default="all", choices=["all", *TIERS])
    ap.add_argument("--raw-dir", default=ROOT / "data" / "raw")
    ap.add_argument("--out-dir", default=ROOT / "data" / "instances")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tiers = list(TIERS) if args.tier == "all" else [args.tier]

    t0 = time.perf_counter()
    data = load_raw(args.raw_dir)
    t_load = time.perf_counter() - t0
    print(f"Loaded raw data in {t_load:.1f} s: {len(data['keep_users'])} users with >= {MIN_PRIOR_ORDERS} prior orders, "
          f"{len(data['prior_orders'])} prior orders, {len(data['prior_items'])} prior items")

    X = department_shares(data)
    ranking = rank_products(data["prior_items"])
    timings = {"load_s": round(t_load, 2)}
    for tier in tiers:
        t1 = time.perf_counter()
        labels = KMeans(n_clusters=TIERS[tier]["n_stores"], random_state=SEED, n_init=10).fit_predict(X)
        inst = build_instance(data, tier, labels=labels, ranking=ranking)
        timings[f"{tier}_s"] = round(time.perf_counter() - t1, 2)
        inst["meta"]["build_time_s"] = timings[f"{tier}_s"]
        with open(out_dir / f"{tier}.json", "w") as f:
            json.dump(inst, f)
        print_summary(inst)

    timings["total_s"] = round(time.perf_counter() - t0, 2)
    print(f"\nTimings (s): {timings}")
    with open(ROOT / "results" / "preprocess_timing.json", "w") as f:
        json.dump(timings, f, indent=2)


if __name__ == "__main__":
    main()

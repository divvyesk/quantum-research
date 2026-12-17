"""Step 9: evaluate a stocking plan on the held-out (train-set) orders.

fill_rate       share of test orders whose candidate items are all stocked at the home store
split_rate      share that need at least one item from another store (all items stocked somewhere)
unfillable_rate share with an item stocked nowhere (only possible for infeasible plans)
For a feasible plan, split_rate = 1 - fill_rate.
"""

import numpy as np

from qubo import plan_matrix


def order_outcomes(plan, instance):
    """Per test order: (filled at home, needs another store, unfillable) as boolean arrays."""
    X = plan_matrix(plan, instance).astype(bool)
    stocked_anywhere = X.any(axis=0)
    orders = instance["test_orders"]
    filled = np.empty(len(orders), dtype=bool)
    unfillable = np.empty(len(orders), dtype=bool)
    for i, o in enumerate(orders):
        items = o["items"]
        filled[i] = X[o["home_store"], items].all()
        unfillable[i] = not stocked_anywhere[items].all()
    split = ~filled & ~unfillable
    homes = np.array([o["home_store"] for o in orders])
    return filled, split, unfillable, homes


def evaluate(plan, instance):
    filled, split, unfillable, homes = order_outcomes(plan, instance)
    per_store = {int(s): float(filled[homes == s].mean()) if (homes == s).any() else None
                 for s in instance["stores"]}
    return {"fill_rate": float(filled.mean()), "split_rate": float(split.mean()),
            "unfillable_rate": float(unfillable.mean()), "per_store_fill_rate": per_store}

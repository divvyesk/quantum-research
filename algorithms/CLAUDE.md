# Q-PAIR project context

Source of truth: `Q-PAIR_Execution_Guide_v1.docx` (steps 1–12). Run steps in order.

Q-PAIR is a research prototype. We choose which products each dark store stocks so that
as many orders as possible are filled completely by one store.

- Decision `x[s,k] = 1` if store s stocks product k.
- Maximise `F(x) = sum_s sum_k d[s,k] x[s,k] + lambda * sum_s sum_{k<l} c[s,k,l] x[s,k] x[s,l]`
  - `d[s,k]` = share of orders in store s's catchment containing k
  - `c[s,k,l]` = share containing both k and l
- Constraints: each store holds exactly C_s products (small tier) or at most C_s (others);
  every product is stocked in at least one store; staples are always stocked and removed from the model.
- QUBO to MINIMISE: `H = -F + P1 * capacity penalty + P2 * coverage penalty`.
- All solvers read the same QUBO from `src/qubo.py`, except the exact ILP and the best-seller rule,
  which use the original model.

## Conventions
- Python: always run `.venv/bin/python` (the user's shell aliases `python` to system 3.9, which
  overrides venv activation).
- Libraries: pandas, numpy, scikit-learn, pulp (CBC), openjij, qiskit 2.x, qiskit-optimization 0.7.
- Keep code simple and readable, fix random seeds, time every solver with `time.perf_counter()`,
  append one row per run to `results/results.csv`. Never hard-code results.
- Report infeasible results instead of dropping them; report mean ± sd over seeds.
- Never build `qiskit.quantum_info.Statevector` straight from a `QAOAAnsatz` (dense 2^n x 2^n
  matrix, out of memory at 16 qubits): `transpile(..., basis_gates=["h","rx","rz","rzz","cx"])` first.
- Log every real problem and the fix in `results/errors.md`.

## Layout
- `data/raw/` — six Instacart CSVs; `data/instances/` — small/medium/large.json
- `src/` — preprocess.py, qubo.py, solvers/, evaluate.py, run_all.py
- `results/` — results.csv, qubo_check.csv, velocity.csv, errors.md, hardware.txt
- `figures/`

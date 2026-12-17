# Generated comparison tables

Produced by src/stats_tests.py from results.csv; do not edit by hand.

## Summary (mean ± sd over seeds)

| tier | solver | family | runs | vars | feasible runs | F | gap % | feasible share | P(opt) | fill rate | split rate | run time s | TTS s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | exact | classical | 1 | 72 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.052 | – |
| small | exact_lambda0 | classical (ablation) | 1 | 16 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.955 | – |
| small | bestseller | classical | 1 | 0 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.000 | – |
| small | sa | classical | 10 | 16 | 10/10 | 0.7383 ± 0.0000 | 0.00 ± 0.00 | 0.993 ± 0.002 | 0.0505 ± 0.0039 | 0.6199 | 0.3801 ± 0.0000 | 0.399 ± 0.005 | 0.036 ± 0.003 |
| small | sqa | quantum (simulated) | 10 | 16 | 10/10 | 0.7383 ± 0.0000 | 0.00 ± 0.00 | 1.000 | 0.7059 ± 0.0135 | 0.6199 | 0.3801 ± 0.0000 | 2.953 ± 0.405 | 0.011 ± 0.002 |
| small | qaoa_p1 | quantum (simulated) | 5 | 16 | 5/5 | 0.7364 ± 0.0043 | 0.26 ± 0.58 | 0.063 ± 0.015 | 0.0001 ± 0.0000 | 0.6179 ± 0.0045 | 0.3821 ± 0.0045 | 19.315 ± 1.446 | 79.035 ± 32.791 |
| small | qaoa_p2 | quantum (simulated) | 5 | 16 | 5/5 | 0.7316 ± 0.0062 | 0.91 ± 0.84 | 0.046 ± 0.030 | 0.0001 ± 0.0001 | 0.6158 ± 0.0045 | 0.3842 ± 0.0045 | 24.752 ± 2.501 | 392.675 ± 577.571 |
| small | qaoa_p3 | quantum (simulated) | 5 | 16 | 5/5 | 0.7285 ± 0.0110 | 1.33 ± 1.48 | 0.054 ± 0.067 | 0.0001 ± 0.0001 | 0.6117 ± 0.0097 | 0.3883 ± 0.0097 | 40.592 ± 3.641 | 725.919 ± 968.869 |
| small | qaoa_cvar_p3 | quantum (simulated) | 5 | 16 | 5/5 | 0.7342 ± 0.0056 | 0.55 ± 0.76 | 0.040 ± 0.036 | 0.0001 ± 0.0001 | 0.6172 ± 0.0044 | 0.3828 ± 0.0044 | 33.845 ± 1.918 | 296.894 ± 169.850 |
| small | random | control | 5 | 16 | 5/5 | 0.7206 ± 0.0106 | 2.39 ± 1.44 | 0.009 | 0.0000 | 0.6121 ± 0.0059 | 0.3879 ± 0.0059 | 0.011 ± 0.002 | 0.323 ± 0.059 |
| small | exact_lambda0.1 |  | 1 | 72 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 1.755 | – |
| small | exact_lambda0.25 |  | 1 | 72 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.062 | – |
| small | exact_lambda0.5 |  | 1 | 72 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.080 | – |
| small | exact_lambda2 |  | 1 | 72 | 1/1 | 0.7383 | 0.00 | – | – | 0.6199 | 0.3801 | 0.066 | – |
| medium | exact | classical | 1 | 165 | 1/1 | 0.9336 | 0.00 | – | – | 0.4919 | 0.5081 | 0.093 | – |
| medium | exact_lambda0 | classical (ablation) | 1 | 30 | 1/1 | 0.9274 | 0.66 | – | – | 0.4990 | 0.5010 | 0.040 | – |
| medium | bestseller | classical | 1 | 0 | 0/1 | 0.9474 | -1.48 | – | – | 0.5069 | 0.3172 | 0.000 | – |
| medium | sa | classical | 10 | 59 | 10/10 | 0.9065 ± 0.0097 | 2.90 ± 1.04 | 0.931 ± 0.008 | 0.0000 | 0.4675 ± 0.0160 | 0.5325 ± 0.0160 | 1.479 ± 0.030 | – (10 runs ∞) |
| medium | sqa | quantum (simulated) | 10 | 59 | 10/10 | 0.9292 ± 0.0040 | 0.47 ± 0.43 | 1.000 | 0.0002 ± 0.0004 | 0.4907 ± 0.0061 | 0.5093 ± 0.0061 | 8.933 ± 1.128 | 45.873 ± 11.426 (8 runs ∞) |
| medium | exact_lambda0.1 |  | 1 | 165 | 1/1 | 0.9336 | 0.00 | – | – | 0.4919 | 0.5081 | 0.100 | – |
| medium | exact_lambda0.25 |  | 1 | 165 | 1/1 | 0.9336 | 0.00 | – | – | 0.4919 | 0.5081 | 0.101 | – |
| medium | exact_lambda0.5 |  | 1 | 165 | 1/1 | 0.9336 | 0.00 | – | – | 0.4919 | 0.5081 | 0.247 | – |
| medium | exact_lambda2 |  | 1 | 165 | 1/1 | 0.9336 | 0.00 | – | – | 0.4919 | 0.5081 | 5.492 | – |
| large | exact | classical | 1 | 6330 | 1/1 | 5.5948 | 0.00 | – | – | 0.3379 | 0.6621 | 601.242 | – |
| large | exact_lambda0 | classical (ablation) | 1 | 250 | 1/1 | 5.5586 | 0.64 | – | – | 0.3512 | 0.6488 | 1.641 | – |
| large | bestseller | classical | 1 | 0 | 0/1 | 5.5715 | 0.41 | – | – | 0.3563 | 0.2749 | 0.000 | – |
| large | sa | classical | 10 | 425 | 10/10 | 4.3519 ± 0.0428 | 22.21 ± 0.76 | 0.907 ± 0.008 | 0.0000 | 0.2515 ± 0.0116 | 0.7485 ± 0.0116 | 15.591 ± 0.109 | – (10 runs ∞) |
| large | sqa | quantum (simulated) | 10 | 425 | 10/10 | 5.0098 ± 0.0303 | 10.45 ± 0.54 | 1.000 | 0.0000 | 0.2883 ± 0.0141 | 0.7117 ± 0.0141 | 83.786 ± 9.509 | – (10 runs ∞) |
| large | exact_lambda0.1 |  | 1 | 6330 | 1/1 | 5.5679 | 0.47 | – | – | 0.3522 | 0.6478 | 5.683 | – |
| large | exact_lambda0.25 |  | 1 | 6330 | 1/1 | 5.5829 | 0.20 | – | – | 0.3479 | 0.6521 | 78.885 | – |
| large | exact_lambda0.5 |  | 1 | 6330 | 1/1 | 5.5986 | -0.08 | – | – | 0.3453 | 0.6547 | 122.861 | – |
| large | exact_lambda2 |  | 1 | 6330 | 1/1 | 5.4216 | 3.09 | – | – | 0.3273 | 0.6727 | 123.206 | – |

## Hypothesis tests (Holm-adjusted over all tests)

| factor | tier | comparison | metric | test | mean A | mean B | p | p (Holm) | significant | better |
|---|---|---|---|---|---|---|---|---|---|---|
| accuracy | small | SQA vs SA | optimality_gap_pct | Mann-Whitney U | 1.504e-14 | 1.504e-14 | 1 | 1 | no | tie |
| accuracy | small | SQA vs SA | feasible_share | Mann-Whitney U | 1 | 0.9926 | 6.16e-05 | 0.00345 | yes | SQA |
| accuracy | small | SQA vs SA | p_opt | Mann-Whitney U | 0.7059 | 0.0505 | 0.000181 | 0.00934 | yes | SQA |
| computation time | small | SQA vs SA | runtime_s | Mann-Whitney U | 2.953 | 0.3993 | 0.000183 | 0.00934 | yes | SA |
| efficiency | small | SQA vs SA | fill_rate | Mann-Whitney U | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| accuracy | medium | SQA vs SA | optimality_gap_pct | Mann-Whitney U | 0.4674 | 2.901 | 0.00018 | 0.00934 | yes | SQA |
| accuracy | medium | SQA vs SA | feasible_share | Mann-Whitney U | 1 | 0.9313 | 6.34e-05 | 0.00349 | yes | SQA |
| accuracy | medium | SQA vs SA | p_opt | Mann-Whitney U | 0.0002 | 0 | 0.167 | 1 | no | SQA |
| computation time | medium | SQA vs SA | runtime_s | Mann-Whitney U | 8.933 | 1.479 | 0.000183 | 0.00934 | yes | SA |
| efficiency | medium | SQA vs SA | fill_rate | Mann-Whitney U | 0.4907 | 0.4675 | 0.0028 | 0.0847 | no | SQA |
| accuracy | large | SQA vs SA | optimality_gap_pct | Mann-Whitney U | 10.45 | 22.21 | 0.000183 | 0.00934 | yes | SQA |
| accuracy | large | SQA vs SA | feasible_share | Mann-Whitney U | 1 | 0.9068 | 6.39e-05 | 0.00349 | yes | SQA |
| accuracy | large | SQA vs SA | p_opt | Mann-Whitney U | 0 | 0 | 1 | 1 | no | tie |
| computation time | large | SQA vs SA | runtime_s | Mann-Whitney U | 83.79 | 15.59 | 0.000183 | 0.00934 | yes | SA |
| efficiency | large | SQA vs SA | fill_rate | Mann-Whitney U | 0.2883 | 0.2515 | 0.000183 | 0.00934 | yes | SQA |
| accuracy | small | qaoa_cvar_p3 vs uniform random | p_opt | Wilcoxon signed-rank (one-sample) | 7.796e-05 | 1.526e-05 | 0.0625 | 1 | no | QAOA |
| accuracy | small | qaoa_cvar_p3 vs uniform random | optimality_gap_pct | Mann-Whitney U | 0.5523 | 2.394 | 0.0661 | 1 | no | QAOA |
| accuracy | small | qaoa_cvar_p3 vs sa | p_opt | Mann-Whitney U | 7.796e-05 | 0.0505 | 0.00265 | 0.0847 | no | sa |
| computation time | small | qaoa_cvar_p3 vs sa | runtime_s | Mann-Whitney U | 33.84 | 0.3993 | 0.000666 | 0.0293 | yes | sa |
| accuracy | small | qaoa_cvar_p3 vs sqa | p_opt | Mann-Whitney U | 7.796e-05 | 0.7059 | 0.000666 | 0.0293 | yes | sqa |
| computation time | small | qaoa_cvar_p3 vs sqa | runtime_s | Mann-Whitney U | 33.84 | 2.953 | 0.000666 | 0.0293 | yes | sqa |
| accuracy | small | qaoa_p1 vs uniform random | p_opt | Wilcoxon signed-rank (one-sample) | 0.0001246 | 1.526e-05 | 0.0625 | 1 | no | QAOA |
| accuracy | small | qaoa_p1 vs uniform random | optimality_gap_pct | Mann-Whitney U | 0.2596 | 2.394 | 0.0442 | 1 | no | QAOA |
| accuracy | small | qaoa_p1 vs sa | p_opt | Mann-Whitney U | 0.0001246 | 0.0505 | 0.00265 | 0.0847 | no | sa |
| computation time | small | qaoa_p1 vs sa | runtime_s | Mann-Whitney U | 19.32 | 0.3993 | 0.000666 | 0.0293 | yes | sa |
| accuracy | small | qaoa_p1 vs sqa | p_opt | Mann-Whitney U | 0.0001246 | 0.7059 | 0.000666 | 0.0293 | yes | sqa |
| computation time | small | qaoa_p1 vs sqa | runtime_s | Mann-Whitney U | 19.32 | 2.953 | 0.000666 | 0.0293 | yes | sqa |
| accuracy | small | qaoa_p2 vs uniform random | p_opt | Wilcoxon signed-rank (one-sample) | 9.275e-05 | 1.526e-05 | 0.125 | 1 | no | QAOA |
| accuracy | small | qaoa_p2 vs uniform random | optimality_gap_pct | Mann-Whitney U | 0.9066 | 2.394 | 0.0897 | 1 | no | QAOA |
| accuracy | small | qaoa_p2 vs sa | p_opt | Mann-Whitney U | 9.275e-05 | 0.0505 | 0.00265 | 0.0847 | no | sa |
| computation time | small | qaoa_p2 vs sa | runtime_s | Mann-Whitney U | 24.75 | 0.3993 | 0.000666 | 0.0293 | yes | sa |
| accuracy | small | qaoa_p2 vs sqa | p_opt | Mann-Whitney U | 9.275e-05 | 0.7059 | 0.000666 | 0.0293 | yes | sqa |
| computation time | small | qaoa_p2 vs sqa | runtime_s | Mann-Whitney U | 24.75 | 2.953 | 0.000666 | 0.0293 | yes | sqa |
| accuracy | small | qaoa_p3 vs uniform random | p_opt | Wilcoxon signed-rank (one-sample) | 9.854e-05 | 1.526e-05 | 0.125 | 1 | no | QAOA |
| accuracy | small | qaoa_p3 vs uniform random | optimality_gap_pct | Mann-Whitney U | 1.33 | 2.394 | 0.289 | 1 | no | QAOA |
| accuracy | small | qaoa_p3 vs sa | p_opt | Mann-Whitney U | 9.854e-05 | 0.0505 | 0.00265 | 0.0847 | no | sa |
| computation time | small | qaoa_p3 vs sa | runtime_s | Mann-Whitney U | 40.59 | 0.3993 | 0.000666 | 0.0293 | yes | sa |
| accuracy | small | qaoa_p3 vs sqa | p_opt | Mann-Whitney U | 9.854e-05 | 0.7059 | 0.000666 | 0.0293 | yes | sqa |
| computation time | small | qaoa_p3 vs sqa | runtime_s | Mann-Whitney U | 40.59 | 2.953 | 0.000666 | 0.0293 | yes | sqa |
| efficiency | small | exact (seed 0) vs bestseller (seed 0) | fill_rate | McNemar exact (only-exact 0, only-bestseller 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | exact (seed 0) vs exact_lambda0 (seed 0) | fill_rate | McNemar exact (only-exact 0, only-exact_lambda0 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | sqa (seed 0) vs sa (seed 0) | fill_rate | McNemar exact (only-sqa 0, only-sa 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | sqa (seed 0) vs exact (seed 0) | fill_rate | McNemar exact (only-sqa 0, only-exact 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | sa (seed 0) vs exact (seed 0) | fill_rate | McNemar exact (only-sa 0, only-exact 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | qaoa_p3 (seed 0) vs exact (seed 0) | fill_rate | McNemar exact (only-qaoa_p3 0, only-exact 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | small | qaoa_p3 (seed 0) vs sqa (seed 0) | fill_rate | McNemar exact (only-qaoa_p3 0, only-sqa 0) | 0.6199 | 0.6199 | 1 | 1 | no | tie |
| efficiency | medium | exact (seed 0) vs bestseller (seed 0) | fill_rate | McNemar exact (only-exact 1825, only-bestseller 2353) | 0.4919 | 0.5069 | 3.24e-16 | 1.88e-14 | yes | bestseller |
| efficiency | medium | exact (seed 0) vs exact_lambda0 (seed 0) | fill_rate | McNemar exact (only-exact 1730, only-exact_lambda0 1981) | 0.4919 | 0.499 | 4.04e-05 | 0.0023 | yes | exact_lambda0 |
| efficiency | medium | sqa (seed 1) vs sa (seed 1) | fill_rate | McNemar exact (only-sqa 1994, only-sa 1319) | 0.4919 | 0.4728 | 7.02e-32 | 4.21e-30 | yes | sqa |
| efficiency | medium | sqa (seed 1) vs exact (seed 0) | fill_rate | McNemar exact (only-sqa 0, only-exact 0) | 0.4919 | 0.4919 | 1 | 1 | no | tie |
| efficiency | medium | sa (seed 1) vs exact (seed 0) | fill_rate | McNemar exact (only-sa 1319, only-exact 1994) | 0.4728 | 0.4919 | 7.02e-32 | 4.21e-30 | yes | exact |
| efficiency | large | exact (seed 0) vs bestseller (seed 0) | fill_rate | McNemar exact (only-exact 2528, only-bestseller 3629) | 0.3379 | 0.3563 | 7.05e-45 | 4.37e-43 | yes | bestseller |
| efficiency | large | exact (seed 0) vs exact_lambda0 (seed 0) | fill_rate | McNemar exact (only-exact 1644, only-exact_lambda0 2437) | 0.3379 | 0.3512 | 1.65e-35 | 1e-33 | yes | exact_lambda0 |
| efficiency | large | sqa (seed 5) vs sa (seed 0) | fill_rate | McNemar exact (only-sqa 9513, only-sa 6983) | 0.2991 | 0.2568 | 1.21e-86 | 7.59e-85 | yes | sqa |
| efficiency | large | sqa (seed 5) vs exact (seed 0) | fill_rate | McNemar exact (only-sqa 4239, only-exact 6568) | 0.2991 | 0.3379 | 6.25e-112 | 4e-110 | yes | exact |
| efficiency | large | sa (seed 0) vs exact (seed 0) | fill_rate | McNemar exact (only-sa 5424, only-exact 10283) | 0.2568 | 0.3379 | 0 | 0 | yes | exact |
| velocity | small | sqa vs sa | t_total_s | Welch t-test | 14.52 | 12.88 | 0.286 | 1 | no | sa |
| velocity | small | sqa vs exact | t_total_s | Welch t-test | 14.52 | 13.47 | 0.488 | 1 | no | exact |
| velocity | small | sa vs exact | t_total_s | Welch t-test | 12.88 | 13.47 | 0.673 | 1 | no | sa |
| velocity | medium | sqa vs sa | t_total_s | Welch t-test | 22.05 | 15.63 | 0.0224 | 0.559 | no | sa |
| velocity | medium | sqa vs exact | t_total_s | Welch t-test | 22.05 | 14.58 | 0.0163 | 0.44 | no | exact |
| velocity | medium | sa vs exact | t_total_s | Welch t-test | 15.63 | 14.58 | 0.57 | 1 | no | exact |
| velocity | large | sqa vs sa | t_total_s | Welch t-test | 97.29 | 31.65 | 0.0172 | 0.447 | no | sa |
| velocity | large | sqa vs exact | t_total_s | Welch t-test | 97.29 | 358.8 | 0.000277 | 0.0125 | yes | sqa |
| velocity | large | sa vs exact | t_total_s | Welch t-test | 31.65 | 358.8 | 7.01e-05 | 0.00372 | yes | sa |

## Empirical growth (least-squares fit on log scale)

| solver | x | model | b | R² | points |
|---|---|---|---|---|---|
| exact | n products (5 stores) | runtime = a * n^b | 2.97 | 0.773 | 6 |
| exact | model variables | runtime = a * vars^b | 1.52 | 0.776 | 6 |
| sa | n products (5 stores) | runtime = a * n^b | 1.38 | 0.990 | 6 |
| sa | model variables | runtime = a * vars^b | 1.47 | 0.993 | 6 |
| sqa | n products (5 stores) | runtime = a * n^b | 1.32 | 0.976 | 6 |
| sqa | model variables | runtime = a * vars^b | 1.40 | 0.980 | 6 |
| qaoa (statevector_s) | qubits | runtime = a * 2^(b * qubits) | 1.05 | 0.991 | 6 |
| qaoa (eval_10k_shots_s) | qubits | runtime = a * 2^(b * qubits) | 1.12 | 0.987 | 6 |
| qaoa (statevector memory) | qubits | bytes = 16 * 2^qubits | 1.00 | 1.000 | 9 |

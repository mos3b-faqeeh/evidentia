# Results tables v3 — regenerated 2026-11-08 from corrected analysis rows (no-failure rule fixed: requires the judge's own verdict, not the agent's claim)

Hierarchy: invalid → no_failure_claimed → exact_root_cause → other_annotated (pre/post) → near_miss_pm1 → off_event. Unit = trajectory; paired A−B with 4000-resample trajectory bootstrap.

## agentrx_gpt-4.1-mini  (44 trajectories × 3 run(s) per protocol)

| Outcome | A n (%) | A traj-rate | B n (%) | B traj-rate | A−B [95% CI] |
|---|---|---|---|---|---|
| Exact root cause | 32 (24%) | 0.24 | 30 (23%) | 0.23 | +0.02 [-0.11, +0.14] |
| Near-miss ±1 | 11 (8%) | 0.08 | 10 (8%) | 0.08 | +0.01 [-0.09, +0.11] |
| Other annotated (pre-critical) | 0 (0%) | 0.00 | 11 (8%) | 0.08 | -0.08 [-0.17, -0.02] |
| Other annotated (post-critical) | 18 (14%) | 0.14 | 15 (11%) | 0.11 | +0.02 [-0.05, +0.10] |
| Off-event | 48 (36%) | 0.36 | 66 (50%) | 0.50 | -0.14 [-0.28, +0.01] |
| No failure claimed | 23 (17%) | 0.17 | 0 (0%) | 0.00 | +0.17 [+0.07, +0.30] |

| View | A | B | A−B [95% CI] | Supported |
|---|---|---|---|---|
| V1 | 0.24 | 0.23 | +0.02 [-0.11, +0.14] | none |
| V2 | 0.33 | 0.30 | +0.02 [-0.11, +0.17] | none |
| V3 | 0.38 | 0.42 | -0.05 [-0.17, +0.08] | none |
| V4 | 0.46 | 0.50 | -0.04 [-0.18, +0.11] | none |

Near-miss direction: {'A+1': 11, 'A-1': 0, 'B+1': 7, 'B-1': 3}. Non-exact signed distance A: {'median': 13, 'later': 66, 'earlier': 11}; B: {'median': 1.0, 'later': 55, 'earlier': 47}.
Error composition A: {'near_miss_pm1': 11, 'other_annotated_post': 18, 'off_event': 48, 'no_failure_claimed': 23}; B: {'near_miss_pm1': 10, 'other_annotated_pre': 11, 'other_annotated_post': 15, 'off_event': 65}.
Run consistency (same step / same class): A 28/34, B 41/42 of 44.
Rationale coding A: {'ident': 45, 'rc': 30, 'diss': 0, 'diss_traj': 0, 'no_event': 26, 'ambiguous': 38, 'na': 23}; B: {'ident': 38, 'rc': 18, 'diss': 4, 'diss_traj': 2, 'no_event': 38, 'ambiguous': 56, 'na': 0}.

## agentrx_gpt-4o-mini  (44 trajectories × 3 run(s) per protocol)

| Outcome | A n (%) | A traj-rate | B n (%) | B traj-rate | A−B [95% CI] |
|---|---|---|---|---|---|
| Exact root cause | 22 (17%) | 0.17 | 21 (16%) | 0.16 | +0.01 [-0.12, +0.14] |
| Near-miss ±1 | 32 (24%) | 0.24 | 21 (16%) | 0.16 | +0.08 [-0.08, +0.25] |
| Other annotated (pre-critical) | 3 (2%) | 0.02 | 18 (14%) | 0.14 | -0.11 [-0.20, -0.02] |
| Other annotated (post-critical) | 6 (5%) | 0.05 | 6 (5%) | 0.05 | -0.00 [-0.06, +0.05] |
| Off-event | 69 (52%) | 0.52 | 66 (50%) | 0.50 | +0.02 [-0.17, +0.22] |

| View | A | B | A−B [95% CI] | Supported |
|---|---|---|---|---|
| V1 | 0.17 | 0.16 | +0.01 [-0.12, +0.14] | none |
| V2 | 0.41 | 0.32 | +0.09 [-0.11, +0.27] | none |
| V3 | 0.23 | 0.34 | -0.11 [-0.27, +0.05] | none |
| V4 | 0.48 | 0.50 | -0.02 [-0.23, +0.17] | none |

Near-miss direction: {'A+1': 25, 'A-1': 7, 'B+1': 15, 'B-1': 6}. Non-exact signed distance A: {'median': 7.0, 'later': 77, 'earlier': 33}; B: {'median': -2, 'later': 39, 'earlier': 72}.
Error composition A: {'near_miss_pm1': 29, 'other_annotated_pre': 3, 'other_annotated_post': 5, 'off_event': 63}; B: {'near_miss_pm1': 19, 'other_annotated_pre': 16, 'other_annotated_post': 5, 'off_event': 59}.
Run consistency (same step / same class): A 34/38, B 44/44 of 44.
Rationale coding A: {'ident': 13, 'rc': 10, 'diss': 0, 'diss_traj': 0, 'no_event': 12, 'ambiguous': 107, 'na': 0}; B: {'ident': 6, 'rc': 3, 'diss': 3, 'diss_traj': 1, 'no_event': 9, 'ambiguous': 117, 'na': 0}.

## agentrx_gpt-4.1  (44 trajectories × 3 run(s) per protocol)

| Outcome | A n (%) | A traj-rate | B n (%) | B traj-rate | A−B [95% CI] |
|---|---|---|---|---|---|
| Exact root cause | 36 (27%) | 0.27 | 18 (14%) | 0.14 | +0.14 [-0.02, +0.28] |
| Near-miss ±1 | 16 (12%) | 0.12 | 12 (9%) | 0.09 | +0.03 [-0.06, +0.13] |
| Other annotated (pre-critical) | 2 (2%) | 0.02 | 9 (7%) | 0.07 | -0.05 [-0.13, +0.01] |
| Other annotated (post-critical) | 25 (19%) | 0.19 | 24 (18%) | 0.18 | +0.01 [-0.11, +0.14] |
| Off-event | 52 (39%) | 0.39 | 69 (52%) | 0.52 | -0.13 [-0.29, +0.03] |
| No failure claimed | 1 (1%) | 0.01 | 0 (0%) | 0.00 | +0.01 [+0.00, +0.02] |

| View | A | B | A−B [95% CI] | Supported |
|---|---|---|---|---|
| V1 | 0.27 | 0.14 | +0.14 [-0.00, +0.28] | none |
| V2 | 0.39 | 0.23 | +0.17 [+0.00, +0.33] | none |
| V3 | 0.48 | 0.39 | +0.09 [-0.07, +0.25] | none |
| V4 | 0.60 | 0.48 | +0.12 [-0.05, +0.29] | none |

Near-miss direction: {'A+1': 12, 'A-1': 4, 'B+1': 4, 'B-1': 8}. Non-exact signed distance A: {'median': 13, 'later': 72, 'earlier': 23}; B: {'median': 2.0, 'later': 66, 'earlier': 48}.
Error composition A: {'near_miss_pm1': 17, 'other_annotated_pre': 2, 'other_annotated_post': 26, 'off_event': 54, 'no_failure_claimed': 1}; B: {'near_miss_pm1': 11, 'other_annotated_pre': 8, 'other_annotated_post': 21, 'off_event': 61}.
Run consistency (same step / same class): A 31/36, B 35/40 of 44.
Rationale coding A: {'ident': 47, 'rc': 29, 'diss': 0, 'diss_traj': 0, 'no_event': 46, 'ambiguous': 38, 'na': 1}; B: {'ident': 40, 'rc': 11, 'diss': 2, 'diss_traj': 2, 'no_event': 58, 'ambiguous': 34, 'na': 0}.

## te_gpt-4.1-mini  (40 trajectories × 1 run(s) per protocol)

| Outcome | A n (%) | A traj-rate | B n (%) | B traj-rate | A−B [95% CI] |
|---|---|---|---|---|---|
| Exact root cause | 6 (15%) | 0.15 | 6 (15%) | 0.15 | +0.00 [-0.15, +0.12] |
| Near-miss ±1 | 4 (10%) | 0.10 | 4 (10%) | 0.10 | +0.00 [-0.12, +0.12] |
| Off-event | 18 (45%) | 0.45 | 30 (75%) | 0.75 | -0.30 [-0.47, -0.12] |
| No failure claimed | 12 (30%) | 0.30 | 0 (0%) | 0.00 | +0.30 [+0.15, +0.45] |

| View | A | B | A−B [95% CI] | Supported |
|---|---|---|---|---|
| V1 | 0.15 | 0.15 | +0.00 [-0.12, +0.12] | none |
| V2 | 0.25 | 0.25 | +0.00 [-0.15, +0.15] | none |
| V3 | 0.15 | 0.15 | +0.00 [-0.15, +0.15] | none |
| V4 | 0.25 | 0.25 | +0.00 [-0.15, +0.15] | none |

Near-miss direction: {'A+1': 2, 'A-1': 2, 'B+1': 3, 'B-1': 1}. Non-exact signed distance A: {'median': 1.5, 'later': 13, 'earlier': 9}; B: {'median': 0.0, 'later': 17, 'earlier': 17}.
Error composition A: {'near_miss_pm1': 12, 'off_event': 53, 'no_failure_claimed': 35}; B: {'near_miss_pm1': 12, 'off_event': 88}.
Run consistency (same step / same class): A 40/40, B 40/40 of 40.
Rationale coding A: {'ident': 5, 'rc': 5, 'diss': 0, 'diss_traj': 0, 'no_event': 12, 'ambiguous': 11, 'na': 12}; B: {'ident': 6, 'rc': 6, 'diss': 1, 'diss_traj': 1, 'no_event': 16, 'ambiguous': 18, 'na': 0}.

## te_gpt-4o-mini  (40 trajectories × 1 run(s) per protocol)

| Outcome | A n (%) | A traj-rate | B n (%) | B traj-rate | A−B [95% CI] |
|---|---|---|---|---|---|
| Exact root cause | 3 (8%) | 0.07 | 9 (22%) | 0.23 | -0.15 [-0.28, -0.03] |
| Near-miss ±1 | 4 (10%) | 0.10 | 4 (10%) | 0.10 | +0.00 [-0.12, +0.12] |
| Off-event | 33 (82%) | 0.82 | 27 (68%) | 0.68 | +0.15 [+0.00, +0.33] |

| View | A | B | A−B [95% CI] | Supported |
|---|---|---|---|---|
| V1 | 0.07 | 0.23 | -0.15 [-0.28, -0.03] | B>A |
| V2 | 0.17 | 0.33 | -0.15 [-0.30, +0.03] | none |
| V3 | 0.07 | 0.23 | -0.15 [-0.30, -0.03] | B>A |
| V4 | 0.17 | 0.33 | -0.15 [-0.30, +0.00] | none |

Near-miss direction: {'A+1': 2, 'A-1': 2, 'B+1': 1, 'B-1': 3}. Non-exact signed distance A: {'median': 2, 'later': 21, 'earlier': 16}; B: {'median': 2, 'later': 17, 'earlier': 14}.
Error composition A: {'near_miss_pm1': 11, 'off_event': 89}; B: {'near_miss_pm1': 13, 'off_event': 87}.
Run consistency (same step / same class): A 40/40, B 40/40 of 40.
Rationale coding A: {'ident': 3, 'rc': 3, 'diss': 2, 'diss_traj': 2, 'no_event': 14, 'ambiguous': 23, 'na': 0}; B: {'ident': 17, 'rc': 17, 'diss': 14, 'diss_traj': 14, 'no_event': 4, 'ambiguous': 19, 'na': 0}.
## Controlled framing experiment (added after main analysis; RQ6)

Same serialization, same schema (no_failure / cannot_localize / step), one framing sentence changed. 44 trajectories x 3 runs x 3 judges = 792 judgments, all parsed. A = "first unrecovered failure", B = "first mistake by responsible agent".

    
    ==== gpt-4.1-mini  (A = F_UNRECOVERED, B = F_MISTAKE; 264 judgments)
    outcome                    A n(%)     B n(%)   diff           95% CI  perm p
    exact_root_cause        35 ( 27%)  30 ( 23%)  +0.04 [-0.05, +0.12]   0.626
    near_miss_pm1           19 ( 14%)  14 ( 11%)  +0.04 [+0.01, +0.08]   0.121
    other_annotated_pre      4 (  3%)   1 (  1%)  +0.02 [+0.00, +0.07]   1.000
    other_annotated_post    21 ( 16%)  31 ( 23%)  -0.08 [-0.15, -0.02]   0.062
    off_event               44 ( 33%)  32 ( 24%)  +0.09 [-0.01, +0.20]   0.125
    no_failure_claimed       9 (  7%)   5 (  4%)  +0.03 [+0.00, +0.08]   0.503
    cannot_localize          0 (  0%)  19 ( 14%)  -0.14 [-0.24, -0.06]   0.004
      A: misses signed dist median +18 (later 75, earlier 13); pre-critical unique traj 2; near-miss dir {'+1': 16, '-1': 3}
      B: misses signed dist median +24 (later 71, earlier 7); pre-critical unique traj 1; near-miss dir {'+1': 11, '-1': 3}
    
    ==== gpt-4o-mini  (A = F_UNRECOVERED, B = F_MISTAKE; 264 judgments)
    outcome                    A n(%)     B n(%)   diff           95% CI  perm p
    exact_root_cause        11 (  8%)  16 ( 12%)  -0.04 [-0.08, -0.01]   0.129
    near_miss_pm1           19 ( 14%)  20 ( 15%)  -0.01 [-0.11, +0.11]   1.000
    other_annotated_pre      3 (  2%)   3 (  2%)  +0.00 [+0.00, +0.00]   1.000
    other_annotated_post    12 (  9%)   9 (  7%)  +0.02 [-0.05, +0.09]   1.000
    off_event               34 ( 26%)  72 ( 55%)  -0.29 [-0.42, -0.16]   0.000
    no_failure_claimed       3 (  2%)   5 (  4%)  -0.02 [-0.05, +0.00]   1.000
    cannot_localize         50 ( 38%)   7 (  5%)  +0.33 [+0.20, +0.45]   0.000
      A: misses signed dist median +4 (later 44, earlier 24); pre-critical unique traj 1; near-miss dir {'+1': 12, '-1': 7}
      B: misses signed dist median -4 (later 35, earlier 69); pre-critical unique traj 1; near-miss dir {'+1': 12, '-1': 8}
    
    ==== gpt-4.1  (A = F_UNRECOVERED, B = F_MISTAKE; 264 judgments)
    outcome                    A n(%)     B n(%)   diff           95% CI  perm p
    exact_root_cause        35 ( 27%)  23 ( 17%)  +0.09 [+0.02, +0.18]   0.063
    near_miss_pm1           18 ( 14%)  10 (  8%)  +0.06 [-0.03, +0.16]   0.376
    other_annotated_pre     11 (  8%)  15 ( 11%)  -0.03 [-0.08, +0.00]   0.503
    other_annotated_post    18 ( 14%)  24 ( 18%)  -0.05 [-0.12, +0.01]   0.379
    off_event               50 ( 38%)  55 ( 42%)  -0.04 [-0.14, +0.05]   0.548
    cannot_localize          0 (  0%)   5 (  4%)  -0.04 [-0.10, +0.00]   0.250
      A: misses signed dist median +5 (later 71, earlier 26); pre-critical unique traj 4; near-miss dir {'+1': 12, '-1': 6}
      B: misses signed dist median +3 (later 70, earlier 34); pre-critical unique traj 5; near-miss dir {'+1': 7, '-1': 3}

## Who&When external check (184 trajectories, 1 run, both protocols, 2 mini judges)

Prespecified primary: exact B - A for gpt-4.1-mini, expected positive (labels share Protocol B's definition).

| | 4.1-mini A | 4.1-mini B | 4o-mini A | 4o-mini B |
|---|---|---|---|---|
| exact | 24 (13%) | 70 (38%) | 30 (16%) | 50 (27%) |
| near-miss | 32 | 15 | 46 | 30 |
| off-event | 78 | 97 | 107 | 103 |
| no failure claimed | 50 (27%) | 2 | 1 | 0 |
| exact B-A [CI] | +0.25 [+0.18, +0.33] | | +0.11 [+0.03, +0.18] | |

Specificity (see ww184_specificity_results.json): annotation-aware AUROC 0.91/0.92 (4.1-mini), 0.77/0.67 (4o-mini); label-free AUROC 0.55/0.50/0.49/0.54.

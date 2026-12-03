# Amendment 13: registered results

Registration: osf.io/54ncq (registered 2026-12-03 12:48 UTC+2; files posted in osf.io/cwkd9 at 12:42).
Run: code/s34_amendment13.py, SHA-256 56bfa28c...890d8, seed 20261203, started after registration
(log: results/A13_run.log; decisions: results/A13_decision.json). P2 primary unless stated. Errors are in
luminal A quantile (q_A) points. All values below are copied from the deposited A13_*.csv files.

## Verdicts under the rules fixed in the amendment
| Analysis | Rule | Verdict |
|---|---|---|
| M1 leave-one-cohort-out | abs(predicted - resampled slope) <= 0.10, K and ACC, every held-out cohort | Met (largest 0.097, TCGA-BRCA, K) |
| M2 correction without a reference test | SK with EM-estimated share below K in all cohorts | Met |
| M2 (ACC offset) | ACC offset with EM share below ACC in all cohorts | Met |
| M3 case mix vs scoring variation | ratio > 1 in all cohorts (R = 0.71, lambda = 0.5) | Not met: scoring variation larger (ratios 0.23 to 0.27) |
| M4 net benefit | 95% interval excludes 0 | Yes in METABRIC and SCAN-B, in opposite directions |
| M5, M6 | descriptive | see below |

## M1 (A13_M1_loco.csv)
Held-out slope error, pooled points: K 0.097 / 0.091 / 0.031 and ACC 0.080 / 0.090 / 0.050 (TCGA-BRCA / METABRIC /
SCAN-B). The model under-predicted the K slope in every held-out cohort (predicted -0.28 to -0.33 against resampled
-0.36 to -0.39). Location RMSE 2.8 to 4.9 points (in-sample 1.2 to 2.2).

## M2 (A13_M2_summary.csv, A13_M2_prevalence_error.csv)
Unlabeled target of 400, source and target shares differing (METABRIC / SCAN-B / TCGA-BRCA):
- K 8.8 / 10.6 / 10.4; SK with EM share 4.9 / 5.3 / 5.2; SK oracle 4.5 / 4.9 / 4.9; SK adjusted count 5.1 / 5.5 / 5.5.
- ACC 12.0 / 12.0 / 12.6; ACC offset with EM share 3.2 / 4.1 / 4.2; oracle 2.0 / 3.5 / 3.3.
- Share estimated by EM within 3.3 / 2.8 / 3.3 points RMSE (adjusted count 4.2 / 3.6 / 4.1); with 150 unlabeled
  tumors 4.5 / 3.8 / 4.5.
- Targets of 150: K 8.8 / 10.6 / 10.4; SK EM 5.0 / 5.3 / 5.4; ACC offset EM 3.6 / 4.3 / 4.6.
- When source and target shares were equal, estimation cost little: K 4.4 / 4.8 / 4.7, SK EM 4.7 / 5.0 / 5.1.
P1 results are in the files.

## M2b (A13_M2b_natural_subgroups.csv), SCAN-B tumor size, P2
- Large to small: K 2.7, SK EM 1.8, SK oracle 1.4 (EM share 19% against 24% true).
- Small to large: K 4.8, SK EM 13.9, SK oracle 11.5 (EM share 47% against 42% true).
The correction fails between natural subgroups whose score distributions differ within subtype (as in Amendment 12).

## M3 (A13_M3_summary.csv), K, n = 400, shares 25% to 65%
Case-mix SD 4.8 / 5.5 / 5.7 points (METABRIC / SCAN-B / TCGA-BRCA). Measurement SD, primary scenario (R 0.71,
half laboratory shift): 21.0 / 21.4 / 20.8; ratio 0.23 / 0.26 / 0.27. With per-tumor error only (lambda 0), R 0.71:
measurement SD 4.9 / 4.8 / 6.5, ratio 0.99 / 1.17 / 0.87; R 0.94: ratio 3.0 / not estimable (noise below
sampling) / 3.1. YJ: case-mix SD 0.2 to 0.3, measurement SD as for K. Laboratory-level shifts dominate; per-tumor
scoring noise moves the threshold about as much as case mix.

## M4 (A13_M4_summary.csv), net benefit, threshold derived at 25% minus at 65% luminal B, mean over pt 0.10-0.25
- METABRIC (120 months, 292 events): -31.0 per 1,000 (95% CI -45.8 to -17.1).
- SCAN-B (60 months, 201 events): +14.9 per 1,000 (7.6 to 21.5).
- TCGA-BRCA (60 months, 50 events; descriptive): -22.4 (-58.5 to 7.9).
The case mix of the derivation series changed net benefit by 15 to 31 per 1,000 patients; which threshold was
better depended on the cohort. Outcomes reflect treatment received; this is prognostic net benefit.

## M5 (A13_M5_ki67_optima.csv, A13_M5_grey_zone.csv)
- GSE81538: K and ACC Ki-67 optima at shares 15% to 65% all lay between 5% and 30% (K 15%; ACC 25% to 10%).
- RNA band (q_A 26.5 to 93.9): 90% (SCAN-B) to 100% (TCGA-BRCA, METABRIC) of tumors relabeled between the 25% and
  65% thresholds fell inside it, but the band held 54% to 59% of luminal tumors (P2). The 95% range of K-derived
  q_A lay inside the band in TCGA-BRCA only (upper limits 94.4 and 96.0 in METABRIC and SCAN-B).

## M6 (A13_M6_*.csv)
- Case-mix share of variance (K, n = 400, 25% to 65%): METABRIC 0.54 (0.52 to 0.56), SCAN-B 0.65 (0.63 to 0.67),
  TCGA-BRCA 0.62 (0.59 to 0.64).
- K slopes by range: 15% to 45% -0.39 / -0.24 / -0.28; 45% to 65% -0.44 / -0.46 / -0.51 (METABRIC / SCAN-B /
  TCGA-BRCA). These match the post hoc values cited in manuscript v3.3 (0.44 to 0.51 against 0.24 to 0.39).
- Sample size for a 95% half-width of 5 points (extrapolated from n = 1,000): 96 to 3,029 depending on cohort
  and share; for 10 points, 24 to 758. Full table in A13_M6_planning.csv.

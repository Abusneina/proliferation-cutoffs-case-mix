# Amendment 14 results record

Written 2026-12-03 14:26 UTC+2, after the registered run of `code/s38_amendment14.py`
(SHA-256 dd0b22e5..., frozen 14:00, posted 14:06, registered osf.io/6dxpj 14:09; run 14:22 to 14:24, exit 0).
Seed 2026120314. Protected logs `A11_run.log` and `A13_run.log` unchanged (SHA-256 checked after the run).
18-gene score (P2); errors in luminal A quantile points.

## Registered verdict

- (i) Within-cohort flag rate (label shift holds): TCGA-BRCA 5.2%, METABRIC 3.4%, SCAN-B 7.4% (500 tests each). Rule <= 10%: **met**.
- (ii) SCAN-B size split, small to large tumors (the failing direction): 21% of 100 bootstrap source sets flagged. Rule >= 80%: **not met**.
- Verdict under the fixed rules: D1 is **calibrated but unable to detect the spectrum difference that defeated the correction**. The article states that no test on unlabeled scores was found that warns of this failure.

## D1b, SCAN-B natural subgroups (reported without a criterion)

| Split, direction | Flagged (%) | RMSE kappa at EM share | RMSE if not flagged | RMSE if flagged | Whole subgroup p (signed error) |
|---|---|---|---|---|---|
| Size, 20 mm or less to more | 21 | 13.7 | 13.6 | 13.8 | 0.089 (-12.3) |
| Size, more to 20 mm or less | 70 | 1.9 | 1.7 | 1.9 | 0.020 (+1.5) |
| Node-negative to positive | 13 | 14.5 | 14.6 | 13.9 | 0.099 (-11.9) |
| Node-positive to negative | 56 | 2.0 | 2.0 | 2.1 | 0.030 (+2.0) |
| Age under 50 to 50 or older | 10 | 2.1 | 2.1 | 2.1 | 0.861 (+2.7) |
| Age 50 or older to under 50 | 5 | 12.3 | 12.4 | 10.9 | 0.257 (-15.0) |

The diagnostic flagged most often in the directions where the correction worked (errors about 2) and seldom in the
directions where it failed (errors 12 to 15); within each direction, flagged and unflagged source sets had similar errors.

## D2, relabeling zone against bands of equal width (descriptive)

- Relabeling zone (narrowest band containing every tumor relabeled between the 25% and 65% kappa thresholds):
  luminal A quantiles 73.8-91.2 (TCGA-BRCA), 75.9-91.7 (METABRIC), 79.3-95.2 (SCAN-B); 16.6% to 18.0% of luminal tumors.
- IKWG band (26.5-93.9): relabeled tumors inside 100%, 100%, 90.3%; luminal tumors inside 59.4%, 54.2%, 54.4%.
- Equal-width bands (67.3 points): relabeled tumors inside ranged from 0% (lower limit 0) to 100%; at least 90% only for
  lower limits 22.5 to 32.5 (TCGA-BRCA, METABRIC) and 27.5 to 32.5 (SCAN-B), i.e. when the upper limit reaches about 90.
  Luminal tumors inside: 43.6% to 70.6%.
- Reading: the IKWG band holds most relabeled tumors because its upper limit lies at the top of the relabeling zone, not
  because of its width alone; a band confined to the zone would leave about one in six luminal tumors indeterminate.

## Files

`results/A14_D1_within(.csv.gz, _summary.csv)`, `A14_D1_natural(.csv.gz, _summary.csv)`, `A14_D2_bands.csv`,
`A14_decision.json`, `A14_run.log`. Test outputs (`*_SELFTEST*`, `*_DRYRUN*`) committed before the run (see posting record).

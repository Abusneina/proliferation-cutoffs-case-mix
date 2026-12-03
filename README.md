# Case mix of the derivation series and Ki-67 cut-offs for luminal A versus luminal B breast cancer

Code, frozen protocol documents, error logs, result tables and literature-review records for the manuscript:

> Abusneina AM. Case mix of the derivation series and Ki-67 cut-offs for luminal A versus luminal B breast cancer: a predictive model and a correction. Manuscript prepared for *Modern Pathology*.
>
> Earlier versions (v1.x) accompanied: Agreement-optimized proliferation cut-offs for luminal A versus luminal B breast cancer depend on case mix: an analysis of six cohorts.

Author: Abdelmuhsen M. Abusneina, Department of Molecular Diagnostics, Faculty of Biomedical Sciences, University of Benghazi, Libya. ORCID [0000-0001-9909-5588](https://orcid.org/0000-0001-9909-5588). Contact: abdelmuhsen.abusneina@uob.edu.ly

## Registrations

| Document | Registration |
|---|---|
| Literature-review protocol v1.0 | https://osf.io/pc9wm |
| Amendment 7 (GSE81538, pathologist-scored Ki-67) | https://osf.io/p5hb7 |
| Amendments 8 and 9 (gene-disjoint score; overall survival) | https://osf.io/su2hg (DOI 10.17605/OSF.IO/SU2HG) |
| Amendment 10 (independent cohorts GSE25066 and SMC 2018) | https://osf.io/db7a8 (DOI 10.17605/OSF.IO/DB7A8) |
| Amendment 11 (case mix against sampling, derivation criteria, relabelling, binormal model; Ki-67 arm) | https://osf.io/vhg4s (submitted 2026-11-03 18:55 UTC+2) |
| All frozen documents, error logs and freeze records | https://osf.io/cwkd9 |

The timing of every frozen document, and what was known when each was frozen, is in Table 4 of the manuscript and in `protocol/`. The gene list and Amendments 2 to 6 were posted on OSF after their analyses; their timing rests on the author's file records (see Error Log 3).

## Repository layout

| Folder | Contents |
|---|---|
| `code/` | Analysis scripts, archived exactly as run (see "Paths" below) |
| `code/aux/` | Gene-symbol availability check and draft gene lists used for Amendment 8 |
| `protocol/` | Frozen gene list, Amendments 2 to 10 (drafts and frozen versions), freeze records with SHA-256 hashes, error logs 1 to 5, search log for independent cohorts, literature-review protocol |
| `results/` | Result tables (CSV, JSON), run logs and results records for each amendment |
| `posthoc/` | Post hoc analyses added after external review (Error Log 5), with their outputs |
| `litreview/` | Search logs, the 183 retrieved records, screening workbooks, decisions of both reviewers, full-text first-pass extraction, citation-search logs, protocol deviation 1, the stage 2 comparison and the check of the Holm et al. 2021 cut-off rule |
| `figures/` | Manuscript and supplementary figures (600 dpi) |
| `data/` | TCGA-BRCA clinical files as downloaded from cBioPortal (public) |
| `manuscript/` | Manuscript source (content.py, build.py, build_docx.js) and the built .docx |
| `online_resources_docx/` | Online Resources 1 to 4 as Word files (built by s30) |
| `litreview/recovered/` | One literature file recovered from the submitted Online Resource 3 (the original was not archived) |

## Scripts, in run order

| Script | Analysis | Manuscript |
|---|---|---|
| `s00_raw_inflate.py` | Utility: recovers one entry from a split zip archive | Data handling |
| `s01_build_cohorts.py` | TCGA-BRCA and METABRIC cohorts; scores P1 (MKI67) and P2 (18-gene) | Methods: Cohorts, Proliferation scores |
| `s02_cutoff_sweep.py` | Cut-off sweep against PAM50 (A1 to A4) | Results: agreement-optimal cut-off |
| `s03_discordant_zone.py` | Amendment 2: discordant group and outcome contrasts | Results: patients whose label depends on the cut-off |
| `s04_figures.py`, `s05_fig2_corrected.py` | Early figures (300 dpi); s05 replaces a figure withdrawn under Error Log 1 | Superseded by s16 to s18 |
| `s06_scanb_clinical.py` | Parses GSE96058 series matrices into one clinical table | SCAN-B cohort |
| `s07_scanb_confirmatory.py` | SCAN-B cohort, sweep, outcomes (Amendments 3 to 5) | Results: SCAN-B |
| `s08_prevalence_mechanism.py` | Amendment 6: Youden scales and prevalence resampling (E1 to E3) | Results: movement with case mix; Table 2 |
| `s09_fig4_mechanism.py` | Early mechanism figure | Superseded |
| `s10_condense.py` | Literature screening helper: keyword condensation of records | Online Resource 3 |
| `s11_gse81538_amendment7.py` | Amendment 7: registered test in GSE81538 (C1 to C3) | Results: test with frozen predictions |
| `s12_exploratory_slope_vs_separation.py` | Exploratory: slope against separation for normal scores | Results: simulation (post hoc) |
| `s13_fig4.py`, `s14_jitter_robustness.py` | Exploratory: observed Ki-67 distributions at large N; random tie-breaking | Results: simulation (post hoc) |
| `s15_slope_ci.py` | Exploratory: patient-level bootstrap CI of the C1 slope | Results (post hoc) |
| `s16_figures_600dpi.py`, `s17_fig2_600dpi.py`, `s18_fig4_600dpi.py` | Final figures 1 to 4 at 600 dpi | Figures |
| `s19_scanb_supplement_figs.py` | SCAN-B supplementary panels | Online Resource 4 |
| `s20_online_resources.py` | Builds Online Resources 1 to 4 (PDF) | Online Resources |
| `s21_amendment8.py` | Amendment 8: gene-disjoint scores P3, P3m, P4 | Results: a score sharing no gene with PAM50 |
| `s22_amendment9.py` | Amendment 9: overall survival in all cohorts, pooled | Results: overall survival |
| `s23_amendment10.py` | Amendment 10, frozen script (SHA-256 b0df341cc4e829c7b7803f27095500894afee6eaf19eb914e1404aa413af3497) | Results: independent cohorts (registered test not done, Error Log 4) |
| `s24_amendment10_exploratory_ER-all508.py` | Post hoc exploratory rerun of s23 with the ER field recorded for all 508 samples (one-line change) | Results: independent cohorts (exploratory) |
| `posthoc/ph1_scale_check.py` | Post hoc (Error Log 5): observed optima as percentiles of the luminal set; resampling slope in score units and the slope of a fixed cut-off (P1, P2) | Results; Table 2; Online Resource 4, Table S22 |
| `posthoc/ph2_score_units_P3.py` | Post hoc (Error Log 5): the same for P3 and for GSE81538, using the Amendment 8 scoring functions unchanged | Results; Online Resource 4, Table S22 |
| `s25_prisma_flow.py` | PRISMA 2020 flow diagram for the literature component (Fig. S-L1); counts taken from the search and citation-search logs | Online Resource 3 |
| `s27_amendment11.py` | Amendment 11, frozen script (SHA-256 aa17d477f9c9bf4d44dbd87244d95be9a4ffd793157bf7a709429f3da6f47fad); `--dryrun` permutes labels | Results: movement with case mix, case mix against sampling, transfer, relabelling; Tables 2 and 4 |
| `s28_amendment11_ki67_arm.py` | Amendment 11 conditional Ki-67 arm (GSE81538), importing s27 unchanged; hash in Error Log 6 | Results: pathologist-scored Ki-67; Table 4 |
| `s29_fig4_amendment11.py` | Figure 4 (600 dpi) | Fig. 4 |
| `s30_online_resources_docx.py` | Online Resources 1 to 4 as Word files (runs the s20 table code through a .docx layer and adds Amendment 11) | Online Resources |

Scripts s27 to s30 use paths relative to the repository and run as they are (`python3 -I code/s27_amendment11.py`); s28 takes the path to GSE81538_series_matrix.txt.gz as its argument.

Scripts marked exploratory or post hoc were not pre-specified and are labeled as such in the manuscript.

## Data sources (not redistributed)

| Cohort | Source | File (MD5) |
|---|---|---|
| TCGA-BRCA PanCancer Atlas | cBioPortal datahub, `brca_tcga_pan_can_atlas_2018` | `data_mrna_seq_v2_rsem.txt` (18d0267b0338b2d27ed023962bd88050) |
| METABRIC | cBioPortal datahub, `brca_metabric` | `data_mrna_illumina_microarray.txt` (a62c864b3f927cb965f0247d63fcf880) |
| SCAN-B | GEO GSE96058 | `GSE96058_gene_expression_3273_samples_and_136_replicates_transformed.csv.gz` (4362d1d9b5e80a6e1409cd7b9dc4a0ab), plus both series matrix files |
| GSE81538 | GEO GSE81538 | `GSE81538_gene_expression_405_transformed.csv.gz` (a51f0b2b60af070d43dacb7245b69294) and `GSE81538_series_matrix.txt.gz` |
| GSE25066 | GEO GSE25066; platform GPL96 | `GSE25066_series_matrix.txt.gz` (bb8ba628105514111aa818db5a3e3ac6); `GPL96.annot.gz` (a3c03c05e7b77d2305b84ba5e46181ec) |
| SMC 2018 | cBioPortal datahub, `brca_smc_2018` | `data_clinical_sample.txt`, `data_clinical_patient.txt`, `data_mrna_seq_tpm.txt` |

cBioPortal datahub files: `https://media.githubusercontent.com/media/cBioPortal/datahub/master/public/<study>/<file>`. GEO files: `https://ftp.ncbi.nlm.nih.gov/geo/series/`.

## Paths

The scripts are archived exactly as they were run, so that the frozen scripts keep their recorded hashes. They read and write absolute paths from the original working environment: `/home/claude/work/{protocol,results,figures,code}` for the contents of this repository, and `/home/claude/raw/`, `/home/claude/dl/geo2/` and the upload folders for the downloaded data. To rerun, either recreate those paths (for example with symbolic links to this repository and to the downloaded files) or edit the path constants at the top of each script. File names expected in each location are given in the script headers.

## Software

Python 3 with NumPy, pandas, SciPy, statsmodels (Cox models, survival functions), scikit-learn (ROC curves), matplotlib (figures) and reportlab (Online Resources). Exact package versions were not recorded at run time. Scripts print progress throughout; run logs are in `results/`.

## Use of AI tools

Analysis code, first-pass literature screening and extraction, and text drafts were produced with a large language model (Claude, Anthropic). The author specified the analyses in advance and checked every output. A second reviewer screened the literature independently, and a second person checked the extracted values (details in `litreview/`).

## License

Code: MIT License (see `LICENSE`). Documents, tables and figures: CC BY 4.0.

## Citation

See `CITATION.cff`. Please cite the article once published.


## Release 1.4 (29 October 2026)
Adds post hoc analyses PH3 (posthoc/): score-unit and fixed-reference slopes in all six cohorts, GSE81538 Ki-67 tie rules and mid-rank percentiles, and the Ki-67 translation at luminal A quantiles. These were run after all registered results were known and are not registered. Also adds the composite-figure script (code/s26_composite_figures.py) and the updated Online Resource builder.

## Release 2.1 (13 November 2026)
Revision for *Cancer Epidemiology*: "Case mix and agreement-optimized proliferation cut-offs for luminal A versus luminal B breast cancer: prevalence, spectrum and transfer".
- Reproduction: before Amendment 12 was frozen, release v2.0 was rerun from the public data and every deposited table was reproduced exactly (`protocol/2026-11-13_1936_N1_REPRODUCTION-RECORD_v2.0.txt`). The rerun was done in the author's workspace, not by an independent analyst.
- Amendment 12 (registered at https://osf.io/ezmdn before its run): `code/s31_amendment12.py` (SHA-256 ef134636cfb4bbeae79e4fbc33304ee5e13231d12737df887f23f86c0c90d527), imports `s27` unchanged. Run: `python3 -I code/s31_amendment12.py <GSE81538_series_matrix.txt.gz>`. Outputs `results/A12_*`; results record `results/2026-11-13_2000_AMENDMENT-12_RESULTS.md`.
- Post hoc: `posthoc/ph5_size_subgroup_score_means.py` (score means by subtype and tumor-size subgroup in SCAN-B).
- Figures: `code/s32_figures_revision.py` (Figures 1 and 3; Figures 2 and 4 are the former Figures 4 and 3 flattened to RGB). Online Resources 1, 2 and 4: `code/s33_online_resources_revision.py`.
- Manuscript source: `manuscript/content_ce.py`, `manuscript/build_ce.py`, `manuscript/build_ce.js`.

## Release 2.5 (3 December 2026)
- Figures: `code/s35_figures_v4.py` draws the Figure 5 bars in NPG tones with hatching (previously grey). No analysis changed.

## Release 2.4 (3 December 2026)
Post hoc sensitivity analyses PH6 to PH9 (not registered; plan `posthoc/2026-12-03_2015_POSTHOC-6-9_PLAN.md` committed before the run, results `posthoc/2026-12-03_2020_POSTHOC-6-9_RESULTS.md`).
- Script: `posthoc/ph6_9_v42_sensitivity.py` (seed 20261204). Run: `python3 -I posthoc/ph6_9_v42_sensitivity.py`.
- Analyses: transfer error against an independent half-cohort optimum (PH6); kappa against all PAM50 classes of the stratum (PH7); net-benefit averaging windows (PH8); slopes without TCGA-BRCA and quantile-to-Ki-67 translation (PH9).
- Figures: `code/s35_figures_v4.py` redraws Figure 6a with grouped reliability axis and a case-mix band.

## Release 2.3 (3 December 2026)
Amendment 14, registered at https://osf.io/6dxpj before its run (posted in osf.io/cwkd9 at 14:06 and registered at 14:09 UTC+2; posting record `protocol/2026-12-03_1422_POSTING-RECORD_AMENDMENT-14.txt`).
- Script: `code/s38_amendment14.py` (SHA-256 dd0b22e50b59961dec44b498fc8aaf4306b975f959137a7864d0333f1d9ca96e), imports `s34` unchanged. Run: `python3 -I code/s38_amendment14.py`. Outputs `results/A14_*`; results record `results/2026-12-03_1426_AMENDMENT-14_RESULTS.md`.
- Analyses: a label-shift fit test (Kolmogorov-Smirnov distance to the source mixture at the EM share, bootstrap p) within cohorts and between SCAN-B subgroups (D1); the relabeling range against two-threshold bands of equal width (D2).
- Figures: `code/s35_figures_v4.py` now uses the Nature Publishing Group palette.

## Release 2.2 (3 December 2026)
Amendment 13, registered at https://osf.io/54ncq before its run (posted in osf.io/cwkd9 at 12:42 and registered at 12:48 UTC+2; posting record `protocol/2026-12-03_1249_POSTING-RECORD_AMENDMENT-13.txt`).
- Script: `code/s34_amendment13.py` (SHA-256 56bfa28c9a153b31bfd37bbbd5db76493bc298589349478c87a9f871943890d8), imports `s27` unchanged. Run: `python3 -I code/s34_amendment13.py <GSE81538_series_matrix.txt.gz>` (add `--selftest` or `--dryrun` for the code checks). Outputs `results/A13_*`; results record `results/2026-12-03_1252_AMENDMENT-13_RESULTS.md`.
- Analyses: leave-one-cohort-out test of the binormal model (M1); estimation of the target luminal B share from unlabeled scores (EM prior adjustment, adjusted count) and correction of derived cut-offs, within cohorts and between SCAN-B tumor-size subgroups (M2, M2b); case mix against simulated interlaboratory scoring variation (M3); net benefit of thresholds derived at 25% and 65% luminal B (M4); the two-threshold band of 5% and 30% (M5); planning tables (M6).
- Figures: `code/s35_figures_v4.py` (Figures 5 and 6; Figures 1 to 4 recolored).

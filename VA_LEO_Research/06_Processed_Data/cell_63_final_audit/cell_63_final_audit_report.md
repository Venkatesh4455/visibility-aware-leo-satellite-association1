# Visibility-Aware Satellite Association for Mobile LEO Networks: An Empirical Study Using Real-World Satellite and Vehicular Measurements

## Cell 63 final reproducibility, integrity and claim-to-evidence audit

- Generated (UTC): 2026-12-17T20:41:20.779955+00:00
- Audit mode: read-only inspection plus new Cell 63 audit outputs.
- Scientific operations: no model fitting, prediction rescoring, tuning, new inferential tests, or split changes.
- Original Cell 62 report/workbook: preserved without modification.

## 1. Reproducibility and checkpoint integrity

- Mandatory base checkpoints verified: 31 / 31.
- Cell 48 R1 and Cell 55 R5 batch checkpoints: 2 / 2 verified.
- Existing base checkpoint records discovered: 61 valid; 1 missing optional records; 0 invalid optional records.
- Each valid checkpoint was inspected through the pinned recovery module; its payload digest, input hashes and output hashes were checked.
- Cell 62 checkpoint: WARNING.
- Cell 62 original outputs found and hash-verified: 13 required files.

## 2. Cell 62 claim-to-evidence audit

- Evidence propositions reviewed: 11.
- Propositions with source crosswalk rows: 11 / 11.
- Every crosswalk source path was present in Cell 62 checkpoint inputs and verified against its recorded SHA-256.
- The audit directly rechecked the Cell 52 ablation/missingness data, Cell 56 statistical comparisons/runtime benchmark, and Cell 54 domain-protocol validation.

### RP02 and RP03 — statistical comparisons

- P01_FREE vs B02 maximum elevation: FDR q-values — Top-1 0.792211 (not significant); Top-5 0.00208696; MRR 0.0178983; NDCG@5 0.000744186.
- The adjusted comparisons support selective metric-level advantages over B02, not a universal improvement across every metric.
- P01_FREE vs learned models/RRF: 20 adjusted TEST comparisons were checked; any FDR-significant result: False.
- Failure to find adjusted significance is not evidence of equivalence or non-inferiority.

### RP04 and RP05 — feature-group ablation

- Orbital geometry mean delta MRR (ablated minus full): -0.223261; MRR run-cluster intervals excluding zero: 10/10.
- Visibility/dwell mean delta MRR (ablated minus full): -0.040956; MRR run-cluster intervals excluding zero: 10/10.
- All 10 visibility/dwell intervals exclude zero for each of Top-1, Top-3, Top-5, MRR and NDCG@5. The original report’s later statement that several intervals include zero is contradicted by the Cell 52 source table.
- The effect magnitude is smaller than the orbital-geometry ablation. This supports predictive reliance in the tested permutation design, not a causal effect or a uniquely isolated contribution conditional on correlated geometry.

### RP06 and RP07 — mobility and TLE recency

- Mobility-feature missingness: Validation 71.4476%; Test 78.6603%; all three mobility features are present for both splits in the source table.
- Mobility mean delta MRR: -0.002401; MRR intervals excluding zero: 0/10. The inconclusive assessment is retained.
- TLE-recency mean delta MRR: -0.002533; MRR intervals excluding zero: 2/10. The inconclusive assessment is retained.

### RP09 and RP10 — generalization and runtime

- Cell 54 explicitly states that alternative geographical/PoP protocols were not scored because independent training-only fitting was required. Subgroup diagnostics must not be described as independent leave-one-domain-out validation.
- Candidate-score inference medians (seconds): {"conditional_logit": 0.0001847959997576254, "logistic_ranker": 0.0001999969999815221, "random_forest": 0.23376227099970492, "xgboost": 0.10168985300015265}.
- Four-model ranking plus RRF median: 0.019175 seconds.
- Model deserialization medians (seconds; separate stage): {"conditional_logit": null, "logistic_ranker": null, "random_forest": 0.8736808640001072, "xgboost": 0.06167107200008104}.
- Benchmark scope: 18,156 candidate rows, 48 choice sets and nine repeats for the candidate inference measurements. This is a small deterministic held-out microbenchmark, not a full-load or end-to-end deployment test.

## 3. Cell 62 correction addendum

- RP05: correct the internal contradiction about confidence intervals. All 10/10 run-cluster intervals exclude zero for each reported metric. Narrow “incremental ranking signal beyond geometry” to predictive reliance because the permutation design does not isolate unique incremental information conditional on correlated geometry.
- RP06: the complete source table contains three mobility features across both splits. The report excerpt is truncated; the underlying values are present. Retain the inconclusive interpretation.
- RP10: separate candidate-score inference, combined ranking + RRF, and deserialization. Do not treat deserialization as inference latency.
- The detailed correction record is saved separately at `06_Processed_Data/cell_63_final_audit/cell_63_cell62_corrections_addendum.md`.

## 4. Limitations and unresolved warnings

- W16 licensing and redistribution permissions remain OPEN.
- W20 trajectory/GPS validity remains OPEN_PARTIALLY_AUDITED; independent trajectory truth and coordinate-perturbation robustness are not established.
- W46 negative-sampling sensitivity remains OPEN; alternative tree-model refits were not performed.
- The full pinned project environment is NOT VERIFIED. This audit checks minimal dependencies and the recovery-module integrity but does not run environment restoration or claim full environment certification.
- The Cell 06 search found zero explicit hypothesis entries in the four JSON outputs Cell 62 inspected. This does not establish that no hypothesis record exists elsewhere; the 11 propositions remain post-analysis evidence propositions.
- Prediction and transition targets remain observed-association proxies, not operator-selected satellite or confirmed operator-handover ground truth.
- The Test set remains a frozen retrospective diagnostic, not pristine prospective confirmation.
- Independent leave-one-geography/PoP-out model fitting remains unperformed.

## 5. Final disposition

**PASS WITH WARNINGS.** The required checkpoint lineage and Cell 62 evidence links are verified, and the high-risk Cell 62 reporting issues have been documented in a separate correction addendum. The unresolved warnings above remain open. This status is not operational validation or a claim of deployment readiness.

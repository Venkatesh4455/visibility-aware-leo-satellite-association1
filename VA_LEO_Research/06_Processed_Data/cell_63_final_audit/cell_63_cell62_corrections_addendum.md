# Cell 62 reporting correction addendum

- Generated (UTC): 2026-12-17T20:41:20.779955+00:00
- This addendum supplements the immutable Cell 62 report/workbook; it does not overwrite them.

## RP05 — Visibility/dwell ablation

The original Cell 52 table contains 10 split/model rows. Mean `delta_mrr` (ablated minus full) is -0.040955763; therefore, the mean MRR drop when the feature group is permuted is 0.040955763.
Run-cluster intervals excluding zero: {"mrr": 10, "ndcg5": 10, "top1": 10, "top3": 10, "top5": 10}.
The statement that several visibility/dwell intervals include zero is contradicted by the source table. However, permutation ablation establishes predictive reliance in this design, not a causal effect or a unique incremental contribution conditional on correlated orbital-geometry features. Narrow the manuscript wording accordingly.

## RP06 — Mobility missingness

The source table contains all three mobility features for both splits. Validation missingness is 71.447584%; Test missingness is 78.660257%.
The Cell 62 report excerpt is truncated; the underlying Cell 52 evidence table is complete. Retain the inconclusive mobility assessment because the ablation intervals do not exclude zero and missingness is substantial.

## RP10 — Runtime benchmark stages

Candidate-score inference medians (seconds): `{"conditional_logit": 0.0001847959997576254, "logistic_ranker": 0.0001999969999815221, "random_forest": 0.23376227099970492, "xgboost": 0.10168985300015265}`.
Four-model within-choice-set ranking plus RRF median: `0.019175321` seconds.
Model deserialization medians (seconds): `{"conditional_logit": null, "logistic_ranker": null, "random_forest": 0.8736808640001072, "xgboost": 0.06167107200008104}`.
These are separate stages. Deserialization measurements must not be described as candidate inference latency. The sample was 18,156 candidate rows across 48 choice sets with nine repeats for inference; it is not a full-load or end-to-end scalability test.

## Scope and preservation

No Cell 62 outputs were edited. No model was fitted or refitted, no predictions were rescored, no inferential test or p-value was generated, and no split was changed. This addendum is intended to travel with the original Cell 62 files in the Cell 64 archive.

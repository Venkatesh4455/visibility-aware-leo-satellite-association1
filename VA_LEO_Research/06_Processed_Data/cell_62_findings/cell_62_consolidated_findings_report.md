# Visibility-Aware Satellite Association for Mobile LEO Networks: An Empirical Study Using Real-World Satellite and Vehicular Measurements

## Cell 62 — Research hypothesis evidence review and consolidated findings

- Generated (UTC): 2026-12-17T20:05:20.708951+00:00
- Original Cell 06 hypothesis register: NOT_FOUND_IN_CELL06_JSON_OUTPUTS
- Prediction target: same-timestamp observed-association proxy, not operator decision ground truth.
- Test: frozen held-out diagnostic, not pristine prospective confirmation.
- No new inferential tests, model fitting, prediction rescoring, tuning or split changes were performed.

## Formal hypothesis-register handling

No explicitly named hypothesis register was located in the JSON outputs bound to the Cell 06 checkpoint. The evidence propositions below are therefore a post-analysis synthesis, not a replacement preregistered hypothesis set. The original Cell 06 configuration remains checkpoint-verified.

## Evidence propositions

| ID | Proposition | Assessment | Evidence strength |
|---|---|---|---|
| RP01 | The reconstructed candidate universe contains the observed association proxy for a high proportion of eligible timestamps. | SUPPORTED_DESCRIPTIVELY | Moderate descriptive evidence |
| RP02 | The visibility-aware P01_FREE policy improves ranking over the maximum-elevation baseline. | PARTIALLY_SUPPORTED | FDR-adjusted evidence on selected ranking metrics |
| RP03 | P01_FREE is statistically superior to the learned ranking models and RRF consensus. | NOT_SUPPORTED_AS_SUPERIOR | Existing FDR-adjusted comparisons do not establish superiority |
| RP04 | Orbital geometry contributes strongly to the frozen models’ ranking performance. | SUPPORTED_AS_PREDICTIVE_RELIANCE | Convergent ablation and explainability evidence |
| RP05 | Remaining-visibility/dwell information adds incremental ranking signal beyond geometry. | PARTIALLY_SUPPORTED | Limited predictive-reliance evidence |
| RP06 | Past-only mobility predictors materially improve association ranking and stability. | INCONCLUSIVE | Weak/inconclusive ablation evidence; substantial missingness reported upstream |
| RP07 | TLE recency provides a consistent incremental ranking contribution. | INCONCLUSIVE | Weak/inconsistent ablation evidence |
| RP08 | The proposed association policy reliably identifies observed association transitions or reduces operational handovers. | NOT_SUPPORTED_FOR_RELIABLE_TRANSITION_DETECTION | Evidence against reliable proxy-transition detection; no operator ground truth |
| RP09 | The fitted chronological framework generalizes independently across unseen geography, PoPs and satellites. | NOT_ESTABLISHED | Partial subgroup diagnostics; independent domain transfer not established |
| RP10 | The frozen scoring models have low enough inference cost to support efficient candidate-ranking in the measured setup. | LIMITED_COMPUTATIONAL_SUPPORT | Sampled inference benchmark only |
| RP11 | Model explanations consistently identify orbital geometry as important to candidate ranking. | SUPPORTED_WITH_SCOPE_LIMITATION | Convergent but sample-scoped explainability evidence |

## Consolidated findings

### RP01: The reconstructed candidate universe contains the observed association proxy for a high proportion of eligible timestamps.

**Assessment:** SUPPORTED_DESCRIPTIVELY — Moderate descriptive evidence.

Candidate coverage was 0.9782 in Validation and 0.9818 in Test; misses were 283 and 242 groups respectively.

**Interpretation:** The candidate-generation pipeline included the observed association proxy in approximately 97.8% of eligible Validation groups and 98.2% of eligible Test groups under the evaluated retrospective settings.

**Limitations:** Coverage is not ranking accuracy; the observed association is a same-timestamp proxy, and misses remain.

### RP02: The visibility-aware P01_FREE policy improves ranking over the maximum-elevation baseline.

**Assessment:** PARTIALLY_SUPPORTED — FDR-adjusted evidence on selected ranking metrics.

In the existing Test comparisons, FDR-significant positive P01_FREE differences versus B02 were: mrr, ndcg5, top5. Non-significant/other tested metrics included: top1.

**Interpretation:** P01_FREE outperformed maximum elevation on selected ranking metrics after global FDR adjustment, but the evidence does not support an across-the-board improvement in Top-1 selection.

**Limitations:** Do not generalize beyond the prespecified metrics/comparisons. Test is not pristine prospective confirmation.

### RP03: P01_FREE is statistically superior to the learned ranking models and RRF consensus.

**Assessment:** NOT_SUPPORTED_AS_SUPERIOR — Existing FDR-adjusted comparisons do not establish superiority.

FDR-significant positive P01_FREE comparisons against learned models/RRF: none.

**Interpretation:** The available paired comparisons do not establish that P01_FREE is statistically superior to the learned models or RRF consensus.

**Limitations:** A non-significant difference is not evidence of equivalence or non-inferiority; power and uncertainty still matter.

### RP04: Orbital geometry contributes strongly to the frozen models’ ranking performance.

**Assessment:** SUPPORTED_AS_PREDICTIVE_RELIANCE — Convergent ablation and explainability evidence.

ORBITAL_GEOMETRY removal produced a mean MRR drop of 0.22326112770726528 across 10 split/model rows; negative ablation deltas occurred in 10 rows. SHAP and permutation analyses also place elevation/slant range among the leading features, with model-specific rankings.

**Interpretation:** The results indicate substantial predictive reliance on orbital geometry, particularly elevation and slant range, within the evaluated candidate-ranking framework.

**Limitations:** Ablation is frozen-model permutation, not reduced-feature retraining or causal effect. SHAP/PDP rely on a small deterministic sample; elevation and slant range are highly correlated.

### RP05: Remaining-visibility/dwell information adds incremental ranking signal beyond geometry.

**Assessment:** PARTIALLY_SUPPORTED — Limited predictive-reliance evidence.

VISIBILITY_DWELL removal produced a mean MRR drop of 0.040955762862890585 across 10 split/model rows; negative ablation deltas occurred in 10 rows, with 10 run-cluster intervals excluding zero (out of 10 available).

**Interpretation:** Estimated remaining visibility contributes additional, but more limited and less consistently resolved, ranking information in the evaluated models.

**Limitations:** Effect is smaller than orbital geometry in prior ablation results; several run-cluster intervals include zero. This is predictive reliance, not causal impact or proof of longer real-world connection.

### RP06: Past-only mobility predictors materially improve association ranking and stability.

**Assessment:** INCONCLUSIVE — Weak/inconclusive ablation evidence; substantial missingness reported upstream.

PAST_ONLY_MOBILITY removal mean MRR drop: 0.00240130275718268; negative deltas: 9/10; intervals excluding zero: 0/10. Feature-missingness evidence: [{"split": "VALIDATION", "feature": "elevation_deg", "candidate_rows": "4837300", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "12697", "feature_group": "ORBITAL_GEOMETRY"}, {"split": "VALIDATION", "feature": "slant_range_km", "candidate_rows": "4837300", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "12697", "feature_group": "ORBITAL_GEOMETRY"}, {"split": "VALIDATION", "feature": "dwell0_seconds", "candidate_rows": "4837300", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "12697", "feature_group": "VISIBILITY_DWELL"}, {"split": "VALIDATION", "feature": "heading_alignment_cos", "candidate_rows": "4837300", "missing_candidate_values": "3456134", "missing_fraction": "0.714475843962541", "choice_sets": "12697", "feature_group": "PAST_ONLY_MOBILITY"}, {"split": "VALIDATION", "feature": "heading_alignment_sin", "candidate_rows": "4837300", "missing_candidate_values": "3456134", "missing_fraction": "0.714475843962541", "choice_sets": "12697", "feature_group": "PAST_ONLY_MOBILITY"}, {"split": "VALIDATION", "feature": "observer_range_rate_proxy_mps", "candidate_rows": "4837300", "missing_candidate_values": "3456134", "missing_fraction": "0.714475843962541", "choice_sets": "12697", "feature_group": "PAST_ONLY_MOBILITY"}, {"split": "VALIDATION", "feature": "tle_age_hours", "candidate_rows": "4837300", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "12697", "feature_group": "TLE_RECENCY"}, {"split": "TEST", "feature": "elevation_deg", "candidate_rows": "4970683", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "13089", "feature_group": "ORBITAL_GEOMETRY"}, {"split": "TEST", "feature": "slant_range_km", "candidate_rows": "4970683", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "13089", "feature_group": "ORBITAL_GEOMETRY"}, {"split": "TEST", "feature": "dwell0_seconds", "candidate_rows": "4970683", "missing_candidate_values": "0", "missing_fraction": "0.0", "choice_sets": "13089", "feature_group": "VISIBILITY_DWELL"}, {"split": "TEST", "feature": "heading_alignment_cos", "candidate_rows": "4970683", "missing_candidate_values": "3909952", "missing_fraction": "0.7866025654824498", "choice_sets": "13089", "feature_group": "PAST_ONLY_MOBILITY"}, {"split": "TEST", "feature": "heading_alignment_sin", "candidate_rows": "4970683", "missing_candidate_values": "3909952", "missing_fraction": "0.7866025654824498", "choice_sets": "13089", "feature_group": "PAST_ONLY_MOBILITY"}]

**Interpretation:** The available results do not establish a robust incremental contribution of the engineered past-only mobility features to ranking or transition stability; missingness limits interpretation.

**Limitations:** Mobility features had high missingness in held-out samples in prior audits (approximately 71.4% Validation and 78.7% Test across three mobility features). The transition target is only an observed association proxy.

### RP07: TLE recency provides a consistent incremental ranking contribution.

**Assessment:** INCONCLUSIVE — Weak/inconsistent ablation evidence.

TLE_RECENCY removal mean MRR drop: 0.0025332200172605234; negative deltas: 7/10; intervals excluding zero: 2/10.

**Interpretation:** The current evidence does not establish a consistent incremental contribution from TLE recency across the evaluated frozen models.

**Limitations:** This feature is a TLE-age proxy; no inference is made about precise orbital error growth or propagation accuracy from this ablation alone.

### RP08: The proposed association policy reliably identifies observed association transitions or reduces operational handovers.

**Assessment:** NOT_SUPPORTED_FOR_RELIABLE_TRANSITION_DETECTION — Evidence against reliable proxy-transition detection; no operator ground truth.

P01_FREE conditional-covered transition precision by split: 0.0771, 0.0753; recall: 0.0710, 0.0632; F1: 0.0739, 0.0687. Cell 59 reported high raw agreement but low precision/recall because non-transition edges dominate.

**Interpretation:** In the replay diagnostic, P01_FREE showed low precision and recall for observed association-transition proxies; the evidence does not demonstrate reliable operational handover detection or reduction.

**Limitations:** Transitions are observed association-transition proxies, not confirmed operator handovers. High overall agreement is dominated by true negatives and must not be presented as strong detection performance.

### RP09: The fitted chronological framework generalizes independently across unseen geography, PoPs and satellites.

**Assessment:** NOT_ESTABLISHED — Partial subgroup diagnostics; independent domain transfer not established.

Cell 54 Test subgroup families available: DOMAIN_SEEN_STATUS, GEOGRAPHICAL_5DEG_GRID, TEMPORAL_UTC_DATE, VALIDATED_POP. Selected unseen/domain subgroup rows: [{"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "conditional_logit", "eligible_groups": 1911, "conditional_mrr": 0.2978397676042035}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "logistic_ranker", "eligible_groups": 1911, "conditional_mrr": 0.2950170005601686}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "random_forest", "eligible_groups": 1911, "conditional_mrr": 0.2976449249433059}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "xgboost", "eligible_groups": 1911, "conditional_mrr": 0.28326837821588735}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "rrf_consensus", "eligible_groups": 1911, "conditional_mrr": 0.30848315333745135}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "P01_FREE", "eligible_groups": 1911, "conditional_mrr": 0.2933361957765228}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B02_MAX_ELEVATION", "eligible_groups": 1911, "conditional_mrr": 0.288933943004577}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B03_MIN_SLANT_RANGE", "eligible_groups": 1911, "conditional_mrr": 0.22628037335935214}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B04_MAX_REMAINING_VISIBILITY", "eligible_groups": 1911, "conditional_mrr": 0.0075643495673216425}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "conditional_logit", "eligible_groups": 4212, "conditional_mrr": 0.1970140364641465}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "logistic_ranker", "eligible_groups": 4212, "conditional_mrr": 0.20120733791046727}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "random_forest", "eligible_groups": 4212, "conditional_mrr": 0.21818636642805952}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "xgboost", "eligible_groups": 4212, "conditional_mrr": 0.2029658401082901}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "rrf_consensus", "eligible_groups": 4212, "conditional_mrr": 0.21387022299257605}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "P01_FREE", "eligible_groups": 4212, "conditional_mrr": 0.21780694442491919}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B02_MAX_ELEVATION", "eligible_groups": 4212, "conditional_mrr": 0.212063276691423}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B03_MIN_SLANT_RANGE", "eligible_groups": 4212, "conditional_mrr": 0.14785099097369192}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B04_MAX_REMAINING_VISIBILITY", "eligible_groups": 4212, "conditional_mrr": 0.007015369454991039}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "conditional_logit", "eligible_groups": 1937, "conditional_mrr": 0.29939550562387274}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "logistic_ranker", "eligible_groups": 1937, "conditional_mrr": 0.3046200495485141}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "random_forest", "eligible_groups": 1937, "conditional_mrr": 0.3318778726259579}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "xgboost", "eligible_groups": 1937, "conditional_mrr": 0.3233917330003582}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "rrf_consensus", "eligible_groups": 1937, "conditional_mrr": 0.32579051892749333}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "P01_FREE", "eligible_groups": 1937, "conditional_mrr": 0.32549045301958013}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B02_MAX_ELEVATION", "eligible_groups": 1937, "conditional_mrr": 0.32542424456068053}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B03_MIN_SLANT_RANGE", "eligible_groups": 1937, "conditional_mrr": 0.20779961709815883}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "B04_MAX_REMAINING_VISIBILITY", "eligible_groups": 1937, "conditional_mrr": 0.006777337743350427}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "conditional_logit", "eligible_groups": 853, "conditional_mrr": 0.20531097568856366}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "logistic_ranker", "eligible_groups": 853, "conditional_mrr": 0.19860931793547443}, {"analysis_family": "GEOGRAPHICAL_5DEG_GRID", "ranker": "random_forest", "eligible_groups": 853, "conditional_mrr": 0.2229710349631593}].

**Interpretation:** The study reports subgroup transfer diagnostics, but it does not establish independent leave-one-geography/PoP-out generalization.

**Limitations:** The primary Test set was classified as unseen geography and unseen PoP under the primary manifest, so temporal, spatial and PoP effects cannot be isolated. Independent leave-one-domain-out model fits were not performed. Unseen candidate-identity coverage was lower than seen identity coverage in the prior audit.

### RP10: The frozen scoring models have low enough inference cost to support efficient candidate-ranking in the measured setup.

**Assessment:** LIMITED_COMPUTATIONAL_SUPPORT — Sampled inference benchmark only.

Cell 56 sampled-model latency: conditional_logit: median=0.0001847959997576254s, p95=0.00023307039991777854s; logistic_ranker: median=0.0001999969999815221s, p95=0.00026092260022778644s; random_forest: median=0.23376227099970492s, p95=0.2435746898000616s; xgboost: median=0.10168985300015265s, p95=0.10516073939979834s; random_forest: median=0.8736808640001072s, p95=0.8736808640001072s; xgboost: median=0.06167107200008104s, p95=0.06167107200008104s; conditional_logit: median=Nones, p95=Nones; logistic_ranker: median=Nones, p95=Nones. Memory-validation excerpt: {"carried_forward_limitations": {"W41-HOLDOUT": {"detail": "Cells 33–40 included full-period descriptive/inferential exposure before the split freeze; later TEST evaluation is not untouched prospective confirmation.", "status": "DOCUMENTED_LIMITATION_RETAINED"}, "W42-HOLDOUT-SCOPE": {"detail": "Chronological/run-disjoint primary split does not establish independence across every date, region or satellite identity.", "status": "DOCUMENTED_LIMITATION_RETAINED"}, "W48-COMPACT-SEARCH": {"detail": "The frozen tree-model selection used a compact two-configuration search per family, not an exhaustive hyperparameter search. Cell 56 does not retune frozen models.", "status": "DOCUMENTED_LIMITATION_RETAINED"}, "W49-PROBABILITY-CALIBRATION": {"detail": "Ranking scores are used for ordering; they have not been established as calibrated probabilities.", "status": "DOCUMENTED_LIMITATION_RETAINED"}, "W50-CLUSTER-INFERENCE": {"detail": "Cell 50 run-cluster bootstrap/sign-flip inference remains conditional on the run-cluster sampling design; Cell 56 reuses it without generating new p-values.", "status": "DOCUMENTED_METHOD_LIMITATION"}, "W51-REPLAY-PROXY": {"detail": "Sequential replay uses reconstructed same-run association transitions, not confirmed operator handovers or a complete operational handover controller.", "status": "DOCUMENTED_LIMITATION_RETAINED"}, "W54-DOMAIN-SUBGROUP": {"detail": "Geographic/PoP subgroup diagnostics are not independent leave-one-domain-out model fits; geography and PoP effects cannot be isolated in the primary TEST cohort.", "status": "DOCUMENTED_LIMITATION_R

**Interpretation:** The statistical ranking models had low measured inference latency in the Cell 56 micro-benchmark, but end-to-end system scalability has not been demonstrated.

**Limitations:** Benchmark used 48 groups and 18,156 candidate rows; it does not measure end-to-end orbital reconstruction, candidate generation, feature engineering, I/O, live scheduling or actual network handover latency.

### RP11: Model explanations consistently identify orbital geometry as important to candidate ranking.

**Assessment:** SUPPORTED_WITH_SCOPE_LIMITATION — Convergent but sample-scoped explainability evidence.

Test-sample SHAP ranks for elevation/slant range: [{"model": "conditional_logit", "feature": "elevation_deg", "importance_rank": 3, "mean_abs_shap": 0.39693807955491034, "score_scale": "linear_predictor"}, {"model": "conditional_logit", "feature": "slant_range_km", "importance_rank": 1, "mean_abs_shap": 2.0037854756622093, "score_scale": "linear_predictor"}, {"model": "logistic_ranker", "feature": "elevation_deg", "importance_rank": 3, "mean_abs_shap": 0.5874898979992715, "score_scale": "linear_predictor"}, {"model": "logistic_ranker", "feature": "slant_range_km", "importance_rank": 1, "mean_abs_shap": 2.336913904655022, "score_scale": "linear_predictor"}, {"model": "random_forest", "feature": "elevation_deg", "importance_rank": 1, "mean_abs_shap": 0.09564624350087719, "score_scale": "positive_proxy_probability"}, {"model": "random_forest", "feature": "slant_range_km", "importance_rank": 3, "mean_abs_shap": 0.018494879307536596, "score_scale": "positive_proxy_probability"}, {"model": "xgboost", "feature": "elevation_deg", "importance_rank": 1, "mean_abs_shap": 0.11190099716150649, "score_scale": "positive_proxy_probability"}, {"model": "xgboost", "feature": "slant_range_km", "importance_rank": 2, "mean_abs_shap": 0.02476600136313007, "score_scale": "positive_proxy_probability"}].

**Interpretation:** Within the deterministic explainability sample, orbital geometry features were among the leading model predictors; this should be reported as model-specific predictive attribution, not causal or full-population evidence.

**Limitations:** Explainability used only 24 groups per split (Test has 22 target-known groups for permutation metrics), Monte Carlo SHAP with 16 paths and 64 backgrounds. Linear and tree score scales differ; elevation and slant range are strongly correlated.

## Open warnings and limitations

| Warning | Status |
|---|---|
| W16-LICENSE | OPEN |
| W20-TRAJECTORY | OPEN_PARTIALLY_AUDITED |
| W46-NEGATIVE-SAMPLING | OPEN |
| W48-COMPACT-SEARCH | DOCUMENTED_LIMITATION |
| W41-HOLDOUT | DOCUMENTED_LIMITATION |
| W49-TARGET-PROXY | DOCUMENTED_LIMITATION |
| W51-TRANSITION-PROXY | DOCUMENTED_LIMITATION |
| W54-DOMAIN-GENERALIZATION | DOCUMENTED_LIMITATION |
| W57-SHAP | DOCUMENTED_LIMITATION |
| W58-PDP | DOCUMENTED_LIMITATION |
| W62-HYPOTHESIS-REGISTER | NOT_FOUND_IN_CELL06_JSON_OUTPUTS |
| W62-EVIDENCE-SCOPE | DOCUMENTED_LIMITATION |

## Overall conclusion

The current evidence supports a visibility-aware candidate-ranking framework with high retrospective candidate coverage and strong predictive reliance on orbital geometry. P01_FREE shows selective improvements over maximum elevation but is not established as superior to learned models/RRF. Remaining-visibility features contribute more modestly; mobility and TLE-recency effects are inconclusive. Transition detection against the observed association proxy has low precision/recall, and independent geographical/PoP transfer is not established. These conclusions are bounded by the proxy target, non-pristine confirmatory status of Test, sampled explainability benchmark, negative-sampling sensitivity, trajectory and licensing limitations.

No causal or operational claims about actual Starlink operator decisions, verified handovers, throughput gains or end-to-end live-network performance are warranted from these outputs alone.

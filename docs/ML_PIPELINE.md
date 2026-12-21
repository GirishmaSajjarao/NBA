# Machine learning
Confirm an objective, outcome and predictors known at the observation time. Choose entity for repeated subjects, or time for forecasting. A time key takes precedence. Historical action classification estimates what people did. Next event shifts labels within each entity and reserves its final event for inference. Resolve ties and check available history first.

## Isolation
A model sees rows with observed labels only. Exact copies of the outcome are rejected. One-to-one mappings and nearly identical numeric predictors trigger warnings. Human review of availability is essential. Fold clones independently learn numeric medians, scales, category encodings and vocabularies. Inference applies the stored pipeline unchanged. Signed log values preserve negative signs. One-hot features handle unseen categories. Optional frequency features and quantile bins must be selected before training.

## Search
The bounded sklearn search includes regularized and tree models. Dense candidates are restricted on wide inputs. Training uses a fixed seed and a soft clock checked between candidates. Failure of a candidate can be recorded while the search continues. Training is synchronous. A running fit may exceed the time budget. No model is automatically deployed by default.

## Scoring
Prefer a complete matching schema. Explicit partial mode can impute missing predictors and forces review. Batch records with unseen categories or invalid converted values are flagged. Input IDs use source indices per workflow. Preserve the run identifier alongside them. Review candidate labels separately before reimporting. Never treat a predicted outcome as an observed label.

## Optuna extension
The supervisor submits one job at a time. TPE chooses family, regularization or tree depth and size within the configured ranges. Median pruning uses intermediate inner-fold scores. Every trial clones the complete preprocessing pipeline. The best completed trial competes with the regular candidate list. The holdout is evaluated after validation selection. Repeated manual tuning against displayed test results can still bias evaluation. Cancellation, memory and clock checks are cooperative. The process is not a hardened resource sandbox.

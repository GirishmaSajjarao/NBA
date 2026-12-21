# Evaluation and monitoring
Random independent rows reserve 25% for testing with stratification for classification. Group splits reserve approximately 20% of entities. Chronological splits reserve later distinct times and purge overlapping label periods. Inside the training partition use three folds when supported, otherwise an inner holdout respecting the configured split. Keep the test set out of candidate selection.

Macro F1 averages class-level harmonic means of precision and recall. MAE averages absolute errors in target units. Compare against majority-class or training-median predictions. Weak results require review. Holdout accuracy by maximum-probability bin diagnoses calibration without correcting it. Inspect small bins carefully.

Permutation importance measures validation score degradation on a bounded holdout subset. Local sensitivity replaces one field with its training median or mode. The displayed difference uses the original predicted-class probability, agreement for a label-only classifier or numeric prediction. Correlated inputs can mask effects. These explanations are model associations.

Numeric drift uses two-sample Kolmogorov-Smirnov distance greater than 0.1 and p below 0.05. Other columns use total variation greater than 0.2. Missing values are excluded. The thresholds are investigation defaults without multiple-testing correction. Inspect shift, label timing and reviewed error before authorizing retraining. Selected review cases are rarely representative.

## Sampled SHAP
Permutation SHAP uses up to 24 training rows as background, with the selected row and up to nine holdout examples for the summary. A numeric code identifies each original field value for masking. The score wrapper restores typed fields before calling the complete pipeline. Classification uses the selected class probability where available, otherwise class agreement. Regression uses the numerical output. The waterfall and contribution distribution describe this sample only.

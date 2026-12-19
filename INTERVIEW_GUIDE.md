# Interview guide
## What can I show live?
Open https://nextgen-ai-nba.onrender.com before the interview so the service can wake. Create a disposable account. Select Start Demo and use the synthetic claims workflow. Explain that a pipeline learns preprocessing inside training folds. Show the validation split, the Optuna trials and the selected model before activation.

## How do I explain one recommendation?
Compare the predicted outcome with the available actions. Show eligibility, historical examples and the retrieved procedure. Utility reflects the configured costs and benefits. Similar cases do not prove an intervention works. Explain why the operator can reject the suggestion, then record a review and download the QA report.

## What did production testing establish?
Two live Edge journeys and a separate API test covered the public dashboard. The small hosted model uses exact interventional SHAP over an empirical background. Its baseline and contributions reconstruct the score. Local Compose retained data after restart. The free Render instance has temporary storage. The default demo runs local tools without a live Gemini credential. Avoid claiming clinical validation, durable cloud storage or live provider performance.

## How do you avoid target leakage?
Define the forecast timestamp first. Remove downstream events and exact target copies. Split by independent entity or time before learning vocabularies, imputers or scaling. For sequences require the training label to be known before validation begins. Column names and correlation alone cannot establish availability.

## Why optimize macro F1?
For each class F1 = 2TP / (2TP + FP + FN). Averaging gives rare classes the same weight as common classes. This may increase error on the majority and does not encode financial cost. Where operational losses are known, choose a metric and threshold on validation data before final testing.

## Why include a baseline?
A constant classifier can achieve high accuracy in an imbalanced sample. Comparing macro F1 to a majority predictor checks whether a model provides useful extra discrimination. A median minimizes absolute error for a constant numeric predictor. Neither baseline guarantees sufficient utility.

## How does retrieval work?
Term frequency captures local emphasis and inverse document frequency lowers the weight of widespread words. Cosine similarity is the normalized dot product. Truncated SVD approximates a term matrix with fewer latent dimensions and can retrieve co-occurring concepts. Sparse overlap remains a weakness for new vocabulary. Measure precision at k and recall against human-labeled relevant passages before operational use.

## What makes an action valid?
Operator authorization and eligibility precede association-based ranking. An observational success fraction conditions on what actually happened. It cannot answer a counterfactual. Randomized assignment or justified causal identification is needed for uplift. Do not use forecast confidence as an intervention success estimate.

## How would you debug an unexpected recommendation?
Capture workflow, revision and model IDs. Inspect missing values, category novelty, class probabilities and mapping restrictions. Compare nearest training inputs and vary one feature at a time. Inspect the holdout error cohort, policy sample size and drift. Preserve original predictions even after a reviewer edits the action.

## What would you change for production?
Use authenticated identities, per-tenant authorization, sandboxed document workers, managed keys and an immutable model artifact service. Move training to monitored jobs with cancellation. Separate feedback by time and audit review selection bias. Require versioned release evaluations, calibration and rollback rehearsals.

## Five-minute explanation
Minute one. The goal is to make decisions auditable when a table may contain actions, events and outcomes. Show the sales dataset, the entity key and the missing outcomes. Describe the observation time.
Minute two. Show inner validation, grouped splits, trial pruning and a separate holdout. Explain why a user approves activation. Compare against the baseline.
Minute three. Select a forecast. Reconcile the SHAP baseline and contributions with its score. Inspect nearby training examples and explain why similarity does not imply causality.
Minute four. Authorize two actions, inspect the eligibility checks and compare outcomes in the simulator. Show how a review preserves the original output.
Minute five. Search a policy, inspect source IDs, run the evaluation and restore an older revision. Discuss the small benchmark and where distributed workers and access governance would be needed.

## Why combine BM25 and embeddings?
Lexical ranking handles exact identifiers while embeddings can recover paraphrases. Reciprocal rank fusion avoids treating their raw scores as commensurate. It still requires independent relevance judgments, because adding a weak ranker can hurt ordering.

## Why use permutation SHAP?
Masking original fields lets the trained pipeline recompute derived variables together. The mean score over background rows defines the baseline. A feature receives its average marginal contribution across sampled orderings. The explanation is conditional on the chosen background and may evaluate unrealistic correlated combinations. The sum check verifies arithmetic only.

## How does 3.1 prevent a planner from inventing evidence?
Each planning turn offers only available read-only tools. The server validates the call and executes it inside the authenticated revision. Only completed tool IDs can appear in the final answer. The response is assembled from those returned fields. A simulated malicious call is rejected before dispatch. The live provider was not evaluated.

## Why did hybrid retrieval have higher recall but lower MRR than MiniLM?
Rank fusion can rescue a passage just outside the semantic top three. An exact keyword match can also move a weaker source above the correct one. Report both top citation accuracy and coverage. Validate with fresh labels before choosing weights.

## How did you test scale?
Use a fresh process for each size, record working set and separate processing, fitting and inference. Explain the five-batch median and reduced candidate count at 50,000 rows. Demonstrate the top-three selection optimization and its equivalence check. See FIVE_MINUTE_DEMO.md for the live sequence.

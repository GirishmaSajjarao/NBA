# Source audit • December 2026
Inventory covered app, config, src, ui, test modules, workflow, deployment and dependencies. Original source checkpoint in original.zip (no Git repository). The old venv has cp311 packages including pandas 2.2.3 and sklearn 1.8 but its base executable disappeared. Launcher lists 3.15 and Store 3.13, with Conda 3.14 also detected. Restore a private 3.11 runtime.

Streamlit dispatches 15 views over a mutable session dictionary. Discovery and target ranking are heuristic. Training already clones fold pipelines, groups or purges temporal splits and evaluates a holdout. NLP uses sparse lexical features with optional WordNet. Existing tests cover files, transforms, splits, local and provider decisions, sequences, exports and two UI journeys. No browser test or durable registry. Re-import loses reviews. Stale exports and decisions can survive settings changes. A winner becomes active without approval. Keyword overlap cannot validate generated claims. File checks and spreadsheet escaping exist but Excel previews precede dimension checks. Dense conversions, full reports in memory and synchronous fitting limit scale. No user authentication.

Priorities are durable authenticated local snapshots, explicit model promotion, isolated retrieval and review, bounded analysis, scenario evidence, monitoring, reproducible QA and packaging. Keep existing navigation and tests compatible.

## 3.0 follow-up
A verified 2.0 checkpoint was created before edits. The prior React app read revision summaries through unauthenticated routes. The Streamlit coordinator exposed read-only functions without a training gate. Document search rebuilt lexical features per request. The registry trusted a single local account. The upgrade adds account-specific snapshots, approval-gated React workflows, optional local embeddings, Optuna, SHAP and new tests. SOURCE_AUDIT.md and FEATURE_MATRIX.md give the source inventory and scope boundaries.

## 3.1 checkpoint
The verified 3.0 ZIP and its local checkpoint share SHA-256 6eea3e8d4165a61838b7ba6c915c5afe7c0724b49361c1467fb278398b8f8806. The new release uses separate archive and handbook filenames. The services continue using the account-specific 3.x storage layout.

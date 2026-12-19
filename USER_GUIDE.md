# Five-minute demonstration
## Minute one - import and understand
Create an account on port 8020. In Datasets enter Sales operations, choose demo_sales.csv and import. The generator creates 100 synthetic entities with three dated events each. The last ten entities have no observed outcome. Open Data quality and compare missing cells, duplicates and sample records. Open Features and check the role of remarks. A mistaken role is editable. Changes create revisions.

## Minute two - define and validate the forecast
In AutoML select Classification, outcome, group entity_id and no time key. Choose elapsed, severity, channel and remarks. Exclude historical_action because the decision precedes the intervention. Approve training. In Models review the trial history, validation macro F1, baseline and holdout. Activate the candidate explicitly. Click Explain for sampled SHAP or holdout diagnostics. The first SHAP calculation can take time while the numerical libraries initialize.

## Minute three - approve policy
In Actions choose Delayed as the forecast. Add Send quote and Schedule demo as separate drafts. Write a next step for each. The lower operator order wins. If costs and benefits are unknown leave them blank. Choose historical_action and outcome and enter On time as the desired value. Authorize the list. Generate decisions. Inspect similar cases, eligibility and alternatives. Options are illustrative operator choices. A historical association does not demonstrate effectiveness.

## Minute four - review evidence
In Review select a row, check the source and record a decision. Leave the eventual outcome blank until it is observed. In Simulator change severity and compare the score and recommendation. Open Agents to run an investigation and expand individual tool outputs. Ask Copilot about missing columns or a generated record ID.

## Minute five - audit
Use Knowledge to search for integration request. Evaluation runs the deterministic retrieval comparisons. Inspect monitoring and download the private ZIP from Reports. Refresh the browser and switch revisions in the header. Restoring a previous revision copies that snapshot into a new revision.

## Additional examples
The same grouped recipe works with demo_banking, demo_commerce, demo_healthcare, demo_it_service and demo_maintenance. Choose action names actually present in those files. The generator uses issue-specific action frequencies, elapsed time, severity and noise. It does not encode a causal benefit from those actions. Inspect demo.py to reproduce the examples.
For a no-target workflow import F_no_target.csv and generate suggestions without training. Use D_history.csv for next event with entity_id, observed and event. For A_classification.csv choose signal and zone and try G_unseen.csv for batch scoring. Import randomized.csv for a separate controlled-treatment demonstration.

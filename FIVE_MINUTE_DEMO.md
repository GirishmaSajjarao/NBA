# Five-minute interview demonstration

## 0:00 to 0:45 - Frame the decision
Sign in at http://127.0.0.1:8020 and choose Start Demo. A separate RCM workspace opens with synthetic claim histories and a saved schema. Explain the decision: which pending claims need attention, what evidence supports the next step, and who authorizes it? Confirm the 300 rows and 30 pending outcomes. Use Clean preview. Training still reads original observations.

## 0:45 to 1:45 - Train and approve
Extract keywords to see complaint and documentation phrases. Choose Approve training to run grouped validation and three Optuna trials. Each entity stays within a split. Elapsed time, severity, channel and remarks are available predictors. Historical action is excluded. Inspect the actual winner, holdout macro F1 and baseline. Click Activate winner only if you accept it for this demonstration.

## 1:45 to 2:30 - Retrieve and investigate
Index procedure builds a synthetic procedure and retrieves a relevant passage. Run supervisor shows the actual executed tools and timings. This guided path works offline. For optional model-directed tool selection, open Agents separately after the walkthrough. Never present the offline route as a live model call.

## 2:30 to 3:45 - Choose and explain
Read both draft interventions and their synthetic costs. Approve and rank stages the suggestions for review. Explain decision computes original-field SHAP values. Inspect recommendation shows case features, alternatives, policy text, similar observations, NLP terms and a waterfall. Point out the difference between class probability, cosine similarity, an observed fraction and utility in scenario units. None measures the causal impact of a real intervention.

## 3:45 to 5:00 - Close the review loop
Approve or reject the selected suggestion and optionally add a note. No payer receives anything. Evaluate and report executes local checks and the 108-query lexical benchmark. Discuss missed queries honestly. Download the QA PDF, JSON or project ZIP. Evaluation > Compare MiniLM runs the optional semantic comparison. Reopen an earlier version to demonstrate traceability. First-use numerical compilation can make timing vary.

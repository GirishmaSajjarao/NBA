# Next Best Action
Predictions describe historical labels. Interventions require a separate authorization step. Without an active model, rules request missing information or outcome collection. Forecasts without approved options route to review. Stored decisions retain the source state, prediction, workflow and model identifiers, term evidence, neighbors, alternatives, rationale and limitations.

## Permitted actions
Each policy specifies a forecast label, historical action name, instruction, order, optional exact input condition and optional cost, budget and benefit. A missing required cost fails an active budget check. Eligibility is evaluated before ranking. The optional context field restricts history to an exact match on a low-cardinality predictor. Only rows from the training reference are used. Re-authorize and regenerate after edits.

## Evidence and ranking
Nearest training rows use cosine similarity in the fitted feature space, limited to 5,000 reference rows. Class probability, neighbor similarity, observed outcome fraction and utility are distinct. Wilson intervals describe the binomial sampling uncertainty under independent observations. Repeated entities can invalidate that approximation.

Lower operator order wins. Ties compare historical fractions for options with at least ten known outcomes. When all eligible options also have costs and benefits, tie-breaking uses observed fraction times stated benefit minus cost. Sparse ties fall back to operator list order. Scenario utility is conditional on operator inputs and descriptive rates. It is neither calibrated success probability nor incremental value.

## Separate randomized exercise
In Exploration choose treatment and outcome from randomized.csv. The generator randomizes 3,000 assignments, with effect +3 above severity 0.5 and -1 otherwise. The population mean effect is 1. The difference between treated and untreated sample means estimates the average effect with a large-sample 95 percent interval based on independent arms. Confirm randomization, consistency, no interference, independent units and nonselective observation. The ordinary domain files do not support causal conclusions.

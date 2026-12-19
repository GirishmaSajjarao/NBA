# Retrieval and agent evaluation
## Design and leakage controls
The sealed evaluation contains 108 unique synthetic questions with one explicit reference ID each across 36 claims, support and technical passages. Three phrasings per intent are correlated. The IDs were assigned separately from retrieval results before scoring. They were authored for this exercise and have no independent human adjudication. The corpus is the only input to vector fitting. The separate TSV judgments never enter the index, training features, prompt or similarity function. Source hashes, returned IDs, timings and per-query results are in evidence/retrieval.json. Keep a new blind set for future tuning.

## Ranking at three
Order below is precision, recall, reciprocal rank, normalized discounted gain, top citation accuracy, median and 95th percentile search milliseconds. With one relevant passage precision is capped at one third and recall equals hit rate.
TF-IDF: 0.23765, 0.71296, 0.62654, 0.64903, 0.54630, 1.010 ms and 2.308 ms.
BM25: 0.23765, 0.71296, 0.65123, 0.66733, 0.59259, 1.006 ms and 1.951 ms.
MiniLM: 0.27469, 0.82407, 0.78086, 0.79211, 0.74074, 18.555 ms and 27.284 ms.
Hybrid with MiniLM: 0.27778, 0.83333, 0.77006, 0.78648, 0.71296, 16.612 ms and 22.177 ms.

Hybrid retrieved a relevant passage for 90 queries. MiniLM ranked a relevant passage first more often. Timing includes per-query vectorization and search, excluding initial model loading and indexing. These measurements are not directly comparable to the old five-query benchmark.

## Grounding and routing
Exact top-excerpt attribution and citation JSON schema checks passed for all nonempty responses. Counts were 105, 105, 96 and 106 respectively. Citation accuracy above counts an abstention as a miss. Exact copying can faithfully quote an irrelevant source. It is not a test of free-form LLM factuality. Local supervisor routing completed 18 of 18 reference tasks. Twelve of twelve deliberately invalid structured calls from a simulated provider were rejected. These probes test authorization and argument validation under injection, not how often a live LLM accepts adversarial text. The cases and latencies are in evidence/agents.json.

## Reproduction
Run python -m src.evaluation31 with the optional MiniLM weights, python evaluate_agents.py and python verify_optional.py. The guided QA run also performs separate five-query smoke checks. In the walkthrough 15 of 17 checks passed. The lexical route misses paraphrases without matching terms. Inspect the failures in the downloaded QA report. No external judge or live provider quality score is claimed.

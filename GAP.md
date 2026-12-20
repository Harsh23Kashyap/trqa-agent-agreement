# Gap

Written 2026-12-09. The study runs on the backup paper, Total Recall QA (TRQA), because the first choice could not run inside this package's budget; the reasons and numbers are in FEASIBILITY.md. Both papers come from the same authors' line of work on retrieval-augmented reasoning, and the extension carries the first paper's idea (answer consistency as confidence) into the second paper's released outputs.

## Demonstrated

First choice, R2C (Soudani, Zamani, Hasibi, SIGIR 2026, arXiv:2510.11483v3): perturbing the reasoning path of a retrieval-augmented agent (query paraphrase, critical rethinking, answer validation) and counting how often the perturbed runs reach the same answer gives a confidence score with higher AUROC than sampling from scratch. Table 1, Search-R1 on PopQA: R2C 84.92, SelfC 71.63, ReaC 73.22, P(true) 75.73, on 500 sampled queries per dataset, B = 10 generations (the compiled paper does not state the number of runs), BM25 plus MiniLM re-ranking over the 2018 Wikipedia dump. Section 5.3 also uses cross-system answer clusters ("R2C Select") to pick an answer among five agents.

TRQA (Rafiee, Soudani, Abbasiantaeb, Aliannejadi, Hasibi, Zamani, SIGIR 2026, arXiv:2603.18516v2): a benchmark of single-answer numeric questions that need every relevant entity to be retrieved. Table 5 (full Wikipedia corpus, Qwen2.5-7B with E5): on TRQA-Wiki1 (169 test queries) Search-o1 reaches EM 11.24, Search-R1 10.65, ReAct 5.33; on TRQA-Wiki2 (1,258 test queries) 6.12, 4.85 and 5.32. Table 6 shows accumulated retrieval recall of all agent steps is low (Wiki1: ReAct 2.69, Search-o1 2.49, Search-R1 3.27). Assumptions: one sampled run per agent at temperature 0.7, numeric exact match after 3-decimal rounding, McNemar tests against single-step RAG.

## Reproducible here

- R2C at its own scale: no. It needs about 12.1 GB of new downloads against 7.0 GB of shared-cache headroom, the measured download speed is 4.6 MB/s, and local 4-bit inference is estimated at about 4 minutes per query, so 100 queries in two conditions do not fit a 4-hour package. A cheaper variant with prompted Qwen2.5-7B agents fails the discriminating-power test: the paper's gaps there are 4.02 to 5.83 AUROC points, which 150 queries cannot resolve.
- TRQA Table 5: yes, exactly, from released outputs. The authors released per-query predictions for every agent and every subset. Our scorer re-scores the Wiki1 cells for 3 agents and matches 15 of 15 to 2 decimals (BASELINE_FIDELITY.md). Rerunning the agents themselves is not possible here: the full corpus is 36.9 GB and the dense indices are split into 45 GB parts.

## Weakness

- TRQA reports how often agents are right but gives no signal for when a given answer can be trusted. With EM between 4.85% and 11.24%, a deployed agent is wrong on about 9 of 10 questions and nothing in the paper tells the system when to fall back.
- The paper's diagnostic is retrieval recall, which needs gold relevance labels and so is not available at answer time. Whether recall even tracks end-to-end correctness per query is not reported; the paper reports recall and EM as separate averages.
- Each agent is run once (temperature 0.7, top_p 0.9). The paper does not report seed variance, so differences of under one query in 169 (Search-o1 19 against Search-R1 18 on Wiki1) cannot be ordered.

## Prior work

- R2C (same authors) measures consistency across perturbed runs of one agent, and R2C Select clusters answers across five agents to pick one, scored by exact match after selection. It does not test cross-agent agreement as a confidence score or an abstention rule on numeric total-recall questions.
- SAC3 (arXiv:2311.01740) and "Verify when Uncertain: Beyond Self-Consistency in Black Box Hallucination Detection" (arXiv:2502.15845) use cross-model answer consistency for hallucination detection on single-step QA, not on multi-step retrieval agents with released runs.
- DualStake (arXiv:2609.00935) calibrates verbalised confidence in deep research agents with training; "Last Step Matters" (arXiv:2608.29685) reports verbal confidence AUROC of 0.85 at trajectory end on deep-research tasks. Both need new model runs; neither uses released TRQA outputs or the recall labels.
- Searched on 2026-12-09 through the arXiv API (queries and hits in private/notes/novelty-search.txt). None of the hits evaluates agreement between released agent runs on TRQA.

## Outcomes

- Useful: on the held-out TRQA-Wiki2 test split, agreement between Search-o1 and the two other agents has AUROC for Search-o1 correctness with a 95% interval above 0.5, and beats the control (agreement with two non-agentic Qwen2.5-7B runs) with an interval for the difference above 0. A fixed rule "answer only when at least one other agent agrees", chosen on Wiki1, raises accuracy among answered questions above overall accuracy with non-overlapping Clopper-Pearson intervals.
- Tie: the AUROC difference against the control lies within plus or minus 0.03 with its interval inside that margin; agreement among agents then carries no more signal than agreement with the same model run without the agent loop.
- Failure: AUROC interval includes 0.5, or the difference interval lies below 0. Either would mean the Wiki1 signal (AUROC 0.70 on 169 queries) does not hold on the larger, count-heavy Wiki2 split, where 80% of queries are counts (TRQA Table 3) and wrong small integers can collide by chance.

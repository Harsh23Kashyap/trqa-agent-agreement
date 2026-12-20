# Baseline fidelity

Written on 2026-12-09 before the baseline re-score ran. The Verdict section was filled after the run.

## Reported

Rafiee et al., "Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents" (SIGIR 2026, arXiv:2603.18516v2, DOI 10.1145/3805712.3808629), Table 5 (full Wikipedia corpus, Qwen2.5-7B with the E5 retriever), TRQA-Wiki1 test, 169 queries:

| Agent | EM | SM10% | SM20% | SM50% | SM90% |
|---|---|---|---|---|---|
| ReAct | 5.33 | 9.47 | 15.38 | 26.63 | 37.28 |
| Search-o1 | 11.24 | 18.34 | 24.85 | 39.05 | 56.80 |
| Search-R1 | 10.65 | 20.12 | 23.67 | 43.20 | 58.58 |

The headline cell is Search-o1 EM 11.24, which is 19 of 169 queries.

This replaces the first reproduction target (the uncertainty paper's Table 1, Search-R1 on PopQA, AUROC 84.92 against 71.63). FEASIBILITY.md gives the numbers behind the switch: 12.1 GB of downloads against 7.0 GB of shared-cache headroom, 4.6 MB/s measured download speed, and an estimated 4 minutes of local inference per query.

## Ours

- Input: the authors' released per-query outputs (`experiment_results/experiment_results.zip` in the Hugging Face dataset `mahtaa/trqa_experiments`, revision a95f566b9247e92317182f761b3b8dc67852cf7b, zip sha256 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77). No model runs. This is a `released-output replay`.
- Scorer: a separate implementation in `src/trqa_score.py`, written from the metric description in the paper (Section 4, "Evaluation Metrics") and the behaviour of the released scorer (`c5_task_evaluation/metrics/generation_eval_metrics.py`, MIT licence, commit efd4e8ab219afa03fefde62abcdb0964ea286ef9): take the first number in the prediction and in the gold string, strip thousands commas, round both to 3 decimals, compare. SM at X% counts a prediction within X% of the gold value. The released code is not imported.
- Development slice: TRQA-Wiki1 test only (169 queries, 3 agents). TRQA-Wiki2 test (1,258 queries) is held out for the sealed extension and is not scored in this stage.
- Known difference: the released scorer's docstring says the gold is rounded to 2 decimals, but the scorer is called with `decimals=3`. We follow the call, which is what produced the stored values.

## Tolerance

Stated before the run:

1. Exact: for each of the 3 agents, our EM and SM counts divided by 169, times 100 and rounded to 2 decimals, equal the Table 5 cell. Zero cells off is the pass condition; 15 cells are compared.
2. Record level: our per-query EM equals the stored `exact_match` field in 169 of 169 records for each agent, and our SM equals the stored `soft_matches` value in every record and tolerance.
3. Any mismatch is a discrepancy, not noise (the replay is deterministic). A mismatch is traced to the record and reported here with the cause before any extension design uses that agent.

## Verdict

Run on 2026-12-09 (`scripts/baseline_rescore.py`, output `results/baseline/wiki1-rescore.json`, log `results/baseline/wiki1-rescore.log`, receipt `results/receipts/baseline-wiki1.json.gz`, exit code 0, 160 s wall time, most of it first-import compilation of the new environment).

Within tolerance, exact. Evidence label: `released-output replay`.

- Table cells: 15 of 15 equal to the paper to 2 decimals; 0 off.
- Correct counts on 169 queries: ReAct 9 (5.33%), Search-o1 19 (11.24%), Search-R1 18 (10.65%).
- Record level: 0 of 169 EM mismatches and 0 SM mismatches against the stored fields, for each of the 3 agents.

Limit: this checks the scoring of released predictions, not the agents. Nothing here reruns Qwen2.5-7B, the E5 index or the agent loops, so it says nothing about whether a fresh agent run would give 19 of 169.

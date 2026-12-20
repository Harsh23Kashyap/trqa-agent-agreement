# AMENDMENT-3: parse-conditioned re-read of TRQA Table 5 and the target-parseability baseline (sensitivity analysis)

## Status

Declared 2026-12-11 and locally hash-sealed with the code it runs in `results/freeze-amendment-3.json` before the run it describes. Every split used here has already been read: TRQA-Wiki1 is the development slice, TRQA-Wiki2 was read in the sealed run and AMENDMENT-1, and TRQA-Ecommerce in AMENDMENT-2. So nothing in this amendment is confirmatory. It is a sensitivity analysis written in answer to a review, with its rules fixed before the numbers below were computed. PROTOCOL.md, AMENDMENT-1, AMENDMENT-2, their seals and every earlier output stay unchanged, and P1 of AMENDMENT-2 keeps its sealed definition and outcome.

What was known before this seal (`results/exposure-ledger.md`): the per-run parse counts and EM counts already printed in the AMENDMENT-1 and AMENDMENT-2 summaries, and a reviewer's arithmetic from those counts (pooled Ecommerce AUROC of a parse indicator about 0.705 against AUROC(k) 0.658; Wiki2 EM among parsed outputs about 9.1% for ReAct against 7.5% for Search-o1). A timing smoke test of this runner on the Wiki1 development slice (1,000 resamples, 500 permutations, not kept as a result) also showed its Table 5 cell counts for Wiki1.

## Why

A 10-model review of the delivered study raised points the earlier runs do not answer:

1. The simplest label-free score, whether the target's output holds a parseable number, was never reported as a baseline. Every correct answer is parsed, so that indicator alone ranks correctness above chance.
2. The 45 pooled Ecommerce positives are units (question and target agent), not questions; how many distinct questions they come from, and per-agent or agent-stratified AUROC, were not reported.
3. Ecommerce had no permutation p for the pooled endpoint; only Wiki2 Search-o1 had one.
4. TRQA Table 5 compares agents by EM over all questions. Agents differ in how often they output a number at all (Wiki2: ReAct 740 of 1,258, Search-o1 1,020), so the printed ranking mixes answer accuracy with output format.
5. The Table 5 replay mismatches were left as "cause unknown" without a per-cell table of rounding against truncation.

## Data

The released per-query files of the five runs used throughout (`mahtaa/trqa_experiments`, revision a95f566b9247e92317182f761b3b8dc67852cf7b) for TRQA-Wiki1, Wiki2 and Ecommerce test, checked against `environment/inputs.sha256` and `environment/inputs-ecommerce.sha256` before anything is read. The printed Table 5 cells (EM and SM10 to SM90 for the closed-book Qwen2.5-7B row, the three E5 agents and the single-step E5 row, all three splits, 75 cells) are transcribed from the TRQA arXiv source into `environment/table5-printed.json`.

## Evaluation cohort

Per split, every query id present in all five runs (as sealed): 169, 1,258 and 900 questions.

## Definitions

- Value, parse and agreement: the sealed scorer and rule (`src/trqa_score.py`). b = 1 when the target agent's output holds a parseable number, else 0. k as sealed (0 to 2 peers agreeing). Combined score s = 3b + k, which orders every unparsed output below every parsed one and ranks parsed outputs by k, so AUROC(s) minus AUROC(b) is what k adds to parse status.
- Units: a target agent and a question, as in AMENDMENT-2 (each agent in turn is the target, the other two are its peers). Pooled AUROC counts every (correct unit, wrong unit) pair. Agent-stratified AUROC counts only pairs with the same target agent, which equals the per-agent AUROCs averaged with weights (correct units times wrong units of that agent). The agent-stratified null is the same weighted average of the per-agent within-magnitude null AUROCs, and the stratified excess is the difference.
- Parsed-only AUROC(k): pairs whose two target outputs are both parsed.
- Null: the sealed AMENDMENT-1 within-magnitude chance-collision null: for target answer i in magnitude bin B, the two peer answers are those of another question j drawn from B, leave-one-out; the null AUROC is the exact expectation over such draws. Its permutation version here is question-level: within each bin of each target agent, questions are put in a random cycle and each takes the peer answers of the next, so no question keeps its own peers; a question alone in its bin gets k = 0; 10,000 permutations, seed 1; one-sided p = (1 + number of null AUROCs at or above the observed) / 10,001, for the pooled AUROC, the agent-stratified AUROC and each agent.
- Parse-conditioned EM: correct outputs divided by parsed outputs, per run, with Clopper-Pearson 95% intervals; also EM on the questions where all three agents parsed (one common question set); paired differences between agents (ReAct minus Search-o1, Search-R1 minus Search-o1, ReAct minus Search-R1) by the question bootstrap.
- Distinct questions behind the positives: questions with at least one correct agent, and how many have 1, 2 or 3 correct agents.
- Table 5 cells: for each printed cell, the exact percentage from the re-scored count, its 2-decimal rounding (half up) and its 2-decimal truncation, and which of the two equals the printed value.

## Analysis

- Question bootstrap: 10,000 resamples for each of seeds 1 to 5, drawn as in AMENDMENT-1 and AMENDMENT-2 (`chance_null.query_weights`), so on Ecommerce seed 1 reproduces the AMENDMENT-2 pooled intervals for AUROC(k), the null and the excess; the summary records the gap. Percentile 95% intervals; seed 1 is reported with every seed's interval beside it. These are bootstrap seeds only; each agent has one released run. Ecommerce intervals assume the 900 questions are independent: the release gives no product or template grouping (the id rule gives 900 single-question groups), so shared products or templates, if any, would make them too narrow.
- Decision rules, fixed in `environment/amendment-3-decisions.json` and applied by the runner, all labelled sensitivity: supported if the seed-1 lower bound exceeds the null value; refuted if the upper bound is below it; a tie if the interval lies within 0.03 of it (where a margin is given); inconclusive otherwise; inconclusive (floor not met) under 30 positive units. A p-value rule is supported if p is below 0.05. Rules: E1 pooled Ecommerce AUROC(s) minus AUROC(b) above 0; E2 pooled Ecommerce AUROC(k) minus AUROC(b) against 0; E3 pooled Ecommerce parsed-only AUROC(k) above 0.5; E4 agent-stratified Ecommerce AUROC(k) above 0.5; E5 agent-stratified Ecommerce excess above 0; E6 agent-stratified Ecommerce AUROC(s) minus AUROC(b) above 0; E7 and E8 the permutation p for the pooled and the stratified Ecommerce AUROC(k); W1 Wiki2 parse-conditioned EM of ReAct minus Search-o1 above 0 (the reading that reverses the printed ranking); W2 the same over all questions (the printed comparison); W3 the same on questions all three agents parsed; W4 and W5 the Wiki2 pooled analogues of E1 and E2 (exploratory).
- Reading rule for the Table 5 re-read: the parse-conditioned ranking reverses the printed one if W2 has its upper bound below 0 and W1 has its lower bound above 0; if W1's interval includes 0 the reversal is a point reversal only.
- Every statistic is also reported for Wiki1 (169 questions) and per agent, descriptively.

## Run

`cd ../../toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <driver>`, where the driver calls `prt.integrity.run_with_receipt` on `<pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment3.py a3-parse`, receipt `results/receipts/amendment-a3-parse.json.gz`, log `results/logs/amendment-a3-parse.log`. The runner checks all four seals and the input hashes and refuses to write over an existing run. Outputs: `results/amendment/a3-parse/summary.json` and `progress.jsonl`. No per-query file is written.

## Costs

CPU only, no network, no model. The Wiki1 smoke test took 0.35 s at a tenth of the resamples; the full run is expected to take under 5 minutes.

## Rerun tolerance

A clean rerun under a new run name must reproduce every number exactly (fixed inputs, seeded resamples and permutations).

## Failure handling

As in PROTOCOL.md: a crash keeps the run directory, progress file and log; the fix goes in a new amendment and runs under a new name. A rule that comes out against the earlier reading is reported as it comes out.

## Validation scope

Planned for the validation stage: an implementation written separately from `scripts/run_amendment3.py` and `src/chance_null.py` recomputes the parse-conditioned EM table, the Table 5 cell flags, AUROC(b), AUROC(s), the stratified AUROC and the distinct-question counts from the raw files, and a clean rerun under a new run name.

## Unrun

- Recovering Ecommerce product or template groups: needs the TRQA-Ecommerce query and qrels files, which are not in the extracted release; without them the Ecommerce intervals assume question independence.
- BCa intervals or a coverage simulation for the 45-positive bootstrap: not specified before this seal.
- Fresh agent runs (generation variance): as in AMENDMENT-2, not feasible on this laptop.

## Sealed files

AMENDMENT-3.md, `scripts/run_amendment3.py`, `scripts/run_amendment2.py`, `scripts/run_amendment.py`, `src/chance_null.py`, `src/trqa_score.py`, `tests/test_amendment3.py`, `environment/amendment-3-decisions.json`, `environment/table5-printed.json`, `environment/inputs.sha256`, `environment/inputs-ecommerce.sha256`, `environment/uv.lock`. The tests (28 of 28 in `tests/` passing before the seal) check AUROC(b), AUROC(s) and parsed-only AUROC against the Mann-Whitney statistic, that the stratified AUROC counts only within-agent pairs, the parse-conditioned EM, that the permutation never keeps a question's own peers, and the rounding and truncation flags.

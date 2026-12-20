# Protocol: cross-agent agreement as a fallback signal on TRQA-Wiki2

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before any TRQA-Wiki2 per-query value was computed or read (results/exposure-ledger.md). The seal in `results/freeze.json` covers this file, the runner, the scorer, the tests, the lockfile and the input hash list.

## Question

The TRQA paper (arXiv:2603.18516v2) measures how often deep research agents answer numeric total-recall questions correctly, but gives no way to tell, for one question, whether the answer can be trusted. When three agents built on the same model answer the same question, does their agreement tell us when Search-o1's answer is right, without the gold answer, and is that more informative than agreement with the same model run without the agent loop?

## Hypothesis

H1: on TRQA-Wiki2 test, the count k of other agents (ReAct, Search-R1) whose answer equals Search-o1's answer ranks Search-o1's exact-match correctness with AUROC above 0.5.

H2: that AUROC exceeds the AUROC of the control count (agreement of Search-o1 with Qwen2.5-7B closed-book and with Qwen2.5-7B single-step E5 top-50).

Mechanism: wrong aggregates rarely coincide across agents that searched differently, while a correct aggregate is the same number for every agent. Non-agentic runs of the same model share its parametric guess, so agreement with them should carry less information about retrieval-grounded correctness.

## Data

- Released per-query outputs from `mahtaa/trqa_experiments`, revision a95f566b9247e92317182f761b3b8dc67852cf7b, zip sha256 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77, extracted to `private/data/trqa_results/`. Per-file sha256 in `environment/inputs.sha256`; the runner refuses to start if any Wiki2 file differs.
- Runs used: `generation_deep_research_search_o1` (target), `generation_deep_research_react` and `generation_deep_research_search_r1` (peers), `generation_qwen-2.5-7b-instruct_no_retrieval` and `generation_qwen-2.5-7b-instruct_single_retrieval_e5` (control). All five use Qwen2.5-7B; the three agents and the single-step run use E5 over the full Wikipedia corpus (TRQA Section 4).
- Fields used: `qid`, `prediction`, `gt_answer`, `exact_match`, `soft_matches`, and `entity_recall` where present (ReAct and Search-R1 only).

## Evaluation cohort

- Rule fixed now: every query id present in all five Wiki2 test runs. Expected 1,258 (the per-query files list 1,258 ids each; their contents were not read).
- Development slice used before the seal: TRQA-Wiki1 test, 169 queries, all five runs (baseline re-score, discriminating-power check, smoke test). Wiki1 is never pooled with Wiki2 in any endpoint.

## Methods

1. Re-score all 5 runs with `src/trqa_score.py` (first number in the string, thousands commas removed, rounded to 3 decimals; EM is equality; SMx% is an absolute error within x% of the gold value).
2. Agreement: two answers agree when both parse to a number and their 3-decimal values are equal. k = number of peers agreeing with Search-o1 (0, 1, 2). Control count c = number of control runs agreeing with Search-o1 (0, 1, 2).
3. AUROC by the Mann-Whitney statistic with ties counted as one half, positive class = Search-o1 EM correct.
4. Fallback rule fixed on Wiki1: answer when k >= 1, abstain (fall back) when k = 0.

## Control

The control count c has the same form and the same number of peers (2) as k, uses the same base model, and is computed from the same release, so the two scores are equally informed except for the agent loop and multi-step retrieval. It is the strongest label-free alternative available in the release: no agent released multiple samples, token probabilities or verbal confidence, so self-consistency, P(true) and probability-based scores cannot be computed.

Gold-labelled reference (not a control, not deployable): Search-R1's accumulated entity recall as a score for Search-R1's own correctness, compared with Search-R1's agreement count.

## Primary endpoint

AUROC of k for Search-o1 EM correctness on the Wiki2 cohort, and the paired difference AUROC(k) minus AUROC(c), each with a 95% percentile bootstrap interval.

Numerical target: AUROC(k) at least 0.65 with interval lower bound above 0.5 (Wiki1 gave 0.702, 95% interval 0.582 to 0.829, on 19 positives), and difference interval lower bound above 0 (Wiki1 gave 0.161, interval 0.012 to 0.306).

## Analysis plan

- Independent unit: the query. Each query contributes one Search-o1 answer, one k and one c, so there is no further clustering; the bootstrap resamples queries and recomputes both AUROCs on the same resample, which keeps the pairing.
- Method: percentile bootstrap, 10,000 resamples, seeds 1, 2, 3, 4 and 5. Seed 1 is reported; the decision must be the same under all five seeds, and the largest change of any interval bound across seeds is reported.
- Minimum detectable effect and sample size: Table 5 implies about 77 positives in 1,258 (6.12%). Projecting the Wiki1 slice to 1,258 queries gave interval half-widths of 0.043 (AUROC) and 0.051 (difference) at Wiki1's 11.2% positive rate; scaled to 77 positives (factor about 1.35) they are about 0.058 and 0.069. At 80% power the detectable effects are then about 0.083 above 0.5 for AUROC(k) and about 0.10 for the difference. The Wiki1 effects (0.20 and 0.16) are above both.
- Positive-count floor: if fewer than 30 Search-o1 answers are correct in the cohort, both endpoints are reported as inconclusive.
- Discordant floor for the difference: if fewer than 20 correct answers have k different from c, the difference is reported as inconclusive.
- On the Wiki1 slice these floors were not met (19 correct, 10 with k different from c), which is one reason Wiki1 serves only as the development slice.
- Equivalence margin for a tie: the difference interval lies inside minus 0.03 to plus 0.03.
- Decision: H1 supported if the AUROC(k) interval lower bound exceeds 0.5; H1 not supported if the interval includes 0.5. H2 supported if the difference interval lower bound exceeds 0; tie if inside the margin; H2 refuted if the upper bound is below 0; otherwise inconclusive.

## Secondary measures

1. Fallback rule k >= 1: coverage (answered of 1,258), accuracy among answered and among abstained, and overall accuracy, each with Clopper-Pearson 95% intervals.
2. Split-half check: queries split by sha256 of the query id modulo 2; the threshold (1 or 2) with the highest accuracy among answered at coverage of at least 10% is chosen on half 0 and reported on half 1.
3. AUROC of agreement with each of the three agents as the target in turn.
4. Gold recall reference: AUROC of Search-R1 entity recall against AUROC of Search-R1's agreement count, with a bootstrap interval for the difference (Wiki1: 0.549 against 0.698).
5. Stratified AUROC(k) by whether Search-o1's prediction is an integer from 0 to 100 (deployable proxy for count questions, which are 80% of Wiki2 in TRQA Table 3).
6. Majority selection: pick an answer shared by at least two of the three agents, else keep Search-o1; EM count against Search-o1 alone.
7. Replay check of Table 5 Wiki2 cells for the three agents (15 cells, exact).

## Costs

CPU only, no network, no model. Estimated 2 minutes for the sealed run (the Wiki1 smoke test took 3.75 s with 1,000 resamples per seed on 169 queries). Run through `python3 -m prt heavy`.

## Rerun tolerance

A clean rerun (new run name, new process, same inputs) must reproduce every point estimate and every interval bound exactly, because the inputs are fixed and the bootstrap is seeded. Any difference is a defect to explain, not noise.

## Failure handling

- Seal mismatch: the runner exits with code 2 and writes nothing.
- Existing run directory: exit code 3, nothing overwritten.
- Input hash mismatch: exit code 4, nothing written.
- A crash during the run keeps the run directory, `progress.jsonl` and the log; the fix goes in `AMENDMENT-<n>.md` and runs under a new run name.
- If the cohort holds fewer than 1,258 common ids, the run proceeds on the common ids and the count is reported; it does not drop queries by any other rule.
- `results/extension-run.json` is written by the execution stage after the run, pointing at `results/extension/<run-name>/summary.json`.

## Validation scope

Planned as `separately implemented local validation` in a later stage: recompute k, c and both AUROCs for the cohort from the raw per-query files with a pairwise count written without `src/trqa_score.py`, and check equality with the sealed run. The replay check (secondary measure 7) validates the scorer against the authors' stored fields. Not validated: whether fresh agent runs would agree in the same way; the release holds one run per agent.

## Unrun

- R2C reproduction (Table 1, Search-R1 on PopQA): not feasible here (FEASIBILITY.md). No runner was written, so no command exists yet; the first step would be the 5-query pilot described in CHOICE.md.
- Fresh reruns of any TRQA agent, for seed variance: needs the E5 index or a local encoding of the 5.9 million-passage partial corpus.
- TRQA-Ecommerce subset: the release has all five runs, but they were not extracted; left out so that the study has one held-out split and one decision.
- Soft-match agreement (agreement within 10%): no tolerance can be fixed on 169 queries.

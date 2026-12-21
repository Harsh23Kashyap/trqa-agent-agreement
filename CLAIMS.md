# Claims

Every sentence and number meant for the site or the email, with its evidence. Paths are relative to the package.

- `results/extension/main/summary.json` is the locally hash-sealed Wiki2 run (PROTOCOL.md); the first clean rerun reproduced it exactly (`results/rerun.v1.json`).
- `results/amendment/a1-wiki2/summary.json` is the exploratory AMENDMENT-1 run on Wiki2, and `results/amendment/a2-ecommerce/summary.json` the confirmatory AMENDMENT-2 run on TRQA-Ecommerce; the fix-round-1 clean rerun reproduced both exactly (`results/rerun.v2.json`).
- `results/amendment/a3-parse/summary.json` is the AMENDMENT-3 sensitivity run (fix round 2, post hoc, every split already read); its clean rerun is `results/rerun.v3.json` and its separate validator `results/amendment-3-validation.json`.
- `results/amendment/a4-category/summary.json` is the AMENDMENT-4 sensitivity run (final pass, post hoc: category-aware Ecommerce check and answer-extractor audit of Table 5); its clean rerun is `results/rerun.json` and its separate validator record `results/amendment-4-validation.json`, cited here through its public copy `results/amendment-4-validation.public.json` (identical except that the raw text of the outputs classed as numbers in words is replaced by counts and a sha256; `scripts/public_validation_copies.py`).
- Each claim with display sources names, for every display value, the JSON pointer and format it is re-read from, or a stated reason when the value is not data (an interval level, a table number) or comes from a markdown or code record. `scripts/check_claims.py` re-reads them; claims without display sources are checked by its search mode.

Evidence labels, as used here:

- `released-output replay`: a number re-scored from the released TRQA predictions with the study's scorer, compared with the paper's printed value.
- `actual local execution`: computed on this laptop by a study script, without a separate validator or clean rerun behind that exact number (C13 is a development-slice value).
- `separately implemented local validation`: recomputed by a validator written apart from the run's code, with planted corruptions it must reject.
- `clean rerun`: produced by a run that a fresh environment, built from the lockfile with caches off, reproduced exactly.
- `unrun`: stated as not done, with the reason.

Numbers quoted from the papers themselves (for example the share of count questions in TRQA Table 3) are cited in FINDINGS.md and are not listed as claims of this study. Per-query values, query ids and category codes are never cited here; DATA_AND_LICENSES.md names the three public validation records that still list Wiki2 query ids.

## C1

On 1,258 TRQA-Wiki2 test questions, the number of other agents (ReAct, Search-R1) that give Search-o1's exact answer ranks Search-o1's 77 correct answers above its wrong ones with AUROC 0.693 (95% interval 0.633 to 0.753).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/n`, `results/extension/main/summary.json#/correct`, `results/extension/main/summary.json#/auroc_agreement`, `results/extension/main/summary.json#/auroc_agreement_ci95`, `results/rerun.v1.json#/matched`
- Display values: 1,258, 77, 0.693, 95%, 0.633, 0.753

## C2

Agreement with two runs of the same model without the agent loop (Qwen2.5-7B closed-book and with one E5 retrieval step) reaches AUROC 0.615 (0.564 to 0.670).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/auroc_control`, `results/extension/main/summary.json#/auroc_control_ci95`
- Display values: 0.615, 0.564, 0.670

## C3

The paired difference is 0.078 (95% interval 0.013 to 0.144); its lower bound stays above 0 under all 5 bootstrap seeds, the smallest being 0.011. The seeds vary only the resampling: each agent ran once.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/auroc_diff`, `results/extension/main/summary.json#/auroc_diff_ci95`, `results/extension/main/summary.json#/ci95_by_seed`, `results/extension-run.v1.json#/primary/diff_ci95_lower_bound_min_over_5_seeds`
- Display values: 0.078, 95%, 0.013, 0.144, 0, 5, 0.011

## C4

No interval bound moves by more than 0.002 across the 5 bootstrap seeds, each with 10,000 resamples.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/seed_spread_max`, `results/extension/main/summary.json#/ci95_by_seed`, `PROTOCOL.md`
- Display values: 0.002, 5, 10,000

## C5

Both protocol floors are met: 77 correct answers against a floor of 30, and 40 correct answers where the two scores differ against a floor of 20.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/floors`, `PROTOCOL.md`
- Display values: 77, 30, 40, 20

## C6

When both other agents agree with Search-o1 it is right on 18 of 80 questions (22.5%); with one, 28 of 242 (11.6%); with none, 31 of 936 (3.3%).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/agreement_by_label`
- Display values: 18, 80, 22.5%, 28, 242, 11.6%, 31, 936, 3.3%

## C7

When both non-agentic runs agree with Search-o1 it is right on 5 of 10 questions (50.0%); with one, 19 of 115 (16.5%); with none, 53 of 1,133 (4.7%).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/control_by_label`
- Display values: 5, 10, 50.0%, 19, 115, 16.5%, 53, 1,133, 4.7%

## C8

Answering only when at least one other agent agrees covers 322 of 1,258 questions (25.6%) at 14.3% accuracy (Clopper-Pearson 10.7% to 18.6%), against 6.1% (4.9% to 7.6%) when every question is answered.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/gate_dev_threshold`
- Display values: 322, 1,258, 25.6%, 14.3%, 10.7%, 18.6%, 6.1%, 4.9%, 7.6%

## C9

Among the 936 questions the rule would hand to a fallback, Search-o1 was right on 31 (3.3%, 2.3% to 4.7%); the rule keeps 46 of the 77 correct answers.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/gate_dev_threshold`
- Display values: 936, 31, 3.3%, 2.3%, 4.7%, 46, 77

## C10

Even with the rule, 276 of the 322 answered questions are wrong.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/gate_dev_threshold/answered`, `results/extension/main/summary.json#/gate_dev_threshold/correct_among_answered`
- Display values: 276, 322

## C11

With the threshold chosen on one half of the queries, the other half (618 queries) gives 21 correct of 169 answered (12.4%, 7.9% to 18.4%) at 27.3% coverage.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/split_half_threshold`
- Display values: 618, 21, 169, 12.4%, 7.9%, 18.4%, 27.3%

## C12

Post hoc intervals for the two Wiki2 strata: where Search-o1 predicted a small integer from 0 to 100 (767 of 1,258 questions, 61%; 40 correct), the AUROC of the agreement count is 0.555 (95% interval 0.475 to 0.637); on the other 253 parsed predictions (37 correct) it is 0.805 (0.726 to 0.878). The earlier 'other answers' figure (491 questions, AUROC 0.851) mixed these 253 with the 238 outputs that hold no parseable number, all of them wrong.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/descriptives/strata_sizes`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/small_integer_0_to_100/auroc_k`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/other_parsed/auroc_k`, `results/extension/main/summary.json#/by_prediction_type`, `results/amendment/a1-wiki2/summary.json#/n`
- Display values: 0, 100, 767, 1,258, 61%, 40, 0.555, 95%, 0.475, 0.637, 253, 37, 0.805, 0.726, 0.878, 491, 0.851, 238

## C13

The held-out difference of 0.078 is about half the 0.161 seen on the 169-question Wiki1 development slice (interval 0.012 to 0.306).

- Label: `actual local execution`
- Evidence: `results/dev/devcheck-wiki1.json#/designs/1`, `results/extension/main/summary.json#/auroc_diff`
- Display values: 0.078, 0.161, 169, 0.012, 0.306

## C14

Taking each agent in turn as the target, agreement with the other two gives AUROC 0.706 for ReAct (67 correct), 0.693 for Search-o1 (77) and 0.703 for Search-R1 (61).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/each_agent_as_target`
- Display values: 0.706, 67, 0.693, 77, 0.703, 61

## C15

For Search-R1, the label-free agreement count has AUROC 0.703 and gold entity recall 0.666; the interval for their difference runs from minus 0.052 to 0.127 and includes 0, so these data do not separate the two.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/search_r1_gold_recall_reference`
- Display values: 0.703, 0.666, 0.052, 0.127, 0

## C16

Picking an answer shared by at least two agents gives 79 of 1,258 correct, against 77 for Search-o1 alone, which is not evidence of a gain.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/majority_selection`
- Display values: 79, 1,258, 77

## C17

Re-scoring the released Wiki1 predictions reproduces 15 of 15 Table 5 cells for the three agents to 2 decimals, including Search-o1 EM 11.24 (19 of 169).

- Label: `released-output replay`
- Evidence: `results/baseline/wiki1-rescore.json#/cells_compared`, `results/baseline/wiki1-rescore.json#/cells_off`, `results/baseline/wiki1-rescore.json#/agents/deep_research_search_o1`, `BASELINE_FIDELITY.md`
- Display values: 15, 15, 5, 2, 11.24, 19, 169

## C18

On Wiki2 the EM counts of 67, 77 and 61 of 1,258 match the stored per-record labels, and 10 of 15 printed Table 5 cells match to 2 decimals; the other 5 differ by 0.01.

- Label: `released-output replay`
- Evidence: `results/extension/main/summary.json#/replay_table5_wiki2`, `scripts/run_extension.py`
- Display values: 67, 77, 61, 1,258, 10, 15, 5, 2, 5, 0.01

## C19

A separately written validator passed 120 of 120 checks and rejected 21 of 21 planted corruptions; its bootstrap on a second random stream gives interval bounds within about 0.0025 of the run's.

- Label: `separately implemented local validation`
- Evidence: `results/main-independent-validation.json#/n_checks`, `results/main-independent-validation.json#/corruption_tests`, `results/main-independent-validation.json#/recomputed/bootstrap_bound_gap`
- Display values: 120, 120, 21, 21, 0.0025

## C20

The first clean rerun, in a fresh environment, matched 27 of 27 compared items exactly.

- Label: `clean rerun`
- Evidence: `results/rerun.v1.json#/matched`, `results/rerun.v1.json#/compared`
- Display values: 27, 27

## C21

Fresh runs of the agents are unrun: the release holds one run per agent, so seed variance cannot be measured.

- Label: `unrun`
- Evidence: `PROTOCOL.md`, `results/main-independent-validation.json#/not_validated`
- Display values: one

## C22

The R2C reproduction (Table 1, Search-R1 on PopQA, R2C AUROC 84.92 against SelfC 71.63) did not run: it needs about 12.1 GB of downloads against 7.0 GB of free shared cache.

- Label: `unrun`
- Evidence: `FEASIBILITY.md`, `GAP.md`
- Display values: 1, 84.92, 71.63, 12.1, 7.0

## C23

With the agreement count, answering only when both other agents agree covers 80 of 1,258 questions (6.4%) at 22.5% accuracy and keeps 18 of the 77 correct answers.

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/agreement_by_label`, `results/extension/main/summary.json#/n`, `results/extension/main/summary.json#/correct`, `results/amendment/a1-wiki2/summary.json#/search_o1/coverage_points/k_eq_2`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/k_eq_2/accuracy_k`
- Display values: 80, 1,258, 6.4%, 22.5%, 18, 77

## C24

With the control count, answering when at least one non-agentic run agrees covers 125 of 1,258 questions (9.9%) at 19.2% accuracy (24 correct), and requiring both covers 10 (0.8%) at 50.0% (5 correct).

- Label: `clean rerun`
- Evidence: `results/extension/main/summary.json#/control_by_label`, `results/extension/main/summary.json#/n`, `results/amendment/a1-wiki2/summary.json#/search_o1/coverage_points`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/c_ge_1/accuracy_c`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/c_eq_2/accuracy_c`
- Display values: 125, 1,258, 9.9%, 19.2%, 24, 10, 0.8%, 50.0%, 5

## C25

On TRQA-Wiki1 (169 test questions) the re-scored exact match and soft match at 10, 20, 50 and 90 are ReAct 5.33, 9.47, 15.38, 26.63, 37.28; Search-o1 11.24, 18.34, 24.85, 39.05, 56.80; Search-R1 10.65, 20.12, 23.67, 43.20, 58.58, each equal to the printed Table 5 cell.

- Label: `released-output replay`
- Evidence: `results/baseline/wiki1-rescore.json#/agents`, `results/baseline/wiki1-rescore.json#/cells_off`, `BASELINE_FIDELITY.md`
- Display values: 169, 10, 20, 50, 90, 5, 5.33, 9.47, 15.38, 26.63, 37.28, 11.24, 18.34, 24.85, 39.05, 56.80, 10.65, 20.12, 23.67, 43.20, 58.58

## C26

The five Wiki2 cells that differ, ours against the printed Table 5: ReAct exact match 5.33 against 5.32, soft match at 20 16.38 against 16.37 and at 50 23.85 against 23.84; Search-o1 soft match at 10 17.49 against 17.48 and at 90 50.32 against 50.31.

- Label: `released-output replay`
- Evidence: `results/extension/main/summary.json#/replay_table5_wiki2`, `scripts/run_extension.py`
- Display values: 5, 5.33, 5.32, 20, 16.38, 16.37, 50, 23.85, 23.84, 10, 17.49, 17.48, 90, 50.32, 50.31

## C27

On the 900 TRQA-Ecommerce test questions, which by the study's own record no code had read before AMENDMENT-2 was locally hash-sealed, the AUROC of the agreement count is above its within-magnitude chance-collision null (peer answers taken from another question in the same magnitude bin): with the three agents pooled as targets (2,700 answers, 45 correct), the excess is 0.185 (95% question bootstrap interval 0.066 to 0.281, which treats the 900 questions as independent).

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/n`, `results/amendment/a2-ecommerce/summary.json#/pooled_targets/units`, `results/amendment/a2-ecommerce/summary.json#/pooled_targets/positives`, `results/amendment/a2-ecommerce/summary.json#/decisions/0`, `results/rerun.v2.json#/matched`, `results/amendment-validation.json#/passed`, `AMENDMENT-2.md`
- Display values: 900, 2,700, 45, 0.185, 95%, 0.066, 0.281

## C28

The 5 bootstrap seeds measure only the resampling's own Monte Carlo error, not extra evidence: the lowest of their 5 lower bounds is 0.064, and the separately written validator's second bootstrap stream gives 0.068 to 0.283.

- Label: `separately implemented local validation`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/pooled_targets/query_bootstrap/all/excess_k`, `results/amendment/a2-ecommerce/summary.json#/seeds`, `results/amendment-validation.json#/primary_endpoint`
- Display values: 0, 5, 0.064, 0.068, 0.283

## C29

On Ecommerce, Search-o1 is right on 14 of 900 questions, ReAct on 8 and Search-R1 on 23. Search-o1 alone is below the declared floor of 30 correct answers, so its own excess, 0.179 (0.032 to 0.328), is reported as inconclusive by the floor.

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/rescore`, `results/amendment/a2-ecommerce/summary.json#/decisions/7`
- Display values: 14, 900, 8, 23, 30, 0.179, 0.032, 0.328

## C30

Inside small-integer predictions, the pooled Ecommerce excess over the null is 0.169 (95% interval 0.019 to 0.292), supported under its sealed secondary rule with no multiplicity adjustment.

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/decisions/2`
- Display values: 0.169, 95%, 0.019, 0.292

## C31

The pooled analogue of the sealed H1, which was sealed for Search-o1 alone, holds on Ecommerce: the pooled AUROC of the agreement count is 0.658 (0.541 to 0.753).

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/decisions/3`
- Display values: 0.658, 0.541, 0.753

## C32

The pooled analogue of the sealed H2 is inconclusive on Ecommerce: pooled AUROC(k) minus AUROC(c) is 0.138 (minus 0.015 to 0.258), an interval that includes 0.

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/decisions/4`
- Display values: 0.138, 0.015, 0.258, 0

## C33

The agreement count's excess minus the control count's excess, pooled on Ecommerce, is 0.146 (minus 0.005 to 0.265) under bootstrap seed 1. Its lower bound is below 0 under seeds 1 to 4 and on the validator's second stream, and 0.002 under seed 5: the bound sits at 0 within the bootstrap's own resampling noise, so the contrast is not counted as supported.

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/decisions/5`, `results/amendment/a2-ecommerce/summary.json#/pooled_targets/query_bootstrap/all/excess_k_minus_excess_c/ci95_by_seed`, `results/amendment-validation.json`
- Display values: 0.146, 0.005, 0.265, 0, 0.002

## C34

At the coverage of the control rule (c at least 1), the agreement count's pooled Ecommerce accuracy is 6.2% against 2.4% for the control, a difference of 0.039 (minus 0.006 to 0.090) that is inconclusive.

- Label: `clean rerun`
- Evidence: `results/amendment/a2-ecommerce/summary.json#/pooled_targets/query_bootstrap/coverage/c_ge_1`, `results/amendment/a2-ecommerce/summary.json#/decisions/6`
- Display values: 6.2%, 2.4%, 0.039, 0.006, 0.090

## C35

Exploratory, on Wiki2 (AMENDMENT-1): the within-magnitude chance-collision null puts the agreement count's AUROC at 0.452 (0.440 to 0.466). A plausible reason for a null below 0.5, suggested by the counts but not tested, is that Search-o1's most common answers are mostly wrong (it answered 0 on 209 questions and was right on 1). The observed 0.693 exceeds the null by 0.241 (0.182 to 0.302), with a Monte Carlo one-sided p of 0.0001 over 10,000 within-bin shuffles, for that shuffle only.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/all/null_auroc_k`, `results/amendment/a1-wiki2/summary.json#/search_o1/most_common_target_answers/0`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/all/excess_k`, `results/amendment/a1-wiki2/summary.json#/search_o1/permutation_null/k/all`, `results/amendment/a1-wiki2/summary.json#/permutations`, `AMENDMENT-1.md`
- Display values: 0.452, 0.440, 0.466, 0.5, 0, 209, 1, 0.693, 0.241, 0.182, 0.302, 0.0001, 10,000

## C36

On Wiki2 the excess over the null is 0.128 (0.054 to 0.205) inside small-integer predictions and 0.303 (0.224 to 0.375) on the other parsed predictions.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/small_integer_0_to_100/excess_k`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/other_parsed/excess_k`
- Display values: 0.128, 0.054, 0.205, 0.303, 0.224, 0.375

## C37

Outputs holding a parseable number on Wiki2, of 1,258 each: Search-o1 1,020, ReAct 740, Search-R1 1,033, Qwen2.5-7B closed-book 651 and Qwen2.5-7B with one E5 retrieval step 437. On Ecommerce, of 900 each: 552, 308, 749, 517 and 350. All 238 unparsed Search-o1 outputs on Wiki2 are wrong.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/parse_rates`, `results/amendment/a2-ecommerce/summary.json#/parse_rates`, `results/amendment/a1-wiki2/summary.json#/search_o1/descriptives/strata_sizes/target_parsed`
- Display values: 1,258, 1,020, 740, 1,033, 651, 437, 900, 552, 308, 749, 517, 350, 238

## C38

Matched against the control at the control's own operating points on Wiki2 (Search-o1), the control's point accuracy is higher and both intervals include 0: at the coverage of c at least 1 (125 of 1,258 questions), the agreement count is 18.6% accurate against 19.2%, a difference of minus 0.006 (95% interval minus 0.067 to 0.063); at the coverage of c = 2 (10 questions), 22.5% against 50.0%, minus 0.275 (minus 0.538 to 0.063). At the coverage of k at least 1 (25.6%), the agreement count is ahead, 14.3% against 10.3%, a difference of 0.040 (0.012 to 0.066).

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/c_ge_1`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/c_eq_2`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/coverage/k_ge_1`, `results/amendment/a1-wiki2/summary.json#/search_o1/coverage_points`, `results/extension/main/summary.json#/control_by_label`
- Display values: 0, 125, 1,258, 18.6%, 19.2%, 0.006, 95%, 0.067, 0.063, 10, 22.5%, 50.0%, 0.275, 0.538, 0.063, 25.6%, 14.3%, 10.3%, 0.040, 0.012, 0.066

## C39

Under the rule fixed on Wiki1 (answer when k is at least 1), Search-o1's accuracy among answered Wiki2 questions minus its accuracy among abstained ones is 0.110 (95% interval 0.071 to 0.151), a direct interval for the difference. No fallback system was run, so what abstention gains end to end is not measured.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/rule_k_ge_1/accuracy_answered_minus_abstained`
- Display values: 0.110, 95%, 0.071, 0.151

## C40

In the split-half check, threshold 2 covers 5.8% of half 0 and 7.0% of half 1, below the protocol's 10% coverage floor, so only threshold 1 could be chosen.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/descriptives/split_half_coverage`, `PROTOCOL.md`
- Display values: 5.8%, 7.0%, 10%

## C41

Answer popularity alone (the share of peer answers on other questions that equal Search-o1's answer) gives AUROC 0.470 (0.429 to 0.511) on Wiki2. Among pairs of questions where Search-o1 gave the same value, right on one and wrong on the other, the agreement count is higher on the right one with concordance 0.668 (0.584 to 0.737) on Wiki2 (exploratory); the confirmatory pooled Ecommerce value is 0.503 (0.437 to 0.604), inconclusive.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/all/auroc_popularity_peers`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/all/within_value_k`, `results/amendment/a2-ecommerce/summary.json#/decisions/1`
- Display values: 0.470, 0.429, 0.511, 0.668, 0.584, 0.737, 0.503, 0.437, 0.604

## C42

Restricted to the 1,020 Wiki2 questions where Search-o1's output holds a parseable number, AUROC(k) is 0.667 and AUROC(c) 0.605, a difference of 0.062 (95% interval minus 0.005 to 0.130) that includes 0.

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/target_parsed/auroc_k`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/target_parsed/auroc_c`, `results/amendment/a1-wiki2/summary.json#/search_o1/query_bootstrap/target_parsed/diff_k_minus_c`, `results/amendment/a1-wiki2/summary.json#/parse_rates/deep_research_search_o1`
- Display values: 1,020, 0.667, 0.605, 0.062, 95%, 0.005, 0.130, 0

## C43

A cluster bootstrap over 845 source lists on Wiki2 gives AUROC(k) 0.630 to 0.753 and a difference from the control of 0.008 to 0.149, close to the query bootstrap. With the three agents pooled as targets (3,774 answers, 205 correct), AUROC(k) is 0.701 (0.650 to 0.746) and the excess over the null 0.239 (0.187 to 0.286).

- Label: `clean rerun`
- Evidence: `results/amendment/a1-wiki2/summary.json#/clusters`, `results/amendment/a1-wiki2/summary.json#/search_o1/cluster_bootstrap/all`, `results/amendment/a1-wiki2/summary.json#/pooled_targets`
- Display values: 845, 0.630, 0.753, 0.008, 0.149, 3,774, 205, 0.701, 0.650, 0.746, 0.239, 0.187, 0.286

## C44

A second validator, written separately for both amendment runs, passed 109 of 109 checks and rejected 56 of 56 planted corruptions. Its point statistics equal the runs' values up to floating-point summation order, and its bootstrap on a second random stream lands within 0.01 of the runs' interval bounds wherever a group has at least 30 correct answers.

- Label: `separately implemented local validation`
- Evidence: `results/amendment-validation.json#/checks`, `results/amendment-validation.json#/corruption_tests`, `results/amendment-validation.json#/passed`, `results/amendment-validation.json#/tolerances`
- Display values: 109, 109, 56, 56, 0.01, 30

## C45

A clean rerun of both amendment runs in a fresh environment, on 10 Dec, matched 33 of 33 compared items exactly.

- Label: `clean rerun`
- Evidence: `results/rerun.v2.json#/matched`, `results/rerun.v2.json#/compared`, `results/rerun.v2.json#/differences`
- Display values: 33, 33

## C46

The 45 correct Ecommerce answers come from 34 distinct questions: 26 questions with one correct agent, 5 with two and 3 with three.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/positives`, `results/rerun.v3.json#/matched`
- Display values: 45, 34, 26, 5, 3

## C47

Counting only pairs that share a target agent, the Ecommerce AUROC of the agreement count is 0.654 (95% interval 0.536 to 0.750) and its excess over the within-magnitude null 0.185 (0.065 to 0.282); both are supported (sensitivity analysis, AMENDMENT-3).

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/decisions/3`, `results/amendment/a3-parse/summary.json#/decisions/4`, `results/rerun.v3.json#/matched`
- Display values: 0.654, 95%, 0.536, 0.750, 0.185, 0.065, 0.282

## C48

A label-free baseline that asks only whether the target's output holds a parseable number ranks the pooled Ecommerce answers with AUROC 0.705 (95% interval 0.696 to 0.715), above the agreement count's 0.658, because every correct answer is parsed. AUROC(k) minus AUROC(b) is minus 0.048 (minus 0.163 to 0.047), inconclusive.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/query_bootstrap/pooled/auroc_b`, `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/query_bootstrap/pooled/auroc_k`, `results/amendment/a3-parse/summary.json#/decisions/1`, `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/parse_conditioned_em`, `results/rerun.v3.json#/matched`
- Display values: 0.705, 95%, 0.696, 0.715, 0.658, 0.048, 0.163, 0.047

## C49

Adding agreement to parse status (score 3b + k) raises the pooled Ecommerce AUROC by 0.071 (95% interval minus 0.001 to 0.129), inconclusive; among parsed answers alone AUROC(k) is 0.621 (0.499 to 0.720), also inconclusive. On Ecommerce, agreement is not shown to add to parse status.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/decisions/0`, `results/amendment/a3-parse/summary.json#/decisions/2`, `AMENDMENT-3.md`, `results/rerun.v3.json#/matched`
- Display values: 3, 0.071, 95%, 0.001, 0.129, 0.621, 0.499, 0.720

## C50

On Wiki2, in a post hoc analysis of data already read, the intervals for what agreement adds to parse status exclude 0: pooled AUROC(k) minus AUROC(b) is 0.064 (95% interval 0.012 to 0.109), and the combined score minus parse status alone is 0.119 (0.081 to 0.154). This is exploratory.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/decisions/11`, `results/amendment/a3-parse/summary.json#/decisions/12`, `results/rerun.v3.json#/matched`
- Display values: 0.064, 95%, 0.012, 0.109, 0.119, 0.081, 0.154

## C51

In the AMENDMENT-3 permutation, each target agent's questions are cycled separately within the magnitude bins of its own answers, so the three answers to one question usually take their peers from three different donor questions. Under that scheme the pooled Ecommerce AUROC(k) averages 0.473 (95% of permutations between 0.452 and 0.506); none of 10,000 permutations reaches the observed 0.658, a Monte Carlo one-sided p of 0.0001 for this scheme only, and the agent-stratified AUROC gives the same p.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/permutation_null`, `results/amendment/a3-parse/summary.json#/decisions/6`, `results/amendment/a3-parse/summary.json#/decisions/7`, `results/rerun.v3.json#/matched`
- Display values: 0.473, 95%, 0.452, 0.506, 10,000, 0.658, 0.0001

## C52

Among outputs that hold a number, TRQA-Wiki2 exact match is 9.05% for ReAct (67 of 740, Clopper-Pearson 7.09% to 11.36%) and 7.55% for Search-o1 (77 of 1,020, 6.00% to 9.34%), the reverse of their order over all 1,258 questions (Search-o1 6.12%, ReAct 5.33%). The paired difference among parsed outputs, 0.015 (95% interval minus 0.005 to 0.035), includes 0, so this is a point reversal only.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/wiki2_test/parse_conditioned_em`, `results/amendment/a3-parse/summary.json#/decisions/8`, `results/rerun.v3.json#/matched`
- Display values: 9.05%, 67, 740, 7.09%, 11.36%, 7.55%, 77, 1,020, 6.00%, 9.34%, 1,258, 6.12%, 5.33%, 0.015, 95%, 0.005, 0.035, 0

## C53

On the 529 Wiki2 questions where all three agents output a number, ReAct, Search-o1 and Search-R1 are right on 41, 42 and 41. The printed Wiki2 comparison is itself unresolved: over all questions ReAct minus Search-o1 is minus 0.008 (95% interval minus 0.021 to 0.006).

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/decisions/9`, `results/amendment/a3-parse/summary.json#/splits/wiki2_test/parse_conditioned_em`, `results/rerun.v3.json#/matched`
- Display values: 0.008, 95%, 0.021, 0.006, 529, 41, 42

## C54

On TRQA-Ecommerce, ReAct trails Search-R1 in exact match by 0.017 over all 900 questions (95% interval 0.007 to 0.027), the one agent gap there that a paired interval resolves; among parsed outputs the gap is 0.005 (minus 0.013 to 0.022), and on the 208 questions all three agents parse they are right on 8 (ReAct), 8 (Search-o1) and 14 (Search-R1).

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/query_bootstrap/em_diff`, `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/parse_conditioned_em`, `results/rerun.v3.json#/matched`
- Display values: 0.017, 900, 95%, 0.007, 0.027, 0.005, 0.013, 0.022, 208, 8, 8, 14

## C55

Of the 75 printed TRQA Table 5 cells we re-scored (exact match and four soft-match levels for five runs on three splits), 61 equal our value rounded to two decimals and 54 equal it truncated; every cell equals at least one of the two, and neither rule fits all of them.

- Label: `released-output replay`
- Evidence: `results/amendment/a3-parse/summary.json#/table5_all_splits`, `environment/table5-printed.json`, `results/rerun.v3.json#/matched`
- Display values: 75, 61, 54

## C56

Beside the headline: inside a single answer value (pairs of questions where the target gave the same value, right on one and wrong on the other), the pooled Ecommerce concordance of the agreement count is 0.503 (95% interval 0.437 to 0.604), inconclusive. The excess is shown against the within-magnitude shuffle only, not within an answer value.

- Label: `clean rerun`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/query_bootstrap/pooled/within_value_k`, `results/amendment/a3-parse/summary.json#/tie_to_a2/within_value_k`, `results/rerun.v3.json#/matched`
- Display values: 0.503, 95%, 0.437, 0.604

## C57

A validator written apart from the AMENDMENT-3 run's code recomputed every AMENDMENT-3 number from the released files and passed 627 of 627 checks, rejecting 27 of 27 planted corruptions; it reuses the second validator's parser, magnitude bins and exact null, so it is not fully independent of that validator. A clean rerun in a fresh environment matched 13 of 13 compared items exactly.

- Label: `separately implemented local validation`
- Evidence: `results/amendment-3-validation.json#/passed`, `results/amendment-3-validation.json#/checks`, `results/amendment-3-validation.json#/corruption_tests`, `results/rerun.v3.json#/matched`, `results/rerun.v3.json#/compared`, `results/rerun.v3.json#/differences`
- Display values: 627, 627, 27, 27, 13, 13

## C58

Groups finer than the category code in the Ecommerce query ids (products or question templates) are unrun: the query and qrels files are not in the extracted release, so the category-aware check of AMENDMENT-4 is the finest grouping tested over the 900 questions.

- Label: `unrun`
- Evidence: `AMENDMENT-4.md`, `results/amendment/a4-category/summary.json#/ecommerce_category/n`
- Display values: 900

## C59

Post hoc (AMENDMENT-4): the 900 Ecommerce query ids carry 63 category codes, with 4 to 19 questions each. The 34 questions with a correct agent fall in 25 of the 63 categories, at most 3 in one, and the top 1, 3 and 5 categories hold 5, 12 and 18 of the 45 correct units.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/ecommerce_category/spread`, `results/amendment-4-validation.public.json#/recomputed/ecommerce_category/spread`, `results/rerun.json#/matched`
- Display values: 900, 63, 4, 19, 34, 25, 3, 5, 12, 18, 45

## C60

Pooled over the three Ecommerce agents, correct units by agreement count: k = 0, 26 correct and 2,332 wrong; k = 1, 10 and 266; k = 2, 9 and 57. Only 19 of the 45 correct units have a peer giving the same answer, and they come from 8 distinct questions in 8 categories, so the agreement signal on Ecommerce rests on a handful of questions.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/ecommerce_category/k_by_correctness`, `results/amendment-4-validation.public.json#/recomputed/ecommerce_category/k_by_correctness`, `results/rerun.json#/matched`
- Display values: 26, 2,332, 10, 266, 9, 57, 19, 45, 8, 8

## C61

Resampling whole categories instead of questions (category-cluster bootstrap, post hoc), the pooled Ecommerce excess over the within-magnitude null is 0.185 (95% interval 0.082 to 0.269), against 0.066 to 0.281 under the question bootstrap; the lowest lower bound over 5 bootstrap seeds is 0.079, and the validator's own stream gives 0.081 to 0.270. Clustering by category does not widen the interval.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/decisions/0`, `results/amendment/a4-category/summary.json#/ecommerce_category/category_cluster_bootstrap/pooled/excess_bin`, `results/amendment-4-validation.public.json#/recomputed/primary_endpoint`, `results/rerun.json#/matched`
- Display values: 0.185, 95%, 0.082, 0.269, 0.066, 0.281, 0.079, 0.081, 0.270

## C62

A stricter null that takes the donor question from the same category and magnitude bin puts the pooled Ecommerce AUROC(k) null at 0.500; the excess over it is 0.158 (95% interval 0.059 to 0.246 under the category-cluster bootstrap, 0.031 to 0.261 under the question bootstrap).

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/decisions/2`, `results/amendment/a4-category/summary.json#/decisions/3`, `results/amendment/a4-category/summary.json#/ecommerce_category/category_cluster_bootstrap/pooled/null_catbin`, `results/rerun.json#/matched`
- Display values: 0.500, 0.158, 95%, 0.059, 0.246, 0.031, 0.261

## C63

Leaving out one Ecommerce category at a time, the pooled excess over the within-magnitude null stays between 0.160 and 0.195 over all 63 removals, and 0 of them take it to 0 or below; removing the category with the most correct units (5) gives 0.170, and over the category-within-bin null the lowest value is 0.131.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/ecommerce_category/leave_one_category_out`, `results/amendment-4-validation.public.json#/recomputed/ecommerce_category/leave_one_category_out`, `results/rerun.json#/matched`
- Display values: 0.160, 0.195, 63, 0, 5, 0.170, 0.131

## C64

Under the category-cluster bootstrap, what agreement adds to parse status on Ecommerce, AUROC(s) minus AUROC(b), is 0.071 (95% interval 0.010 to 0.122), against minus 0.001 to 0.129 under the question bootstrap. With correct units in only 25 of 63 clusters, a percentile cluster bootstrap may under-cover, so this is a boundary result, not a gain.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/decisions/4`, `results/amendment/a4-category/summary.json#/ecommerce_category/query_bootstrap/pooled/diff_s_minus_b`, `results/rerun.json#/matched`
- Display values: 0.071, 95%, 0.010, 0.122, 0.001, 0.129, 25, 63

## C65

Three more permutations keep category structure. With one donor question per question, shared by all three target agents and drawn from the same category, the pooled Ecommerce AUROC(k) averages 0.497 (95% of permutations 0.470 to 0.540); within category and magnitude bin it averages 0.500 (0.466 to 0.533), with 222 parsed units at k = 0 because no other question shares their category and bin. Under each of the four schemes, none of 10,000 permutations reaches the observed 0.658 (Monte Carlo p 0.0001 for that scheme only).

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/ecommerce_category/permutation_null`, `results/amendment/a4-category/summary.json#/decisions/5`, `results/amendment/a4-category/summary.json#/decisions/7`, `results/amendment-4-validation.public.json#/recomputed/permutation_independent`, `results/rerun.json#/matched`
- Display values: 0.497, 95%, 0.470, 0.540, 0.500, 0.466, 0.533, 222, 10,000, 0.658, 0.0001

## C66

On TRQA-Wiki2 (1,258 outputs per run), ReAct leaves 518 outputs without a number: 300 refusals (314 under a second keyword list), 210 other non-numeric answers and 8 numbers in words. Search-o1 leaves 238: 170 refusals (175), 49 non-numeric, 14 empty and 5 in words. Search-R1 leaves 225: 115 empty, 76 numbers in words, 31 non-numeric and 3 refusals.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/unparsed`, `results/amendment-4-validation.public.json#/recomputed/unparsed_class_comparison/wiki2_test`, `results/rerun.json#/matched`
- Display values: 1,258, 518, 300, 314, 210, 8, 238, 170, 175, 49, 14, 5, 225, 115, 76, 31, 3

## C67

On TRQA-Ecommerce (900 per run), ReAct leaves 592 outputs without a number: 468 refusals (476 under the second list), 120 non-numeric and 4 in words; Search-o1 leaves 348: 270 refusals (273), 60 non-numeric, 14 empty and 4 in words; Search-R1 leaves 151: 70 numbers in words, 43 empty, 26 non-numeric and 12 refusals. The two non-agentic runs mostly return nothing: 459 of 607 and 785 of 821 unparsed outputs are empty on Wiki2, 240 of 383 and 531 of 550 on Ecommerce.

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/extractor_audit/ecommerce_test/unparsed`, `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/unparsed`, `results/amendment-4-validation.public.json#/recomputed/unparsed_class_comparison/ecommerce_test`, `results/rerun.json#/matched`
- Display values: 900, 592, 468, 476, 120, 4, 348, 270, 273, 60, 14, 151, 70, 43, 26, 12, 459, 607, 785, 821, 240, 383, 531, 550

## C68

Of the 75 printed Table 5 cells, the first-number extractor that TRQA's released field matches reproduces 61 under two-decimal rounding; the last number in the output reproduces 28, a scale-aware first number 52, and the scale-aware reading with spelled-out numbers 42. This supports first-number extraction as the authors' rule.

- Label: `released-output replay`
- Evidence: `results/amendment/a4-category/summary.json#/extractor_audit/wiki1_test/printed_cell_matches`, `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/printed_cell_matches`, `results/amendment/a4-category/summary.json#/extractor_audit/ecommerce_test/printed_cell_matches`, `environment/table5-printed.json`, `results/rerun.json#/matched`
- Display values: 75, 61, 28, 52, 42

## C69

Completion rates move only when spelled-out numbers are read: Search-R1's share of outputs holding a number rises from 0.821 to 0.882 on Wiki2 and from 0.832 to 0.910 on Ecommerce. On Wiki2 that moves Search-R1's exact-match count from 61 to 70, past ReAct (67 to 68), and its soft match at 50 from 330 to 371, past Search-o1 (366).

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/cells`, `results/amendment/a4-category/summary.json#/extractor_audit/ecommerce_test/cells`, `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/rankings_that_move`, `results/rerun.json#/matched`
- Display values: 0.821, 0.882, 0.832, 0.910, 61, 70, 67, 68, 330, 371, 366

## C70

Across the three alternative extractors, 8 agent or five-run rankings change on the three splits: 3 only break or create a tie with the order unchanged, and 5 change the order (4 on Wiki2 under the reading with spelled-out numbers, and on Ecommerce under the last number the single-step E5 run, 14 correct, passes Search-o1, 13).

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/rankings_that_move_all_splits`, `results/amendment/a4-category/summary.json#/extractor_audit/wiki1_test/rankings_that_move`, `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/rankings_that_move`, `results/amendment/a4-category/summary.json#/extractor_audit/ecommerce_test/rankings_that_move`, `results/rerun.json#/matched`
- Display values: 8, 3, 5, 4, 14, 13

## C71

No paired agent gap in Wiki2 exact match changes from unresolved to resolved under any extractor. On Ecommerce the last-number extractor resolves ReAct minus Search-o1, minus 0.008 (95% interval minus 0.016 to minus 0.001), which is unresolved under the first-number rule (minus 0.007, minus 0.014 to 0.001).

- Label: `clean rerun`
- Evidence: `results/amendment/a4-category/summary.json#/extractor_audit/wiki2_test/agent_em_differences`, `results/amendment/a4-category/summary.json#/extractor_audit/ecommerce_test/agent_em_differences`, `results/rerun.json#/matched`
- Display values: 0.008, 95%, 0.016, 0.001, 0.007, 0.014, 0.001

## C72

A validator written apart from the AMENDMENT-4 run's code (it imports only numpy, scipy and the two earlier validators) passed 499 of 499 checks and rejected 28 of 28 planted corruptions; a clean rerun in a fresh environment matched all 16 compared items exactly, with 0 differences.

- Label: `separately implemented local validation`
- Evidence: `results/amendment-4-validation.public.json#/passed`, `results/amendment-4-validation.public.json#/n_checks`, `results/amendment-4-validation.public.json#/corruption_tests`, `results/rerun.json#/matched`, `results/rerun.json#/compared`, `results/rerun.json#/differences`
- Display values: 499, 499, 28, 28, 16, 0

## C73

Re-scoring every record of the five released runs on Wiki1, Wiki2 and Ecommerce with the study's scorer gives 0 mismatches with the stored exact-match and soft-match labels.

- Label: `released-output replay`
- Evidence: `results/amendment/a3-parse/summary.json#/splits/wiki1_test/record_mismatches`, `results/amendment/a3-parse/summary.json#/splits/wiki2_test/record_mismatches`, `results/amendment/a3-parse/summary.json#/splits/ecommerce_test/record_mismatches`
- Display values: 0

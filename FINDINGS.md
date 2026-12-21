# Findings

Study paper: Rafiee, Soudani, Abbasiantaeb, Aliannejadi, Hasibi, Zamani, "Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents" (TRQA), SIGIR 2026, arXiv:2603.18516v2. The scoring idea comes from Soudani, Zamani, Hasibi, "Uncertainty Quantification for Retrieval-Augmented Reasoning" (R2C), SIGIR 2026, arXiv:2510.11483v3: count how often other runs reach the same final answer and treat that count as confidence. Here the count is taken across different agents, which is closer to R2C's answer selection step (R2C Select, which clusters answers across systems) than to its per-question score. TRQA itself measures accuracy and retrieval recall; it does not propose a confidence score. The R2C reproduction did not fit this laptop's disk budget (see Unrun), so every number below comes from TRQA's released per-query outputs.

All numbers are computed locally from those released outputs (Hugging Face `mahtaa/trqa_experiments`, revision a95f566). No agent, retriever or model was run. Per-query values stay private because the TRQA paper asks readers not to reveal benchmark examples; the one exception, three Wiki2 validation records that list opaque query ids without question or answer text, is named in DATA_AND_LICENSES.md. Ecommerce category codes are not listed in this file.

This is the fourth version of this file (11 Dec 2026). The first (9 Dec) reported the locally hash-sealed Wiki2 study. The second (10 Dec) added AMENDMENT-1 (exploratory, Wiki2) and AMENDMENT-2 (confirmatory, TRQA-Ecommerce). The third added AMENDMENT-3, a sensitivity analysis. This version adds AMENDMENT-4, a post hoc sensitivity analysis written in answer to a second 10-model review and locally hash-sealed before its run: a category-aware check of the Ecommerce result and an answer-extractor audit of TRQA Table 5. Every split AMENDMENT-4 uses had already been read, so none of it is confirmatory. Sealed files are not edited; ERRATA.md maps each of their superseded sentences to its replacement. Evidence labels are defined at the top of CLAIMS.md.

## Summary

- Reproduction: re-scoring TRQA's released Wiki1 predictions gives 15 of 15 Table 5 agent cells to 2 decimals, including Search-o1 EM 11.24 (19 of 169).
- Table 5, read as a decomposition: EM over all questions equals the share of outputs that hold a number times EM among those outputs. On the 529 Wiki2 questions where all three agents output a number, ReAct, Search-o1 and Search-R1 are right on 41, 42 and 41; on the 208 such Ecommerce questions, on 8, 8 and 14. On Wiki2 the three agents are within one correct answer of each other on that common set, while their shares of outputs holding a number range from 58.8% to 82.1%. Of the outputs with no number, most of ReAct's are refusals, most of the non-agentic runs' are empty, and a third of Search-R1's on Wiki2 are numbers spelled out in words; reading those words moves 4 rankings. The printed cells follow two last-digit rules, rounding in some rows and truncation in others.
- Agreement, a qualified secondary result: on held-out Ecommerce, agreement among the three agents beats the sealed within-magnitude shuffle (excess AUROC 0.185, 95% interval 0.066 to 0.281 under the question bootstrap, 0.082 to 0.269 when whole product categories are resampled), but only 19 of 45 correct answers have a peer with the same answer, from 8 questions; it is not shown to beat parse status there.

## Primary result (confirmatory, AMENDMENT-2, TRQA-Ecommerce)

Question: when three agents built on the same model answer the same total-recall question, does their agreement rank correct answers above wrong ones by more than the within-magnitude shuffle sealed in AMENDMENT-1 would?

Score: k, the number of the other two agents whose answer equals the target agent's answer after TRQA's own normalisation (first number in the string, commas removed, 3 decimals).

Null, as sealed in AMENDMENT-1: each target answer falls in one of 11 magnitude bins (unparsed, integer 0, integers 1 to 9, 10 to 100, and so on). For a target answer in bin B, the two peer answers are replaced by those of another question drawn from B, leave-one-out, and k is recounted. The null AUROC is the exact expectation over those draws. Excess AUROC is the AUROC of k minus the null AUROC.

Cohort: TRQA-Ecommerce test, 900 of 900 questions (every id present in all five released runs). By the study's own record, no code had read this split before AMENDMENT-2 was locally hash-sealed; the seal has no external timestamp. Search-o1 is right on 14, ReAct on 8 and Search-R1 on 23. Because 14 is below the declared floor of 30 correct answers, the primary endpoint pools the three agents as targets: 2,700 answers, 45 correct, with each question's three answers resampled together. The 45 correct answers come from 34 distinct questions: 26 with one correct agent, 5 with two, 3 with three.

Excess AUROC of k over the null, pooled: 0.185, 95% percentile question bootstrap interval 0.066 to 0.281 (10,000 resamples, bootstrap seed 1), which treats the 900 questions as independent. The sealed decision rule is met (lower bound above 0). The AUROC of k is 0.658 (0.541 to 0.753), and the null AUROC is 0.473 (0.463 to 0.486).

Where the signal sits. For a correct target, k of 1 or more means that a peer gave the same correct answer, so only questions that two or three agents solved can carry it. Pooled Ecommerce units by k (AMENDMENT-4):

| Target | k = 0 correct / wrong | k = 1 correct / wrong | k = 2 correct / wrong |
|---|---|---|---|
| ReAct | 2 / 811 | 3 / 62 | 3 / 19 |
| Search-o1 | 8 / 773 | 3 / 94 | 3 / 19 |
| Search-R1 | 16 / 748 | 4 / 110 | 3 / 19 |
| Pooled | 26 / 2,332 | 10 / 266 | 9 / 57 |

Only 19 of the 45 correct units have k of 1 or more, and they come from 8 distinct questions in 8 categories. The agreement signal on Ecommerce rests on a handful of questions where agents sharing one model and one retriever reached the same right number.

Category-aware check (AMENDMENT-4, post hoc). The Ecommerce query ids carry 63 category codes, with 4 to 19 questions each. The 34 questions with a correct agent fall in 25 of the 63 categories, at most 3 in one; the top 1, 3 and 5 categories hold 5, 12 and 18 of the 45 correct units.

| Check (pooled Ecommerce) | Estimate | 95% interval | Outcome (sensitivity) |
|---|---|---|---|
| F1 excess over the sealed null, category-cluster bootstrap | 0.185 | 0.082 to 0.269 | supported |
| F2 same, agent-stratified | 0.185 | 0.082 to 0.269 | supported |
| F3 excess over a category-within-bin null (null 0.500), category-cluster bootstrap | 0.158 | 0.059 to 0.246 | supported |
| F4 same null, question bootstrap | 0.158 | 0.031 to 0.261 | supported |
| F5 AUROC(s) minus AUROC(b), category-cluster bootstrap | 0.071 | 0.010 to 0.122 | supported by its rule; read as a boundary result |

Resampling whole categories does not widen the interval for the excess: 0.082 to 0.269 against 0.066 to 0.281 for questions. The lowest of the 5 seeds' lower bounds is 0.079, and the validator's own random stream gives 0.081 to 0.270. Because the correct units sit in only 25 of 63 clusters, a percentile cluster bootstrap may under-cover, so the narrower cluster interval is not read as extra precision, and F5 is not read as a gain over parse status: under the question bootstrap the same difference is inconclusive (minus 0.001 to 0.129, E1 below). Leaving out one category at a time, the excess stays between 0.160 and 0.195 over all 63 removals, and 0 of them take it to 0 or below; removing the category with the most correct units (5) gives 0.170, and over the category-within-bin null the lowest value is 0.131.

Permutations. Each p below is a Monte Carlo one-sided p for its own scheme only, from 10,000 permutations, with p = (1 + number of null AUROCs at or above the observed) / 10,001. The observed pooled AUROC(k) is 0.658.

| Scheme | How a question's three answers are coupled | Null mean | 95% of permutations | p |
|---|---|---|---|---|
| AMENDMENT-3, within magnitude bin | not coupled: each target agent has its own cycle of questions within its bins, so the three answers usually take peers from three different donor questions | 0.473 | 0.452 to 0.506 | 0.0001 |
| Within category and bin, strict | not coupled; 222 parsed units (about 14% of the 1,609 parsed Ecommerce units) take k = 0 because no other question shares their category and bin | 0.500 | 0.466 to 0.533 | 0.0001 |
| Within category and bin, single-unit cells merged | not coupled; 3 units alone | 0.494 | 0.459 to 0.527 | 0.0001 |
| Coupled within category | one donor question per question, shared by all three target agents; bins not kept | 0.497 | 0.470 to 0.540 | 0.0001 |

None of the 10,000 permutations reaches 0.658 under any scheme, on either random stream.

Beside the headline, from the same split:

- Inside a single answer value (pairs of questions where the target gave the same value, right on one and wrong on the other), the pooled concordance of k is 0.503 (0.437 to 0.604), inconclusive. The excess holds against the within-magnitude shuffle; it is not shown inside an answer value.
- Parse status alone (b = 1 when the target's output holds a parseable number) has pooled AUROC 0.705 (0.696 to 0.715), above the 0.658 of k, because every correct answer is parsed. Agreement is not shown to add to it on Ecommerce under the question bootstrap (AMENDMENT-3, below).
- Counting only pairs that share a target agent, AUROC(k) is 0.654 (0.536 to 0.750) and the excess 0.185 (0.065 to 0.282), so pooling across agents does not drive the result.

The null sits below 0.5 on Ecommerce (0.473). The Ecommerce answer distribution was not inspected to explain this; on Wiki2 a plausible reason, suggested by the counts but not tested, is that Search-o1's most common answer is mostly wrong (it answered 0 on 209 questions and was right on 1).

All AMENDMENT-2 tests, as decided by the rules sealed in `environment/amendment-2-decisions.json` (secondary tests carry no multiplicity adjustment). Every interval here is a question bootstrap and assumes the 900 questions are independent; the category-aware intervals for P1 are above.

| Test (Ecommerce, pooled unless stated) | Estimate | 95% interval | Outcome |
|---|---|---|---|
| P1 excess AUROC of k | 0.185 | 0.066 to 0.281 | supported, assuming independent questions (category-cluster interval 0.082 to 0.269) |
| S1 within-value concordance of k | 0.503 | 0.437 to 0.604 | inconclusive |
| S2 excess AUROC of k inside small-integer predictions | 0.169 | 0.019 to 0.292 | supported, nominal (no multiplicity adjustment) |
| S3 AUROC of k (pooled analogue of the Search-o1 H1) | 0.658 | 0.541 to 0.753 | supported |
| S4 AUROC(k) minus AUROC(c) (pooled analogue of the Search-o1 H2) | 0.138 | minus 0.015 to 0.258 | inconclusive |
| S5 excess(k) minus excess(c) | 0.146 | minus 0.005 to 0.265 | inconclusive; lower bound at 0 within resampling noise |
| S6 accuracy(k) minus accuracy(c) at the coverage of c at least 1 | 0.039 | minus 0.006 to 0.090 | inconclusive |
| S7 excess AUROC of k, Search-o1 only | 0.179 | 0.032 to 0.328 | inconclusive (floor not met, 14 correct) |
| S8 AUROC of k, Search-o1 only | 0.660 | 0.518 to 0.802 | inconclusive (floor not met) |

## Control, beside it

Control score: c, the number of two non-agentic runs of the same model (Qwen2.5-7B closed-book, and Qwen2.5-7B with one E5 retrieval step of 50 passages) whose answer equals the target's. It has the same form and the same number of peers as k. It is a descriptive contrast, not an isolation of the agent loop: the control runs also differ in retrieval depth, prompting, parse rate and answer distribution.

On Ecommerce, pooled: AUROC(c) 0.519 (0.473 to 0.581); excess of c over its own null 0.039 (minus 0.007 to 0.097). The pooled analogue of H2 is inconclusive: AUROC(k) minus AUROC(c) is 0.138 (minus 0.015 to 0.258), an interval that includes 0. The difference in excess, 0.146 (minus 0.005 to 0.265), has a lower bound below 0 under bootstrap seeds 1 to 4 and on the validator's second stream, and 0.002 under seed 5; the bound sits at 0 within the bootstrap's resampling noise, so the contrast is not counted as supported. At the coverage of the control rule (c at least 1), agreement's pooled accuracy is 6.2% against 2.4% for the control, a difference of 0.039 (minus 0.006 to 0.090).

On Wiki2 (the sealed study, PROTOCOL.md, 1,258 questions, Search-o1 right on 77): AUROC(k) 0.693 (0.633 to 0.753), AUROC(c) 0.615 (0.564 to 0.670), paired difference 0.078 (0.013 to 0.144). The sealed H2 rule is met on Wiki2, with four qualifications:

- The difference is below the protocol's own minimum detectable difference of about 0.10, and about half the 0.161 seen on the 169-question Wiki1 development slice (0.012 to 0.306).
- Restricted to the 1,020 questions where Search-o1's output holds a parseable number, the difference is 0.062 (minus 0.005 to 0.130), which includes 0. All 238 unparsed Search-o1 outputs are wrong and have k = c = 0, so part of the full-cohort difference comes from those outputs.
- Its pooled analogue on Ecommerce is inconclusive (above).
- At the control's own operating points the control's point accuracy is higher. Matched coverage on Wiki2, Search-o1, with paired 95% intervals:

| Coverage matched to | Questions answered | Accuracy with k | Accuracy with c | k minus c |
|---|---|---|---|---|
| c at least 1 | 125 of 1,258 | 18.6% | 19.2% | minus 0.006 (minus 0.067 to 0.063) |
| c = 2 | 10 of 1,258 | 22.5% | 50.0% | minus 0.275 (minus 0.538 to 0.063) |
| k at least 1 | 322 of 1,258 (25.6%) | 14.3% | 10.3% | 0.040 (0.012 to 0.066) |

The control spreads questions over fewer levels: c is 0 on 1,133 of 1,258 questions, k on 936.

Per-run parse counts (outputs holding a parseable number): on Wiki2, of 1,258 each, Search-o1 1,020, ReAct 740, Search-R1 1,033, Qwen2.5-7B closed-book 651, Qwen2.5-7B with E5 437; on Ecommerce, of 900 each, 552, 308, 749, 517 and 350.

## What this means for TRQA and R2C

- Untouched: TRQA's scoring of its released predictions. Re-scoring gives 15 of 15 Wiki1 Table 5 agent cells, including Search-o1 EM 11.24 (19 of 169). Re-scoring every record of the five released runs on Wiki1, Wiki2 and Ecommerce gives 0 mismatches with the stored exact-match and soft-match labels (the AMENDMENT-3 record, `record_mismatches` per split).
- The extractor: of four answer extractors, the first number in the output, which TRQA's released `prediction_cleaned` field equals on Wiki1, reproduces the most printed cells (61 of 75), so it is very likely the authors' rule.
- Affected, at the last printed digit: the 75 Table 5 cells we re-scored follow two formatting rules (rounding in some rows, truncation in others; below).
- Affected, in reading: Table 5 ranks agents by EM over all questions, which is the product of how often an agent outputs a parseable number and how often that number is right. This is a descriptive decomposition, not a different ranking: the parsed sets differ by agent and are self-selected. Where all three agents parse, they are right on nearly the same number of questions (41, 42 and 41 of 529 on Wiki2). Moving from all questions to parsed outputs, the one Wiki1 gap loses resolution mainly because the parsed samples are smaller (its point estimate moves from minus 0.059 to minus 0.044 while the interval widens), while the Ecommerce ReAct minus Search-R1 gap shrinks from 0.017 to 0.005.
- For R2C-style consistency scores on numeric total-recall questions: cross-agent agreement beats the within-bin shuffle on held-out Ecommerce, and the category-aware check does not remove that, but there it is not shown to beat parse status, the simplest label-free score, and it rests on 8 questions. On Wiki2, post hoc, the intervals for what agreement adds to parse status exclude 0. On this benchmark, a consistency score is best reported beside parse status.

## TRQA Table 5, read as a decomposition (AMENDMENT-3 and AMENDMENT-4, post hoc)

### Common-set counts first

Correct answers on the questions where all three agents output a parseable number, then the decomposition of EM over all questions:

| Split | Agent | Correct where all three parse | Share of outputs with a number | EM among parsed (Clopper-Pearson 95%) | EM over all questions |
|---|---|---|---|---|---|
| Wiki2 | ReAct | 41 of 529 | 740 of 1,258 (58.8%) | 9.05% (7.09% to 11.36%) | 67 of 1,258 (5.33%) |
| Wiki2 | Search-o1 | 42 of 529 | 1,020 of 1,258 (81.1%) | 7.55% (6.00% to 9.34%) | 77 of 1,258 (6.12%) |
| Wiki2 | Search-R1 | 41 of 529 | 1,033 of 1,258 (82.1%) | 5.91% (4.55% to 7.52%) | 61 of 1,258 (4.85%) |
| Ecommerce | ReAct | 8 of 208 | 308 of 900 (34.2%) | 2.60% (1.13% to 5.05%) | 8 of 900 (0.89%) |
| Ecommerce | Search-o1 | 8 of 208 | 552 of 900 (61.3%) | 2.54% (1.39% to 4.22%) | 14 of 900 (1.56%) |
| Ecommerce | Search-R1 | 14 of 208 | 749 of 900 (83.2%) | 3.07% (1.96% to 4.57%) | 23 of 900 (2.56%) |

In each row EM over all questions equals the share with a number times EM among parsed outputs. Reading, by the rule sealed in AMENDMENT-3: on Wiki2, ReAct is above Search-o1 among parsed outputs (9.05% against 7.55%) and below it over all questions (5.33% against 6.12%), but both paired differences include 0 (W1, W2), so this is a point reversal only, not a reversal of a resolved ranking. On the common set the paired difference is minus 0.002 (minus 0.023 to 0.019, W3).

Paired agent gaps in EM (question bootstrap, 95%), over all questions and among parsed outputs (each agent's own parsed set):

| Split | Gap | All questions | Among parsed outputs |
|---|---|---|---|
| Wiki1 | ReAct minus Search-o1 | minus 0.059 (minus 0.112 to minus 0.012) | minus 0.044 (minus 0.103 to 0.016) |
| Wiki2 | ReAct minus Search-R1 | 0.005 (minus 0.010 to 0.019) | 0.031 (0.011 to 0.053) |
| Ecommerce | ReAct minus Search-R1 | minus 0.017 (minus 0.027 to minus 0.007) | minus 0.005 (minus 0.022 to 0.013) |

These are the only three of the nine agent pairs (three pairs on three splits) where either interval excludes 0. The two gaps resolved over all questions are not resolved among parsed outputs, and the one gap resolved among parsed outputs is not resolved over all questions. Because the parsed sets differ by agent, the parsed-only column describes the decomposition; it is not an alternative ranking. On Wiki1 the parsed-only order puts Search-R1 (12.41%, 18 of 145) above Search-o1 (11.88%, 19 of 160) at the point estimate. These are descriptive sensitivity results; only W1 to W3 had decision rules.

### What the unparsed outputs are (AMENDMENT-4)

Classes applied in order (empty; refusal by a keyword list; number in words; placeholder; any other non-numeric answer such as yes, no or a place name):

| Split | Run | Unparsed | Empty | Refusal | Number in words | Placeholder | Other non-numeric |
|---|---|---|---|---|---|---|---|
| Wiki1 | ReAct | 49 of 169 | 0 | 18 | 1 | 0 | 30 |
| Wiki1 | Search-o1 | 9 of 169 | 0 | 8 | 0 | 1 | 0 |
| Wiki1 | Search-R1 | 24 of 169 | 20 | 0 | 0 | 0 | 4 |
| Wiki1 | Closed-book | 100 of 169 | 99 | 1 | 0 | 0 | 0 |
| Wiki1 | Single-step E5 | 93 of 169 | 88 | 5 | 0 | 0 | 0 |
| Wiki2 | ReAct | 518 of 1,258 | 0 | 300 | 8 | 0 | 210 |
| Wiki2 | Search-o1 | 238 of 1,258 | 14 | 170 | 5 | 0 | 49 |
| Wiki2 | Search-R1 | 225 of 1,258 | 115 | 3 | 76 | 0 | 31 |
| Wiki2 | Closed-book | 607 of 1,258 | 459 | 121 | 0 | 0 | 27 |
| Wiki2 | Single-step E5 | 821 of 1,258 | 785 | 31 | 1 | 0 | 4 |
| Ecommerce | ReAct | 592 of 900 | 0 | 468 | 4 | 0 | 120 |
| Ecommerce | Search-o1 | 348 of 900 | 14 | 270 | 4 | 0 | 60 |
| Ecommerce | Search-R1 | 151 of 900 | 43 | 12 | 70 | 0 | 26 |
| Ecommerce | Closed-book | 383 of 900 | 240 | 115 | 0 | 0 | 28 |
| Ecommerce | Single-step E5 | 550 of 900 | 531 | 15 | 0 | 0 | 4 |

The split between refusal and other non-numeric answers depends on the keyword list. The validator's second list puts 14 more Wiki2 ReAct outputs in refusal (314 against 300), 5 more for Wiki2 Search-o1 (175) and 8 more for Ecommerce ReAct (476 against 468); the two classifiers agree on 2,383 of 2,409 unparsed Wiki2 outputs and 2,006 of 2,024 on Ecommerce. Empty, placeholder and number-in-words counts agree exactly. A hand read of the whole number-in-words class in the validation stage found that Search-R1's are bare count words (all 70 on Ecommerce, 74 of 76 on Wiki2), while ReAct's and Search-o1's are hedged phrases such as "at least one". An unparsed output holds no digit at all, so it is never a number in an odd format: it is a refusal, an empty string, a non-numeric answer or a spelled-out count, with 1 placeholder in all fifteen run and split pairs. "Parseability" is therefore the accurate word for what the decomposition measures, not "output format".

Among parsed outputs, the audit also counted outputs with two or more distinct numbers (Wiki2: ReAct 39 of 740, Search-o1 16 of 1,020, Search-R1 6 of 1,033) and percent signs (Ecommerce: Search-R1 234 of 749, Search-o1 99 of 552). The one Ecommerce output flagged as scientific notation after the first number is a product code, so no real scientific notation was found.

### Re-scoring the 75 cells under other extractors (AMENDMENT-4)

Four extractors on the prediction side (the gold value always uses the sealed rule): the first number (sealed), the last number, the first number scaled by a following scale word or exponent, and that scale-aware rule plus spelled-out number words for outputs with no digit. Printed cells reproduced under two-decimal rounding, of 75: first number 61, last number 28, scale-aware 52, scale-aware with words 42 (under truncation: 54, 22, 46 and 34).

Completion rate (outputs holding a number, over n) beside EM counts under each extractor:

| Split | Run | Completion, first number | Completion, with words | EM count: first / last / scale-aware / with words |
|---|---|---|---|---|
| Wiki1 | ReAct | 71.0% | 71.6% | 9 / 9 / 9 / 9 |
| Wiki1 | Search-o1 | 94.7% | 94.7% | 19 / 19 / 19 / 19 |
| Wiki1 | Search-R1 | 85.8% | 85.8% | 18 / 18 / 18 / 18 |
| Wiki1 | Closed-book | 40.8% | 40.8% | 4 / 4 / 4 / 4 |
| Wiki1 | Single-step E5 | 45.0% | 45.0% | 6 / 6 / 6 / 6 |
| Wiki2 | ReAct | 58.8% | 60.3% | 67 / 66 / 67 / 68 |
| Wiki2 | Search-o1 | 81.1% | 81.5% | 77 / 75 / 77 / 77 |
| Wiki2 | Search-R1 | 82.1% | 88.2% | 61 / 61 / 61 / 70 |
| Wiki2 | Closed-book | 51.7% | 51.7% | 31 / 30 / 31 / 31 |
| Wiki2 | Single-step E5 | 34.7% | 34.8% | 43 / 43 / 43 / 43 |
| Ecommerce | ReAct | 34.2% | 35.2% | 8 / 6 / 8 / 8 |
| Ecommerce | Search-o1 | 61.3% | 62.0% | 14 / 13 / 14 / 14 |
| Ecommerce | Search-R1 | 83.2% | 91.0% | 23 / 23 / 23 / 24 |
| Ecommerce | Closed-book | 57.4% | 57.4% | 9 / 9 / 9 / 9 |
| Ecommerce | Single-step E5 | 38.9% | 38.9% | 14 / 14 / 14 / 14 |

Completion rates move only when spelled-out numbers are read (last-number and scale-aware completion equal the first-number column). Which rankings move, over the 3 splits and 5 metrics, for the three agents and for all five runs: 8 rankings change, of which 3 only break or create a tie with the order unchanged (Wiki1 soft match at 10, all five runs, under both scale-aware extractors; Ecommerce soft match at 10, all five runs, under the last number) and 5 change the order:

- Wiki2, scale-aware with words, EM, the three agents and all five runs: Search-R1 rises from 61 to 70 correct and passes ReAct (67 to 68).
- Wiki2, scale-aware with words, soft match at 50, the three agents and all five runs: Search-R1 rises from 330 to 371 and passes Search-o1 (366).
- Ecommerce, last number, EM, all five runs: the single-step E5 run (14) passes Search-o1 (13).

No paired agent EM gap on Wiki2 changes from unresolved to resolved under any extractor. On Ecommerce the last-number extractor resolves ReAct minus Search-o1, minus 0.008 (minus 0.016 to minus 0.001), which is unresolved under the first-number rule (minus 0.007, minus 0.014 to 0.001). The words extractor reads one Wiki2 Search-o1 phrase ("a few hundred") differently in the run and the validator (1,025 against 1,026 parsed outputs); no count or ranking moves.

### Table 5 cells: rounding against truncation

For each of the 75 printed cells (EM and soft match at 10, 20, 50 and 90 for the closed-book row, the three E5 agents and the single-step E5 row, on Wiki1, Wiki2 and Ecommerce), the exact percentage from our re-scored count was formatted both ways. 61 cells equal 2-decimal rounding and 54 equal 2-decimal truncation; every cell equals at least one, and neither rule fits all 75. By split: Wiki1 23 and 17 of 25, Wiki2 20 and 17, Ecommerce 18 and 20.

Counted from the per-cell flags after the run (`table5_cells` in the AMENDMENT-3 summary): each of the 15 printed rows is consistent with one rule across its five cells. Rounding fits 7 rows only (Wiki1 ReAct and Search-R1; Wiki2 closed-book, Search-R1 and single-step E5; Ecommerce closed-book and single-step E5), truncation fits 7 rows only (Wiki1 closed-book and single-step E5; Wiki2 ReAct and Search-o1; Ecommerce ReAct, Search-o1 and Search-R1), and Wiki1 Search-o1 fits both. One hypothesis that fits these counts is that the table was assembled from at least two formatting paths applied row by row. The authors' formatting code was not seen, so this is untested.

## Sensitivity analysis (AMENDMENT-3, post hoc)

AMENDMENT-3 was written after the first review, with its 13 decision rules fixed in `environment/amendment-3-decisions.json` and sealed in `results/freeze-amendment-3.json` before the run. Definitions: b is parse status; s = 3b + k orders every unparsed output below every parsed one and ranks parsed outputs by k, so AUROC(s) minus AUROC(b) is what k adds to parse status. Seed 1 reproduces the AMENDMENT-2 pooled AUROC(k), null, excess and within-value values exactly (gap 0.0). All intervals are question bootstraps.

| Rule | Estimate | 95% interval | Outcome |
|---|---|---|---|
| E1 Ecommerce, pooled, AUROC(s) minus AUROC(b) | 0.071 | minus 0.001 to 0.129 | inconclusive (supported under seed 5 only) |
| E2 Ecommerce, pooled, AUROC(k) minus AUROC(b) | minus 0.048 | minus 0.163 to 0.047 | inconclusive |
| E3 Ecommerce, pooled, AUROC(k) among parsed answers only | 0.621 | 0.499 to 0.720 | inconclusive (supported under seed 5 only) |
| E4 Ecommerce, agent-stratified AUROC(k) | 0.654 | 0.536 to 0.750 | supported |
| E5 Ecommerce, agent-stratified excess over the null | 0.185 | 0.065 to 0.282 | supported |
| E6 Ecommerce, agent-stratified AUROC(s) minus AUROC(b) | 0.070 | minus 0.004 to 0.131 | inconclusive |
| E7 Ecommerce, pooled, permutation p (uncoupled scheme above) | p = 0.0001 | 10,000 permutations | supported |
| E8 Ecommerce, agent-stratified, permutation p | p = 0.0001 | 10,000 permutations | supported |
| W1 Wiki2, EM among parsed outputs, ReAct minus Search-o1 | 0.015 | minus 0.005 to 0.035 | inconclusive |
| W2 Wiki2, EM over all questions, ReAct minus Search-o1 | minus 0.008 | minus 0.021 to 0.006 | inconclusive |
| W3 Wiki2, EM where all three agents parse, ReAct minus Search-o1 | minus 0.002 | minus 0.023 to 0.019 | inconclusive |
| W4 Wiki2, pooled, AUROC(s) minus AUROC(b) (exploratory) | 0.119 | 0.081 to 0.154 | supported |
| W5 Wiki2, pooled, AUROC(k) minus AUROC(b) (exploratory) | 0.064 | 0.012 to 0.109 | supported |

Parse status on Wiki2, pooled: AUROC(b) 0.637 (0.630 to 0.645) against AUROC(k) 0.701. Per agent on Ecommerce, AUROC(b) is 0.832 for ReAct, 0.696 for Search-o1 and 0.586 for Search-R1, which tracks how many outputs each agent leaves unparsed (592, 348 and 151 of 900). The agent-stratified AUROC(b) is 0.665 (0.639 to 0.688), so part of the pooled 0.705 comes from comparing agents with different parse rates.

Wiki2, three agents pooled: 205 correct units from 135 distinct questions (83 with one correct agent, 34 with two, 18 with three). The Monte Carlo permutation p, under the uncoupled scheme, is 0.0001 there too, for the pooled, stratified and each per-agent AUROC.

## Exploratory chance-collision analysis on Wiki2 (AMENDMENT-1)

These results were computed on data the study had already analysed, after the first version, and are exploratory. They set the design that AMENDMENT-2 then tested.

- Null and excess, Search-o1 as target: null AUROC of k 0.452 (0.440 to 0.466); excess 0.241 (0.182 to 0.302); Monte Carlo one-sided permutation p 0.0001 over 10,000 within-bin shuffles. The control: null 0.481, excess 0.134 (0.082 to 0.190); excess of k minus excess of c 0.107 (0.044 to 0.170).
- Strata, with post hoc intervals. Small-integer predictions, 0 to 100 (767 of 1,258 questions, 61%; 40 correct): AUROC(k) 0.555 (0.475 to 0.637), null 0.427, excess 0.128 (0.054 to 0.205). Other parsed predictions (253 questions, 37 correct): AUROC(k) 0.805 (0.726 to 0.878), excess 0.303 (0.224 to 0.375). The first version's "other answers" group (491 questions, AUROC 0.851) mixed these 253 with the 238 unparsed outputs.
- The two stratum AUROCs do not decompose the pooled 0.693, because pooled AUROC also counts pairs across strata. Of 90,937 pairs of one correct and one wrong answer, 29,080 lie inside small integers (concordance 0.555) and 7,992 inside other parsed answers (0.805); 18,326 pair a correct answer with an unparsed wrong one (0.713 and 0.892 in those two blocks), and the rest cross the two parsed strata.
- Answer popularity alone (the share of peer answers on other questions that equal Search-o1's answer): AUROC 0.470 (0.429 to 0.511); 0.302 inside small integers and 0.746 inside other parsed answers. The 0.746 may come from answers shared across questions built on the same source list; that was not checked.
- Within-value concordance (pairs of questions where Search-o1 gave the same value, right on one and wrong on the other): 0.668 (0.584 to 0.737) for k, 0.542 (0.463 to 0.650) for c.
- Three agents pooled as targets (3,774 answers, 205 correct): AUROC(k) 0.701 (0.650 to 0.746); excess 0.239 (0.187 to 0.286); within-value concordance 0.604 (0.521 to 0.673).
- Cluster bootstrap over 845 source lists (largest cluster 3 queries): AUROC(k) 0.630 to 0.753, difference from the control 0.008 to 0.149, excess 0.178 to 0.300; close to the query bootstrap.

## The sealed Wiki2 study (PROTOCOL.md)

| Other agents agreeing (k) | Questions | Search-o1 correct | Accuracy |
|---|---|---|---|
| 0 | 936 | 31 | 3.3% |
| 1 | 242 | 28 | 11.6% |
| 2 | 80 | 18 | 22.5% |

With the control: c = 2 on 10 questions, 5 correct (50.0%); c = 1 on 115, 19 correct (16.5%); c = 0 on 1,133, 53 correct (4.7%).

The 5 bootstrap seeds vary only the resampling; each agent ran once, so they say nothing about generation variance. Across them the difference's lower bound stays above 0 (smallest 0.011), and no interval bound moves by more than 0.002. Floors from the protocol: 77 correct answers against a floor of 30, and 40 correct answers where k and c differ against a floor of 20.

## As a fallback rule

The rule was fixed on Wiki1 before the seal: answer when k is at least 1, otherwise abstain and hand the question to a fallback. On Wiki2:

- Answered: 322 of 1,258 (25.6%). Accuracy among answered: 46 of 322, 14.3% (Clopper-Pearson 10.7% to 18.6%).
- Abstained: 936 of 1,258. Search-o1 was right on 31 of them, 3.3% (2.3% to 4.7%).
- Accuracy among answered minus accuracy among abstained: 0.110 (95% bootstrap interval 0.071 to 0.151), a direct interval for the difference.
- Answering everything: 77 of 1,258, 6.1% (4.9% to 7.6%). The rule keeps 46 of the 77 correct answers and drops 31; 276 of the 322 answered questions are still wrong.
- Split-half check: threshold 2 covers 5.8% of half 0 and 7.0% of half 1, below the protocol's 10% coverage floor, so only threshold 1 could be chosen; on half 1 (618 queries) it gives 21 correct of 169 answered, 12.4% (7.9% to 18.4%), at 27.3% coverage. The check confirms the threshold was not tuned on half 1; it does not compare thresholds.

No fallback system was run, so what abstention gains end to end is not measured. On Ecommerce the same rule's pooled accuracy difference, answered minus abstained, is 0.045 (0.009 to 0.085), at accuracy 5.6% among answered.

## Secondary measures (sealed Wiki2 study)

- Each agent as the target, scored by agreement with the other two: ReAct 0.706 (67 correct), Search-o1 0.693 (77 correct), Search-R1 0.703 (61 correct). No intervals were planned for these.
- Gold recall reference (not deployable, it needs relevance labels): for Search-R1, accumulated entity recall has AUROC 0.666 and the label-free agreement count 0.703. The interval for agreement minus recall runs from minus 0.052 to 0.127 and includes 0, so these data do not separate the two.
- Majority selection (take an answer shared by at least two agents, else keep Search-o1): 79 of 1,258 correct, against 77 for Search-o1 alone. No test was planned; 2 questions is not evidence of a gain.

## What failed

- On Ecommerce, agreement is not shown to add to parse status under the question bootstrap: AUROC(k) minus AUROC(b) is minus 0.048 (minus 0.163 to 0.047) and AUROC(s) minus AUROC(b) 0.071 (minus 0.001 to 0.129), both inconclusive; parsed-only AUROC(k) is 0.621 (0.499 to 0.720), inconclusive. The category-cluster interval for AUROC(s) minus AUROC(b) (0.010 to 0.122) is a boundary result, not a gain.
- The pooled analogue of the sealed H2 (agreement with agents beats agreement with non-agentic runs) is inconclusive on Ecommerce: 0.138 (minus 0.015 to 0.258). On Wiki2 H2 holds on the full cohort but not on parsed outputs alone (above).
- The Wiki2 within-value result did not confirm: on Ecommerce, pooled, the concordance is 0.503 (0.437 to 0.604) against 0.604 for the same pooled measure on Wiki2. Inside a single answer value, agreement was not shown to separate right answers from wrong ones on new data.
- S5 sits at the boundary, S6 is inconclusive, and the Search-o1-only tests S7 and S8 miss the floor of 30 correct answers (14), as declared before the run.
- Count questions remain weak on raw AUROC. On Wiki2 small-integer predictions give AUROC 0.555 (0.475 to 0.637), and on Ecommerce, pooled, 0.598 (0.452 to 0.719); both intervals include 0.5. The excess over the null is above 0 in both (0.128 and 0.169) because the null sits well below 0.5 inside small integers (0.427 and 0.429). A positive excess there means agreement does better than the within-bin shuffle; it does not mean agreement ranks count answers well.
- The parse-conditioned Wiki2 reversal is a point reversal only (W1 inconclusive).
- Table 5 replay on Wiki2: 10 of 15 printed agent cells match to 2 decimals, not 15 of 15. The other 5 differ by 0.01: ReAct EM 5.33 against the printed 5.32, SM20 16.38 against 16.37, SM50 23.85 against 23.84; Search-o1 SM10 17.49 against 17.48, SM90 50.32 against 50.31. Per-record EM and soft-match values equal the stored labels (0 mismatches for all 3 agents); the EM counts are 67, 77 and 61 of 1,258. On Ecommerce the re-scored EM counts for ReAct, Search-o1 and Search-R1 are 8, 14 and 23 of 900 (0 record mismatches in all five runs), whose 2-decimal values are 0.89, 1.56 and 2.56; TRQA Table 5 prints 0.88, 1.55 and 2.55. Each of these cells equals truncation; the per-row account is above.
- The first validation record (`results/main-validation.json`) describes its bootstrap check as using independent random streams, but it redrew from the run's own stream. The newer record, `results/main-independent-validation.json`, adds a true second stream (below).

## Reproduction of the paper's numbers

TRQA Table 5, TRQA-Wiki1 test, three agents with Qwen2.5-7B and E5 on the full Wikipedia corpus: our re-score of the released predictions gives 15 of 15 cells equal to the paper to 2 decimals, including the headline Search-o1 EM 11.24 (19 of 169). Per-record EM and soft-match fields: 0 of 169 mismatches for each agent. Evidence label: `released-output replay`. This checks the scoring of released predictions, not the agents.

## Checks on the result

- Sealed Wiki2 run: a separately written validator (`validate/validate_extension.py`, no import of the run's code) passed 120 of 120 checks and rejected 21 of 21 planted corruptions. It recomputes AUROC by an explicit pairwise loop and by mid-rank Mann-Whitney, and redraws the bootstrap on a second (Philox) random stream; those bounds are within about 0.0025 of the run's, and the H1 and H2 decisions are the same under all 5 bootstrap seeds. The first clean rerun, in a fresh virtual environment built from the lockfile with caches off, matched 27 of 27 compared items exactly, including the per-query file byte for byte.
- AMENDMENT-1 and AMENDMENT-2 runs: a second validator (`validate/validate_amendment.py`, no import of the run's code) passed 109 of 109 checks and rejected 56 of 56 planted corruptions. Its point statistics equal the runs' up to floating-point summation order (tolerance 1e-9); its second-stream bootstrap intervals are within 0.01 of the runs' wherever a group has at least 30 correct answers (largest gaps: Wiki2 Search-o1 0.0083, Wiki2 pooled 0.0100, Ecommerce pooled 0.0068), and within 0.03 for smaller groups. On its stream the P1 interval is 0.068 to 0.283. Its own 10,000 within-bin shuffles give a null mean of 0.45250 against the exact null 0.45244 (Wiki2, Search-o1). Every AMENDMENT-2 decision comes out the same on its stream. A clean rerun of both amendment runs in a fresh environment (10 Dec, `results/rerun.v2.json`) matched 33 of 33 compared items exactly.
- Bootstrap seeds: the P1 lower bound under 5 bootstrap seeds (lowest 0.064) measures only the resampling's own Monte Carlo error. It is not extra evidence for P1.
- AMENDMENT-3 run: a third validator (`validate/validate_amendment3.py`) recomputed every point, count and flag from the released files, every interval on an independent stream and its own 10,000 permutations, and passed 627 of 627 checks, rejecting 27 of 27 planted corruptions. It reuses the second validator's parser, magnitude bins and exact null, so it is not fully independent of that validator. On its stream the boundary rules come out the same (E1 minus 0.0007 to 0.130, E3 0.499 to 0.721, W1 minus 0.005 to 0.035). A clean rerun in a fresh environment (`results/rerun.v3.json`) matched 13 of 13 compared items exactly, with 28 of 28 tests passing.
- AMENDMENT-4 run: a fourth validator (`validate/validate_amendment4.py`, importing only numpy, scipy and the two earlier validators) passed 499 of 499 checks and rejected 28 of 28 planted corruptions, among them a correct question moved to another category in all five runs. On its own streams: F1 cluster interval 0.081 to 0.270, F3 0.061 to 0.246, F4 0.034 to 0.261, F5 0.010 to 0.122; permutation null means within 0.002 of the run's and no draw at or above 0.658 under any scheme. A clean rerun in a fresh environment (`results/rerun.json`) matched all 16 compared items exactly, with 33 of 33 tests passing.
- Claims: `scripts/check_claims.py` re-reads every display value in CLAIMS.md (record `results/claims-display-check-final.json`, passed): of 556 values in 73 claims, 451 match their JSON pointer exactly, 39 are traced by the checker's search mode, and 66 are interval levels, table numbers, protocol settings or printed paper values, each with its reason stated.
- Seals: PROTOCOL.md (`results/freeze.json`) and AMENDMENT-1 to AMENDMENT-4 are locally hash-sealed. The seals are local; no external timestamp exists, so a reader cannot verify the sealing time independently.

## Limits

- One released run per agent. Agreement could partly reflect shared sampling luck, and generation variance cannot be measured from the release; the bootstrap seeds vary only the resampling.
- All five runs use Qwen2.5-7B, and the three agents and the single-step run use the same E5 retriever over the same corpus. The result is about this setup.
- The confirmatory test rests on 45 correct answers out of 2,700, from 34 distinct questions, and only 19 correct units from 8 questions have k above 0. With so few positive questions no power figure is quoted; the minimum detectable excess in AMENDMENT-2 was scaled by positive units and is withdrawn (ERRATA.md).
- Percentile bootstrap only. BCa intervals and a coverage simulation for 45 coupled positives were not specified before any seal. With correct units in 25 of 63 categories, the category-cluster percentile interval may under-cover.
- The nulls fix one choice of magnitude bins, optionally inside categories, and draw peer answers uniformly within a cell. None keeps peer parse status or question difficulty, so the excess is not separated from "easy questions on which every agent outputs a number". Parsed-only AUROC(k) (0.621, 0.499 to 0.720) suggests the signal thins there. A null that keeps source-list structure was not specified before the seals.
- Query grouping: on Wiki2 a cluster bootstrap over 845 source lists gives intervals close to the query bootstrap; on Ecommerce, resampling the 63 category codes does not widen the P1 interval. Groups finer than the category code (products, question templates) are not in the extracted release.
- Unparsed classes depend on a keyword list for refusals (300 to 314 Wiki2 ReAct refusals under two lists).
- Accuracy stays low after abstention: 14.3% among answered Wiki2 questions and 5.6% (pooled) on Ecommerce. Where agreement beats the shuffle, it still gives no reason to trust any single answer at these accuracies.
- Exact match only. Agreement within a tolerance (for example within 10%) was not tested.
- AMENDMENT-1, AMENDMENT-3 and AMENDMENT-4 were designed after earlier results were known; only AMENDMENT-2 is confirmatory.

## Corrections to earlier versions

The first version (9 Dec) said the following, which the data do not support as written; each is replaced above.

- That the control differs from k "only in whether the peers ran the agent loop". The control runs also differ in retrieval depth, prompting, parse rate and answer distribution; the contrast is descriptive.
- That the sealed run, the validator and the rerun "agree exactly on every number". Point values and the rerun agree exactly; the validator's second-stream bootstrap bounds differ by up to 0.0025.
- That "the gap is in how the cells were printed". At the time the cause was unknown; the per-row account above is the current, still untested, hypothesis.
- That "most of the signal comes from non-count answers". Stratum AUROCs do not decompose the pooled AUROC, and the earlier non-count group included 238 unparsed outputs.
- That non-overlapping Clopper-Pearson intervals show the fallback rule separates questions. The direct interval for the difference (0.071 to 0.151) now carries that statement.
- That the agreement count and gold recall "cannot be told apart". The interval includes 0; that is imprecision, not equivalence.
- That the decision held "under all 5 seeds" without saying the seeds are bootstrap seeds only.
- That H2 is supported, without the qualifications listed under the control.

The second version (10 Dec) said the following, replaced in the third version:

- That the null draws the replacement question "in proportion to how common its answer is". The sealed AMENDMENT-1 null draws it uniformly from the bin, leave-one-out.
- That chance collisions on popular values "do not explain" agreement's AUROC. The excess is shown against the within-magnitude shuffle only; within-value concordance on Ecommerce is inconclusive.
- That S3 and S4 are "the sealed H1" and "the sealed H2" on a new split. They are pooled analogues; S4 is inconclusive, not a failed replication.
- That S2 is "a supported secondary test" without saying the support is nominal, with no multiplicity adjustment.
- That S5 "depends on the seed". Its lower bound sits at 0 within resampling noise; the effect itself is not shown to vary.
- That agreement is the strongest label-free score available. Parse status is simpler and, on Ecommerce, not beaten.
- That "Agreement ranks answers" without qualification. It beats the within-bin shuffle; it is not shown to beat parse status on Ecommerce or to separate answers inside a single value.

The third version (11 Dec, morning) said the following, replaced in this version:

- That P1 is "supported" without saying the interval assumes independent questions. The category-cluster check is now beside it.
- That the permutation gives "a one-sided p of 0.0001" without saying that it is a Monte Carlo p under one scheme in which a question's three answers are not coupled. The scheme and three category-aware variants are now described.
- That the P1 lower bound "stays above 0 under all 5 bootstrap seeds" as if it were extra evidence. It measures Monte Carlo error only.
- That under the shuffle "chance collisions land more often on wrong answers than on right ones", and that Search-o1's null is below 0.5 "because" its common answers are wrong. These are untested readings.
- That on Wiki2 "agreement does add to parse status". The intervals exclude 0 in a post hoc analysis of data already read; the result is exploratory.
- That none of the resolved agent gaps "stays resolved among parsed outputs" without saying the Wiki1 change comes mainly from smaller samples and the Ecommerce gap really shrinks, and without calling the parsed-only reading a decomposition.
- That the table "looks assembled from at least two formatting paths, one per row". That is a hypothesis.
- That the declared minimum detectable excess is "a rough projection". With 34 positive questions it is not quoted as a power figure.
- That the AMENDMENT-3 validator was "separately written" without saying it reuses the second validator's parser, bins and null.
- That the Ecommerce intervals "are too narrow" if questions in a category share products. The category-cluster interval is not wider.

## Unrun

- R2C reproduction, Table 1, Search-R1 on PopQA (R2C AUROC 84.92 against SelfC 71.63). It needs about 12.1 GB of downloads (BM25 index 2.30 GB, wiki-18 corpus 5.12 GB, Search-R1 4-bit model 4.68 GB) against 7.0 GB of free shared cache, at a measured 4.6 MB/s, and an estimated (not measured) 4 minutes of local inference per query. No runner was written, so no command exists; the first step would be a 5-query pilot.
- R2C's fixed abstention threshold (tau = 0.9) under degraded retrieval, the extension first planned on R2C: unrun for the same reason.
- Fresh runs of any TRQA agent on Wiki2 or Ecommerce, which would give generation variance: needs the E5 dense index (released in 45 GB parts, and an index over the 3.2 million-passage Ecommerce corpus) and GPU time this laptop does not have.
- A bootstrap over Ecommerce product or template groups finer than the category code: the query and qrels files are not in the extracted release.
- Agreement on the subset where all three agents parse, or a null that keeps peer parse status: not specified before any seal, so not run.
- BCa intervals or a coverage simulation for the 45-positive bootstrap, including the category-cluster version.
- A null that keeps source-list structure (shuffling only across source lists): not specified before the AMENDMENT-2 seal, so not run.
- An answer extractor the authors used other than `prediction_cleaned`: none is released besides that field.
- Agreement within a tolerance instead of exact match: no tolerance was fixed before any seal.

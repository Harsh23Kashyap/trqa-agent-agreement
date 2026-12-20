# AMENDMENT-4: category-aware Ecommerce check and an answer-extractor audit of TRQA Table 5 (post hoc sensitivity analysis)

## Status

Declared 2026-12-11 and locally hash-sealed with the code it runs in `results/freeze-amendment-4.json` before the run it describes. This is a post hoc sensitivity analysis. Every split it touches has already been read (Wiki1 as the development slice, Wiki2 in the sealed run and AMENDMENT-1, Ecommerce in AMENDMENT-2 and AMENDMENT-3), so nothing here is confirmatory. Its rules are fixed below before any of its numbers were computed, and its results are reported whichever way they fall. PROTOCOL.md, AMENDMENT-1 to AMENDMENT-3, their seals and every earlier output stay unchanged. P1 of AMENDMENT-2 keeps its sealed definition and outcome; this amendment asks how much of it survives when the Ecommerce questions are not treated as independent.

What was known before this seal (`results/exposure-ledger.md`): the Ecommerce query ids end in a short code after the last underscore (example query and retrieved-document identifiers withheld in this publication copy), 63 codes of 14 to 19 questions each over the 900 questions; this was seen in the AMENDMENT-3 validation stage, without any correctness or agreement value per code. On the Wiki1 development slice only: the unparsed outputs of the five runs (for example `Insufficient information`, `\text{Insufficient Data`, `yes`, `no`, place names, empty strings) and counts of parsed outputs with several numbers, a scale word or a percent sign; the released `prediction_cleaned` field equals the sealed first-number value on every Wiki1 record; a timing smoke test of the runner below on Wiki1 (1,000 resamples, 200 permutations, the Wiki1 property code standing in for a category), not kept as a result. No Wiki2 or Ecommerce value of any statistic defined here was computed before the seal.

## Why

The final 10-model review of the delivered study (9 of 10 send after fixes) raised these points:

1. The Ecommerce bootstrap and permutation treat the 900 questions as independent and exchangeable, but the ids carry a product-category code. The single confirmatory lower bound (P1, 0.066) depends on that assumption.
2. The Ecommerce signal may rest on a few questions: for a correct target, k of 1 or more means a peer gave the same correct answer. No k-by-correctness count table was reported for Ecommerce.
3. The AMENDMENT-3 permutation cycles questions within each bin of each target agent separately, so the three units of one question are not kept together; the text did not say so.
4. Table 5 depends on one answer extractor (the first number in the output). What the unparsed outputs are, and whether a different extractor moves the agent rankings, was not checked.

## Data

The released per-query files of the five runs used throughout (`mahtaa/trqa_experiments`, revision a95f566b9247e92317182f761b3b8dc67852cf7b) for TRQA-Wiki1, Wiki2 and Ecommerce test, checked against `environment/inputs.sha256` and `environment/inputs-ecommerce.sha256` before anything is read; the printed Table 5 cells in `environment/table5-printed.json`.

## Evaluation cohort

Per split, every query id present in all five runs (as sealed): 169, 1,258 and 900 questions.

## Definitions

- Value, parse, agreement k, units, pooled and agent-stratified AUROC, AUROC(b) and AUROC(s) with s = 3b + k: as in AMENDMENT-3.
- Category (Ecommerce): the part of the query id after the last underscore. The count of categories is recorded, not assumed.
- Spread: number of categories with at least one question that some agent answers correctly; positive questions and positive units per category; positive units in the top 1, 3 and 5 categories.
- k-by-correctness table: for each target agent and pooled, the number of correct and wrong units at k = 0, 1 and 2; the number of correct units with k of 1 or more, the distinct questions behind them and their categories.
- Within-magnitude null (sealed, AMENDMENT-1): the peers of target answer i are those of another question drawn from the same magnitude bin of the target's answer, leave-one-out, as an exact expectation.
- Category-within-bin null: the same, with the cell (category, magnitude bin) in place of the bin, so the donor question shares the category. A unit alone in its cell gets k = 0 under this null.
- Question bootstrap: `chance_null.query_weights`, as in AMENDMENT-2 and AMENDMENT-3 (seed 1 reproduces the AMENDMENT-3 pooled excess; the summary records the gap). Category-cluster bootstrap: `chance_null.cluster_weights` with the category as cluster, so whole categories are drawn with replacement; every statistic, including both nulls, is recomputed on each resample. 10,000 resamples for each of seeds 1 to 5, percentile 95% intervals, seed 1 reported with every seed's interval beside it.
- Leave-one-category-out: the pooled excess over each null, recomputed with one category removed, for every category; the minimum, the maximum, the number of categories whose removal takes the excess to 0 or below, and the result of removing the category with the most positive units.
- Permutations (10,000 each, Monte Carlo one-sided p = (1 + number of null AUROCs at or above the observed pooled AUROC(k)) / 10,001). Each is a null for this exact scheme only:
  - A3 scheme (seed 1, repeated to tie to AMENDMENT-3): each target agent gets its own random cycle of questions within the magnitude bins of its own target answers. The three units of one question are therefore not coupled: they usually take their peers from three different donor questions.
  - Category-within-bin, strict (seed 2): the same cycle within each (category, bin) cell; a unit alone in its cell gets k = 0. The number of such units is recorded.
  - Category-within-bin, fallback (seed 3): cells of one unit are merged into one cross-category cell per bin.
  - Coupled within category (seed 4): one random cycle of questions within each category, shared by the three target agents, so all three units of a question take their peers from the same donor question; k is then counted against the target's own answer as before. Magnitude bins are not kept in this variant, because the three agents' answers on one question can fall in different bins.
- Answer extractors (prediction side only; the gold value is always read by the sealed rule; every value rounded to 3 decimals):
  - sealed_first_number: the sealed rule (`trqa_score.canonical`), which equals the released `prediction_cleaned` field on Wiki1.
  - last_number: the last number in the output (same number pattern), for outputs such as `a + b = c`.
  - scale_aware_first: the first number, multiplied by a scale word right after it (thousand, million, billion, trillion, also inside `\text{`) or by scientific notation right after it (`e5`, `\times 10^{5}`). A percent sign is left as is, since the gold unit is not known from the output.
  - scale_aware_with_words: scale_aware_first, and for outputs with no digit, the first run of spelled-out number words (zero to nineteen, the tens, hundred, thousand, million, billion).
- Classes of unparsed outputs (outputs the sealed rule leaves without a number), applied in this order: empty (no text); refusal (insufficient, unknown, not available or determinable or provided and similar, cannot, unable, no data or information, N/A, null); number in words; placeholder (for example `YOUR_ANSWER`); non-numeric answer (everything else, for example yes, no, a place name). An unparsed output cannot hold more than one number, since it holds no digit; for parsed outputs the audit counts those with two or more distinct numbers, a scale word or scientific notation right after the first number, and a percent sign.
- Re-scored cells: for each of the 5 runs on each split and each extractor, the completion rate (outputs with a number, over n) beside EM and SM10 to SM90 (75 cells per extractor); how many of the 75 printed cells each extractor reproduces under 2-decimal rounding and truncation; the order of the three agents and of all five runs on each of the 5 metrics per split; and paired question-bootstrap intervals (seed 1, 10,000) of the EM differences between the three agent pairs under each extractor.
- A ranking moves when the rank of any run (ties share the better rank) differs from the sealed extractor's on that split and metric.

## Decision rules

Fixed in `environment/amendment-4-decisions.json` and applied by the runner, all labelled sensitivity: supported if the seed-1 lower bound exceeds the null value; refuted if the upper bound is below it; a tie if the interval lies within the given margin; inconclusive otherwise; inconclusive (floor not met) under 30 positive units; a p rule is supported if p is below 0.05.

- F1 (lead): pooled Ecommerce excess over the within-magnitude null, category-cluster bootstrap, above 0.
- F2: agent-stratified excess over the same null, category-cluster bootstrap, above 0.
- F3: pooled excess over the category-within-bin null, category-cluster bootstrap, above 0.
- F4: pooled excess over the category-within-bin null, question bootstrap, above 0.
- F5: pooled AUROC(s) minus AUROC(b), category-cluster bootstrap, above 0 (tie margin 0.03).
- F6, F7, F8: the strict, fallback and coupled permutation p values.

The spread, the k-by-correctness table, leave-one-category-out and the extractor audit are descriptive.

Reading rule for the write-up, fixed now: if F1's seed-1 lower bound is at or below 0, the note leads with the reproduction, the Table 5 formatting finding and the parse decomposition, and agreement is described as exploratory. If F1 is supported, agreement stays a qualified secondary result beside the parse baseline, as in AMENDMENT-3.

## Run

`cd <pkg> && environment/.venv/bin/python <driver> a4-category`, where the driver (`private/notes/a4-driver.py`) calls `prt.integrity.run_with_receipt` on `environment/.venv/bin/python scripts/run_amendment4.py a4-category`, receipt `results/receipts/amendment-a4-category.json.gz`, log `results/logs/amendment-a4-category.log`. This is a light CPU job (numpy only, under a minute expected), so it runs directly rather than through prt heavy. The runner checks all five seals and the input hashes and refuses to write over an existing run. Outputs: `results/amendment/a4-category/summary.json` and `progress.jsonl`. No per-query file is written.

## Costs

CPU only, no network, no model. The Wiki1 smoke test took under 1 s at a tenth of the resamples and 2% of the permutations.

## Rerun tolerance

A clean rerun under a new run name must reproduce every number exactly (fixed inputs, seeded resamples and permutations).

## Failure handling

As in PROTOCOL.md: a crash keeps the run directory, progress file and log; the fix goes in a new amendment and runs under a new name. A rule that comes out against the earlier reading is reported as it comes out.

## Validation scope

Planned for the validation stage: an implementation written separately from `scripts/run_amendment4.py` recomputes the category counts and spread, the k-by-correctness table, the category-cluster bootstrap point values, the leave-one-category-out values, the unparsed classes and the re-scored cells and rankings from the raw files, and a clean rerun under a new run name.

## Unrun

- Product or template groups finer than the id code (the query and qrels files are not in the extracted release).
- BCa intervals or a coverage simulation for the 45-positive bootstrap.
- An extractor the authors used other than `prediction_cleaned` (none is released besides that field).
- Fresh agent runs (generation variance): not feasible on this laptop, as in AMENDMENT-2.

## Sealed files

AMENDMENT-4.md, `scripts/run_amendment4.py`, `scripts/run_amendment3.py`, `scripts/run_amendment2.py`, `scripts/run_amendment.py`, `src/chance_null.py`, `src/trqa_score.py`, `tests/test_amendment4.py`, `tests/test_amendment3.py`, `environment/amendment-4-decisions.json`, `environment/table5-printed.json`, `environment/inputs.sha256`, `environment/inputs-ecommerce.sha256`, `environment/uv.lock`. The tests (5 new, all tests in `tests/` passing before the seal) check that the sealed extractor equals the sealed scorer, the three alternative extractors on fixed strings, the unparsed classes, that the cell null with magnitude bins as cells equals the sealed null, and that a within-category cycle keeps categories and never keeps a question's own peers.

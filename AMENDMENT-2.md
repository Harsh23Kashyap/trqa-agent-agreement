# AMENDMENT-2: confirmatory test of the chance-collision null on TRQA-Ecommerce

## Status

Declared 2026-12-10 after the AMENDMENT-1 run `a1-wiki2` and before any TRQA-Ecommerce per-query value was read; locally hash-sealed in `results/freeze-amendment-2.json`. Immediately before the seal, the five Ecommerce per-query files named below were extracted from the release and hashed into `environment/inputs-ecommerce.sha256`, without parsing or printing any record. The only Ecommerce numbers seen are the published aggregates in TRQA Tables 2, 3 and 5 (`results/exposure-ledger.md`). PROTOCOL.md, AMENDMENT-1 and their seals are unchanged.

## Question

On a split that no code in this study has read (TRQA-Ecommerce test: synthetic product data; TRQA Table 3 lists 52% count and 31% percentage questions), does agreement between agents carry information about correctness beyond what chance collisions of popular values give?

## What the exploration found

From `results/amendment/a1-wiki2/summary.json` (TRQA-Wiki2 test, 1,258 questions, exploratory):

- Within-magnitude null AUROC of k for Search-o1: 0.452 (95% interval 0.440 to 0.466), below 0.5, because Search-o1's most common answers are mostly wrong (0: 1 of 209 correct; 1: 3 of 162; 2: 2 of 101). Excess AUROC 0.241 (0.182 to 0.302); no one of 10,000 within-bin shuffles reached the observed AUROC.
- Small-integer predictions (767 questions, 40 correct): AUROC(k) 0.555 (0.475 to 0.637), null 0.427, excess 0.128 (0.054 to 0.205).
- Same-value pairs: concordance of k 0.668 (0.584 to 0.737).
- Three agents pooled as targets (3,774 units, 205 correct): excess 0.239 (0.187 to 0.286); within-value concordance 0.604 (0.521 to 0.673).
- Matched coverage (Search-o1): at the coverage of c at least 1 (125 of 1,258), accuracy 18.6% for k against 19.2% for c, difference minus 0.6 points (minus 6.7 to 6.3).

## Data

- Release `mahtaa/trqa_experiments`, revision a95f566b9247e92317182f761b3b8dc67852cf7b, zip sha256 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77 (as in PROTOCOL.md).
- Files: `ecommerce_test/generation_<run>/evaluation_results_per_query_metrics.jsonl` for the same five runs as the sealed study (Search-o1, ReAct and Search-R1 on Qwen2.5-7B with E5; Qwen2.5-7B closed-book; Qwen2.5-7B with one E5 retrieval step of 50 passages), extracted to `private/data/trqa_results/ecommerce_test/` (private; no licence in the release). Hashes in `environment/inputs-ecommerce.sha256`; the runner refuses to start if any differs.

## Evaluation cohort

Every query id present in all five Ecommerce runs. Expected 900 (TRQA Table 2). No other exclusion.

## Methods

Exactly the AMENDMENT-1 statistics, the sealed scorer and the sealed agreement rule, computed by `scripts/run_amendment2.py`, which imports them from `scripts/run_amendment.py` and `src/chance_null.py` unchanged. Its differences from the AMENDMENT-1 runner are only in reporting: a statistic undefined in the whole cohort (a stratum with no correct or no wrong answer) is written as null instead of stopping the run, a permutation p-value is null when the observed AUROC is undefined, and a decision on an undefined value is "inconclusive (undefined)". The reason: after the Wiki2 run, a check showed that the percentile step raises on a statistic that is undefined in every resample, which is likely on Ecommerce, where Table 5 implies about 14 correct Search-o1 answers. The runner also re-scores EM and SM for all five runs against the stored per-record fields.

## Control

As sealed: agreement c of the target with the two non-agentic Qwen2.5-7B runs, now also corrected by its own chance-collision null. The control is a descriptive contrast, not an isolation of the agent loop: the control runs also differ in retrieval depth, prompting, parse rate and answer distribution.

## Primary endpoint

P1: excess AUROC of k over the within-magnitude chance-collision null, with the three agents pooled as targets (unit = question and target agent; resampling a question keeps its three units together), 95% percentile bootstrap, 10,000 resamples, seed 1.

Why pooled: Table 5 gives Search-o1 EM 1.55% on 900 questions, about 14 correct answers, below the sealed floor of 30; ReAct (0.88%) and Search-R1 (2.55%) add about 8 and 23, about 45 positive units in all.

Numerical target: lower bound above 0. Scaling the Wiki2 pooled interval (half-width about 0.05 at 205 positive units) to about 45 gives a half-width near 0.11 and a minimum detectable excess near 0.15 at 80% power; the Wiki2 excess (0.239) is above it, so a smaller Ecommerce effect may be missed.

## Analysis plan

- Decision rules are fixed in `environment/amendment-2-decisions.json` and applied by the runner: supported if the 95% lower bound exceeds the null value; refuted if the upper bound is below it; a tie if the interval lies within 0.03 of it; inconclusive otherwise; inconclusive (floor not met) if fewer than 30 positive units.
- Seeds: decisions use seed 1. The summary lists the lowest lower bound and highest upper bound over seeds 1 to 5, and the report states whether any decision would differ under seeds 2 to 5.
- Cluster bootstrap: robustness only, with the AMENDMENT-1 guard (at least 100 clusters, none above 10% of queries); never used for a decision.
- Secondary decisions, reported without multiplicity adjustment and labelled secondary: S1 within-value concordance of k above 0.5 (pooled); S2 excess AUROC of k inside small-integer predictions (pooled); S3 AUROC of k above 0.5 (pooled; the sealed H1 on a new split); S4 AUROC(k) minus AUROC(c) above 0 (pooled; the sealed H2); S5 excess(k) minus excess(c) above 0 (pooled); S6 accuracy(k) minus accuracy(c) at the coverage of c at least 1 (pooled); S7 and S8, excess AUROC and AUROC of k with Search-o1 as the only target, with the sealed floor of 30 correct answers (expected to be inconclusive by the floor).
- Every other AMENDMENT-1 statistic is reported descriptively.

## Costs

CPU only, about 3 minutes (the Wiki2 run took 154 s on 1,258 questions). Run through `python3 -m prt heavy`.

## Rerun tolerance

A clean rerun under a new run name must reproduce every number exactly (fixed inputs, seeded resampling and shuffles).

## Failure handling

As in PROTOCOL.md: a crash keeps the run directory, progress file and log; the fix goes in a new amendment and runs under a new name. A missed target is reported as missed.

## Run

`cd ../../toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment2.py a2-ecommerce`, inside `prt.integrity.run_with_receipt`, receipt `results/receipts/amendment-a2-ecommerce.json.gz`, log `results/logs/amendment-a2-ecommerce.log`. Outputs: `results/amendment/a2-ecommerce/summary.json` and `progress.jsonl`; per-query file `private/runs/a2-ecommerce/per_query.jsonl` (private).

## Validation scope

Planned for the validation stage: an implementation written separately from `src/chance_null.py` recomputes the primary endpoint and at least the strata, null and matched-coverage numbers for both amendment runs; a clean rerun of both under new run names.

## Unrun

- Fresh agent runs on Ecommerce (one released run per agent): needs the agents, the E5 index over the 3.2 million-passage Ecommerce corpus and a GPU budget this laptop does not have.
- A null that also keeps cluster structure (shuffling only across source lists): not specified before this seal.

## Sealed files

AMENDMENT-2.md, `scripts/run_amendment2.py`, `scripts/run_amendment.py`, `src/chance_null.py`, `src/trqa_score.py`, `tests/test_amendment2.py`, `environment/amendment-2-decisions.json`, `environment/inputs-ecommerce.sha256`, `environment/uv.lock`.

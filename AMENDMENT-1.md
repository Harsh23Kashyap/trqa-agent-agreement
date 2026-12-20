# AMENDMENT-1: chance-collision null, prediction strata and matched coverage on TRQA-Wiki2 (exploratory)

## Status

Declared 2026-12-10 before the run it describes, and locally hash-sealed with the code it runs in `results/freeze-amendment-1.json`. This amendment is exploratory. TRQA-Wiki2 per-query values were read in the sealed run (`results/extension/main/`) and in a profiling pass on 2026-12-10 at 01:27 (`results/exposure-ledger.md`), so nothing here is a confirmatory test. PROTOCOL.md, its seal `results/freeze.json` and every earlier output stay unchanged, and the sealed primary endpoint keeps its sealed definition. The confirmatory test is AMENDMENT-2 on TRQA-Ecommerce, written after this run and sealed before any Ecommerce per-query file is extracted.

## Why

A review of the delivered study found seven gaps that the sealed analysis cannot answer:

1. No chance-collision baseline. Small integers can match by chance, and a value that many agents give may be more or less often correct than a rare one. The sealed control does not measure this.
2. The two prediction strata had no intervals. The "other" stratum (491 questions) also holds every unparsed Search-o1 output; those are all wrong and all have k = 0, so they push the pooled AUROC up without any agreement information.
3. At its own operating points the control is more precise than k; no comparison at matched coverage exists.
4. Parse rates were not reported, and an unparsed answer forces k = 0 or c = 0.
5. Queries were treated as independent, but TRQA-Wiki2 query ids share source entity lists.
6. Non-overlap of the answered and abstained Clopper-Pearson intervals was used as if it were a test of their difference.
7. The split-half check did not show which thresholds met the 10% coverage floor on each half.

The 01:27 profiling pass (Wiki2, after the protocol seal) found these parse counts out of 1,258: Search-o1 1,020, ReAct 740, Search-R1 1,033, Qwen2.5-7B closed-book 651, Qwen2.5-7B with one E5 step 437. Search-o1's most common answers are 0 (209 questions), 1 (162) and 2 (101); the most common gold answers are 4 (140), 3 (120) and 5 (107); 1,022 of 1,258 gold answers are integers from 0 to 100.

## Definitions

- Value: the sealed scorer's canonical value of a prediction (`src/trqa_score.py`: first number, commas removed, 3 decimals); unparsed when no number is found. Agreement is equality of two parsed values, as sealed.
- Magnitude bins of the target answer (11): unparsed; integer 0; integers 1 to 9; integers 10 to 100; integers 101 to 999; integers 1,000 to 9,999; integers of 10,000 or more; negative integers; non-integers below 1 in absolute value; non-integers from 1 to below 100; non-integers of 100 or more.
- Strata: small-integer predictions (integer 0 to 100, the first three integer bins); other parsed predictions (the other seven parsed bins); unparsed predictions (never correct, so no AUROC exists inside this stratum).
- Within-magnitude chance-collision null for k: for query i in bin B, the two peer answers are replaced by those of another query j drawn from B (leave-one-out). k_null counts how many of them equal the target answer. The null AUROC is the expected AUROC of k_null over independent draws, computed exactly. Excess AUROC = AUROC(k) minus null AUROC. The control c gets its own null from the two control runs' answers, and the chance-corrected contrast is excess(k) minus excess(c).
- Permutation version of the same null (Search-o1 only): inside each bin, queries are put in a random cycle and each takes the peer answers of the next one, so no query keeps its own peers; 10,000 cycles, seed 1; null mean, 2.5th and 97.5th percentiles, one-sided p = (1 + number of null AUROCs at or above the observed) / 10,001.
- Within-value concordance: AUROC computed only over (correct, wrong) pairs whose Search-o1 answers are the same value. If peers' answers depend on the target answer's value and nothing else, its expected value is 0.5, so it needs no shuffle; pairs that share a value are counted and reported.
- Answer popularity score (label-free): the share of peer answers on all other queries that equal the target answer; its AUROC and AUROC(k) minus AUROC(popularity). The same score built from the control answers is reported beside it.
- Matched coverage: expected accuracy of the top fraction of queries ranked by k and by c, with ties at the cut broken at random, at the full-cohort coverage of each rule (k at least 1, k = 2, c at least 1, c = 2) and at 5%, 10% and 25%; the paired difference is k minus c at the same coverage.
- Fallback difference: accuracy among answered minus accuracy among abstained, for the rule k at least 1 and for the rule c at least 1.
- Pooled AUROC decomposition (point values): for each block (stratum of the correct answer, stratum of the wrong answer), its share of all (correct, wrong) pairs and its concordance.
- Split-half coverage: coverage of thresholds 1 and 2 on each half of the sealed split.
- Pooled targets: each of the three agents is the target in turn and the other two are its peers; the unit is (query, target), and resampling a query keeps its three units together.
- Cluster: a query id without its last underscore segment (for example the base list behind several aggregated properties). On Wiki2 this gives 845 clusters for 1,258 queries (520 of size 1, 237 of size 2, 88 of size 3). The cluster bootstrap runs only if there are at least 100 clusters and none holds more than 10% of the queries; otherwise it is reported as not applied.

## Analysis

- Query bootstrap: 10,000 resamples for each of seeds 1 to 5, drawn in the same order as the sealed run, so seed 1 reproduces the sealed intervals for AUROC(k) and the difference (the summary records the gap). Percentile 95% intervals; seed 1 is reported, with the lowest lower bound and highest upper bound over the five seeds. These are bootstrap seeds only; each agent has one released run.
- Cluster bootstrap: the same statistics with clusters resampled, seeds 1 to 5.
- Every statistic is reported for all 1,258 questions, for questions where Search-o1 parsed, and for each parsed stratum, for Search-o1 as target and for the pooled targets.
- Reading rule, exploratory only: an excess interval with lower bound above 0 says agreement carries information beyond chance collisions inside the magnitude bin; an interval inside minus 0.03 to 0.03 says chance collisions account for the AUROC; anything else is unresolved. No Wiki2 result is called confirmed.

## Run

`cd ../../toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment.py wiki2_test a1-wiki2`, inside `prt.integrity.run_with_receipt`. The runner checks `results/freeze.json` and `results/freeze-amendment-1.json`, checks the Wiki2 input hashes in `environment/inputs.sha256`, and refuses to write over an existing run. Outputs: `results/amendment/a1-wiki2/summary.json` and `progress.jsonl`, the receipt `results/receipts/amendment-a1-wiki2.json.gz`, the log `results/logs/amendment-a1-wiki2.log`, and the per-query file `private/runs/a1-wiki2/per_query.jsonl` (private).

## Failure handling

As in PROTOCOL.md: a failed run keeps its directory, progress file and log; the fix goes in a new amendment and runs under a new run name.

## Sealed files

AMENDMENT-1.md, `src/chance_null.py`, `scripts/run_amendment.py`, `tests/test_chance_null.py`, `environment/uv.lock`, `environment/inputs.sha256`. The tests (21 of 21 passing before the seal) include a check that the analytic null matches 400 shuffles within 0.01 on synthetic data, and the Wiki1 development slice was used for a timing smoke test (`results/exposure-ledger.md`).

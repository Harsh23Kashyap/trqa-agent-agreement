# Exposure ledger

What was seen, and when, before the protocol seal. Times are IST on 2026-12-09.

| Time | What was seen | Split | Effect on design |
|---|---|---|---|
| 01:13 | Download speed tests on the R2C corpus (100 MB single stream in 60.9 s; 160 MB over 8 streams in 36 s) | none | R2C port ruled out (FEASIBILITY.md) |
| 01:16 to 01:30 | TRQA paper Tables 5, 6, 8 (published aggregates for Wiki1, Wiki2, Ecommerce) | all, aggregates only | Reproduction target and held-out split chosen |
| 01:24 | Released `evaluation_results_metrics.json` aggregates for every Wiki1 generation run | Wiki1 | Confirmed the release matches Table 5 before writing the tolerance; tolerance is exact, so this does not loosen it |
| 01:25 | Keys of per-query records in every Wiki1 and Wiki2 generation run, and one Wiki1 Search-o1 record in full | Wiki1 record; Wiki2 keys only | Learned that Search-o1 records carry no per-query recall |
| 01:27 | Baseline re-score, Wiki1, 3 agents (BASELINE_FIDELITY.md) | Wiki1 | None |
| 01:31 | Discriminating-power check, Wiki1 (`results/dev/devcheck-wiki1.json`) | Wiki1 | Primary target set to Search-o1; threshold k >= 1 fixed; k >= 2 dropped as primary rule (coverage 4 of 169) |
| 01:34 | Smoke test of the sealed analysis on Wiki1 (`results/dev/runner-smoke-wiki1.json`) | Wiki1 | Recall reference and split-half rule kept as secondary measures |

Not seen before the seal: any TRQA-Wiki2 per-query prediction, gold answer, agreement count, AUROC, or rescored count. The only Wiki2 numbers seen are the published Table 5 and Table 8 aggregates.

## After the seal

| Time | What was seen | Split | Effect on design |
|---|---|---|---|
| 01:51 | Sealed run `main` summary (`results/extension/main/summary.json`) | Wiki2 | None; design was sealed at 01:40:28 |
| 01:52 | Post hoc check of the 5 Table 5 Wiki2 cells that differ by 0.01: rounding matches 10 of 15, truncation 12 of 15 | Wiki2 aggregates | None; reported as a missed secondary measure |
| 01:56 | Clean rerun `rerun1`, compared with `main` | Wiki2 | None; identical |
| 2026-12-10, about 01:27 | Fix round, before AMENDMENT-1: Wiki2 parse counts for all five runs, most common Search-o1 answers, most common gold answers, gold small-integer count | Wiki2 | Strata redefined (unparsed outputs split from other answers); magnitude bins for the chance-collision null written into AMENDMENT-1 |
| 2026-12-10, about 01:29 | Wiki2 query id structure and qrels (`test_queries_wiki2.jsonl`, `test_qrels_wiki2.jsonl`): 845 base entity lists for 1,258 ids | Wiki2 ids only | Cluster rule for the cluster bootstrap |
| 2026-12-10, about 01:34 | Timing smoke test of the amendment statistics on the Wiki1 development slice (1,000 resamples, not kept as a result) | Wiki1 | None |

## TRQA-Ecommerce

Before AMENDMENT-2 is sealed, only the published Table 2, 3 and 5 aggregates for Ecommerce have been seen (900 test queries; Search-o1 EM 1.55%, ReAct 0.88%, Search-R1 2.55%). No Ecommerce file has been extracted from the release and no per-query Ecommerce value, id or aggregate metrics file has been read.

| Time | What was seen | Split | Effect on design |
|---|---|---|---|
| 2026-12-10, 01:37 to 01:40 | AMENDMENT-1 run `a1-wiki2` summary | Wiki2 | Choice of the AMENDMENT-2 primary (pooled targets, because Table 5 implies about 14 correct Search-o1 answers on Ecommerce) and its secondary rules |
| 2026-12-10, 01:45 | Five Ecommerce per-query files extracted from the release (zip sha256 checked) and hashed into `environment/inputs-ecommerce.sha256`; no record parsed or printed | Ecommerce, bytes only | None |
| 2026-12-10, 01:50 | AMENDMENT-2 run `a2-ecommerce` summary (first read of any Ecommerce per-query value) | Ecommerce | None; AMENDMENT-2 was sealed at 01:46:04 |

## AMENDMENT-3 (sensitivity, all splits already read)

| Time | What was seen | Split | Effect on design |
|---|---|---|---|
| 2026-12-11, 09:55 to 10:05 | Before AMENDMENT-3: the review's arithmetic from counts already in the AMENDMENT-1 and AMENDMENT-2 summaries (parse-indicator AUROC about 0.705 pooled Ecommerce; Wiki2 EM among parsed about 9.1% ReAct, 7.5% Search-o1); a timing smoke test of `scripts/run_amendment3.py` on Wiki1 (1,000 resamples, 500 permutations, not kept), which showed Wiki1 Table 5 cell flags (23 of 25 cells match rounding, 17 of 25 truncation) | Wiki1; Wiki2 and Ecommerce aggregates already read | AMENDMENT-3 rules written; none changed after the smoke test |

## AMENDMENT-4 (sensitivity, all splits already read)

| Time | What was seen | Split | Effect on design |
|---|---|---|---|
| 2026-12-11, earlier stage (AMENDMENT-3 validation) | Ecommerce id suffix structure: 63 codes, 14 to 19 questions each; no correctness or agreement value per code | Ecommerce ids only | Category rule (suffix after the last underscore) |
| 2026-12-11, before the AMENDMENT-4 seal | Wiki1 unparsed outputs of the five runs (refusal phrases, yes or no, place names, empty strings, a placeholder), counts of parsed Wiki1 outputs with several numbers, a scale word or a percent sign; `prediction_cleaned` equals the sealed first number on every Wiki1 record; timing smoke test of `scripts/run_amendment4.py` on Wiki1 (1,000 resamples, 200 permutations, property code as a stand-in category; scratch in `private/notes/a4-smoke/`), which also showed Wiki1 printed-cell matches per extractor and 2 Wiki1 rankings that move | Wiki1 | Extractors, unparsed classes and parsed-format flags written into AMENDMENT-4; none changed after the smoke test |

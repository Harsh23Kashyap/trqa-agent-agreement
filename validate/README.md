# validate

`validate_extension.py <run-name> <output.json>`: a separately written check of a sealed run. It imports nothing from `src/` or `scripts/`. It recomputes every number in `results/extension/<run-name>/summary.json` from the released files, computes AUROC two more ways (an explicit pairwise loop and mid-rank Mann-Whitney), redraws the bootstrap on the run's stream and on an independent Philox stream (10,000 resamples, 5 seeds), checks the seal hashes, and plants 21 corruptions that each must be caught.

```
environment/.venv/bin/python validate/validate_extension.py main "$(mktemp -d)/validation.json"
```

The recorded result is `results/main-independent-validation.json`: 120 of 120 checks passed, 21 of 21 corruptions rejected. The output file is opened for exclusive creation, so pick a new path each time.

`validate_amendment.py <wiki2-run> <ecommerce-run> <output.json>`: a separately written check of the two amendment runs (AMENDMENT-1 on TRQA-Wiki2, exploratory; AMENDMENT-2 on TRQA-Ecommerce, confirmatory), written from the amendment texts and the released per-query files. It imports nothing from `src/` or `scripts/`. It recomputes the cohort, the parse counts, every per-query row and the 79 point statistics of each block (Search-o1 as target, and the three agents pooled): the exact within-magnitude null, excess AUROC, the three strata, within-value concordance, answer popularity, matched coverage and the fallback differences. It redraws every interval on an independent Philox stream (10,000 resamples, query and cluster bootstrap), runs its own 10,000 within-bin cycles for the permutation null, re-scores EM and SM for all five Ecommerce runs, re-applies the AMENDMENT-2 decision rules, checks the seals and input hashes, and plants 27 corruptions on the Wiki2 run and 29 on the Ecommerce run, each of which must be caught. Point values must agree to 1e-9; intervals within 0.01 (0.03 where a stratum has fewer than 30 correct answers, or the independent stream's own order-statistic band where that is wider).

```
environment/.venv/bin/python validate/validate_amendment.py a1-wiki2 a2-ecommerce "$(mktemp -d)/validation.json"
```

The recorded result is `results/amendment-validation.json`: 109 of 109 checks passed, 56 of 56 corruptions rejected.

`validate_amendment3.py <a3-run> <output.json>`: a separately written check of the AMENDMENT-3 run, from AMENDMENT-3.md, its decision file, the printed Table 5 cells and the released per-query files. It imports nothing from `src/` or `scripts/`; it reuses the parser, magnitude bins and exact within-magnitude null of `validate_amendment.py`. It recomputes b, s = 3b + k, pooled, parsed-only and agent-stratified AUROC (level counting, with a mid-rank Mann-Whitney second method for the points), the stratified null and excess, parse-conditioned EM with Clopper-Pearson intervals, the agent rankings, the distinct questions behind the positives, the 75 Table 5 rounding and truncation flags and the record mismatches. It redraws every interval on an independent Philox stream (10,000 resamples), runs its own 10,000 question-level within-bin cycles for the permutation null, re-applies the 13 decision rules, checks the tie to the AMENDMENT-2 run, all four seals and the input hashes, and plants 27 corruptions (reorders, score changes, membership changes, label flips, a seal and an input hash), each of which must be caught. Points agree to 1e-9; intervals within 0.01 (0.03 under 30 positive units, or 1.5 times the run's own spread over its five seeds where that is wider); permutation null means within 0.005 and quantiles within 0.015, with the same decision at 0.05.

```
environment/.venv/bin/python validate/validate_amendment3.py a3-parse "$(mktemp -d)/validation.json"
```

The recorded result is `results/amendment-3-validation.json`: 627 of 627 checks passed, 27 of 27 corruptions rejected; on the clean rerun `results/amendment-3-rerun-validation.json` gives the same. The validator's section-divider comments were removed after both records were written; the syntax tree is unchanged (as-run copy in `private/notes/a3-validate/`).

`validate_amendment4.py <a4-run> <output.json>`: a separately written check of the AMENDMENT-4 run (post hoc sensitivity), from AMENDMENT-4.md, its decision file, the printed Table 5 cells and the released per-query files. It imports nothing from `src/` or `scripts/`; it reuses the parser, bins and exact null of `validate_amendment.py` and the weighted AUROC helpers of `validate_amendment3.py`. It recomputes the 63 categories and the spread of the positives, the k-by-correctness table, every point value of the question and category-cluster bootstraps (pooled and agent-stratified, both nulls, AUROC(b) and AUROC(s) minus AUROC(b)), all 63 leave-one-category-out values, the four permutation schemes on its own stream (random cycles drawn by sorting on random keys), its own versions of the three alternative extractors and the unparsed classes, the 75 re-scored cells per extractor, the rankings, the rankings that move and the paired EM differences. Intervals are redrawn on independent Philox streams (10,000 resamples each). It re-applies F1 to F8, checks the tie to AMENDMENT-3, all five seals and the input hashes, and plants 28 corruptions, each of which must be caught.

Two rules in the amendment text can be read two ways: whether an exponent may run into following letters (`3E7Z` in a product code), and whether a run of number words may start with `hundred` (`a few hundred`). The validator's first reading says no to the first and yes to the second; where that reading differs from the summary it applies the second reading and accepts the cell only if the summary matches exactly and the EM and SM counts are the same under both readings. The unparsed class split is compared exactly on empty, placeholder, number-in-words and refusal plus non-numeric; the refusal versus non-numeric boundary is rule dependent and must agree on at least 95% of unparsed outputs per split, with every difference listed.

```
environment/.venv/bin/python -B validate/validate_amendment4.py a4-category "$(mktemp -d)/validation.json"
```

The recorded result is `results/amendment-4-validation.json`: 499 of 499 checks passed, 28 of 28 corruptions rejected; the clean rerun `results/amendment-4-rerun-validation.json` gives the same. Both list raw agent output text, so the public release carries `results/amendment-4-validation.public.json` and `results/amendment-4-rerun-validation.public.json` instead (`scripts/public_validation_copies.py`; each output list replaced by its count and a sha256). An earlier full run of this validator (439 of 439 checks, 27 of 28 corruptions) is kept byte for byte in `private/notes/a4-validate/`; its unrejected corruption moved one output between refusal and non-numeric, which the 95% check cannot see by design, so it was replaced and the exact class checks were added.

# tests

`test_trqa_score.py`: 12 tests. Nine cover the scorer in `src/trqa_score.py`: number parsing, 3-decimal exact match, soft-match tolerance with a zero gold value, agreement counts, AUROC against a pairwise count with ties, known Clopper-Pearson values, the fallback rule's counts, and a re-score that flags a stored label mismatch. Three cover `scripts/run_extension.py`: it refuses a broken seal, an existing run and changed inputs.

`test_chance_null.py`: 9 tests for `src/chance_null.py`: magnitude bins, weighted AUROC against rank AUROC, bootstrap weights that follow the sealed draws, the leave-one-out null with unparsed answers, the exact null against shuffles, within-value concordance by hand, random tie breaking at a coverage cut, leave-one-out popularity, and the decision outcomes.

`test_amendment2.py`: 2 tests for `scripts/run_amendment2.py`: a statistic undefined in every resample is written as null instead of crashing, and a decision on an undefined value is inconclusive.

`test_amendment3.py`: 5 tests for `scripts/run_amendment3.py`: AUROC(b), AUROC(s) and parsed-only AUROC against the Mann-Whitney statistic, a stratified AUROC that counts only within-agent pairs, parse-conditioned EM over parsed outputs, a permutation that never keeps a question's own peers, and the Table 5 rounding and truncation flags.

`test_amendment4.py`: 5 tests for `scripts/run_amendment4.py`: the sealed extractor equals the sealed scorer, the three alternative extractors on known strings (last number, scale words, scientific notation, spelled-out numbers), the unparsed-output classes, a cell-based null that equals the sealed null when the cells are the magnitude bins, and the coupled permutation's donor draw (one donor question per question, from the same category, never the question itself).

`test_claims_sources.py`: four post-study checks cover the explicitly mapped agreement/control percentages, an undefined zero-total percentage and the existing ratio operation. The current suite has 37 tests; these additions do not rerun the research.

```
PYTHONPATH=vendor environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
```

The final-pass clean rerun passed 33 of 33 (`results/rerun.json`); the fix-round-2 rerun passed 28 of 28 (`results/rerun.v3.json`); the fix-round-1 rerun passed 23 of 23 (`results/rerun.v2.json`) and the first clean rerun 12 of 12, before the amendment tests existed.

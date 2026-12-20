# src

`trqa_score.py`: the scorer and the statistics used by the sealed run. It loads the released TRQA per-query files, applies TRQA's matching rule (first number in the string, thousands commas removed, 3-decimal rounding; exact match is equality, soft match at x% is absolute error within x% of gold), computes the agreement count k and the control count c, AUROC, the percentile bootstrap and Clopper-Pearson intervals.

Written separately from the authors' scorer (MIT, read for the metric definition, not copied). It is sealed in `results/freeze.json`; editing it breaks `prt check-seal`.

`chance_null.py`: the amendment statistics, sealed with AMENDMENT-1 in `results/freeze-amendment-1.json`. It assigns each target answer to one of 11 magnitude bins and computes the exact within-magnitude chance-collision null and excess AUROC, within-value concordance, answer popularity, accuracy at matched coverage, the Monte Carlo shuffle null, and query and cluster bootstrap weights that reuse the sealed bootstrap draws.

Both files are used by `scripts/` and `tests/`; `validate/` imports neither.

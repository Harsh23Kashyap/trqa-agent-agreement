# scripts

Run each from the package folder with the environment's Python (`environment/.venv/bin/python`).

- `baseline_rescore.py <out.json>`: re-scores the released TRQA-Wiki1 predictions and compares them with the printed Table 5 cells (15 cells, 3 agents).
- `devcheck.py <out.json>`: the discriminating-power check on the Wiki1 development slice, run before the protocol was sealed.
- `run_extension.py <run-name>`: the sealed extension on TRQA-Wiki2. Checks the seal and the input hashes first and refuses to write over an existing run. Writes `results/extension/<run-name>/summary.json` and the per-query file under `private/runs/<run-name>/`, which stays private.
- `rerun_clean.py <fresh-venv-dir> <run-name> <reference-run>`: runs tests, extension, baseline and validator in a fresh environment, compares with the reference run and writes `results/rerun.json` (that 2026-12-09 record is kept byte for byte as `results/rerun.v1.json`).
- `run_amendment.py <split> <run-name>`: the AMENDMENT-1 statistics (chance-collision null, strata, matched coverage, parse rates, cluster bootstrap); `wiki2_test` is the exploratory run.
- `run_amendment2.py <run-name>`: the AMENDMENT-2 confirmatory run on TRQA-Ecommerce, with the sealed decision rules.
- `check_claims.py <out.json>`: re-reads every display value in claims.json and CLAIMS.md from the JSON it cites.
- `rerun_amendments.py run|compare <fresh-venv-dir> <tag>`: the clean rerun of both amendment runs under new names; `compare` runs the amendment validator on the rerun, compares with the first runs and writes `results/rerun.json` (the 2026-12-09 record is kept as `results/rerun.v1.json`).
- `run_amendment3.py <run-name>`: the AMENDMENT-3 sensitivity run (parse-conditioned Table 5, the parse baseline b and s = 3b + k, agent-stratified AUROC, distinct questions behind the positives, question-level permutation p).
- `rerun_amendment3.py run|compare <fresh-venv-dir> <tag>`: the clean rerun of AMENDMENT-3 under a new name; `compare` runs `validate/validate_amendment3.py` on the rerun, compares it with `a3-parse` field by field (exact rule) and writes `results/rerun.json` (the fix-round-1 record is kept byte for byte as `results/rerun.v2.json`).
- `run_amendment4.py <run-name>`: the AMENDMENT-4 post hoc sensitivity run: the Ecommerce category spread, the k-by-correctness table, question and category-cluster bootstraps of the excess (both nulls), leave one category out, four permutation schemes, the unparsed-output classes and the 75 Table 5 cells re-scored under four answer extractors with rankings and paired EM gaps. About 80 s on the laptop.
- `rerun_amendment4.py run|compare <fresh-venv-dir> <tag>`: the clean rerun of AMENDMENT-4 under a new name; `compare` runs `validate/validate_amendment4.py` on the rerun, compares it with `a4-category` field by field and writes `results/rerun.json` (the fix-round-2 record is kept byte for byte as `results/rerun.v3.json`).
- `public_validation_copies.py [--check]`: writes `results/amendment-4-validation.public.json` and `results/amendment-4-rerun-validation.public.json`, the public copies of the two AMENDMENT-4 validation records, with each list of raw output text replaced by its length, its number of distinct entries and a sha256, and the opaque query identifier in a planted-corruption name withheld. It asserts that every other field is unchanged. `--check` rebuilds them in memory and exits 1 if a file is missing or differs.

All of them read the released outputs from `private/data/trqa_results/`; `environment/README.md` says how to fetch and check them.

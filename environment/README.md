# Environment

Everything in this study runs on CPU from the TRQA authors' released outputs. No GPU, model, index or network access is needed once the data is in place.

## Fresh machine

1. Install uv (0.11 or later) and a CPython between 3.12 and 3.14.
2. Create the environment from the lockfile:

   ```
   cd environment
   uv sync --frozen
   ```

3. Download the released outputs (188.8 MB) at the pinned revision and check the hash:

   ```
   curl -L -o experiment_results.zip \
     https://huggingface.co/datasets/mahtaa/trqa_experiments/resolve/a95f566b9247e92317182f761b3b8dc67852cf7b/experiment_results/experiment_results.zip
   shasum -a 256 experiment_results.zip
   # expect 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77
   ```

4. Extract the Wiki1 and Wiki2 generation runs into `private/data/trqa_results/` and check them against `inputs.sha256`:

   ```
   mkdir -p ../private/data/trqa_results && cd ../private/data/trqa_results
   unzip -q /path/to/experiment_results.zip 'wiki1_test/generation_*' 'wiki2_test/generation_*' -x '*evaluation_results.txt'
   shasum -a 256 -c ../../../environment/inputs.sha256
   ```

   For the AMENDMENT-2 run, extract the TRQA-Ecommerce per-query files from the same archive (13 files; AMENDMENT-2 reads 5) and check the 5 against `inputs-ecommerce.sha256`:

   ```
   unzip -q /path/to/experiment_results.zip 'ecommerce_test/generation_*/evaluation_results_per_query_metrics.jsonl'
   shasum -a 256 -c ../../../environment/inputs-ecommerce.sha256
   ```

5. Run the tests and the development-slice baseline:

   ```
   environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
   environment/.venv/bin/python scripts/baseline_rescore.py results/baseline/<new-name>.json
   ```

The sealed extension is `scripts/run_extension.py <run-name>`; it checks `results/freeze.json` first and will not write over an existing run.

## Files

- `pyproject.toml`, `uv.lock`: pinned Python dependencies (numpy 2.3.5, scipy 1.16.3, pytest 8.4.2).
- `inputs.sha256`: sha256 of the 10 per-query files the scripts read.
- `inputs-ecommerce.sha256`: sha256 of the 5 TRQA-Ecommerce per-query files AMENDMENT-2 reads.
- `amendment-2-decisions.json`: the AMENDMENT-2 decision rules, sealed in `results/freeze-amendment-2.json`.

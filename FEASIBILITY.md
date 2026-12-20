# Feasibility

Checked 2026-12-09 on an Apple M4 Pro laptop (14 cores, 48 GB unified memory), macOS, no CUDA.

## Decision: switch from R2C to the TRQA backup

The orchestrator note allows the backup "if the R2C port cannot run inside the budget". Three measurements say it cannot:

| Constraint | Needed for the R2C port | Available | Source |
|---|---|---|---|
| Shared cache (18 GB cap) | 12.1 GB: BM25 index 2.30 GB, wiki-18 corpus 5.12 GB gzip, Search-R1 7B Q4_K_M GGUF 4.68 GB | 7.0 GB (cache at 11 GB at 01:12) | Hugging Face file listings; `du -sh cache` |
| Download time | 12.1 GB | 4.6 MB/s with 8 parallel streams (160 MB in 36 s); 1.7 MB/s on one stream (100 MB in 60.9 s) | `curl` range requests on 2026-12-09 |
| Inference | about 4 minutes per query (most-likely path, 5 R2C continuations with an action call each, 5 SelfC paths, 10 equivalence calls, about 8,000 generated tokens at about 40 tokens/s, plus about 30 re-rankings of 1,000 passages) | 4 hours for the whole package; 100 queries in two retrieval conditions would take about 13 hours | estimate, not measured: the pilot was not run because the downloads could not fit |

The inference row is an estimate from token counts and is labelled as such. The disk and bandwidth rows are measured and are enough on their own.

A cheaper R2C variant using the already-cached Qwen2.5-7B-Instruct as a prompted agent (SelfAsk, ReAct or Search-o1 in Table 1) would avoid the 4.68 GB model but not the 7.4 GB of retrieval data, and its R2C minus SelfC gaps on PopQA are 5.75, 4.02 and 5.83 AUROC points. At 150 queries with about 40% positives the standard error of a paired AUROC difference is roughly 3 points (Hanley-McNeil approximation with a correlation of 0.5 between methods, not measured), so those gaps sit under two standard errors. It fails the discriminating-power requirement and was not pursued.

## Backup: what runs here

- Inputs: the authors' released per-query outputs; no model runs, no retrieval, no GPU. Total compute for the baseline: 160 s wall time, most of it first-run import compilation; the dev smoke test of the sealed analysis: 3.75 s with 1,000 resamples per seed on 169 queries.
- Estimated sealed run: 1,258 queries, 10,000 bootstrap resamples, 5 seeds, about 2 minutes. It still goes through `python3 -m prt heavy`.
- Disk: 189 MB zip in the shared cache, 28 MB of extracted Wiki1 and Wiki2 generation outputs in `private/data/trqa_results/`.

## Tool versions

- uv 0.11.31 (Homebrew); CPython 3.13.14 chosen by uv for `requires-python >=3.12,<3.15`.
- numpy 2.3.5, scipy 1.16.3, pytest 8.4.2 (plus their dependencies pinned in `environment/uv.lock`).
- System `python3` 3.14.6 runs only the toolkit (`prt`).

## Install commands actually used

```
cd environment
uv lock
uv sync --frozen
```

## Pinned inputs

| Input | Revision | sha256 |
|---|---|---|
| `mahtaa/trqa_experiments` `experiment_results/experiment_results.zip` (188,804,244 bytes, no licence on the card) | a95f566b9247e92317182f761b3b8dc67852cf7b | 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77 |
| Extracted per-query files, 5 runs times 2 splits | from the zip above | `environment/inputs.sha256` |
| `mahtaa/trqa` queries and qrels (CC BY-SA 4.0), downloaded to the shared cache, not used by any script | 71e8c916222958c964c74321f31de978af76f4e2 | not used |
| TRQA code, https://github.com/mahta-r/total-recall-qa (MIT licence), read for the metric definition only | efd4e8ab219afa03fefde62abcdb0964ea286ef9 | not copied |
| TRQA paper, arXiv:2603.18516v2 source bundle | v2 | 278df808d94d5aedc88cd0308446a0337591a61179e0dab40a1e71210d2fae24 |

## Preflight results

- `uv sync --frozen`: installed; `import numpy, scipy, pytest` prints 3.13.14 2.3.5 1.16.3 8.4.2.
- Unit tests: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests`: 11 passed in 2.99 s.
- Baseline re-score on Wiki1: exit 0, 15 of 15 cells exact (BASELINE_FIDELITY.md).
- Free disk at 01:37: 26 GiB, above the 10 GB floor.

## Handling rules for the data

- The released outputs carry no licence, so they stay in `private/` and the shared cache. Public files hold only aggregate counts and statistics computed from them.
- The TRQA paper asks readers not to reveal benchmark examples in plain text online. No public file quotes a question or an answer. Query ids encode Wikidata entity and property ids; three public Wiki2 validation records still list them, as DATA_AND_LICENSES.md says. Per-query outputs of the sealed run go to `private/runs/`.

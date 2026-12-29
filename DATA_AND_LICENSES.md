# Data and licences

Checked 2026-12-09; Ecommerce rows added 2026-12-11; AMENDMENT-3 rows added 2026-12-11 (fix round 2); AMENDMENT-4 records added 2026-12-12 (final pass). Our code (`src/`, `scripts/`, `tests/`, `validate/`, `website/` except the files named in `THIRD_PARTY_NOTICES.md`) is under the MIT License in `LICENSE`.

## Used by the study

| Source | Revision | Licence | Used for | In this repository |
|---|---|---|---|---|
| TRQA released outputs, Hugging Face `mahtaa/trqa_experiments`, `experiment_results/experiment_results.zip` (188,804,244 bytes, sha256 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77) | a95f566b9247e92317182f761b3b8dc67852cf7b | none named on the dataset card | every number in the study (Wiki1 and Wiki2 generation runs of 5 systems; TRQA-Ecommerce runs of the same 5 systems for AMENDMENT-2) | no; only aggregate counts. `environment/inputs.sha256` lists the 10 Wiki per-query files the scripts read, `environment/inputs-ecommerce.sha256` the 5 Ecommerce ones, and `environment/README.md` how to fetch them |
| TRQA paper, arXiv:2603.18516v2 | v2 | CC BY 4.0 (arXiv) | metric definition, Table 3 (share of count questions), Table 5 cells | `environment/table5-printed.json` holds the 75 printed Table 5 numbers, copied from the arXiv source (`sections/data_analysis.tex`) with attribution, for the AMENDMENT-3 rounding and truncation check and the AMENDMENT-4 extractor audit; no other text |
| TRQA code, https://github.com/mahta-r/total-recall-qa | efd4e8ab219afa03fefde62abcdb0964ea286ef9 | MIT (LICENSE read) | read for the exact-match and soft-match rules and the record format | no; `src/trqa_score.py` is a separate implementation |
| R2C paper, arXiv:2510.11483v3 | v3 | CC BY 4.0 (arXiv) | the agreement-as-confidence idea (Eq. 1) and the unrun Table 1 target | no; cited only |

## Downloaded but not used by any script

- TRQA queries and qrels, Hugging Face `mahtaa/trqa`, revision 71e8c916222958c964c74321f31de978af76f4e2, CC BY-SA 4.0 on the card.

## Read but not redistributed

- R2C code, https://github.com/HeydarSoudani/R2C at f8bca17fe53a40f9d0998486c99152bc6bc4a6bb: no LICENSE file (the README shows a CC BY 4.0 badge). Read only; nothing from it is in this repository.

## Benchmark examples

The TRQA paper asks readers not to reveal benchmark examples in plain text online. No file here quotes a question or an answer, and per-query outputs of our runs, including both amendment runs, are kept out of the public files. The amendment validation records (`results/amendment-validation.json`, `results/amendment-rerun-validation.json`, `results/amendment-3-validation.json`, `results/amendment-3-rerun-validation.json`) and the AMENDMENT-3 summaries hold no query id or answer text. The AMENDMENT-4 summary holds no query id and no gold answer and gives the Ecommerce category codes only as counts. Its validation records (`results/amendment-4-validation.json`, `results/amendment-4-rerun-validation.json`) hold no gold answer, but each names one opaque Ecommerce query id and two category codes in the name of a planted corruption, and both list the raw text of the 169 agent outputs classed as numbers in words (91 on Wiki2, 78 on Ecommerce), without ids; five of those outputs are sentences of 41 to 294 characters, and at least one Wiki2 output names the entities its question asks about. The sealed AMENDMENT-4.md quotes one example query id. Audit decision (12 Dec 2026): the released outputs carry no licence and this repository publishes only derived statistics from them, so the two validation records left the public release; they are result records, so they are not edited. `deployment/PUBLIC_ALLOWLIST.txt` now lists `results/` files by name and leaves both out, and the public files are `results/amendment-4-validation.public.json` and `results/amendment-4-rerun-validation.public.json`, written by `scripts/public_validation_copies.py`: every field is copied unchanged except that each output list is replaced by its length (91 on Wiki2, 78 on Ecommerce), its number of distinct entries (34 and 16) and the sha256 of its canonical JSON, and each copy names the sha256 of the full record it came from. The public copies also replace the opaque query identifier in one planted-corruption name with `[query identifier withheld]`; the test result and category code stay unchanged. The regeneration helper applies both redactions. The claims cite the public copies, whose pointers resolve to the same values. The full records stay in the private handoff. One exception, found in the audit on 9 Dec 2026: check 24 of the three validation records (`results/main-validation.json`, `results/main-independent-validation.json`, `results/rerun2-validation.json`) lists the cohort's opaque query ids, with no question or answer text. Since then the validator (`validate/validate_extension.py`, check "per-query qids in sorted cohort order") still compares the full id lists but stores only their count and a sha256 of each list; a rerun on 9 Dec into a new, unpublished file passed 120 of 120 checks, rejected 21 of 21 corruptions and holds no query id. The three records above stay as written, because a validation record is never edited or rerun into the same file.

## Site assets

Fonts (SIL Open Font License 1.1), icons (ISC) and the pinned-section script (MIT) are listed with their sources in `THIRD_PARTY_NOTICES.md`.

## Publication-copy privacy note

The historical account above describes the private evidence files. This release replaces the identifiers in three old Wiki2 validation details with cohort counts and hashes. It also withholds the example query/document identifiers in AMENDMENT-4 and two corruption-test names. PUBLICATION_REDACTIONS.json lists the six copies and their original and published hashes. The original records remain unchanged in the private package. Numeric findings and validation outcomes were not rewritten. Original protocol seals are historical records; this publication does not claim that privacy-modified copies pass those original seals.

# Agent agreement as a fallback signal on Total Recall QA

[Open the website](https://harsh-retrieval-agent-agreement.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/trqa-agent-agreement)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

An independent study of the released agent runs of "Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents" (TRQA; Rafiee, Soudani, Abbasiantaeb, Aliannejadi, Hasibi, Zamani; SIGIR 2026; arXiv:2603.18516v2). The scoring idea comes from "Uncertainty Quantification for Retrieval-Augmented Reasoning" (R2C; Soudani, Zamani, Hasibi; SIGIR 2026; arXiv:2510.11483v3): count how many other runs reach the same final answer and treat that count as confidence. TRQA is a benchmark of numeric questions that need every relevant entity to be retrieved; it measures accuracy and retrieval recall and does not propose a confidence score.

## Question

When three agents built on the same model answer the same TRQA question, does their agreement tell when an answer is right, without the gold answer, by more than chance collisions of popular numbers would? And does a fixed rule built on it ("answer only if at least one other agent agrees, else fall back") pick out better answers?

## Finding

Reproduction (`released-output replay`): re-scoring the released Wiki1 predictions reproduces 15 of 15 Table 5 cells for the three agents to 2 decimals, including Search-o1 EM 11.24 (19 of 169). Re-scoring every record of the five released runs on Wiki1, Wiki2 and Ecommerce gives 0 mismatches with the stored exact-match and soft-match labels.

TRQA Table 5, read as a decomposition (sensitivity analyses `AMENDMENT-3.md` and `AMENDMENT-4.md`, each locally hash-sealed before its run; post hoc, on data already read). EM over all questions equals the share of outputs that hold a number times EM among those outputs.

- The common set: on the 529 TRQA-Wiki2 questions where all three agents output a number, ReAct, Search-o1 and Search-R1 are right on 41, 42 and 41. Their shares of outputs holding a number are 58.8%, 81.1% and 82.1% of 1,258. Over all 1,258 questions, ReAct minus Search-o1 in exact match is minus 0.008 (95% interval minus 0.021 to 0.006), so the printed comparison is itself unresolved.
- Among each agent's parsed outputs, Wiki2 exact match is 9.05% for ReAct (67 of 740) and 7.55% for Search-o1 (77 of 1,020), the reverse of their order over all questions; the paired difference, 0.015 (minus 0.005 to 0.035), includes 0, so this is a point reversal only. Because the parsed sets differ by agent, this column describes the decomposition and is not an alternative ranking.
- On TRQA-Ecommerce, ReAct trails Search-R1 by 0.017 (0.007 to 0.027) over all 900 questions, the one agent gap there that a paired interval resolves; among parsed outputs the gap is 0.005 (minus 0.013 to 0.022), and on the 208 questions all three agents parse they are right on 8, 8 and 14.
- Outputs with no number: on Wiki2, ReAct leaves 518, of which 300 are refusals (314 under a second keyword list); Search-o1 leaves 238, 170 of them refusals; Search-R1 leaves 225, of which 115 are empty and 76 are numbers written in words. The two non-agentic runs mostly return nothing.
- Answer extractors: the first-number rule reproduces 61 of the 75 printed Table 5 cells under two-decimal rounding, against 28 for the last number, 52 for a scale-aware first number and 42 for the scale-aware reading with spelled-out numbers, which supports first-number extraction as the authors' rule. Reading spelled-out numbers moves Search-R1's Wiki2 exact-match count from 61 to 70, past ReAct (68 under that reading). Across the three alternative extractors, 8 rankings change on the three splits: 3 only make or break a tie and 5 change the order. No paired Wiki2 agent gap changes from unresolved to resolved under any extractor.
- Of the 75 printed cells, 61 equal our value rounded to two decimals and 54 equal it truncated; every cell equals at least one of the two, and neither rule fits all of them.

Agreement, a qualified secondary result (confirmatory test `AMENDMENT-2.md`, locally hash-sealed before any TRQA-Ecommerce record was parsed; category checks post hoc in `AMENDMENT-4.md`):

- On the 900 TRQA-Ecommerce test questions, with the three agents pooled as targets (2,700 answers, 45 correct, from 34 distinct questions), the AUROC of the agreement count k (how many of the other two agents give the same exact answer) exceeds its within-magnitude chance-collision null (peer answers taken from another question in the same magnitude bin) by 0.185. The 95% question bootstrap interval, 0.066 to 0.281, treats the 900 questions as independent; resampling the 63 product categories instead gives 0.082 to 0.269. Leaving out one category at a time keeps the excess between 0.160 and 0.195 over all 63 removals.
- The signal rests on few questions: only 19 of the 45 correct answers have a peer giving the same answer (pooled units by k: k = 0, 26 correct and 2,332 wrong; k = 1, 10 and 266; k = 2, 9 and 57), and those 19 come from 8 distinct questions in 8 categories.
- Beside it: parse status alone (does the target's output hold a parseable number) has pooled AUROC 0.705 (0.696 to 0.715), above the agreement count's 0.658, because every correct answer is parsed. Adding agreement to parse status raises the AUROC by 0.071 (minus 0.001 to 0.129) under the question bootstrap, inconclusive; under the category bootstrap the interval is 0.010 to 0.122, read as a boundary result, not a gain, because a percentile cluster bootstrap with correct answers in only 25 of 63 categories may under-cover. Within a single answer value the concordance is 0.503 (0.437 to 0.604), inconclusive.
- Permutations: under four schemes (AMENDMENT-3's within-bin cycle, which does not keep a question's three answers together; two within category and bin; and one that gives all three target agents of a question the same donor question from its category), none of 10,000 permutations reaches the observed 0.658, a Monte Carlo one-sided p of 0.0001 for each scheme only. A stricter null drawn within category and bin sits at 0.500, and the excess over it is 0.158 (0.059 to 0.246 by category, 0.031 to 0.261 by question).
- Control, beside it: agreement with two runs of the same model without the agent loop (Qwen2.5-7B closed-book, and with one E5 retrieval step). On Ecommerce, AUROC(k) minus AUROC(c) is 0.138 (minus 0.015 to 0.258), inconclusive. The chance-corrected contrast, 0.146 (minus 0.005 to 0.265) under bootstrap seed 1, has its lower bound at 0 within the bootstrap's own resampling noise, so it is not counted as supported.
- Search-o1 alone is right on 14 of 900 Ecommerce questions, below the declared floor of 30, so its own excess, 0.179 (0.032 to 0.328), is inconclusive by the floor. Each agent ran once, so bootstrap seeds measure only Monte Carlo error.

The earlier sealed study on TRQA-Wiki2 (`PROTOCOL.md`; 1,258 questions, Search-o1 right on 77):

- AUROC of k 0.693 (95% interval 0.633 to 0.753); control 0.615 (0.564 to 0.670); paired difference 0.078 (0.013 to 0.144). Restricted to the 1,020 questions where Search-o1's output holds a parseable number, the difference is 0.062 (minus 0.005 to 0.130), which includes 0.
- At the control's own operating points the control's point accuracy is higher: at the coverage of c at least 1 (125 of 1,258 questions), 18.6% for k against 19.2% for c, a difference of minus 0.006 (minus 0.067 to 0.063).
- Small-integer predictions (767 of 1,258, 40 correct): AUROC of k 0.555 (0.475 to 0.637), against 0.805 (0.726 to 0.878) on the other 253 parsed predictions (post hoc intervals).
- The fallback rule, fixed on the Wiki1 development slice, answers 322 of 1,258 questions (25.6%) at 14.3% accuracy (Clopper-Pearson 10.7% to 18.6%), against 6.1% (4.9% to 7.6%) when every question is answered; accuracy among answered minus abstained questions is 0.110 (0.071 to 0.151). Even with the rule, 276 of the 322 answered questions are wrong, and no fallback system was run.

Full results, failures and limits are in `FINDINGS.md`; every number is a claim in `claims.json` with its evidence.

## What was reproduced, extended and built

- Reproduced (`released-output replay`): the 15 Wiki1 cells above. On Wiki2 the EM counts of 67, 77 and 61 of 1,258 match the stored per-record labels, and 10 of 15 printed Table 5 cells match to 2 decimals; the other 5 are printed 0.01 below our rounded value and equal it truncated; why the printed rows mix the two rules is not known.
- Extended (`clean rerun`): the agreement score, its same-model control, the fallback rule and a split-half check on Wiki2 under a locally hash-sealed protocol (`PROTOCOL.md`, `results/freeze.json`); then a chance-collision null, prediction strata, parse counts, matched coverage and a cluster bootstrap, exploratory on Wiki2 (`AMENDMENT-1.md`) and confirmatory on Ecommerce (`AMENDMENT-2.md`); then a parse-status baseline, agent-stratified AUROC, a question-level permutation and the parse-conditioned re-read of Table 5 (`AMENDMENT-3.md`); then the category-aware Ecommerce check and the answer-extractor audit of all 75 Table 5 cells (`AMENDMENT-4.md`). Each amendment was locally hash-sealed before its run.
- Built (`locally QA checked`): a static site in `website/` that leads with the reproduction and the Table 5 decomposition, then shows the unscored outputs by kind, the four extractors, where the Ecommerce signal sits, the category check and the permutation nulls; it lets a reader move the fallback threshold and switch to the control count on Wiki2, and exports the chosen rule as a JSON record that `website/tools/check_export.py` checks against the data file and the sealed summary.
- Not run (`unrun`): the R2C reproduction (Table 1, Search-R1 on PopQA, R2C AUROC 84.92 against SelfC 71.63), which needs about 12.1 GB of downloads; fresh runs of the agents, so seed variance is not measured; groupings finer than the product category.

## Install

Python side (CPU only, no model or network once the data is present):

```
cd environment
uv sync --frozen
cd ..
```

The released outputs are not redistributed here (their card names no licence). `environment/README.md` gives the download URL, revision, sha256 and the extraction command into `private/data/trqa_results/`, checked by `environment/inputs.sha256`.

## Run

```
environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests
environment/.venv/bin/python scripts/baseline_rescore.py results/baseline/<new-name>.json
environment/.venv/bin/python scripts/run_extension.py <new-run-name>
environment/.venv/bin/python validate/validate_extension.py <run-name> <output.json>
environment/.venv/bin/python scripts/run_amendment.py wiki2_test <new-run-name>
environment/.venv/bin/python scripts/run_amendment2.py <new-run-name>
environment/.venv/bin/python validate/validate_amendment.py <wiki2-run> <ecommerce-run> <output.json>
environment/.venv/bin/python scripts/run_amendment3.py <new-run-name>
environment/.venv/bin/python validate/validate_amendment3.py <a3-run> <output.json>
environment/.venv/bin/python scripts/run_amendment4.py <new-run-name>
environment/.venv/bin/python validate/validate_amendment4.py <a4-run> <output.json>
environment/.venv/bin/python scripts/check_claims.py <new-output.json>
```

Every runner checks its seal and the input hashes first and refuses to overwrite an existing run. The Ecommerce outputs are extracted from the same released archive and checked by `environment/inputs-ecommerce.sha256`. `scripts/rerun_clean.py` (first study), `scripts/rerun_amendments.py` (AMENDMENT-1 and AMENDMENT-2), `scripts/rerun_amendment3.py` and `scripts/rerun_amendment4.py` repeat the runs in a separately built fresh environment (`UV_PROJECT_ENVIRONMENT=<fresh-venv-dir> uv sync --frozen --no-cache` inside `environment/`) and compare the outputs. The recorded results are `results/rerun.v1.json` (27 of 27 items exact), `results/rerun.v2.json` (both earlier amendment runs, 33 of 33 exact), `results/rerun.v3.json` (AMENDMENT-3, 13 of 13 exact) and `results/rerun.json` (AMENDMENT-4, 16 of 16 exact); none is overwritten.

## Site

```
cd website
npm ci
npm run build      # writes website/dist/
npm run check      # every number on the page against claims.json and results/
npm run preview    # serves dist/ on 127.0.0.1
```

`SITE_BASE` sets the base path (default `/`) and `SITE_URL` the absolute address used for the og:image and canonical link. The page carries `noindex`.

## Evidence labels

`released-output replay` (re-scoring released predictions), `actual local execution` (run here once), `clean rerun` (rerun in a fresh environment with identical outputs), `separately implemented local validation` (`validate/`, no import of the run's code: 120 of 120 checks and 21 of 21 planted corruptions rejected on the first study; 109 of 109 checks and 56 of 56 on the first two amendment runs; 627 of 627 checks and 27 of 27 on AMENDMENT-3; 499 of 499 checks and 28 of 28 on AMENDMENT-4), `locally QA checked` (site), `unrun`.

## Limits

- One released run per agent; agreement may partly reflect shared sampling luck, and seed variance cannot be measured from the release.
- All five runs use Qwen2.5-7B, and the agents share the E5 retriever over the same corpus.
- The control is a descriptive contrast, not an isolation of the agent loop: the control runs also differ in retrieval depth, prompting, parse rate and answer distribution.
- Ecommerce has 45 correct answers pooled, from 34 distinct questions, and 14 for Search-o1; within-value concordance there is 0.503 (0.437 to 0.604), inconclusive.
- The confirmatory Ecommerce interval assumes the 900 questions are independent. The category-cluster bootstrap and leave-one-category-out check are post hoc; groupings finer than the category code (products, question templates) are unrun because the query files are not in the extracted release.
- The chance-collision null is the within-magnitude shuffle defined in `AMENDMENT-1.md`; it does not hold the answer value fixed, and it does not keep each peer's parse status or question difficulty.
- The refusal versus non-numeric split of the outputs with no number depends on the keyword list (for example 300 or 314 refusals for ReAct on Wiki2); the empty and number-in-words counts do not.
- Superseded sentences in the sealed files are mapped to their replacements in `ERRATA.md`.
- Exact-match agreement only; agreement within a tolerance was not tested.
- Seals are local hashes; there is no external timestamp.
- No per-question value, query id or benchmark example appears in this repository, as the TRQA paper asks; only aggregate counts do.

## Licences and credits

Our code is under the MIT License (`LICENSE`). Data sources and their licences are in `DATA_AND_LICENSES.md`; software, fonts and icons that ship with the site are in `THIRD_PARTY_NOTICES.md`. TRQA's scorer (MIT) was read for the metric definition and reimplemented in `src/trqa_score.py`, not copied.

An independent study of "Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents"; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Source-release scope

This repository contains publication copies of the code and saved aggregate evidence. Read SOURCE_RELEASE_NOTES.md and PUBLICATION_REDACTIONS.json before checking historical seals: six copies with benchmark identifiers were changed for publication, and the private originals were preserved. The website projection can be rebuilt from these summaries without raw benchmark examples. This does not rerun the agents or validate private inputs that are absent from this release.


## Current display-value tracing

The claim checker now maps all 490 data-derived display values to explicit JSON pointers or named arithmetic, with 66 separately identified structural values. No value relies on the numeric search fallback. These checks trace the saved evidence, not the truth of each scientific interpretation. The validator bootstrap-gap description says "within about 0.0025": the saved maximum is 0.0025417597732899193, which rounds to 0.0025. The original result files are unchanged.


Deployment must include the generated source downloads after the Vite build. See `website/DEPLOYMENT.md` for the packaging command and verification scope.

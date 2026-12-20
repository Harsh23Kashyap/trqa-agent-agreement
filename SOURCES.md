# Sources

All accessed 2026-12-09.

## Paper

- Heydar Soudani, Hamed Zamani, Faegheh Hasibi. "Uncertainty Quantification for Retrieval-Augmented Reasoning." SIGIR 2026. DOI 10.1145/3805712.3809717. arXiv:2510.11483 v3, https://arxiv.org/abs/2510.11483v3. License CC BY 4.0. PDF sha256 a30d13c9235196cfb5a8ae1c5fae848d58122082d8cfbd392cf3bb78c5d24e4f; LaTeX source bundle sha256 a23c72fa1af6feb9de170522eff47a324a36b27707a25dcb9a6abee0fd78d82e. Used for: method, evaluation protocol, reported numbers (Tables 1 to 5, Figures 1 to 13).

## Code

- R2C repository, https://github.com/HeydarSoudani/R2C, commit f8bca17fe53a40f9d0998486c99152bc6bc4a6bb (14 Jul 2026). No LICENSE file; the README shows a CC BY 4.0 badge. Used for: reading the R2C, SelfC and ReaC implementations, the Search-R1 agent loop, retrieval settings and the answer-equivalence prompt. Not copied into public files.
- Search-R1 repository, https://github.com/PeterGriffinJin/Search-R1, Apache License 2.0 (LICENSE read). Used for: provenance of the Search-R1 checkpoint and the wiki-18 corpus and index.

## Models

- PeterJinGo/SearchR1-nq_hotpotqa_train-qwen2.5-7b-em-ppo, Hugging Face revision 713cbe32f48a45a855da9cd09a0d980c2e3166e6, 30.48 GB safetensors, no license on the card. The RAR system in the target Table 1 cell.
- mradermacher/SearchR1-nq_hotpotqa_train-qwen2.5-7b-em-ppo-GGUF, revision c8f427ee1e9555dcc72774c301ae143b7bf1f7d6, Q4_K_M file 4,683,073,856 bytes, no license on the card. Candidate 4-bit build for local inference.
- Qwen/Qwen2.5-7B-Instruct, revision a09a35458c702b33eeacc393d103063234e8bc28, Apache 2.0. Secondary model for perturbation actions and answer equivalence.
- cross-encoder/ms-marco-MiniLM-L6-v2, revision 233902d25c440f23af6f7d6e94d2946bac0bee0a, Apache 2.0. Second-stage re-ranker.

## Data

- RUC-NLPIR/FlashRAG_datasets, revision bcafb8dd07d453be3cbeeeb3f78be1841bddf92c, CC BY-SA 4.0 on the card; popqa/test.jsonl 8,526,089 bytes. The test split the paper samples from.
- PopQA, Mallen et al. 2023, https://github.com/AlexTMallen/adaptive-retrieval, MIT License (LICENSE read); Hugging Face akariasai/PopQA (no license on the card). Original source of the questions.
- PeterJinGo/wiki-18-corpus, revision 69c1c00ffe7c5554c68d8548355cb22e46aabc51, wiki-18.jsonl.gz 5,123,307,260 bytes, no license on the card. Retrieval corpus.
- PeterJinGo/wiki-18-bm25-index, revision 2c7554f25f425038c4bcb155735a0f831851fd78, 2.30 GB Lucene index, no license on the card. First-stage BM25.

## Backup paper

- Mahta Rafiee, Heydar Soudani, Zahra Abbasiantaeb, Mohammad Aliannejadi, Faegheh Hasibi, Hamed Zamani. "Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents." SIGIR 2026. arXiv:2603.18516 v2. Released results: Hugging Face mahtaa/trqa_experiments, revision a95f566b9247e92317182f761b3b8dc67852cf7b, experiment_results/experiment_results.zip 188,804,244 bytes, no license on the card. Used for: backup selection, then (after the switch recorded in FEASIBILITY.md) the reproduction target (Table 5, TRQA-Wiki1) and the held-out split for the extension (TRQA-Wiki2 test). arXiv source bundle sha256 278df808d94d5aedc88cd0308446a0337591a61179e0dab40a1e71210d2fae24; PDF sha256 1e6baa1e05f1c8e14381dd79a3eb1d877e006024dbb98e2a3a5188eccb445440. Released zip sha256 849960ec509283c7046aed9328a0ce2e4404adef6ed13063084cdd0833216a77; kept in private/ and the shared cache because it has no licence.
- TRQA code, https://github.com/mahta-r/total-recall-qa, commit efd4e8ab219afa03fefde62abcdb0964ea286ef9 (13 Oct 2026), MIT License (LICENSE read). Used for: the exact-match and soft-match definitions (`c5_task_evaluation/metrics/generation_eval_metrics.py`) and the result record format (`c5_task_evaluation/run_evalution.py`). Not copied; `src/trqa_score.py` is a separate implementation.
- TRQA data, Hugging Face mahtaa/trqa, revision 71e8c916222958c964c74321f31de978af76f4e2, CC BY-SA 4.0 on the card. Wiki1 and Wiki2 query and qrel files downloaded to the shared cache; not read by any script.

## Related work found in the novelty check (IDEAS.md)

- arXiv:2311.01740 (SAC3), arXiv:2502.15845 (Verify when Uncertain), arXiv:2609.00935 (DualStake), arXiv:2608.29685 (Last Step Matters), arXiv:2601.15703 (Agentic Uncertainty Quantification). Abstracts read through the arXiv API on 2026-12-09.

## Other candidates screened (SELECTION.md)

- Search-R1, arXiv:2503.09516 v5.
- eRAG, arXiv:2404.13781 v1; code https://github.com/alirezasalemi7/eRAG, MIT License (LICENSE read).
- Critic-R, arXiv:2606.00590 v1.
- Scaling Laws for Embedding Dimension in Information Retrieval, arXiv:2602.05062 v1.
- Benchmarking Information Retrieval Models on Complex Retrieval Tasks, arXiv:2509.07253 v1; code link https://github.com/jfkback/crumb (license not checked).

## Official pages

- https://groups.cs.umass.edu/zamani/ and https://groups.cs.umass.edu/zamani/publications/: author's publication list, used to confirm authorship.

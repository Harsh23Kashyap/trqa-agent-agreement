# Paper selection: Hamed Zamani (UMass Amherst)

Checked 2026-12-09. Authorship was checked against the arXiv author list, the first page of each PDF (affiliations) and the publications page at https://groups.cs.umass.edu/zamani/publications/. Licenses were read from LICENSE files fetched through raw.githubusercontent.com and from Hugging Face dataset and model cards.

Feasibility gate for this laptop: Apple M4 Pro, CPU and MPS only, no CUDA, free tools, no Docker, shared cache with about 9.7 GB of headroom under its 18 GB cap, and a scale at which the paper's effect should still be visible.

Substance scores: scientific value 30, centrality to the professor's work 25, headroom for a new result 20, scale invariance 15, application and fit 10.

## Candidate 1: Uncertainty Quantification for Retrieval-Augmented Reasoning (R2C)

- Venue and year: SIGIR 2026, DOI 10.1145/3805712.3809717; arXiv:2510.11483 v3 (27 May 2026).
- Authors: Heydar Soudani (Radboud University), Hamed Zamani (University of Massachusetts Amherst), Faegheh Hasibi (Radboud University). Zamani is second of three authors.
- Open access: https://arxiv.org/abs/2510.11483, paper licensed CC BY 4.0 (ACM footer and arXiv metadata).
- Code: https://github.com/HeydarSoudani/R2C at commit f8bca17fe53a40f9d0998486c99152bc6bc4a6bb. No LICENSE file (raw.githubusercontent.com returns 404 for LICENSE); the README shows a "License: CC BY 4.0" badge only. Treated as unlicensed code: kept in private/, mechanism reimplemented for any public file.
- Data: PopQA test split through RUC-NLPIR/FlashRAG_datasets (card license cc-by-sa-4.0; original PopQA repository AlexTMallen/adaptive-retrieval is MIT). Retrieval corpus PeterJinGo/wiki-18-corpus (5.12 GB, no license on the card) with the BM25 Lucene index PeterJinGo/wiki-18-bm25-index (2.30 GB, no license on the card). Re-ranker cross-encoder/ms-marco-MiniLM-L6-v2 (Apache 2.0). Search-R1 7B checkpoint PeterJinGo/SearchR1-nq_hotpotqa_train-qwen2.5-7b-em-ppo (30.48 GB fp32, no license on the card) with a community 4-bit GGUF build (mradermacher, Q4_K_M 4.68 GB). Qwen2.5-7B-Instruct (Apache 2.0).
- Released outputs: none. The paper says "We will release our sampled queries"; no sample file is in the repository.
- Gate: authorship pass; access pass; artifact conditional (code readable, no license, CUDA and transformers based, needs a port to a local runtime); data pass with caveats (corpus and checkpoint carry no license statement); compute conditional (the paper reports about 1500 A100 GPU hours for all experiments; one Table 1 cell at reduced scale is the target); scale conditional (the paper uses 500 queries and 10 samples; at 100 to 150 queries the reported 13.29 point AUROC gap between R2C and SelfC on Search-R1 PopQA is large enough to be checked, but the interval will be wide).
- Scores: value 25, centrality 25, headroom 17, scale invariance 9, fit 10. Total 86.
- Note: the primary experiment does not run in under an hour on a CPU; it needs repeated 7B generation with retrieval in the loop. It is kept because it is the paper this study is about (see the end of this file).

## Candidate 2: Total Recall QA: A Verifiable Evaluation Suite for Deep Research Agents

- Venue and year: SIGIR 2026; arXiv:2603.18516 v2 (11 Sep 2026).
- Authors: Mahta Rafiee (UMass Amherst), Heydar Soudani (Radboud), Zahra Abbasiantaeb (Amsterdam), Mohammad Aliannejadi (Amsterdam), Faegheh Hasibi (Radboud), Hamed Zamani (UMass Amherst). Zamani is last author; Rafiee is his Ph.D. student per the students page.
- Code: https://github.com/mahta-r/total-recall-qa (license not checked in this stage).
- Data and outputs: Hugging Face dataset mahtaa/trqa_experiments, including experiment_results/experiment_results.zip (188.8 MB); no license on the card. The full repository is 822.93 GB because of indices, which are not needed for a re-score.
- Gate: authorship pass; access pass; artifact pass for released results; data pass (small download); compute pass (re-scoring released outputs runs on a CPU in minutes); scale pass (exact re-score at the paper's scale).
- Scores: value 20, centrality 20, headroom 12, scale invariance 15, fit 8. Total 75.
- Role: backup if the R2C port cannot run inside the budget.

<!-- slopscan-ignore: ai-vocab (exact paper title) -->
## Candidate 3: Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning

- Venue and year: COLM 2025; arXiv:2503.09516 v5.
- Authors: Bowen Jin, Hansi Zeng, Zhenrui Yue, Jinsung Yoon, Sercan Arik, Dong Wang, Hamed Zamani (UMass Amherst), Jiawei Han. Zamani is seventh of eight.
- Code: https://github.com/PeterGriffinJin/Search-R1, Apache 2.0 (LICENSE read). Checkpoints on Hugging Face without a license on the card.
- Gate: authorship pass; access pass; artifact pass; compute fail for the primary result (PPO and GRPO training of 3B and 7B models on GPUs); inference-only evaluation would be feasible but is not the paper's contribution.
- Scores: value 26, centrality 22, headroom 8, scale invariance 4, fit 6. Total 66.

## Candidate 4: Evaluating Retrieval Quality in Retrieval-Augmented Generation (eRAG)

- Venue and year: SIGIR 2024 (6-page paper); arXiv:2404.13781 v1.
- Authors: Alireza Salemi, Hamed Zamani (both UMass Amherst).
- Code: https://github.com/alirezasalemi7/eRAG, MIT (LICENSE read); PyPI package erag 0.0.1.
- Gate: authorship pass; access pass; artifact pass; compute conditional (needs an LLM run over each retrieved document; feasible with a small local model at reduced scale); scale conditional.
- Scores: value 18, centrality 18, headroom 12, scale invariance 10, fit 6. Total 64.

## Candidate 5: Critic-R: Improving Agentic Search using Instruction-tuned Retrievers with Natural Language Introspective Feedback

- Venue and year: Findings of EMNLP 2026; arXiv:2606.00590 v1.
- Authors: Md Zarif Ul Alam, Alireza Salemi, Hamed Zamani (all Center for Intelligent Information Retrieval, UMass Amherst).
- Code: a GitHub account link (github.com/zarif98sjs/) appears in the PDF; repository and license not checked.
- Gate: authorship pass; access pass; artifact unverified; compute fail for the primary result (training instruction-tuned retrievers).
- Scores: value 18, centrality 20, headroom 10, scale invariance 4, fit 5. Total 57.

## Candidate 6: Scaling Laws for Embedding Dimension in Information Retrieval

- Venue and year: SIGIR 2026; arXiv:2602.05062 v1.
- Authors: Julian Killingback, Mahta Rafiee, Madine Manas, Hamed Zamani (all Center for Intelligent Information Retrieval, UMass Amherst).
- Code: no repository link found in the PDF text.
- Gate: authorship pass; access pass; artifact fail (no code link found); compute fail (fits laws over many trained retrievers).
- Scores: value 20, centrality 18, headroom 8, scale invariance 3, fit 3. Total 52.

## Candidate 7: Benchmarking Information Retrieval Models on Complex Retrieval Tasks

- Venue and year: ACM TOIS 2026 (lab page); arXiv:2509.07253 v1.
- Authors: Julian Killingback, Hamed Zamani (both UMass Amherst).
- Code: https://github.com/jfkback/crumb (license not checked).
- Gate: authorship pass; access pass; artifact unverified; compute conditional (evaluating small retrievers on a subset is feasible; large LLM-based retrievers are not).
- Scores: value 17, centrality 18, headroom 10, scale invariance 8, fit 5. Total 58.

## Chosen paper

Chosen: Candidate 1, R2C (Soudani, Zamani, Hasibi, SIGIR 2026).

Why it won: the study is about uncertainty estimates for retrieval-augmented reasoning, and R2C is the professor's 2026 paper on exactly that question, with readable code and public data. It has the highest substance score (86 of 100). Its weak points are compute and licensing: no released outputs, code without a license file, and a primary experiment that needs a local port of a 7B agent with retrieval in the loop. The reproduction target is therefore one Table 1 cell at reduced scale (Search-R1 on PopQA: R2C 84.92 versus SelfC 71.63 AUROC), never an exact replay.

Backup: Candidate 2, Total Recall QA, whose released results allow an exact re-score on a CPU. It is used only if the R2C port cannot run inside the budget, and the switch will be stated in every downstream file.

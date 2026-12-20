# Ideas

Written 2026-12-09, after the Wiki1 baseline re-score and before any TRQA-Wiki2 per-query number was computed (results/exposure-ledger.md).

## Candidates

1. Cross-agent agreement as confidence (chosen). For each question, count how many of the other two released agents give the same number as Search-o1 (0, 1 or 2). Use the count as a label-free confidence score and as an answer-or-abstain rule. Mechanism: TRQA answers are aggregates over many entities (sums, means, distances, counts), so independent wrong answers rarely land on the same number, while a correct total is the same number from every agent. This is the R2C idea (consistency across varied reasoning paths) with the variation coming from three agent designs instead of perturbation actions. Cost: seconds, from released outputs.
2. Recall as a fallback trigger. Test whether the gold-labelled accumulated entity recall of an agent's searches predicts its correctness per query, and whether a recall threshold would be a useful fallback rule. Needs gold relevance labels at answer time, so it is a reference ceiling, not a deployable signal. Kept as a secondary comparison inside candidate 1.
3. Soft-match agreement. Replace exact agreement with agreement within 10% and test whether it ranks SM10% correctness better. Cheap, but adds a tuning choice (the tolerance) that the dev slice is too small to fix.
4. Count-query collision test. Wiki2 is 80% count queries (TRQA Table 3); measure whether agreement loses power on small-integer answers, where wrong answers can collide by chance. Folded into candidate 1 as a stratified secondary measure using the predicted value (deployable) rather than the gold operator.
5. Majority selection across agents (the R2C Select idea on TRQA). Pick the answer two agents share, else keep Search-o1. On Wiki1 it gives 19 of 169, the same as Search-o1 alone, so a gain is unlikely; kept as a secondary measure.
6. Fresh local rerun of Search-o1 with seeds. Rerun the agent with Qwen2.5-7B to measure seed variance of the 19 of 169. Needs the E5 index (45 GB parts) or the 3.8 GB partial corpus plus a local E5 encoder pass over 5.9 million passages; does not fit the cache or the time box. Recorded as unrun.

## Novelty check

About 10 minutes on 2026-12-09, arXiv API, six queries (listed with hits in private/notes/novelty-search.txt). Closest five:

- Soudani, Zamani, Hasibi, "Uncertainty Quantification for Retrieval-Augmented Reasoning", arXiv:2510.11483 (https://arxiv.org/abs/2510.11483v3). Consistency of one agent under perturbation; R2C Select clusters answers across five agents for selection. No cross-agent confidence score, no numeric total-recall data.
- "SAC3: Reliable Hallucination Detection in Black-Box Language Models via Semantic-aware Cross-check Consistency", arXiv:2311.01740 (https://arxiv.org/abs/2311.01740). Cross-model consistency for single-step QA hallucination detection.
- "Verify when Uncertain: Beyond Self-Consistency in Black Box Hallucination Detection", arXiv:2502.15845 (https://arxiv.org/abs/2502.15845). Cross-model consistency with a verifier LLM, single-step.
- "DualStake: Dual-Path Confidence Calibration in Deep Research Agents", arXiv:2609.00935 (https://arxiv.org/abs/2609.00935). Trained verbalised confidence for deep research agents.
- "Last Step Matters: Early Uncertainty Cannot Predict Failure in Long-Horizon Agents", arXiv:2608.29685 (https://arxiv.org/abs/2608.29685). Verbal confidence and perplexity on deep-research trajectories.

The TRQA paper itself (arXiv:2603.18516v2) reports no confidence or abstention analysis. We found no work that tests agreement between released agent runs on TRQA, or compares it with gold recall as a predictor of correctness. Cross-model agreement as a hallucination signal is known (SAC3 and later work), so the novelty is the setting and the comparison, not the signal.

## Chosen hypothesis

On TRQA-Wiki2 test (1,258 queries, held out), the number of other agents (ReAct, Search-R1) whose answer equals Search-o1's answer ranks Search-o1's exact-match correctness with AUROC above 0.5, and above agreement with two non-agentic runs of the same model (Qwen2.5-7B closed-book, and single-step E5 top-50). Mechanism: agreement between agents that searched differently is evidence the shared number came from the documents rather than from a shared guess; non-agentic runs share the model's parametric guess, so agreement with them should carry less signal.

Outcomes that can be told apart:
- Agent agreement above 0.5 and above the non-agentic control: the signal comes from multi-step retrieval, not just from the model.
- Agent agreement above 0.5 but tied with the control (difference within plus or minus 0.03): any repeated answer helps, agentic search adds nothing.
- Agent agreement at or near 0.5 on Wiki2: the Wiki1 result (AUROC 0.70, 169 queries) does not transfer; the stratified measure on small-integer predictions then tests the collision explanation.
- Secondary, gold recall reference: on Wiki1, Search-R1's gold entity recall had AUROC 0.55 for its own correctness against 0.70 for agreement. If Wiki2 repeats this, recall is a weak fallback trigger even with gold labels.

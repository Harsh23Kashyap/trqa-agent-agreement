# Substance

## What an expert learns

On TRQA's released outputs, the Table 5 exact-match ranking of agents is the product of how often each agent outputs a number (58.8% to 82.1% on Wiki2) and how often that number is right, so on the 529 Wiki2 questions where all three agents output a number they are right on 41, 42 and 41; cross-agent agreement beats a within-magnitude shuffle on held-out Ecommerce even when whole product categories are resampled (excess AUROC 0.185, 95% interval 0.082 to 0.269), but only 19 correct answers from 8 questions carry it, and there it is not shown to beat parse status.

## Strongest objection

The agreement signal is real against the shuffle, but on Ecommerce it is not shown to be worth more than parse status, and it rests on very few questions. The points that carry the objection:

- Parse status alone has pooled Ecommerce AUROC 0.705 (0.696 to 0.715). Under the question bootstrap, agreement minus parse status is minus 0.048 (minus 0.163 to 0.047), the combined score adds 0.071 (minus 0.001 to 0.129), and agreement among parsed answers alone is 0.621 (0.499 to 0.720); all three are inconclusive. Under the category-cluster bootstrap the combined score's gain is 0.071 (0.010 to 0.122), a boundary result, since a percentile cluster bootstrap with correct answers in 25 of 63 categories may under-cover. Only on Wiki2, post hoc, do the intervals for what agreement adds to parse status exclude 0 (0.064, 0.012 to 0.109).
- Concentration: 19 of the 45 correct Ecommerce units have a peer with the same answer, from 8 distinct questions in 8 categories.
- No null keeps peer parse status or question difficulty, so the excess is not separated from easy questions on which every agent outputs a number.
- Inside a single answer value, agreement did not separate right answers from wrong ones on new data: within-value concordance on Ecommerce is 0.503 (0.437 to 0.604).
- The Table 5 reading is descriptive and post hoc. The Wiki2 parsed-only reversal is a point reversal only (ReAct minus Search-o1 among parsed outputs 0.015, minus 0.005 to 0.035). Reading spelled-out numbers moves Search-R1 past ReAct in Wiki2 exact match (61 to 70 correct), but no paired Wiki2 agent gap changes from unresolved to resolved under any of four extractors.
- Each agent was released as one sampled run, all three share Qwen2.5-7B and the E5 retriever, and accuracy after abstention stays low (14.3% among answered Wiki2 questions, 5.6% pooled on Ecommerce).

What answers part of it: the category dependence does not remove P1. Resampling the 63 category codes gives 0.082 to 0.269 for the excess; a null that takes the donor from the same category and bin still leaves an excess of 0.158 (0.059 to 0.246); leaving out any one category keeps the excess between 0.160 and 0.195; and none of 10,000 permutations reaches the observed AUROC under any of four schemes, including one that couples a question's three answers to one donor question. The Table 5 point does not need a resolved reversal: of the nine agent gaps in exact match, the two that a paired interval resolves over all questions are not resolved among parsed outputs, and the one resolved among parsed outputs is not resolved over all questions.

What the data cannot answer: whether fresh agent runs, other base models, product or template groups finer than the category code, a null that keeps parse status or source-list structure, or a tolerance-based agreement rule would give the same picture.

## Auditor verdict

Accept (final-pass re-check after the handoff fix, 12 Dec 2026, 01:40 IST). The reproduction (C17, C73) and the Table 5 decomposition (C53, C66 to C71) trace to the summaries and validators, and the agreement result is stated with its limits: the category-cluster interval (C61), the 19 correct answers from 8 questions (C60) and the inconclusive comparison with parse status (C48 to C50). The auditor recounted C53 (529 common Wiki2 questions; 41, 42 and 41 right) and the pooled Ecommerce k-by-correctness table of C60 (26 and 2,332; 10 and 266; 9 and 57; 19 correct units from 8 questions in 8 categories) with a parser written apart from the package code, and both match. The substance is not thin. The raw-text records found in the last audit are now out of the public release. Open, outside the substance: one site sentence (C35) keeps the causal wording the panel asked to soften (VERIFICATION.md).

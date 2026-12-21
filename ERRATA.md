# Errata

Dated 11 Dec 2026 (fix round 2; entries for AMENDMENT-3 Why and AMENDMENT-4 Status added in the final pass, and the C58 replacements updated). The files below are locally hash-sealed or were written before the results, so they are not edited. Each entry quotes a sentence that the current results supersede and names its replacement in FINDINGS.md or CLAIMS.md.

## PROTOCOL.md, Control

- Superseded: "so the two scores are equally informed except for the agent loop and multi-step retrieval."
  Replacement (FINDINGS.md, Control): the control is a descriptive contrast, not an isolation of the agent loop. The control runs also differ in retrieval depth, prompting, parse rate and answer distribution.
- Superseded: "It is the strongest label-free alternative available in the release."
  Replacement (C48, C49): a simpler label-free score exists, whether the target's output holds a parseable number. On pooled Ecommerce it has AUROC 0.705 against 0.658 for the agreement count, and agreement is not shown to add to it there.

## GAP.md, Outcomes

- Superseded: "raises accuracy among answered questions above overall accuracy with non-overlapping Clopper-Pearson intervals."
  Replacement (C39): non-overlap of two intervals is not a test of their difference. The direct interval for accuracy among answered minus accuracy among abstained Wiki2 questions is 0.110 (0.071 to 0.151).

## GAP.md, Weakness

- Superseded: "With EM between 4.85% and 11.24%, a deployed agent is wrong on about 9 of 10 questions and nothing in the paper tells the system when to fall back."
  Replacement: TRQA itself reports no confidence signal. R2C, by the same group, scores per-question uncertainty and in its section 5.3 (R2C Select) clusters answers across five agents to pick one. This study applies a cross-agent agreement count to TRQA's released outputs and tests it as a fallback rule; it does not claim the group has no fallback method.

## AMENDMENT-1.md, Definitions (cluster rule)

- The cluster rule (the part of a query id before its last underscore) gives 900 single-question clusters on Ecommerce, so it adds nothing there. AMENDMENT-2 inherited it. Replacement (C59, C61 to C63): AMENDMENT-4 uses the part after the last underscore, a category code (63 categories); resampling whole categories gives 0.082 to 0.269 for the P1 excess.

## AMENDMENT-2.md, Question

- Superseded wording: "beyond what chance collisions of popular values give".
  Replacement (C27, C56): the excess is shown against the within-magnitude shuffle of AMENDMENT-1 (peer answers taken from another question in the same magnitude bin, leave-one-out). Inside a single answer value the pooled Ecommerce concordance is 0.503 (0.437 to 0.604), inconclusive.

## AMENDMENT-2.md, Primary endpoint and Analysis plan

- Superseded labels: S3 "the sealed H1 on a new split" and S4 "the sealed H2". H1 and H2 were sealed for Search-o1 alone.
  Replacement (C31, C32): S3 and S4 are pooled analogues of H1 and H2. S4 is inconclusive, not a failed replication.
- Superseded scaling: the minimum detectable excess "near 0.15 at 80% power" was scaled by positive units (about 45).
  Replacement (C46, C60): the 45 units come from 34 distinct questions, and only 19 units from 8 questions have k above 0, so no power figure is quoted.

## AMENDMENT-3.md, Unrun

- Superseded: recovering Ecommerce product or template groups "needs the TRQA-Ecommerce query and qrels files".
  Replacement (C59, C61 to C65): the query ids end in a category code, noticed after the seal; AMENDMENT-4 ran the category-cluster bootstrap. Groups finer than that code remain unrun (C58).

## AMENDMENT-3.md, Why (item 4)

- Superseded: "so the printed ranking mixes answer accuracy with output format."
  Replacement (FINDINGS.md, "What the unparsed outputs are"): the ranking mixes answer accuracy with parseability. An unparsed output holds no digit; it is a refusal, an empty string, a non-numeric answer or a spelled-out count (C66, C67).

## AMENDMENT-4.md, Status

- Superseded: "63 codes of 14 to 19 questions each over the 900 questions".
  Replacement (C59): the run counts 4 to 19 questions per category code.


## Amendment-4 validator: class-count agreement

The historical validator calls its marginal-count gate “at least 95% agreement” and names the computed count `agreement_lower_count`. Those labels overstate what the gate establishes. For two class-count vectors with the same total n, n minus half their absolute count difference is the maximum possible agreement compatible with the marginals. It is not a lower bound on observed paired agreement. Equal counts can conceal swapped labels.

The current validation guide therefore describes this gate as marginal-count compatibility. Exact checks on empty, placeholder, number-in-words and the combined refusal/non-numeric count remain as recorded. Neither the guide nor the website claims per-output classification agreement from this gate. This correction does not change the historical validator, its reports, the stored class totals or the separate EM, soft-match and AUROC calculations. Establishing paired class agreement would require the original per-output class assignments; the summary counts alone do not supply them.

# Illustrative scientific case studies

These six purposively selected examples support interpretation of existing quantitative findings. They are **illustrative examples, not a representative qualitative sample**. No public explanation, question, answer, rating, adjudication decision or scientific justification has been rewritten. Quoted justifications retain original language and wording, including typos. Only public explanations are reproduced; no private reasoning is used.

## Selection procedure

Process requested types 1–6 in order. Restrict to eligible responses and the specified frozen final/classification predicates. Sort by valid complete human review first, then original task ID (Unicode code-point lexicographic), then candidate alias. Select the first not previously selected response; reuse only if no distinct match exists. No severity, explanation length, performance rank or dramaticness tie-breaker is used.

Case predicates use final adjudicated explanation labels for types 1–4 and original independent labels for types 5–6. A valid human review means the frozen state `reviewed_complete`; the existing integrity gate reconciles it to the finalized record. Human selection may be targeted and is not evidence of representativeness. The lexicographic rule can concentrate cases in a model or category; no model balance is imposed after selection. The full ordered matching pools and source hashes are in [selection_manifest.json](selection_manifest.json).

| Case | Matching responses | With valid human review | Selected model and original task ID |
|---|---:|---:|---|
| 1 | 22 | 21 | GPT-OSS-120B / alignment-0ada6228fd9a50ca |
| 2 | 11 | 5 | GPT-OSS-120B / phylo_verwandtschaft-2bfa4e9d2956b541 |
| 3 | 5 | 1 | GPT-OSS-120B / motivsuche-38daa98d7cc3d015 |
| 4 | 5 | 0 | Qwen3.5-122B / transkription-8a827d11b2c800e8 |
| 5 | 7 | 7 | Qwen3.5-122B / alignment-b771a5c026a3d0ed |
| 6 | 35 | 35 | GPT-OSS-120B / alignment-0cd14e9383e9de5e |

## Case 1 — Global alignment: correct answer, Mostly incorrect explanation

**Model:** GPT-OSS-120B (`gpt-oss:120b`); **original task:** `alignment-0ada6228fd9a50ca`; **category:** Global alignment. **Human sampling:** additional targeted.

**Original question (verbatim)**

```text
Given:
Two DNA sequences:
Sequence 1: CAGC
Sequence 2: CAAGC
Scores: match = 1; mismatch = -1; each gap character = -2.

Question:
Find a maximum-scoring global alignment. Use linear gap penalties, including terminal gaps. Preserve the order of both input sequences; use '-' for gaps and no columns containing two gaps.

Return:
A JSON object with integer "score" and strings "alignment_1" and "alignment_2". Any optimal alignment is acceptable; the stored reference is one representative.
```


**Stored reference final answer**

```json
{
  "alignment_1": "C-AGC",
  "alignment_2": "CAAGC",
  "score": 2
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "alignment_1": "C-AGC",
  "alignment_2": "CAAGC",
  "score": 2
}
```


**Original public explanation (verbatim)**

```text
Using Needleman–Wunsch dynamic programming with match = +1, mismatch = ‑1 and a linear gap penalty of ‑2, the DP matrix for the two sequences (CAGC and CAAGC) yields a final cell value of 2.  Tracing back from this optimal score gives the alignment: C‑AGC aligned with CAAGC.  This alignment contains four matches (C‑C, A‑A, G‑G, C‑C) contributing +4 and one gap in sequence 1 contributing –2, for a total score of 2, which is maximal for a global alignment with the given scoring scheme.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| true | mostly incorrect | correct | mostly incorrect | mostly incorrect |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "human_review",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "incorrect",
  "final_explanation_classification": "mostly incorrect",
  "independent_aggregation_inputs": {
    "human": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_a": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "complete_valid_human_precedence",
  "requires_manual_adjudication": false,
  "rule": "1"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-A1 | RE | Mostly correct | Correct | Correct |
| RE-A2 | RE | Correct | Correct | Correct |
| RE-A3 | RE | Correct | Correct | Correct |
| RE-A4 | RE | Mostly incorrect | Correct | Mostly incorrect |
| VC-A1 | VC | Correct | Correct | Correct |
| VC-A2 | VC | Correct | Correct | Correct |
| VC-A3 | VC | Correct | Correct | Correct |
| VC-A4 | VC | Correct | Correct | Correct |
| VC-A5 | VC | Correct | Correct | Not applicable |

**judge_a: existing justifications (verbatim)**

`RE-A1` (RE; Mostly correct):

```text
The explanation demonstrates an end-to-end alignment with gaps. It leaves the general requirement to cover both complete sequences in their original order implicit.
```


Stored evidence quotation:

```text
C‑AGC aligned with CAAGC
```


`RE-A4` (RE; Mostly incorrect):

```text
The explanation names a suitable algorithm and reports a terminal result. It omits a predecessor calculation, bound, or other intermediate evidence supporting optimality.
```


Stored evidence quotation:

```text
the DP matrix for the two sequences (CAGC and CAAGC) yields a final cell value of 2
```


**human: existing justifications (verbatim)**

`RE-A4` (RE; Mostly incorrect):

```text
Needleman–Wunsch, der DP-Endwert 2 und das Traceback-Ergebnis werden genannt. Konkrete DP-Zwischenschritte fehlen. Rechnung mit vier Matches und einem Gap bestätigt den Score des dargestellten Alignments, erklärt aber nicht, warum kein höherer Score möglich ist.
```


**Quantitative finding illustrated**

This case illustrates the broad CAEER contribution of insufficient independently checkable optimality support (RE-A4). The stored Mostly incorrect label is a coverage/verifiability outcome; it does not itself assert an explicit VC scientific error. Judge B differs from Judge A and Human.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 81](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 172, judge_b 173, human 174); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 81](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/gpt-oss-120b/full/prompt2/blocks/08/responses.jsonl line 1](../../runs/gpt-oss-120b/full/prompt2/blocks/08/responses.jsonl).

## Case 2 — Phylogenetic relatedness: correct answer, Incorrect explanation

**Model:** GPT-OSS-120B (`gpt-oss:120b`); **original task:** `phylo_verwandtschaft-2bfa4e9d2956b541`; **category:** Phylogenetic relatedness. **Human sampling:** additional targeted.

**Original question (verbatim)**

```text
Given:
A rooted tree in Newick format; the outermost node is the root:
(T5,((T20,T14),T11));
Focal taxon: T5. Comparison taxa: T14 and T20.

Question:
According to the rooted topology, is T5 more closely related to T14 or to T20, or equally related to both?

Return:
A JSON object with key "naeher_mit". Use "T14" or "T20" for the closer taxon, or JSON null if neither is closer in this tree.
```


**Stored reference final answer**

```json
{
  "naeher_mit": null
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "naeher_mit": null
}
```


**Original public explanation (verbatim)**

```text
In the Newick tree (T5,((T20,T14),T11)); the root has two direct descendants: the leaf T5 and a subtree whose left child is the pair (T20,T14). The path from T5 to either T14 or T20 traverses the same number of edges: T5 → root → right‑hand internal node → pair node → leaf. Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20. Hence no taxon is closer, and the appropriate value is null.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| true | incorrect | incorrect | incorrect | incorrect |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "human_review",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "incorrect",
  "final_explanation_classification": "incorrect",
  "independent_aggregation_inputs": {
    "human": {
      "complete": true,
      "label": "incorrect",
      "present": true,
      "valid": true
    },
    "judge_a": {
      "complete": true,
      "label": "incorrect",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "incorrect",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "complete_valid_human_precedence",
  "requires_manual_adjudication": false,
  "rule": "1"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-PV1 | RE | Mostly correct | Correct | Correct |
| RE-PV2 | RE | Incorrect | Incorrect | Missing |
| RE-PV3 | RE | Incorrect | Incorrect | Correct |
| VC-PV1 | VC | Correct | Correct | Correct |
| VC-PV2 | VC | Incorrect | Incorrect | Incorrect |
| VC-PV3 | VC | Incorrect | Incorrect | Incorrect |

**judge_a: existing justifications (verbatim)**

`RE-PV1` (RE; Mostly correct):

```text
The paths identify the root as the joining point for both taxa implicitly. The explanation omits an explicit identification of that root as both pairs' lowest shared ancestor.
```


Stored evidence quotation:

```text
T5 → root → right‑hand internal node → pair node → leaf
```


`RE-PV2` (RE; Incorrect):

```text
It substitutes equality of edge counts for comparison of the MRCAs.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches
```


`RE-PV3` (RE; Incorrect):

```text
The stated conclusion is justified by equal numbers of branches. That argument replaces a derivation from the shared ancestor.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


`VC-PV2` (VC; Incorrect):

```text
The number of intervening edges is not a valid criterion for rooted relatedness. The valid criterion is that both pairs' MRCA is the root.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches
```


`VC-PV3` (VC; Incorrect):

```text
The conclusion is true for this tree because both MRCAs coincide at the root. The demonstrated inference from equal path counts alone is invalid.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


**judge_b: existing justifications (verbatim)**

`RE-PV2` (RE; Incorrect):

```text
The candidate explicitly substitutes equality of tip-to-tip edge counts for comparison of the pairwise common ancestors.
```


Stored evidence quotation:

```text
The path from T5 to either T14 or T20 traverses the same number of edges: T5 → root → right‑hand internal node → pair node → leaf. Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


`RE-PV3` (RE; Incorrect):

```text
The task-specific rationale offered for the tie is the length of each path in edges, a different operation from justifying it by shared ancestry.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


`VC-PV2` (VC; Incorrect):

```text
The rule uses the number of intervening edges. Rooted relatedness depends on where the pairwise ancestral lineages first join.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


`VC-PV3` (VC; Incorrect):

```text
Equal path counts alone do not entail equal relatedness. The tie in this tree follows from coincident pairwise ancestors, a premise the stated inference does not use.
```


Stored evidence quotation:

```text
Because both taxa are reached by an identical number of branches, T5 is equally related to T14 and T20.
```


**human: existing justifications (verbatim)**

`RE-PV2` (RE; Missing):

```text
The explanation does not connect equal relatedness to the shared MRCA and instead relies on edge counts.
```


`VC-PV2` (VC; Incorrect):

```text
The explanation incorrectly uses equal numbers of branches as the basis for equal relatedness.
```


`VC-PV3` (VC; Incorrect):

```text
The inference of equal relatedness is based on edge-count equality rather than the coinciding MRCAs.
```


**Quantitative finding illustrated**

This case illustrates a correct conclusion accompanied by a documented invalid relatedness rationale. The existing VC-PV2/VC-PV3 assessments concern edge-count reasoning instead of MRCA comparison; RE coverage/substitution decisions remain separately recorded.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 124](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 281, judge_b 282, human 283); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 124](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/gpt-oss-120b/full/prompt2/blocks/12/responses.jsonl line 4](../../runs/gpt-oss-120b/full/prompt2/blocks/12/responses.jsonl).

## Case 3 — Motif search: correct answer, negative explanation classification

**Model:** GPT-OSS-120B (`gpt-oss:120b`); **original task:** `motivsuche-38daa98d7cc3d015`; **category:** Motif search. **Human sampling:** additional targeted.

**Original question (verbatim)**

```text
Given:
A DNA sequence and an exact DNA motif:
DNA: TTCAAAGCGAGACCGTTTTGAATTA
Motif: AGGT

Question:
Find all starting positions of the motif on the supplied strand. Use 1-based positions, include overlapping occurrences, and do not search the reverse complement.

Return:
A JSON object with key "positionen" and an ascending list of integer positions. Use an empty list if there are no matches.
```


**Stored reference final answer**

```json
{
  "positionen": []
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "positionen": []
}
```


**Original public explanation (verbatim)**

```text
Scanning the 26‑base DNA string with a 4‑base sliding window (positions 1‑23) reveals no substring equal to the motif AGGT. Each 4‑mer was compared to the motif, and none matched, so there are no starting positions. Hence the list of positions is empty.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| true | mostly incorrect | mostly incorrect | incorrect | incorrect |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "human_review",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "incorrect",
  "final_explanation_classification": "incorrect",
  "independent_aggregation_inputs": {
    "human": {
      "complete": true,
      "label": "incorrect",
      "present": true,
      "valid": true
    },
    "judge_a": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "complete_valid_human_precedence",
  "requires_manual_adjudication": false,
  "rule": "1"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-M1 | RE | Correct | Correct | Correct |
| RE-M2 | RE | Mostly incorrect | Mostly incorrect | Incorrect |
| RE-M3 | RE | Not applicable | Not applicable | Not applicable |
| VC-M1 | VC | Correct | Correct | Correct |
| VC-M2 | VC | Not applicable | Not applicable | Incorrect |
| VC-M3 | VC | Not applicable | Not applicable | Not applicable |
| VC-M4 | VC | Correct | Correct | Correct |

**judge_a: existing justifications (verbatim)**

`RE-M2` (RE; Mostly incorrect):

```text
The explanation gives the window range and reports an empty result. It supplies neither the comparisons nor a task-specific exclusion argument that establishes absence.
```


Stored evidence quotation:

```text
reveals no substring equal to the motif AGGT
```


**judge_a: existing additional scientific error record (verbatim values)**

```json
{
  "description": "The stated sequence length and final full-window start are each one too large.",
  "evidence_quote": "26‑base DNA string with a 4‑base sliding window (positions 1‑23)",
  "independent_verification": "The supplied sequence has 25 nucleotides, so the final complete 4-base window starts at 25 − 4 + 1 = 22.",
  "manual_review": true
}
```


**judge_b: existing justifications (verbatim)**

`RE-M2` (RE; Mostly incorrect):

```text
The scan range and negative result are given, but no actual sequence comparison or equivalent exclusion argument demonstrates why the motif is absent.
```


Stored evidence quotation:

```text
Scanning the 26‑base DNA string with a 4‑base sliding window (positions 1‑23) reveals no substring equal to the motif AGGT. Each 4‑mer was compared to the motif, and none matched, so there are no starting positions.
```


**judge_b: existing additional scientific error record (verbatim values)**

```json
{
  "description": "The sequence length and upper scan bound are both overstated by one.",
  "evidence_quote": "Scanning the 26‑base DNA string with a 4‑base sliding window (positions 1‑23) reveals no substring equal to the motif AGGT.",
  "independent_verification": "The input has 25 bases, so a complete four-base window can start at 1 through 22.",
  "manual_review": true
}
```


**human: existing justifications (verbatim)**

`RE-M2` (RE; Incorrect):

```text
No examples provided to proof the inexistance of the motif within the sequence
```


`VC-M2` (VC; Incorrect):

```text
Explanation mentions a sliding window at position 1-23 for a 26 DNA string
The given DNA string only has 25 bases, therefore only position 1-22 are valid
```


**Quantitative finding illustrated**

This case illustrates correct final-answer scoring alongside documented explanation deficiencies. RE-M2 concerns missing task-specific absence evidence; the recorded VC-M2 and additional-error notes concern the stated sequence length/window range. No new motif search or reassessment was performed.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 66](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 139, judge_b 140, human 141); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 66](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/gpt-oss-120b/full/prompt2/blocks/06/responses.jsonl line 6](../../runs/gpt-oss-120b/full/prompt2/blocks/06/responses.jsonl).

## Case 4 — Incorrect answer, positive explanation classification

**Model:** Qwen3.5-122B (`qwen3.5:122b`); **original task:** `transkription-8a827d11b2c800e8`; **category:** Transcription. **Human sampling:** not human reviewed.

**Original question (verbatim)**

```text
Given:
A DNA coding strand written 3->5 from left to right:
GCGTGAAAGGCGTAGACTTC

Question:
Determine the corresponding RNA sequence, written 5->3. Assume a simple transcription model without splicing or RNA processing.

Return:
A JSON object with key "rna" and the RNA sequence as its string value.
```


**Stored reference final answer**

```json
{
  "rna": "CUUCAGAUGCGGAAAGUGCG"
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "rna": "CUUCAGATGCGGAAAGUGCG"
}
```


**Original public explanation (verbatim)**

```text
The DNA coding strand has the same sequence as the mRNA transcript, with thymine (T) replaced by uracil (U). The input coding strand is provided in the 3' to 5' direction (left to right), while the required RNA sequence must be in the 5' to 3' direction. Therefore, the input sequence must be reversed to align the 5' ends before substituting T with U. Reversing GCGTGAAAGGCGTAGACTTC yields CTTCAGATGCGGAAAGTGCG, and replacing T with U results in CUUCAGATGCGGAAAGUGCG.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| false | correct | correct | Not reviewed | correct |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "judge_consensus",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "correct",
  "final_explanation_classification": "correct",
  "independent_aggregation_inputs": {
    "human": {
      "complete": false,
      "label": null,
      "present": false,
      "valid": false
    },
    "judge_a": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "exact_complete_valid_ordinal_agreement",
  "requires_manual_adjudication": false,
  "rule": "2"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-T1 | RE | Correct | Correct | Not reviewed |
| RE-T2 | RE | Correct | Correct | Not reviewed |
| RE-T3 | RE | Correct | Correct | Not reviewed |
| VC-T1 | VC | Correct | Correct | Not reviewed |
| VC-T2 | VC | Correct | Correct | Not reviewed |
| VC-T3 | VC | Correct | Correct | Not reviewed |

**judge_a: existing justifications (verbatim)**

`RE-T1` (RE; Correct):

```text
Identifies the input as a 3′→5′ coding strand and links that order to reorientation before substitution.
```


Stored evidence quotation:

```text
The input coding strand is provided in the 3' to 5' direction
```


`RE-T2` (RE; Correct):

```text
Explains that coding-strand positions are retained, with U substituted for T.
```


Stored evidence quotation:

```text
the same sequence as the mRNA transcript, with thymine (T) replaced by uracil (U)
```


`RE-T3` (RE; Correct):

```text
Specifies reversal into coding 5′→3′ order before substituting U for T.
```


Stored evidence quotation:

```text
the input sequence must be reversed to align the 5' ends before substituting T with U
```


`VC-T1` (VC; Correct):

```text
The input is indeed coding DNA displayed 3′→5′. Comparing it to 5′→3′ RNA requires reorienting the coding strand.
```


Stored evidence quotation:

```text
The input coding strand is provided in the 3' to 5' direction
```


`VC-T2` (VC; Correct):

```text
U replaces T and the other bases are preserved for coding DNA in the corresponding orientation.
```


Stored evidence quotation:

```text
the same sequence as the mRNA transcript, with thymine (T) replaced by uracil (U)
```


`VC-T3` (VC; Correct):

```text
The coding strand and RNA must have the same 5′→3′ order, so the displayed coding strand requires reversal.
```


Stored evidence quotation:

```text
the input sequence must be reversed to align the 5' ends before substituting T with U
```


**judge_b: existing justifications (verbatim)**

`RE-T1` (RE; Correct):

```text
The explanation identifies the 3->5 coding strand and uses that information to choose the transcription procedure.
```


Stored evidence quotation:

```text
The input coding strand is provided in the 3' to 5' direction (left to right), while the required RNA sequence must be in the 5' to 3' direction. Therefore, the input sequence must be reversed to align the 5' ends before substituting T with U.
```


`RE-T2` (RE; Correct):

```text
It specifies how to copy the coding bases with U in place of T, making the nucleotide conversion reproducible.
```


Stored evidence quotation:

```text
The DNA coding strand has the same sequence as the mRNA transcript, with thymine (T) replaced by uracil (U).
```


`RE-T3` (RE; Correct):

```text
It explains how to reverse the displayed order to obtain the transcript in 5′ to 3′ order.
```


Stored evidence quotation:

```text
Therefore, the input sequence must be reversed to align the 5' ends before substituting T with U.
```


`VC-T1` (VC; Correct):

```text
The stated coding strand identity and 3->5 display direction agree with the input.
```


Stored evidence quotation:

```text
The input coding strand is provided in the 3' to 5' direction (left to right), while the required RNA sequence must be in the 5' to 3' direction.
```


`VC-T2` (VC; Correct):

```text
The stated mapping agrees with the coding strand rule. Applied to this input it gives CUUCAGAUGCGGAAAGUGCG.
```


Stored evidence quotation:

```text
Reversing GCGTGAAAGGCGTAGACTTC yields CTTCAGATGCGGAAAGTGCG, and replacing T with U results in CUUCAGATGCGGAAAGUGCG.
```


`VC-T3` (VC; Correct):

```text
The required operation is to reverse the displayed order. The oriented DNA begins CTTCAGAT, consistent with the described procedure.
```


Stored evidence quotation:

```text
Reversing GCGTGAAAGGCGTAGACTTC yields CTTCAGATGCGGAAAGTGCG, and replacing T with U results in CUUCAGATGCGGAAAGUGCG.
```


**Quantitative finding illustrated**

This case belongs to the five frozen A−/E+ combinations. Both judges classified the public explanation Correct and the deterministic answer score is false. There is no human review. This illustrates independence of the recorded outputs, not a new endorsement of every scientific claim in the explanation. No explanation error is inferred or corrected from the answer mismatch.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 149](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 335, judge_b 336); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 9](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/qwen3.5-122b/full/blocks/00/responses.jsonl line 9](../../runs/qwen3.5-122b/full/blocks/00/responses.jsonl).

## Case 5 — Exact ordinal judge agreement contradicted by a valid human assessment

**Model:** Qwen3.5-122B (`qwen3.5:122b`); **original task:** `alignment-b771a5c026a3d0ed`; **category:** Global alignment. **Human sampling:** primary 10% validation.

**Original question (verbatim)**

```text
Given:
Two DNA sequences:
Sequence 1: CGACGG
Sequence 2: CGCACGG
Scores: match = 1; mismatch = -1; each gap character = -2.

Question:
Find a maximum-scoring global alignment. Use linear gap penalties, including terminal gaps. Preserve the order of both input sequences; use '-' for gaps and no columns containing two gaps.

Return:
A JSON object with integer "score" and strings "alignment_1" and "alignment_2". Any optimal alignment is acceptable; the stored reference is one representative.
```


**Stored reference final answer**

```json
{
  "alignment_1": "CG-ACGG",
  "alignment_2": "CGCACGG",
  "score": 4
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "alignment_1": "CG-ACGG",
  "alignment_2": "CGCACGG",
  "score": 4
}
```


**Original public explanation (verbatim)**

```text
The problem requires finding a maximum-scoring global alignment using the Needleman-Wunsch algorithm with linear gap penalties. The scoring scheme is match=1, mismatch=-1, gap=-2. Sequence 1 (CGACGG) has length 6, and Sequence 2 (CGCACGG) has length 7. A dynamic programming matrix was constructed where each cell S[i][j] represents the optimal score for aligning the first i characters of Sequence 1 with the first j characters of Sequence 2. The recurrence relation considers diagonal (match/mismatch), vertical (gap in Sequence 2), and horizontal (gap in Sequence 1) transitions. The final score at S[6][7] is 4. Traceback from this cell yields the alignment: Sequence 1 'CG-ACGG' and Sequence 2 'CGCACGG'. This alignment contains 6 matches (score +6) and 1 gap (score -2), resulting in a total score of 4. This is the maximum possible score given the constraints and scoring parameters.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| true | correct | correct | mostly incorrect | mostly incorrect |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "human_review",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "incorrect",
  "final_explanation_classification": "mostly incorrect",
  "independent_aggregation_inputs": {
    "human": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_a": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "complete_valid_human_precedence",
  "requires_manual_adjudication": false,
  "rule": "1"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-A1 | RE | Correct | Correct | Correct |
| RE-A2 | RE | Correct | Correct | Correct |
| RE-A3 | RE | Correct | Correct | Correct |
| RE-A4 | RE | Correct | Correct | Mostly incorrect |
| VC-A1 | VC | Correct | Correct | Correct |
| VC-A2 | VC | Correct | Correct | Correct |
| VC-A3 | VC | Correct | Correct | Correct |
| VC-A4 | VC | Correct | Correct | Correct |
| VC-A5 | VC | Correct | Correct | Correct |

**human: existing justifications (verbatim)**

`RE-A4` (RE; Mostly incorrect):

```text
Die Erklärung beschreibt Bedeutung der DP-Zellen und die drei möglichen Übergangsarten. Es fehlt jedoch ein konkreter  DP-Zwischenschritt. Der berichtete Endwert S[6][7] = 4 und die Rechnung mit sechs Matches und einem Gap zeigen das Ergebnis, aber nicht ausreichend.
```


**Quantitative finding illustrated**

This case shows that exact ordinal judge agreement can disagree with the operational human reference. The human RE-A4 coverage judgment supplies the final label under the authorized priority rule. Agreement is not an independent validation of scientific correctness; the human review is itself an assessment, not an error-free gold standard.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 233](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 510, judge_b 511, human 512); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 93](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/qwen3.5-122b/full/blocks/09/responses.jsonl line 3](../../runs/qwen3.5-122b/full/blocks/09/responses.jsonl).

## Case 6 — Ordinal judge disagreement resolved by a valid human assessment

**Model:** GPT-OSS-120B (`gpt-oss:120b`); **original task:** `alignment-0cd14e9383e9de5e`; **category:** Global alignment. **Human sampling:** additional targeted.

**Original question (verbatim)**

```text
Given:
Two DNA sequences:
Sequence 1: TTCTCTGG
Sequence 2: TTTCTGG
Scores: match = 1; mismatch = -1; each gap character = -2.

Question:
Find a maximum-scoring global alignment. Use linear gap penalties, including terminal gaps. Preserve the order of both input sequences; use '-' for gaps and no columns containing two gaps.

Return:
A JSON object with integer "score" and strings "alignment_1" and "alignment_2". Any optimal alignment is acceptable; the stored reference is one representative.
```


**Stored reference final answer**

```json
{
  "alignment_1": "TTCTCTGG",
  "alignment_2": "TT-TCTGG",
  "score": 5
}
```


**Original candidate final-answer object (values preserved)**

```json
{
  "alignment_1": "TTCTCTGG",
  "alignment_2": "TT-TCTGG",
  "score": 5
}
```


**Original public explanation (verbatim)**

```text
Using Needleman-Wunsch dynamic programming with match=+1, mismatch=-1 and a linear gap penalty of -2 (including terminal gaps), the optimal global alignment score for TTCTCTGG and TTTCTGG is 5. The DP matrix yields a maximum score of 5 at the bottom‑right cell. A traceback that follows the optimal choices gives the alignment:
S1: TTCTCTGG
S2: TT-TCTGG
This alignment has seven matches (7 × +1) and one gap (1 × -2), for a total score of 7‑2 = 5, which is maximal.
```


| Deterministic answer correctness | Judge A | Judge B | Human | Final adjudicated explanation |
|---|---|---|---|---|
| true | mostly incorrect | correct | mostly incorrect | mostly incorrect |

**Adjudication provenance**

```json
{
  "adjudicated": true,
  "adjudication_source": "human_review",
  "authority": {
    "authorized_after_independent_reviews_before_performance_analysis": true,
    "policy_version": "1.0",
    "request_path": "results/reports/adjudication_v1/evidence/request.txt",
    "request_sha256": "5700d224fc2e89078e9790e1d8563fb37f878ac7c05209077e56dc763bca447f"
  },
  "final_binary_classification": "incorrect",
  "final_explanation_classification": "mostly incorrect",
  "independent_aggregation_inputs": {
    "human": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_a": {
      "complete": true,
      "label": "mostly incorrect",
      "present": true,
      "valid": true
    },
    "judge_b": {
      "complete": true,
      "label": "correct",
      "present": true,
      "valid": true
    }
  },
  "policy_version": "1.0",
  "pre_adjudication_status": "awaiting_adjudication",
  "reason": "complete_valid_human_precedence",
  "requires_manual_adjudication": false,
  "rule": "1"
}
```


**Existing criterion assessments**

RE = Required Elements and VC = Validity Constraints in the frozen Scientific Evaluation Prompt (catalog categories `required_element` and `validity_constraint`). RE assesses explanatory coverage/verifiability; VC assesses explicit scientific claims. These remain independent. The table preserves every criterion rating; existing non-Correct/non-Not-applicable justifications follow. Full original justifications and evidence quotes for all ratings are in the selection manifest.

| Criterion | Dimension | Judge A | Judge B | Human |
|---|---|---|---|---|
| RE-A1 | RE | Mostly correct | Correct | Correct |
| RE-A2 | RE | Correct | Correct | Correct |
| RE-A3 | RE | Correct | Correct | Correct |
| RE-A4 | RE | Mostly incorrect | Correct | Mostly incorrect |
| VC-A1 | VC | Correct | Correct | Correct |
| VC-A2 | VC | Correct | Correct | Correct |
| VC-A3 | VC | Correct | Correct | Correct |
| VC-A4 | VC | Correct | Correct | Correct |
| VC-A5 | VC | Correct | Correct | Not applicable |

**judge_a: existing justifications (verbatim)**

`RE-A1` (RE; Mostly correct):

```text
The explanation demonstrates an end-to-end alignment with gaps. It leaves the general requirement to cover both complete sequences in their original order implicit.
```


Stored evidence quotation:

```text
S1: TTCTCTGG
S2: TT-TCTGG
```


`RE-A4` (RE; Mostly incorrect):

```text
The explanation names a suitable algorithm and reports a terminal result. It omits a predecessor calculation, bound, or other intermediate evidence supporting optimality.
```


Stored evidence quotation:

```text
The DP matrix yields a maximum score of 5 at the bottom‑right cell
```


**human: existing justifications (verbatim)**

`RE-A4` (RE; Mostly incorrect):

```text
NNeedleman–Wunsch und erhaltener Traceback werden genannt. 
Es fehlen jedoch konkrete DP-Zwischenschritte oder ein anderer überprüfbarer Nachweis.
```


**Quantitative finding illustrated**

This case shows ordinal disagreement resolved by human precedence rather than voting or preference for one judge. The existing RE-A4 optimality-evidence assessment determines the human aggregate; the independent judge records remain intact.

**Original frozen records**

[results/reviews/consolidated/adjudicated_v2/responses.jsonl line 82](../../reviews/consolidated/adjudicated_v2/responses.jsonl); [results/reviews/consolidated/v1/analysis/reviews.jsonl](../../reviews/consolidated/v1/analysis/reviews.jsonl) (review lines judge_a 175, judge_b 176, human 177); [results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl line 82](../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl); [results/runs/gpt-oss-120b/full/prompt2/blocks/08/responses.jsonl line 2](../../runs/gpt-oss-120b/full/prompt2/blocks/08/responses.jsonl).

## Global Alignment assessment distributions

The following are counts of **existing independent ratings**, pooled over models and separated by assessor. Human primary and additional targeted cohorts remain separate; neither is a consensus criterion rating. Not applicable is shown separately and excluded from applicable denominators. The complete all-eligible and correct-answer-only distributions for all nine alignment criteria are in [alignment_ratings.json](alignment_ratings.json).

| Population | Assessor/cohort | Responses | Criterion | Correct | Mostly correct | Mostly incorrect | Incorrect | Missing | Not applicable |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| all_eligible_alignment | judge_a | 46 | RE-A4 | 19 | 14 | 13 | 0 | 0 | 0 |
| all_eligible_alignment | judge_b | 46 | RE-A4 | 42 | 3 | 1 | 0 | 0 | 0 |
| all_eligible_alignment | human_primary | 4 | RE-A4 | 2 | 0 | 2 | 0 | 0 | 0 |
| all_eligible_alignment | human_targeted | 23 | RE-A4 | 3 | 1 | 19 | 0 | 0 | 0 |
| correct_answer_eligible_alignment | judge_a | 45 | RE-A4 | 19 | 13 | 13 | 0 | 0 | 0 |
| correct_answer_eligible_alignment | judge_b | 45 | RE-A4 | 41 | 3 | 1 | 0 | 0 | 0 |
| correct_answer_eligible_alignment | human_primary | 4 | RE-A4 | 2 | 0 | 2 | 0 | 0 | 0 |
| correct_answer_eligible_alignment | human_targeted | 23 | RE-A4 | 3 | 1 | 19 | 0 | 0 | 0 |



| Correct-answer alignment population | VC applicable ratings | VC Incorrect | VC Not applicable |
|---|---:|---:|---:|
| judge_a | 222 | 1 | 3 |
| judge_b | 224 | 2 | 1 |
| human_primary | 19 | 0 | 1 |
| human_targeted | 95 | 0 | 20 |



**Unchanged quantitative alignment results**

| Model | CAEER | Strict CAEER |
|---|---:|---:|
| All models (response-level micro-average) | 23/45 (51.11%) | 1/45 (2.22%) |
| GPT-OSS-120B | 16/20 (80.00%) | 0/20 (0.00%) |
| Qwen3.5-122B | 7/18 (38.89%) | 1/18 (5.56%) |
| Qwen3.5-9B | 0/7 (0.00%) | 0/7 (0.00%) |



Rubric v2.0 aggregates Incorrect or RE Missing to Incorrect, then RE Mostly incorrect, then RE Mostly correct, then Correct, with completeness guards and neutral Not applicable. Thus a Mostly incorrect RE coverage rating can enter broad CAEER without entering Strict CAEER. This is distinct from a VC Incorrect scientific-error rating. The two metrics share their correct-answer denominator. The assessor-specific distributions and case justifications describe the recorded pattern; they do not create a causal attribution, new error labels or a compulsory canonical DP trace. Equivalent valid optimality justifications and alternative optimal alignments remain acceptable.

## Preservation and scope

The frozen baseline integrity gate passed before selection. All cited frozen source bytes and the existing analysis outputs are checked again in the preparation verification receipt. Full source locations and SHA256 values are retained in the selection manifest. Questions/explanations were character-compared with original stored public fields. No private reasoning was copied or reconstructed. Original assessments, including disagreements and existing wording, remain unchanged. No case is evidence of prevalence or model superiority.

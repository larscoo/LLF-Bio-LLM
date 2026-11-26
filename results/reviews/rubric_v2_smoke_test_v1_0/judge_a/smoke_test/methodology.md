# Authoritative Rubric v2.0 methodology

Verbatim scientific methodology cells from the frozen authoritative workbook follow. Historical pilot provenance and analysis-only metric text are not evaluation inputs.

## RE – scope (Methodik!B4)

Coverage / completeness of necessary explanation components, including task-specific application. Do not judge scientific truth in RE; that belongs to VC.

## RE Correct (Methodik!B5)

Necessary concept, operation or reasoning step is sufficiently and specifically explained, even if its execution is scientifically wrong (then VC Incorrect).

## RE Mostly correct (Methodik!B6)

The required explanatory element is substantially covered and understandable, but some minor details or supporting steps are missing. Scientific or computational correctness is assessed separately under VC.

## RE Mostly incorrect (Methodik!B7)

Key explanatory elements are missing or are so inadequate that the rationale cannot be reliably understood.

## RE Incorrect (Methodik!B8)

Reserved for an explicit replacement of the required explanatory element by a categorically different, inappropriate type of reasoning. Do not use for a correctly covered but computationally wrong operation; score VC Incorrect instead. Rare; adjudicate.

## RE Missing (Methodik!B9)

Necessary explanatory element is absent or cannot be assessed; leads to INCORRECT in aggregation.

## VC – scope (Methodik!B10)

Scientific and computational validity ONLY of checkable operations, intermediate values and substantive claims actually contained in the explanation.

## VC Correct (Methodik!B11)

A relevant, explicit and independently verifiable claim or operation is scientifically correct.

## VC Incorrect (Methodik!B12)

An explicit, independently demonstrable scientific, mathematical or logical error is present.

## Not applicable (Methodik!B13)

The criterion is not applicable to the task instance, or the explanation does not contain an explicit, independently verifiable claim or operation relevant to the criterion. No scientific or computational error may be inferred solely from the absence of such a claim. Missing required explanatory content is assessed separately under RE. 
Task instance does not meet the applicability condition; excluded from coverage and validity aggregation.

## Answer independence (Methodik!B14)

Do not use incorrect final answer, or mismatch between answer and explanation, as sole evidence of an explanation error. Do not re-score bare restatements of final answer.

## Claims / arithmetic (Methodik!B15)

Verify explicitly shown codons, windows, edge lists, numerical sums and logical statements against task input and independently computed evidence.

## Incorrect (Methodik!B17)

At least one VC Incorrect, RE Incorrect, or RE Missing.

## Mostly incorrect (Methodik!B18)

 At least one RE Mostly incorrect, provided no criterion triggers Incorrect.

## Mostly correct (Methodik!B19)

At least one RE Mostly correct, provided no criterion triggers Incorrect or Mostly incorrect.

## Correct (Methodik!B20)

All applicable RE criteria are Correct and no VC criterion is Incorrect.

## No status (Methodik!B21)

At least one criterion remains unrated, no matching criteria exist, or no evaluable classification can be established. An overall explanation classification is assigned only after all associated criteria have been evaluated. If any criterion remains unrated, the overall status is no status, regardless of the ratings already assigned. Once all criteria have been evaluated, the defined aggregation precedence applies.

## Review policy (Methodik!B23)

/

## Acceptance policy (Methodik!B25)

Never penalize model explanation for evaluator failing to accept an alternative optimal alignment.

## RE Incorrect nuance (Methodik!B27)

Using shared label names does not imply identical meaning. RE Correct means coverage, VC Correct means scientific correctness.

## Verifiability principle (Methodik!B29)

An explanation must provide sufficient task-specific information for an independent reviewer to verify the reasoning. No particular presentation format, level of verbosity, or canonical sequence of intermediate steps is required when an equivalent scientifically valid justification is provided.

The workbook's generic Not applicable cell is interpreted together with the unchanged authoritative scientific prompt, which explicitly restricts explanation-dependent claim absence to VC. Missing RE content never makes an applicable RE inapplicable.

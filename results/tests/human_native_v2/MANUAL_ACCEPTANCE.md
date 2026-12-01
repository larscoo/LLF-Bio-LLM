# Native Excel acceptance — refined synthetic workbook

Use only this disposable package: **57 artificial responses, seven categories,
21 artificial tasks, three fake identities and 378 unscored criterion rows**.
No biological evaluation or human gold labels are represented. Do not distribute
`synthetic_private/`; it contains only the fake mapping and test provenance.
Share the workbook and its matching `Human_Review_Synthetic_References.html`.
The previous native_v1 package is preserved and is not a layout-2 import source.

Save a fresh `.xlsm` working copy before manual edits. Record Excel build,
operating system, shared-storage configuration, date and observed pass/fail for
each item. The successful opening of the earlier workbook does not verify this
revised file or native calculation/shared editing.

1. **Open without repair:** six original sheet names/order, original visibility,
   no recovery/removed-record warning. A normal macro trust prompt is separate
   from repair; keep the intended security policy.
2. **Template appearance:** criterion sheets contain only A:K. Main A:I contains
   category, Review-ID, difficulty, question, explanation, classification, review
   status, Human Reviewer and task note. No JSON, model, original task ID,
   separate candidate answer/correctness or technical metadata columns remain.
   Difficulty is blank because the synthetic fixture does not supply it.
3. **VBA and navigation:** VBA remains present. The regeneration button at its
   inherited position remains disabled; never run `KriterienAktualisieren`
   manually. Click main B Review-ID to reach the first matching criterion; click
   criterion B to return to its response. Criterion B sheet remains empty except
   headers. No sheets were renamed or hidden.
4. **Filter:** use A category filters on the main and primary criterion sheets.
   Clear filters to recover 57 responses/378 criteria. Do not sort/move rows.
   Main freezes the header/A:D at E2; criteria retain the original D2 pane.
5. **Scientific references/applicability:** open the public HTML reference in a
   browser and search the complete Review-ID. Inspect task input, conventions,
   scientific evidence, any verification details and each criterion's task
   applicability. Both artificial true/false conditional cases occur. These
   fixtures are not biological gold evidence. No private mapping is needed.
6. **Dropdowns:** RE G offers Correct, Mostly correct, Mostly incorrect,
   Incorrect, Missing, Not applicable. VC G offers Correct, Incorrect,
   Not applicable. J offers ja/in progress/nein. Main G uses the existing
   open/in progress/reviewed list. H is the fixed category reviewer assignment;
   changing it must fail trusted import.
7. **Conditional formatting:** exercise every applicable RE/VC status, including
   neutral Not applicable. Check first/last rows, and confirm Mostly correct
   does not also trigger Correct. The F aggregate labels use the corresponding
   template colors. Blank/no status is not a completed assessment.
8. **Live aggregation/progress:** initial F is `no status`. On one response fill
   all task-applicable criteria Correct, all inapplicable criteria Not applicable,
   nonempty H justifications and J=ja. Expect `correct`. Set an applicable RE to
   Mostly correct, Mostly incorrect, Missing and Incorrect to test precedence.
   Clearing any status must yield `no status`, even if another error exists:
   this is the unchanged template blank-first rule. Overview B2=57, initial
   B9=0/B10=378/B12=57. Checked J and main G=reviewed update the original overview
   progress fields; no redundant per-response progress column exists.
9. **Notes and uncertainty:** ordinary criterion notes stay in K. For an explicit
   unresolved rating leave G blank, justify in H, and choose J=in progress/nein.
   Import must preserve an incomplete review. For applicability uncertainty add
   `Applicability: unresolved` in K. Additional flags may use
   `Manual review: rubric conflict; reference conflict`. RE Incorrect is always
   flagged. No one enters JSON or technical reason codes.
10. **Task errors/checks:** optionally enter the plain-text blocks below in main
    I. Import must preserve original notes and the separate scientific arrays.
    Malformed declared blocks must be reported as invalid, not discarded.
11. **Shared editing:** in the intended shared environment have two test editors
    change different assigned categories; synchronize, reopen and check both
    edits, all notes, VBA and formulas. Record the actual supported behavior.
    Native XLSM coauthoring support is not established programmatically.
12. **Save/close/reopen:** retain XLSM, confirm no repair warning, macros,
    dropdowns, conditional formatting, IDs, assignments, notes and links survive.
    Change a score after reopening and confirm calculation updates.
13. **Trusted import:** use the command below on the saved native working copy.
    A fully completed fixture should give 57 valid/complete and zero invalid,
    missing or duplicates. A fully populated fixture with one deliberately
    unresolved rating should give 56 complete/1 incomplete, zero invalid.
    Never fill missing ratings automatically. Identical semantic reimports must
    fail duplicate protection. Unblinding needs its own explicit authorization.

Optional task note (actual line breaks):

```text
Additional error: Synthetic independently recorded error
Evidence: Synthetic explicit claim
Independent verification: Synthetic independent check

Calculation: Synthetic arithmetic check
Tool: manual test
Input: 1+1
Result: 2
```

To avoid typing 378 test ratings, create a fresh synthetic positive-control
working copy **before** editing it:

```sh
python3 -B results/tests/human_native_v2/complete_for_test.py
```

The helper refuses existing working files and actual candidate identities. It
does not preserve edits made in a different copy. Open that new working copy in
Excel, perform the manual checks, save, close and reopen before importing:

```sh
python3 -B -m llm_experiments.human_review import \
  --private results/tests/human_native_v2/synthetic_private \
  --workbook results/tests/human_native_v2/manual/Completed_Synthetic.xlsm \
  --finalized --output results/tests/human_native_v2/manual/import_01
```

Inspect validation_report.json, human_reviews.jsonl, invalid_records.jsonl and
the exact archived submitted.xlsm. Use fresh output destinations. Keep all ledger
receipts; do not bypass duplicate protection. Do not transfer any test ratings
to study workbooks or run unblinding on actual observations.

Known inherited limitations: Methodik retains the authoritative template's
historical Run-2 introduction verbatim; this package contains no Run-2 output.
The helper `_Kriterien_Vorlage` retains the source's original visibility and
narrow default column widths. Use Kriterienbewertung A for assessment. The VBA
binary retains static template author/environment metadata. Inputs and formulas
are immutable on import; preserve files/errors if native saving changes them.

The manifest pins code/template/rubric/prompt hashes. After code changes, create
a fresh fixture rather than patching hashes. Reproduce into an unused directory:

```sh
python3 -B results/tests/human_native_v1/prepare_synthetic.py \
  --output results/tests/human_native_v3
```

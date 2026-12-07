# Native acceptance of consolidated masters

The corrected **human input** has passed native acceptance and programmatic
revalidation. This separate check covers the three subsequently extended masters.

Create disposable copies named `Master_01_Native.xlsm`, `Master_02_Native.xlsm`
and `Master_03_Native.xlsm` in a separate test directory. Preserve the published
masters and their hashes; do not save native tests over the originals.

For each copy:

1. Open without repair/recovery warnings. Confirm nine sheets, original task IDs,
   questions, explanations and final-answer correctness remain available.
2. Filter A/B/Human criterion sheets by task/category and inspect rows near both
   ends. Imported criteria are intentionally protected against editing. Confirm
   full filter coverage, readable notes, and correct RE/VC options.
3. Inspect the added human result/reviewer/eligibility/population fields, the
   `Prüfnotizen` evidence and the pending `Adjudikation` worksheet. Confirm main N
   and adjudicated decisions are blank. No scientific edits are required.
4. Recalculate. Compare G/J and human Q, plus binary V/W/X, against the corresponding
   response records in `analysis/responses.jsonl`. Programmatic caches already
   agree for all 420 rows; native calculation of the extended masters remains to
   be confirmed. Existing Übersicht statistics are outside this technical test.
5. Confirm the former regeneration button is inactive. **Do not run regeneration
   on production files or deliberately unprotect canonical sheets.** If testing
   the retained macro's guard, do so only on the disposable copy and confirm
   protected scientific cells are unchanged after its refusal.
6. Save as XLSM, close, reopen and confirm no warnings and retained sheets,
   formulas, notes, controls and assessments. Preserve the exact saved copy and
   report its path for read-only comparison to the published baseline.

Native serialization may change packaging/VBA metadata; compare saved copies
before declaring acceptance. Do not repair a warning, regenerate assessments or
update old receipt hashes to force a pass. A separately versioned receipt is
required to register accepted native/adjudication changes. Repeat consolidation
intentionally refuses to overwrite later researcher edits.

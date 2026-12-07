# Native Excel acceptance of the final corrected workbook

Open:

`results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected.xlsm`

1. Confirm it opens in native Microsoft Excel **without repair or recovery
   warnings**. If a warning appears, stop and preserve the file and recovery log.
2. Check the expected nine `Not applicable` cells on **Kriterienbewertung A**:
   G91, G98, G112, G126, G129, G133, G136, G175 and G178. No rating edits are
   required. Check one RE and VC dropdown, conditional colors, review-ID
   navigation, retained macros, reviewer assignments and existing notes.
   VC dropdowns must contain only Correct, Incorrect and Not applicable.
3. Recalculate in Excel. Confirm the explanation classifications display.
   Use **Save As**, retaining the macro-enabled `.xlsm` format, with this exact
   fresh filename in the **same directory**:

   `Human_Review_Corrected_Native.xlsm`

4. Close and reopen that saved copy. Confirm no warnings and that ratings,
   notes, dropdowns, macros and classifications remain intact. Do not modify
   scientific ratings, erase notes or overwrite either preserved baseline.
5. Confirm the successful check and provide the saved copy at the exact path:

   `results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm`

The saved copy must then pass the existing strict native integrity and Human
Assessment Contract v1.1 checks. The revalidation command, from the repository
root and using a fresh output destination, is:

```sh
python3 -B -m llm_experiments.human_amendment stage \
  --private results/reviews/private/human \
  --workbook results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm \
  --output results/reports/review_consolidation_v1/native_corrected_v1
```

Expected: 75 complete valid responses, 542 criteria, no incomplete, invalid,
missing or duplicate records, and unchanged classifications. Compare all human
inputs with the corrected baseline, not only the summary counts. Preserve both
saved-file and baseline hashes. Native VBA serialization must satisfy the
existing equivalence policy; unexpected differences must stop processing.

No finalized import, unblinding or master update occurs before confirmation and
successful revalidation. Afterwards the existing researcher authorization is
sufficient to resume consolidation without another scientific approval.

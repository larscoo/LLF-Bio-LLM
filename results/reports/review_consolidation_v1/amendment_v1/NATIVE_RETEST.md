# Native Excel check of the normalized copy

Open this exact new recovery workbook (the original completed workbook is evidence
and must not be edited):

`results/reports/review_consolidation_v1/amendment_v1/Human_Review_Normalized.xlsm`

1. Use **Save As** to a fresh separate macro-enabled `.xlsm` copy before editing.
   Do not overwrite either original or the normalized baseline.
2. Confirm Excel opens without recovery/repair warnings. If a warning appears,
   stop and preserve both file and recovery log. Do not accept a repair as a pass.
3. Confirm all 75 responses, 542 ratings, existing H/I/K text, J controls, fixed
   reviewers, notes and reviewed workflow states remain present. H/I may be blank
   for every status, including Incorrect.
4. Check one RE and one VC dropdown, including formerly wrong VC cells G200,
   G245 and G398 on Kriterienbewertung A. VC allows only Correct, Incorrect and
   Not applicable. Check conditional colors, review-ID navigation and macros in
   accordance with normal trusted-file settings. Do not disable security controls
   to conceal a problem.
5. The nine applicability cells listed in applicability_actions.tsv require an
   explicit researcher/reviewer decision. Do not silently correct or adjudicate
   them for the purpose of making the test pass. Record approved changes in the
   separately saved copy and preserve its new hash.
6. Recalculate using Excel, save, close and reopen. Confirm no repair warning,
   preserved macros/notes/dropdowns and visible aggregation. Save the separate
   completed copy and report its exact path.
7. Re-run staging below using a **fresh** output directory. No receipt is created:

```sh
python3 -B -m llm_experiments.human_amendment stage \
  --private results/reviews/private/human \
  --workbook /absolute/path/to/separately_saved_copy.xlsm \
  --output results/reports/review_consolidation_v1/native_recheck_v1
```

The importer retains the original strict integrity checks. Any unexpected native
save difference must be investigated; this procedure does not authorize further
normalization, altered scientific rules or bypasses. Finalized import requires
75 valid complete records, no applicability errors and no missing/duplicate
records. Do not run finalized import or actual unblinding while conflicts remain.

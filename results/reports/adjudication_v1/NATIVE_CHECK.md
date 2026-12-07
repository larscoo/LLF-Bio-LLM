# Final native Excel acceptance — all three adjudicated masters

The simplified layout pilot passed researcher-confirmed native acceptance and
independent saved-copy revalidation. This final round is required because N now
contains the newly authorized adjudication formulas. Do not overwrite any issued
workbook, previous master or existing receipt. No further scientific approval is
required; these checks are the native acceptance gate explicitly requested.

| Open issued workbook | Save As in the same directory |
|---|---|
| `Master_GPT_OSS_120B.xlsm` | `Master_GPT_OSS_120B_Native.xlsm` |
| `Master_Qwen35_122B.xlsm` | `Master_Qwen35_122B_Native.xlsm` |
| `Master_Qwen35_9B.xlsm` | `Master_Qwen35_9B_Native.xlsm` |

Directory: `results/reports/adjudication_v1/workbooks/`.

1. Open each issued XLSM without repair/recovery warnings. If Excel warns, stop
   and preserve the exact file and recovery log. Do not count a repaired copy as
   an acceptance pass.
2. Inspect all nine worksheets, original order/visibility, main A–U (21 columns),
   N header **Finale Bewertung**, original G/J/Q independent classifications,
   dropdowns, filtering and conditional formatting. The imported criterion sheets
   remain protected. Do not change scientific assessments, reviewer notes,
   eligibility, source inputs, sheet structures or protections.
3. Recalculate and verify N and Adjudikation J retain their classifications; check
   excluded responses have blank N and `ineligible_response` provenance. Existing
   independent G/J/Q values must remain unchanged. No new scientific judgments
   or adjudication decisions should be entered during this compatibility test.
4. Save As the separate `*_Native.xlsm` filename above, preserving XLSM. Close and
   reopen each actual saved copy without warnings. Preserve the issued originals.
5. Report whether all three open/recalculate/save/reopen checks passed and leave
   the actual saved files in this directory for programmatic revalidation.

The following existing read-only verifier creates a **fresh** receipt for each
actual saved copy; use Python with openpyxl available (the bundled workspace
runtime used for the automated checks includes it). Run from the repository root:

```sh
python3 -m llm_experiments.master_native results/reports/adjudication_v1/workbooks/Master_GPT_OSS_120B_Native.xlsm results/reports/adjudication_v1/workbooks/Master_GPT_OSS_120B.xlsm --final --report results/reports/adjudication_v1/native_01.json
python3 -m llm_experiments.master_native results/reports/adjudication_v1/workbooks/Master_Qwen35_122B_Native.xlsm results/reports/adjudication_v1/workbooks/Master_Qwen35_122B.xlsm --final --report results/reports/adjudication_v1/native_02.json
python3 -m llm_experiments.master_native results/reports/adjudication_v1/workbooks/Master_Qwen35_9B_Native.xlsm results/reports/adjudication_v1/workbooks/Master_Qwen35_9B.xlsm --final --report results/reports/adjudication_v1/native_03.json
```

The verifier checks immutable scientific cells and cached independent/final labels,
expanded shared-formula equivalence, effective controls and formatting, base/cell
styles, numeric cell order, namespaces, sheet identities/targets, macro assignments,
content types and strict VBA logical-stream equivalence. Relationship-ID relabeling
and equivalent native VBA container serialization are distinguished from changes
to scientific inputs or executable code. Unknown changes must be investigated.
Native overview recalculation caches are not used for scientific analysis here.

After all three actual native copies pass, finalize the intended model-specific
paths in REPORT.md with a new hash-bound publication receipt, preserving previous
workbooks and historical registries. Do not overwrite old hashes or publish on the
basis of programmatic or preview checks alone.

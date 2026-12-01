# Synthetic Human Review: native Excel acceptance

**Disposable test only.** Open `Human_Review_Synthetic.xlsm`: 57 artificial
responses, 21 synthetic original task IDs, three synthetic candidate identities,
seven task categories and 378 unscored criterion rows. Every original task has
two or three distinct response review IDs. The identities are mixed within each
category and omitted from the reviewer-facing workbook.

Inputs, explanations, judge fixtures, applicability flags and private associations
are entirely synthetic. The real authoritative rubric/prompt/template are reused
unchanged. These structural fixtures are **not biologically meaningful tasks**.
The 15%/none settings in the synthetic manifest are test parameters, not decisions
for the main study. There is no actual response mapping or real judge result here.

Keep `synthetic_private/` intact: it contains only synthetic import metadata and
an immutable issued copy. Make a working copy with **Save As**, retaining `.xlsm`,
for example `manual/Completed_Synthetic.xlsm`. Do not edit the issued private copy,
sort/move rows, regenerate criteria, or transfer test ratings to study workbooks.

Record Excel version/build, operating system, storage location, test date and
pass/fail evidence for these checks:

1. [ ] **Open:** no repair/recovery dialog or removed-record warning. Six original
   sheet names remain. A normal macro-security prompt is distinct from corruption;
   follow the intended local trust policy, not a global security relaxation.
2. [ ] **VBA/navigation:** VBA project and `KriterienSync` module are retained.
   The inherited regeneration button is intentionally inactive: do **not** run
   `KriterienAktualisieren` manually. In `Aufgaben & Antworten`, an O-column link
   must reach the matching Review-ID in `Kriterienbewertung A`. B stays empty.
3. [ ] **Filter:** filter column A by each category on both working sheets; clear
   filters and recover all 57 responses/378 criterion rows. Freeze panes retain
   headers and IDs. Repeated original task IDs in main C have different B IDs.
4. [ ] **Dropdowns/applicability:** RE G offers Correct, Mostly correct, Mostly
   incorrect, Incorrect, Missing, Not applicable; VC G offers only Correct,
   Incorrect, Not applicable. Check J, L, M and N dropdowns. M is for VC only,
   blank for RE. Artificial conditional cases ending `-0` are inapplicable;
   corresponding motif cases ending `-1` exercise overlap relevance. Use the
   reference/applicability data in main J:L, not biological inference from dummy
   inputs. Wrong applicability/status combinations must be rejected at import.
5. [ ] **Colors:** test each current status on representative RE/VC rows. Exact
   statuses receive distinct intended colors; Not applicable is neutral. Mostly
   correct must not accidentally match Correct. Verify the first and last rows.
6. [ ] **Aggregation:** filter one response by its opaque Review-ID. Initially
   main G is `no status`. Set every applicable criterion to Correct and each
   inapplicable one to Not applicable: expect `correct`. Change one applicable
   RE to Mostly correct, Mostly incorrect, then Missing: expect the corresponding
   mostly-correct, mostly-incorrect, then incorrect result. Correct spelling of
   displayed aggregate labels uses lowercase words. With another error still
   present, clearing any score must yield `no status` (the existing blank-first
   rule). Restore coherent ratings after testing. Flags do not override labels.
7. [ ] **Assignment/progress:** main I and criterion P show the assigned synthetic
   reviewer consistently within a category. Mark criterion J `ja`: main M must
   increase from 0 toward 1 and overview's checked count must update. Completing
   all scores removes that response from the no-status count. H supports open,
   in progress and reviewed. Do not replace configured reviewer names.
8. [ ] **Shared editing:** on the intended shared storage, have two test editors
   update different assigned categories/rows. Verify both edits after sync and
   reopening, with no lost fields, macro removal or unexpected conflicts. Record
   whether simultaneous editing is supported by that exact Excel/storage setup;
   it has not been established by the Python checks.
9. [ ] **Save/reopen:** save as `.xlsm`, close Excel and reopen the working copy.
   Ratings, notes, dropdowns, colors, links, VBA and assignments persist. Change a
   score again and confirm aggregation/progress update without manual repair.
10. [ ] **Trusted import:** run the command below on the saved working copy. For a
    fully completed fixture expect 57 valid, 57 complete, zero invalid/missing/
    duplicates. A deliberately unresolved assessment is valid/incomplete with
    `no status` when its justification, completion indicator and reason flags
    satisfy the existing contract. Unfilled responses must be reported as missing
    or invalid, not silently scored. The exact submitted workbook is archived.

## Synthetic assessment entries and import

For a valid resolved row supply G status, H nonempty synthetic justification,
J `ja`, and VC M `present`, `absent` or `not_task_applicable` consistently with
status/reference applicability. RE M stays blank. A convenient literal I quote
is `Synthetic explicit claim`; Incorrect requires literal evidence. RE Incorrect
also requires N `ja` and O `re_incorrect`.

For an intentional unresolved row: leave G blank, explain the synthetic uncertainty
in H, set J `in progress`, N `ja`, O `unresolved_assessment`; VC M must be
`unresolved`. An unresolved L additionally needs `unresolved_applicability`.
Ordinary reviewer notes belong in K. Main N optionally records task-level errors
and calculations as the existing review-schema JSON object.

Run from the repository root, after saving/closing the working copy:

```bash
python3 -B -m llm_experiments.human_review import \
  --private results/tests/human_native_v1/synthetic_private \
  --workbook results/tests/human_native_v1/manual/Completed_Synthetic.xlsm \
  --finalized \
  --output results/tests/human_native_v1/manual/import_01
```

Inspect `validation_report.json`, `human_reviews.jsonl`, `invalid_records.jsonl`
and the archived `submitted.xlsm` in that fresh import directory. A second import
of identical assessments must be refused even under a new output directory.
Never delete/alter receipts to bypass this. No unblinding or main-study import is
needed for native acceptance.

If entering 378 rows manually is impractical, this optional **synthetic-only**
positive-control helper creates a fully populated fresh working copy. Run it
*before* manual testing that copy: it uses the immutable issued fixture and does
not preserve edits in another working file. It never fills study assessments.

```bash
python3 -B - <<'PY'
from pathlib import Path
from tests.test_human_review import complete_submission
base = Path('results/tests/human_native_v1')
destination = base / 'manual/Completed_Synthetic.xlsm'
if destination.exists():
    raise FileExistsError('Preserve existing manual work; choose a fresh path.')
destination.parent.mkdir(parents=True, exist_ok=True)
complete_submission(base / 'synthetic_private', destination)
PY
```

Open that copy in native Excel, perform representative edits and save/reopen it
**before** importing. This exercises native round-trip behavior; a helper-only
import does not prove native compatibility. Initial fully filled helper ratings
are test fixtures, not scientific human judgments.

## Known limits and preservation

- Native Excel opening, execution, calculation, coauthoring and save/reopen are
  unverified until these manual checks are performed. Programmatic checks passed.
- Shared editing depends on the actual Excel/storage environment. Do not infer
  coauthoring support from the file format or a successful local open.
- Original sheet names and VBA bytes are retained for compatibility. A is the
  sole assessment sheet; the extra fields are not supported by the old sync macro.
- The inherited Methodik introduction still mentions a historical Run-2 pilot.
  That wording comes from the unchanged template; this test contains no Run-2
  responses or assessments. Use this checklist for the synthetic acceptance scope.
- Import checks immutable inputs and formulas strictly. If Excel changes their
  representation and import fails, preserve both files and the error; do not
  rewrite metadata, relax validators or round-trip the file through another writer.
- Synthetic metadata freezes the current template, rubric, prompt and validator
  code hashes. If those change, create a fresh test package; do not patch hashes.
- The test randomization key and fake identities are disposable and not secret.
  Never reuse this package, mapping or known key in the main evaluation.
- Long reference/input cells may need Excel's formula bar or expanded row height.

`verification.json` records structural checks and the successful 57/57 temporary
synthetic import control. That control used a scratch copy of metadata; this
package's own import ledger remains unused for your manual acceptance test.
All existing scientific artifacts and final-distribution paths were left intact.

Reproduce into a **fresh** directory with the same test key and inputs:

```bash
python3 -B results/tests/human_native_v1/prepare_synthetic.py \
  --output results/tests/human_native_v2
```

> Final status (2026-12-07): **EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR
> SCIENTIFIC ANALYSIS**. All three final native workbooks passed actual saved-copy
> revalidation and exact-byte publication. Current authority/checksums are in
> [final report](../results/reports/freeze_v1/REPORT.md) and
> [baseline manifest](../results/reviews/consolidated/freeze_v1/dataset.v1.json).
> Scientific analysis remains on hold pending the approved statistical plan.
> Earlier pending-native descriptions below are preserved historical context.

> Current authorized extension (2026-12-07): response-level automated adjudication
> is implemented and all three final candidates are staged. Native acceptance and
> saved-copy revalidation of these final versions remain pending. See
> [adjudication policy](review_adjudication.md) and
> [current report](../results/reports/adjudication_v1/REPORT.md).
> The historical pre-adjudication baseline described below remains unchanged.

# Consolidated independent reviews

The historical consolidated baseline is recorded under
`results/reports/review_consolidation_v1/final_v1/`. The three original model
master paths contain the consolidated XLSM files. Immutable original backups,
hash-bound registry, source imports and the received native human workbook remain
available. The registry is `results/reviews/consolidated/v1/workbooks.v1.json`.

## Scientific boundary

Judge A, Judge B and human criterion assessments remain independent. Columns
G:K retain canonical statuses, justifications, quotations, checked indicators and
notes. Additional criterion columns retain manual flags, reasons, reviewer and
source identity. `Prüfnotizen` preserves additional scientific errors, independent
calculations and human task notes verbatim. The source JSONL retains all fields.

Human Assessment Contract v1.1 permits empty criterion H/I, including Incorrect.
The exact nine authorized applicability corrections are preserved in the
corrections manifest. No other scientific rating was changed. LLM judge contracts,
the frozen rubric and deterministic aggregation remain unchanged.

The current shared generator uses **presentation revision 1.1: exactly A–U** on
`Aufgaben & Antworten`. A–O retain the original fields and formulas; P–U contain
the original final answer, independent human classification, human review status,
human reviewer, explanation eligibility and exclusion reason. H/K/I/L identify
the judge workflow and reviewers; M retains its ordinal agreement definition.
N remains unfilled in the preserved pre-adjudication baseline. In the new staged
adjudicated masters it is renamed **Finale Bewertung** and contains the authorized
final-classification formula; all four frozen labels and original G/J/Q remain.
The old stray model-column status dropdown is removed. No consensus was computed in the preserved baseline; the explicitly authorized
response-level policy is documented separately in review_adjudication.md.

V–AT are physically absent from new generated main sheets, with no hidden
replacement columns. Binary/criterion disagreement, selection membership, flags,
provenance and other internal fields remain in authoritative JSONL/private
manifests and the existing criterion/note/adjudication records. These scientific
sources are not changed. No worksheet is added or removed from the nine-sheet
consolidated structure. The historical first build with P–AT remains preserved.

Only the new Qwen3.5-122B pilot has this layout:
`results/reports/review_consolidation_v1/layout_v1/Pilot_Qwen35_122B_AU.xlsm`.
The previous pilots and all published masters remain unchanged. The simplified
pilot has now passed researcher-confirmed native acceptance and actual saved-copy
revalidation. The remaining two simplified bases have been generated, and all three
adjudicated candidates now require their own final native gate in
`results/reports/adjudication_v1/NATIVE_CHECK.md`. No final master is published yet.

Excluded responses have no fabricated assessments. Unselected human records have
state `not_selected`, null labels and no criterion rows. Unresolved reviews have
state `reviewed_unresolved` and no ordinal/binary classification. The legacy G/J
formula display `no status` is an unavailable-result marker, not an extra
scientific rating. JSONL uses explicit states and nulls rather than ambiguous
blanks.

## Master safeguards and native Excel

The original six sheet identities/code names, VBA binary, style/theme bytes,
methodology, hidden criterion source, defined names and original formula
definitions are retained. Rubric wording/conditions on populated A/B rows are
synchronized to the frozen v2.0 catalog. Current RE/VC dropdowns, corresponding
conditional formatting and full-range filters cover every populated criterion.
New human/note/adjudication sheets have unique sheet IDs and no cloned VBA code
names. Macro code has not been edited or executed.

The regeneration drawing button remains disarmed. In the simplified pilot, the
same inactive object is placed below the data at A143, inside the A–U layout. Imported A/B/Human criterion sheets are protected with default locked
styles. The retained synchronization macro has no Unprotect or UI-only bypass;
its ClearContents operation therefore cannot overwrite protected assessments.
Protection is an accidental-edit safeguard, not encryption. Do not unprotect or
manually regenerate canonical sheets. The now-approved response-level adjudication policy uses the existing
Adjudikation sheet and main N field; independent criteria remain unchanged.

The researcher confirmed successful native acceptance of the corrected human
input. All 75 cached native classifications and all input values passed strict
programmatic checks. This does **not** certify the subsequently extended masters.
Their native opening, recalculation, filtering, protection and save/reopen require
the separate checklist in the final report. Test disposable native copies; do
not overwrite the archived published baseline during acceptance.

Existing overview statistics formulas are retained with unevaluated caches.
This task did not run them or compute scientific performance metrics. Read-only
previews used a disposable values-only projection to avoid evaluating those
formulas. Programmatic classification caches are not native Excel calculation
evidence.

## Analysis-ready files and populations

`results/reviews/consolidated/v1/analysis/` contains:

- `responses.jsonl`: 420 original responses, eligibility, completion metadata,
  original question/answer/explanation, stored answer correctness, independent
  review states/results, selection flags and provenance.
- `reviews.jsonl`: 779 unchanged independent review records and deterministic
  aggregation, with reviewer identity and source binding.
- `criteria.jsonl`: 5,122 criterion assessments with source-qualified keys.
- `validation_10.jsonl`: the 38-response representative population, separately
  identifiable for later validation analyses.
- `targeted.jsonl`: targeted human cases. Membership can overlap the 10% sample;
  do not pool this targeted population into representative validation analyses.
- `responses.tsv`: flat Excel-ready convenience view. Import free text as TEXT.
  JSONL is authoritative for nested values, explicit nulls and original types.
- `manifest.json`: counts, interpretation and file hashes.

The optional 15% extension is inactive. Original 10% and targeted membership are
preserved; no redraw or pooling occurred. Independent judge/human classifications
are distinct from confirmed/adjudicated classifications, which remain null.
These records support later approved analyses; no rates, kappa, confusion matrix,
CAEER or scientific conclusion is produced during consolidation.

Study-level limitation: LLM assistance was used during parts of human evaluation.
Which individual assessments were influenced is unknown; no attribution is
inferred. Human results are not automatically adjudicated ground truth.

## Verification and repeat execution

```sh
python3 -B -m llm_experiments.review_consolidation verify
```

This is read-only and remains tied to the historical dataset's exact implementation
hash. The authorized serializer and presentation revisions intentionally differ
from that old code binding; the old seal is not rewritten or bypassed. The exact
old code is archived, and the new pilot's lineage is verified explicitly in
`native_recovery_v1/implementation.v2.json` and `layout_v1/implementation.v1.json`,
with its unchanged scientific sources recorded separately. Thus the historical
verifier can refuse the current implementation hash; this is not an invalid
scientific import. The publication registry still binds the unchanged published
hashes and exact original backups. Repeated publication verifies existing output and does not append rows.
Any subsequent researcher/native/adjudication change causes refusal without
overwriting it. Such work requires a separately versioned receipt/registry update,
not changing old checksums to silence validation.

The original `human_review_v2` loader is pinned by execution evidence and remains
byte-identical. The new `human_review_v3` loader retains all six-import, execution,
eligibility, scientific source, sample and receipt checks, and resolves the exact
frozen original master through the registered immutable backup after publication.
It refuses unregistered/current/backup changes. This preserves reproducibility
without modifying the frozen experiment or historical execution index. Historical
source-preservation tests now verify the same expected original bytes through
that explicit registry when a master has an authorized consolidated replacement.
All other changed sources still fail.

## Final native publication and immutable baseline

All three final native masters are published at their authenticated model-specific
paths with no regeneration. The successor publication registry is
`results/reviews/consolidated/freeze_v1/workbooks.v1.json`. It binds exact accepted
bytes, all native receipts, researcher authority and the unchanged preceding
registry. The final source resolver retains strict original-source hashes through
both registered backup generations. Later researcher edits and changed evidence
still fail closed; repeat publication is read-only.

The original pre-adjudication scientific baseline remains separate and unchanged.
The final `freeze_v1/dataset.v1.json` binds original response/eligibility records,
independent reviews, selection/manifests, contract/corrections, pre-adjudication
exports, adjudication policy/exports, final masters and acceptance evidence.
Historical code/report/master bindings that now have authorized successors point
to their exact preserved bytes through explicit resolution records. Old manifests
and receipts have not been rewritten. The current read-only verify command checks
this final baseline; its earlier implementation-hash limitation is historical.

All 409 regression tests and 37 targeted tests passed after final publication.
No aggregation/adjudication/scientific rule was changed during freezing. No
analysis metric or new inference was run; await the approved statistical plan.

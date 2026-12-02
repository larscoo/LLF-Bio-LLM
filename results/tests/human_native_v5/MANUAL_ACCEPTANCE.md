# Native Excel acceptance — synthetic only

Use `Human_Review_Synthetic.xlsm`; save copies, preserve issuance. It has 14 fictional responses, two per original task, all seven categories and 92 criterion rows. Seven companion responses and 85 criterion rows have **programmatic synthetic** baseline ratings. Seven target criteria are deliberately blank for manual entry. `programmatic_complete.xlsm` is a separate automated control, never evidence of manual native acceptance.

## Open and inspect

1. Open in native Microsoft Excel. Confirm no repair/recovery warning. Do not invoke KriterienAktualisieren; the button is disabled. Use filters and Review-ID links, not sorting or row regeneration.
2. Confirm all six original sheet names, A:K criterion columns, fixed synthetic reviewer fields, notes, overview/progress and matching HTML reference resource. Filter each of the seven categories. Select both an RE and VC status cell: RE offers six statuses; VC offers only Correct, Incorrect, Not applicable. In particular check the first transcription VC rows.
3. Do not paste whole rows or formats. Enter dropdown values or Paste Special → Values into the specified editable fields only. The importer independently checks every populated dropdown and all criterion statuses.

## Seven manual entries for the successful finalization control

Locate each complete Review-ID below. In Kriterienbewertung A set G=Status, H=justification, I=literal quotation, J=Geprüft?. Use the exact text in the table and `ja`. In Aufgaben & Antworten set the indicated row’s G to `reviewed`. Supporting fields are required even for Correct and Not applicable. Existing programmatic Not applicable rows remain unchanged. They exercise artificial task applicability, not a biological judgment.

| Category | Review-ID | Main row | Criterion / row | G status | H justification | I quotation | J | Expected F label |
|---|---|---:|---|---|---|---|---|---|
| transkription | HR-ecdde07377a890763e67155296b9a982 | 2 | RE-T1 / 2 | Correct | Synthetic acceptance rating Correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | correct |
| hamming | HR-9fec8f7073521c15aee90cf16ec8603e | 5 | RE-H1 / 19 | Mostly correct | Synthetic acceptance rating Mostly correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | mostly correct |
| translation | HR-bca8b3774f48f8de38ba07a656850401 | 7 | RE-TR1 / 31 | Mostly incorrect | Synthetic acceptance rating Mostly incorrect; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | mostly incorrect |
| motivsuche | HR-b3d9b910aa4201f652133222af3c67c3 | 8 | VC-M1 / 41 | Incorrect | Synthetic acceptance rating Incorrect; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | incorrect |
| alignment | HR-315d5b08e500ef68e4f26c6ed5512841 | 11 | RE-A1 / 61 | Missing | Synthetic acceptance rating Missing; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | incorrect |
| phylo_distanz | HR-af3210ab6ee73e143c4f7191b61cc941 | 12 | RE-PD1 / 70 | Correct | Synthetic acceptance rating Correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | correct |
| phylo_verwandtschaft | HR-6805d131d98a8d03e6134149d28312b0 | 14 | RE-PV1 / 82 | Correct | Synthetic acceptance rating Correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | correct |

## Notes and additional-error control

For the phylo_verwandtschaft target, optionally enter `Optional synthetic reviewer note.` in criterion K. In that response’s task-level Reviewer-Notiz (main I), paste the following plain text. It is an expressly artificial test error. It stays separate from the unchanged criterion-only aggregate, which remains correct:

```text
Additional error: Synthetic additional-error control only
Evidence: Synthetic explicit claim
Independent verification: This is a deliberately declared fictional test error, not a study finding.

Calculation: Synthetic verification control
Tool: manual synthetic fixture
Input: 1 + 1
Result: 2
```

## Optional partial/unresolved test — use a separate copy

Before completing everything, save a separate Partial.xlsm. Leaving an untouched target blank is unassessed/invalid because its required supporting fields are missing. To test a **valid unresolved** phylo_distanz assessment, fill H and I from the table, leave G blank, select J=`in progress`, enter K=`Manual review: unresolved assessment`, and set that task’s workflow G=`in progress`. Its aggregate is no status. Other completed responses retain their labels. Stage this copy without finalization. Do not call it the complete positive control.

```sh
python3 -B -m llm_experiments.human_native stage \
  --private results/tests/human_native_v5/synthetic_private \
  --workbook results/tests/human_native_v5/Partial.xlsm \
  --output results/tests/human_native_v5/native_partial_stage
```

For successful finalization, return to a separate completed copy, fill all seven targets exactly as above, set all workflows to reviewed, and remove the unresolved K marker if used. Check all four ordinal classifications and the existing Not applicable cells and colors. Blank or unresolved ratings must not silently become Correct.

## Native save/reopen and trusted import

Save As `Human_Review_Synthetic_Completed.xlsm` in this test directory, retaining macros. Close Excel, reopen that saved file, confirm no warning and unchanged dropdowns, links, notes, colors, statuses, formulas and progress. All 14 responses must then be structurally complete; the seven fully programmatic companions remain clearly programmatic. Native save/reopen and VBA validation must pass before claiming native acceptance. Shared editing is a separate test: use a disposable shared copy, have two synthetic reviewers enter distinct editable cells, synchronize, reopen and verify neither entry was lost. Do not claim coauthoring compatibility without performing it.

```sh
python3 -B -m llm_experiments.human_native import \
  --private results/tests/human_native_v5/synthetic_private \
  --workbook results/tests/human_native_v5/Human_Review_Synthetic_Completed.xlsm \
  --output results/tests/human_native_v5/native_complete_import --finalized
```

Use fresh output destinations. Expected complete-control import: 14 valid/complete, 92 criteria, zero invalid/missing/duplicate. Native VBA differences are accepted only under the pinned narrow stream/security equivalence policy; a source or compiled-cache change fails. This command preserves the exact submitted bytes. Do not bypass a failure.

A repeated semantic snapshot must be rejected even after saving under another filename; do not remove ledger receipts. Unblinding is a distinct explicit authorization. Do not unblind actual study records. For this synthetic package only, after reviewing a clean import and explicitly authorizing the test:

```sh
python3 -B -m llm_experiments.human_review unblind \
  --private results/tests/human_native_v5/synthetic_private \
  --imported results/tests/human_native_v5/native_complete_import \
  --output results/tests/human_native_v5/native_synthetic_unblinded --authorized
```

The initial package’s private ledger is empty. Automated control imports used temporary synthetic private copies. No manually entered values were fabricated or copied from prior workbooks. No native Excel acceptance, final production generation or real reviewer assignment is declared by generating this package.

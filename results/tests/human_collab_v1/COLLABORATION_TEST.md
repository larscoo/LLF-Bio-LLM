# Three-reviewer OneDrive collaboration acceptance — synthetic only

**Production concurrent editing remains on hold.** This is a separate disposable fixture: 14 fictional responses, 92 criteria, 89 programmatic baseline criteria and three manual targets. It contains no actual candidate explanation, judge assessment or real response mapping. Do not use the production workbook for this test.

## Public test files

Copy only `Human_Collaboration.xlsm`, `Human_Collaboration_References.html` and this checklist into one disposable OneDrive test folder. Keep `synthetic_private/`, source code, controls and researcher validation outputs local. Share the same workbook with Luisa, Fabian and Lars; do not send separate workbook copies.

## Simultaneous trial

1. Each reviewer records their actual Excel environment (desktop/web, operating system, version/build), sign-in/coauthoring support and whether Sheet Views are available. Use intended production environments, not substitutes. Record the date/time and the single shared workbook name in a separate test record.
2. All three open that same XLSM at the same time. Confirm no repair/recovery or locked-file warning. Keep the XLSM format. Do not edit VBA or invoke criteria regeneration. Check six sheets, assigned reviewer fields, Review-ID links, reference HTML, dropdowns, conditional colors and progress.
3. If supported, try reviewer-specific Sheet Views (View → Sheet View → New), filtering only assigned categories. Excel support alone is insufficient: the downloaded workbook must also pass the unchanged importer. Named Sheet Views can introduce package parts outside the currently accepted native profile. Record any such rejection; never remove parts or waive a check to pass.
4. While all three sessions remain open, each reviewer fills their distinct target below. In Kriterienbewertung A, use G=status, H=justification, I=literal quote, J=`ja`, K=the distinct criterion note. On Aufgaben & Antworten, set the specified row’s G=`reviewed` and I=the distinct task note. All other 89 programmatic criterion records stay unchanged.

| Reviewer | Category | Review-ID | Criterion / row | Main row | G | H | I | J | K | Task I |
|---|---|---|---|---:|---|---|---|---|---|---|
| Luisa | transkription | HR-ecdde07377a890763e67155296b9a982 | RE-T1 / 2 | 2 | Correct | Synthetic acceptance rating Correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | Synthetic collaboration check: Luisa | Synthetic shared editing note: Luisa |
| Fabian | hamming | HR-9fec8f7073521c15aee90cf16ec8603e | RE-H1 / 19 | 5 | Mostly correct | Synthetic acceptance rating Mostly correct; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | Synthetic collaboration check: Fabian | Synthetic shared editing note: Fabian |
| Lars | alignment | HR-315d5b08e500ef68e4f26c6ed5512841 | RE-A1 / 61 | 11 | Missing | Synthetic acceptance rating Missing; this fictional case deliberately tests this rubric branch. | Synthetic explicit claim | ja | Synthetic collaboration check: Lars | Synthetic shared editing note: Lars |

5. Save/synchronize. Each reviewer verifies that the other two distinct notes/changes are visible after synchronization, without reviewing real scientific assessments. Do not overwrite conflicts or paste another reviewer’s rows.
6. All three close the shared file, allow synchronization to finish, reopen the same shared file and verify all three entries/notes survived. Confirm no conflicts, lost changes, repair warnings or format conversion. Recheck RE vs VC dropdowns, formulas, formatting, links, progress and macro retention. Never run regeneration as a macro test.
7. Record whether concurrent editing actually occurred, all three changes were retained, and all environments passed. Preserve screenshots/logs if problems occurred. A complete workbook alone does not prove concurrency.
8. Download the synchronized XLSM unchanged to `results/tests/human_collab_v1/Downloaded.xlsm`. Preserve its SHA256 before validation. Do not overwrite issuance or any prior download.

## Researcher validation — local synthetic package only

Check exact three-reviewer edits/notes, unchanged 89-row baseline, immutable inputs, typed rules, VBA and cached aggregation:

```sh
python3 -B -m llm_experiments.human_collaboration \
  --package results/tests/human_collab_v1 \
  --workbook results/tests/human_collab_v1/Downloaded.xlsm \
  --output results/tests/human_collab_v1/download_check.json
```

Stage with the existing adapter; staging never finalizes or writes an import receipt:

```sh
python3 -B -m llm_experiments.human_native stage \
  --private results/tests/human_collab_v1/synthetic_private \
  --workbook results/tests/human_collab_v1/Downloaded.xlsm \
  --output results/tests/human_collab_v1/download_stage
```

After the three entry targets and native checks are confirmed, explicitly finalize the synthetic test import:

```sh
python3 -B -m llm_experiments.human_native import \
  --private results/tests/human_collab_v1/synthetic_private \
  --workbook results/tests/human_collab_v1/Downloaded.xlsm \
  --output results/tests/human_collab_v1/download_import --finalized
```

Use fresh destinations. Expected: 14 valid complete reviews, 92 criteria, three exact named manual entries, 89 unchanged programmatic criteria, no missing/invalid/duplicate records and preserved notes. All 14 Excel-cached labels, where stored, must match deterministic aggregation. Duplicate-import protection remains in force. Do not unblind or modify production data during this test.

Complete `environment_evidence.template.json` as a separate new evidence file. The researcher must link it to the exact downloaded SHA256 and successful finalized import. The programmatic control used during preparation is not native/cloud evidence. No release is automatic from these commands: record the collaboration acceptance and its hashes before authorizing simultaneous production editing.

## Failure and sequential fallback

If simultaneous editing, Sheet Views, synchronization or import fails, stop; preserve the exact download, warnings and error report. Do not normalize/repair scientific inputs, remove parts, change macros, edit contracts or bypass validation. OneDrive collaboration remains unverified/blocked.

Proposed fallback: one reviewer at a time in the same shared workbook. Reviewer 1 edits only assigned cells, saves, waits for synchronization and closes Excel. The researcher confirms the synchronized state and hands editing to reviewer 2, then reviewer 3. Repeat the synthetic save/reopen/download/import check for this sequential workflow before approval. Keep one authoritative shared working workbook; no separate production workbooks or manual row merges.

## Platform notes and limits

Microsoft documents coauthoring for supported .xlsm environments and requires compatible clients/cloud storage. Excel for the web does not run VBA. Sheet Views require OneDrive/SharePoint support. The current importer deliberately accepts only the pinned package/native-save profile; added view or collaboration parts can be rejected. Actual three-client compatibility has not been tested by the agent.

- [Microsoft coauthoring](https://support.microsoft.com/en-us/excel/get-started/collaborate-on-excel-workbooks-at-the-same-time-with-co-authoring)
- [Microsoft Sheet Views](https://support.microsoft.com/en-us/excel/create-and-manage-sheet-views-in-excel)
- [VBA in Excel for the web](https://support.microsoft.com/en-us/excel/work-with-vba-macros-in-excel-for-the-web)

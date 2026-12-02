# Native Excel retest — v6, synthetic only

Native acceptance is **pending**. Passing automated tests does not establish
Microsoft Excel compatibility. Keep all v5 files unchanged.

1. Open **Human_Review_Synthetic.xlsm** in this directory using native Microsoft
   Excel. If Excel requests recovery, cancel and stop this acceptance attempt.
   Preserve the file; use only a separate copy for the diagnostic steps below.
2. Follow **MANUAL_ACCEPTANCE.md** in this directory. Its table specifies the
   unchanged seven manual targets, exact statuses, justifications, literal quotes,
   checked indicators and main-sheet review statuses. There are 14 fictional
   responses and 92 criterion rows; 85 rows are explicitly programmatic baseline
   controls. `programmatic_complete.xlsm` is an automated control, not the manual
   deliverable. Do not copy old sheets, row formats or dropdowns into v6.
3. Confirm RE cells offer six statuses and VC cells exactly three, including
   transcription VC-T1–VC-T3. Test navigation, filtering, notes, conditional
   formatting, progress and all four aggregate classifications. The checklist
   distinguishes optional partial/unresolved tests from the complete positive
   control. Preserve the disabled criteria-regeneration safeguard.
4. Save as **Human_Review_Synthetic_Completed.xlsm** in this v6 directory, retaining
   the macro-enabled format. Close Excel, reopen this new file and confirm there
   are no recovery/repair warnings. Check the entered fields and classifications
   survived. If shared editing is needed, test it separately on a disposable copy.
5. From the repository root, stage without finalizing:

   ```sh
   python3 -B -m llm_experiments.human_native stage \
     --private results/tests/human_native_v6/synthetic_private \
     --workbook results/tests/human_native_v6/Human_Review_Synthetic_Completed.xlsm \
     --output results/tests/human_native_v6/native_stage
   ```

   For the successful complete control expect 14 valid/complete reviews, 92
   criterion assessments and no invalid/missing/duplicate records. The deliberate
   partial control has a different expected result; see MANUAL_ACCEPTANCE.md.
   Never invent missing fields or change the compatibility contract to pass.
6. Only after completing the independent synthetic acceptance entries and
   confirming native save/reopen, perform the finalized trusted import:

   ```sh
   python3 -B -m llm_experiments.human_native import \
     --private results/tests/human_native_v6/synthetic_private \
     --workbook results/tests/human_native_v6/Human_Review_Synthetic_Completed.xlsm \
     --output results/tests/human_native_v6/native_import \
     --finalized
   ```

   Use fresh destinations. Duplicate imports must fail; do not edit the ledger.
   Finalization does not authorize unblinding. The separate explicitly authorized
   synthetic-only unblinding control is described in MANUAL_ACCEPTANCE.md.
7. Record Excel version/build, operating system, open/save/reopen observations,
   workbook SHA256 and exact import result in a separate acceptance record. Do not
   patch original manifest/contract flags. Production generation stays pending.

## Optional recovery log on a separate disposable copy

This is diagnostic only, not acceptance. A byte-identical v5 probe is already at
`results/reports/human_recovery_v6/recovery_probe_v5.xlsm`. The two untouched v5
originals and separate preservation copies are recorded in `preserved.json` in
that report directory.

1. Open **only the probe copy**. On the recovery question choose Yes. Do not use
   recovery on either v5 original or on the issued v6 acceptance workbook.
2. In Excel's repair/results dialog, select **View repair log**, the log hyperlink,
   or the equivalent displayed error-log link. Save the complete displayed XML
   log as `results/reports/human_recovery_v6/recovery_log_v5.xml`. If it opens in a
   browser or text editor, use Save As and retain XML/plain text, not a screenshot
   alone. The link supplies the actual temporary log location; do not assume a
   fixed macOS/Windows path.
3. Capture the warning and results dialog plus the Excel build. If Excel offers
   to save its recovered workbook, use a new name such as
   `results/reports/human_recovery_v6/recovered_probe_v5.xlsm`. Never replace the
   probe's input or a preservation copy. No recovered file is trusted for import.
4. If Excel supplies no log link, record that fact and the exact dialogs/build.
   Do not infer which records Excel removed. For any new v6 warning, preserve the
   failing bytes and repeat these steps using a separately named v6 probe/log.

The repository-supplied v5 Completed file is byte-identical to v5 issuance. It
contains **no saved additional manual entries** to migrate. All v5 synthetic
content, including prefilled controls, is retained in v6. If another file contains
saved manual entries, preserve/hash it and request a reviewed values-only
migration keyed by Review-ID and criterion ID. Do not paste whole sheets or relax
the importer; no general automatic migration of an unknown recovered file is
authorized or provided here.

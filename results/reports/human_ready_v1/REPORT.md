# Human evaluation technical readiness — 2026-12-02

**READY FOR NATIVE EXCEL ACCEPTANCE TEST.** The approved ordinal study policy is
recorded, the supplied native VBA serialization has a narrow equivalence policy,
typed dropdown/import guards are implemented, the three historical regressions
are explained and resolved without changing evidence, and a fresh disposable
synthetic package is prepared. Native Excel acceptance itself is **not passed or
claimed**. Final production generation and actual reviewer assignments remain
pending.

No original scientific artifact, authoritative template/rubric/prompt, actual
assessment, successful judge import or ledger receipt was changed. No model was
run, scientific adjudication performed, master workbook populated, final human
workbook or actual private human response mapping generated. Existing pre-task
uncommitted work is preserved. Study metrics were not calculated.

## Approved study decisions and workload

The explicit researcher decisions are recorded in
`llm_experiments/human_study.v1.json`, `docs/human_review.md` and the current section
of `docs/human_review_implementation.md`:

- Primary validation: existing stratified 10% sample, 38 responses.
- Ordinal disagreement selection, including binary disagreements, plus all
  mandatory manual cases; deduplicated total **75 responses / 542 criterion rows**.
- Secondary overlap disabled; primary assignment by whole task category.
- Blinding until independent finalization and separately explicit unblinding.
- Optional existing nested 15% sample: 57 validation responses, **91/645 overall**,
  with **16 responses / 103 rows added** under unchanged selection/reviewer policy.
- Extension depends on time and manual workload, not observed scientific metrics.
  Preserve the initial 10% population and distinct private selection memberships.

The provisional reviewer split is **35/40 responses and 291/251 rows initially**;
**39/52 responses and 321/324 rows extended**. `WORKLOAD.md` gives the whole-category
alternatives, trade-offs and full category totals. No names or allocation were
finalized. The final-assignment gate rejects the current null/unapproved names.
Counts come only from the pre-existing authenticated aggregate workload and
rubric lengths, not a new actual selection/mapping or outcome analysis.

## VBA root cause and exact integrity policy

The issued and native-saved `vbaProject.bin` files each contain 67,584 bytes, but
53,419 physical byte positions differ because the compound-file allocation was
rewritten. Their **18 logical stream names and object metadata agree**. Every
non-PROJECT stream (17 total) is byte-identical, including all eight module streams,
PROJECTwm, VBA/dir, _VBA_PROJECT and six __SRP caches. Equality of entire module
streams and unchanged module-directory offsets establishes unchanged compressed
source and embedded compiled/performance bytes without relying on a source-only
decompiler comparison. No VBA was executed.

The PROJECT stream differs only in its GUID and CMG/DPB/GC obfuscation. Those
fields decode respectively to the same protection state (00000000), no-password
marker (00) and visibility state (FF). The project-specific encoding key is derived
from the GUID; seed/key changes can therefore alter encoded bytes without changing
those states. This interpretation follows Microsoft's [MS-OVBA encryption and key
definition](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-ovba/1ad481e0-7df4-4cac-a9a4-9c29a1340123)
and [decryption algorithm](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-ovba/7e9d84fe-86e3-46d6-aaff-8388e72c0168).
All other PROJECT bytes, references, module names and workspace settings match.

CFB sector/directory allocation and storage timestamps differ. Such timestamps
are storage metadata under [MS-CFB directory-entry definitions](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/60fe8611-66c3-496b-b70d-a504c94c9ace).
The observed changes are **consistent with native reserialization**, an inference
from exact content comparison and the format definitions, not forensic proof of
the writer or support for arbitrary Excel transformations.

`llm_experiments/vba_integrity.py` permits only allocation/tree ordering, storage
timestamps, a valid PROJECT GUID and equivalently decoded protection fields.
It requires exact inventory/type/CLSID/state and exact bytes in every other
stream, including compiled caches. Although Microsoft describes these as
[version-dependent caches](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-ovba/26f8053a-61ed-4c6a-a5ef-8b9933b67ef5),
this policy deliberately does **not** ignore them. Source edits, compiled-cache
changes, additional/orphan objects, malformed/cyclic/overlapping allocation,
changed security state, project properties or references fail closed. The
bounded parser supports the observed CFB v3/512-byte-sector profile up to 16 MiB;
other profiles/recompilation require separate review, not a source-only exception.

`human_native.py` additionally verifies macro assignments, every named range,
code names, relationship/dependency graph, active content types, exact effective
validation/CF and immutable inputs/formulas. It rejects external content and
unexpected package parts; only observed calcChain/metadata serialization changes
are permitted. The criteria-regeneration button remains disarmed and all six
sheet names/states and approved A:K fields are retained.

The original pinned byte-exact adapter remains unchanged. Only after semantic
VBA proof, a temporary verification view substitutes the issued VBA so the
original immutable-cell/formula checker can be reused. No submitted file or sheet
is repaired or normalized. Trusted import archives the **exact original native
submission** and a hash-bound integrity proof. A fresh native-contract sidecar
pins this policy/code and the unchanged private manifest. Policy drift requires a
fresh issuance; old hashes are never patched to admit a file.

Detailed actual hashes and stream comparisons: `vba_audit.json`, `vba_streams.json`.
Observed SHA256s remain `da4d5771e4d329cc75023a115eefd90a43ed853d4d3777fb25ef350e5f5a6fe8`
(issued) and `4abf4a31ba26c9c4ae0691cf1c7e0b0cb6b7de1334541d0bc509d4a58c1ff79d`
(native). The old manually saved workbook remains byte-identical and is not
retroactively accepted as complete.

## Dropdown root cause and repair

The authoritative template has correct lists on all 46 criterion rows; the prior
generated layout-2 workbook is correct on all 378 populated rows. The native-saved
copy differs only at **Kriterienbewertung A!G5:G7 (VC-T1, VC-T2, VC-T3)**: those
three cells have an RE list and extra RE conditional rules. This locates the
change in the saved copy rather than the rubric/generator. The exact operation
that overwrote them is unrecorded; the evidence does not establish an Excel
serialization defect or a particular user action. The submitted copy was not
modified to conceal the discrepancy.

The fresh workbook reuses the verified generator and correct, disjoint dimension
lists: RE = Correct, Mostly correct, Mostly incorrect, Incorrect, Missing,
Not applicable; VC = Correct, Incorrect, Not applicable. The new independent audit
checks every populated criterion row (including the helper template), rejects
missing/overlapping/incorrect lists and verifies effective per-cell CF against
issuance, allowing equivalent native regrouping, revision UIDs and differential-
style numbering. An independent scientific validator rejects RE-only VC ratings
even if Excel validation was bypassed by pasting. No rating is converted to
Incorrect solely because a technical rule changed.

The old native file still fails the VC dropdown guard, now with the exact cell.
The fresh kit has 92 correct criterion rows plus 46 helper rows; B remains empty.
Use dropdowns or Paste Special Values, not whole-cell/row formatting. Correct
behavior after another actual native save/reopen must still be demonstrated.
Unresolved ratings retain null status, supporting justification and checked
in-progress/nein handling; blank/unassessed rows are not invented assessments.
Available cached classifications are compared with independent aggregation;
unavailable caches are reported, not called recalculation proof.

## Final synthetic acceptance package

**Use this final kit:**

- `results/tests/human_native_v5/Human_Review_Synthetic.xlsm`
- `results/tests/human_native_v5/Human_Review_Synthetic_References.html`
- `results/tests/human_native_v5/MANUAL_ACCEPTANCE.md`
- `results/tests/human_native_v5/synthetic_private/` (synthetic only; keep private)

The kit has **14 fictional responses**, two responses for each of seven original
synthetic tasks, two mixed fictional identities and **92 criterion rows**. All
responses to the same task share identical scientific reference/applicability
records. Real candidate explanations, judge assessments, actual sampling IDs and
actual human mappings are not used. Main questions visibly say synthetic
technical acceptance only.

To minimize manual effort, 85 criterion rows and seven companion responses are
explicitly **programmatic synthetic controls**. Seven designated target criteria
are blank for the researcher. The exact checklist gives full opaque Review-IDs,
main/criterion row numbers, status, justification, literal quotation, checked=ja,
reviewed workflow and expected label for each manual case. It covers all four
ordinal labels, existing Not applicable cases, Missing, optional valid unresolved
staging, notes, declared additional errors and independent checks. It separately
specifies a complete positive-control save/reopen/import and an optional
unfinalized partial test. Missing manual fields are never completed by software.

`programmatic_complete.xlsm` is a separately named automated control, **not native
or manually assessed evidence**. Its import was tested only with temporary
synthetic private copies; the delivered kit's ledger is empty. No manual-saved
Completed workbook is pre-created. Preliminary same-task development kits v3/v4
and their bytes are retained, but are superseded; use v5 only. The first kit's
pre-hardening policy source is retained as `native_policy_before_hardening.py`,
not enabled as a compatibility fallback.

The original six-sheet layout/styles/navigation/progress, original human-readable
fields, immutable reviewer assignment, notes, HTML reference binding and disabled
regeneration safeguard are reused. All six sheet views were rendered for
readability. The helper sheet keeps inherited narrow widths and Methodik retains
the authoritative historical Run-2 introduction verbatim; neither means the kit
contains actual Run-2 data. Previews are not native Excel, macro execution,
conditional-color or shared/coauthoring acceptance.

## Exact native procedure and successful-import criteria

Follow the kit's `MANUAL_ACCEPTANCE.md`: open with no repair warning; inspect
navigation, filters and dimension lists; enter seven G:H:I:J targets and main
workflow statuses; test notes/error/check blocks; save a separate Completed XLSM,
close and reopen. Do not run regeneration. Check classifications and progress in
native Excel. Use a separate Partial.xlsm for unassessed/unresolved staging.

```sh
python3 -B -m llm_experiments.human_native stage \
  --private results/tests/human_native_v5/synthetic_private \
  --workbook results/tests/human_native_v5/Partial.xlsm \
  --output results/tests/human_native_v5/native_partial_stage

python3 -B -m llm_experiments.human_native import \
  --private results/tests/human_native_v5/synthetic_private \
  --workbook results/tests/human_native_v5/Human_Review_Synthetic_Completed.xlsm \
  --output results/tests/human_native_v5/native_complete_import --finalized
```

Expected complete test: **14 valid/complete reviews, 92 criterion assessments,
zero invalid/missing/duplicate**. Staging creates no receipt or finalization claim.
A properly justified unresolved control remains valid incomplete with no status;
unassessed/unsupported records remain invalid and block unblinding. The native
import uses the same semantic snapshot and append-only receipt scheme as the
original importer, including duplicate rejection across both adapter routes and
across resaved ZIP representations.

Unblinding remains separate and explicitly `--authorized` via the original human
workflow; its exact synthetic-only command is in the checklist. It verifies
completed receipts, file hashes and technical validity. No unblinding was run on
actual study responses. Do not remove receipts to force another import. Shared
editing requires an additional actual two-client disposable-copy test; it is not
claimed from file inspection.

## Regression and historical integrity results

Final targeted native/security/workload checks: **12/12 pass** (`native_tests_v5.txt`).
The broader targeted regression ran **75 tests, all pass**. Final full regression:
**352 tests, all pass, no failures/errors/skips** (`full_regression_v5.txt`). Tests
cover legitimate observed native serialization, source/compiled/security/named-
range tampering, dimension lists and native regrouping, invalid VC statuses,
immutable inputs, complete/incomplete staging/import, cached aggregation, notes,
exact raw archive, cross-adapter duplicates, explicit finalization/unblinding,
blinding, incremental extension and preserved prior human ratings.

The existing metric unit tests used exclusively their synthetic fixtures as part
of the requested full suite. No CAEER, agreement, accuracy or other performance
metric was computed on study data; no study metric/report command was run.

The three previously failing checks are now explained and green:

1. Historical raw/receipt lookup used canonical 64-hex names, while the researcher-
   authorized Windows rename map shortened those preserved filenames. Every
   historical byte matches its original snapshot SHA256. Validators now run
   unchanged against a short temporary canonical-name copy resolved only through
   the existing map; the archived source is never renamed or normalized.
2. Archived inventory differed for the same documented aliases plus one Finder
   .DS_Store. Snapshot matching now resolves exact documented aliases, rejects
   unknown/missing/changed scientific files, and explicitly reports the incidental
   Finder metadata with its hash instead of silently incorporating or deleting it.
3. The initial-distribution test demanded empty output directories after completed
   runs. It now checks unchanged scientific sources and hashes of current output
   inventories before/after validation, refuses overwriting the distribution,
   and verifies an empty synthetic fixture remains empty. Completed legitimate
   outputs are preserved rather than labelled a generation defect.

No historical manifests, scientific evidence, rename map, test baseline or
protected record was rewritten to make tests pass. `history_audit.json` documents
resolution. There is no remaining known regression failure from this suite.
The full test commands are in `test_commands.txt`.

## Execution metadata and remaining final-generation gates

Execution evidence was already processed in `main_exec_v2`; it was verified again,
not reimported. The supplement-aware six-import gate recognizes **all six sessions
and 352 eligible responses**. Judge A evidence is supplied completed-run TOML
records consistent with Sol/High; Judge B Astra/High with unchanged settings is
explicit researcher confirmation supported by post-completion screenshots.
Independent full-run verification is not claimed. Missing identifiers, runtime
logs, timestamps, build versions and environments remain qualified as in
`main_exec_v2/EXECUTION.md`; no confirmations were fabricated. Original metadata
and receipts remain unchanged.

Remaining gates before final blinded production generation:

1. Researcher performs the new **native Excel save/close/reopen and trusted import
   acceptance**, including macro retention, dropdowns, cache/display consistency
   and required supporting fields. Shared/coauthoring behavior must be tested if
   required for the intended collaboration mode.
2. Researcher explicitly approves final named category reviewer assignments after
   considering the provisional split/alternatives. Optional reviewer overlap stays
   disabled. Ordinal selection itself is already approved and is not re-requested.
3. Preserve the supplied execution-evidence qualifications and record final
   experimental acceptance explicitly when the researcher considers requirements
   satisfied. A configuration gate or passing unit suite is not that declaration.

Compiled-cache or unreviewed serialization changes outside the narrow native
profile continue to block import pending investigation. No bypass is provided.
The native contract's false acceptance flag records issuance state; do not patch
it or old metadata after testing. Preserve a separate acceptance record and the
exact native submission/import proof.

**Final state: READY FOR NATIVE EXCEL ACCEPTANCE TEST.** Final production workbook,
actual private mapping, master transfer, scientific adjudication and study metrics
remain unperformed and unauthorized in this task.

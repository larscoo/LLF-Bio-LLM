# Native Excel master recovery — Qwen3.5-122B pilot

2026-12-07. **Root cause identified and shared serializer corrected. The single
Qwen3.5-122B pilot passes programmatic validation; native Excel acceptance is
pending.** The GPT-OSS-120B and Qwen3.5-9B masters have not been regenerated.
All original, incompatible and Excel-repaired evidence remains unchanged.

## Native failure evidence and worksheet identity

The researcher reports recovery warnings for all three consolidated masters.
The supplied actual Excel recovery log reports:

> Removed Records: Cell information from /xl/worksheets/sheet4.xml part

The exact XML excerpt is archived as `evidence/recovery_log.xml`, with its source
request and hash. A separately stored original log file was not found in the
repository, Desktop or Downloads search. The archive is explicitly the
researcher-provided excerpt, not a claimed independently captured raw log.

The separately saved diagnostic workbook was located at:

`results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0_Excel_Repaired_Diagnostic.xlsm`

It is archived as `evidence/repaired_02.xlsm`. It is **diagnostic only**, never a
scientific source or an import destination. `preserved.v1.json` records exact
source/archive SHA256 values for it, all three incompatible masters, and all three
original pre-consolidation masters.

Resolution through workbook declarations and relationships, independently of
worksheet order, establishes the affected sheet:

| Property | Actual value |
|---|---|
| Worksheet name | Aufgaben & Antworten |
| Worksheet ID | 4 |
| Relationship ID | rId4 |
| Relationship target | worksheets/sheet4.xml |
| Resolved package part | xl/worksheets/sheet4.xml |
| VBA code name | Sheet3 |

All three Qwen3.5-122B versions resolve consistently. See
`worksheet_identity.json` for the original, incompatible and repaired identities.

## Exact root cause and affected cells

The shared `_cell()` writer in `llm_experiments/review_consolidation.py` used
`ET.SubElement` when a requested cell did not already exist. That appended it to
the end of the row. The native-saved originals omit blank H/I/K/L cells in rows
9–141. Populating these fields after later existing columns therefore serialized
lower-numbered columns out of order.

For example, the defective row 9 was stored in this physical order:

`A9 B9 C9 D9 E9 F9 G9 J9 M9 O9 H9 I9 K9 L9 P9 ... AT9`

H/I/K/L must occur in numeric column order between G/J/M. Excel discarded those
later encountered lower-column cells. A monotonic scan predicts **exactly the
same 532 removed addresses** found in the actual repaired diagnostic workbook:

| Exact range | Field | Removed cells |
|---|---|---:|
| H9:H141 | Review-Status (A) | 133 |
| I9:I141 | Reviewer (A) | 133 |
| K9:K141 | Review-Status (B) | 133 |
| L9:L141 | Reviewer (B) | 133 |
| **Total** | | **532** |

Of these, **508 held nonempty values**; 24 were empty fields on excluded rows.
They are the judge workflow/reviewer fields populated during consolidation.
No original question, explanation, final-answer or formula cell was removed.
This does not make the repaired workbook authoritative: provenance/workflow
information was lost and must be restored from the validated scientific sources.

`affected_cells.tsv` lists every address, original task ID, field, original value,
type and repaired absence. `affected_cells.json` groups identical cases.
`cell_inventory.json` preserves full cell representations; `repair_differences.json`
contains exact before/repaired differences.

The incompatible sheet has 133 unordered rows. The original and repaired versions
have none. No duplicate cell references, row/reference mismatches, invalid style
indices, invalid shared-string references or malformed inline-string type
representations were found in the affected worksheet. Existing package/XML and
namespace checks remain applicable; this is not complete external OOXML XSD
certification.

Native serialization also physically changed 839 formula representations. Expanding
shared-formula anchors and followers shows **all 1,260 formula cells retain the
same formulas**, with no removed/added formula cells or mathematical differences.
Existing cell values/caches on retained cells also match. Shared-formula grouping
and index changes are ordinary serialization differences, not the repair cause.
`formula_semantics.json` records this distinction without evaluating any formula.
No speculative VBA, validation, style, calculation-rule or namespace repair was
introduced.

## Why earlier checks missed it

XML well-formedness/namespace checks do not enforce physical cell ordering.
The worksheet element-order tool checks top-level worksheet records, not the
numeric ordering of cells inside each row. The semantic reader builds dictionaries
keyed by cell address, preserving H/I/K/L values while discarding their physical
sequence. Canonical comparisons therefore passed. The previous typed-reader
smoke check inspected sheet inventory and task-ID coverage, not this sparse-cell
storage invariant.

Earlier consolidation fixtures used only seven tasks (worksheet rows 2–8), so
they never exercised the later sparse-row reviewer fields. The stronger input
guard additionally exposed ordering in unsaved raw template-population fixtures;
those synthetic INPUT fixtures now model ordered native-saved originals without
changing any values. Output is never normalized by the tests: it must pass as
generated. A nine-task case explicitly exercises omitted H/I/K/L on row 9.

The previous 377 passing tests never established native Excel acceptance. The
researcher's failure overrides the earlier programmatic-readiness claim; all
previous reports remain unchanged historical evidence.

## Minimal implementation correction

`_cell()` now inserts a missing cell before the next higher-numbered column,
using numeric Excel column indices, including the Z/AA boundary. Existing cells
retain their position, style, formula attributes and content. No value is deleted
or inferred. The accepted surrounding-namespace/macro-preserving row infrastructure
remains in use.

A focused `validate_cell_storage()` gate now checks every worksheet's strictly
increasing rows/cells, unique references, valid Excel addresses and row associations,
both on the trusted original and on the generated master before semantic validation.
All existing scientific, immutable-input, VBA, formula, dropdown and formatting
checks remain in force.

The exact previous implementation and test fixture are archived as
`evidence/consolidation_before.py` and `evidence/tests_before.py`.
`implementation.v2.json` hash-binds the explicit researcher authorization, prior
code and corrected code. Old manifests/seals were not rewritten to endorse the
new serializer. In particular, the old dataset seal retains its original code
binding; the archived original verifies it. The old v1 `verify` command's
implementation-hash difference is expected until a separately versioned final
recovery publication is accepted. No unrelated integrity exception was added.
All scientific import/export bindings were independently checked unchanged.

## Corrected pilot and reconciliation

Pilot:

`results/reports/review_consolidation_v1/native_recovery_v1/Pilot_Qwen35_122B.xlsm`

| Artifact | SHA256 |
|---|---|
| Native-compatible original Qwen3.5-122B master | d45c48f951d13319158dad3153e729e280c6cf01de7876e30e2175a9feef7176 |
| Preserved incompatible consolidated master | 30b20cd1aa6b0b91a40f6de46a0c1b17842c3c3324b7086b1d3b6404022c650f |
| Corrected pilot | e68dd8741380d00e9648686faf88250ec8a30f1850a17728c3837de9b2bc1b63 |

The pilot was freshly rebuilt from the authenticated original and validated
consolidated records, not from Excel's repaired output. Source imports, receipts,
unblinding associations, analysis hashes and original response hashes were checked;
no import or scientific review was repeated.

| Check | Result |
|---|---:|
| Original candidate responses | 140 |
| Eligible / excluded | 133 / 7 |
| Judge reviews / criterion assessments | 266 / 1,740 |
| Associated human reviews / criterion assessments | 24 / 169 |
| Changed scientific assessments | 0 |
| Changed deterministic classifications | 0 |
| Confirmed explanation classifications populated | 0 |

**Only `xl/worksheets/sheet4.xml` differs in the uncompressed package. Within it,
only physical cell sibling order differs.** Every cell attribute, type, style,
value, formula and cache remains identical to the incompatible consolidation.
All other worksheet contents, VBA, workbook controls, metadata and package parts
are byte-identical. All nine sheets are also semantically identical under the
existing reader. See `pilot_storage_proof.json` and `pilot_validation.json`.

The pilot passes the new storage guard, the existing scientific comparisons,
namespace/ZIP checks, worksheet element-order/error-cache checks and read-only
typed workbook loading. These are programmatic results, not native acceptance.
There has been no visual redesign or change to rendering dependencies.

## Tests and required next gate

All **382 full regression tests passed**, including the five new sparse-cell
tests. Exact targeted/full results and commands are in `tests.json` and logs.
Regression controls cover missing middle columns, Z/AA ordering, retained formula
attributes, a complete nine-task consolidation, reproduction of the old append
bug despite identical semantic dictionaries, duplicate cells and row mismatches.
The new guard also rejects all three preserved incompatible masters; the other
two were checked read-only and have not been regenerated.

Follow [NATIVE_PILOT_CHECK.md](NATIVE_PILOT_CHECK.md). Native pilot opening,
recalculation, save/close/reopen and actual saved-copy programmatic revalidation
remain mandatory. Neither the repaired diagnostic nor passing tests substitutes
for that gate.

Save the accepted native copy as `Pilot_Qwen35_122B_Native.xlsm` in this same
directory and provide the confirmation. Until that copy passes revalidation,
**do not regenerate or publish either remaining master**. Existing incompatible
production files and all original scientific exports remain preserved. No
adjudication, scientific-rule change or scientific performance calculation occurred.

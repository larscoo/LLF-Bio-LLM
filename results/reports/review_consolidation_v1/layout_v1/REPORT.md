# Simplified consolidated master — presentation revision 1.1

Date: 2026-12-07. Authority: byte-preserved researcher request in
`evidence/researcher_request.txt`. This changes presentation only.

## Result and acceptance gate

New versioned Qwen3.5-122B pilot:
`results/reports/review_consolidation_v1/layout_v1/Pilot_Qwen35_122B_AU.xlsm`.

`Aufgaben & Antworten` contains exactly the requested 21 headers A–U. No V–AT
cells, column definitions, hidden replacement fields or new sheets remain.
Dimension is A1:U275 (pre-existing formatted rows retained); filter is A1:U141.
The previous pilot and all three published master files remain unchanged.
Only this candidate pilot was generated. Native Excel acceptance and revalidation
of `Pilot_Qwen35_122B_AU_Native.xlsm` remain pending; the other two masters must
wait for both gates. See `NATIVE_CHECK.md`.

## Dependency audit before editing

Actual stored formulas, controls, names, VBA source, relationships, dimensions,
filters, drawing anchors and calculation-chain state were inspected, rather than
relying on prior report conclusions. Full details: `dependencies_before.json`.

| Component | Finding | Action |
|---|---|---|
| Main formulas | 1,260 original formula cells; Y2:Y141 refers to V/W, four references per row | Remove Y and other V–AT presentation fields and their own formulas |
| Retained G/J/M/Q | No dependency on removed columns | Preserve exact formulas, attributes and caches; M retains ordinal agreement |
| Übersicht (25 formulas) | No dependency on removed columns | Byte-identical; do not evaluate scientific metric formulas |
| Adjudikation and criterion/note sheets | No removed-column dependency | All eight other worksheet parts byte-identical |
| Defined names | 16 unchanged native `_xlpm` placeholders; no removed-column references | Preserve byte-identical workbook definitions; no new names |
| VBA | No V–AT references in stored module source; native synchronization uses retained columns | VBA binary byte-identical; imported sheets remain protected and regeneration button remains disarmed |
| Conditional formatting / data validation | All main control ranges and formula dependencies within retained columns | Preserve exact rules/ranges, including RE/VC rules on criterion sheets |
| AutoFilter / dimension / column widths | Main extends to AT | Bound filter/dimension/explicit column definitions to U; preserve A–U widths and row formatting |
| Drawing | Existing inactive button anchored AW1 | Move the same inactive object to A143 below the data, inside A–U; preserve its relationships, shape and label |
| Calculation chain / caches | No chain in previous pilot | No chain introduced; retained caches identical; no formula replaced by a static value |

There are zero retained formula/control/name dependencies on removed columns.
The reference scan is a bounded static A1-range check supplemented by inspection
of this actual workbook and its VBA, not a general-purpose Excel formula parser.
No extra visible or hidden column was required. Existing overview formulas and
native name placeholders are not a new scientific result or a redesign.

## Preservation and scientific reconciliation

Only `xl/worksheets/sheet4.xml` and `xl/drawings/drawing1.xml` differ from the
previous corrected pilot at ZIP-member level. All retained A–U cells, formulas,
formula attributes, cached values, cell styles, widths, row attributes and control
rules are exact. All nine sheet names, order, identities, code names and visibility
are unchanged. All other package members, including VBA, styles, theme, names,
workbook relationships and compatibility declarations, are byte-identical.

The pilot reconciles 140 original responses (133 eligible, seven excluded), 266
judge reviews / 1,740 judge criterion assessments, and 24 human reviews / 169
human criterion assessments against the canonical accepted sources. No individual
scientific results are disclosed here. All original questions, explanations,
answers, stored correctness and independent classifications are unchanged.
Confirmed classifications remain blank. No adjudication or consensus occurred.

The complete baseline remains 420 original responses, 704 judge reviews / 4,580
judge criterion assessments, and 75 human reviews / 542 human criterion assessments.
All analysis-ready exports, original independent ratings, nine approved applicability
corrections, private mappings, membership/selection records, import receipts and
ledger records remain byte-identical. Their removal from the main worksheet does
not delete them from canonical machine-readable or existing review records.
No import, unblinding, metric calculation or new model evaluation was performed.
See `authoritative_sources.json`, `pilot_validation.json` and `preservation.json`.

## Implementation, versioning and tests

Shared generator: `llm_experiments/review_consolidation.py`. Added the exact A–U
header contract, reduced appended fields to P–U, retained numeric-order cell
insertion, and added fail-closed layout/dependency checks. Scientific record and
export functions are unchanged. Targeted tests: `tests/test_master_layout.py`.
Documentation: `docs/review_consolidation.md`, this report and native checklist.

The original dataset v1 seal and publication registry retain their historical
code/output hashes. They are not rewritten to bless changed code or replace any
master. `implementation.v1.json` binds the authorized presentation revision and
exact pre-change code archive; `sources.v1.json` and `authoritative_sources.json`
preserve the original scientific authority and the explicit historical code lineage.
The old dataset verifier's implementation-hash mismatch remains expected after
these authorized serializer/presentation changes; source evidence is not relaxed.
`evidence/build_pilot.py` records reconstruction of this one pilot from canonical
sources, refusing existing output or unexpected source differences.

| Verification | Result |
|---|---|
| Targeted layout / serialization / consolidation | 17 tests passed |
| Full regression suite | 389 tests passed; no failures or errors |
| ZIP CRC, XML/namespace/package checks | Passed |
| Nine worksheet element-order/error-cache checks | Passed |
| Physical cell ordering / unique references / row association | Passed |
| Read-only openpyxl readability | Passed; nine sheets, 21 main columns, 140 responses |
| Canonical assessments / dropdowns / conditional formatting / VBA | Passed |
| Read-only header preview | Passed using disposable cached-value projection; no metrics evaluated |
| Full OOXML XSD certification | Not claimed |
| Native Excel open/recalculate/save/close/reopen | Pending researcher testing of this pilot |
| Actual native-saved copy revalidation | Pending actual saved file |

Exact test commands and logs: `tests.json`, `targeted_tests.log`, `full_tests.log`.
File hashes, path safety and preservation are recorded in the accompanying
versioned JSON evidence. Automated checks do not certify native Excel behavior.

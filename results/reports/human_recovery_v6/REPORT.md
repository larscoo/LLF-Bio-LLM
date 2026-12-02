# Native Excel v5 recovery warning — investigation and v6 repair

Date: 2026-12-02. **Native Excel acceptance remains pending.** A confirmed
generation defect has been corrected and the new synthetic v6 package is ready
for the researcher's native retest. No production workbook or actual response
mapping was generated. No scientific artifact, judge output, template, rubric,
scientific prompt or existing import ledger was modified.

## Preservation and observed input state

The issued v5 workbook and supplied v5 Completed workbook are each 57,961 bytes
and have the **same SHA256**:

`7acadacaa9c66f7269fc3d9a0b942c9e291cdad8661d0fbf046e4b565cde969b`

Both originals remain unchanged. Exact copies are under this directory's
`evidence/`; `preserved.json` records their hashes and the comparison workbook
inventory. Final protection checks are in `preservation.json`.

The supplied Completed file contains no saved manual additions relative to
issuance. That does not establish whether unsaved entries or other copies exist.
No assessments were discarded or fabricated. Previous native workbooks and
acceptance reports remain unchanged. V6 has exactly the same cell contents,
formulas, validations, conditional formatting, manual plan and HTML reference
content as v5. No assessment migration is needed for the supplied identical copy.
Unknown separately saved manual copies require a reviewed values-only migration,
never a whole-sheet paste or automatic acceptance of Excel-recovered content.

## Confirmed root cause in generation

Affected parts:

| Part | Worksheet | Defect |
|---|---|---|
| xl/worksheets/sheet2.xml | Kriterienbewertung A | Unresolved compatibility prefixes |
| xl/worksheets/sheet4.xml | Aufgaben & Antworten | Unresolved compatibility prefixes |

`human_synthetic.py` imported the test helper `tests.test_human_review.edit_cells`.
The helper parsed each whole worksheet with ElementTree and then wrote
`ET.tostring(root)`. ElementTree preserves expanded XML element/attribute names,
but does not track namespace prefixes embedded in string attribute values.
Consequently the rewritten root contained, for example:

```xml
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
 xmlns:ns1="http://schemas.openxmlformats.org/markup-compatibility/2006"
 xmlns:ns2="http://schemas.microsoft.com/office/spreadsheetml/2014/revision"
 ns1:Ignorable="x14ac xr xr2 xr3" ns2:uid="...">
```

All four listed prefixes had lost their declarations. The revision namespace
was now serialized as `ns2`, while the compatibility value still said `xr`.
This is XML-well-formed but violates OOXML markup compatibility. Microsoft's
[Open XML SDK compatibility validation tests](https://github.com/dotnet/Open-XML-SDK/blob/main/test/DocumentFormat.OpenXml.Tests/ofapiTest/McValidationTest.cs)
explicitly reject unresolved Ignorable prefixes as `MC_InvalidIgnorableAttribute`.
See also Microsoft's [markup compatibility documentation](https://learn.microsoft.com/en-us/office/open-xml/general/introduction-to-markup-compatibility).

The exact generation boundary is independently reproduced:

| Artifact group | XML/ZIP readable | Unresolved MC declarations |
|---|---|---|
| Authoritative template | Yes | None |
| Issued/native-saved v2 | Yes | None |
| Unedited base in v3, v4, v5 | Yes | None |
| Issued/prefilled v3, v4, v5 | Yes | Both listed sheets |
| Supplied v5 Completed | Yes; identical to issuance | Both listed sheets |
| New v6 and programmatic control | Yes | None |

Thus this defect was introduced by synthetic prefill generation, before native
Excel save or subsequent editing. It is a concrete, standards-invalid component
consistent with the reported recovery warning. No Excel recovery log was supplied
or generated in this investigation, so the exact records Excel would remove and
whether it reports any additional native-specific problem are **not independently
confirmed**. A successful native retest is still required. VBA and dropdown
validation were not assumed to be the cause.

The prior automated checks missed the defect because ZIP CRC, ordinary XML
parsing, programmatic readers and semantic cell/formula comparisons do not
resolve prefixes stored inside MC string attributes. The earlier 352-test result
did not establish native compatibility. This report supplements, rather than
rewrites, that historical record.

## Repair and safeguards

- New `llm_experiments/human_ooxml.py` changes only explicitly addressed existing
  cells inside sheetData. It retains every XML byte outside those cells,
  including original root declarations, extension prefixes, validation,
  formatting, hyperlinks, drawings and compatibility attributes. It preserves
  literal CR text and rejects unsupported layouts instead of round-tripping them.
- `human_synthetic.py` now uses this writer rather than the whole-sheet test
  helper, both for the baseline and the separate programmatic completed control.
- `human_native.py` now checks ZIP integrity, XML well-formedness and local
  namespace resolution for MC prefix/QName attributes before any integrity
  exception or import. It rejects malformed submissions even if issued and
  submitted copies share the same defect. The new module is hash-pinned in fresh
  native contracts. Original submission bytes are never repaired on import.
- VBA/source/cache/security equivalence, dropdown/status checks, immutable inputs,
  aggregation, notes, finalization, explicit unblinding and duplicate protection
  remain. No warning suppression or integrity relaxation was added.
- Old contracts and manifests remain unchanged. Current policy hashes require
  fresh v6 issuance; old code is preserved here as `native_policy_v5.py` and
  `generator_v5.py` for historical reproducibility. Do not update old contract
  hashes to admit old files.

Only sheet2.xml and sheet4.xml differ between v5 and v6. All other **17 package
parts are byte-identical**, including the VBA project, styles, workbook and sheet
relationships, shared strings, metadata and drawing. Semantic comparison of all
six worksheets agrees exactly. The criterion preview before/after is pixel-byte
identical. The original layout-2 generator and authoritative template are unchanged.

## Complete package inspection and verification limits

`package_audit.json` contains per-part SHA256, actual namespace/MC attributes,
relationships and resolved targets, content-type inventory, sheet definitions,
validation formulas/ranges, CF rules/priorities, cell types and caches, shared
formula references, defined names, hyperlinks/drawings, VBA hash and calculation
properties for 16 comparison workbooks. `audit_ooxml.py` reproduces the read-only
inspection. `mce_before.json` independently records the initial defect boundary.

| Check | Result |
|---|---|
| ZIP CRC, unique parts, XML parsing | Pass for inspected artifacts |
| Content types and relationship targets/IDs | No missing or dangling entries found |
| Macro-enabled type and VBA relationship | Preserved unchanged |
| Worksheet order, cell/shared-string/shared-formula references | No additional structural problems found |
| RE/VC dropdowns and effective CF | V6 exactly matches intended v5 issuance; independent typed audit passes |
| Formulas, cached values, names, hyperlinks/drawing | Preserved; no error cells or new formula changes |
| calcPr / calcChain | Existing automatic/full recalculation retained; chain and references consistently absent in generated packages |
| MC prefix resolution | Fails in old prefills; passes in v6 |
| Programmatic reader | All inspected workbooks readable, including defective v5: not proof of native validity |
| Native Excel open/edit/save/reopen | **Not performed or passed** |
| Finalized import of native-saved v6 | **Not performed or passed** |

The official [ECMA-376 transitional schemas](https://ecma-international.org/publications-and-standards/standards/ecma-376/)
were downloaded read-only. Source archive URL/hash and all 26 XSD hashes are in
`package_audit.json`. Core schema diagnostic views pass for all inspected
workbook, worksheet, style, string, metadata, drawing, theme and app-property
parts. These views omit compatibility/extension markup outside schema extension
wildcards and xml:space attributes, **only in memory**. MC scope is checked
separately on actual original XML. This is bounded core-XSD evidence, **not full
Office extension schema certification or native Excel validation**. No original
XML or reference schema was rewritten. The original extension payloads remain.

## Revised package and retest

Use `results/tests/human_native_v6/Human_Review_Synthetic.xlsm`, SHA256:

`aaf1f7863e88d5a96ec7b657d9b7a0e0f9c4610a1fa4a3ff0e88042f7d0cf26d`

Its matching companion is `Human_Review_Synthetic_References.html` in the same
directory. Retained: 14 fictional responses, seven original tasks, two fictional
identities, all seven categories, 92 criterion rows and the seven unchanged manual
targets. The 85 prefilled rows and separate completed control are explicitly
programmatic synthetic assessments. `v6_verification.json` records semantic
equivalence, hashes and the fresh contract. No delivered private import ledger or
native Completed file was precreated.

Follow `results/tests/human_native_v6/NATIVE_RETEST.md`, then its linked original
seven-entry `MANUAL_ACCEPTANCE.md`. Open without recovery, enter the specified
fields, save a new Completed XLSM, close/reopen without warnings, stage, and
perform the explicitly finalized trusted import. Exact commands and expected
counts are included. That retest document also gives exact recovery-log steps
using the separate `recovery_probe_v5.xlsm`, never an original or trusted file.
Do not paste old sheets/formatting into the repaired package.

## Tests, changes and remaining acceptance gates

- Targeted OOXML/native tests: **17 passed** (`targeted_final.txt`).
- Full regression suite: **357 passed**, no failures/errors/skips
  (`full_regression.txt`, 73.956 seconds).
- Worksheet child-order and error-cache check: pass (`worksheet_order.txt`).
- New regression coverage reproduces malformed whole-sheet serialization,
  validates prefix/QName local scope, preserves unedited bytes/CR text, checks
  exact v5/v6 synthetic equivalence and rejects defective submissions.
- Existing negative security tests now preserve valid namespace declarations in
  their fixtures so they still exercise their intended macro, dropdown and
  cached-classification guards. No assertion was removed or weakened.

Implementation changes: new human_ooxml.py, updated human_synthetic.py and
human_native.py; tests/test_human_ooxml.py and tests/test_human_native.py;
docs/human_review.md and docs/human_review_implementation.md. The fresh package,
preservation copies, diagnostic probe, logs and this report are new artifacts.
No earlier workbook, manual submission, scientific record or ledger was edited.
The full suite includes pre-existing synthetic metric unit tests only; no study
metrics or model evaluations were executed.

Remaining gates: successful native opening/editing/save/close/reopen, successful
finalized import of that exact native-saved synthetic file, required collaboration
mode acceptance if applicable, and the researcher's final reviewer assignments
and experimental approval. The identified generation repair is complete;
**native Excel acceptance remains pending and production generation remains
blocked**. New native warnings require preservation and a recovery log before
further claims of compatibility.

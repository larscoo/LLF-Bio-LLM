# Final blinded human review issuance — 2026-12-02

**Production generation is complete; release for simultaneous human evaluation
is held pending the three-reviewer synthetic OneDrive acceptance.**

No production human import or unblinding, scientific adjudication, scientific
performance calculation, optional extension or cloud upload was performed.
All original scientific artifacts, assessments, master workbooks, frozen sources,
accepted native workbooks and existing ledger receipts remain unchanged.

## Authorized allocation

The researcher explicitly authorized generation, confirmed Luisa, Fabian and Lars,
and delegated category allocation without another assignment approval. The exact
request is preserved in `authorization.txt`. Active production decisions are in
`llm_experiments/human_study.v1_1.json`; the prior v1 specification and acceptance
records remain immutable history.

| Reviewer | Exclusive categories | Initial responses / criteria | Initial criterion share | Optional increment | Optional extended responses / criteria |
|---|---|---|---:|---|---|
| Luisa | Transcription; translation; phylogenetic relatedness | 25 / 156 | 28.78% | +6 / +38 | 31 / 194 |
| Fabian | Hamming distance; motif search; phylogenetic distance | 23 / 143 | 26.38% | +8 / +47 | 31 / 190 |
| Lars | Global alignment | 27 / 243 | 44.83% | +2 / +18 | 29 / 261 |
| Total | Seven entire categories | 75 / 542 | 100% | +16 / +103 | 91 / 645 |

All 1,806 feasible labelled assignments (301 unlabelled partitions) were evaluated.
The lexicographic objective prioritizes initial criterion-row balance, then
initial response balance, then optional extended balance. Exact integer squared
deviation breaks equal ranges. The final tie-break uses authoritative category
order and the user-supplied reviewer order; no expertise or preferences were
inferred from names. The selected assignment has criterion range 100, compared
with a best range of 132 if alignment is combined with another category.
Alignment alone has 243 criteria, exceeding the ideal 180.7-row target, so equal
workload is impossible without breaking the whole-category constraint.
`WORKLOAD.md` and `allocation.json` document objectives, counts and trade-offs.
The optional extension is **not active**; its future assignment is fixed here.

## Gates verified before generation

- The existing versioned loader authenticated all six trusted imports, frozen
  package/source/receipt bindings, rubric, scientific instructions and eligible
  response population. Coverage: **704 reviews and 4,580 criterion assessments**.
- Approved hash-bound execution supplements passed their existing configuration
  gate. Original evidence qualifications remain: researcher confirmations,
  supplied configuration records and post-completion screenshots are not an
  independent verification of every setting throughout every run.
- Native v6 acceptance, the received saved file, finalized synthetic import,
  duplicate protection and authorized synthetic unblinding were checked against
  the immutable acceptance record and pinned implementation hashes.
- The authorized predefined 10% sample, ordinal disagreement union and all
  mandatory cases passed existing selection/deduplication logic. No sampling,
  eligibility or exclusion decision was changed.
- The new three-reviewer allocation matches the exhaustive authenticated optimum
  and passes the existing named-assignment validation with the explicit v1.1
  configuration. Secondary overlap is disabled.

The production wrapper reuses `human_review_v2.load_main`, the original scientific
selector/pseudonymizer and `_generate` implementation, accepted workbook builder,
safe cell writer and native integrity policy. It has no inference, production
import or study-unblinding operation. A private temporary draft is fully finalized
and audited before fresh exclusive publication. Existing destinations are refused.

## Issued public package and private boundary

Reviewer-facing files, all under `results/reviews/`:

1. `Human_Review.xlsm` — **one shared workbook**, 75 unique eligible responses,
   542 blank criterion rows and all seven categories.
2. `Human_Review_References.html` — matching blinded scientific references keyed
   only by opaque Review-ID.
3. `Human_Review_Guide.html` — standalone scientific/workflow guide, assigned
   categories, RE/VC definitions, evidence and uncertainty handling, shared editing
   instructions, completion rules and blinding restrictions.

These three names form the explicit future upload allowlist. They have **not**
been uploaded or released for simultaneous editing. Do not copy the entire
repository, review folder or private folder to OneDrive.

Private, local-only artifacts are under `results/reviews/private/human/`:

- `human_review_mapping.json` — opaque IDs, original associations, fixed reviewer
  allocation, validation membership and selection provenance.
- `human_review_manifest.json` and `scientific_inputs.json` — pinned inputs,
  immutable assignment locations, frozen provenance and initial population.
- `judge_assessments.json` — unchanged source review copies for later authorized
  private processing; nothing from these records is copied into public rating
  fields.
- `primary.xlsm`, `primary_references.html`, `issued_guide.html` — authoritative
  local issuance copies. The workbook/reference are byte-identical to public files.
- `native_contract.v1.json`, `production_issuance.v1.json`,
  `release_status.v1.json`, `checksums.v1.json` — compatibility, implementation,
  source/evidence hashes and the explicit release hold.

The private folder has owner-only permissions (700; files 600) and is excluded
from Git. Public issuance files are excluded from Git as generated distribution,
consistent with the existing workbook convention. Do not upload private content.
No production import or incremental history ledger exists.

## Independent production integrity and blinding audit

`generation.json`, `independent_audit.json` and `production_ooxml.json` record:

| Check | Result |
|---|---|
| Unique eligible response associations / criterion rows | 75 / 542 |
| Predefined validation population retained | 38 responses; original sampling membership verified |
| Category allocation | Complete, exclusive, unsplit, correct named assignments |
| Initial scientific ratings, justifications, quotations, checked fields and notes | All blank |
| Workflow | open for all 75; aggregate formulas initially produce no status |
| Questions and public explanations | Exact original strings; no paraphrasing, truncation or normalization |
| Criterion wording / conditions / reference applicability | Exact authoritative criteria and frozen reference structures |
| RE/VC dropdowns | Correct on all 247 RE and 295 VC assessment rows, plus 46 helper rows |
| Conditional formatting | Every assessment cell has its exact dimension-specific rules |
| Filter coverage | All 75 task rows and all 542 criterion rows |
| Review-ID navigation | All 75 task links and 542 criterion links checked |
| Structure | Original six worksheets, A:K criterion columns and approved main layout |
| VBA and safeguards | Exact accepted issued VBA bytes; disabled regeneration and dependencies preserved |
| Hidden/package content | No candidate identity, stable aliases, judge identities/ratings, selection reasons, validation flags, candidate final-answer fields or correctness data |
| Metadata and strings | Cleared document properties and empty unused shared strings; no extra comment/custom-data parts |
| Compressed VBA sources | All eight modules decompressed read-only and scanned; no prohibited identity/provenance content |
| HTML references | Rebuilt independently from the private permitted reference projection and compared exactly |
| ZIP/XML/relationships/content types/MC prefixes | Pass; no dangling targets or unresolved compatibility prefixes |
| Core-XSD diagnostic projection / programmatic readability | Pass, with the same bounded schema limitations as the v6 investigation |

The public reference can contain deterministic reference answers as scientific
verification evidence. It does not contain separately stored candidate final
answers or deterministic candidate-answer correctness. Naturally occurring answer
statements inside the original explanation are preserved verbatim.

Only the unpublished draft's Methodik B2/B3 (obsolete Run-2 pilot provenance) and
A24/B24 (outcome-metric study context) were replaced/cleared. All other scientific
methodology wording, criterion descriptions, aggregation formulas and template
structure are preserved. The authoritative template, catalog and scientific
evaluation prompt were not changed. The edit used the v6-validated safe writer;
namespace declarations and all other package parts remain intact.

All six sheets were rendered and visually inspected. Renderer calculation was
in memory only; it did not resave the XLSM or create human ratings. Long
explanations remain complete even when Excel's row-height limit prevents showing
all text at once; the guide instructs reading the expanded formula bar. The hidden
helper sheet retains its original narrow template layout and is not a review area.
No native Excel or browser render alone is presented as a three-client test.

## Disposable three-reviewer collaboration test

Package: `results/tests/human_collab_v1/`.

Public test materials: `Human_Collaboration.xlsm`,
`Human_Collaboration_References.html`, `COLLABORATION_TEST.md`.
Keep its separate `synthetic_private/` package local. The fixture uses 14 fictional
responses, 92 criteria, **89 explicit programmatic baseline criteria and three
manual targets**, one for each named reviewer, with distinct criterion/task notes.
It contains no actual study candidate explanation, actual judge assessment or real
response mapping. All categories follow the production allocation.

The checklist specifies simultaneous editing, optional reviewer-specific Sheet
Views when supported, synchronization, close/reopen and retained changes. It gives
exact local download validation, staging and finalized synthetic import commands.
The verifier checks all three exact entries/notes, the unchanged 89-row baseline,
all 14 complete synthetic reviews and the existing native integrity safeguards.
`environment_evidence.template.json` is intentionally unfilled. The programmatic
positive-control import used temporary synthetic copies; it is **not** evidence
that anyone coauthored on OneDrive. No downloaded/complete cloud file or successful
collaboration record was fabricated.

Known limits: Microsoft's supported-client and Sheet View requirements apply.
Excel for the web cannot run VBA. Actual client versions are unknown. New named
view or collaboration parts may fall outside the currently pinned native-import
profile and must not be stripped or silently allowed; the test must expose any
such blocker. Relevant Microsoft primary sources are linked in the reviewer guide
and collaboration checklist.

If concurrent editing fails, preserve the original synchronized download and
failure evidence, retain the production hold, and propose the same-workbook
sequential procedure: one reviewer edits, saves/synchronizes and closes before
handover to the next. Validate that sequence on synthetic data before approval.
Do not create separate production workbooks or merge rows manually.

## Tests, checksums and preservation

Full regression: **364 tests passed**, no failures/errors/skips (80.836 seconds).
This includes seven new allocation, blinding, immutable assignment, compressed
source inspection, context-finalization and three-reviewer synthetic tests.
All prior native, import, duplicate, extension/preservation, handoff and execution
tests remain in the suite. No requirement or assertion was weakened. Existing
synthetic metric unit tests calculate only fixture values, not study metrics.

`worksheet_order.txt` passes all six worksheets; `full_regression.txt` contains the
full test log. `checksums.json` records public and private artifact hashes without
disclosing private mappings. `preservation.json` verifies all original scientific
artifacts/receipts, accepted native fixtures, code pins and prior records unchanged.
`artifact_manifest.json` binds the reports and new implementation files.

## Separate readiness states

| Area | State |
|---|---|
| Production package generation | **COMPLETE** |
| Production integrity and blinding | **PASSED** |
| Native Excel compatibility | **V6 infrastructure accepted**: researcher-confirmed UI plus independently verified native-saved artifact/import; this production file has programmatic checks, not a new native UI test |
| OneDrive collaboration compatibility | **PENDING** actual three-reviewer synthetic trial and downloaded-file trusted import |
| Release for human evaluation | **HELD** pending collaboration acceptance; neither simultaneous nor fallback release has been claimed |

The 15% extension remains inactive and the original initial validation population
is retained for separate analysis. No further approval of category allocation is
requested; the current hold concerns the expressly required collaboration test.

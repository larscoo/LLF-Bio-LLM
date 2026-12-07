# Review consolidation — blocked at human validation

Date: 2026-12-06. **REVIEW CONSOLIDATION BLOCKED — HUMAN REVIEW VALIDATION FAILED.**

The submitted production human workbook was located and archived. The mandatory
trusted-import preflight fails. As instructed, work stopped before finalized
human import, controlled unblinding or master modification. No consolidated
master workbook or analysis-ready scientific export has been produced. The
requested complete/ready status cannot be reported.

## Human workbook and preserved sources

The actual completed production input is `results/reviews/Human_Review.xlsm`,
115,031 bytes, SHA256:

`3435d8c17d3216da5287e348d2760c456fc8123102eb91bc11ac4ff886b8115f`

It differs from the untouched unassessed issuance
`results/reviews/private/human/primary.xlsm` (SHA256
`b96608b7ea4762a475c9dd1a3ffde8fd0352cc798dfc7f7bd70234d2b9521a71`).
It is not a synthetic test workbook. Its private manifest confirms the approved
75-response / 542-criterion initial population, 10% sample and ordinal policy.
No authorized extension was found or activated.

Read-only, byte-identical backups were created before any possible modification:

| Source | Backup | Original SHA256 |
|---|---|---|
| Completed Human_Review.xlsm | backups/human.xlsm | 3435d8c17d3216da5287e348d2760c456fc8123102eb91bc11ac4ff886b8115f |
| GPT-OSS-120B master | backups/c01.xlsm | 5c07296080231fa71982f9ac2f9c6679f6a49b4d27a2bc2d87159805cc893d0f |
| Qwen3.5-122B master | backups/c02.xlsm | d45c48f951d13319158dad3153e729e280c6cf01de7876e30e2175a9feef7176 |
| Qwen3.5-9B master | backups/c03.xlsm | e80fc8abdf4f2c2860727a8f35f3312b3c4531b800011786adc82d6f6c2cd7c3 |

The three original master paths match the researcher’s specified paths. Each
contains 140 distinct original task IDs and matches the frozen experimental
master SHA256. `sources.json` records full repository-relative paths, sizes and
backup hashes. Backups are filesystem read-only. Originals remain unchanged.

## Assessment-contract blockers

The existing diagnostic staging utility found all 542 ratings entered and all
75 task workflows marked reviewed. However, only 16 responses pass the assessment
contract in diagnostic staging; **59 fail**. None is a trusted finalized import,
because the workbook-level integrity gate fails globally.

An independent field-by-field inspection localizes all observed requirements:

| Problem | Affected criterion cells |
|---|---:|
| Missing required nonempty task-specific justification in H | 324 |
| Incorrect rating without the required verbatim quotation in I | 14 |
| Resolved rating conflicts with false frozen task applicability in G | 9 |

These comprise 347 issues across 341 criterion rows and 59 blinded responses;
issues may overlap. The nine applicability conflicts occur in six responses
(three motif-search and three translation responses). No status is blank, no
invalid dimension-specific rating value was observed, no quotation that was
present failed the exact-substring check, and no explicit unresolved representation
was observed. These observations do not validate incomplete supporting fields.

The existing validator reports only the first error per response: 49 first fail
for a justification, seven first fail for a required quote, and three first fail
for applicability. That first-failure split does not replace the complete
field-level counts above. No scientific correctness verdict is inferred from
these technical contract failures.

**Exact repair/researcher-review locations:**

- `human_action_items.tsv` — every affected blinded Review-ID, task category,
  criterion ID, criterion row, task row and exact H/I/G cell requiring attention.
- `human_action_items.json` — the same structured action list and counts.
- `human_diagnostics/partial_records.jsonl` — verbatim diagnostic criterion records
  and the existing per-response validation error; not trusted/imported/unblinded.

No justification or quotation was invented, no text moved between fields, no
rating converted, and no applicability decision overridden. Missing H/I fields
need reviewer-supplied evidence. The frozen applicability conflicts require
researcher/reviewer resolution, not automatic conversion to Not applicable or
scientific adjudication by the agent.

## Workbook integrity blockers

The first strict error is `Macro assignment, workbook dependency or code name
changed`. Exact differences are in `integrity_differences.json`:

1. `xl/workbook.xml` fileVersion/@codeName changed from
   `{52B413DB-416B-A148-0A32-6202AF4EA34E}` to the all-zero GUID. This is a
   file-version identifier; the error does not establish changed worksheet VBA
   code names or modified executable source.
2. Two hidden local `_xlnm._FilterDatabase` names were added, targeting
   `'Kriterienbewertung A'!$A$1:$K$543` and
   `'Aufgaben & Antworten'!$A$1:$I$76`. They match the filled filter regions, but the
   pinned policy rejects changes to named ranges. No exception was introduced.
3. `_Kriterien_Vorlage` changed from visible to hidden. This causes the unchanged
   immutable-state/formula checker to fail. **No formula definition changed.**
4. **109 VC dropdown cells** have the RE list instead of
   `Correct, Incorrect, Not applicable`. The effective conditional formatting also
   differs at those same 109 cells. No other worksheet’s effective rules differ.
   `dropdown_action_items.tsv` gives every exact G cell, blinded Review-ID,
   criterion ID, expected list and received rule. `effective_rule_differences.json`
   records the complete per-cell rule delta.

These findings are separate from the missing scientific support above. Native
save/filter activity is a possible explanation for version/name metadata; the
exact editing operations are not proven. The origin of the dropdown/format and
visibility changes is not inferred. All existing safeguards remain unchanged.

Positive diagnostics: original questions, explanations, reviewer assignments,
criterion descriptions/conditions and other immutable cell values match issuance.
All formula definitions match. All 75 stored Excel classifications agree with the
existing provisional rating-only aggregation. This does not cure invalid
assessment records or authorize trusted import.

VBA equivalence passes the pinned policy: all 17 non-PROJECT streams, including
source and compiled/cache bytes, and security semantics are preserved. The
submitted VBA binary SHA256 is
`5426671076f0722dffc3377f13718dae732756a39b1788f874ee34286f8a33d7`.
The macro binary was not repaired, ignored or rewritten.

## Master inspection and deferred steps

The exact master paths remain:

- `results/runs/gpt-oss-120b/full/prompt2/Review_gptoss-120_Rubric_v2.0.xlsm`
- `results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0.xlsm`
- `results/runs/qwen3.5-9b/full/prompt2/Review_qwen35-9b_Rubric_v2.0.xlsm`

`master_inspection.json` records existing sheets, identities/code names, formula
counts, styles/VBA hashes, conditional-format groups, validation groups and named
ranges. Each master has outdated RE-T2, RE-T3 and VC-T2 descriptions and VC-T2
applicability in 19 rows per affected A/B group (eight groups per master). The
hidden criterion template is current. Synchronization is required when successful
consolidation resumes; no metadata was changed at this blocked stage.

All six previously trusted judge imports, execution supplements and their ledgers
were preserved. Their full current consolidation reconciliation was not executed
after the human gate failed. No judge import was repeated. No Human criterion
sheet, task-overview consolidation columns, adjudication labels, analysis dataset
or consensus rule was created. The previous trusted evidence remains available;
this report does not claim that consolidation or scientific adjudication is done.

No implementation was changed. The full regression suite was not run because
work stopped at the required input gate before implementation or consolidation;
actual existing native/staging validators and read-only field/package inspections
were executed. `preservation.json` verifies all pre-existing files unchanged.

## Required next steps and methodology note

1. Supply a separately saved corrected human workbook with the missing
   justifications and required literal quotations, and resolve the nine frozen
   applicability conflicts. The exact records are in the action-item TSV.
2. Address documented dropdown/CF and immutable-state differences on a controlled
   copy, or authorize a separately reviewed technical recovery investigation.
   The fileVersion/filter-name compatibility decision must remain narrow and
   validated. Do not overwrite the preserved original, patch contracts, or waive
   scientific supporting-field requirements.
3. Re-run the strict preflight. Only after all required reviews are complete,
   valid and integrity-accepted may finalized import and the already conditionally
   authorized controlled unblinding occur. Then stage and validate all three
   consolidated masters before replacing originals, and run the full regression.
4. Keep independent judge and human assessments separate and confirmed/adjudicated
   classifications blank until an approved scientific adjudication policy exists.
   Subsequent scientific metrics remain outside this blocked consolidation stage.

**Researcher-reported methodological limitation:** LLM assistance was used during
parts of the human evaluation. No record identifies which individual assessments
were influenced; no such attribution was inferred. Preserve this as a study-level
limitation for later scientific interpretation, not a basis for changing ratings.

The source, mapping, original masters and all original scientific assessments are
preserved. **Finalized import: not performed. Controlled unblinding: not performed.
Master modifications: none. Consolidation readiness: blocked.**

# Rubric v2.0 audit, judge preparation and review workbooks

## A. Rubric v2.0 audit

The authoritative workbook was inspected across all six sheets, including hidden criterion definitions, Methodik, dropdowns, formulas, overview metrics, reviewer structures and the VBA synchronization source. Its current user-edited bytes were preserved. The pre-existing Git modification to the template was not made by this audit. Stored v1.0/v1.1 catalogs, all datasets and all raw experiment files remain unchanged.

An explicit v2.0 review layer now loads 46 exact criteria (21 RE, 25 VC) from `dataset_pipeline/rubrics.v2.0.json`. That catalog is reproducibly extracted from the workbook and validated against its current source hash/content. No independent criterion list is copied into judge prompts. Existing default dataset generation remains v1.1 to preserve historical compatibility; new judge/workbook preparation explicitly selects v2.0. Existing inference metadata is never relabelled.

Updated or added source/components:

- `dataset_pipeline/rubric_v20.py`, `dataset_pipeline/rubrics.v2.0.json`, version-isolated integration in `dataset_pipeline/rubrics.py`.
- `llm_experiments/judge.py`, `llm_experiments/prompts/rubric_v2_0_judge.txt`, `llm_experiments/judge_configurations.v2.0.json`.
- `llm_experiments/review_workbooks.py`, three focused test modules, README navigation, `docs/rubric_v2_judge_preparation.md`, and version-context notes in the datasets/methodology documentation.

### Saved aggregation and metrics

The Python aggregator reproduces the saved Excel formula: any unrated criterion (or no matching criterion rows) gives `no status`; otherwise `Incorrect` or `Missing` gives `incorrect`, then `Mostly incorrect`, then `Mostly correct`, then `Correct`. All-Not-applicable yields `no status`. Binary groups are correct/mostly correct versus mostly incorrect/incorrect. Pending states are not a positive classification. RE and VC statuses are dimension-specific and checked; explanation aggregation does not read the separate candidate answer or its correctness label.

Primary CAEER is the number of answer-correct cases with confirmed `incorrect` or `mostly incorrect` explanation labels divided by answer-correct cases with any confirmed four-way explanation label. Strict CAEER counts only `incorrect` in the numerator, with the same denominator. Empty denominators yield null, matching the workbook blank result. These are implementations of the saved formula, not measured new results.

### Template decisions requiring review

No authoritative-template contradiction was silently resolved. The following are recorded in the catalog and every generated manifest. Live judge readiness is explicitly false.

| Issue | Source cells | Finding and proposed resolution for approval |
| --- | --- | --- |
| RE_M1_SCOPE | _Kriterien_Vorlage!E20, Methodik!B4, _Kriterien_Vorlage!E23 | RE-M1 explicitly evaluates scientific exact-match validity, conflicting with RE coverage-only scope and overlapping VC-M1. Preserve verbatim; needs methodology review. Proposed: Approve coverage/procedure wording for RE-M1 or explicitly approve its overlap with VC-M1; do not automatically penalize one scientific error twice. |
| CAEER_LEGACY_TEXT | Methodik!B24, Methodik!A22, Übersicht!B10 | Methodik B24 names old Insufficient/Incorrect; binary grouping and saved formula instead use mostly incorrect/incorrect. Metric helper reproduces saved formula and records this discrepancy. Proposed: Approve replacing old Insufficient/Incorrect CAEER prose with the saved four-way/binary definition. |
| UNRATED_PRECEDENCE | Methodik!B17, Methodik!B21, Aufgaben & Antworten!G2 | Saved formula returns no status before checking Incorrect if any criterion is blank. Prose error-first rule does not explicitly resolve mixed unrated/error cases. Helper preserves formula behavior. Proposed: Confirm blank-first saved formulas, or approve an error-first formula change for mixed incomplete/error assessments. |
| VC_NO_EXPLICIT_CLAIM | Methodik!B10, Methodik!B13, Methodik!A22 | VC covers only explicit checkable claims and permits only Correct/Incorrect/Not applicable; B13 defines Not applicable by task condition, without specifying absent or unverifiable claims. NA is representable and neutral; reviewer interpretation requires confirmation. Proposed: Specify whether absent/unverifiable explicit claims are Not applicable or need another status; do not infer Incorrect from absence. |
| STALE_HIDDEN_HEADER | _Kriterien_Vorlage!E1 | Hidden header still labels criteria v1.1 although reviewer headers and methodology specify v2.0. Original workbook preserved. Proposed: Approve updating only the hidden header to v2.0. |
| TERMINATION_CONDITION | _Kriterien_Vorlage!E19, _Kriterien_Vorlage!F19 | VC-TR4 prohibits unintended AUG initiation search but is conditional on incomplete_codon_relevant. Preserved as explicitly specified, pending confirmation. Proposed: Confirm the unusual incomplete-codon applicability of VC-TR4, or approve always applicability. |
| FULL_RUN_DROPDOWNS | Aufgaben & Antworten!N2:N9, Aufgaben & Antworten!N10, Aufgaben & Antworten!N11:N1048576, Aufgaben & Antworten!F10, Aufgaben & Antworten!H10:I10, Aufgaben & Antworten!K10:L10 | Confirmed explanation dropdown permits four v2 labels only in N2:N9; N11 onward still permits binary correct/incorrect, and N10 plus F/H/I/K/L10 lack the surrounding validation. Preserve original template rules; approve consistent full-run validation ranges before reviewing mostly-labelled results. Proposed: Approve consistent four-way confirmed-explanation dropdowns and complete validation ranges for all full-run rows. |
| LEGACY_CONDITIONAL_FORMATTING | Kriterienbewertung A!G2:G47, Kriterienbewertung B!G2:G47, _Kriterien_Vorlage!G2:G47 | Some stored colour rules still test old Insufficient/Not assessable statuses while v2 dropdowns use Mostly correct/Mostly incorrect/Missing. Colour feedback is not a reliable indication of the v2 classification; original rules are preserved pending approved update. Proposed: Approve replacing/aligning legacy Insufficient/Not assessable color rules with current permitted statuses. |

## B. LLM-as-a-Judge readiness

No initial judge implementation was found in the tracked repository. The existing bioinformatics explanation prompt v2 is a candidate-generation prompt, not a rubric judge. It remains unchanged. The new judge module is preparation-only: no model/provider is selected, no API executor is introduced, and no real criterion assessment is generated.

The prompt includes the RE coverage/verifiability versus VC explicit-validity distinction, independent explanation assessment, no automatic RE+VC double penalty, bare-final-answer-restatement independence, alternate valid justifications and equally optimal alignments. It receives only the current task catalog, exact question/input, candidate answer/public explanation, task applicability, relevant source methodology and verified deterministic evidence. Source Methodik remains verbatim in the catalog; previous-pilot annotation provenance and obsolete metric wording are excluded from the judge-facing criterion-review payload.

Candidate model identity, answer-correctness label, human evaluations and other judge outputs are excluded by an allowlist. Two independent reviewer slots receive byte-identical methodology/reference/schema requests; slot-specific model/version/backend/settings, source run/configuration hashes, rubric/prompt versions, timestamps and request/reference hashes are in separate internal metadata. There is no voting, consensus, model choice or selection logic. Future execution must supply judge identity terms to the output filter.

Output maps deterministically to existing criterion worksheet columns A:K: task category, full task ID, criterion ID, RE/VC, exact description, applicability, status, independent justification, verbatim explanation evidence, checked flag and neutral note. Schema plus semantic validation reject missing/duplicate/unknown IDs, incorrect dimensions/status combinations, inapplicable criteria rated as applicable, missing fields, malformed JSON, nonverbatim quotes, incomplete reviews, identity statements and independent overall labels. Shared Python aggregation matches the human workbook saved formulas. No LLM-specific columns are added to the blinded reviewer sheets.

Instructions and commands: [judge preparation guide](../../../docs/rubric_v2_judge_preparation.md). Template ambiguity review and desktop Excel verification remain prerequisites to live calibration.

## C. Reference information assessment


This was a read-only inspection; no new reference-generation algorithm was implemented. All seven requested reference families already exist in public solver outputs and the persisted `datasets/pilot_v3/dataset.jsonl` `rubric.reference_evidence` field. A fresh call to `reference_properties(task_type, input)` for all 140 dataset records (20 per task type) matched both stored evidence and stored factual difficulty features exactly, with zero mismatches.

## Existing integration

- `dataset_pipeline/generate.py:143 gold_answer()` selects final answers from the public solvers; `generate():202–240` also calls `reference_properties()` and binds independent evidence to each task; `validate_records():244–271` recomputes evidence and validates JSON pointers. The docstring “Only the final answer is persisted” on `gold_answer()` describes that return projection, not the full dataset record.
- `dataset_pipeline/properties.py:52 reference_properties()` is the reusable reference-information entry point. It returns factual `(evidence, features)`, without explanation judgements or performance labels.
- `benchmark/evaluate.py:63 _reference()` projects selected intermediates into the older answer/optional-step evaluator. It is a private implementation; do not duplicate it or use answer correctness labels as judge reference evidence.
- `llm_experiments/run.py:83 evaluate_answer()` adapts to that deterministic evaluator. `llm_experiments/selection.py:14 load_dataset()` intentionally creates selected-task projections without gold/reference evidence. Thus reference evidence exists but is not already carried by every selected_tasks.json file.
- `dataset_pipeline/generate.py:274 export()` persists gold answer and task-specific rubric.reference_evidence in dataset.jsonl, while tasks.json is an answer-only evaluator adapter. `reference_explanation` remains null; factual solver evidence is not a mandatory prose explanation.

## Per-task overview

| Task type | Already available | Derivable without new algorithm | New implementation required | Supported criteria | Recommendation | Effort |
|---|---|---|---|---|---|---|
| transkription | Input strand type/direction; oriented DNA; reverse flag; output RNA orientation/sequence; per-base input-to-RNA positions and mappings. `reference_solvers/transkription.py:17 transcribe()`, properties.py:54–60. Stored evidence keys: basenschritte, orientierte_dna, rna, rna_richtung, umgekehrt, verwendete_dna_richtung. Strand metadata and length are in input/features. | Human-readable 3′→5′ template-reading explanation, coding-vs-template transformation description; sequence length; compact representative base pairs from existing basenschritte. | None for requested facts. A compact serialization/projection adapter only. | RE-T1–3, VC-T1–3. Applicability must follow authoritative rubric once its ambiguities are adjudicated. | Include input metadata, oriented DNA, RNA, reversal flag and selected/checkable base mappings; keep full per-base list in reference artifact if prompt size matters. | Low |
| hamming | Equal-length validation, all 1-based mismatch positions, mismatched nucleotide pairs and mismatch count. `reference_solvers/hamming.py:16 hamming()`, properties.py:61–68. Stored keys: abweichungen, distanz, positionen; sequence_length/comparison_class features. | Explicit lengths of both strings, matching-position samples or “all identical/all differing” facts from input and existing feature; no new comparison algorithm needed. | None. | RE-H1–2, VC-H1–3. | Existing mismatch array plus input length and count is sufficient. Preserve positional conventions and do not realign. | Low |
| translation | Fixed reading frame, skipped prefix, complete processed codons with start position/amino acid/stop flags, translated protein, first in-frame stop, ignored incomplete codon, unused suffix after stop. `reference_solvers/translation.py:19 CODON_TABLE`, `:23 translate()`; properties.py:69–81. All requested processed-codon facts are persisted. | Codon index at stop, start/end nucleotide ranges, whole supplied RNA length, complete codons after stop if explicitly needed (existing table and slicing; default do not include irrelevant suffix decoding). | None for required task semantics. | RE-TR1–3, VC-TR1–4. | Send processed codons and termination metadata; table 1 provenance; never imply start-codon search or special biological initiation. | Low |
| motivsuche | Complete candidate-window list (position/window/match boolean), sorted exact occurrence positions; window count/motif length/overlap/absence features. `reference_solvers/motivsuche.py:16 find_motif()`, properties.py:82–89. Stored keys: fenster, positionen. | Matched windows by filtering, overlapping pairs using adjacent stored starts, complete legal start interval, 1-based/supplied-strand search policy. | None. | RE-M1–3, VC-M1–4. RE-M1 truth-oriented wording conflicts with RE methodology; keep factual reference separate from that unresolved scoring decision. | Prompt projection should normally include legal start range, all matched windows and overlap facts; full window list remains available for checking specific false window claims. Do not expand prompt with every nonmatch by default. | Low |
| alignment | Specified scores; optimal terminal score; one representative optimum; full DP matrix; traceback cells; per-column/cumulative score contributions. `reference_solvers/alignment.py:39 align()`; `:80 check_alignment()` validates arbitrary proposed alignments and calculates their contributions/optimality. properties.py:10 optimal_alignment_count_capped() gives unique-vs-at-least-two optima; :90–102 persists solver facts, not tie-break text/axis labels. | DP row/column labels directly from input; any requested DP coordinate from existing matrix; representative match/mismatch/gap counts; terminal conditions; independent scoring of a presented alternative through existing check_alignment(). | No new solver needed. Enumerating **all** optima is not implemented and would be a new, potentially exponential feature; neither necessary nor recommended. Verifying arbitrary prose optimality proofs/bounds automatically would require substantial new functionality and is out of scope. | RE-A1–4, VC-A1–5. | Reference optimum is an objective score, **not an exclusive traceback**. Send score scheme, optimum and a small DP excerpt/representative score breakdown; retain full matrix in reference artifact. Accept any sequence-preserving, no-double-gap, equally optimal alignment. | Low for adapter; medium/high for optional proof checking or full optimum enumeration (defer) |
| phylo_distanz | Parsed rooted node list with parent IDs/descendant taxa/branch lengths; root; queried connecting path; MRCA; exact edge list and total. `reference_solvers/phylogenetik.py:110 parse_newick()`, `:164 distance()`, `:206 solve()`; properties.py:103–111 persists root, nodes, distance. | Path displayed as descendant clades instead of arbitrary internal labels; explicit branch sum and units carried from question; ancestor chains via existing parents. | None. General unit conversion or evolutionary-clock interpretation is not implemented and must not be inferred from arbitrary branch units. | RE-PD1–3, VC-PD1–3. | Send only relevant path, MRCA and individual lengths plus enough topology to verify selection; use canonical IDs/clades rather than drawing-dependent positions. | Low |
| phylo_verwandtschaft | Parsed rooted topology, both pair MRCAs, descendant taxa, focal ancestor chain, same-MRCA tie/ancestor-descendant relation and deterministic closer-taxon result. `reference_solvers/phylogenetik.py:184 compare_relatedness()`, `:206 solve()`; properties.py:112–125 persists root, nodes and relationship (excluding prose begruendung). Depths are factual features, not metric relatedness. | A compact topological justification from stored ancestor relationships; induced relevant subtree; canonical MRCA clade references; existing begruendung text is computed by solver but not persisted in reference_evidence. | None. No branch-length/edge-count relatedness inference should be added. | RE-PV1–3, VC-PV1–3. | Include both MRCA clades, explicit equality/ancestry relationship and focal ancestor chain. Branch distances or layout proximity are not substitutes for rooted relatedness. | Low |

## Computed but not persisted / limits

- Transcription solver `regel` (human-readable base rule) is intentionally omitted from evidence; strand type and input orientation remain in input/features. All base transformations themselves are persisted.
- Motif solver `suchrichtung` prose is omitted; task wording and position/window arrays already define direction/scope.
- Alignment solver axis strings `zeilen`, `spalten` and `tie_break` are omitted; matrix, representative traceback and contributions remain persisted. No all-optima enumeration exists.
- Phylogenetic solver root branch metadata `wurzelast_ignoriert` is omitted from the smaller evidence projection; topology, nodes and path remain. `relationship.begruendung` prose is omitted but MRCA facts/ancestor chain are persisted.
- Internal labels are canonicalized from descendant sets, not sibling order. They are implementation identifiers, not biological taxon claims.

## Edge cases / scientific limits

- All sequence APIs validate uppercase alphabets; empty DNA/RNA is allowed unless a nonempty motif is required. Ambiguous IUPAC bases and lower-case normalization are not supported. No silent normalization should be added to judge reference generation.
- Transcription supports coding/template and either displayed orientation, with RNA always 5′→3′. Coding-strand T→U substitution differs from complementary template mapping; do not force a template-only trace onto a coding-strand task.
- Hamming requires equal lengths; empty-vs-empty has zero distance. There are no shifts/gaps or alignment optimization.
- Translation accepts frames 1–3; no AUG initiation search; fixed standard table; stops at first in-frame stop, excludes stop symbol. Incomplete codons raise for policy “fehler” or are recorded for “ignorieren”; an unused suffix after an earlier stop is not an encountered incomplete terminal codon.
- Motif can be longer than DNA (zero legal windows); exact overlapping matches are included; motif must be nonempty; reverse complement is outside scope.
- Alignment uses linear integer scores, nonpositive per-character gap cost, including terminal gaps. Check equal row lengths, exact recovery of both ungapped input sequences and no double-gap columns. Co-optimal tracebacks are scientifically equivalent. Capped optimum count is 0/1/at-least-2, not an exact multiplicity.
- Newick parser deliberately excludes comments/extended Newick, restricts depth to 200, supports quoted unique labels and finite nonnegative branch lengths. Weighted distance requires explicit lengths on **all nonroot edges**, even if an omitted edge is outside the queried path; root branch length is excluded. Same-taxon distance is zero. Numerical comparisons use benchmark rel/abs tolerances 1e-12.
- Relatedness requires three distinct leaf taxa. Rooted MRCA equality permits a tie/unresolved topology; internal clade names and sibling ordering do not change the result. Branch lengths need not be present and do not determine relatedness.

## Recommended reusable architecture (proposal, not a new solver)

1. Add a small reference-information adapter around `reference_properties(task_type, input)`; retain German evidence keys or publish a documented versioned projection without duplicating scientific algorithms.
2. First resolve task ID against the dataset manifest recorded by the run; check question and complete input equality, file hashes and record uniqueness. If an old dataset is unavailable, explicitly mark a recomputed reference with input/solver hashes instead of assuming a current dataset's facts apply.
3. Persist a separate JSON/JSONL reference object with `reference_schema_version`, `task_id`, `task_type`, `input_sha256`, deterministic answer/evidence/features, `source_solver_sha256`, dataset provenance and semantic conventions. It is independent of rubric ratings and judge model identity. Never write criterion-level ratings, human labels, answer_correct or other judges' outputs into it.
4. Use a compact task-specific prompt projection plus a hash/pointer to the complete reference artifact. Include enough evidence for explicit claims; avoid full matrices/all negative windows when unnecessary. Identical criteria/methodology/reference hashes must be used for both independent judges.
5. Reference objects describe scientific truth and validation resources, not mandatory reasoning traces. A task can have equivalent valid explanations and multiple optimal alignments. Existing `check_alignment()` is the acceptance authority for an alternative alignment.
6. Separate method/rubric version from reference schema/solver versions. Cache by input SHA + solver source SHA + reference schema version. Rubric edits must not silently change biological truth or historical answer correctness.

No LLM-generated scientific reference is needed. The main missing work is packaging, provenance and compact prompt selection, not new reference-generation algorithms.


## D. Review workbook generation

The existing `scripts/build_results.py:catalogue()` supplies metadata-based campaign grouping, completion checks, task uniqueness, summary consistency and identical settings/weights checks. Each complete 14-block campaign is one full condition; its ten-task blocks are not independent full runs. A historical seven-question selection marked `full` is excluded because it does not cover the 140-task dataset. Seven completed full conditions and ten smoke conditions are present in the active run tree. Archived-only experiments were outside the requested `results/runs/` inventory.

All seven new copies contain 140 task-response rows and 920 blank criterion rows in each reviewer sheet (1,840 per workbook). Input mapping follows the actual A:O headers: A category, B full task ID, C stored difficulty, D original question, E stored public explanation, F stored automatic answer correctness mapped to correct/incorrect or blank, O candidate model. Reviewer identity/status, criterion decisions and confirmed labels remain blank. Missing public explanations remain blank rather than being reconstructed from private reasoning.

There is no designated candidate final-answer column in the authoritative template, and P1 contains the macro button. To avoid changing its schema or overwriting that control, exact structured candidate answers, raw public messages and generation status are in the adjacent `.candidates.jsonl` sidecar. Every file is hash-linked in the adjacent manifest. This is the explicit limitation of the existing column layout.

The ZIP package is copied, not reconstructed. Only the input/expanded criterion sheets, cleared formula caches in the overview and full-recalculation flags change. Every other ZIP payload is byte-identical, including VBA, hidden source sheet, styles, defined names, control drawing and relationships. Existing formula expressions/shared-formula records are preserved; G/J/M formulas extend to all 140 rows. Review-row data validation and conditional formatting follow the hidden-row copying algorithm of `KriterienAktualisieren`; source status/color inconsistencies remain documented. Main input row heights are expanded to display the verbatim multiline questions.

| Full experimental condition | Pairs | Workbook | Rubric | Validation | Remaining steps |
| --- | ---: | --- | --- | --- | --- |
| mercury-20261115:mercury-20261115-full-qwen332b-true-s42 | 140 | [Review workbook](../../../results/runs/qwen3-32b/full/Review_mercury-20261115_mercury-20261115-full-qwen332b-true-s42_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| mercury-20261115:mercury-20261115-full-qwen38b-true-s42 | 140 | [Review workbook](../../../results/runs/qwen3-8b/full/Review_mercury-20261115_mercury-20261115-full-qwen38b-true-s42_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| mercury-20261118-deepseekfix:full:deepseek70-on | 140 | [Review workbook](../../../results/runs/deepseek-r1-70b/full/Review_mercury-20261118-deepseekfix_full_deepseek70-on_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| mercury-20261118:full:qwen38-medium | 140 | [Review workbook](../../../results/runs/qwen3.8-27b/full/Review_mercury-20261118_full_qwen38-medium_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| prompt2-full-20261122:full:gptoss120-medium | 140 | [Review workbook](../../../results/runs/gpt-oss-120b/full/prompt2/Review_prompt2-full-20261122_full_gptoss120-medium_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| prompt2-full-20261122:full:qwen35-9b-on | 140 | [Review workbook](../../../results/runs/qwen3.5-9b/full/prompt2/Review_prompt2-full-20261122_full_qwen35-9b-on_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |
| qwen35-20261119-r2:full:qwen35-122b-on | 140 | [Review workbook](../../../results/runs/qwen3.5-122b/full/Review_qwen35-20261119-r2_full_qwen35-122b-on_Rubric_v2.0.xlsm) | 2.0 | Source text/IDs/formulas/920 criteria per reviewer/VBA verified | Open in Excel; Calculate Now; resolve source ambiguities; optional macro sync |

### Excluded experiments

| Experiment | Tasks | Reason |
| --- | ---: | --- |
| 20261015T091903Z-b6a13494 | 7 | not a full experiment according to campaign/task-set metadata |
| mercury-20261116-followup:mercury-20261116-format-gemma-false-s42 | 7 | not a full experiment according to campaign/task-set metadata |
| mercury-20261118-deepseekfix:smoke:deepseek70-on | 7 | not a full experiment according to campaign/task-set metadata |
| mercury-20261118:smoke:gptoss120-medium | 7 | not a full experiment according to campaign/task-set metadata |
| mercury-20261118:smoke:qwen38-medium | 7 | not a full experiment according to campaign/task-set metadata |
| qwen235-smoke-1585 | 7 | not a full experiment according to campaign/task-set metadata |
| qwen32b-pilot-on-6144-1528 | 7 | not a full experiment according to campaign/task-set metadata |
| qwen35-20261119-r2:smoke:qwen35-122b-on | 7 | not a full experiment according to campaign/task-set metadata |
| qwen35-20261119-r2:smoke:qwen35-9b-on | 7 | not a full experiment according to campaign/task-set metadata |
| qwen3_14b_screening_thinking_bounded | 7 | not a full experiment according to campaign/task-set metadata |

No review workbook existed in these active full-run directories before this task. On future runs, unchanged generated workbooks are validated and reused; modified or unmanaged workbooks are inspected for version/task coverage/reviewer fields and preserved, never overwritten. Changed source/template hashes or missing/changed answer sidecars cause an explicit refusal rather than replacement. Use a fresh report path each time.

### Reuse

```bash
python3 -m llm_experiments.review_workbooks --check --report /tmp/full-run-inventory.NEW.json
python3 -m llm_experiments.review_workbooks --report /tmp/workbook-preparation.NEW.json
python3 -m dataset_pipeline.rubric_v20  # rebuild catalog only after reviewing source changes
```

Criterion rows were initialized offline by copying the exact hidden criterion rows and replacing task IDs, with G:K cleared. The VBA source was inspected and its public procedure is `KriterienAktualisieren`; it keys evaluations by category/task/criterion and retains G:K for matching existing keys. It was not executed. To verify natively: open a generated copy in desktop Excel, enable automatic calculation, choose Calculate Now, optionally enable trusted macros and click “Kriterien aktualisieren” (or run `KriterienAktualisieren`), then verify 140 task rows and 920 rows in each reviewer sheet. Save the copy, not the authoritative template. Resolve the template’s dropdown contradictions before real reviews; re-running its macro alone does not resolve them.

## E. Tests, preservation and limitations

- `python3 -m unittest discover -s tests -q`: **209 tests passed**, including rubric v1.x compatibility, exact v2 criterion extraction, statuses/applicability, formula-equivalent aggregation/CAEER, judge blinding/validation and workbook mapping/initialization/idempotency. See [test log](test_results.txt).
- Source reference evidence/features were recomputed for all 140 tasks: zero mismatches. No new solver algorithms were implemented.
- Re-running workbook generation verified all seven existing copies without replacing them. See [idempotency check](idempotency_check.json).
- **3,828 original files checked unchanged**, including raw experiments, datasets, solvers, legacy rubrics and the current authoritative template. See [preservation verification](preservation_verification.json) and the before-hash inventory.
- The template and one populated workbook were imported/rendered read-only through Artifact Tool; main question rows were visually checked after increasing their display height. No Artifact Tool export was used, because native VBA/control preservation required copying the original OOXML package. All seven ZIP packages were structurally verified.
- **Not verified:** execution of VBA in Excel, native formula recalculation/interactive dropdown behavior, all possible macro actions, and native print layout. Formula caches are cleared and full recalculation is requested on open; no calculated explanation labels are fabricated.
- Template contradictions remain in copies. In particular, full-run confirmed-label dropdowns after row 10 are inconsistent with four-way labels, and many CF rules still use legacy status strings. No scientific methodology amendment was made.
- The unchanged standard inference runner still does not assess explanation prose. Dataset v1.1 defaults are retained; review v2.0 is explicit and separately provenance-recorded.
- An initial all-tests invocation overlapped workbook publication and hit two preservation checks; after artifact writes finished, the complete suite passed. No scientific source/result was changed by that transient race.
- No external LLM calls, new full experiments, judge selections, real LLM assessments, majority voting or consensus were performed.

## F. Prioritized calibration next steps

1. Resolve and approve the eight source-template issues above, particularly RE-M1 scope, absent VC claims, unscored/error precedence, and full-run dropdowns. Apply any approved edits to the source workbook explicitly; then rebuild and re-audit the catalog.
2. Perform the desktop Excel recalculation/button smoke check on disposable generated copies. Confirm formula results agree with Python for blank/mixed/error/mostly/all-NA cases and primary/strict CAEER denominators.
3. Define a blinded task-balanced calibration subset and the independent human review procedure; keep final-answer scoring separate.
4. Select at least two judge models in a separate decision, pin artifact/version and inference controls, and add an executor that uses the prepared request/schema and strict validator with separate internal metadata. Do not expose model/answer-correctness/reviewer labels in requests.
5. Use the existing reference adapter with dataset/input/solver provenance, reduce full DP/window evidence to appropriate compact projections if prompt size warrants it, and evaluate disagreements only under a separately approved calibration plan.

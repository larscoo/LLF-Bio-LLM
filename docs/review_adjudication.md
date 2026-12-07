# Authorized response-level final explanation classification

The researcher authorized policy v1.0 after completion of independent judge and
human assessments and before scientific performance analysis. It changes only
response-level adjudication, not scientific criterion ratings or the frozen
Rubric v2.0 aggregation. Authority and exact source/code hashes are recorded in
`results/reports/adjudication_v1/` and the adjudicated export provenance.

1. A complete, valid human review supplies the final ordinal classification,
   irrespective of either judge's classification.
2. When no human review exists, two complete, valid and exactly identical ordinal
   judge classifications supply their shared final classification.
3. Without such a result, retain null/blank final classification and require
   manual resolution. Existing invalid/incomplete human evidence always blocks
   fallback to judge consensus. Binary agreement alone does not settle ordinal
   disagreement. No averaging, voting or favored judge is used.
4. Ineligible responses keep their original eligibility/reason and null final
   ordinal/binary labels; they are not Incorrect, Missing or Not applicable.

Canonical stored ordinal labels and binary mapping come from the frozen catalog.
Complete/valid status is checked by the unchanged trusted judge validator or
Human Assessment Contract v1.1, followed by the unchanged deterministic scientific
aggregator. Scientific manual-review flags/additional errors are preserved;
the policy does not silently modify criteria or resolve those scientific notes.

The main worksheet remains exactly A–U. Independent G/J/Q remain unchanged; N is
renamed **Finale Bewertung** and is formula driven. Formula validity/completeness
guards supplement, rather than replace, validated source evidence. Adjudikation
retains the source and applied rule using its existing columns. There are no new
columns, hidden metadata helpers or worksheets. Protected scientific inputs must
not be edited as a substitute for a new validated assessment.

The original 420-response baseline is retained under
`results/reviews/consolidated/v1/analysis/`: 704 judge/75 human reviews and
4,580 judge/542 human criteria, unchanged. New adjudicated revision 2 is under
`results/reviews/consolidated/adjudicated_v2/`. Its final_explanation_classification
and final_binary_classification are the current policy outputs;
adjudication_source/rule/input states/authority are nested under adjudication.
The legacy manual confirmed_explanation_classification remains null; original
pending status is retained in adjudication.pre_adjudication_status. Current
adjudication_status distinguishes finalized human/consensus, excluded and any
future unresolved cases. Original summaries, validation_10 membership, targeted
membership and raw pre-adjudication hashes remain separate and exact.

The 352 eligible responses yield 75 human-derived and 277 consensus-derived final
labels; 68 are excluded, and zero are unresolved. Per-model process counts are in
the report. These are provenance/completeness counts, not scientific performance
metrics. No automatic criterion consensus was constructed.

Use original independent ratings for judge–judge/judge–human agreement. Do not
use consensus-derived final labels as an independent human reference or describe
them as human-verified ground truth. Keep the 38-response representative validation
population distinct from targeted selection. The previously recorded unknown
extent of LLM assistance in human assessments remains a study limitation.

All three final adjudicated masters now have researcher-confirmed warning-free
native acceptance, independent actual saved-copy revalidation and exact-byte
authoritative publication. The experimental freeze is complete. Current paths,
checksums and evidence are in `results/reports/freeze_v1/REPORT.md`; the immutable
baseline is `results/reviews/consolidated/freeze_v1/dataset.v1.json`. The original
staging/acceptance records remain historical evidence.

The prior independent dataset seal and publication registry remain unchanged.
A separately versioned successor registry binds native receipts, prior/current
bytes and explicit researcher authority. Original frozen sources still resolve
to their exact historical backups. No scientific rule, importer, rubric or prompt
was changed. The existing publication reader was extended only for this explicit
lineage; no new evaluation workflow or workbook structure was introduced.

The baseline freezes implementation, source data, eligibility, sample/targeted
selection, accepted assessments/corrections, independent/adjudicated exports,
final native workbooks and acceptance evidence by references/checksums. Hashes and
read-only files detect mutation; future changes require a new version.
`python3 -m llm_experiments.review_consolidation verify` checks the final bindings.
No scientific analysis or performance metric has been initiated. Await the
researcher's approved statistical analysis plan before starting analysis.

# Judge B candidate_03 — acceptance blocked

The active main return is unambiguous:
`results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_b/candidate_03/`.
It contains the frozen issued material, returned review_outputs and
`judge_b_candidate_03.zip`. The historical rubric_v2_standalone package has no
returned outputs. The transport ZIP contains exactly the same 134 other files
as the active directory, byte-for-byte; these are copies of one return, not
independent review sets. No scientific ratings or explanation classifications
are disclosed in this report.

## Blocking requirement

The existing private authentication utility rejects the issued assignment path:

```text
Unexpected file in frozen package: judge_b_candidate_03.zip
```

The complete return is located inside the original issued assignment directory.
Its transport ZIP is an extra file outside review_outputs and outside the frozen
inventory. The validator must authenticate that original issued path before it
can authenticate a clean returned view. Consequently, preparing a separate clean
view alone would not resolve the failed issued-package authentication.

All **21 frozen content files** and the issued manifest individually match their
private authenticated hashes. Expected manifest SHA256:
`bfe018bd0ca5396c43c2ba0d672afcac3dc2d1d0b7d3ba4d20dc2eb7ea49c4e0`.
The observed blocker is the extra transport file, not an observed content-hash
mismatch. Validation was not relaxed and no original file was moved or changed.

Per the researcher's stop-on-failure instruction, processing is paused pending
approval to relocate only the non-frozen transport ZIP to:
`results/reviews/recovery/jb03_v1/judge_b_candidate_03.zip`.
The proposed relocation would preserve exact bytes and explicitly record both
paths. It has **not** been performed. No importer/manifest rebinding or temporary
private-root substitution has been used to bypass the failed check.

## Preserved evidence

`results/reviews/recovery/jb03_v1/original_return.zip` archives all **135 files**
from the complete original directory, including the transport ZIP itself.
Archive SHA256:
`997c8eb521b97955fcf36b2daf72b0ac6c05bdfcb656dcf6bdc8c64d1d30655e`.

`preservation.json` records each original file SHA256, the original working-tree
state, all frozen-file hash checks and ZIP/directory byte comparisons. Original
scientific records, raw archives, submissions, receipts and completion evidence
remain untouched. New evidence paths are short and Windows-compatible.

## Technical acceptance status

| Requirement | Expected | Independently established so far |
|---|---:|---|
| Review coverage | 79 | 79 accepted files present; structural validity not yet established |
| Criterion coverage | 500 | 500 criterion records present; assessments not yet validated |
| Batches | 8, sizes 7 x 10 + 9 | 8 submission files and 8 raw files present; batch sizes/order/persistence not yet validated |
| Complete/incomplete reviews | Preserve actual state | Not independently determined; no completion assumption made |
| Missing/invalid/duplicate reviews | None technically missing/invalid/duplicate | Not yet validated |
| Frozen content bytes | Exact issued hashes | 21/21 content hashes and manifest match |
| Full issued-package authentication | Pass | **Fails: extra transport ZIP** |
| Handoff preparation and preflight | Pass before import | Not executed after the blocking authentication failure |
| Execution settings | Evidence-based record | Researcher reports Astra; intended B assignment is Astra/High. Actual effort/version/session/isolation evidence not yet verified. |
| Trusted import / duplicate-import check | Protected successful import | Not executed; import ledger unchanged |
| Ordinal/binary aggregation / JSON+TSV export | Validated | Not executed |
| Regression tests | Relevant handoff/import checks | Not run after the stop-on-failure gate; no passing result claimed |

No new LLM evaluation, scientific adjudication, metrics, master workbook transfer
or final human review generation occurred. No individual scientific ratings or
classifications were displayed or summarized.

**The remaining Judge B candidate_02 and candidate_01 runs should not proceed
yet.** The first-return technical checkpoint has not passed. After an approved
transport-file relocation, repeat private authentication, then the existing
handoff preparation/preflight, trusted import, aggregation/export and regression
checks before making a proceed decision. Actual execution evidence must remain
honest and separately qualified.

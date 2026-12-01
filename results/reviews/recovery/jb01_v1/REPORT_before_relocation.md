# Judge B candidate_01 — paused pending clarification

Acceptance is paused under the researcher's instruction to stop on another
validation failure. Two request/assignment mismatches must be confirmed before
relocation and processing. No scientific assessment or classification is
disclosed here; the stored counts below are inventory counts, not acceptance of
the individual assessments.

## Coverage mismatch

| Requirement | User request | Frozen issued assignment | Present in returned files, not yet validated |
|---|---:|---:|---:|
| Reviews | 133 | **140** | 140 accepted files |
| Criterion assessments | 870 | **920** | 920 criterion records |
| Batches | 13 x 10 + 3 | **14 x 10** | 14 submission files, each containing 10 records |

The original private assignment and issued manifest identify
`judge_b_candidate_01`. All 21 frozen content-file hashes individually match the
issued manifest, whose SHA256 matches the private assignment:
`16b22b68f5ee0da9f74062d4fdad1fda4a527ee58d2ef883530318d6fa33a9db`.

No task was removed or selected merely to fit the requested 133/870 counts.
Complete/incomplete, valid/invalid, missing/duplicate task counts and persistence
consistency have not yet been independently established by preflight.

## Transport filename mismatch

The explicitly authorized filename `judge_b_candidate_01.zip` does not exist in
the issued directory. The actual non-frozen transport file is:

`results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_b/candidate_01/candidate_01_review.zip`

Its SHA256 is:
`5e08fddbb377b1cbb31f1333d55fae8fa3b64dc681b893a4982bedb021ce0ff2`.

The ZIP's manifest identifies `judge_b_candidate_01` and matches the authenticated
issued manifest. All 219 ZIP members are byte-identical to corresponding source
files. This is a transport copy of the directory return, not an additional review
set. The proposed destination awaiting researcher confirmation is:

`results/reviews/recovery/jb01_v1/candidate_01_review.zip`

**No relocation has been performed.** The actual file has not been silently
treated as the differently named file in the authorization.

## Original return preserved

Before any possible relocation, all **220 original files**, including the actual
transport ZIP, were archived to:

`results/reviews/recovery/jb01_v1/original_return.zip`

Archive SHA256:
`24adba21012e808bf1717b5eb732c137eac9562ea300f343b962b02f11f0f310`.

`results/reviews/recovery/jb01_v1/preservation.json` records the full original
inventory, per-file hashes, frozen counts, ZIP/source comparisons and existing
import-ledger hashes. Every original return file remains unchanged in place.
No frozen file, assessment, raw archive, submission, receipt, manifest or import
ledger entry was modified.

## Processing status and required confirmation

- Handoff preparation and private-authenticated preflight: **not executed**.
- Full scientific-record validation and execution metadata verification:
  **not executed**.
- Trusted import, duplicate-import test, deterministic aggregation and Excel-ready
  export: **not executed**.
- Regression tests: **not run after this stop gate**; no new passing result is
  claimed and no validation requirement was relaxed.
- Further LLM evaluations, scientific adjudication and scientific metrics:
  **not performed**.

Confirm whether to use the frozen **140 reviews / 920 criteria / 14 x 10 batches**
and relocate the actual **candidate_01_review.zip** to the evidence directory.
Then the unchanged candidate_03 acceptance workflow can resume. Until that
confirmation and successful downstream validation, **candidate_01 technical
acceptance is not established**.

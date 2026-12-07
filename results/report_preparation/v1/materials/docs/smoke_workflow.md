# Technical smoke-test acceptance and current judge configuration

The completed technical smoke outputs were independently validated, imported,
aggregated and exported through the existing trusted workflow. Fourteen valid
reviews and 92 criterion assessments are retained, including two incomplete
alignment reviews, five manual-review indications under the existing validator
contract and two additional scientific errors. No scientific reassessment or
adjudication was performed.

Current researcher-approved assignment (configuration amendment v1.1):

| Slot | Model | Reasoning | Evidence status |
| --- | --- | --- | --- |
| A | GPT-6.2 Sol | High | Researcher-reported; UI/session telemetry unavailable |
| B | GPT-6.2 Astra | High | Researcher-reported; UI/session telemetry unavailable |

The earlier opposite assignment remains in the original issued manifests as
historical provenance. The current private index is
`results/reviews/current_judge_configuration.v1_1.json`; trusted acceptance imports
use the versioned amended private manifest under
`results/reports/smoke_final_acceptance/verification/acceptance_experiment/`.
The existing researcher-authored main/smoke configuration documents already agree
with the swapped roles and were not rewritten. Actual model versions, session
IDs/timestamps, permission enforcement, memory/custom-instruction settings and
observed High effort were not independently established from the returned files.

All six main evaluation packages remain unchanged. They retain historically
unassigned private model metadata, while their neutral A/B slots and identical
scientific material are compatible with the updated mapping. Before experimental
freeze, retain the approved private amendment with the main manifest and record
actual per-session metadata for the six main sessions. This does not require a
judge-facing prompt/rubric/input change. Any modification of the issued main
manifest/distribution needs a separately authorized, versioned change; none was
made during acceptance.

At first inspection the returned smoke folders contained duplicate submissions/reports outside
`review_outputs`. Their frozen files match issuance, but the strict inventory
checker rejects those extras. Acceptance archives the complete originals and
uses explicitly documented manifest-exact projections for the unchanged trusted
importer. No original review or instruction is repaired, rewritten or discarded.
All supplemental files remain in the evidence archive. Available batch receipts,
raw hashes and duplicate snapshots support content preservation; authenticated
pause-time accepted-file hashes and complete session chronology are unavailable.

During verification, twelve root-level duplicate reports/submissions were removed
from the working return folders and two Finder metadata files appeared. This
verification did not perform or revert that change. All removed copies are
preserved byte-for-byte in the evidence archive; canonical submissions, accepted
records, frozen files, main packages and master workbooks remain unchanged.
The post-verification source recheck records the change separately from the
earlier acceptance snapshot. Actor attribution is not assumed.
The researcher subsequently confirmed that both the accidental placement and
cleanup of those duplicate copies were their own actions, not judge behavior.
The source-change confirmation is retained as a separate provenance addendum.

**Readiness: READY FOR EXPERIMENTAL FREEZE WITH DOCUMENTED LIMITATIONS.**
The researchers retain the freeze decision. The main evaluation has not started,
and this acceptance does not declare the configuration experimentally frozen.
Native Excel import is not claimed: exact import-ready JSON/TSV and structured
sidecars were verified without opening or changing the three master workbooks.

See the [technical acceptance report](../results/reports/smoke_final_acceptance/README.md)
for exact artifacts, test results, the acceptance checklist and reproducible
commands. Scientific agreement, CAEER and scientific quality rates were not
calculated from the smoke outputs or used for calibration.

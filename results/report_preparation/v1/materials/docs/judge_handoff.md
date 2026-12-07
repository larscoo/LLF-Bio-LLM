# Judge return handoff and byte-preservation checklist

Run commands from the repository root. This guide supplements the frozen package
instructions; it does not replace them or relax validation. No inference is run by
the commands below.

## Before Judge B starts

1. Obtain the complete issued package for exactly one candidate from
   `results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_b/`.
   Preserve `package_manifest.json` and every listed frozen file. Do not copy only
   task inputs or `review_outputs`.
2. Have the researcher authenticate that issued package with the existing private
   manifest. Preserve its manifest SHA256 separately. Use a short external working
   directory (for example `C:\\jr\\b01`) and a separate isolated session/workspace
   for each candidate. Do not expose private configuration or candidate mappings
   to the judge. Use ZIP transport rather than committing deeply nested expanded
   copies on Windows.
3. Confirm and record the actual intended Judge B model and High effort in the
   execution environment for each session. Record only known model/version,
   reasoning settings, environment, session identifiers and start/end times.
   Distinguish intended, observed, researcher-reported and independently verified
   evidence. Never infer actual settings from a folder name or assignment alone.
4. Preserve the issued task order, batch size, rubric, reference evidence,
   scientific prompt, validator and persistence protocol. Save outputs only under
   the package's canonical `review_outputs` structure. Retain receipts, raw
   archives, submissions, checks and completion report. Do not edit accepted
   reviews after persistence; keep proposed scientific errata separate.

## Before and after transport

Do not open/save JSONL or raw archives in editors that change line endings. A
hash-named raw file authenticates bytes, not merely equivalent parsed JSON.
Avoid redundant extracted packages, competing consolidated review files and ZIPs
inside the operational output directory. Preserve unexpected extras in the full
original archive; do not delete them to make validation pass.

The new preparation utility archives the full return, projects an explicit clean
copy and reports excluded transport extras. It never rewrites raw bytes, repairs
hash mismatches or modifies the original. Use a fresh short destination:

```sh
python3 -B -m llm_experiments.judge_handoff prepare \
  --package /path/to/complete_return \
  --output /path/to/new_handoff \
  --expected-manifest-sha256 ISSUED_MANIFEST_SHA256
```

Retain `original.zip` and `handoff.json`; deliver the entire `package` directory
as one ZIP. The manifest hash must come from the researcher's authenticated issued
assignment, not from an untrusted return. Without private authentication, the
utility's checks establish internal consistency only. Run it before transport,
and privately revalidate the returned copy after transport:

```sh
python3 -B -m llm_experiments.judge_handoff preflight \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --package-id judge_b_candidate_01 \
  --package /path/to/received/package \
  --output /path/to/new_b01_preflight.json
```

Use candidate_02/candidate_03 for subsequent assignments. An exit code of 2
indicates provenance issues. A thrown validation error is also a failed handoff.
Do not bypass either. Technical readiness does not establish scientific truth or
verify actual model settings. Legitimately unresolved scientific assessments
remain incomplete/manual-review records, not invented scores.

## Import the first completed B return before continuing

The researcher should inspect the first preflight report and available actual
execution evidence, then use the existing importer. Choose unused destinations;
do not overwrite outputs or delete ledger receipts to permit repeat imports.
The execution metadata file is private and must follow existing workflow fields.

```sh
python3 -B -m llm_experiments.judge_import import \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --package-id judge_b_candidate_01 \
  --returned-package /path/to/received/package \
  --execution-metadata /path/to/private/b01_execution.json \
  --output results/reviews/imports/jb_01

python3 -B -m llm_experiments.judge_import aggregate \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported results/reviews/imports/jb_01 \
  --output results/reviews/imports/jb_01/aggregations.jsonl

python3 -B -m llm_experiments.judge_import export-excel \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported results/reviews/imports/jb_01 \
  --output results/reviews/imports/jb_01/excel_ready
```

Accept the first transport/import/export handoff before the other two runs.
Do not calculate final metrics as part of this technical checkpoint. Judge A's
unconfirmed actual settings must still be resolved before final experimental
acceptance or claims about judge configuration/independence.

## Git line-ending prevention

The A recovery found LF working copies whose recorded raw SHA256 values match
exact CRLF reconstructions, and a CRLF transport manifest versus the authenticated
LF issued manifest. Local `core.autocrlf` and `core.eol` are unset. Historical
conversion is consistent with the evidence, but its actor, time and mechanism
are not independently established.

The only attributes added in this recovery protect new recovery/import trees:

```gitattributes
results/reviews/recovery/** -text
results/reviews/imports/** -text
```

Proposed additional protection, **not applied to historical/frozen roots**:

```gitattributes
results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/** -text
results/reviews/rubric_v2_standalone_v1_1/private/** -text
results/reviews/rubric_v2_standalone_v1_1/import_history/** -text
```

Review these additions before future handoff commits, and verify staged blob
hashes against recorded hashes. Unsetting `text` disables Git end-of-line
conversion for matching files ([official Git documentation](https://git-scm.com/docs/gitattributes#_text)).
Do not run `git add --renormalize`, change historical records, or reset a checkout
to repair transport. Archive originals, investigate, and recover only in fresh
copies when exact pre-existing hashes authenticate the proposed bytes.

# Repository cleanup — 19 November 2026

Checkpoint: `23f54fc53c569b2a68f034b7fc5565597b487f18` · Branch: `fix/repository-cleanup`. This change is local; no server or Slurm state was modified.

## New entry points

- [Short project README](../README.md)
- [Generated results](../results/README.md), [original-answer catalogue](../results/runs.md), and machine-readable `results/index.json`
- [Mercury operations](mercury.md) and common `scripts/mercury/campaign.py`
- [Fabian's four preserved experiments](../experiments/runs/fabian/README.md)

## Moved

| Previous path | Current path |
| --- | --- |
| `mercury_artifacts/reports` | `results/reports` |
| `experiments/fabian/runs` | `experiments/runs/fabian` |
| `experiments/fabian/import_validation.json` | `experiments/runs/fabian/import_validation.json` |
| `mercury_artifacts/campaigns/20261115` | `experiments/legacy/mercury/20261115` |
| `mercury_artifacts/campaigns/20261116-followup` | `experiments/legacy/mercury/20261116-followup` |
| `run3_truncated_traces.json` | `experiments/error_analysis/exports/run3_truncated_traces.json` |
| `docs/Run2_Rubric_v1.1_Development.xlsx` | `Deliverables/reviews/Run2_Rubric_v1.1_Development.xlsx` |
| `docs/Review_Template_Rubric_v1_1_Macro.xlsm` | `Deliverables/reviews/Review_Template_Rubric_v1_1_Macro.xlsm` |
| `docs/Qwen3_Run2_Rubric_v1_1_Review.xlsx` | `Deliverables/reviews/Qwen3_Run2_Rubric_v1_1_Review.xlsx` |
| `docs/Run2_Run3_Rubric_v1.1_Review.xlsx` | `Deliverables/reviews/Run2_Run3_Rubric_v1.1_Review.xlsx` |
| `docs/Qwen3_Smoke_Rubric_v1_Manual_Review.xlsx` | `Deliverables/reviews/Qwen3_Smoke_Rubric_v1_Manual_Review.xlsx` |

The two long original READMEs are retained under `docs/legacy/`, with links adjusted. Existing root-level code packages and current Mercury campaign paths remain unchanged. Historical campaign snapshots are evidence, not operational scripts.

## Removed

- **78 empty runtime locks** from completed local runs, including Fabian's four locks. No lock from an active/interrupted marker or held local lock was removed.
- **16 ignored local cache/metadata files** (`__pycache__`, bytecode and `.DS_Store`), excluding virtual environments, `.git` and local backup archives.
- Git ignore rules now explicitly cover virtual environments and runtime `run.lock` files.

Exact removed lock paths and their empty-file hashes are listed in the [machine-readable manifest](repository-cleanup-manifest.json). No model response, original configuration, selected task, original summary, schema or session record was deleted. Source snapshots, unsuccessful results, repair histories, validation records and reviewed workbooks are retained.

## Preserved scientific provenance

Original input/import manifests retain their recorded paths and hashes. The cleanup map resolves those paths to their current locations and records explicit exceptions only for the removed empty runtime locks. Use:

```bash
python3 scripts/verify_artifacts.py
python3 scripts/build_results.py --check
python3 -m unittest discover -s tests
```

The generated catalogue groups disjoint Slurm blocks only when task IDs, settings, prompt, dataset and weights agree. Targeted retries and historical repaired canonical views are separate from complete baseline conditions. Historical November 8 summary entries retain archive/member hashes rather than pretending the ignored archives are tracked raw runs.

## Deliberately retained

- All four Fabian conditions: different Thinking controls/output budgets, not duplicate experiments.
- Current DeepSeek private runner source and compatibility scripts: required to describe and support the deployed experiment.
- Historical runtime logs and original source backups: useful provenance, not assumed redundant.
- Local `.venv` and ignored TAR archives: not deleted.
- Original current server command paths: no deployment or Git pull was performed on Mercury.

## Validation performed

- **158 offline tests passed** (149 existing tests and nine new catalogue/entry-point tests).
- Generated tables/index pass the deterministic `--check` comparison.
- **1,120 original import entries** and **three historical archive summaries** pass provenance verification after applying the relocation map.
- The complete post-cleanup checkpoint inventory passes `python3 scripts/verify_artifacts.py --all-checkpoint-files`. This extra mode pins the cleanup snapshot; later intentional code/documentation edits can legitimately differ. The default checks protected research artifacts.
- Current main and isolated DeepSeek campaign source/data validation both pass without changing their pinned inputs.
- All 31 maintained/historical documentation files checked have valid local file links and heading anchors.
- Fabian's original scientific files retain their original hashes and scores: **0/7, 2/7, 4/7 and 5/7**.
- Git whitespace checks pass. No server interaction, model inference, commit or push was performed during cleanup.

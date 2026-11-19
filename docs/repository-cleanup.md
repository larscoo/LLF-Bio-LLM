# Local repository cleanup — 19 November 2026

Checkpoint: `23f54fc53c569b2a68f034b7fc5565597b487f18`; branch `fix/repository-cleanup`. Mercury was not modified.

## Current structure

| Location | Contents |
| --- | --- |
| `results/runs/<model>/smoke/` | Best complete seven-question experiment per model |
| `results/runs/<model>/full/` | Best complete 140-question experiment per model, where available |
| `results/archives/runs/` | Other original runs, including Fabian’s four conditions; versioned in Git |
| `results/reports/` | Analyses and written reports |
| `results/provenance/` | Validation JSON, import manifests, original campaign plans, source snapshots and logs |
| `results/archives/` | Local TAR packages and checksums; these backup files are ignored by Git |
| `scripts/mercury/` | Shared preparation, submit, status, backup and package tools |
| `llm_experiments/` | Python code for running and evaluating models |
| `docs/` | Written instructions; JSON validation files moved to provenance |

The old top-level `experiments/` and `mercury_artifacts/` folders have been consolidated into these locations. Review workbooks are under `Deliverables/reviews/`. Historical README snapshots remain under `docs/legacy/`.

## Best-run selection

Selection is separate for seven and 140 questions. Highest overall final-answer success wins among complete original experiments. Ties prefer fewer non-evaluable outcomes, then a smaller output budget, then a stable experiment ID. Targeted retries and repaired views do not qualify. Different budgets, model settings and smoke selections limit cross-setting comparisons.

There are **nine selected seven-question runs and four selected 140-question runs**. A full experiment comprising fourteen Slurm blocks remains one experiment under `full/blocks/`. Legacy LM Studio models are preserved in the folder index but excluded from the main Mercury overview.

See [selected runs](../results/runs/README.md), [all historical comparisons](../results/comparisons.md), [all original answers](../results/runs.md), and [selection metadata](../results/provenance/selections/best-runs.json).

## What was removed

Only **78 empty runtime locks** and **16 ignored cache/metadata files** were removed. No model answer, original configuration, selected question, summary, schema or execution record was deleted. Fabian’s four conditions are different experiments and remain archived with their original scores: 0/7, 2/7, 4/7 and 5/7.

Original import manifests and scientific data retain their bytes. The [cleanup inventory](../results/provenance/layout/repository-cleanup-manifest.json) maps historical paths to current files. Historical absolute paths inside original records remain unchanged deliberately.

## Verification

```bash
python3 scripts/build_results.py --check
python3 scripts/select_best_runs.py
python3 scripts/verify_artifacts.py
python3 -m unittest discover -s tests
```

The catalogue reads both selected and archived records and groups full blocks only when task IDs, settings, prompt, dataset and weights agree. Local imported results do not describe live Slurm state. The three November 8 archive-summary entries retain checksummed provenance; they are not reconstructed raw runs.

The server still uses its deployed paths. See [Mercury instructions](mercury.md) before a future deployment. No inference, commit, push or server operation was performed during this cleanup.

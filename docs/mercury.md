# Mercury workflow

Server: `mercury.fhgr.ch` · Project: `/scratch/coolslars/LLF-Bio-LLM-mercury/project`.

## Current server: leave the deployed layout alone

This cleanup changed **only the local checkout**. Mercury still has the old deployed directories. While DeepSeek is running, continue using the commands already installed there:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source .mercury-venv/bin/activate
squeue -u "$USER"
python mercury_artifacts/campaigns/20261118/status.py
python mercury_artifacts/campaigns/20261118-deepseekfix/status.py
```

After those jobs finish, their existing backup commands remain:

```bash
python mercury_artifacts/campaigns/20261118/backup.py
python mercury_artifacts/campaigns/20261118-deepseekfix/backup.py
```

Download archives and checksums to **`results/archives/` on the Mac**. Do not deploy, Git-pull, rename server directories or restart jobs as part of this local change. A later deployment must first preserve/import all server results, state journals and submission reservations.

## New local layout

| Location | Role |
| --- | --- |
| [scripts/mercury/](../scripts/mercury/README.md) | One shared implementation for future plans, status, submit and backup |
| [results/runs/](../results/runs/README.md) | Best runs per model and question count |
| [results/provenance/](../results/provenance/README.md) | Historical plans, logs, source snapshots, manifests and new frozen plans |
| `results/archives/` | Versioned original runs under `runs/`; TAR uploads/backups ignored by Git |
| [results/README.md](../results/README.md) | Generated comparison |

These commands read the **local imported files**, not live Slurm state:

```bash
python3 scripts/mercury/campaign.py list
python3 scripts/mercury/campaign.py status
python3 scripts/mercury/campaign.py status --campaign 20261118-deepseekfix
```

Old campaign scripts under provenance are preserved byte-for-byte as research evidence; they are not operational entry points in the new layout. Their recorded paths and hashes describe the original deployment.

## Future experiments: prepare a new plan first

The shared engine refuses to resubmit a historical plan. Edit a copy of [example_campaign.json](../scripts/mercury/example_campaign.json), then choose a new campaign ID:

```bash
python3 scripts/mercury/campaign.py prepare \
  --config scripts/mercury/example_campaign.json --id future-comparison-01
```

Preparation is offline: no model discovery, downloads, Slurm calls or inference. It selects the fixed seven smoke tasks and all 140 full tasks, creates fresh run IDs and freezes exact source/dataset inputs under `results/provenance/campaigns/future-comparison-01/source_snapshot/`. The explicit DeepSeek compatibility source is taken from the preserved pinned snapshot; other models use the current shared runner.

Only **after a separate deployment to Mercury**, and from its updated project checkout, use:

```bash
python scripts/mercury/campaign.py submit \
  --campaign future-comparison-01 --phase smoke --dry-run
```

Remove `--dry-run` when submission is intended. Inspect all seven terminal outputs before the full phase. Incorrect scientific answers are not a gate failure; transport, unsupported Thinking controls, unacknowledged truncations and malformed complete outputs remain separate technical failures.

```bash
python scripts/mercury/campaign.py submit \
  --campaign future-comparison-01 --phase full --condition qwen38-medium \
  --allow-smoke-truncation --dry-run
```

The acknowledgement accepts only completed length stops with no scientific score, is saved with the smoke-response hash, and is rechecked for every full block. Full arrays have fourteen disjoint ten-question tasks and `%1` concurrency. Existing run directories and ambiguous submission records are never silently overwritten or retried.

## Backup and recovery in the new layout

```bash
python3 scripts/mercury/campaign.py backup --campaign 20261118
```

This local command creates a new archive containing only the campaign evidence and its recorded run directories, with a SHA-256 companion. It rejects active request markers and existing output names. It does not fetch anything from the server.

After committing the new layout, create a fresh recovery package with:

```bash
python3 scripts/mercury/build_package.py . \
  --output results/archives/LLF-Bio-LLM-new-layout.tar.gz
```

The package builder uses tracked working-tree files; commit/add the new layout before packaging. It excludes local environments, caches and ignored archives. For the historical v2 package procedure, see [recovery instructions](mercury-recovery.md). That old package intentionally restores its own older layout.

## Prepared Qwen3.5 comparison

The [Qwen3.5 9B versus 122B guide](qwen35-comparison.md) contains the ready upload package, isolated-directory setup, four smoke submissions, full-run gates and result-backup commands. The 9B conditions request one A100; the 122B conditions request both A100s. All server commands are run by the user.

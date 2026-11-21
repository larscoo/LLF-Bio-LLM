# Mercury tools

One operating entry point: `python3 scripts/mercury/campaign.py`.

| Command | Action |
| --- | --- |
| `list` | List local archived and newly prepared plans |
| `status` | Read local response progress; no network calls |
| `prepare --config FILE --id NEW_ID` | Freeze sources and create fresh smoke/full task IDs offline |
| `submit --campaign ID --phase smoke\|full --dry-run` | Validate a new v2 plan and show its Slurm command |
| `submit --campaign ID --phase smoke\|full` | Explicitly submit a new plan on Mercury |
| `backup --campaign ID` | Archive that campaign and its original runs locally |

Historical plans are read-only. They cannot be resubmitted through this entry point. `--allow-smoke-truncation` requires an explicit full-phase submission and preserves failure outcomes and budgets. Runtime resources are one or two A100 GPUs per condition (`gpus`, default 1), eight CPUs, 128 GB host RAM and twelve hours; full arrays run at most one ten-task block at a time per condition.

`engine.py`, `run_job.py` and `run_job.sh` implement the common batch runtime. `build_package.py` and `templates/` build recovery snapshots. Historical installers, one-off fixes and private source snapshots are preserved under [results/provenance/](../../results/provenance/README.md).

See [the Mercury guide](../../docs/mercury.md) before deploying or running jobs. No server change is part of this local migration.

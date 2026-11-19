# Provenance and historical evidence

| Directory / file | Contents |
| --- | --- |
| `campaigns/` | Preserved deployed campaign plans, scripts, metadata, status and logs; new v2 plans store their frozen inputs and state here too |
| `history/` | Older completed campaign evidence |
| `reviews/` | Machine-readable offline analyses and original import manifests |
| `server-logs/` | Historical server logs |
| `layout/` | Current relocation inventory and preserved intermediate cleanup evidence |
| `validation/`, `selections/` | Validation JSON and the best-run selection |
| `legacy-summaries.json` | Three reviewed November 8 summaries with archive/member hashes |

Original files are not rewritten to pretend that they were generated in the new layout. Use [the current relocation map](layout/repository-cleanup-manifest.json) and `python3 scripts/verify_artifacts.py` to verify those recorded paths and hashes. Frozen campaign scripts/source snapshots are historical evidence, not commands to execute from their new location.

Current operational code lives only in [scripts/mercury/](../../scripts/mercury/README.md). New plans get unique IDs and source snapshots; archived plans remain read-only. Human-readable comparisons are under [results/reports/](../reports/) and [the overview](../README.md).

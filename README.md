# LLF-Bio-LLM

A reproducible comparison of language models on **140 classical bioinformatics questions**, with deterministic reference solvers and scientific final-answer evaluation. Seven-question smoke tests check one task of each type before larger experiments. Explanation quality is recorded for review but is not automatically graded.

## Start here

| I want to… | Go to |
| --- | --- |
| See model results, with Thinking on/off separated | [Results overview](results/README.md) |
| Find original model answers and exact settings | [Run catalogue](results/runs.md) |
| Start or test the project locally | [Getting started](docs/getting_started.md) |
| Run jobs, check progress or back up Mercury | [Mercury guide](docs/mercury.md) |
| Understand task selection, token budgets and scoring | [Methodology](docs/methodology.md) |
| Understand or generate datasets | [Datasets](docs/datasets.md) |
| Prepare anonymous Rubric v2.0 reviews without model calls | [Judge preparation](docs/rubric_v2_judge_preparation.md) |
| Distribute isolated final-study Codex reviews; validate, import and aggregate offline | [Standalone scientific review](docs/standalone_judge_review.md) |
| Understand scientific response eligibility, exclusions and completion-conditioned metrics | [Response eligibility](docs/response_eligibility.md) |
| Prepare or conduct the two isolated technical judge smoke sessions | [Smoke-test package index](results/reviews/rubric_v2_smoke_test_v1_0/README.md) |
| Inspect completed smoke-test acceptance and current judge assignments | [Technical acceptance](docs/judge_smoke_acceptance.md) |
| Inspect Fabian's four experiments | [Fabian's runs](results/archives/runs/fabian/README.md) |
| Review what was moved or removed | [Cleanup report](docs/repository-cleanup.md) |

## Quick local check

Python 3.10 or later; the core runner and evaluator use the standard library.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m unittest discover -s tests

# Prepare seven questions without contacting a model.
python3 -m llm_experiments.run --backend ollama --model qwen3:8b \
  --selection smoke --selection-seed 42 --prepare-only
```

## Repository map

| Directory | Contents |
| --- | --- |
| `results/` | Comparison, original runs, reports, provenance and local archives |
| `llm_experiments/` | Shared model adapters and experiment execution |
| `scripts/mercury/` | Common server planning, submit, status, backup and recovery tools |
| `docs/` | Setup, method, dataset and server instructions |
| `datasets/`, `dataset_pipeline/` | Versioned questions and reproducible generation |
| `reference_solvers/`, `benchmark/` | Deterministic solutions and answer evaluation |
| `tests/` | Offline tests; no downloads or real inference |
| `Deliverables/`, `Literature/` | Documents, review workbooks and research literature |

## Refresh results

```bash
python3 scripts/build_results.py
python3 scripts/build_results.py --check
python3 scripts/verify_artifacts.py
```

The catalogue groups a full Slurm array into one 140-question condition and keeps smoke tests, targeted retries and repaired historical views separate. It reads saved records; these commands do not submit jobs or call an LLM.

## Restore Mercury after a complete reset

See the [recovery guide](docs/mercury-recovery.md). Mercury still uses its deployed old layout. This local migration does not change server files or active jobs; see the server guide before any later deployment.

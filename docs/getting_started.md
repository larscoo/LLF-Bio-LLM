# Getting started

Run commands from the repository root. Python 3.10+ is required. No third-party Python packages are needed for dataset generation, the core runner, reference solvers or offline tests.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m unittest discover -s tests
```

## Prepare an experiment without inference

```bash
python3 -m llm_experiments.run --backend ollama --model qwen3:8b \
  --selection smoke --selection-seed 42 --prepare-only
```

This saves the configuration and question selection under a fresh `results/archives/runs/` directory. It does not connect to Ollama, download a model or generate answers. Existing run IDs are not overwritten.

## Run a local model

A locally installed model and a running Ollama server are required. Example with the shared dataset and explicit JSON Schema:

```bash
python3 -m llm_experiments.run \
  --backend ollama --endpoint http://127.0.0.1:11434 \
  --model qwen3:8b --selection smoke --selection-seed 42 \
  --thinking true --structured-output schema \
  --temperature 0 --seed 42 \
  --context-size 40960 --max-tokens 32768 --timeout 2400
```

The model must fit the available hardware. See the [Mercury guide](mercury.md) for the server workflow and [backend details](local_llm_experiments.md) for output fields, discovery and interrupted runs. LM Studio history is retained; its setup is documented [separately](lmstudio_backend.md).

## Find and refresh results

- [Model comparison](../results/README.md): seven and 140 questions, Thinking separated.
- [Original answers](../results/runs.md): links to `responses.jsonl`, configuration and summaries.
- [Fabian's experiments](../results/archives/runs/fabian/README.md): four distinct token/Thinking conditions.

```bash
python3 scripts/build_results.py
python3 scripts/build_results.py --check
python3 scripts/verify_artifacts.py
```

The summary generator never makes model requests. Historical response files are not rewritten when rebuilding the catalogue.

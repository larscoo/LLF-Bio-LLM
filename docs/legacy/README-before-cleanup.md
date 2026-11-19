> Historical documentation from checkpoint `23f54fc`. See the [current project entry point](../../README.md) and [results](../../results/README.md). Paths in links have been adjusted; experiment records are unchanged.

# LLF-Bio-LLM

## Local LLM pilot (LM Studio or Ollama)

```sh
python3 -m llm_experiments.run --backend lmstudio --lmstudio-api native --base-url http://127.0.0.1:1234/v1 --mode smoke --model qwen/qwen3-8b --temperature 0 --thinking false
```

Collects seven answers with scientific explanations using the existing dataset
and answer evaluator. Use `--selection stratified` for 21 questions or
`--prepare-only` to save selection/configuration without HTTP requests. Explanations
remain unassessed; existing datasets and reference solvers are preserved.
LM Studio uses its native API by default, with request-level `reasoning: "off"`
for `--thinking false`. Response metadata checks for consistency with that control.
See [LM Studio setup and backend differences](../lmstudio_backend.md) or
[Ollama setup, result formats and resume](../local_llm_experiments.md).

## Generate a question-and-answer dataset

```sh
python3 -m dataset_pipeline.generate
```

Creates **140 new English questions and reference-solver answers** in
`datasets/pilot_v3/`: 20 per question type across all six solver families
(phylogenetics has distance and relatedness subtypes). The seed and sample size
are configurable. Existing output directories are never overwritten.

- `dataset.jsonl`: questions, inputs, gold answers, difficulty, rubric/evidence and null reference explanations.
- `questions.jsonl`: questions only, for future model runs without exposing answers.
- `tasks.json`: compatible inputs for the existing answer-only evaluator.
- `manifest.json`: generation settings, counts and source/data hashes.
- `rubrics.v1.1.json`: seven shared explanation catalogs, 46 criteria (21 RE, 25 VC).

Questions use original wording guided by Rosalind's input/output structure and
BioinformaticsBench's explicit response formats. Difficulty is a deterministic
heuristic; Rubric v1.1 defines explanation criteria and validates human annotation
records without automatically judging explanation text. Neither is empirically validated. No model calls or external
dependencies are needed. The original `datasets/pilot_v1/` is preserved, including
all 140 IDs, inputs and gold answers. Only translation question wording is clarified.

```sh
python3 -m dataset_pipeline.generate --seed 42 --per-type 50 --output datasets/pilot_350
```

See [generation, dataset schema, source mappings and validation](../dataset_pipeline.md).
See [exact difficulty rules](../difficulty_and_rubric.md) and
[Rubric v1.1 annotation guidelines and migration report](../rubric_v1.1_migration.md).
Historical v1.0 catalogs, datasets and experiment results remain unchanged.
Use `python3 -m dataset_pipeline.migrate_rubric --source datasets/pilot_v2 --output datasets/NEW_DIRECTORY --new-assessments`
to rebind an existing dataset safely; old criterion scores are never copied.

```sh
python3 -m dataset_pipeline.validate --run-tests --report docs/dataset_validation_v3.json
```

## Deterministic reference solvers

Six bioinformatics task types with built-in examples, structured results and
automated tests. Requires Python 3.10 or later; no external dependencies.

Edit the task variables in the **AUFGABE HIER EINTRAGEN** section of the relevant
script, then run it, for example:

```sh
python3 reference_solvers/transkription.py
python3 reference_solvers/hamming.py
python3 reference_solvers/translation.py
python3 reference_solvers/motivsuche.py
python3 reference_solvers/alignment.py
python3 reference_solvers/phylogenetik.py
```

See [task types, conventions, worked examples and validation methods](../aufgabentypen_und_referenzsolver.md).

Run all tests, including the six executable examples:

```sh
python3 -m unittest discover -s tests -v
```

The solvers check final answers and structured intermediate values. They do not
provide a complete automatic assessment of arbitrary natural-language explanations.

## Files and how they work

All six solvers follow the same pattern: **Edit the task variables at the top,
run the file, and obtain the result and intermediate steps.** The calculations
are implemented as functions that can also be imported.

| File | How it works |
| --- | --- |
| [transkription.py](../../reference_solvers/transkription.py) | Reads DNA, strand type and direction. Reverses the sequence when necessary. For a coding strand, replaces T with U; for a template strand, generates complementary RNA bases. The result is always RNA in the 5′→3′ direction. |
| [hamming.py](../../reference_solvers/hamming.py) | Checks that both DNA sequences have equal length. Compares them position by position and collects mismatched base pairs. The number of mismatches is the Hamming distance. |
| [translation.py](../../reference_solvers/translation.py) | Splits RNA into groups of three from the selected reading frame. Looks up each codon in the genetic code table and builds the amino acid sequence. Translation ends at the first stop codon. Depending on the setting, incomplete codons cause an error or are logged and ignored. |
| [motivsuche.py](../../reference_solvers/motivsuche.py) | Slides a window of the motif's length along the DNA, one base at a time. Compares each window with the motif and records matching start positions, including overlapping matches. |
| [alignment.py](../../reference_solvers/alignment.py) | Builds a Needleman–Wunsch matrix, with each cell containing the best score for two sequence prefixes. A traceback through the matrix produces an optimal alignment. `check_alignment()` also checks submitted alignments for valid structure, correct score and optimality. |
| [phylogenetik.py](../../reference_solvers/phylogenetik.py) | Parses Newick text into a tree with parent and child nodes. For distances, finds the connecting path and sums its branch lengths. For relatedness, compares the most recent common ancestors independently of branch lengths. |

Supporting files:

| File | Purpose |
| --- | --- |
| [_common.py](../../reference_solvers/_common.py) | Shared helpers for sequence alphabet validation, text table formatting, text/JSON output selection and readable input error messages. |
| [\_\_init\_\_.py](../../reference_solvers/__init__.py) | Marks `reference_solvers` as a Python package; contains no calculations. |
| [tests/test_reference_solvers.py](../../tests/test_reference_solvers.py) | Tests examples, edge cases and invalid inputs. Also checks alignments by exhaustive enumeration of small cases and tree distances using a separate graph-based method. |
| [docs/aufgabentypen_und_referenzsolver.md](../aufgabentypen_und_referenzsolver.md) | Explains the tasks, assumptions, algorithms, examples, output formats and limitations in detail. |

### Readable output and JSON

By default, all six scripts produce readable text reports containing the input,
final answer and key intermediate steps:

- Transcription: orientation, transformation rule and base mappings.
- Hamming distance: highlighted mismatches and a table of base pairs.
- Translation: codon mappings, stop codon and any remaining bases.
- Motif search: match positions and checked windows.
- Alignment: aligned sequences, column scores, DP matrix and candidate validation.
- Phylogenetics: tree visualization, connecting paths and relatedness explanation.

JSON supports automated benchmark evaluation: programs can directly read, store
and compare final answers and intermediate values. Text reports make manual
inspection easier.

### Tree visualization

By default, `phylogenetik.py` displays a tree, distance calculations with their
connecting paths, and a readable explanation of relatedness. Internal nodes use
short labels such as `V1` and `V2`; their original node names are listed below the tree.

Set `AUSGABEFORMAT = "json"` in each script's task section to enable full JSON
output. The default is `AUSGABEFORMAT = "text"`. All calculation functions return
structured results regardless of the output format.

## Evaluate saved benchmark answers

The local evaluator compares structured answers with the reference solvers.
It reports correct final answers separately from predefined required steps.
Missing answers remain in the denominator; alternative optimal alignments are
accepted. No models are called and no free-text explanations are automatically assessed.

```sh
python3 benchmark/evaluate.py
python3 benchmark/evaluate.py --aufgaben benchmark/examples/aufgaben.json --antworten benchmark/examples/antworten.json --bericht auswertung.json
```

Without parameters, the evaluator runs eight example tasks with two **synthetic
answer runs**; these are not real model results. Custom files can be configured
at the top of the script or through CLI arguments.

| File | Purpose |
| --- | --- |
| [benchmark/evaluate.py](../../benchmark/evaluate.py) | Computes references, checks answers and intermediate values, and creates text/JSON reports. |
| [benchmark/examples/aufgaben.json](../../benchmark/examples/aufgaben.json) | Eight small tasks with inputs and predefined required steps. |
| [benchmark/examples/antworten.json](../../benchmark/examples/antworten.json) | One correct and one deliberately incorrect synthetic answer run. |
| [tests/test_benchmark.py](../../tests/test_benchmark.py) | Tests evaluation rules, error cases and JSON export. |
| [docs/benchmark_auswertung.md](../benchmark_auswertung.md) | Documents file formats, allowed answer fields, metrics, limitations and custom runs. |

### A shared response format for different LLMs

For subsequent model tests, each LLM can receive the same task with the instruction:
**“Respond only with a JSON object matching the provided schema, without a Markdown
code block or additional text.”** Required fields and intermediate values must be
defined before testing and specified identically for all models. The required steps
actually assessed are listed in `pruefschritte` in the task file.

A completed example answer for a Hamming task looks like this (the solution values
are not provided to the model):

```json
{
  "aufgabe_id": "hamm-1",
  "antwort": {
    "distanz": 2
  },
  "zwischenschritte": {
    "positionen": [2, 5]
  },
  "erklaerung": "The sequences differ at positions 2 and 5."
}
```

The LLM produces the response text, which can initially be saved manually and
later by a test program. An automatic LLM connection is not yet implemented for
this example workflow. Add each answer object to a run's `antworten` list in the
answer file; the [guide](../benchmark_auswertung.md#eigene-aufgaben-und-antworten)
shows the complete file format. Preserve the values exactly when transferring
them and retain the original output.

### Multiple answers to the same task

The script supports different models and repeated attempts through separate
entries in `laeufe`, for example with these run IDs:

- `modell-a-versuch-1`
- `modell-b-versuch-1`
- `modell-a-versuch-2`

All runs use the same task ID, such as `hamm-1`, and are checked against the same
reference. **Each task may occur only once per run.** Additional answers from the
same model require separate run IDs. The `modell` field identifies the model;
the run ID identifies the attempt. Evaluation reports each run separately and
breaks down results by task type.

Different correct solutions are also supported: alternative optimal alignments
are accepted. For tree ancestors, the order of descendant taxa does not matter.
Other fields must follow the documented conventions, such as motif positions in
ascending order.

Evaluation covers structured answers and intermediate values. The free-text
`erklaerung` field is **not automatically assessed**; a correct final answer does
not establish that its natural-language explanation is correct.

## Manual Explanation Review

How to Use the Review Template `docs/Review_Template_Rubric_v1_1_Macro.xlsm`

1. Create a **copy** of the review template for each review.
2. Fill in the required information, including the reviewer’s name, the work being reviewed, and the review date.
3. Evaluate each criterion based on the provided guidelines and add constructive, specific feedback.
4. Highlight strengths and areas for improvement, focusing on actionable recommendations.
5. Save the completed review using a descriptive filename and share it with the relevant person.

Keep feedback objective, respectful, and concise. Do not modify the original template.

## Restore Mercury after a complete reset

This guide restores the project on `mercury.fhgr.ch` under `/scratch/coolslars`.
Last updated: 8 November 2026. The [Mercury overview](mercury-layout-phase1.md)
contains the results collected so far and describes the saved archives.

**Prerequisites:** The server is operational, VPN and Termius login work, and
Python >= 3.10, `venv`, Slurm and NVIDIA drivers are available. The project package
does not install this infrastructure. Downloading the Ollama distribution also
requires `curl`, `tar` and `zstd`. Contact the FHGR administrators if required
system tools are missing.

### 1. Select local backups and upload them to Mercury

On the Mac, the project archives are stored here:

```text
/Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives/
```

For the current snapshot, you need:

- `LLF-Bio-LLM-mercury-v2.tar.gz` and its matching `.sha256` file.
- To restore previous results, also upload `LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz` and its `.sha256` file.

In Termius, open an SSH session to `mercury.fhgr.ch` as `coolslars` and run:

```bash
mkdir -p /scratch/coolslars
```

In Termius SFTP, select the local archive folder on the left and `/scratch/coolslars`
on the right. Upload the required archives and checksums. This uses the credentials
saved in Termius; a separately configured SSH key on the Mac is not required.

### 2. Verify the package, extract it and create the Python environment

From here on, run every command **in the terminal on Mercury**. Stop and investigate
any error. The extraction commands below assume a fresh destination after a reset.
If the package directory already exists, back it up and rename it first to avoid
overwriting files.

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-mercury-v2.tar.gz.sha256
tar -xzf LLF-Bio-LLM-mercury-v2.tar.gz
bash /scratch/coolslars/LLF-Bio-LLM-mercury/setup.sh
```

Setup verifies the package files, creates a new `.mercury-venv` without additional
pip packages, runs all tests and validates the 140 reference answers. All 144 tests
passed for package v2. Logs are stored under
`/scratch/coolslars/LLF-Bio-LLM-mercury/runtime/`.

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source /scratch/coolslars/LLF-Bio-LLM-mercury/project/.mercury-venv/bin/activate
python --version
```

Create the Python environment on the server. Do not copy a macOS environment.

### 3. Restore existing results separately

The base package contains the local project snapshot from the time it was built.
The new Mercury results are in the separate results backup. Extract it into a
**new, separate directory** for inspection:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz.sha256
mkdir /scratch/coolslars/restored-results-20261108
tar -xzf LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz \
  -C /scratch/coolslars/restored-results-20261108
```

Verify the file hashes in the extracted backup:

```bash
python - <<'PY'
import hashlib
import json
from pathlib import Path

root = Path('/scratch/coolslars/restored-results-20261108')
manifest = json.loads((root / 'BACKUP_MANIFEST.json').read_text())
for name, expected in manifest['files_sha256'].items():
    path = root / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit('Backup verification failed: ' + name)
print('Backup files are complete and unchanged.')
PY
```

The restored runs are now under
`/scratch/coolslars/restored-results-20261108/project/experiments/runs/` and can be
analyzed directly there. When transferring them into the active project, copy
only missing run directories; do not blindly overwrite existing runs. Do not
automatically resubmit interrupted requests or recorded outcomes. Restoring files
does not guarantee that old runs are compatible with new model, backend or source
code versions; resume checks remain active.

### 4. Install Ollama without administrator privileges

The project package contains neither Ollama nor model weights. Install the
official Linux distribution manually in your own directory:

```bash
mkdir -p /scratch/coolslars/software/ollama /scratch/coolslars/logs
cd /scratch/coolslars/software/ollama
curl -fL --retry 3 \
  https://ollama.com/download/ollama-linux-amd64.tar.zst \
  -o ollama-linux-amd64.tar.zst
tar --zstd -xf ollama-linux-amd64.tar.zst
export PATH="/scratch/coolslars/software/ollama/bin:$PATH"
ollama --version
```

Before the server starts, a warning that no running Ollama instance is reachable
is expected. The download URL above serves the current version. Previous
experiments used **Ollama 0.40.15**. To restore that runtime exactly, keep a separate
copy of the original distribution or obtain the matching official version.
Document a newer version as a new experimental condition. Do not automatically
resume historical runs. Source: [official Linux installation guide](https://docs.ollama.com/linux).

### 5. Reserve a GPU through Slurm

Run model inference inside a GPU allocation. The following interactive session
reserves one A100, eight CPU cores and 64 GB of host RAM for four hours. Keep the
session open; use a separate batch job script for longer unattended runs.

```bash
srun --partition=students \
  --gres=gpu:a100:1 \
  --ntasks=1 --cpus-per-task=8 --mem=64G \
  --time=04:00:00 --pty bash
```

Once the new prompt appears, run the following **inside this GPU session**:

```bash
/usr/bin/nvidia-smi
export PATH="/scratch/coolslars/software/ollama/bin:$PATH"
export OLLAMA_MODELS="/scratch/coolslars/models/ollama"
export OLLAMA_HOST="127.0.0.1:11435"
export OLLAMA_NO_CLOUD=1
mkdir -p "$OLLAMA_MODELS" /scratch/coolslars/logs
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source /scratch/coolslars/LLF-Bio-LLM-mercury/project/.mercury-venv/bin/activate
```

`nvidia-smi` should show an A100. Keep the GPU selection set by Slurm; do not
replace `CUDA_VISIBLE_DEVICES` with a manually chosen device number.

### 6. Start Ollama inside the same GPU session

```bash
ollama serve > /scratch/coolslars/logs/ollama.log 2>&1 &
OLLAMA_PID=$!
sleep 3
kill -0 "$OLLAMA_PID"
curl -fsS http://127.0.0.1:11435/api/version
```

Expect a JSON response containing the version. If the check fails, inspect the
log before starting any model run:

```bash
tail -n 60 /scratch/coolslars/logs/ollama.log
```

An occupied port may indicate another server process. Do not stop another user's
process or inadvertently use their server. This workflow starts Ollama as a user
process inside the GPU job; neither `sudo` nor a system-wide startup service is required.

### 7. Load the model and run the first test

Use the same seven-task test without Thinking as a quick starting point:

```bash
ollama pull qwen3:8b
ollama list
ollama --version > /scratch/coolslars/logs/ollama-version.txt

python -m llm_experiments.check_backend \
  --backend ollama \
  --endpoint http://127.0.0.1:11435 \
  --model qwen3:8b --thinking false
```

Start the run only after a successful backend check:

```bash
python -m llm_experiments.run \
  --backend ollama \
  --endpoint http://127.0.0.1:11435 \
  --model qwen3:8b \
  --selection smoke --selection-seed 42 \
  --thinking false \
  --temperature 0 --seed 42 \
  --context-size 8192 --max-tokens 2048 --timeout 300

ollama ps
```

The runner prints the new directory under `experiments/runs/`. It does not print
progress updates while individual tasks are running. After the run, `ollama ps`
should show `100% GPU`. A response can be formally valid and still be scientifically
incorrect. Raw responses and automatic final-answer evaluations are retained in
the run directory.

To use Qwen3-32B after the 8B run finishes:

```bash
ollama stop qwen3:8b
ollama pull qwen3:32b
```

Define the models, Thinking settings and budgets before another experiment.
The previous Thinking smoke tests used a context size of 32,768 and an output
limit of 16,384 tokens. Even an output limit of 32,768 failed to produce a final
answer for one 32B transcription task. A larger budget therefore does not
guarantee completion. The transport timeout and remaining Slurm allocation must
also accommodate the expected generation time.

### 8. Review results offline and back them up off the server

Review completed runs only; inspect active or interrupted requests first.
The offline review does not call any models:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
python -m llm_experiments.review_ollama --runs-root experiments/runs
```

Separate reports are stored under `technical_reviews/ollama_truncation_v1/` in
each run. Original artifacts at the root of each run remain unchanged.
`done_reason: length` is classified as `output_truncated`; timeouts remain request failures.

Once all your jobs have finished writing their results, create a new backup:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury
python3 backup.py \
  "/scratch/coolslars/LLF-Bio-LLM-ergebnisse-$(date +%Y%m%d-%H%M%S).tar.gz"
```

Use Termius SFTP to download the new results archive to `mercury_artifacts/archives/`
on the Mac. It contains results under `project/experiments/`, setup/review logs
and file hashes. If needed, separately back up other result locations selected
with `--runs-dir`, Ollama server logs under `/scratch/coolslars/logs/`, the Ollama
distribution and model weights. **A backup kept only on Mercury is also lost
during a complete reset.**

### 9. Stop the server process and release the GPU

Once all model requests have finished, run this in the same GPU session:

```bash
kill "$OLLAMA_PID"
exit
```

`exit` closes the shell started by `srun` and releases the GPU allocation.
Check the remaining job time beforehand from a session using
`squeue -u "$USER" -o "%.18i %.9P %.10M %.10L %.20j"`.

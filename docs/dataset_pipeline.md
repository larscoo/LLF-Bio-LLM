# Synthetic question-and-answer dataset pipeline

The pipeline generates new problem instances, frames them as English questions,
computes final answers with the existing reference solvers, and saves a dataset.
Reference explanations are deliberately absent (`reference_explanation: null`).
Schema v2 adds heuristic difficulty and Rubric v1.1 definitions with instance
applicability and structured solver evidence. No explanation evaluator is run.
See [difficulty rules](difficulty_and_rubric.md) and
[v1.1 annotation guidelines and safe migration](rubric_v1.1_migration.md).
Historical `datasets/pilot_v2/` retains Rubric v1.0 unchanged.
No LLM, network access or external
Python dependency is required when running the pipeline (Python 3.10+).

## Run

From the repository root:

```sh
python3 -m dataset_pipeline.generate
```

This creates `datasets/pilot_v3/` with seed 42 and 20 instances for each of seven
question types: **140 question/answer pairs across six solver families**.
Phylogenetics has separate distance and relatedness question types.
An existing output directory is never overwritten, even if empty. To regenerate
or change the size, choose a new directory:

```sh
python3 -m dataset_pipeline.generate --seed 42 --per-type 50 --output datasets/pilot_350
python3 -m dataset_pipeline.generate --seed 17 --per-type 12 --types hamming translation --output datasets/sequence_pilot
```

`--per-type` must be between 1 and 10000; bounded rejection sampling aborts if
unique instances cannot be obtained. The default is a working starter dataset,
not a final research sample-size decision. Every selected type receives the same
count; this gives phylogenetics twice as many items as each other solver family
when both phylogenetic types are selected.

## Files

| File | Contents and intended use |
| --- | --- |
| `dataset.jsonl` | Schema v2: questions, inputs, solver answers, null explanations, difficulty, rubric links/applicability/evidence, and provenance. Includes the answer key. |
| `questions.jsonl` | Only `id`, `task_type`, `language`, and `question`. Use this projection for subsequent model runs; it excludes gold answers, solver states and generation strata. |
| `tasks.json` | Input-only adapter for the existing benchmark evaluator's task format. It sets no required intermediate steps. It does not contain the English questions; use `questions.jsonl` for prompts. |
| `manifest.json` | Seed, versions, counts, generation strata, Python version, and SHA-256 hashes of output data and generation/solver source files. |
| `rubrics.v1.1.json` | Shared seven-task rubric, criteria IDs, applicability conditions, label definitions and future annotation contract. |

JSONL is UTF-8 JSON with one object on each line. Read it using:

```python
import json
from pathlib import Path

records = [json.loads(line) for line in
           Path("datasets/pilot_v3/dataset.jsonl").read_text(encoding="utf-8").splitlines()]
print(records[0]["question"])
print(records[0]["gold_answer"])
assert records[0]["reference_explanation"] is None
```

Each full record contains:

- `id`: task type plus a hash of the structured input; independent of row number.
- `task_type`, `language`, `template_version`.
- `generation_stratum`: descriptive construction condition, not a difficulty rating.
- `generation`: seed and zero-based index within the question type.
- `input`: the exact solver parameters, with the existing German field names.
- `question`: original English text with Given, Question and Return sections.
- `gold_answer`: the solver's final-answer object, using existing evaluator keys.
- `reference_explanation`: null, deliberately not yet developed.
- `schema_version`: 2; `difficulty`: heuristic score, level and features.
- `rubric`: shared-catalog link, criterion applicability and solver evidence.
- `provenance`: synthetic-instance marker and framing-guideline references.

The output instructions request a JSON final answer with the evaluator's existing
keys (such as `distanz`). This is an initial answer format, not an explanation
prompt. A shared explanation rubric and label definitions are now metadata;
there is no required reasoning trace or running explanation evaluator.

## Task coverage and generation

| Type | Generated inputs and conditions | Final answer |
| --- | --- | --- |
| `transkription` | DNA length 12–36; cycles coding/template strands and both orientations | RNA string in 5′→3′ |
| `hamming` | Equal-length DNA, length 12–36; identical, all-different and mixed pairs | Integer mismatch count |
| `translation` | Frames 1–3 crossed with terminal stop, stop followed by unused RNA, no stop, and ignored incomplete tail; 4–9 sense codons | Amino-acid string |
| `motivsuche` | Exact motifs; cycles absent, exactly one, overlapping, and multiple occurrences | Ascending 1-based positions, possibly empty |
| `alignment` | DNA length 4–10; insertion, deletion or independently sampled partner; cycles three scoring settings independently of these construction conditions | Optimal score and one optimal alignment |
| `phylo_distanz` | Random rooted binary trees with 4–8 taxa; edge lengths 1–12; two distinct queried leaves | Sum of connecting path lengths |
| `phylo_verwandtschaft` | Random rooted binary topologies with 4–8 taxa; cycles closer-to-first, closer-to-second and equally related outcomes | Closer taxon or null |

Translation uses table 1, starts exactly at the specified position, and does not
search for an AUG or apply special initiation rules. Complete codons before any
explicit stop are sampled from the 61 sense codons. The frame is an input offset,
not an inferred biological reading frame. These are synthetic sequence exercises,
not claims that every generated RNA represents a complete biological transcript.

Motif inputs with planted occurrences can have additional incidental matches;
the solver finds all of them. Overlapping cases contain a repeated-base run with
random flanks. Relatedness ties also occur in resolved binary trees when the two
comparison taxa share the same MRCA with the focal taxon. The prompt identifies
the root explicitly and omits branch lengths in relatedness questions.

Alignment penalties are linear, including terminal gaps. The source solver's
deterministic traceback chooses one representative optimum; it is not the only
accepted answer. The existing `check_alignment()` function and benchmark
evaluator accept alternative optimal alignments.

## Framing sources and adaptations

Sources were inspected on 15 October 2026. No public question text, sample input,
answer, textbook exercise or BioinformaticsBench item is copied into this dataset.
Source URLs describe **guidelines**, not the origin of the generated instances.

- [Rosalind RNA](https://rosalind.info/problems/rna/): compact input/output specification for transcription. Our coding/template and orientation variants extend its coding-strand formulation.
- [Rosalind HAMM](https://rosalind.info/problems/hamm/): equal-length, positionwise sequence comparison.
- [Rosalind PROT](https://rosalind.info/problems/prot/): RNA-to-protein output. Our specified frames, missing stops and tail policies are explicit extensions constrained by the reference solver.
- [Rosalind SUBS](https://rosalind.info/problems/subs/): exact substring locations and 1-based indexing, including overlaps.
- [Rosalind BA5E](https://rosalind.info/problems/ba5e/): maximum score plus one optimal global alignment. Our implementation uses DNA and simple scoring, **not** that page's protein/BLOSUM62 setting.
- [Rosalind NKEW](https://rosalind.info/problems/nkew/): weighted Newick-tree path distance. Our questions ask for one leaf pair per instance.
- [BioinformaticsBench](https://openreview.net/pdf?id=eKw7delVSM), section 2, Dataset selection and Data Preprocessing: specify requested response forms and numeric units to reduce ambiguity. The local paper at `Literature/Sarwal_2024_bioinformatics-benchmark.pdf` was read. We adopt explicit output contracts and units, rather than reproducing its question collection, multiple-choice design or evaluation tolerances. Rooted relatedness is an original solver-based question template within its broader phylogenetics scope; no exact source-item correspondence is claimed.

## Reproducibility and validation

The same generator/solver code, configuration and Python environment produce the
same files, including stable IDs. Independent random streams per type ensure
that selecting fewer types or adding more instances does not change the existing
prefix of another type. Generation does not change global random state.
Byte-for-byte reproducibility across different Python versions is not promised;
the manifest records the version. Preserve the generated files and their source
code together; hashes alone do not preserve source code.

Before writing, the pipeline rejects duplicate type/input combinations and IDs,
re-renders each question from its input, recomputes every gold answer with the
reference solver, and checks that reference explanations remain null. This is
an internal consistency check, not independent proof of biological validity or
expert validation of every question. Existing solver tests provide additional
checks, including exhaustive short alignments and separately computed tree
distances. Pipeline tests check construction conditions, reproducibility,
question-only projection, file hashes, overwrite protection, and acceptance of
all generated gold answers by the existing answer-only evaluator.

```sh
python3 -m unittest discover -s tests -v
```

The distribution is deliberately controlled for a pilot. Length ranges and
generation strata have not been calibrated for difficulty or population
representativeness. Fresh inputs reduce reliance on exact public examples;
they do not establish that task structures were absent from model training.
There is no train/test split, model execution, reference explanation generation,
or explanation evaluation in this pipeline.

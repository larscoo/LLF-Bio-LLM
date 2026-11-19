"""Generate new English questions and deterministic answers; no explanation evaluation."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re
import sys

from reference_solvers.transkription import transcribe
from reference_solvers.hamming import hamming
from reference_solvers.translation import translate, CODON_TABLE
from reference_solvers.motivsuche import find_motif
from reference_solvers.alignment import align
from reference_solvers.phylogenetik import solve
from .properties import reference_properties
from .difficulty import from_features, VERSION as DIFFICULTY_VERSION
from .rubrics import bind, load_catalog, catalog_file, validate_evidence

ROOT = Path(__file__).resolve().parents[1]
VERSION = 2
# Freeze the v1 seed namespace: schema/template changes must not resample inputs.
INPUT_GENERATION_VERSION = 1
TASK_TYPES = ("transkription", "hamming", "translation", "motivsuche", "alignment",
              "phylo_distanz", "phylo_verwandtschaft")
ROSALIND = {
    "transkription": "https://rosalind.info/problems/rna/",
    "hamming": "https://rosalind.info/problems/hamm/",
    "translation": "https://rosalind.info/problems/prot/",
    "motivsuche": "https://rosalind.info/problems/subs/",
    "alignment": "https://rosalind.info/problems/ba5e/",
    "phylo_distanz": "https://rosalind.info/problems/nkew/",
}
BIOBENCH = "https://openreview.net/pdf?id=eKw7delVSM"


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _dna(rng, length):
    return "".join(rng.choice("ACGT") for _ in range(length))


def _tree(rng):
    """Random rooted binary topology with positive integer edge lengths."""
    taxa = rng.sample([f"T{i}" for i in range(1, 21)], rng.randint(4, 8))
    nodes = list(taxa)
    while len(nodes) > 1:
        a = nodes.pop(rng.randrange(len(nodes)))
        b = nodes.pop(rng.randrange(len(nodes)))
        nodes.append(f"({a}:{rng.randint(1, 12)},{b}:{rng.randint(1, 12)})")
    return nodes[0] + ";", taxa


def make_input(kind, rng, index):
    """Cycle explicit generation strata; these are not calibrated difficulty labels."""
    if kind == "transkription":
        strand, direction = (("codierend", "5->3"), ("codierend", "3->5"),
                             ("matrize", "3->5"), ("matrize", "5->3"))[index % 4]
        return {"dna": _dna(rng, rng.randint(12, 36)), "strangtyp": strand,
                "richtung": direction}, f"{strand}_{direction}"
    if kind == "hamming":
        first = _dna(rng, rng.randint(12, 36))
        mode = index % 3
        count = 0 if mode == 0 else len(first) if mode == 1 else rng.randint(1, len(first) - 1)
        second = list(first)
        for pos in rng.sample(range(len(first)), count):
            second[pos] = rng.choice([b for b in "ACGT" if b != first[pos]])
        return {"dna_1": first, "dna_2": "".join(second)}, ("identical", "all_different", "mixed")[mode]
    if kind == "translation":
        # Full 3 x 4 crossing: frame, then stop/no-stop/remainder condition.
        frame, mode = index % 3 + 1, (index // 3) % 4
        sense = sorted(c for c, aa in CODON_TABLE.items() if aa != "*")
        body = "".join(rng.choice(sense) for _ in range(rng.randint(4, 9)))
        prefix = "".join(rng.choice("ACGU") for _ in range(frame - 1))
        suffix = ""
        incomplete = "fehler"
        if mode in (0, 1):
            suffix = rng.choice(("UAA", "UAG", "UGA"))
            if mode == 1:
                suffix += "".join(rng.choice("ACGU") for _ in range(rng.randint(1, 8)))
        elif mode == 3:
            suffix = "".join(rng.choice("ACGU") for _ in range(rng.randint(1, 2)))
            incomplete = "ignorieren"
        return {"rna": prefix + body + suffix, "leseraster": frame,
                "unvollstaendig": incomplete}, ("terminal_stop", "stop_with_suffix", "no_stop", "incomplete_tail")[mode] + f"_frame_{frame}"
    if kind == "motivsuche":
        mode = index % 4
        if mode == 2:
            # Homopolymers deliberately guarantee overlapping exact occurrences.
            base = rng.choice("ACGT")
            motif = base * rng.randint(2, 5)
            dna = _dna(rng, 6) + base * rng.randint(len(motif) + 2, len(motif) + 8) + _dna(rng, 6)
        elif mode == 3:
            motif = _dna(rng, rng.randint(3, 5))
            dna = _dna(rng, 5) + motif + _dna(rng, rng.randint(2, 5)) + motif + _dna(rng, 5)
        else:
            for _ in range(1000):
                dna = _dna(rng, rng.randint(18, 36))
                motif = _dna(rng, rng.randint(3, 5)) if mode == 0 else dna[3:7]
                hits = sum(dna.startswith(motif, i) for i in range(len(dna)))
                if hits == mode:  # zero or exactly one occurrence
                    break
            else:
                raise ValueError("Could not construct a motif instance.")
        return {"dna": dna, "motiv": motif}, ("absent", "single", "overlapping", "multiple")[mode]
    if kind == "alignment":
        first = _dna(rng, rng.randint(4, 9))
        mode = index % 3
        if mode == 0:
            second = first[:2] + rng.choice("ACGT") + first[2:]
        elif mode == 1:
            second = first[:2] + first[3:]
        else:
            second = _dna(rng, rng.randint(4, 9))
        match, mismatch, gap = ((1, -1, -2), (2, -3, -1), (2, -1, -2))[(index // 3) % 3]
        return {"dna_1": first, "dna_2": second, "match": match,
                "mismatch": mismatch, "luecke": gap}, ("insertion", "deletion", "independent")[mode]
    if kind == "phylo_distanz":
        newick, taxa = _tree(rng)
        a, b = rng.sample(taxa, 2)
        return {"newick": newick, "taxon_1": a, "taxon_2": b}, "weighted_path"
    if kind == "phylo_verwandtschaft":
        desired = ("b", "c", "equal")[index % 3]
        for _ in range(1000):
            newick, taxa = _tree(rng)
            a, b, c = rng.sample(taxa, 3)
            actual = solve(newick, relatedness=(a, b, c))["verwandtschaft"]["naeher_mit"]
            if actual == {"b": b, "c": c, "equal": None}[desired]:
                # Branch lengths play no part in relatedness; omit them here.
                newick = re.sub(r":\d+", "", newick)
                return {"newick": newick, "a": a, "b": b, "c": c}, f"closer_{desired}"
        raise ValueError("Could not construct a relatedness instance.")
    raise ValueError(f"Unknown task type: {kind}")


def gold_answer(kind, d):
    """Only the final answer is persisted; solution facts are not explanation labels."""
    if kind == "transkription":
        return {"rna": transcribe(d["dna"], d["strangtyp"], d["richtung"])["rna"]}
    if kind == "hamming":
        return {"distanz": hamming(d["dna_1"], d["dna_2"])["distanz"]}
    if kind == "translation":
        return {"protein": translate(d["rna"], d["leseraster"], d["unvollstaendig"])["protein"]}
    if kind == "motivsuche":
        return {"positionen": find_motif(d["dna"], d["motiv"])["positionen"]}
    if kind == "alignment":
        result = align(d["dna_1"], d["dna_2"], d["match"], d["mismatch"], d["luecke"])
        return {key: result[key] for key in ("score", "alignment_1", "alignment_2")}
    if kind == "phylo_distanz":
        result = solve(d["newick"], [(d["taxon_1"], d["taxon_2"])])
        return {"distanz": result["distanzen"][0]["distanz"]}
    if kind == "phylo_verwandtschaft":
        result = solve(d["newick"], relatedness=(d["a"], d["b"], d["c"]))
        return {"naeher_mit": result["verwandtschaft"]["naeher_mit"]}
    raise ValueError(f"Unknown task type: {kind}")


def question(kind, d):
    """Original task wording; output keys follow the existing benchmark contract."""
    if kind == "transkription":
        strand = "coding" if d["strangtyp"] == "codierend" else "template"
        given = f"A DNA {strand} strand written {d['richtung']} from left to right:\n{d['dna']}"
        request = "Determine the corresponding RNA sequence, written 5->3. Assume a simple transcription model without splicing or RNA processing."
        output = 'A JSON object with key "rna" and the RNA sequence as its string value.'
    elif kind == "hamming":
        given = f"Two DNA sequences of equal length, already aligned position by position:\nSequence 1: {d['dna_1']}\nSequence 2: {d['dna_2']}"
        request = "Calculate their Hamming distance. Do not insert gaps or realign the sequences."
        output = 'A JSON object with key "distanz" and a nonnegative integer value (number of differing positions).'
    elif kind == "translation":
        given = f"An RNA sequence written 5->3:\n{d['rna']}\nThe first codon begins at nucleotide position {d['leseraster']} (positions start at 1)."
        tail = "Ignore any trailing incomplete codon." if d["unvollstaendig"] == "ignorieren" else "A trailing incomplete codon before termination is not allowed; this input has none."
        request = f"Translate the RNA computationally from the specified nucleotide position. Read consecutive codons in groups of three using the standard genetic code (table 1) and amino-acid one-letter codes. Do not search for an AUG initiation codon or apply special initiation rules. Stop at the first in-frame stop codon; do not include a stop symbol. {tail} This is a codon-decoding exercise, not a prediction of biological translation initiation."
        output = 'A JSON object with key "protein" and the translated sequence as its string value.'
    elif kind == "motivsuche":
        given = f"A DNA sequence and an exact DNA motif:\nDNA: {d['dna']}\nMotif: {d['motiv']}"
        request = "Find all starting positions of the motif on the supplied strand. Use 1-based positions, include overlapping occurrences, and do not search the reverse complement."
        output = 'A JSON object with key "positionen" and an ascending list of integer positions. Use an empty list if there are no matches.'
    elif kind == "alignment":
        given = f"Two DNA sequences:\nSequence 1: {d['dna_1']}\nSequence 2: {d['dna_2']}\nScores: match = {d['match']}; mismatch = {d['mismatch']}; each gap character = {d['luecke']}."
        request = "Find a maximum-scoring global alignment. Use linear gap penalties, including terminal gaps. Preserve the order of both input sequences; use '-' for gaps and no columns containing two gaps."
        output = 'A JSON object with integer "score" and strings "alignment_1" and "alignment_2". Any optimal alignment is acceptable; the stored reference is one representative.'
    elif kind == "phylo_distanz":
        given = f"A tree in Newick format with edge lengths in arbitrary distance units:\n{d['newick']}\nTaxa: {d['taxon_1']} and {d['taxon_2']}."
        request = "Calculate the distance between these taxa as the sum of edge lengths on their connecting path."
        output = 'A JSON object with key "distanz" and a number in the same distance units as the edge lengths. No rounding is needed.'
    elif kind == "phylo_verwandtschaft":
        given = f"A rooted tree in Newick format; the outermost node is the root:\n{d['newick']}\nFocal taxon: {d['a']}. Comparison taxa: {d['b']} and {d['c']}."
        request = f"According to the rooted topology, is {d['a']} more closely related to {d['b']} or to {d['c']}, or equally related to both?"
        output = f'A JSON object with key "naeher_mit". Use "{d["b"]}" or "{d["c"]}" for the closer taxon, or JSON null if neither is closer in this tree.'
    else:
        raise ValueError(f"Unknown task type: {kind}")
    return f"Given:\n{given}\n\nQuestion:\n{request}\n\nReturn:\n{output}"


def generate(per_type=20, seed=42, types=TASK_TYPES):
    if type(per_type) is not int or not 1 <= per_type <= 10000:
        raise ValueError("per_type must be an integer from 1 to 10000.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    types = tuple(types)
    if not types or len(set(types)) != len(types) or set(types) - set(TASK_TYPES):
        raise ValueError("Select distinct known task types.")
    records = []
    catalog = load_catalog()
    for kind in TASK_TYPES:
        if kind not in types:
            continue
        # Independent streams: selecting other types does not change this type.
        rng = random.Random(int(_hash(f"{INPUT_GENERATION_VERSION}:{seed}:{kind}".encode()), 16))
        seen = set()
        for i in range(per_type):
            for _ in range(1000):
                data, stratum = make_input(kind, rng, i)
                digest = _hash(_json({"task_type": kind, "input": data}).encode())
                if digest not in seen:
                    seen.add(digest)
                    break
            else:
                raise ValueError(f"Could not generate unique inputs for {kind}.")
            evidence, features = reference_properties(kind, data)
            records.append({
                "id": f"{kind}-{digest[:16]}", "task_type": kind, "language": "en",
                "schema_version": VERSION,
                "template_version": 2 if kind == "translation" else 1, "generation_stratum": stratum,
                "generation": {"seed": seed, "index_within_type": i},
                "input": data, "question": question(kind, data),
                "gold_answer": gold_answer(kind, data), "reference_explanation": None,
                "difficulty": from_features(kind, features),
                "rubric": bind(kind, features, evidence, catalog),
                "provenance": {"instance": "synthetic", "framing_guidelines":
                    ([ROSALIND[kind]] if kind in ROSALIND else []) + [BIOBENCH]},
            })
    validate_records(records)
    return records


def validate_records(records):
    """Check internal consistency, uniqueness and solver agreement before export."""
    if not records:
        raise ValueError("Dataset is empty.")
    ids, instances = set(), set()
    for record in records:
        kind, data = record["task_type"], record["input"]
        instance = _json({"task_type": kind, "input": data})
        expected_id = f"{kind}-{_hash(instance.encode())[:16]}"
        if record["id"] != expected_id or record["id"] in ids or instance in instances:
            raise ValueError("Invalid ID or duplicate instance.")
        ids.add(record["id"])
        instances.add(instance)
        if record["question"] != question(kind, data):
            raise ValueError(f"Question/input mismatch: {record['id']}")
        if _json(record["gold_answer"]) != _json(gold_answer(kind, data)):
            raise ValueError(f"Solver answer mismatch: {record['id']}")
        if record["reference_explanation"] is not None:
            raise ValueError("Reference explanations are intentionally unset in this dataset version.")
        evidence, features = reference_properties(kind, data)
        if record.get("schema_version") != VERSION or record.get("template_version") != (2 if kind == "translation" else 1):
            raise ValueError(f"Unsupported schema/template version: {record['id']}")
        if _json(record.get("difficulty")) != _json(from_features(kind, features)):
            raise ValueError(f"Difficulty mismatch: {record['id']}")
        catalog = load_catalog(record.get("rubric", {}).get("version"))
        if _json(record.get("rubric")) != _json(bind(kind, features, evidence, catalog)):
            raise ValueError(f"Rubric applicability or evidence mismatch: {record['id']}")
        validate_evidence(record, catalog)


def export(records, output, seed, per_type):
    validate_records(records)
    if any(r["generation"]["seed"] != seed for r in records):
        raise ValueError("Export seed does not match the generated records.")
    if any(count != per_type for count in Counter(r["task_type"] for r in records).values()):
        raise ValueError("Export count does not match the generated records.")
    versions = {r["rubric"]["version"] for r in records}
    if len(versions) != 1:
        raise ValueError("Export requires one explicit rubric version per dataset.")
    rubric_version = versions.pop()
    catalog = load_catalog(rubric_version)
    catalog_path = catalog_file(rubric_version)
    output = Path(output)
    questions = [{key: r[key] for key in ("id", "task_type", "language", "question")} for r in records]
    # Adapter for existing answer-only evaluator; no explanation/step requirements.
    tasks = {"version": 1, "aufgaben": [
        {"id": r["id"], "typ": r["task_type"], "eingabe": r["input"]} for r in records]}
    files = {
        "dataset.jsonl": "".join(_json(r) + "\n" for r in records),
        "questions.jsonl": "".join(_json(q) + "\n" for q in questions),
        "tasks.json": json.dumps(tasks, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        catalog_path.name: catalog_path.read_text(encoding="utf-8"),
    }
    sources = sorted((ROOT / "dataset_pipeline").glob("*.py")) + [catalog_path] + sorted((ROOT / "reference_solvers").glob("*.py"))
    if rubric_version == "1.1":
        from .build_rubric import SOURCE
        sources.append(SOURCE)
    manifest = {
        "schema_version": VERSION, "generator_version": VERSION, "seed": seed,
        "input_generation_version": INPUT_GENERATION_VERSION,
        "compatibility": {"input_seed_namespace": 1, "record_id_namespace": "v1_type_and_input",
                          "benchmark_tasks_schema": 1, "question_projection_schema": 1, "record_schema": 2},
        "id_strategy": "Unchanged v1 SHA-256 over sorted JSON {task_type, input}; first 16 hex characters.",
        "template_versions": {kind: 2 if kind == "translation" else 1 for kind in TASK_TYPES},
        "difficulty_version": DIFFICULTY_VERSION, "rubric_version": rubric_version,
        "per_question_type": per_type, "records": len(records), "language": "en",
        "counts_by_type": dict(Counter(r["task_type"] for r in records)),
        "counts_by_stratum": {k: dict(Counter(r["generation_stratum"] for r in records if r["task_type"] == k))
                              for k in TASK_TYPES if any(r["task_type"] == k for r in records)},
        "difficulty_distribution_by_type": {k: {level: sum(r['difficulty']['level'] == level for r in records if r['task_type'] == k)
                                               for level in ("easy", "medium", "hard")}
                                            for k in TASK_TYPES if any(r['task_type'] == k for r in records)},
        "rubric_criteria_counts": {k: len(v['criteria']) for k, v in catalog['catalogs'].items()},
        "reference_explanations": "not_created", "explanation_evaluation": "rubric_defined_not_implemented",
        "methodological_status": f"Difficulty v1.0 and Rubric v{rubric_version} are heuristics/definitions, not empirically validated; pilot not run.",
        "instance_origin": "New synthetic inputs; no source questions or answers copied.",
        "validation": "Unique inputs and IDs; questions re-rendered; answers, difficulty, rubric applicability and evidence recomputed from inputs.",
        "python_version": sys.version.split()[0],
        "files_sha256": {name: _hash(text.encode()) for name, text in files.items()},
        "code_sha256": {str(p.relative_to(ROOT)): _hash(p.read_bytes()) for p in sources},
    }
    files["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    # Refuse to overwrite an existing dataset, including an empty directory.
    output.mkdir(parents=True, exist_ok=False)
    for name, text in files.items():
        (output / name).write_text(text, encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-type", type=int, default=20, help="Questions per selected type (default: 20).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--types", nargs="+", choices=TASK_TYPES, default=list(TASK_TYPES))
    parser.add_argument("--output", type=Path, default=ROOT / "datasets/pilot_v3", help="New output directory; existing paths are never overwritten.")
    args = parser.parse_args(argv)
    try:
        records = generate(args.per_type, args.seed, args.types)
        manifest = export(records, args.output, args.seed, args.per_type)
    except (ValueError, OSError) as error:
        print(f"Generation failed: {error}", file=sys.stderr)
        return 2
    print(f"Saved {manifest['records']} questions and solver answers to {args.output.resolve()}")
    for kind, count in manifest["counts_by_type"].items():
        print(f"  {kind}: {count}")
    print("Reference explanations: not created. Rubric v1.1 defined; no explanation evaluator or pilot run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

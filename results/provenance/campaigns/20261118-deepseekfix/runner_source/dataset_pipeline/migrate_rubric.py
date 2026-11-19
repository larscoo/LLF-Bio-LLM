"""Rebind an existing enriched dataset into a NEW directory; never copy scores."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .generate import ROOT, export, validate_records
from .rubrics import VERSION, bind, load_catalog, new_assessment


def migrate(source, output, assessments=False):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError("Migration output already exists; choose a new directory.")
    manifest = json.loads((source / "manifest.json").read_text())
    for name, expected in manifest["files_sha256"].items():
        if Path(name).name != name or hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Source artifact hash mismatch: {name}")
    records = [json.loads(line) for line in (source / "dataset.jsonl").read_text().splitlines()]
    validate_records(records)
    old = deepcopy(records)
    catalog = load_catalog()
    for record in records:
        record["rubric"] = bind(record["task_type"], record["difficulty"]["features"],
                                record["rubric"]["reference_evidence"], catalog)
    # Everything except rubric binding must be exactly preserved.
    for before, after in zip(old, records):
        if {k: v for k, v in before.items() if k != "rubric"} != {k: v for k, v in after.items() if k != "rubric"}:
            raise ValueError("Migration altered non-rubric content.")
    counts = Counter(r["task_type"] for r in records)
    if len(set(counts.values())) != 1:
        raise ValueError("Existing export architecture requires equal per-type counts; migrate this dataset manually into a new directory.")
    result = export(records, output, manifest["seed"], next(iter(counts.values())))
    # Preserve the exact model-facing questions and answer-evaluator projection.
    for name in ("questions.jsonl", "tasks.json"):
        def projection(path):
            text = path.read_text(encoding="utf-8")
            return [json.loads(line) for line in text.splitlines()] if name.endswith("jsonl") else json.loads(text)
        if projection(output / name) != projection(source / name):
            raise ValueError(f"Migration projection differs: {name}; inspect the new directory before use.")
        (output / name).write_bytes((source / name).read_bytes())
        result["files_sha256"][name] = hashlib.sha256((output / name).read_bytes()).hexdigest()
    generated = []
    if assessments:
        path = output / "assessments.unassessed.jsonl"
        path.write_text("".join(json.dumps(new_assessment(r), ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
        generated.append(path.name)
        result["files_sha256"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    result["migration"] = {"from_rubric": manifest["rubric_version"], "to_rubric": VERSION,
                           "source_manifest_sha256": hashlib.sha256((source / "manifest.json").read_bytes()).hexdigest(),
                           "source_directory": str(source.resolve()), "criterion_scores_transferred": False,
                           "new_unassessed_files": generated}
    (output / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "datasets/pilot_v2")
    parser.add_argument("--output", type=Path, default=ROOT / "datasets/pilot_v3")
    parser.add_argument("--new-assessments", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = migrate(args.source, args.output, args.new_assessments)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Migration failed: {error}\n")
    print(f"Migrated {result['records']} records to Rubric {VERSION}: {args.output}")


if __name__ == "__main__":
    main()

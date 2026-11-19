"""Validate an enriched dataset, compare its v1 baseline and optionally run tests."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from benchmark.evaluate import evaluate
from .generate import ROOT, TASK_TYPES, validate_records, _json
from .rubrics import validate_catalog, catalog_file


def read_records(directory):
    return [json.loads(line) for line in (Path(directory) / "dataset.jsonl").read_text(encoding="utf-8").splitlines()]


def validate_dataset(directory, baseline):
    directory, baseline = Path(directory), Path(baseline)
    records, original = read_records(directory), read_records(baseline)
    validate_records(records)
    old_by_id = {r["id"]: r for r in original}
    if set(old_by_id) != {r["id"] for r in records} or len(original) != len(records):
        raise ValueError("Migration changed the original instance ID set or count.")
    for r in records:
        old = old_by_id[r["id"]]
        for key in ("task_type", "input", "gold_answer"):
            if _json(old[key]) != _json(r[key]):
                raise ValueError(f"Migration changed {key}: {r['id']}")
        if r["task_type"] != "translation" and old["question"] != r["question"]:
            raise ValueError("Migration changed a nontranslation question.")
    manifest = json.loads((directory / "manifest.json").read_text())
    baseline_manifest = json.loads((baseline / "manifest.json").read_text())
    for name, digest in manifest["files_sha256"].items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Data file hash mismatch: {name}")
    source_differences = [name for name, digest in manifest["code_sha256"].items()
                          if not (ROOT / name).is_file() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    if manifest["rubric_version"] == "1.1" and source_differences:
        raise ValueError(f"Current source differs from generated source: {source_differences}")
    for name, digest in baseline_manifest["code_sha256"].items():
        if name.startswith("reference_solvers/") and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Reference solver changed: {name}")
    catalog = json.loads((directory / catalog_file(manifest["rubric_version"]).name).read_text())
    validate_catalog(catalog)
    tasks = json.loads((directory / "tasks.json").read_text())
    answers = {"version": 1, "laeufe": [{"id": "reference-validation", "modell": "reference-solver", "antworten": [
        {"aufgabe_id": r["id"], "antwort": r["gold_answer"]} for r in records]}]}
    result = evaluate(tasks, answers)["laeufe"][0]["zusammenfassung"]
    if result["endantworten_korrekt"] != len(records):
        raise ValueError("Saved reference answers failed the existing evaluator.")
    return {"records": len(records), "rubric_version": catalog["version"],
            "historical_source_differences": source_differences, "source_matches_current": not source_differences, "counts_by_type": dict(Counter(r["task_type"] for r in records)),
            "difficulty_distribution_by_type": {kind: {level: sum(r['difficulty']['level'] == level for r in records if r['task_type'] == kind)
                 for level in ("easy", "medium", "hard")} for kind in TASK_TYPES},
            "original_ids_unchanged": True, "original_inputs_unchanged": True, "original_gold_answers_unchanged": True,
            "reference_solvers_unchanged": True, "nontranslation_questions_unchanged": True,
            "answers_recomputed_and_accepted": result["endantworten_korrekt"],
            "rubric_catalogs_complete": len(catalog["catalogs"]),
            "rubric_criteria_count": sum(len(c["criteria"]) for c in catalog["catalogs"].values()),
            "difficulty_and_rubric_bindings_valid": len(records), "reference_explanations_created": 0,
            "pilot_evaluation_performed": False,
            "methodological_limitations": ["Difficulty thresholds and weights are unvalidated task-specific heuristics, not model-performance criteria.",
                "Sufficiency and borderline scientific claims require a later annotation pilot and adjudication.",
                "Equally optimal global alignments are accepted; reference traceback is not mandatory.",
                "Unresolved annotations remain pending; report missingness before conditional failure analysis.",
                "Solver evidence is checkable reference information, not a canonical mandatory explanation or empirically validated Gold Evidence."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "datasets/pilot_v3")
    parser.add_argument("--baseline", type=Path, default=ROOT / "datasets/pilot_v1")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--run-tests", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = validate_dataset(args.dataset, args.baseline)
        if args.run_tests:
            command = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"]
            process = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, timeout=120)
            report["test_suite"] = {"command": "python3 -m unittest discover -s tests -v", "exit_code": process.returncode,
                                    "output": process.stdout + process.stderr}
            if process.returncode:
                raise ValueError("Test suite failed:\n" + process.stderr)
        serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.report:
            # Reports cannot overwrite source files or either dataset's artifacts.
            protected = [p.resolve() for root in (args.dataset, args.baseline) for p in root.iterdir()]
            protected += [p.resolve() for p in (ROOT / "dataset_pipeline").iterdir() if p.is_file()]
            if args.report.resolve() in protected or args.report.suffix != ".json":
                raise ValueError("Choose a .json report path outside existing dataset artifacts.")
            args.report.write_text(serialized, encoding="utf-8")
        print(serialized)
        return 0
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

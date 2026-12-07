"""Trusted offline import, deterministic aggregation and import-ready Excel export.

Never writes an XLSM workbook or generates scientific ratings. Returned package
utilities are not trusted or executed: this module revalidates original records
against frozen, privately authenticated inputs using repository code.
"""
import argparse
from copy import deepcopy
import csv
from pathlib import Path
import shutil

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as runtime

ROOT = Path(__file__).resolve().parents[1]


def experiment_data(experiment):
    experiment = Path(experiment).resolve()
    manifest = runtime.read_json(experiment / "private/experiment_manifest.json")
    if manifest.get("experiment_schema_version") not in ("1.0", "1.1"):
        raise ValueError("Unsupported private experiment manifest")
    freeze_file = experiment / "private/freeze.json"
    if freeze_file.exists():
        for relative, sha in runtime.read_json(freeze_file)["files_sha256"].items():
            p = experiment / relative
            if not p.resolve().is_relative_to(experiment) or runtime.digest(p) != sha:
                raise ValueError("Frozen private experiment artifact changed: " + relative)
    # A changed implementation must be reviewed/versioned before old ratings are
    # imported; do not silently validate with a different scientific contract.
    if runtime.digest(Path(runtime.__file__)) != manifest["implementation_sha256"]["llm_experiments/judge_review_runtime.py"]:
        raise ValueError("Trusted validator differs from the frozen implementation")
    importer_hash = manifest["implementation_sha256"].get("llm_experiments/judge_import.py")
    if importer_hash is not None and runtime.digest(Path(__file__)) != importer_hash:
        raise ValueError("Trusted importer differs from the frozen implementation")
    for name in ("judge_eligibility.py", "judge_metrics.py"):
        expected = manifest["implementation_sha256"].get("llm_experiments/" + name)
        if expected is not None and runtime.digest(Path(__file__).with_name(name)) != expected:
            raise ValueError("Trusted eligibility/metric implementation differs from the freeze")
    if runtime.digest(ROOT / "dataset_pipeline/rubric_v20.py") != manifest["aggregation"]["source_sha256"]:
        raise ValueError("Aggregation implementation differs from the frozen implementation")
    sample = experiment / "private/human_validation_sampling.json"
    if runtime.digest(sample) != manifest["sampling_manifest_sha256"]:
        raise ValueError("Private sampling manifest changed after freeze")
    if manifest["experiment_schema_version"] == "1.1":
        inventory = experiment / "private/response_eligibility.jsonl"
        if runtime.digest(inventory) != manifest["eligibility_manifest_sha256"]:
            raise ValueError("Private response eligibility inventory changed")
        rows = runtime.jsonl(inventory)
        keys = [(r["candidate_alias"], r["task_id"]) for r in rows]
        expected = {(a, k) for a in manifest["candidates"] for k in manifest["dataset"]["task_ids"]}
        if len(set(keys)) != len(rows) or set(keys) != expected:
            raise ValueError("Incomplete or duplicate private eligibility inventory")
        for alias, meta in manifest["candidates"].items():
            included = {r["task_id"] for r in rows if r["candidate_alias"] == alias and r["evaluation_eligible"]}
            excluded = {r["task_id"] for r in rows if r["candidate_alias"] == alias and not r["evaluation_eligible"]}
            if set(meta["eligible_task_ids"]) != included or set(meta["excluded_task_ids"]) != excluded:
                raise ValueError("Candidate eligibility summary differs from private inventory")
    return experiment, manifest


def trusted_package(experiment, package_id, returned=None):
    experiment, manifest = experiment_data(experiment)
    found = [p for p in manifest["packages"] if p["package_id"] == package_id]
    if len(found) != 1:
        raise ValueError("Unknown or duplicate private package identity")
    meta = found[0]; package = experiment / meta["path"]
    if runtime.digest(package / "package_manifest.json") != meta["manifest_sha256"]:
        raise ValueError("Trusted package manifest changed")
    original, candidates, references, catalog = runtime.package_data(package)
    if manifest["experiment_schema_version"] == "1.1":
        expected_ids = manifest["candidates"][original["candidate_alias"]]["eligible_task_ids"]
        if list(candidates) != expected_ids:
            raise ValueError("Package task set differs from trusted response eligibility")
    if returned is not None:
        returned = Path(returned)
        if runtime.digest(returned / "package_manifest.json") != meta["manifest_sha256"]:
            raise ValueError("Returned package does not match privately assigned package")
        supplied = runtime.verify_package(returned)
        if supplied != original:
            raise ValueError("Returned package metadata changed")
    return manifest, original, candidates, references, catalog


def verify_experiment(experiment, output):
    """Read-only distribution/freeze check; creates only the requested new report."""
    experiment, manifest = experiment_data(experiment)
    checked = []
    for entry in manifest["packages"]:
        _, package, candidates, references, _ = trusted_package(experiment, entry["package_id"])
        checked.append({"package_id": entry["package_id"], "tasks": len(candidates), "references": len(references),
                        "content_sha256": package["package_content_sha256"]})
    preserved = runtime.read_json(experiment / "private/source_preservation.json")
    changed = [relative for relative, sha in preserved.items() if not (ROOT / relative).is_file() or runtime.digest(ROOT / relative) != sha]
    report = {"packages": checked, "changed_read_only_sources": changed, "source_files_checked": len(preserved),
              "main_evaluation_ready": False, "judge_configuration_and_technical_smoke_test_required": True}
    runtime.write_json(output, report)
    return report


def import_reviews(experiment, package_id, returned, output, execution_metadata=None):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Import outputs are immutable; select a fresh directory")
    manifest, package, candidates, references, catalog = trusted_package(experiment, package_id, returned)
    returned = Path(returned).resolve()
    source_outputs = returned / "review_outputs"
    fingerprints = []
    for p in sorted((source_outputs / "accepted").glob("*.json")):
        try:
            fingerprints.append(runtime.value_hash(runtime.read_json(p)))
        except (ValueError, UnicodeError):
            fingerprints.append(runtime.digest(p))
    if not fingerprints:
        fingerprints = [runtime.digest(p) for p in sorted(source_outputs.rglob("*")) if p.is_file()]
    snapshot = runtime.value_hash({"package_id": package_id, "assessment_records": sorted(fingerprints)})
    ledger = Path(experiment) / "import_history"
    ledger.mkdir(exist_ok=True)
    receipt = ledger / (snapshot + ".json")
    if receipt.exists():
        raise ValueError("Duplicate import of the same returned assessment snapshot; existing import preserved: " + str(runtime.read_json(receipt)["output"]))
    # Only accepted records are current assessments. Raw submissions, malformed
    # records, duplicates and superseded incomplete history remain separately.
    output.mkdir(parents=True, exist_ok=False)
    archive = output / "raw_returned_outputs"
    for path in source_outputs.rglob("*"):
        if path.is_symlink():
            raise ValueError("Symbolic link in returned outputs")
    shutil.copytree(source_outputs, archive)
    raw_hashes = {str(p.relative_to(archive)): runtime.digest(p) for p in sorted(archive.rglob("*")) if p.is_file()}
    paths = sorted((archive / "accepted").glob("*.json"))
    candidates_meta = manifest["candidates"][package["candidate_alias"]]
    judge_meta = next(j for j in manifest["judges"] if j["judge_slot"] == package["judge_slot"])
    metadata = deepcopy(judge_meta)
    if execution_metadata is not None:
        provided = runtime.read_json(execution_metadata)
        if provided.get("judge_slot") != package["judge_slot"]:
            raise ValueError("Execution metadata judge slot mismatch")
        if provided.get("package_id", package_id) != package_id:
            raise ValueError("Execution metadata belongs to another isolated session")
        metadata.update(provided)
    if metadata.get("model") and any(j.get("model") == metadata["model"] for j in manifest["judges"] if j["judge_slot"] != package["judge_slot"]):
        raise ValueError("The two judge slots must use different models")
    forbidden = list(m["model"] for m in manifest["candidates"].values())
    forbidden.extend(j.get("model") for j in manifest["judges"] if j.get("model"))
    if metadata.get("model"):
        forbidden.append(metadata["model"])
    entries, report = runtime.inspect_reviews(paths, candidates, references, catalog, forbidden)
    raw_paths = sorted((archive / "raw").glob("*.txt"))
    _, raw_report = runtime.inspect_reviews(raw_paths, candidates, references, catalog, forbidden)
    report["retained_raw_invalid_reviews"] = raw_report["invalid_reviews"]
    report["retained_raw_duplicate_task_ids"] = raw_report["duplicate_task_ids"]
    valid = [e["validation"]["review"] for e in entries if "validation" in e and e["task_id"] not in report["duplicate_task_ids"]]
    runtime.write_jsonl(output / "validated_reviews.jsonl", valid)
    runtime.write_jsonl(output / "invalid_records.jsonl", [{k: v for k, v in e.items() if k != "validation"} for e in entries if "error" in e or e["task_id"] in report["duplicate_task_ids"]])
    runtime.write_json(output / "validation_report.json", report)
    provenance = {"import_schema_version": "1.0", "package_id": package_id,
        "package_manifest_sha256": runtime.digest(returned / "package_manifest.json"),
        "private_experiment_manifest_sha256": runtime.digest(Path(experiment) / "private/experiment_manifest.json"),
        "candidate_alias": package["candidate_alias"], "candidate_model": candidates_meta["model"],
        "original_experiment_id": candidates_meta["experiment_id"], "source_runs": candidates_meta["source_runs"],
        "judge_slot": package["judge_slot"], "execution_metadata": metadata,
        "execution_metadata_complete": bool(metadata.get("model") and metadata.get("review_session_id") and metadata.get("started_at")),
        "raw_output_files_sha256": raw_hashes, "validated_reviews_sha256": runtime.digest(output / "validated_reviews.jsonl"),
        "trusted_validator_sha256": runtime.digest(Path(runtime.__file__)), "scientific_truth_validated": False,
        "description": "Structural revalidation only; scientific ratings are preserved as explicit reviewer judgments"}
    runtime.write_json(output / "import_manifest.json", provenance)
    runtime.write_json(receipt, {"package_id": package_id, "assessment_snapshot_sha256": snapshot,
        "output": str(output.resolve()), "import_manifest_sha256": runtime.digest(output / "import_manifest.json")})
    return report


def verified_import(experiment, imported):
    imported = Path(imported); provenance = runtime.read_json(imported / "import_manifest.json")
    experiment, manifest = experiment_data(experiment)
    if runtime.digest(experiment / "private/experiment_manifest.json") != provenance["private_experiment_manifest_sha256"]:
        raise ValueError("Import belongs to another private experiment")
    if runtime.digest(imported / "validated_reviews.jsonl") != provenance["validated_reviews_sha256"]:
        raise ValueError("Validated review file changed after import")
    for relative, sha in provenance["raw_output_files_sha256"].items():
        p = imported / "raw_returned_outputs" / relative
        if not p.resolve().is_relative_to((imported / "raw_returned_outputs").resolve()) or runtime.digest(p) != sha:
            raise ValueError("Preserved raw output changed after import")
    _, package, candidates, references, catalog = trusted_package(experiment, provenance["package_id"])
    entries, report = runtime.inspect_reviews([imported / "validated_reviews.jsonl"], candidates, references, catalog)
    if report["invalid_reviews"] or report["duplicate_task_ids"]:
        raise ValueError("Imported review no longer passes trusted structural validation")
    return manifest, package, entries, provenance


def aggregate_import(experiment, imported, output):
    manifest, package, entries, provenance = verified_import(experiment, imported)
    # The frozen scientific contract, source formula and implementation must
    # still match; do not reinterpret historical assessments after a rubric edit.
    active = rubric.load_catalog()
    if active["source"]["sha256"] != manifest["authoritative_template_sha256"]:
        raise ValueError("Active rubric template changed; frozen review needs explicit version handling")
    rows = []
    for entry in entries:
        review = entry["validation"]["review"]
        statuses = {r["criterion_id"]: r["status"] for r in review["criterion_evaluations"]}
        aggregation = rubric.aggregate(statuses, review["task_type"])
        rows.append({"task_id": review["task_id"], "task_type": review["task_type"],
            "candidate_alias": package["candidate_alias"], "judge_slot": package["judge_slot"],
            "candidate_model": provenance["candidate_model"], "original_experiment_id": provenance["original_experiment_id"],
            **aggregation, "complete": entry["validation"]["complete"],
            "manual_review_flags": entry["validation"]["manual_review_flags"],
            "additional_scientific_errors": entry["validation"]["additional_scientific_errors"],
            "confirmed_by_researcher": False,
            "stored_answer_correctness": manifest["candidates"][package["candidate_alias"]]["stored_answer_correctness"][review["task_id"]]})
    if output is not None:
        runtime.write_jsonl(output, rows)
    return rows


def export_excel_intermediate(experiment, imported, output):
    """A:K rows + sidecars, never mutate master workbooks or claim native export."""
    output = Path(output)
    if output.exists():
        raise FileExistsError("Export destination exists")
    manifest, package, entries, provenance = verified_import(experiment, imported)
    output.mkdir(parents=True, exist_ok=False)
    rows = []; sidecars = []
    for e in entries:
        r = e["validation"]["review"]
        for c in r["criterion_evaluations"]:
            rows.append([r["task_type"], r["task_id"], c["criterion_id"], c["dimension"], c["description"],
                         c["applicability"], c["status"], c["justification"], c["evidence_quote"], c["checked"], c["reviewer_note"]])
        sidecars.append({"task_id": r["task_id"], "manual_review": [
            {"criterion_id": c["criterion_id"], "reasons": c["manual_review_reasons"]} for c in r["criterion_evaluations"] if c["manual_review"]],
            "additional_scientific_errors": r["additional_scientific_errors"], "verification_calculations": r["verification_calculations"]})
    headers = ["Aufgabentyp", "Task-ID", "Kriterium-ID", "Dimension", "Beschreibung", "Anwendbarkeit", "Status", "Begründung", "Evidenz (Zitat)", "Geprüft", "Reviewer-Notiz"]
    runtime.write_json(output / "worksheet_rows.json", {"sheet_columns": "A:K", "headers": headers, "rows": rows})
    # TSV is a convenience, JSON is the lossless primary import-ready artifact.
    # User scientific text may start with '='; it must be imported as TEXT.
    with (output / "worksheet_rows.tsv").open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t"); writer.writerow(headers); writer.writerows(rows)
    runtime.write_jsonl(output / "manual_review_and_verification.jsonl", sidecars)
    runtime.write_json(output / "export_manifest.json", {"package_id": package["package_id"],
        "reviewer_worksheet": "Researcher must explicitly assign reviewer A or B; judge slots are not implicitly human-reviewer slots",
        "master_workbook": manifest["candidates"][package["candidate_alias"]]["master_workbook"],
        "master_workbook_unchanged": True, "native_excel_export_verified": False,
        "status": "validated import-ready intermediate only", "rows": len(rows),
        "source_validated_reviews_sha256": provenance["validated_reviews_sha256"],
        "join_key": ["task_type", "task_id", "criterion_id"],
        "required_manual_steps": ["Use a disposable native Excel copy and match criterion rows by full task and criterion IDs, never row position.",
            "The finalized transcription wording may differ from immutable masters. Reconcile in a disposable copy only after explicit researcher approval; do not overwrite criterion metadata blindly.",
            "Compare A:F metadata to the frozen rubric. Import G:K only into an explicitly selected empty reviewer destination; do not overwrite human or confirmed assessments.",
            "Import all free text as text, never execute formulas supplied as assessment content.",
            "Leave null statuses blank and preserve incomplete indicators/manual flags in sidecars. Verify macros, formulas, validation, formatting, and save/reopen in native Excel before any production transfer."]})
    return {"criterion_rows": len(rows), "native_excel_export_verified": False}


def disagreements(experiment, imports, output):
    """Later targeted cases, kept separate from the frozen random sample."""
    grouped = {}; seen_packages = set()
    for imported in imports:
        manifest, package, entries, _ = verified_import(experiment, imported)
        if package["package_id"] in seen_packages:
            raise ValueError("Duplicate imported package")
        seen_packages.add(package["package_id"])
        for e in entries:
            row = e["validation"]["review"]
            eligible = manifest["candidates"][package["candidate_alias"]].get("eligible_task_ids")
            if eligible is not None and row["task_id"] not in eligible:
                continue
            grouped.setdefault((package["candidate_alias"], row["task_id"]), {})[package["judge_slot"]] = row
    cases = []
    for (alias, ident), judges in sorted(grouped.items()):
        if set(judges) != {"judge_a", "judge_b"}:
            continue
        a = {c["criterion_id"]: c["status"] for c in judges["judge_a"]["criterion_evaluations"]}
        b = {c["criterion_id"]: c["status"] for c in judges["judge_b"]["criterion_evaluations"]}
        different = sorted(k for k in a if a[k] != b[k])
        unresolved = sorted(k for k in a if a[k] is None or b[k] is None)
        if different or unresolved:
            cases.append({"candidate_alias": alias, "task_id": ident, "differing_criteria": different,
                          "unresolved_criteria": unresolved, "adjudication": None})
    runtime.write_jsonl(output, cases)
    return {"targeted_cases": len(cases), "random_sample_changed": False, "automatic_adjudication": False}


def metric_report(experiment, imports, output):
    """Private conditioned metrics from stored answers and optional reviewed imports."""
    from .judge_metrics import scientific_metrics
    experiment, manifest = experiment_data(experiment)
    if manifest["experiment_schema_version"] != "1.1":
        raise ValueError("Scientific metrics require the finalized response eligibility distribution")
    classifications = []; seen = set()
    # Aggregation always uses revalidated imports, never a caller's unchecked labels.
    for imported in imports:
        _, package, _, _ = verified_import(experiment, imported)
        if package["package_id"] in seen:
            raise ValueError("Use one current import per package, not multiple snapshots")
        seen.add(package["package_id"])
        classifications.extend(aggregate_import(experiment, imported, None))
    result = scientific_metrics(manifest, runtime.jsonl(experiment / "private/response_eligibility.jsonl"), classifications)
    runtime.write_json(output, result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify", "import", "aggregate", "export-excel", "disagreements", "metrics"))
    parser.add_argument("--experiment", type=Path, required=True)
    parser.add_argument("--package-id")
    parser.add_argument("--returned-package", type=Path)
    parser.add_argument("--execution-metadata", type=Path)
    parser.add_argument("--imported", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "verify":
        result = verify_experiment(args.experiment, args.output)
    elif args.command == "metrics":
        result = metric_report(args.experiment, args.imported or [], args.output)
    elif args.command == "import":
        if not args.package_id or not args.returned_package:
            parser.error("import requires --package-id and --returned-package")
        result = import_reviews(args.experiment, args.package_id, args.returned_package, args.output, args.execution_metadata)
    elif args.command == "disagreements":
        if not args.imported or len(args.imported) < 2:
            parser.error("disagreements requires at least two --imported directories")
        result = disagreements(args.experiment, args.imported, args.output)
    else:
        if not args.imported or len(args.imported) != 1:
            parser.error("command requires exactly one --imported directory")
        if args.command == "aggregate":
            result = {"aggregated_reviews": len(aggregate_import(args.experiment, args.imported[0], args.output))}
        else:
            result = export_excel_intermediate(args.experiment, args.imported[0], args.output)
    print(runtime.canonical(result))


if __name__ == "__main__":
    main()

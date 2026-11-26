"""Final technical acceptance of persisted reviews, without scientific re-review.

Uses unchanged trusted validators/import/aggregation/export. Keeps complete
original returns as evidence and explicitly stages frozen package files separately
from transport extras. Issued distributions are never edited.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path
import shutil
import zipfile

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as runtime
from . import judge_import as importer
from .judge_eligibility import response_eligibility
from .judge_reference import export_references
from .judge_standalone import check_xlsx, source_pairs, ROOT

SMOKE = ROOT / "results/reviews/rubric_v2_smoke_test_v1_0"
MAIN = ROOT / "results/reviews/rubric_v2_standalone_v1_1"
FINAL_MODELS = {"judge_a": "GPT-6.2 Sol", "judge_b": "GPT-6.2 Astra"}
SUMMARY_FIELDS = ("expected_tasks", "structurally_valid_reviews", "complete_reviews", "incomplete_reviews",
    "invalid_reviews", "missing_task_ids", "duplicate_task_ids", "manual_review_flags", "additional_scientific_errors")


def inventory(directory):
    directory = Path(directory)
    return {str(p.relative_to(directory)): runtime.digest(p) for p in sorted(directory.rglob("*")) if p.is_file()}


def project_package(source, destination, *, outputs=False, expected_manifest_hash=None):
    """Explicit transport projection, not repair: all listed files must match.

    Caller archives original returns including every extra file independently.
    Manifest bytes are copied verbatim; scientific and raw review bytes are never
    rewritten. No relaxed validator or replacement manifest is introduced.
    """
    source = Path(source); destination = Path(destination)
    if destination.exists():
        raise FileExistsError("Projection destination exists")
    if expected_manifest_hash and runtime.digest(source / "package_manifest.json") != expected_manifest_hash:
        raise ValueError("Returned manifest differs from trusted issuance")
    manifest = runtime.read_json(source / "package_manifest.json")
    for p in source.rglob("*"):
        if p.is_symlink():
            raise ValueError("Symbolic link in return")
    for relative, sha in manifest["files_sha256"].items():
        p = source / relative
        if not p.resolve().is_relative_to(source.resolve()) or not p.is_file() or runtime.digest(p) != sha:
            raise ValueError("Frozen file changed or missing: " + relative)
    extras = [str(p.relative_to(source)) for p in sorted(source.rglob("*")) if p.is_file()
        and p.relative_to(source).parts[0] != "review_outputs" and "__pycache__" not in p.parts
        and str(p.relative_to(source)) not in manifest["files_sha256"] and p.name != "package_manifest.json"]
    destination.mkdir(parents=True)
    for relative in (*manifest["files_sha256"], "package_manifest.json"):
        dest = destination / relative; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / relative, dest)
    if outputs:
        shutil.copytree(source / "review_outputs", destination / "review_outputs")
    else:
        (destination / "review_outputs").mkdir()
    runtime.package_data(destination)  # Unchanged strict check on the projection.
    return {"original_manifest_matches_issuance": True, "all_frozen_files_match": True,
        "transport_extras_outside_review_outputs": extras,
        "unprojected_extras_preserved_in_full_original_evidence": True,
        "scientific_or_review_records_modified": False}


def review_audit(source, package):
    source = Path(source); package = Path(package)
    pm, candidates, refs, catalog = runtime.package_data(package)
    accepted, report = runtime.inspect_reviews(runtime.accepted_paths(package), candidates, refs, catalog)
    expected_flags = 1 if pm["judge_slot"] == "judge_a" else 4
    expected_errors = 0 if pm["judge_slot"] == "judge_a" else 2
    expected = dict(zip(SUMMARY_FIELDS, (7, 7, 6, 1, 0, [], [], expected_flags, expected_errors)))
    if any(report[k] != v for k, v in expected.items()):
        raise ValueError("Persisted review summary differs from reported smoke results")
    by_id = {e["task_id"]: e["validation"]["review"] for e in accepted}
    batches = []; concat = []; snapshots = []
    for number, size in enumerate((3, 3, 1), 1):
        path = source / "review_outputs" / f"submission_{number:03}.jsonl"
        records = runtime.jsonl(path); ids = [r["task_id"] for r in records]
        if ids != pm["task_order"][(number - 1) * 3:(number - 1) * 3 + size]:
            raise ValueError("Unexpected batch membership/order")
        entries, batch_report = runtime.inspect_reviews([path], candidates, refs, catalog)
        if batch_report["invalid_reviews"] or any(r != by_id[r["task_id"]] for r in records):
            raise ValueError("Original submission differs from persisted accepted assessment")
        raw = source / "review_outputs/raw" / (runtime.digest(path) + ".txt")
        receipt = source / "review_outputs" / ("batch_" + runtime.digest(path) + ".json")
        if not raw.exists() or raw.read_bytes() != path.read_bytes() or not receipt.exists():
            raise ValueError("Missing or inconsistent raw batch/receipt")
        receipt_value = runtime.read_json(receipt)
        if receipt_value["persisted_task_ids"] != ids or receipt_value["existing_record_conflicts"]:
            raise ValueError("Unexpected persistence receipt")
        for field in SUMMARY_FIELDS:
            if receipt_value[field] != batch_report[field]:
                raise ValueError("Batch receipt contradicts original review records")
        check = runtime.read_json(source / "review_outputs" / f"check_{number:03}.json")
        if any(check[k] != batch_report[k] for k in SUMMARY_FIELDS):
            raise ValueError("Per-batch validation report differs")
        batches.append({"batch": number, "task_ids": ids, "size": size,
            "submission_sha256": runtime.digest(path), "raw_sha256": runtime.digest(raw),
            "accepted_records_semantically_identical": True, "receipt_and_validation_match": True})
        concat.extend(records)
    if len({r["task_id"] for r in concat}) != 7 or set(by_id) != {r["task_id"] for r in concat}:
        raise ValueError("Missing, duplicate or unassigned submitted task")
    optional_root_reports = []
    for relative in ("check_cumulative.json", "completion.json", "review_outputs/check_cumulative.json", "review_outputs/completion.json"):
        if not (source / relative).exists() and not relative.startswith("review_outputs/"):
            optional_root_reports.append(relative)
            continue  # Canonical reports are mandatory; transport copies are not.
        supplied = runtime.read_json(source / relative)
        if any(supplied[k] != report[k] for k in SUMMARY_FIELDS):
            raise ValueError("Cumulative/completion report differs from accepted records")
    # Earlier root copies and explicit resume snapshots are retained as evidence;
    # comparisons support content preservation, not authenticated chronology.
    for path in sorted(source.rglob("submission_*.jsonl")):
        if path.parent == source / "review_outputs":
            continue
        canonical = source / "review_outputs" / path.name
        if not canonical.exists() or path.read_bytes() != canonical.read_bytes():
            raise ValueError("A preserved duplicate/resume submission differs")
        snapshots.append({"path": str(path.relative_to(source)), "sha256": runtime.digest(path), "same_bytes_as_canonical": True})
    zip_evidence = []
    for path in sorted((source / "review_outputs").glob("*.zip")):
        checked = []
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                relative = name.split("/", 1)[-1]
                if relative.startswith("review_outputs/accepted/") or relative.startswith("review_outputs/submission_"):
                    current = source / relative
                    if current.is_file():
                        sha = hashlib.sha256(archive.read(name)).hexdigest()
                        if sha != runtime.digest(current):
                            raise ValueError("Archived review snapshot differs from current persisted output")
                        checked.append({"member": name, "sha256": sha})
        zip_evidence.append({"path": str(path.relative_to(source)), "matching_review_members": checked})
    criterion_flags = sum(c["manual_review"] for row in by_id.values() for c in row["criterion_evaluations"])
    additional_flags = sum(e["manual_review"] for row in by_id.values() for e in row["additional_scientific_errors"])
    return {"summary": {k: report[k] for k in SUMMARY_FIELDS}, "batches": batches, "snapshots": snapshots,
        "absent_optional_root_reports": optional_root_reports,
        "zip_evidence": zip_evidence, "criterion_manual_flags": criterion_flags, "additional_error_manual_flags": additional_flags,
        "criterion_assessments": sum(len(r["criterion_evaluations"]) for r in by_id.values()),
        "unresolved": {k: [c["criterion_id"] for c in r["criterion_evaluations"] if c["status"] is None]
                       for k, r in by_id.items() if any(c["status"] is None for c in r["criterion_evaluations"])},
        "limitation": "Batch order is established from task membership and receipts. No authenticated session transcript, actual pause-time accepted-file hashes or UI configuration telemetry is available; chronological isolation and actual settings cannot be independently established."}


def main_audit():
    main, manifest = importer.experiment_data(MAIN)
    private_rows = runtime.jsonl(main / "private/response_eligibility.jsonl")
    lookup = {(r["candidate_alias"], r["task_id"]): r for r in private_rows}
    checks = []; materials = {}; scans = []
    for alias, meta in manifest["candidates"].items():
        pairs, _ = source_pairs({"source_runs": meta["source_runs"], "selected": 140})
        expected = {}
        for task, response in pairs:
            eligibility = response_eligibility(response)
            stored = lookup[(alias, task["id"])]
            if any(stored[k] != v for k, v in eligibility.items()):
                raise ValueError("Main eligibility differs from original metadata")
            if eligibility["evaluation_eligible"]:
                expected[task["id"]] = {"task_id": task["id"], "task_type": task["task_type"],
                    "question": task["question"], "input": task["input"], "explanation": response["explanation"]}
        order = sorted(expected, key=lambda k: (rubric.TASKS.index(expected[k]["task_type"]), k))
        for slot in ("judge_a", "judge_b"):
            package = main / "judge_review_packages" / slot / alias
            _, pm, candidates, refs, catalog = importer.trusted_package(main, slot + "_" + alias)
            if list(candidates) != order or candidates != expected or pm["batch_size"] != 10:
                raise ValueError("Main input, eligibility, batch size or order mismatch")
            if list((package / "review_outputs").iterdir()):
                raise ValueError("Unexpected results in a main evaluation package")
            if any(set(r) != {"task_id", "task_type", "question", "input", "explanation"} for r in candidates.values()):
                raise ValueError("Unexpected main candidate fields")
            check_xlsx(package / "review_inputs" / (alias + ".xlsx"), list(candidates.values()), [m["model"] for m in manifest["candidates"].values()])
            inventory_files = pm["files_sha256"]
            for rel in inventory_files:
                if any(term in rel.lower() for term in ("private/", "human_validation", "accepted/", "submission_", "smoke_test")):
                    raise ValueError("Prohibited file in main scientific package")
                p = package / rel
                if p.suffix in (".json", ".jsonl", ".txt", ".md", ".ndjson", ".py"):
                    value = p.read_text(encoding="utf-8")
                    for prohibited in (*FINAL_MODELS.values(), *[m["model"] for m in manifest["candidates"].values()]):
                        if prohibited in value:
                            raise ValueError("Identity disclosure in main package: " + rel)
            common = {rel: inventory_files[rel] for rel in ("judge_prompt.txt", "rubric.v2.0.json", "methodology.md",
                "output_schema.json", "references/reference_information.jsonl", "review_instructions.md")}
            if materials and common != materials:
                raise ValueError("Main scientific material differs across packages")
            materials = common
            checks.append({"package_id": pm["package_id"], "eligible_tasks": len(candidates), "excluded": 140 - len(candidates),
                "batch_size": pm["batch_size"], "canonical_eligible_order": True, "blinding_inventory_verified": True,
                "review_outputs_empty": True, "manifest_sha256": runtime.digest(package / "package_manifest.json")})
        a = runtime.read_json(main / "judge_review_packages/judge_a" / alias / "package_manifest.json")
        b = runtime.read_json(main / "judge_review_packages/judge_b" / alias / "package_manifest.json")
        if a["files_sha256"] != b["files_sha256"]:
            raise ValueError("Judge inputs differ for the same main candidate")
    # Factual scientific reference recomputation, no candidate/explanation scoring.
    dataset = runtime.jsonl(ROOT / manifest["dataset"]["identifier"] / "dataset.jsonl")
    recomputed = {r["task_id"]: r for r in export_references(dataset, ROOT)}
    recorded = {r["task_id"]: r for r in runtime.jsonl(main / "private/reference_information.jsonl")}
    if recomputed != recorded:
        raise ValueError("Main scientific evidence differs from original deterministic solvers")
    return {"packages": checks, "eligibility_records_checked": len(private_rows), "references_verified": len(recorded),
        "all_scientific_material_identical": True, "judge_inputs_identical_per_candidate": True,
        "frozen_main_judge_metadata": "Unassigned null model values preserved; final mapping is in the private external amendment",
        "required_change": "Before researcher freeze, retain the versioned configuration amendment with the main manifest and provide actual per-session metadata at import. No judge-facing material change is required."}


def verify_export(imported, aggregated, exported):
    reviews = runtime.jsonl(Path(imported) / "validated_reviews.jsonl")
    expected_rows = []
    for row in reviews:
        for c in row["criterion_evaluations"]:
            expected_rows.append([row["task_type"], row["task_id"], c["criterion_id"], c["dimension"], c["description"],
                c["applicability"], c["status"], c["justification"], c["evidence_quote"], c["checked"], c["reviewer_note"]])
    data = runtime.read_json(Path(exported) / "worksheet_rows.json")
    if data["rows"] != expected_rows:
        raise ValueError("Excel-ready fields differ from validated assessments")
    sidecars = {r["task_id"]: r for r in runtime.jsonl(Path(exported) / "manual_review_and_verification.jsonl")}
    aggregates = {r["task_id"]: r for r in aggregated}
    for review in reviews:
        side = sidecars[review["task_id"]]
        expected_flags = [{"criterion_id": c["criterion_id"], "reasons": c["manual_review_reasons"]}
                          for c in review["criterion_evaluations"] if c["manual_review"]]
        if side["manual_review"] != expected_flags or side["additional_scientific_errors"] != review["additional_scientific_errors"] or side["verification_calculations"] != review["verification_calculations"]:
            raise ValueError("Manual flags/additional errors/verification were lost in export")
        statuses = [c["status"] for c in review["criterion_evaluations"]]
        # Independent precedence assertion against assigned statuses, not a new
        # scientific assessment or a replacement production aggregation engine.
        expected = ("no status" if None in statuses else "incorrect" if any(s in ("Incorrect", "Missing") for s in statuses)
            else "mostly incorrect" if "Mostly incorrect" in statuses else "mostly correct" if "Mostly correct" in statuses
            else "correct" if "Correct" in statuses else "no status")
        result = aggregates[review["task_id"]]
        binary = "correct" if expected in ("correct", "mostly correct") else "incorrect" if expected in ("incorrect", "mostly incorrect") else None
        if result["label"] != expected or result["binary_label"] != binary:
            raise ValueError("Deterministic aggregation precedence/binary mapping differs")
    return {"task_records": len(reviews), "criterion_rows": len(expected_rows), "fields_preserved_exactly": True,
        "flags_errors_verifications_preserved": True, "unresolved_status_values": "original JSON null, not an added rubric status",
        "aggregation_precedence_and_binary_verified": True, "flags_and_additional_errors_not_arguments_to_aggregator": True,
        "native_excel_import_verified": False, "master_workbooks_modified": False}


def run(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    source, original = importer.experiment_data(SMOKE)
    # Archive the complete returned distribution before any metadata amendment.
    evidence = output / "evidence/original_smoke_distribution"
    shutil.copytree(source, evidence)
    experiment = output / "acceptance_experiment"; private = experiment / "private"; private.mkdir(parents=True)
    original_hashes = inventory(source)
    runtime.write_json(output / "original_smoke_file_hashes.json", original_hashes)
    for name in ("experiment_manifest.json", "smoke_test_manifest.json", "configuration.json", "freeze.json"):
        p = private / "historical_issuance" / name; p.parent.mkdir(exist_ok=True)
        shutil.copyfile(source / "private" / name, p)
    for name in ("human_validation_sampling.json", "response_eligibility.jsonl"):
        shutil.copyfile(source / "private" / name, private / name)
    baselines = {str(p.relative_to(ROOT)): runtime.digest(p) for p in MAIN.rglob("*") if p.is_file()}
    baselines.update({str(source.relative_to(ROOT) / rel): sha for rel, sha in original_hashes.items()})
    for relative in runtime.read_json(source / "private/source_preservation.json"):
        baselines[relative] = runtime.digest(ROOT / relative)
    runtime.write_json(private / "source_preservation.json", baselines)
    projection = {}; audits = {}; updated = deepcopy(original)
    for meta in original["packages"]:
        slot = meta["package_id"].removesuffix("_smoke_test")
        p = source / meta["path"]
        projection[slot] = project_package(p, experiment / meta["path"], expected_manifest_hash=meta["manifest_sha256"])
        returned = output / "returned_projection" / slot
        project_package(p, returned, outputs=True, expected_manifest_hash=meta["manifest_sha256"])
        audits[slot] = review_audit(p, returned)
    amendment = {"configuration_version": "1.1", "supersedes_issuance_configuration": "original smoke v1.0 assignments",
        "historical_manifest_sha256": runtime.digest(source / "private/experiment_manifest.json"),
        "authority": "Researcher final end-to-end verification request and current configuration documents",
        "date": "2026-11-26", "judges": [{"judge_slot": slot, "model": model, "reasoning_effort": "High",
            "execution_environment": "Codex", "verification": "researcher_reported; UI/session telemetry unavailable"}
            for slot, model in FINAL_MODELS.items()],
        "scientific_material_or_review_records_changed": False, "issued_main_distribution_changed": False}
    runtime.write_json(private / "configuration_amendment.v1.1.json", amendment)
    for j in updated["judges"]:
        slot = j["judge_slot"]
        j["model"] = FINAL_MODELS[slot]
        j["reasoning_configuration"] = {"effort": "High", "verification": "researcher_reported"}
        j["codex_environment"] = {"product": "Codex", "verification": "researcher_reported"}
        j["actual_model_configuration_verified"] = False
        j["execution_metadata_source"] = "private configuration amendment v1.1; actual model version/session ID/start time unavailable"
        j["intended_configuration"]["model"] = FINAL_MODELS[slot]
    for j in updated["intended_judge_configurations"]:
        j["model"] = FINAL_MODELS[j["judge_slot"]]
    updated["configuration_version"] = "1.1"
    updated["source_issued_manifest_sha256"] = runtime.digest(source / "private/experiment_manifest.json")
    updated["readiness"].update(actual_codex_sessions_run=True, execution_settings_independently_verified=False,
        actual_session_execution_evidence="researcher report and completed persisted outputs; no UI/session telemetry", main_evaluation_ready=False)
    runtime.write_json(private / "experiment_manifest.json", updated)
    runtime.write_json(private / "smoke_test_manifest.json", {"configuration_version": "1.1", "purpose": "technical_smoke_test_acceptance",
        "experiment_manifest_sha256": runtime.digest(private / "experiment_manifest.json"),
        "historical_issuance_manifest_sha256": amendment["historical_manifest_sha256"], "configuration_amendment": "configuration_amendment.v1.1.json",
        "judges": amendment["judges"], "original_scientific_reviews_preserved": True, "main_distribution_unchanged": True})
    runtime.write_json(private / "freeze.json", {"freeze_schema_version": "1.0",
        "files_sha256": {str(p.relative_to(experiment)): runtime.digest(p) for p in private.iterdir() if p.is_file()}})
    importer.experiment_data(experiment)
    imports = {}; exports = {}; duplicates = {}
    for slot in FINAL_MODELS:
        dest = output / "imports" / slot
        imports[slot] = importer.import_reviews(experiment, slot + "_smoke_test", output / "returned_projection" / slot, dest)
        aggregate = importer.aggregate_import(experiment, dest, dest / "aggregation.jsonl")
        exporter = dest / "excel_ready"; importer.export_excel_intermediate(experiment, dest, exporter)
        exports[slot] = verify_export(dest, aggregate, exporter)
        try:
            importer.import_reviews(experiment, slot + "_smoke_test", output / "returned_projection" / slot, output / "duplicate_attempts" / slot)
        except ValueError as error:
            if "Duplicate import" not in str(error):
                raise
            duplicates[slot] = {"detected": True, "reason": str(error), "second_import_created": False}
        else:
            raise ValueError("Duplicate import was not rejected")
    main = main_audit()
    after = {relative: runtime.digest(ROOT / relative) for relative in baselines}
    if baselines != after or inventory(source) != original_hashes:
        raise ValueError("Original sources changed during acceptance")
    result = {"technical_acceptance_version": "1.0", "updated_judge_configuration": amendment,
        "projection": projection, "review_integrity": audits, "trusted_import": imports, "aggregation_and_export": exports,
        "duplicate_import_checks": duplicates, "main_packages": main, "preservation": {
            "source_files_checked": len(baselines), "original_smoke_files_preserved": len(original_hashes),
            "originals_unchanged": True, "main_distribution_unchanged": True, "master_workbooks_unchanged": True},
        "readiness": "READY FOR EXPERIMENTAL FREEZE WITH DOCUMENTED LIMITATIONS",
        "experiment_declared_frozen": False, "main_evaluation_started": False,
        "limitations": ["Strict original return-directory validation rejects documented transport extras; frozen files match and trusted import used a manifest-exact projection with complete originals archived.",
            "Actual UI model/version/High reasoning, session isolation, memory/custom-instruction/network settings and timestamps are researcher-reported, not independently verified.",
            "Available receipts/snapshots show preserved content, but authenticated pause-time hash/session logs are unavailable, especially for Judge B.",
            "The immutable main private manifest remains historically unassigned; the versioned external configuration amendment must accompany researcher freeze and actual session metadata.",
            "Native Excel import is not claimed; exact import-ready JSON/TSV/sidecars verified. Manual scientific issues remain unresolved."]}
    runtime.write_json(output / "technical_acceptance.json", result)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    result = run(args.output)
    print(runtime.canonical({"readiness": result["readiness"], "imported_reviews": sum(v["structurally_valid_reviews"] for v in result["trusted_import"].values()),
        "criterion_rows": sum(v["criterion_rows"] for v in result["aggregation_and_export"].values()), "main_packages_verified": len(result["main_packages"]["packages"])}))


if __name__ == "__main__":
    main()

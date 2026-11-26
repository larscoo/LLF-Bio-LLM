"""Prepare a separate technical smoke distribution using frozen main-review tools.

No scientific reviews, inference or performance metrics. Review/import/aggregate/
export implementations are reused unchanged; only packaging and session control
differ. Previously issued distributions and source records remain read-only.
"""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import re
import shlex
import shutil

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as runtime
from .judge_eligibility import eligibility_record, POLICY_VERSION
from .judge_reference import export_references
from .judge_standalone import ROOT, author_inputs, check_xlsx, transcription_audit
from .review_workbooks import source_pairs
from .selection import load_dataset
from .judge_import import experiment_data, trusted_package

VERSION = "1.0"
CONFIG = Path(__file__).with_name("judge_smoke_config.v1.json")
SCIENCE_FILES = ("judge_prompt.txt", "rubric.v2.0.json", "methodology.md", "output_schema.json")


def locate_initial_prompt(directory):
    files = sorted(p for p in Path(directory).iterdir() if p.is_file() and p.suffix.lower() == ".txt")
    if len(files) != 1:
        raise ValueError("Ambiguous or missing initial prompt; inspect direct TXT files: " + repr([p.name for p in files]))
    content = files[0].read_text(encoding="utf-8")
    required = ("assigned standalone review package", "Scientific Evaluation Prompt", "package manifest",
                "prescribed order and batch size", "technical completion report")
    if not all(term in content for term in required):
        raise ValueError("The only direct TXT file is not recognizable as the standardized initial review prompt")
    return files[0]


def operational_instructions(text):
    """Minimal smoke-specific operational changes; no scientific instruction edit."""
    old = "No judge model has been preselected."
    if text.count(old) != 1:
        raise ValueError("Operational source changed; review the intended smoke adaptation")
    text = text.replace(old, "The researcher assigns the judge model outside this package; actual execution settings are recorded privately.")
    gate = """# Technical session control

This is a technical integration smoke test, not calibration. Use the same scientific
contract and tools as the main review. The manifest sets seven responses and batch
size 3 (main packages use 10). Expected batches are 3, 3 and 1.

Process only ONE pending batch per researcher instruction. After validating and
persisting that batch, run next-batch, report technical progress, and STOP. Wait for
the researcher to authorize the next batch. Do not start it automatically. This
applies to the initial prompt as well. Do not repeat an already persisted review.

External web/network access and external LLMs are prohibited. Use only this
individual workspace and package-local deterministic tools. The researcher must
configure actual filesystem/network permissions separately; instructions do not
prove isolation or tool enforcement.

Unresolved scientific criteria, negative ratings, manual flags and additional
scientific errors are legitimate scientific outcomes. Do not manufacture outcomes
for testing. Do not calculate agreement, CAEER or explanation correctness rates,
or adjust the rubric, prompts, thresholds or judge selection from smoke outcomes.
After the final batch generate the existing technical completion report.

The unchanged initial_prompt.txt starts the session; judge_prompt.txt is the
separate unchanged authoritative scientific contract. Follow the operational
instructions below, with this explicit pause gate and manifest batch size.

"""
    return gate + text


def select_historical(config, main, main_manifest):
    directory = ROOT / config["source_run"]
    source_config = runtime.read_json(directory / "config.json")
    if source_config.get("run_id") != config["expected_source_run_id"]:
        raise ValueError("Historical source run identity changed; no silent alternate selection")
    pairs, source_hashes = source_pairs({"source_runs": [config["source_run"]], "selected": 7})
    if Counter(t["task_type"] for t, r in pairs) != Counter({kind: 1 for kind in rubric.TASKS}):
        raise ValueError("Historical source does not provide exactly one response per task type")
    pairs.sort(key=lambda p: rubric.TASKS.index(p[0]["task_type"]))
    models = {r.get("model") for t, r in pairs}
    if len(models) != 1 or not next(iter(models)):
        raise ValueError("Expected one recorded generating model for the historical seven-response source")
    model = next(iter(models))
    eligibility = [eligibility_record("smoke_test", model, source_config["run_id"], source_config["run_id"], r) for t, r in pairs]
    if not all(row["evaluation_eligible"] for row in eligibility):
        raise ValueError("The selected historical source is not fully eligible; report limitation before choosing a reproducible alternative")
    load_dataset(ROOT / main_manifest["dataset"]["identifier"])
    dataset = {r["id"]: r for r in runtime.jsonl(ROOT / main_manifest["dataset"]["identifier"] / "dataset.jsonl")}
    main_references = {r["task_id"]: r for r in runtime.jsonl(main / "private/reference_information.jsonl")}
    records = []
    for task, response in pairs:
        if task["id"] not in dataset:
            raise ValueError("Historical task is outside the verified source dataset; explicit deterministic reference export is required")
        record = dataset[task["id"]]
        if any(task.get(k) != record.get(k) for k in ("id", "task_type", "question", "input")) or task["difficulty"]["features"] != record["difficulty"]["features"]:
            raise ValueError("Historical task conventions, original question/input or applicability features differ: " + task["id"])
        records.append(record)
    references = export_references(records, ROOT)
    if any(ref != main_references[ref["task_id"]] for ref in references):
        raise ValueError("Historical task reference does not match verified main scientific evidence")
    audit = transcription_audit(rubric.load_catalog(), records)
    if not audit["both_strand_types_and_orientations_explicitly_supported"]:
        raise ValueError("Current transcription rubric does not support all required orientations")
    inputs = [{"task_id": t["id"], "task_type": t["task_type"], "question": t["question"],
               "input": deepcopy(t["input"]), "explanation": r["explanation"]} for t, r in pairs]
    main_runs = {runtime.read_json(ROOT / source / "config.json")["run_id"]
                 for m in main_manifest["candidates"].values() for source in m["source_runs"]}
    ids = {row["task_id"] for row in inputs}
    if source_config["run_id"] in main_runs:
        raise ValueError("Configured historical responses overlap the final main response population")
    sampling = runtime.read_json(main / "private/human_validation_sampling.json")
    overlap = {"response_identity": "original run ID + full task ID; source is not a final-model full run",
        "main_response_overlap": [], "main_task_id_overlap": sorted(ids & set(main_manifest["dataset"]["task_ids"])),
        "main_eligible_task_id_overlap_by_candidate": {a: sorted(ids & set(m["eligible_task_ids"])) for a, m in main_manifest["candidates"].items()},
        "human_validation_task_id_overlap": {name: sorted(ids & set(selected)) for name, selected in sampling["subsets"].items()},
        "limitation": "All seven task questions have appeared in historical development. They share task IDs with main questions but are different generating-model/run responses. No main population or sample is changed."}
    disclosures = [row["task_id"] for row in inputs if re.search(
        r"\b(?:qwen|gpt|openai|anthropic|codex|claude|deepseek|as an? AI)\b", row["explanation"], re.I)]
    return {"pairs": pairs, "inputs": inputs, "references": references, "eligibility": eligibility,
        "model": model, "source_config": source_config, "source_hashes": source_hashes,
        "overlap": overlap, "identity_disclosure_ids": disclosures, "transcription_audit": audit}


def snapshot_sources(main, source_directory, initial):
    hashes = {}
    for directory in (main, source_directory):
        for path in sorted(directory.rglob("*")):
            if path.is_file():
                hashes[str(path.relative_to(ROOT))] = runtime.digest(path)
    for path in [initial, rubric.TEMPLATE, ROOT / "llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt",
                 *ROOT.glob("results/runs/gpt-oss-120b/full/prompt2/*.xlsm"),
                 *ROOT.glob("results/runs/qwen3.5-122b/full/*.xlsm"),
                 *ROOT.glob("results/runs/qwen3.5-9b/full/prompt2/*.xlsm")]:
        hashes[str(path.relative_to(ROOT))] = runtime.digest(path)
    # Include original raw full runs and dataset files already protected by the
    # issued main distribution, checking their ACTUAL current bytes first.
    for relative in runtime.read_json(main / "private/source_preservation.json"):
        hashes[relative] = runtime.digest(ROOT / relative)
    return hashes


def build(output, configuration=CONFIG):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Choose a new smoke distribution; issued material is immutable")
    config = runtime.read_json(configuration)
    if config["smoke_distribution_version"] != VERSION or config["batch_size"] != 3:
        raise ValueError("Expected smoke version 1.0 with intentional batch size 3")
    if (len(config["intended_judges"]) != 2 or {j["judge_slot"] for j in config["intended_judges"]} != {"judge_a", "judge_b"}
            or len({j["model"] for j in config["intended_judges"]}) != 2
            or any(j["reasoning_effort"] != "High" or j["execution_environment"] != "Codex"
                   or j["external_llm_access_permitted"] or j["external_web_access_permitted"] for j in config["intended_judges"])):
        raise ValueError("Expected two distinct intended Codex judges, High effort, external LLM/web access prohibited")
    main, main_manifest = experiment_data(ROOT / config["source_main_distribution"])
    if main_manifest["infrastructure_version"] != "1.1" or main_manifest["eligibility_policy_version"] != POLICY_VERSION:
        raise ValueError("Expected finalized main infrastructure and eligibility policy")
    if output.is_relative_to(main):
        raise ValueError("Do not write smoke material inside the main distribution")
    initial = locate_initial_prompt(ROOT / "results/reviews")
    chosen = select_historical(config, main, main_manifest)
    hashes = snapshot_sources(main, ROOT / config["source_run"], initial)
    template = main / "judge_review_packages/judge_a/candidate_01"
    # Check all main package provenance without executing a judge or changing it.
    for p in main_manifest["packages"]:
        trusted_package(main, p["package_id"])
    private = output / "private"; private.mkdir(parents=True, exist_ok=False)
    runtime.write_json(private / "source_preservation.json", hashes)
    runtime.write_json(private / "configuration.json", config)
    runtime.write_jsonl(private / "response_eligibility.jsonl", chosen["eligibility"])
    runtime.write_jsonl(private / "reference_information.jsonl", chosen["references"])
    shutil.copyfile(main / "private/human_validation_sampling.json", private / "human_validation_sampling.json")
    order = [row["task_id"] for row in chosen["inputs"]]
    selection = {"procedure_version": config["selection_procedure_version"],
        "procedure": "Use the existing historical development Run 2; require its recorded run ID, exactly one task per category, original task/reference correspondence and current response eligibility. Retain all seven in canonical task-type order. No rating, agreement, correctness value or anticipated difficulty determines selection.",
        "source_directory": config["source_run"], "source_run_id": chosen["source_config"]["run_id"],
        "source_model": chosen["model"], "source_sha256": chosen["source_hashes"],
        "task_order": order, "task_types": [r["task_type"] for r in chosen["inputs"]],
        "eligibility": chosen["eligibility"], "overlap": chosen["overlap"],
        "identity_disclosure_ids": chosen["identity_disclosure_ids"], "transcription_verification": chosen["transcription_audit"]}
    runtime.write_json(private / "task_selection.json", selection)
    a = output / "judge_a/smoke_test"; a.mkdir(parents=True)
    for directory in ("references", "review_inputs", "review_outputs"):
        (a / directory).mkdir()
    for name in SCIENCE_FILES:
        shutil.copyfile(template / name, a / name)
    shutil.copytree(template / "tools", a / "tools", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copyfile(initial, a / "initial_prompt.txt")
    (a / "review_instructions.md").write_text(operational_instructions((template / "review_instructions.md").read_text(encoding="utf-8")), encoding="utf-8")
    (a / "README.md").write_text("# Technical smoke-test package\n\nRead initial_prompt.txt, judge_prompt.txt, methodology.md, review_instructions.md, rubric.v2.0.json, output_schema.json and package_manifest.json. This package contains seven assigned responses in a fixed order, batch size 3. Process only one batch (3, then 3, then 1) per researcher request and pause after persistence. The initial prompt is unchanged; operational session control requires this pause. Do not access anything outside this package or use the web, external LLMs or evaluation systems. Actual access restrictions and model settings are configured privately by the researcher. No scientific reviews are prefilled. Scientific disagreement, negative ratings and unresolved criteria are not technical failures.\n", encoding="utf-8")
    runtime.write_jsonl(a / "review_inputs/smoke_test.jsonl", chosen["inputs"])
    runtime.write_jsonl(a / "references/reference_information.jsonl", chosen["references"])
    software = author_inputs([{"input": str(a / "review_inputs/smoke_test.jsonl"),
        "output": str(a / "review_inputs/smoke_test.xlsx"), "preview": str(private / "input_preview.png")}])
    xlsx_check = check_xlsx(a / "review_inputs/smoke_test.xlsx", chosen["inputs"], [chosen["model"]])
    b = output / "judge_b/smoke_test"; b.parent.mkdir()
    shutil.copytree(a, b)
    packages = []
    for slot, path in (("judge_a", a), ("judge_b", b)):
        inventory = {str(f.relative_to(path)): runtime.digest(f) for f in sorted(path.rglob("*")) if f.is_file()}
        pm = {"package_schema_version": "1.1", "infrastructure_version": "1.1", "smoke_distribution_version": VERSION,
            "purpose": "technical_smoke_test", "package_id": slot + "_smoke_test", "judge_slot": slot,
            "candidate_alias": "smoke_test", "expected_tasks": 7, "task_order": order,
            "batch_size": 3, "expected_batch_sizes": [3, 3, 1], "candidate_input": "review_inputs/smoke_test.jsonl",
            "files_sha256": inventory, "package_content_sha256": runtime.value_hash(inventory),
            "review_schema_version": runtime.SCHEMA_VERSION, "rubric_version": "2.0", "reference_schema_version": "1.0",
            "prompt_sha256": runtime.digest(path / "judge_prompt.txt"), "initial_prompt_sha256": runtime.digest(initial)}
        runtime.write_json(path / "package_manifest.json", pm)
        runtime.package_data(path)
        packages.append({"path": str(path.relative_to(output)), "package_id": pm["package_id"],
            "manifest_sha256": runtime.digest(path / "package_manifest.json"), "content_sha256": pm["package_content_sha256"]})
    actual_configs = []
    for intended in config["intended_judges"]:
        actual = {"judge_slot": intended["judge_slot"], "package_id": intended["judge_slot"] + "_smoke_test",
            "model": None, "model_version": None, "reasoning_configuration": None, "codex_environment": None,
            "permitted_tools": None, "external_web_access_disabled": None, "filesystem_isolation_verified": None,
            "review_session_id": None, "started_at": None, "completed_at": None,
            "actual_model_configuration_verified": False, "intended_configuration": intended}
        actual_configs.append(actual)
        runtime.write_json(private / (intended["judge_slot"] + ".execution_metadata.template.json"), actual)
    manifest = {"experiment_schema_version": "1.1", "infrastructure_version": "1.1", "smoke_distribution_version": VERSION,
        "purpose": "technical_smoke_test", "contributes_to_main_scientific_metrics": False,
        "source_main_distribution": str(main.relative_to(ROOT)), "source_main_distribution_version": main_manifest["infrastructure_version"],
        "source_main_manifest_sha256": runtime.digest(main / "private/experiment_manifest.json"),
        "candidates": {"smoke_test": {"model": chosen["model"], "experiment_id": chosen["source_config"]["run_id"],
            "source_runs": [config["source_run"]], "source_sha256": chosen["source_hashes"], "master_workbook": None,
            "eligible_task_ids": order, "excluded_task_ids": [], "attempted_tasks": 7,
            "stored_answer_correctness": {r["task_id"]: r["answer_correct"] for t, r in chosen["pairs"]}}},
        "dataset": {**deepcopy(main_manifest["dataset"]), "task_ids": order, "source_full_dataset_task_count": 140},
        "packages": packages, "batch_size": 3, "task_order": order, "expected_batch_sizes": [3, 3, 1],
        "main_batch_size_unchanged": main_manifest["batch_size"], "expected_reviews": 14, "eligibility_policy_version": POLICY_VERSION,
        "eligibility_manifest_sha256": runtime.digest(private / "response_eligibility.jsonl"),
        "sampling_manifest_sha256": runtime.digest(private / "human_validation_sampling.json"),
        "authoritative_template_sha256": main_manifest["authoritative_template_sha256"],
        "aggregation": deepcopy(main_manifest["aggregation"]), "implementation_sha256": deepcopy(main_manifest["implementation_sha256"]),
        "judges": actual_configs, "intended_judge_configurations": config["intended_judges"],
        "scientific_prompt_sha256": runtime.digest(a / "judge_prompt.txt"), "initial_prompt_sha256": runtime.digest(initial),
        "initial_prompt_source": str(initial.relative_to(ROOT)), "rubric_sha256": runtime.digest(a / "rubric.v2.0.json"),
        "reference_sha256": runtime.digest(a / "references/reference_information.jsonl"),
        "output_schema_sha256": runtime.digest(a / "output_schema.json"),
        "operational_instructions_sha256": runtime.digest(a / "review_instructions.md"),
        "source_operational_instructions_sha256": runtime.digest(template / "review_instructions.md"),
        "packaging_implementation_sha256": runtime.digest(Path(__file__)), "software": software,
        "readiness": {"automated_package_integrity_checks_required": True, "actual_codex_sessions_run": False,
            "actual_model_availability_or_settings_verified": False, "main_evaluation_ready": False},
        "prompt_compatibility": {"scientific_or_initial_prompt_modified": False,
            "initial_prompt_compatible": True, "operational_changes": ["Explicit one-batch stop gate", "Manifest batch size 3 rather than main default 10", "Replace generic unselected-model sentence with private researcher assignment", "Explicit network/web prohibition"],
            "scientific_changes": [], "limitation": "The initial prompt alone says process assigned tasks; the referenced operational instructions explicitly require pausing after one batch. Submit the researcher batch-control message with the unchanged initial prompt."}}
    runtime.write_json(private / "experiment_manifest.json", manifest)
    runtime.write_json(private / "smoke_test_manifest.json", {
        "smoke_distribution_version": VERSION, "purpose": "technical_smoke_test", "experiment_manifest": "experiment_manifest.json",
        "experiment_manifest_sha256": runtime.digest(private / "experiment_manifest.json"),
        "task_selection": "task_selection.json", "task_selection_sha256": runtime.digest(private / "task_selection.json"),
        "scientific_prompt_sha256": manifest["scientific_prompt_sha256"], "initial_prompt_sha256": manifest["initial_prompt_sha256"],
        "intended_judge_configurations": config["intended_judges"], "actual_execution_metadata": "Separate per-judge templates; unknown/unverified until configured manually",
        "packages": packages, "overlap": chosen["overlap"], "contributes_to_main_scientific_metrics": False})
    # Compatible with the existing trusted importer without changing any frozen
    # code or main-distribution metadata. No smoke-specific review engine exists.
    experiment_data(output)
    for p in packages:
        trusted_package(output, p["package_id"])
    preservation = [name for name, sha in hashes.items() if runtime.digest(ROOT / name) != sha]
    if preservation:
        raise ValueError("Protected source changed during packaging: " + repr(preservation))
    check = {"packages": packages, "assigned_tasks_per_package": 7, "expected_batch_sizes": [3, 3, 1],
        "scientific_files_identical_to_main": all(runtime.digest(a / f) == runtime.digest(template / f) for f in SCIENCE_FILES),
        "tools_identical_to_main": all(runtime.digest(a / "tools" / f.relative_to(template / "tools")) == runtime.digest(f)
            for f in (template / "tools").rglob("*") if f.is_file() and "__pycache__" not in f.parts),
        "judge_material_identical": runtime.read_json(a / "package_manifest.json")["files_sha256"] == runtime.read_json(b / "package_manifest.json")["files_sha256"],
        "xlsx": xlsx_check, "protected_files_checked": len(hashes), "changed_protected_files": preservation,
        "actual_scientific_reviews_performed": 0, "actual_codex_smoke_test_passed": False}
    runtime.write_json(private / "distribution_check.json", check)
    rows = ["| Order | Task type | Original full task ID | Batch |", "| ---: | --- | --- | ---: |"]
    for i, row in enumerate(chosen["inputs"], 1):
        rows.append(f"| {i} | {row['task_type']} | `{row['task_id']}` | {(i - 1) // 3 + 1} |")
    guide = (ROOT / "docs/templates/judge_smoke_execution_guide.md").read_text(encoding="utf-8")
    guide = guide.replace("{{ROOT_SHELL}}", shlex.quote(str(ROOT))).replace("{{EXPERIMENT_SHELL}}", shlex.quote(str(output))).replace("{{TASK_ORDER_TABLE}}", "\n".join(rows))
    (private / "execution_guide.md").write_text(guide, encoding="utf-8")
    shutil.copyfile(ROOT / "docs/templates/judge_smoke_acceptance_checklist.md", private / "acceptance_checklist.md")
    report = (ROOT / "docs/templates/judge_smoke_implementation_report.md").read_text(encoding="utf-8")
    package_table = ["| Slot | Exact package path | Content SHA-256 |", "| --- | --- | --- |"]
    package_table.extend(f"| {p['package_id']} | `{output / p['path']}` | `{p['content_sha256']}` |" for p in packages)
    hash_rows = "\n".join(f"| {label} | `{sha}` |" for label, sha in (
        ("Initial prompt", manifest["initial_prompt_sha256"]), ("Scientific prompt", manifest["scientific_prompt_sha256"]),
        ("Rubric", manifest["rubric_sha256"]), ("Reference subset", manifest["reference_sha256"]),
        ("Output schema", manifest["output_schema_sha256"]), ("Smoke operational instructions", manifest["operational_instructions_sha256"])))
    replacements = {"PACKAGE_TABLE": "\n".join(package_table), "TASK_ORDER_TABLE": "\n".join(rows),
        "SOURCE_MODEL": chosen["model"], "SOURCE_RUN": config["source_run"], "SOURCE_RUN_ID": config["expected_source_run_id"],
        "HASH_ROWS": hash_rows, "PROTECTED_COUNT": str(len(hashes)), "DISCLOSURE_COUNT": str(len(chosen["identity_disclosure_ids"]))}
    for key, value in replacements.items():
        report = report.replace("{{" + key + "}}", value)
    (private / "implementation_report.md").write_text(report, encoding="utf-8")
    frozen = {str(f.relative_to(output)): runtime.digest(f) for f in sorted(private.iterdir()) if f.is_file() and f.suffix != ".png"}
    runtime.write_json(private / "freeze.json", {"freeze_schema_version": "1.0", "files_sha256": frozen})
    (output / "README.md").write_text("# Technical smoke-test distribution\n\nResearcher material only. Deliver exactly one individual directory per fresh isolated chat: [Judge A](judge_a/smoke_test/README.md) or [Judge B](judge_b/smoke_test/README.md). Never deliver this parent or private/. Seven identical historical eligible responses; batches 3, 3, 1. See private/execution_guide.md, private/acceptance_checklist.md and private/implementation_report.md. No actual scientific review or inference has been performed. Main evaluation packages remain unchanged.\n", encoding="utf-8")
    return check


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--configuration", type=Path, default=CONFIG)
    args = parser.parse_args(argv)
    result = build(args.output, args.configuration)
    print(runtime.canonical({"packages": len(result["packages"]), "responses_per_package": 7,
        "expected_batch_sizes": [3, 3, 1], "actual_codex_smoke_test_passed": False}))


if __name__ == "__main__":
    main()

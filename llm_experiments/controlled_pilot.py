"""One diagnostic plus exactly seven matched Thinking-on samples; no retries."""
from .paths import run_directory
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from dataset_pipeline.rubrics import new_assessment, validate_assessment
from .backends import LMStudioBackend, create_backend
from .http_client import BackendError
from .paths import resolve_dataset, resolve_recorded_file
from .run import prompt_file
from .run import (ROOT, PROMPT_FILE, prepare, execute, read_json, write_json, digest,
                  configuration_digest, now)

BASELINE = run_directory("20261015T091903Z-b6a13494")
RUN_ID = "qwen3_8b_run3_thinking"


def file_hashes(paths):
    return {str(path.resolve()): digest(path) for path in paths if path.is_file()}


def baseline_data(directory):
    config = read_json(directory / "config.json")
    if configuration_digest(config) != config["request_configuration_sha256"]:
        raise ValueError("Baseline configuration hash mismatch.")
    if digest(directory / "selected_tasks.json") != config["selected_tasks_sha256"]:
        raise ValueError("Baseline task snapshot hash mismatch.")
    if digest(directory / "response_schemas.json") != config["response_schemas_sha256"]:
        raise ValueError("Baseline response schemas hash mismatch.")
    if config["prompt"]["sha256"] != digest(prompt_file(config["prompt"]["version"])) or config["prompt"]["content"] != prompt_file(config["prompt"]["version"]).read_text():
        raise ValueError("Current scientific prompt differs from baseline.")
    rows = read_json(directory / "selected_tasks.json")["tasks"]
    responses = [json.loads(line) for line in (directory / "responses.jsonl").read_text().splitlines()]
    ids = [r["id"] for r in rows]
    if len(ids) != 7 or len(set(ids)) != 7 or len({r["task_type"] for r in rows}) != 7:
        raise ValueError("Baseline must contain seven unique tasks, one per type.")
    if [r["task_id"] for r in responses] != ids:
        raise ValueError("Baseline responses do not match the seven ordered tasks.")
    p = config["parameters"]
    required = {"backend", "lmstudio_api", "model", "temperature", "seed", "max_tokens", "context_size", "timeout", "thinking", "endpoint", "structured_output", "require_verified_thinking"}
    if required - p.keys():
        raise ValueError(f"Baseline request parameters missing: {sorted(required - p.keys())}")
    if p["backend"] != "lmstudio" or p["lmstudio_api"] != "native" or p["thinking"] != "false":
        raise ValueError("Expected a native LM Studio Thinking-disabled baseline.")
    effective = config["effective_configuration"]
    expected = {"temperature": p["temperature"], "max_output_tokens": p["max_tokens"], "context_length": p["context_size"]}
    if effective["submitted_options"] != expected or effective["thinking"]["value"] != "off":
        raise ValueError("Cannot reconstruct baseline submitted generation settings.")
    if any(r.get("effective_thinking") is not False or (r.get("usage") or {}).get("reasoning_tokens") != 0 for r in responses):
        raise ValueError("Baseline does not demonstrate Thinking disabled for every response.")
    return config, rows, responses


def identity_comparison(old, new):
    """Compare all available identity evidence; never fabricate a weights digest."""
    keys = ("model", "digest", "revision", "quantization", "file_metadata", "backend_version")
    differences = [key for key in keys if old.get(key) != new.get(key)]
    for key in ("app_version", "model_catalog"):
        a = old.get("backend_specific", {}).get("local_installation", {}).get(key)
        b = new.get("backend_specific", {}).get("local_installation", {}).get(key)
        if a != b:
            differences.append("local_installation." + key)
    if differences:
        raise ValueError(f"Model/server provenance differs from Run 2: {differences}")
    instances = new.get("backend_specific", {}).get("model", {}).get("loaded_instances") or []
    if not instances:
        raise ValueError("The selected model is not loaded; no model load is performed automatically.")
    return {"available_identity_evidence_matches": True, "model": new["model"],
            "quantization": new.get("quantization"), "file_metadata": new.get("file_metadata"),
            "immutable_weights_identity_verified": bool(old.get("digest") and old.get("digest") == new.get("digest")),
            "limitation": "Run 2 did not store a weight-file digest/revision; matching identifier, variant, format, size, quantization and catalog/app provenance cannot prove byte-identical historical weights."}


def prepare_controlled(baseline=BASELINE, dataset=ROOT / "datasets/pilot_v3",
                       runs_dir=ROOT / "results/archives/runs", run_id=RUN_ID, max_tokens=4096):
    baseline, dataset = Path(baseline), Path(dataset)
    old, rows, responses = baseline_data(baseline)
    full = {r["id"]: r for r in map(json.loads, (dataset / "dataset.jsonl").read_text().splitlines())}
    old_dataset = resolve_dataset(old["dataset"])
    original = {r["id"]: r for r in map(json.loads, (old_dataset / "dataset.jsonl").read_text().splitlines())}
    for row in rows:
        for field in ("input", "question", "task_type"):
            if full[row["id"]][field] != row[field] or original[row["id"]][field] != row[field]:
                raise ValueError(f"Controlled task differs from Run 2: {row['id']} {field}")
        if original[row["id"]]["gold_answer"] != full[row["id"]]["gold_answer"] or full[row["id"]]["rubric"]["version"] != "1.1":
            raise ValueError("Reference answer changed or dataset does not use Rubric v1.1.")
    historical = [p for parent in (ROOT / "results/runs", ROOT / "results/archives/runs", ROOT / "datasets") for p in parent.rglob("*") if p.is_file()]
    historical += [ROOT / "dataset_pipeline/rubrics.v1.json", ROOT / "dataset_pipeline/rubrics.v1.1.json", PROMPT_FILE]
    workbook = ROOT / "docs/Qwen3_Run2_Rubric_v1_1_Review.xlsx"
    if workbook.is_file():
        historical.append(workbook)
    hashes = file_hashes(historical)
    params = {**old["parameters"], "thinking": "true", "max_tokens": max_tokens}
    directory = prepare(dataset, runs_dir, run_id, "ids", read_json(baseline / "selected_tasks.json")["selection"]["seed"],
                        [r["id"] for r in rows], params, prompt_version=old["prompt"]["version"])
    config = read_json(directory / "config.json")
    if read_json(directory / "response_schemas.json") != read_json(baseline / "response_schemas.json"):
        raise ValueError("Response schema differs from Run 2.")
    if config["prompt"] != old["prompt"]:
        raise ValueError("Scientific prompt metadata differs from Run 2.")
    changes = {k: {"run2": old["parameters"].get(k), "run3": value} for k, value in config["parameters"].items() if value != old["parameters"].get(k)}
    if set(changes) - {"thinking", "max_tokens"}:
        raise ValueError(f"Unexpected parameter differences: {changes}")
    plan = {"created_at": now(), "baseline": str(baseline.resolve()), "task_ids": [r["id"] for r in rows],
            "parameter_changes": changes, "budget_rationale": "The earlier 1024-token pilot exhausted its budget in reasoning on six tasks. A fixed 4096-token combined budget reserves more space for reasoning plus final JSON while retaining Run 2's context and timeout. Truncated samples will not be retried.",
            "sampling": {"temperature": params["temperature"], "seed_requested": params["seed"], "seed_sent": False,
                         "top_p": "omitted in both runs; effective server default unavailable",
                         "top_k": "omitted in both runs; effective server default unavailable",
                         "repeat_penalty": "omitted in both runs; effective server default unavailable"},
            "prompt_changes": [], "rubric_change": {"run2_record": "1.0", "run3": "1.1", "new_assessments_for_both": "1.1"},
            "historical_sha256": hashes,
            "historical_review": {"path": str(workbook), "available": workbook.is_file(),
                "note": "Existing workbook is a preliminary proposal/review, not confirmed labels under the corrected 46-criterion catalog. Preserve it; do not transfer its scores."},
            "reasoning_policy": "Scientific assessment uses only the final JSON explanation, never separate Thinking. No answer repair, trace-based answer extraction, or automatic explanation scoring."}
    write_json(directory / "comparison_plan.json", plan)
    return directory


class GuardedBackend(LMStudioBackend):
    def __init__(self, backend, baseline_metadata):
        super().__init__(backend.client)
        self.baseline_metadata = baseline_metadata

    def metadata(self, model):
        info = super().metadata(model)
        identity_comparison(self.baseline_metadata, info)
        return info


def comparison_baseline(plan):
    recorded = str(Path(plan["baseline"]) / "config.json")
    expected = plan["historical_sha256"].get(recorded)
    if expected is None:
        raise ValueError("Baseline configuration hash missing from historical inventory.")
    return resolve_recorded_file(recorded, expected).parent


def changed_historical_files(inventory):
    changed = []
    for recorded, expected in inventory.items():
        try:
            resolve_recorded_file(recorded, expected)
        except ValueError:
            changed.append(recorded)
    return changed


def write_comparison(directory):
    directory = Path(directory)
    plan, config = read_json(directory / "comparison_plan.json"), read_json(directory / "config.json")
    baseline = comparison_baseline(plan)
    old, selected, before = baseline_data(baseline)
    after = [json.loads(line) for line in (directory / "responses.jsonl").read_text().splitlines()]
    by_id = {r["task_id"]: r for r in after}
    dataset = resolve_dataset(config["dataset"])
    full = {r["id"]: r for r in map(json.loads, (dataset / "dataset.jsonl").read_text().splitlines())}
    comparison, templates2, templates3 = [], [], []
    for row, run2 in zip(selected, before):
        run3 = by_id.get(row["id"])
        for result, destination in ((run2, templates2), (run3, templates3)):
            annotation = new_assessment(full[row["id"]])
            annotation["explanation"] = result.get("explanation") if result and isinstance(result.get("explanation"), str) else None
            annotation["source_run"] = str(baseline if destination is templates2 else directory.resolve())
            annotation["source_response_status"] = result.get("status") if result else "pending"
            annotation["candidate_requires_inspection"] = result is None or result.get("status") != "completed"
            validate_assessment(annotation, full[row["id"]])
            destination.append(annotation)
        comparison.append({"task_id": row["id"], "task_type": row["task_type"],
            "run2": {k: run2.get(k) for k in ("model", "answer_correct", "explanation", "rubric_version", "status", "response_seconds", "effective_thinking", "usage")},
            "run3": {k: run3.get(k) for k in ("model", "answer_correct", "explanation", "rubric_version", "status", "response_seconds", "effective_thinking", "thinking_verification", "usage")} if run3 else None,
            "run2_historical_assessment": plan["historical_review"], "fresh_assessment_rubric": "1.1", "explanation_quality_comparison": "pending_manual_annotation"})
    for name, templates in (("run2_assessments.v1.1.jsonl", templates2), ("run3_assessments.v1.1.jsonl", templates3)):
        (directory / name).write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in templates), encoding="utf-8")
    changed = changed_historical_files(plan["historical_sha256"])
    report = {"created_at": now(), "plan": plan, "comparison": comparison,
              "run2_correct": sum(r["answer_correct"] is True for r in before),
              "run3_correct": sum(r["answer_correct"] is True for r in after),
              "run3_recorded": len(after), "historical_files_changed": changed,
              "explanation_assessment": "pending_manual_annotation", "final_answer_evaluator": "benchmark.evaluate.evaluate"}
    write_json(directory / "comparison.json", report)
    lines = ["# Run 3: Qwen3-8B Thinking comparison", "", "Same seven tasks and scientific prompts as Run 2. Explanation quality remains pending manual v1.1 annotation.", "",
             "| Task ID | Run 2 answer | Run 3 answer | Run 3 status | Thinking confirmed |", "| --- | --- | --- | --- | --- |"]
    for row in comparison:
        new = row["run3"] or {}
        label = lambda value: "Correct" if value is True else "Incorrect" if value is False else "Not evaluable / pending"
        lines.append(f"| {row['task_id']} | {label(row['run2']['answer_correct'])} | {label(new.get('answer_correct'))} | {new.get('status', 'pending')} | {new.get('effective_thinking') is True} |")
    lines += ["", "## Configuration and limitations", "", "- Native `/api/v1/chat`, explicit `reasoning: on`; no prompt changes.",
              "- Output budget 1024 → 4096 combined tokens. This additional change limits attribution to Thinking alone.",
              "- Temperature 0, context 8192, timeout 120 s retained. Seed 42 remains requested but unsupported/unsent by the native API.",
              "- Top-p, top-k and repetition penalties remain omitted; their historical effective defaults were not captured.",
              "- Same available model/variant/quantization/catalog/app metadata required. Run 2 lacks a weights digest, so byte-identical historical weights cannot be proven.",
              "- Original Run 2 records are rubric v1.0. The preliminary review workbook is not the corrected catalog; no old labels or scores are transferred.",
              "- Both sets of fresh v1.1 templates are unscored. Separate reasoning is never used as explanation evidence.",
              "- Native finish reason is unavailable unless returned. Reported token-budget exhaustion is conservatively flagged as truncation, not scientific failure.",
              f"- Historical artifact changes: {changed or 'none'}.", "",
              "Full explanations, timing, usage, diagnostic evidence and deviations are in `comparison.json`, `thinking_diagnostic.json`, and `responses.jsonl`."]
    (directory / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def conduct(directory):
    directory = Path(directory)
    plan, config = read_json(directory / "comparison_plan.json"), read_json(directory / "config.json")
    old, _, _ = baseline_data(comparison_baseline(plan))
    backend = GuardedBackend(create_backend(config["parameters"]), old["model_metadata"])
    diagnostic_path = directory / "thinking_diagnostic.json"
    # Do not resample diagnostics or experiment outcomes on repeated execution.
    if diagnostic_path.exists():
        raise ValueError("Diagnostic already exists. Inspect stored results; do not silently repeat the diagnostic or pilot.")
    try:
        metadata = backend.metadata(config["parameters"]["model"])
        effective = backend.configuration(config["parameters"], metadata)
        messages = [{"role": "system", "content": config["prompt"]["content"]},
                    {"role": "user", "content": 'Compute 17 multiplied by 19. Return a JSON object with answer {"product": integer} and explanation containing a concise justification.'}]
        reply = backend.generate_native(messages, config["parameters"], effective)
        confirmed = bool(isinstance(reply.reasoning_content, str) and reply.reasoning_content.strip() and reply.diagnostics.get("effective_thinking") is True)
        write_json(diagnostic_path, {"timestamp": now(), "purpose": "Non-benchmark diagnostic; not an eighth task sample", "messages": messages,
                   "parameters": config["parameters"], "effective_configuration": effective,
                   "model_identity_comparison": identity_comparison(old["model_metadata"], metadata),
                   "thinking_confirmed_from_raw_trace": confirmed, "response": asdict(reply)})
        if not confirmed:
            raise ValueError("Diagnostic contains no unambiguous raw Thinking evidence; seven-question pilot not started.")
        print(f"Diagnostic confirmed Thinking: {reply.usage.get('reasoning_tokens')} reasoning tokens.", flush=True)
        execute(directory, backend)
    except (BackendError, ValueError, OSError) as error:
        write_json(directory / "execution_issue.json", {"timestamp": now(), "message": str(error), "raw_api_body": getattr(error, "raw_body", None),
                   "instruction": "No unavailable results are fabricated. Inspect stored artifacts before attempting any new generation."})
        raise
    finally:
        report = write_comparison(directory)
        print(f"Run 3: {report['run3_correct']}/{report['run3_recorded']} correct recorded answers; Run 2: {report['run2_correct']}/7.", flush=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--dataset", type=Path, default=ROOT / "datasets/pilot_v3")
    parser.add_argument("--runs-dir", type=Path, default=ROOT / "results/archives/runs")
    parser.add_argument("--run-id", default=RUN_ID)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--execute-prepared", type=Path)
    args = parser.parse_args(argv)
    try:
        directory = args.execute_prepared or prepare_controlled(args.baseline, args.dataset, args.runs_dir, args.run_id)
        print(f"Run directory: {directory}", flush=True)
        if args.prepare_only:
            write_comparison(directory)
            return 0
        report = conduct(directory)
        return 0 if report["run3_recorded"] == 7 and not report["historical_files_changed"] else 2
    except (ValueError, BackendError, OSError) as error:
        print(f"Controlled pilot stopped: {error}", flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

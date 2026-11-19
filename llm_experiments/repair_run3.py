"""Bounded, audited in-place Run 3 repair; only output-exhausted samples repeat."""
from .paths import run_directory
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil

from dataset_pipeline.rubrics import new_assessment, validate_assessment
from .backends import create_backend
from .controlled_pilot import identity_comparison, changed_historical_files
from .paths import resolve_dataset
from .http_client import BackendError
from .run import (ROOT, _collect, digest, now, read_json, run_lock, summarize,
                  write_json)

DEFAULT_RUN = run_directory("qwen3_8b_run3_thinking")
BUDGETS = ((8192, 12288, 240), (12288, 16384, 360))


def records(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def inspect_response(record, maximum):
    usage = record.get("usage") or {}
    output, reasoning = usage.get("output_tokens"), usage.get("reasoning_tokens")
    finish = (record.get("backend_diagnostics") or {}).get("finish_reason")
    explicit_limit = finish in ("length", "max_tokens", "max_output_tokens")
    inferred_limit = (finish is None and type(output) is int and
                      (output >= maximum or (output == maximum - 1 and
                       not (record.get("raw_response") or "").strip() and
                       isinstance(reasoning, (int, float)) and reasoning > 0)))
    if explicit_limit or inferred_limit:
        category = "truncated"
    elif record.get("status") == "request_failed":
        category = "other_failure"
    elif record.get("status") == "completed" and record.get("response_schema_valid"):
        category = "completed"
    elif record.get("status") in ("ambiguous_reasoning_output", "thinking_unverified"):
        category = "uncertain"
    else:
        category = "other_failure" if record.get("request_completed") else "uncertain"
    return {"classification": category, "maximum_output_tokens": maximum,
            "output_tokens": output, "reasoning_tokens": reasoning, "finish_reason": finish,
            "finish_reason_available": finish is not None,
            "thinking_enabled": record.get("effective_thinking") is True,
            "thinking_completed": True if category == "completed" and record.get("effective_thinking") is True else None,
            "complete_final_answer_and_explanation": bool(record.get("response_schema_valid")),
            "parsed": bool(record.get("response_schema_valid")),
            "basis": "reported_output_limit" if explicit_limit else "conservative_native_token_boundary" if inferred_limit else record.get("status")}


def atomic_bytes(path, content):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("wb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def line_map(path):
    return {json.loads(line)["task_id"]: line for line in Path(path).read_bytes().splitlines(keepends=True)}


def prepare_repair(directory=DEFAULT_RUN):
    directory = Path(directory)
    with run_lock(directory):
        if (directory / "repair_manifest.json").exists():
            raise ValueError("Repair already prepared; inspect its manifest and use --execute-prepared.")
        config = read_json(directory / "config.json")
        resolve_dataset(config["dataset"])
        selected = read_json(directory / "selected_tasks.json")["tasks"]
        original = records(directory / "responses.jsonl")
        if len(original) != 7 or [r["task_id"] for r in original] != [r["id"] for r in selected]:
            raise ValueError("Run 3 must have exactly the seven original ordered responses.")
        if config["parameters"].get("thinking") != "true" or config["parameters"].get("lmstudio_api") != "native":
            raise ValueError("Repair requires the existing native Thinking-enabled run.")
        inspections = {r["task_id"]: inspect_response(r, config["parameters"]["max_tokens"]) for r in original}
        eligible = [r["task_id"] for r in original if inspections[r["task_id"]]["classification"] == "truncated"]
        if not eligible:
            raise ValueError("No output-exhausted tasks qualify for retry.")
        # Snapshot every existing Run 3 artifact before any active result changes.
        backup = directory / "retry_backup" / "before_budget_repair"
        backup.mkdir(parents=True, exist_ok=False)
        hashes = {}
        for source in list(directory.rglob("*")):
            if not source.is_file() or "retry_backup" in source.relative_to(directory).parts or source.name == "run.lock":
                continue
            relative = source.relative_to(directory)
            target = backup / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            hashes[str(relative)] = digest(source)
        protected = {str(p.resolve()): digest(p) for parent in (ROOT / "datasets", ROOT / "results/runs", ROOT / "results/archives/runs")
                     for p in parent.rglob("*") if p.is_file() and directory.resolve() not in p.resolve().parents}
        manifest = {"repair_version": "1.0", "experiment": "Run 3", "created_at": now(), "status": "prepared",
                    "backup": str(backup.relative_to(directory)), "backup_sha256": hashes,
                    "protected_historical_sha256": protected, "original_inspection": inspections,
                    "eligible_task_ids": eligible, "attempts": {ident: [] for ident in eligible},
                    "original_parameters": config["parameters"], "budget_schedule": [
                        {"max_tokens": b, "context_size": c, "timeout": t} for b, c, t in BUDGETS],
                    "deviations": {"output_budget": "4096 to 8192; at most one further 12288-token attempt if still truncated.",
                        "context": "8192 to 12288 for 8192-output attempts; 16384 only for a bounded 12288-output attempt. Input plus output must fit; no global GUI setting is edited.",
                        "transport_timeout": "120 to 240 seconds (360 only for the larger attempt), preventing transport cutoff before the larger output budget. This is not a sampling change.",
                        "sampling_and_prompts": "Unchanged, including omitted top_p/top_k/repetition penalties and unsupported/unsent seed."},
                    "revisions": []}
        write_json(directory / "repair_manifest.json", manifest)
        write_json(backup / "backup_manifest.json", {"created_at": now(), "files_sha256": hashes})
        return manifest


def active_results(directory, manifest):
    backup = directory / manifest["backup"]
    original = records(backup / "responses.jsonl")
    active = {r["task_id"]: r for r in original}
    for ident, attempts in manifest["attempts"].items():
        if attempts:
            active[ident] = read_json(directory / attempts[-1]["response_file"])
    return original, active


def publish(directory, manifest):
    """Commit an immutable revision through one atomic pointer, then mirror it."""
    backup = directory / manifest["backup"]
    config = read_json(backup / "config.json")
    selected = read_json(backup / "selected_tasks.json")["tasks"]
    original, active = active_results(directory, manifest)
    ids = [r["id"] for r in selected]
    full = {r["id"]: r for r in records(resolve_dataset(config["dataset"]) / "dataset.jsonl")}
    changed = {ident for ident, attempts in manifest["attempts"].items() if attempts}
    root = directory / "repair_revisions"
    root.mkdir(exist_ok=True)
    revision_id = f"revision_{len(manifest['revisions']) + 1:03d}"
    staging = root / (revision_id + ".staging")
    staging.mkdir(exist_ok=False)
    # Existing completed result lines are byte-for-byte untouched in both views.
    for name in ("responses.jsonl", "responses.reviewed.jsonl"):
        old_lines = line_map(backup / name)
        content = b"".join((json.dumps(active[i], ensure_ascii=False) + "\n").encode() if i in changed else old_lines[i] for i in ids)
        (staging / name).write_bytes(content)
    for name in ("run3_assessments.v1.1.jsonl", "run3_assessments.v1.1.reviewed.jsonl"):
        old_lines = line_map(backup / name)
        content = []
        for ident in ids:
            if ident not in changed:
                content.append(old_lines[ident])
                continue
            annotation = new_assessment(full[ident])
            annotation.update(explanation=active[ident].get("explanation"), source_run=str(directory.resolve()),
                              source_response_status=active[ident]["status"], source_response_file="responses.jsonl",
                              candidate_requires_inspection=active[ident]["status"] != "completed",
                              source_attempt=manifest["attempts"][ident][-1]["attempt"])
            validate_assessment(annotation, full[ident])
            content.append((json.dumps(annotation, ensure_ascii=False) + "\n").encode())
        (staging / name).write_bytes(b"".join(content))
    ordered = [active[i] for i in ids]
    summary = summarize(selected, ordered, "finished" if manifest["status"] == "finished" else "repair_in_progress")
    summary["repair"] = {"tasks_retried": len(changed), "additional_requests": sum(len(a) for a in manifest["attempts"].values()),
                         "completed_retries": sum(active[i]["status"] == "completed" for i in changed),
                         "generation_settings": "Mixed budgets: unchanged completed samples retain 4096; see each retried sample's generation_parameters."}
    for name in ("summary.json", "summary.reviewed.json"):
        write_json(staging / name, summary)
    active_config = deepcopy(config)
    active_config["repair"] = {
        "manifest": "repair_manifest.json", "active_revision": "active_revision.json",
        "parameter_scope": "config.parameters preserve the initial 4096-token condition. Active retry overrides are per response in retry/generation_parameters; completed samples retain their original settings.",
        "per_attempt_metadata": "retry_attempts/ and generation_metadata.jsonl"}
    write_json(staging / "config.json", active_config)
    report = read_json(backup / "comparison.reviewed.json")
    report["original_run3_plan"] = report.pop("plan")
    report["initial_technical_review"] = report.pop("technical_review", None)
    report["repair"] = {k: v for k, v in manifest.items() if k not in ("protected_historical_sha256", "backup_sha256")}
    report["created_at"] = now()
    for row in report["comparison"]:
        r = active[row["task_id"]]
        row["run3"] = {k: r.get(k) for k in ("model", "answer_correct", "explanation", "rubric_version", "status", "response_seconds", "effective_thinking", "thinking_verification", "usage", "retry", "generation_parameters")}
    report.update(run3_correct=sum(r["answer_correct"] is True for r in ordered), run3_recorded=7)
    for name in ("comparison.json", "comparison.reviewed.json"):
        write_json(staging / name, report)
    inspection = manifest["original_inspection"]
    lines = ["# Repaired Run 3: increased output budget", "", "Same experiment and seven original tasks. Only truncated tasks were regenerated. Scientific explanation assessments remain unscored.", "",
             "| Task ID | Original status | Retried? | Old limit | Active limit | Final status | Answer correct? |",
             "| --- | --- | --- | ---: | ---: | --- | --- |"]
    for r in ordered:
        ident = r["task_id"]
        limit = r.get("retry", {}).get("new_max_tokens", config["parameters"]["max_tokens"])
        answer = "Yes" if r["answer_correct"] is True else "No" if r["answer_correct"] is False else "Not evaluable"
        lines.append(f"| {ident} | {inspection[ident]['classification']} | {'Yes' if ident in changed else 'No'} | 4096 | {limit} | {r['status']} | {answer} |")
    lines += ["", f"Run 3: {report['run3_correct']}/7 correct; Run 2: {report['run2_correct']}/7 correct.", "",
              "The 8192-output requests use context 12288 and timeout 240 s; a still-truncated sample may receive only one 12288-output request with context 16384 and timeout 360 s. Sampling, prompts, model and Thinking control are unchanged. Context and timeout changes are explicit technical necessities, not additional sampling interventions.",
              "", "Native finish reason is unavailable unless returned; token-boundary truncation remains a conservative inference. Historical weight-file identity cannot be proven without a Run 2 digest. No explanation labels are assigned.",
              "", "Original results are recoverable under `retry_backup/before_budget_repair/`; every additional request is stored under `retry_attempts/`. `active_revision.json` atomically identifies the complete active artifact set."]
    for name in ("comparison.md", "comparison.reviewed.md", "repair_report.md"):
        (staging / name).write_text("\n".join(lines) + "\n")
    metadata = []
    for r in ordered:
        ident = r["task_id"]
        metadata.append({"task_id": ident, "model": r["model"], "quantization": config["model_metadata"].get("quantization"),
                         "thinking_verification": r.get("thinking_verification"), "attempts": 1 + len(manifest["attempts"].get(ident, [])),
                         "parameters": r.get("generation_parameters") or {"requested": config["parameters"], "submitted": config["effective_configuration"]["submitted_options"]}})
    (staging / "generation_metadata.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in metadata))
    unchanged = all(line_map(staging / "responses.jsonl")[i] == line_map(backup / "responses.jsonl")[i] for i in ids if i not in changed)
    protected_changed = changed_historical_files(manifest["protected_historical_sha256"])
    checks = {"tasks": 7, "ordered_ids_unchanged": ids == [r["task_id"] for r in ordered],
              "completed_samples_byte_identical": unchanged, "protected_historical_files_changed": protected_changed,
              "thinking_confirmed_active_samples": sum(r.get("effective_thinking") is True for r in ordered),
              "retries_only_originally_truncated": all(inspection[i]["classification"] == "truncated" for i in changed),
              "explanation_assessment": "pending_manual_annotation", "repair_source_sha256": digest(Path(__file__))}
    write_json(staging / "quality_checks.json", checks)
    if not unchanged or protected_changed:
        raise ValueError("Preservation check failed; revision not committed.")
    files = {p.name: digest(p) for p in staging.iterdir() if p.is_file()}
    committed = root / revision_id
    staging.rename(committed)
    pointer = {"revision": str(committed.relative_to(directory)), "files_sha256": files, "committed_at": now()}
    write_json(directory / "active_revision.json", pointer)
    for name in files:
        atomic_bytes(directory / name, (committed / name).read_bytes())
    manifest["revisions"].append(pointer)
    write_json(directory / "repair_manifest.json", manifest)
    write_json(directory / "manifest.json", {"experiment": "Run 3", "active_revision": pointer,
               "original_configuration": "config.json (parameters describe initial attempts)",
               "per_attempt_configuration": "repair_manifest.json and retry_attempts/", "tasks": 7})
    return summary


def execute_repair(directory=DEFAULT_RUN, backend=None):
    directory = Path(directory)
    with run_lock(directory):
        manifest = read_json(directory / "repair_manifest.json")
        if manifest["status"] == "finished":
            return read_json(directory / "summary.json")
        marker = directory / "active_retry_request.json"
        if marker.exists():
            # An uncertain dispatched call is never resampled automatically.
            raise ValueError("An interrupted retry marker exists. Inspect its saved request/response before any further generation.")
        backup = directory / manifest["backup"]
        for name, expected in manifest["backup_sha256"].items():
            if digest(backup / name) != expected:
                raise ValueError(f"Backup hash mismatch: {name}")
        config = read_json(backup / "config.json")
        resolve_dataset(config["dataset"])
        for name, expected in config["source_sha256"].items():
            if name.startswith(("reference_solvers/", "benchmark/")) or name.endswith(("schema.py", "bioinformatics_explanation_v1.txt")):
                if digest(ROOT / name) != expected:
                    raise ValueError(f"Scientific prompt, schema or evaluator changed: {name}")
        rows = {r["id"]: r for r in read_json(backup / "selected_tasks.json")["tasks"]}
        for ident in manifest["eligible_task_ids"]:
            attempts = manifest["attempts"][ident]
            if attempts and attempts[-1]["inspection"]["classification"] != "truncated":
                continue
            for index in range(len(attempts), len(BUDGETS)):
                maximum, context, timeout = BUDGETS[index]
                params = {**config["parameters"], "max_tokens": maximum, "context_size": context, "timeout": timeout}
                engine = backend or create_backend(params)
                metadata = engine.metadata(params["model"])
                identity_comparison(config["model_metadata"], metadata)
                supported = metadata.get("backend_specific", {}).get("model", {}).get("max_context_length")
                old_usage = manifest["original_inspection"][ident]
                old_record = next(r for r in records(backup / "responses.jsonl") if r["task_id"] == ident)
                input_tokens = (old_record.get("usage") or {}).get("input_tokens")
                if type(supported) is not int or context > supported or type(input_tokens) is not int or maximum + input_tokens + 256 > context:
                    raise ValueError("Advertised/observed capacity cannot safely accommodate the requested output plus input; no generation sent.")
                effective = engine.configuration(params, metadata)
                if effective["thinking"]["value"] != "on" or not effective["thinking"]["sent"]:
                    raise ValueError("Explicit native Thinking on is not supported; no generation sent.")
                attempt_number = index + 2
                path = directory / "retry_attempts" / ident / f"attempt_{attempt_number}"
                path.mkdir(parents=True, exist_ok=False)
                request = {"model": params["model"], "system_prompt": config["prompt"]["content"], "input": rows[ident]["question"],
                           "stream": False, "store": False, "integrations": [], "reasoning": "on", **effective["submitted_options"]}
                write_json(path / "request.json", request)
                write_json(path / "configuration.json", {"parameters": params, "effective_configuration": effective, "model_metadata": metadata,
                           "original_input_tokens": input_tokens, "advertised_max_context_length": supported,
                           "source_sha256": {p.name: digest(p) for p in Path(__file__).parent.glob("*.py")}})
                write_json(marker, {"task_id": ident, "attempt": attempt_number, "directory": str(path.relative_to(directory)), "started_at": now()})
                print(f"Retry {ident}: attempt {attempt_number}, output={maximum}, context={context}, timeout={timeout}s", flush=True)
                attempt_config = {**config, "parameters": params, "model_metadata": metadata, "effective_configuration": effective}
                record = _collect(attempt_config, rows[ident], engine, effective)
                if record.get("effective_thinking") is not True and record["status"] == "completed":
                    record["status"] = "thinking_unverified"
                record["model_quantization"] = metadata.get("quantization")
                record["generation_parameters"] = {"requested": params, "submitted": effective["submitted_options"],
                                                    "confirmed_effective": effective["confirmed_effective_parameters"]}
                record["retry"] = {"attempt": attempt_number, "attempts_total": attempt_number, "original_max_tokens": config["parameters"]["max_tokens"],
                                   "new_max_tokens": maximum, "reason": old_usage["basis"],
                                   "request_file": str((path / "request.json").relative_to(directory)), "response_file": str((path / "response.json").relative_to(directory))}
                write_json(path / "response.json", record)
                inspection = inspect_response(record, maximum)
                attempts.append({"attempt": attempt_number, "parameters": params, "response_file": record["retry"]["response_file"], "inspection": inspection})
                manifest["status"] = "running"
                write_json(directory / "repair_manifest.json", manifest)
                marker.unlink()
                publish(directory, manifest)
                print(f"  {record['status']}; answer_correct={record['answer_correct']}; reasoning_tokens={(record.get('usage') or {}).get('reasoning_tokens')}", flush=True)
                if inspection["classification"] != "truncated":
                    break
        manifest["status"] = "finished"
        return publish(directory, manifest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--execute-prepared", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not args.execute_prepared:
            plan = prepare_repair(args.run)
            print("Eligible tasks: " + ", ".join(plan["eligible_task_ids"]), flush=True)
        if args.prepare_only:
            return 0
        summary = execute_repair(args.run)
        print(json.dumps(summary["overall"], indent=2), flush=True)
        return 0
    except (ValueError, OSError, BackendError) as error:
        print(f"Repair stopped: {error}. Original data remain in retry_backup/.", flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

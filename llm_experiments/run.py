"""Run or prepare a local LM Studio/Ollama pilot; explanations remain unassessed."""
from .ollama import THINKING_CHOICES
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import sys
import time
import uuid

from benchmark.evaluate import evaluate
from .backends import create_backend, DEFAULT_URLS, ollama_payload
from .http_client import BackendError
from .schema import parse_response, strict_json, response_schema, ANSWER_FIELDS, SCHEMA_VERSION
from .selection import load_dataset, select

ROOT = Path(__file__).resolve().parents[1]
PROMPT_FILE = Path(__file__).with_name("prompts") / "bioinformatics_explanation_v2.txt"
PROMPT_VERSION = "2.0"


def prompt_file(version):
    files={"1.0":"bioinformatics_explanation_v1.txt","2.0":"bioinformatics_explanation_v2.txt"}
    if version not in files:raise ValueError("Unsupported prompt version: "+str(version))
    return Path(__file__).with_name("prompts")/files[version]


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def configuration_digest(config):
    immutable = {key: config[key] for key in ("parameters", "prompt", "response_schema_version", "format_strategy", "dataset",
                                              "selected_tasks_sha256", "response_schemas_sha256", "source_sha256")}
    return hashlib.sha256(json.dumps(immutable, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def append_json(path, value):
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def read_json(path):
    return strict_json(Path(path).read_text(encoding="utf-8"))


@contextmanager
def run_lock(directory):
    with (Path(directory) / "run.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another process is using this run.") from error
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def evaluate_answer(row, answer):
    """Adapter only: existing evaluator is the sole scientific correctness authority."""
    task = {"id": row["id"], "typ": row["task_type"], "eingabe": row["input"]}
    report = evaluate({"version": 1, "aufgaben": [task]}, {"version": 1, "laeufe": [{
        "id": "local-experiment", "modell": "local-model", "antworten": [{"aufgabe_id": row["id"], "antwort": answer}]}]})
    return {"rule": report["bewertungsregel"], "tolerance": report["toleranz_baumdistanzen"],
            "case": report["laeufe"][0]["ergebnisse"][0]}


def request_payload(config, row, thinking):
    """Legacy Ollama payload helper; new inference uses backend adapters."""
    return ollama_payload([{"role": "system", "content": config["prompt"]["content"]},
                           {"role": "user", "content": row["question"]}], config["parameters"], thinking, row["task_type"])


def summarize(rows, results, execution_status):
    by_id = {r["task_id"]: r for r in results}
    def stats(subset):
        selected = len(subset)
        completed = [by_id[r["id"]] for r in subset if r["id"] in by_id]
        evaluable = [r for r in completed if r["answer_correct"] is not None]
        correct = sum(r["answer_correct"] is True for r in evaluable)
        response_times = [r["response_seconds"] for r in completed if r["request_completed"] and r["response_seconds"] is not None]
        return {"selected": selected, "recorded": len(completed), "pending": selected - len(completed),
                "completed_model_requests": sum(r["request_completed"] for r in completed),
                "failed_requests": sum(r["status"] == "request_failed" for r in completed),
                "truncated_generations": sum(r["status"] == "output_truncated" for r in completed),
                "valid_json_responses": sum(r["json_valid"] for r in completed),
                "valid_outer_formats": sum(r["format_valid"] for r in completed),
                "schema_valid_answers": sum(r["answer_schema_valid"] for r in completed),
                "schema_valid_responses": sum(r["response_schema_valid"] for r in completed),
                "evaluable_answers": len(evaluable), "correct_final_answers": correct,
                "accuracy_among_evaluable": correct / len(evaluable) if evaluable else None,
                "overall_final_answer_success_rate": correct / selected if selected else None,
                "average_response_seconds": sum(response_times) / len(response_times) if response_times else None,
                "status_counts": {status: sum(r["status"] == status for r in completed) for status in sorted({r['status'] for r in completed})}}
    return {"updated_at": now(), "execution_status": execution_status, "overall": stats(rows),
            "by_task_type": {kind: stats([r for r in rows if r["task_type"] == kind]) for kind in dict.fromkeys(r["task_type"] for r in rows)},
            "by_heuristic_difficulty": {level: stats([r for r in rows if r["difficulty"]["level"] == level]) for level in ("easy", "medium", "hard")},
            "difficulty_note": "Difficulty v1.0 is heuristic, task-specific and not empirically calibrated across task types.",
            "unsupported_parameters_reported_by_server": sorted({name for r in results for name in r.get("unsupported_parameters", [])}),
            "explanation_assessment": "not_performed", "explanation_metrics": None,
            "denominator_note": "Scientific accuracy uses only fully schema-valid, non-truncated evaluable responses; truncation and format/transport failures remain separate. Overall success divides correct answers by all selected tasks, including pending/failed outputs."}


def prepare(dataset, runs_dir, run_id=None, mode="smoke", selection_seed=42, task_ids=None, parameters=None, *, prompt_version=None):
    prompt_version=prompt_version or PROMPT_VERSION
    selected_prompt=prompt_file(prompt_version)
    # Preserve the existing Python prepare() API default; the CLI defaults to
    # LM Studio and explicitly passes backend='lmstudio'.
    parameters = {"backend": "ollama", "model": None, "temperature": 0.0, "seed": 42, "max_tokens": 1024,
                  "context_size": 8192, "timeout": 120.0, "thinking": "false",
                  "lmstudio_api": "native", "endpoint": None, "structured_output": "off", "require_verified_thinking": False, **(parameters or {})}
    if parameters["backend"] not in DEFAULT_URLS:
        raise ValueError("Backend must be ollama or lmstudio.")
    parameters["endpoint"] = parameters["endpoint"] or DEFAULT_URLS[parameters["backend"]]
    if parameters["backend"] == "ollama" and parameters["model"] is None:
        parameters["model"] = "qwen3:8b"
    if (parameters["model"] is not None and (not isinstance(parameters["model"], str) or not parameters["model"].strip())) or parameters["thinking"] not in THINKING_CHOICES:
        raise ValueError("Specify a nonempty model ID or allow discovery, and a supported thinking setting.")
    if parameters["backend"] != "ollama" and parameters["thinking"] not in ("false", "true", "auto"):
        raise ValueError("Named thinking levels are supported only for Ollama.")
    if parameters["lmstudio_api"] not in ("native", "openai"):
        raise ValueError("lmstudio_api must be native or openai.")
    if parameters["structured_output"] not in ("off", "json", "schema"):
        raise ValueError("structured_output must be off, json or schema.")
    if not math.isfinite(parameters["temperature"]) or parameters["temperature"] < 0 or not math.isfinite(parameters["timeout"]) or parameters["timeout"] <= 0:
        raise ValueError("Temperature must be finite/nonnegative; timeout must be finite/positive.")
    if any(type(parameters[k]) is not int or parameters[k] <= 0 for k in ("max_tokens", "context_size")):
        raise ValueError("max_tokens and context_size must be positive integers.")
    create_backend(parameters)  # Validate origin; no HTTP call or model discovery.
    rows, manifest = load_dataset(dataset)
    rows, procedure = select(rows, mode, selection_seed, task_ids)
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", run_id) or ".." in run_id:
        raise ValueError("Use a simple run ID without path separators or '..'.")
    directory = Path(runs_dir) / run_id
    directory.mkdir(parents=True, exist_ok=False)
    selected = {"selection": procedure, "tasks": rows}
    write_json(directory / "selected_tasks.json", selected)
    write_json(directory / "response_schemas.json", {kind: response_schema(kind) for kind in ANSWER_FIELDS})
    source_files = sorted(Path(__file__).parent.glob("*.py")) + [selected_prompt, ROOT / "benchmark/evaluate.py"] + sorted((ROOT / "reference_solvers").glob("*.py"))
    config = {"experiment_version": "1.2", "run_id": run_id, "created_at": now(), "parameters": parameters,
              "prompt": {"version": prompt_version, "sha256": digest(selected_prompt), "content": selected_prompt.read_text(encoding="utf-8")},
              "response_schema_version": SCHEMA_VERSION, "format_strategy": "prompt_only_strict_parsing_no_repair" if parameters["structured_output"] == "off" else "backend_enforced_" + parameters["structured_output"],
              "dataset": {"directory": str(Path(dataset).resolve()), "manifest_sha256": digest(Path(dataset) / "manifest.json"),
                          "files_sha256": manifest["files_sha256"], "schema_version": manifest["schema_version"]},
              "selected_tasks_sha256": digest(directory / "selected_tasks.json"),
              "response_schemas_sha256": digest(directory / "response_schemas.json"),
              "source_sha256": {str(p.relative_to(ROOT)): digest(p) for p in source_files},
              "host": {"platform": platform.platform(), "machine": platform.machine(), "python": sys.version},
              "reproducibility_note": "Seeded selection and submitted generation seed do not guarantee identical generations, even at temperature zero.",
              "model_metadata": None, "effective_configuration": None}
    config["request_configuration_sha256"] = configuration_digest(config)
    write_json(directory / "config.json", config)
    (directory / "responses.jsonl").touch(exist_ok=False)
    write_json(directory / "summary.json", summarize(rows, [], "prepared"))
    return directory


def _base_result(config, row):
    return {"task_id": row["id"], "task_type": row["task_type"], "heuristic_difficulty": row["difficulty"]["level"],
            "backend": config["parameters"].get("backend", "ollama"),
            "model": config.get("resolved_model") or config["parameters"]["model"], "model_digest": (config.get("model_metadata") or {}).get("digest"),
            "backend_version": (config.get("model_metadata") or {}).get("backend_version"),
            "prompt_version": config["prompt"]["version"], "prompt_sha256": config["prompt"]["sha256"],
            "rubric_version": row["rubric_version"], "timestamp": now(), "response_seconds": None,
            "request_completed": False, "raw_response": None, "raw_api_body": None, "api_response": None,
            "parsed_response": None, "answer": None, "explanation": None,
            "json_valid": False, "format_valid": False, "answer_schema_valid": False,
            "explanation_schema_valid": False, "response_schema_valid": False,
            "answer_correct": None, "answer_evaluation": None, "explanation_assessment": None,
            "status": "request_failed", "errors": [], "usage": None, "unsupported_parameters": [],
            "requested_thinking": config["parameters"]["thinking"], "effective_thinking": None,
            "thinking_verification": "unverified"}


def _collect(config, row, backend, effective):
    record = _base_result(config, row)
    started = time.perf_counter()
    try:
        messages = [{"role": "system", "content": config["prompt"]["content"]}, {"role": "user", "content": row["question"]}]
        reply = backend.generate(messages, config["parameters"], effective, row["task_type"])
        record.update(raw_api_body=reply.raw_api_body, api_response=reply.api_response,
                      request_completed=reply.request_status in ("completed", "output_truncated", "ambiguous_reasoning_output"), raw_response=reply.raw_response,
                      response_model=reply.model, backend_diagnostics=reply.diagnostics,
                      response_seconds=reply.response_seconds, reasoning_content=reply.reasoning_content)
        record["usage"] = reply.usage
        record["thinking_output"] = reply.reasoning_content  # Backward-compatible alias; never explanation.
        record["thinking_control_warning"] = reply.diagnostics.get("thinking_control_warning")
        record["requested_thinking"] = config["parameters"]["thinking"]
        record["thinking_verification"] = reply.diagnostics.get("thinking_verification", effective["thinking"].get("verification", "unverified"))
        record["effective_thinking"] = reply.diagnostics.get("effective_thinking")
        record.update(parse_response(record["raw_response"], row["task_type"]))
        parsed = record["parsed_response"]
        if isinstance(parsed, dict):
            record["answer"] = parsed.get("answer")
            record["explanation"] = parsed.get("explanation")
        if reply.request_status == "output_truncated":
            record["status"] = "output_truncated"
            record["errors"].append({"stage": "generation", "category": "output_truncated", "message": "Generation reached its output limit; retained output is not evaluated as a completed answer."})
        if reply.request_status == "ambiguous_reasoning_output":
            record["status"] = "ambiguous_reasoning_output"
            record["errors"].append({"stage": "generation", "category": "ambiguous_reasoning_output", "message": "Thinking delimiters cannot be unambiguously separated; manual inspection required."})
        if record["response_schema_valid"] and reply.request_status == "completed":
            record["answer_evaluation"] = evaluate_answer(row, parsed["answer"])
            record["answer_correct"] = record["answer_evaluation"]["case"]["endantwort_korrekt"]
    except BackendError as error:
        record.update(status="request_failed", raw_api_body=error.raw_body or record["raw_api_body"])
        record["errors"].append({"stage": "request", "category": error.category, "message": str(error), "http_status": error.http_status})
        server_error = (error.raw_body or str(error)).lower()
        if any(text in server_error for text in ("unsupported", "not support", "unknown option", "unknown parameter")):
            record["unsupported_parameters"] = [name for name in ("temperature", "seed", "num_predict", "num_ctx", "think", "max_tokens", "response_format", "reasoning_effort", "reasoning", "context_length", "max_output_tokens") if re.search(r"\b" + name + r"\b", server_error)] or ["unspecified (see raw server error)"]
    finally:
        if record["response_seconds"] is None:
            record["response_seconds"] = time.perf_counter() - started
    return record


def execute(directory, client=None):
    directory = Path(directory)
    if not all((directory / name).is_file() for name in ("config.json", "selected_tasks.json", "response_schemas.json", "responses.jsonl")):
        raise ValueError("Not a prepared experiment directory; no files were changed.")
    with run_lock(directory):
        config, selected = read_json(directory / "config.json"), read_json(directory / "selected_tasks.json")
        if configuration_digest(config) != config["request_configuration_sha256"] or hashlib.sha256(config["prompt"]["content"].encode()).hexdigest() != config["prompt"]["sha256"]:
            raise ValueError("Request configuration or prompt hash changed; create a new run.")
        if digest(directory / "selected_tasks.json") != config["selected_tasks_sha256"] or digest(directory / "response_schemas.json") != config["response_schemas_sha256"]:
            raise ValueError("Run snapshot hash mismatch; refusing to mix configurations.")
        for name, expected in config["source_sha256"].items():
            if digest(ROOT / name) != expected:
                raise ValueError(f"Code/prompt changed since preparation: {name}. Create a new run.")
        rows = selected["tasks"]
        by_id = {r["id"]: r for r in rows}
        results = [strict_json(line) for line in (directory / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
        done = {r["task_id"] for r in results}
        if len(done) != len(results) or done - by_id.keys():
            raise ValueError("Duplicate or unknown task IDs in response journal.")
        active = directory / "active_request.json"
        if active.exists():
            intent = read_json(active)
            if intent["task_id"] not in by_id:
                raise ValueError("Unknown task ID in interrupted request marker.")
            if intent["task_id"] not in done:
                failed = _base_result(config, by_id[intent["task_id"]])
                failed["timestamp"] = intent["started_at"]
                failed["errors"] = [{"stage": "request", "category": "interrupted_outcome_unknown", "message": "A request may have reached the inference backend before interruption. Not automatically resubmitted."}]
                append_json(directory / "responses.jsonl", failed)
                results.append(failed)
                done.add(intent["task_id"])
            active.unlink()
        if len(done) == len(rows):
            summary = summarize(rows, results, "finished")
            write_json(directory / "summary.json", summary)
            return summary
        backend = client if client is not None and hasattr(client, "generate") else create_backend(config["parameters"], client)
        metadata = None
        try:
            metadata = backend.metadata(config["parameters"]["model"])
            effective = backend.configuration(config["parameters"], metadata)
            thinking = effective["thinking"]
            for warning in effective.get("warnings", []):
                print("Warning: " + warning, file=sys.stderr, flush=True)
            if config["parameters"].get("require_verified_thinking") and thinking.get("verification") == "unverified":
                raise ValueError("Thinking configuration is unverified; --require-verified-thinking prevents inference.")
            old = config.get("model_metadata")
            if old and (backend.identity(old) != backend.identity(metadata) or config["effective_configuration"]["thinking"] != thinking):
                raise ValueError("Model/server/thinking metadata changed across resume; create a new run.")
            config.update(model_metadata=metadata, effective_configuration=effective, resolved_model=metadata["model"])
            write_json(directory / "config.json", config)
            append_json(directory / "sessions.jsonl", {"timestamp": now(), "metadata": metadata, "effective_configuration": effective})
        except (ValueError, BackendError) as error:
            failure = {"timestamp": now(), "status": "configuration_failed", "metadata": metadata,
                       "requested_thinking": config["parameters"]["thinking"], "unsupported_or_unverified_configuration": str(error)}
            config["last_configuration_failure"] = failure
            write_json(directory / "config.json", config)
            append_json(directory / "sessions.jsonl", failure)
            summary = summarize(rows, results, "configuration_failed")
            summary["configuration_error"] = str(error)
            write_json(directory / "summary.json", summary)
            return summary
        try:
            for row in rows:
                if row["id"] in done:
                    continue
                write_json(active, {"task_id": row["id"], "started_at": now()})
                record = _collect(config, row, backend, effective)
                append_json(directory / "responses.jsonl", record)
                results.append(record)
                done.add(row["id"])
                active.unlink()
                write_json(directory / "summary.json", summarize(rows, results, "running"))
        except KeyboardInterrupt:
            write_json(directory / "summary.json", summarize(rows, results, "interrupted"))
            raise
        summary = summarize(rows, results, "finished")
        write_json(directory / "summary.json", summary)
        return summary


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "datasets/pilot_v3")
    parser.add_argument("--runs-dir", type=Path, default=ROOT / "results/archives/runs")
    parser.add_argument("--run-id")
    parser.add_argument("--selection", "--mode", choices=("smoke", "stratified", "full", "ids"), default="smoke")
    parser.add_argument("--task-ids", nargs="+")
    parser.add_argument("--selection-seed", type=int, default=42)
    parser.add_argument("--backend", choices=("lmstudio", "ollama"), default="lmstudio")
    parser.add_argument("--lmstudio-api", choices=("native", "openai"), default="native", help="LM Studio inference route; native supports request-level reasoning control.")
    parser.add_argument("--model", help="Exact backend model ID; LM Studio discovers only if unambiguous.")
    parser.add_argument("--temperature", type=float, default=0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-tokens", type=int, default=1024)
    parser.add_argument("--context-size", type=int, default=8192)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--thinking", choices=THINKING_CHOICES, default="false")
    parser.add_argument("--endpoint", "--base-url", help="Backend API URL; defaults to LM Studio /v1 or Ollama origin.")
    parser.add_argument("--structured-output", choices=("off", "json", "schema"), default="off")
    parser.add_argument("--require-verified-thinking", action="store_true", help="Abort before inference if thinking control is unverified.")
    parser.add_argument("--prepare-only", action="store_true", help="Save selection/config; make no HTTP requests or discovery calls.")
    parser.add_argument("--resume", type=Path, help="Resume with stored configuration; cannot combine with other flags.")
    args = parser.parse_args(argv)
    try:
        if args.resume:
            if not ((len(argv) == 2 and argv[0] == "--resume") or (len(argv) == 1 and argv[0].startswith("--resume="))):
                raise ValueError("--resume must be used alone; it uses the saved configuration.")
            directory = args.resume
        else:
            if (args.selection == "ids") != bool(args.task_ids):
                raise ValueError("Use --selection ids together with --task-ids, or neither.")
            params = {key: getattr(args, key) for key in ("backend", "lmstudio_api", "model", "temperature", "seed", "max_tokens", "context_size", "timeout", "thinking", "endpoint", "structured_output", "require_verified_thinking")}
            directory = prepare(args.dataset, args.runs_dir, args.run_id, args.selection, args.selection_seed, args.task_ids, params)
        print(f"Run directory: {directory.resolve()}", flush=True)
        if args.prepare_only:
            print("Prepared only; no Ollama requests or LM Studio requests were made.")
            return 0
        summary = execute(directory)
        print(json.dumps(summary["overall"], indent=2))
        return 2 if summary["execution_status"] == "configuration_failed" else 0
    except (ValueError, OSError) as error:
        print(f"Experiment aborted: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Experiment interrupted; use --resume with the saved run directory.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())

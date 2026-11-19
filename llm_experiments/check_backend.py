"""Read-only model/connectivity checks; never sends a completion request."""
from .ollama import THINKING_CHOICES
import argparse
import json
from pathlib import Path
import sys

from .backends import create_backend, DEFAULT_URLS
from .http_client import BackendError


def check(parameters):
    backend = create_backend(parameters)
    report = {"backend": parameters["backend"], "endpoint": parameters["endpoint"],
              "reachable": False, "available_models": [], "selected_model": None,
              "selected_model_id_listed": False, "inference_performed": False}
    try:
        if backend.name == "lmstudio":
            discovery = backend.client.discover()
            report.update(reachable=True, available_models=discovery["available_models"])
            metadata = backend.client.metadata(parameters.get("model"), discovery)
        else:
            listing, _ = backend.client.request("/api/tags")
            report.update(reachable=True, available_models=[{"id": m.get("name") or m.get("model"), **m} for m in listing.get("models", [])])
            model = parameters.get("model") or "qwen3:8b"
            if not any(m["id"] == model for m in report["available_models"]):
                raise ValueError(f"Selected Ollama model {model!r} is not listed; specify an installed model ID.")
            metadata = backend.metadata(model)
        effective = backend.configuration(parameters, metadata)
        report.update(selected_model=metadata["model"], selected_model_id_listed=True,
                      metadata=metadata, effective_configuration=effective,
                      addressability_note="Model ID is present in the local API; no completion capability or thinking behavior was empirically tested.")
    except (ValueError, BackendError) as error:
        report["error"] = {"message": str(error), "category": getattr(error, "category", "configuration"),
                           "raw_body": getattr(error, "raw_body", None)}
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=DEFAULT_URLS, default="lmstudio")
    parser.add_argument("--base-url", "--endpoint", dest="endpoint")
    parser.add_argument("--lmstudio-api", choices=("native", "openai"), default="native")
    parser.add_argument("--model")
    parser.add_argument("--thinking", choices=THINKING_CHOICES, default="false")
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--output", type=Path, help="Optional NEW JSON report file; existing files are not overwritten.")
    args = parser.parse_args(argv)
    parameters = {"backend": args.backend, "endpoint": args.endpoint or DEFAULT_URLS[args.backend],
                  "lmstudio_api": args.lmstudio_api, "model": args.model, "thinking": args.thinking, "timeout": args.timeout,
                  "temperature": 0, "seed": 42, "max_tokens": 1024, "context_size": 8192}
    try:
        report = check(parameters)
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(text)
        print(text)
        for warning in report.get("effective_configuration", {}).get("warnings", []):
            print("Warning: " + warning, file=sys.stderr)
        return 2 if "error" in report else 0
    except (ValueError, OSError) as error:
        print(f"Backend check failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

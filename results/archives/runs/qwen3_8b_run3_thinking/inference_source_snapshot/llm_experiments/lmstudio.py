"""LM Studio discovery and OpenAI-compatible HTTP API; no inference during discovery."""
import hashlib
from pathlib import Path
import plistlib
import sys

from .http_client import BackendError, LocalJSONClient


def local_installation(model=None):
    """Optional local provenance, explicitly not a server version/current thinking state."""
    result = {}
    app = Path("/Applications/LM Studio.app/Contents/Info.plist")
    if sys.platform == "darwin" and app.is_file():
        try:
            version = plistlib.loads(app.read_bytes()).get("CFBundleShortVersionString")
            result["app_version"] = {"value": version, "source": str(app), "server_confirmed": False}
        except (OSError, ValueError, plistlib.InvalidFileException):
            pass
    if model and all(part not in ("", ".", "..") for part in model.split("/")) and not model.startswith("/") and "\\" not in model:
        template = Path.home() / ".lmstudio/hub/models" / model / "model.yaml"
        try:
            raw = template.read_bytes()
            result["model_catalog"] = {"path": str(template), "sha256": hashlib.sha256(raw).hexdigest(),
                                       "enable_thinking_variable_present": b"enable_thinking" in raw,
                                       "note": "Catalog/template capability only; does not reveal active settings."}
        except OSError:
            pass
    return result


class LMStudioClient(LocalJSONClient):
    def __init__(self, endpoint="http://127.0.0.1:1234/v1", timeout=120):
        super().__init__(endpoint, timeout, allowed_paths=("/v1", "/v1/"))

    def discover(self):
        listing, _ = self.request("/models")
        data = listing.get("data")
        if not isinstance(data, list) or any(not isinstance(m, dict) or not isinstance(m.get("id"), str) or not m["id"] for m in data):
            raise BackendError("LM Studio /v1/models did not return a valid model list.", "api_format")
        if len({m["id"] for m in data}) != len(data):
            raise BackendError("Duplicate model identifiers in /v1/models.", "api_format")
        native, errors = {}, []
        try:
            native, _ = self.request("/api/v1/models", origin=True)
        except BackendError as error:
            errors.append({"endpoint": "/api/v1/models", "category": error.category, "message": str(error)})
        models = native.get("models", [])
        if not isinstance(models, list):
            models = []
            errors.append({"endpoint": "/api/v1/models", "category": "api_format", "message": "models is not an array"})
        available = []
        def matches(detail, ident):
            if not isinstance(detail, dict):
                return False
            instances = detail.get("loaded_instances") or []
            variants = detail.get("variants") or []
            return (detail.get("key") == ident or
                    isinstance(instances, list) and any(isinstance(i, dict) and i.get("id") == ident for i in instances) or
                    isinstance(variants, list) and ident in variants)
        for item in data:
            ident = item["id"]
            detail = next((m for m in models if matches(m, ident)), {})
            model_type = detail.get("type", item.get("type"))
            known_non_llm = model_type in ("embedding", "embeddings", "decision")
            # When richer metadata is unavailable, retain unknown candidates rather
            # than guessing that a name denotes Qwen or a particular model size.
            available.append({"id": ident, "type": model_type, "suitable": not known_non_llm,
                              "suitability_verified": model_type in ("llm", "vlm"), "native": detail, "openai": item})
        return {"reachable": True, "available_models": available, "native_metadata": native, "discovery_errors": errors}

    def metadata(self, model=None, discovery=None):
        discovery = self.discover() if discovery is None else discovery
        candidates = [m for m in discovery["available_models"] if m["suitable"]]
        if model is None:
            if not candidates:
                raise ValueError("No language model is available in LM Studio. Load an existing downloaded model; none will be downloaded automatically.")
            if len(candidates) != 1:
                raise ValueError("Multiple models are available; specify --model explicitly: " + ", ".join(m["id"] for m in candidates))
            selected = candidates[0]
        else:
            selected = next((m for m in candidates if m["id"] == model), None)
            if selected is None:
                raise ValueError(f"Model {model!r} is unavailable or not a language model. Available: " + ", ".join(m["id"] for m in candidates))
        native, ident = selected["native"], selected["id"]
        quantization = native.get("quantization")
        if isinstance(quantization, dict):
            quantization = quantization.get("name")
        return {"backend": "lmstudio", "backend_version": None, "model": ident,
                "digest": native.get("digest"), "revision": native.get("revision"), "quantization": quantization,
                "file_metadata": {k: native[k] for k in ("format", "size_bytes", "selected_variant") if k in native},
                "available_models": [{k: m[k] for k in ("id", "type", "suitable", "suitability_verified")} for m in discovery["available_models"]],
                "backend_specific": {"model": native, "openai_model": selected["openai"],
                                     "local_installation": local_installation(ident)},
                "discovery_errors": discovery["discovery_errors"]}


def thinking_configuration(metadata, requested, api="openai"):
    native = metadata.get("backend_specific", {}).get("model", {})
    capabilities = native.get("capabilities")
    reasoning = capabilities.get("reasoning") if isinstance(capabilities, dict) else None
    reasoning = reasoning if isinstance(reasoning, dict) else {}
    if api == "native":
        value = {"false": "off", "true": "on", "auto": None}[requested]
        allowed = reasoning.get("allowed_options")
        if value is not None and (not isinstance(allowed, list) or value not in allowed):
            raise ValueError(f"Native reasoning={value!r} is not advertised for this model; refusing inference without a supported thinking control.")
        return {"sent": value is not None, "value": value, "effective": None,
                "verification": "supported_api_control" if value is not None else "unverified",
                "requested": requested, "native_api_allowed_options": allowed,
                "advertised_native_default": reasoning.get("default"), "warning": None,
                "basis": "Documented /api/v1/chat reasoning control and selected model capability; response consistency checked separately."}
    # Native /api/v1/chat supports reasoning=off/on. Do not assume that an
    # OpenAI-compatible chat-completions endpoint accepts that native setting,
    # Ollama's think, or another runtime's chat_template_kwargs.
    warning = None if requested == "auto" else (
        f"LM Studio thinking={requested} is UNVERIFIED on /v1/chat/completions: no portable advertised control was established. "
        "No thinking-control parameter or prompt override will be sent. "
        "The model/server may use its default (advertised default: " + str(reasoning.get("default", "unknown")) + "). "
        "Use --require-verified-thinking to prevent inference under this uncertainty.")
    return {"sent": False, "value": None, "effective": None, "verification": "unverified",
            "requested": requested, "native_api_allowed_options": reasoning.get("allowed_options"),
            "advertised_native_default": reasoning.get("default"), "warning": warning,
            "basis": "Native API capabilities do not confirm OpenAI-compatible request controls or current template state."}

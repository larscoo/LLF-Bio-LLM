"""Dependency-free, non-streaming loopback Ollama client. Never pulls models."""
from .http_client import BackendError as OllamaError, LocalJSONClient


THINKING_CHOICES = ("false", "true", "auto", "low", "medium", "high", "xhigh")


class OllamaClient(LocalJSONClient):
    def __init__(self, endpoint="http://localhost:11434", timeout=120):
        super().__init__(endpoint, timeout)

    def metadata(self, model):
        result, errors = {}, []
        for name, path, payload in (("version", "/api/version", None), ("tags", "/api/tags", None), ("show", "/api/show", {"model": model})):
            try:
                result[name], _ = self.request(path, payload)
            except OllamaError as error:
                errors.append({"endpoint": path, "category": error.category, "message": str(error), "raw_body": error.raw_body})
        models = result.get("tags", {}).get("models", [])
        tag = next((m for m in models if m.get("name") == model or m.get("model") == model), {})
        show = result.get("show", {})
        if show.get("remote_host") or show.get("remote_model") or tag.get("remote_host") or model.endswith(":cloud") or model.endswith("-cloud"):
            raise ValueError("This runner only supports locally installed models, not cloud-backed models.")
        return {"model": model, "digest": tag.get("digest"), "quantization": tag.get("details", show.get("details", {})).get("quantization_level"),
                "ollama_version": result.get("version", {}).get("version"), "show": show, "tag": tag, "discovery_errors": errors}


def resolve_thinking(metadata, requested):
    if requested not in THINKING_CHOICES:
        raise ValueError(f"Unsupported thinking choice: {requested}")
    show = metadata.get("show", {})
    if requested == "auto":
        return {"sent": False, "value": None, "effective": show.get("thinking", {}).get("default"), "basis": "model default; may be unknown"}
    value = {"true": True, "false": False}.get(requested, requested)
    values = show.get("thinking", {}).get("values")
    if isinstance(values, list):
        if any(type(v) is type(value) and v == value for v in values):
            return {"sent": True, "value": value, "effective": value, "basis": "api/show thinking.values"}
        raise ValueError(f"Requested think={value} is unsupported; advertised values: {values}. Use --thinking auto for model defaults.")
    if type(value) is str:
        raise ValueError("Named thinking levels require advertised api/show thinking.values; no default fallback is allowed.")
    capabilities = show.get("capabilities")
    if isinstance(capabilities, list) and "thinking" not in capabilities and value is False:
        return {"sent": False, "value": None, "effective": False, "basis": "non-thinking completion model; think omitted"}
    family = show.get("details", {}).get("family")
    if isinstance(capabilities, list) and "thinking" in capabilities and (family == "qwen3" or metadata["model"] in ("qwen3", "qwen3:8b")):
        return {"sent": True, "value": value, "effective": value, "basis": "documented Qwen3 boolean control on legacy capability metadata; API acceptance recorded, not runtime-verified"}
    # Narrow legacy compatibility: the exact DeepSeek model observed on Mercury.
    tag = metadata.get("tag", {})
    advertised = show.get("capabilities", tag.get("capabilities", []))
    observed_family = family or tag.get("details", {}).get("family")
    if (metadata.get("model") == "deepseek-r1:70b"
            and metadata.get("digest") == "d37b54d01a76512a5adbaa9da4ee1c00833bf2dfefb0d4cc54351ba529e0f4da"
            and observed_family == "llama" and isinstance(advertised, list)
            and "thinking" in advertised and value is True and not metadata.get("discovery_errors")):
        return {"sent": True, "value": True, "effective": True,
                "basis": "documented DeepSeek-R1 think=true on pinned legacy model; capability advertised; API acceptance recorded, internal reasoning not independently verified"}
    raise ValueError("Cannot verify boolean thinking controls for this model/server. Use --thinking auto explicitly or upgrade Ollama; no modified-prompt fallback is used.")

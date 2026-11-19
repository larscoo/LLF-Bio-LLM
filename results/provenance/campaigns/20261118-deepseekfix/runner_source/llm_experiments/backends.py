"""Thin inference adapters. Parsing, scientific evaluation and storage stay shared."""
from dataclasses import dataclass
import time

from .http_client import BackendError
from .lmstudio import LMStudioClient, thinking_configuration
from .ollama import OllamaClient, resolve_thinking
from .schema import response_schema

DEFAULT_URLS = {"ollama": "http://localhost:11434", "lmstudio": "http://127.0.0.1:1234/v1"}


@dataclass
class BackendResponse:
    raw_response: str
    model: str
    request_status: str
    response_seconds: float
    usage: dict
    model_metadata: dict
    diagnostics: dict
    raw_api_body: str
    api_response: dict
    reasoning_content: object = None


def separate_thinking(content):
    """Only split a single leading, closed model thinking block; never repair JSON."""
    stripped = content.lstrip()
    if "<think>" not in content and "</think>" not in content:
        return content, None, False
    if stripped.startswith("<think>") and stripped.count("<think>") == 1 and stripped.count("</think>") == 1:
        reasoning, final = stripped[len("<think>"):].split("</think>", 1)
        return final, reasoning, False
    return "", None, True


def ollama_payload(messages, parameters, thinking, task_type=None):
    payload = {"model": parameters["model"], "stream": False, "messages": messages,
               "options": {"temperature": parameters["temperature"], "seed": parameters["seed"],
                           "num_predict": parameters["max_tokens"], "num_ctx": parameters["context_size"]}}
    if thinking["sent"]:
        payload["think"] = thinking["value"]
    structured = parameters.get("structured_output", "off")
    if structured != "off":
        payload["format"] = "json" if structured == "json" else response_schema(task_type)
    return payload


class OllamaBackend:
    name = "ollama"

    def __init__(self, client):
        self.client, self.info = client, None

    def metadata(self, model):
        info = self.client.metadata(model or "qwen3:8b")
        self.info = {**info, "backend": self.name, "backend_version": info.get("ollama_version"),
                     "revision": None, "file_metadata": {},
                     "backend_specific": {"show": info.get("show"), "tag": info.get("tag")}}
        return self.info

    def configuration(self, parameters, metadata):
        thinking = resolve_thinking(metadata, parameters["thinking"])
        thinking["verification"] = "supported_api_control" if thinking["sent"] or thinking["effective"] is False else "unverified"
        return {"submitted_options": {"temperature": parameters["temperature"], "seed": parameters["seed"],
                                      "num_predict": parameters["max_tokens"], "num_ctx": parameters["context_size"]},
                "thinking": thinking, "unsupported_parameters": [], "warnings": [],
                "confirmed_effective_parameters": {},
                "verification": "Documented options submitted; Ollama does not echo all effective runtime settings."}

    def identity(self, metadata):
        return {k: metadata.get(k) for k in ("backend", "model", "digest", "quantization", "backend_version", "show")}

    def generate(self, messages, parameters, effective, task_type):
        started = time.perf_counter()
        params = {**parameters, "model": self.info["model"]}
        api, raw = self.client.request("/api/chat", ollama_payload(messages, params, effective["thinking"], task_type))
        message = api.get("message")
        if api.get("done") is not True or not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise BackendError("Expected a completed non-streaming message with string content.", "api_format", raw)
        usage = {key: api.get(key) for key in ("prompt_eval_count", "eval_count", "total_duration", "load_duration", "prompt_eval_duration", "eval_duration", "done_reason", "created_at")}
        usage.update(input_tokens=api.get("prompt_eval_count"), output_tokens=api.get("eval_count"))
        reasoning = message.get("thinking")
        return BackendResponse(message["content"], api.get("model", self.info["model"]),
            "output_truncated" if api.get("done_reason") == "length" else "completed",
            time.perf_counter() - started, usage, self.info,
            {"finish_reason": api.get("done_reason"), "thinking_control_warning": "Thinking output present despite think=false." if effective["thinking"]["effective"] is False and reasoning else None}, raw, api, reasoning)


class LMStudioBackend:
    name = "lmstudio"

    def __init__(self, client):
        self.client, self.info = client, None

    def metadata(self, model):
        self.info = self.client.metadata(model)
        return self.info

    def configuration(self, parameters, metadata):
        if parameters["thinking"] not in ("false", "true", "auto"):
            raise ValueError("Named thinking levels are supported only for Ollama.")
        thinking = thinking_configuration(metadata, parameters["thinking"], parameters.get("lmstudio_api", "native"))
        if parameters.get("lmstudio_api", "native") == "native":
            if parameters.get("structured_output", "off") != "off":
                raise ValueError("Structured output is unsupported by this native adapter; use --lmstudio-api openai explicitly or disable structured output.")
            return {"api_route": "/api/v1/chat", "thinking": thinking,
                    "submitted_options": {"temperature": parameters["temperature"],
                        "max_output_tokens": parameters["max_tokens"], "context_length": parameters["context_size"]},
                    "unsupported_parameters": ["seed (not documented for native /api/v1/chat)"],
                    "warnings": ["Native LM Studio API does not document seed; requested seed is recorded but not sent."],
                    "confirmed_effective_parameters": {},
                    "verification": "Supported native controls submitted; per-response reasoning consistency is recorded separately."}
        native = metadata.get("backend_specific", {}).get("model", {})
        instances = native.get("loaded_instances")
        contexts = [i["config"].get("context_length") for i in instances if isinstance(i, dict) and isinstance(i.get("config"), dict)] if isinstance(instances, list) else []
        contexts = sorted({c for c in contexts if type(c) is int})
        warnings = [thinking["warning"]] if thinking["warning"] else []
        if contexts != [parameters["context_size"]]:
            warnings.append(f"Requested context_size={parameters['context_size']} cannot be set through chat completions; preflight loaded context sizes: {contexts or 'unavailable'}. Configure the loaded model in LM Studio.")
        return {"api_route": "/v1/chat/completions", "submitted_options": {"temperature": parameters["temperature"], "seed": parameters["seed"], "max_tokens": parameters["max_tokens"]},
                "thinking": thinking, "warnings": warnings,
                "unsupported_parameters": ["context_size (no documented chat-completions control)"],
                "confirmed_effective_parameters": {},
                "observed_parameters": {"loaded_context_sizes_at_preflight": contexts},
                "verification": "OpenAI-compatible parameters are submitted, not confirmed effective. Native reasoning support/default is not evidence of OpenAI-compatible control or active template state."}

    def identity(self, metadata):
        return {k: metadata.get(k) for k in ("backend", "model", "digest", "revision", "quantization", "backend_version", "file_metadata", "backend_specific")}

    def generate_native(self, messages, parameters, effective):
        if [m.get("role") for m in messages] != ["system", "user"]:
            raise ValueError("Native adapter requires exactly one system and one user message.")
        payload = {"model": self.info["model"], "system_prompt": messages[0]["content"],
                   "input": messages[1]["content"], "stream": False, "store": False,
                   "integrations": [], **effective["submitted_options"]}
        if effective["thinking"]["sent"]:
            payload["reasoning"] = effective["thinking"]["value"]
        started = time.perf_counter()
        api, raw = self.client.request("/api/v1/chat", payload, origin=True)
        output = api.get("output")
        if not isinstance(output, list) or any(not isinstance(item, dict) or item.get("type") not in ("message", "reasoning") or not isinstance(item.get("content"), str) for item in output):
            raise BackendError("Expected native message/reasoning output items only.", "api_format", raw)
        content = "".join(item["content"] for item in output if item["type"] == "message")
        reasoning = "".join(item["content"] for item in output if item["type"] == "reasoning")
        original_content = content
        content, delimited_reasoning, ambiguous = separate_thinking(content)
        if delimited_reasoning is not None:
            reasoning += delimited_reasoning
        stats = api.get("stats") if isinstance(api.get("stats"), dict) else {}
        usage = {**stats, "output_tokens": stats.get("total_output_tokens"),
                 "reasoning_tokens": stats.get("reasoning_output_tokens")}
        finish = api.get("finish_reason") or api.get("stop_reason")
        # Native v1 does not document a finish reason. A reached budget is
        # conservatively classified separately, never fabricated as finish_reason.
        limit = type(usage["output_tokens"]) is int and usage["output_tokens"] >= parameters["max_tokens"]
        boundary = (type(usage["output_tokens"]) is int and usage["output_tokens"] == parameters["max_tokens"] - 1
                    and not content.strip() and isinstance(usage["reasoning_tokens"], (int, float)) and usage["reasoning_tokens"] > 0)
        # The installed MLX runtime can reserve one output token: empty final
        # content at budget-1 is conservatively flagged, never a science error.
        truncated = finish in ("length", "max_tokens", "max_output_tokens") or (finish is None and (limit or boundary))
        verification = "unverified"
        effective_thinking = None
        if parameters["thinking"] == "false" and effective["thinking"]["sent"]:
            if reasoning.strip() or (isinstance(usage["reasoning_tokens"], (int, float)) and usage["reasoning_tokens"] > 0):
                verification = "contradicted_by_response"
            elif usage["reasoning_tokens"] == 0 and content.strip() and not truncated:
                verification, effective_thinking = "supported_control_response_consistent", False
        if parameters["thinking"] == "true" and effective["thinking"]["sent"] and not ambiguous:
            if reasoning.strip():
                verification, effective_thinking = "confirmed_reasoning_output", True
            elif isinstance(usage["reasoning_tokens"], (int, float)) and usage["reasoning_tokens"] > 0:
                verification, effective_thinking = "confirmed_reasoning_token_usage", True
        diagnostics = {"api_route": "/api/v1/chat", "finish_reason": finish,
            "reasoning_format_ambiguous": ambiguous, "original_message_content": original_content,
            "reasoning_separation": "leading_think_block" if delimited_reasoning is not None else "native_output_items",
            "truncation_basis": "reported_finish_reason" if truncated and finish else "empty_final_at_budget_minus_one" if boundary and truncated else "output_token_budget_reached" if truncated else None,
            "thinking_verification": verification, "effective_thinking": effective_thinking,
            "thinking_control_warning": "Native reasoning=off contradicted by returned reasoning." if verification == "contradicted_by_response" else None}
        return BackendResponse(content, api.get("model_instance_id", self.info["model"]),
            "ambiguous_reasoning_output" if ambiguous else "output_truncated" if truncated else "completed", time.perf_counter() - started,
            usage, self.info, diagnostics, raw, api, reasoning or None)

    def generate(self, messages, parameters, effective, task_type):
        if parameters.get("lmstudio_api", "native") == "native":
            return self.generate_native(messages, parameters, effective)
        payload = {"model": self.info["model"], "messages": messages, "stream": False,
                   **effective["submitted_options"]}
        structured = parameters.get("structured_output", "off")
        if structured == "json":
            payload["response_format"] = {"type": "json_object"}
        elif structured == "schema":
            payload["response_format"] = {"type": "json_schema", "json_schema": {
                "name": "bioinformatics_response", "strict": True, "schema": response_schema(task_type)}}
        started = time.perf_counter()
        api, raw = self.client.request("/chat/completions", payload)
        choices = api.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise BackendError("Expected exactly one LM Studio completion choice.", "api_format", raw)
        message = choices[0].get("message")
        if isinstance(message, dict) and message.get("content") is None and choices[0].get("finish_reason") == "length":
            message = {**message, "content": ""}  # Preserve original null in api/raw.
        if not isinstance(message, dict) or not isinstance(message.get("content"), str) or choices[0].get("finish_reason") is None:
            raise BackendError("Expected a completed LM Studio assistant message with string content.", "api_format", raw)
        reasoning_fields = {k: message[k] for k in ("reasoning", "reasoning_content") if k in message}
        reasoning = next(iter(reasoning_fields.values())) if len(reasoning_fields) == 1 else reasoning_fields or None
        usage = api.get("usage") if isinstance(api.get("usage"), dict) else {}
        normalized = {**usage, "input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"),
                      "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")}
        warning = "Separate reasoning was returned despite requested thinking=false; non-thinking remains unverified." if parameters["thinking"] == "false" and any(reasoning_fields.values()) else None
        return BackendResponse(message["content"], api.get("model", self.info["model"]), "output_truncated" if choices[0]["finish_reason"] == "length" else "completed",
            time.perf_counter() - started, normalized, self.info,
            {"api_route": "/v1/chat/completions", "finish_reason": choices[0].get("finish_reason"), "reasoning_fields": reasoning_fields,
             "thinking_control_warning": warning, "system_fingerprint": api.get("system_fingerprint")}, raw, api, reasoning)


def create_backend(parameters, client=None):
    name = parameters.get("backend", "ollama")
    if name == "ollama":
        return OllamaBackend(client or OllamaClient(parameters["endpoint"], parameters["timeout"]))
    if name == "lmstudio":
        return LMStudioBackend(client or LMStudioClient(parameters["endpoint"], parameters["timeout"]))
    raise ValueError(f"Unknown backend: {name}")

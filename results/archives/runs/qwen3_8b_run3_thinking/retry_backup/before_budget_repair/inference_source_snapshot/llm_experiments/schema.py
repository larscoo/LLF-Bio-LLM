"""Strict JSON and structural validation, separate from scientific answer evaluation."""
import json
import math

ANSWER_FIELDS = {
    "transkription": {"rna": "string"}, "hamming": {"distanz": "nonnegative_integer"},
    "translation": {"protein": "string"}, "motivsuche": {"positionen": "positions"},
    "alignment": {"score": "integer", "alignment_1": "string", "alignment_2": "string"},
    "phylo_distanz": {"distanz": "number"}, "phylo_verwandtschaft": {"naeher_mit": "nullable_string"},
}
SCHEMA_VERSION = "1.0"


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"Nonstandard JSON constant: {value}")


def strict_json(text):
    value = json.loads(text, object_pairs_hook=_unique, parse_constant=_constant)
    json.dumps(value, allow_nan=False)  # Reject numerical overflow such as 1e999.
    return value


def _valid(value, kind):
    if kind == "string":
        return isinstance(value, str)
    if kind == "nullable_string":
        return value is None or isinstance(value, str)
    if kind == "integer":
        return type(value) is int
    if kind == "nonnegative_integer":
        return type(value) is int and value >= 0
    if kind == "positions":
        return isinstance(value, list) and all(type(v) is int and v >= 1 for v in value)
    if kind == "number":
        try:
            return type(value) in (int, float) and math.isfinite(value)
        except OverflowError:
            return False
    raise ValueError(f"Unknown field type: {kind}")


def parse_response(raw, task_type):
    if task_type not in ANSWER_FIELDS:
        raise ValueError(f"Unknown task type: {task_type}")
    result = {"json_valid": False, "format_valid": False, "answer_schema_valid": False,
              "explanation_schema_valid": False, "response_schema_valid": False,
              "parsed_response": None, "errors": [], "status": "invalid_response_format"}
    try:
        parsed = strict_json(raw)
    except (ValueError, TypeError, RecursionError) as error:
        result["errors"].append({"stage": "parsing", "message": str(error)})
        return result
    result.update(json_valid=True, parsed_response=parsed)
    if not isinstance(parsed, dict) or set(parsed) != {"answer", "explanation"}:
        result["errors"].append({"stage": "outer_schema", "message": "Expected exactly answer and explanation keys."})
        return result
    if not isinstance(parsed["answer"], dict) or not isinstance(parsed["explanation"], str):
        result["errors"].append({"stage": "outer_schema", "message": "answer must be an object; explanation must be a string."})
        return result
    result["format_valid"] = True
    fields, answer = ANSWER_FIELDS[task_type], parsed["answer"]
    result["answer_schema_valid"] = set(answer) == set(fields) and all(_valid(answer[k], v) for k, v in fields.items())
    result["explanation_schema_valid"] = bool(parsed["explanation"].strip())
    if not result["answer_schema_valid"]:
        result["errors"].append({"stage": "answer_schema", "message": f"Expected fields/types: {fields}"})
    if not result["explanation_schema_valid"]:
        result["errors"].append({"stage": "explanation_schema", "message": "A non-whitespace explanation is required."})
    result["response_schema_valid"] = result["answer_schema_valid"] and result["explanation_schema_valid"]
    result["status"] = "completed" if result["response_schema_valid"] else "invalid_answer_schema" if not result["answer_schema_valid"] else "invalid_explanation_schema"
    return result


def response_schema(task_type):
    """Machine-readable JSON Schema for documentation; no constrained decoding by default."""
    specs = {"string": {"type": "string"}, "integer": {"type": "integer"},
             "nonnegative_integer": {"type": "integer", "minimum": 0},
             "number": {"type": "number"}, "nullable_string": {"type": ["string", "null"]},
             "positions": {"type": "array", "items": {"type": "integer", "minimum": 1}}}
    fields = ANSWER_FIELDS[task_type]
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "additionalProperties": False,
            "required": ["answer", "explanation"], "properties": {
                "answer": {"type": "object", "additionalProperties": False, "required": list(fields),
                           "properties": {k: specs[v] for k, v in fields.items()}},
                "explanation": {"type": "string", "minLength": 1, "pattern": "\\S"}}}

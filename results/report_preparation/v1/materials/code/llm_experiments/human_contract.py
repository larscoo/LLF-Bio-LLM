"""Human documentation contract 1.1: optional criterion H/I for every status.

The pinned judge validator remains byte-for-byte unchanged. This explicit human
fork differs in only the two criterion documentation checks (enforced by tests).
Additional-error evidence, quotes when present, identity, status, applicability,
checked indicators, unresolved flags and scientific completeness remain strict.
Never fill missing documentation or translate a scientific status.
"""
from copy import deepcopy
from . import judge_review_runtime as rt
from .judge_review_runtime import (strict_json, exact_fields, text, TOP_FIELDS,
    ITEM_FIELDS, ERROR_FIELDS, CALC_FIELDS, MANUAL_REASONS, SCHEMA_VERSION, IDENTITY)

VERSION = '1.1'


def output_schema(catalog):
    """Same assessment shape as judges, with optional empty criterion text."""
    schema = rt.output_schema(catalog)
    schema['$id'] = 'human_review_documentation.v1_1'
    for variant in schema['properties']['criterion_evaluations']['items']['oneOf']:
        variant['properties']['justification'] = {'type': 'string'}
    return schema


def validate_review(raw, candidate, reference, catalog, forbidden_identity_terms=()):
    """Validate an explicit assessment without judging its scientific truth."""
    value = strict_json(raw) if isinstance(raw, str) else deepcopy(raw)
    exact_fields(value, TOP_FIELDS, "review")
    if (value["review_schema_version"], value["rubric_version"], value["task_id"], value["task_type"]) != (
            SCHEMA_VERSION, "2.0", candidate["task_id"], candidate["task_type"]):
        raise ValueError("Wrong review version or task identity")
    if (reference["task_id"], reference["task_type"], reference["input"]) != (
            candidate["task_id"], candidate["task_type"], candidate["input"]):
        raise ValueError("Reference/candidate mismatch")
    criteria = {c["id"]: c for c in catalog["catalogs"][value["task_type"]]["criteria"]}
    items = value["criterion_evaluations"]
    if not isinstance(items, list) or len(items) != len(criteria):
        raise ValueError("Exactly one assessment per expected criterion is required")
    explanation = candidate["explanation"]
    if not isinstance(explanation, str) or not explanation.strip():
        raise ValueError("No reviewable public explanation in assigned input")
    seen = set(); incomplete = []; flags = 0
    authored = []
    def quote_check(quote, required=False):
        text(quote, "evidence_quote", required)
        if quote and (explanation is None or quote not in explanation):
            raise ValueError("Evidence quotation is not verbatim candidate text")
    for item in items:
        exact_fields(item, ITEM_FIELDS, "criterion")
        ident = item["criterion_id"]
        if not isinstance(ident, str) or ident not in criteria or ident in seen:
            raise ValueError("Unknown or duplicate criterion ID")
        seen.add(ident); c = criteria[ident]
        if any(item[k] != c[k] for k in ("dimension", "description", "applicability")):
            raise ValueError("Criterion dimension, exact description or condition changed: " + ident)
        for key in ("justification", "reviewer_note"):
            text(item[key], key, False)
            authored.append(item[key])
        quote_check(item["evidence_quote"], False)
        if type(item["manual_review"]) is not bool:
            raise ValueError("manual_review must be boolean")
        reasons = item["manual_review_reasons"]
        if (not isinstance(reasons, list) or any(not isinstance(r, str) or r not in MANUAL_REASONS for r in reasons)
                or len(set(reasons)) != len(reasons) or bool(reasons) != item["manual_review"]):
            raise ValueError("Invalid or inconsistent manual review reasons")
        status = item["status"]; task_app = item["task_level_applicable"]
        expected = reference["task_applicability"][ident]
        if task_app is not None and type(task_app) is not bool:
            raise ValueError("Task applicability must be boolean or null")
        if task_app is not None and task_app != expected:
            raise ValueError("Task applicability contradicts the frozen task evidence")
        if task_app is None and (status is not None or "unresolved_applicability" not in reasons):
            raise ValueError("Unresolved applicability requires null status and manual flag")
        if status is None:
            if item["checked"] not in ("in progress", "nein") or "unresolved_assessment" not in reasons:
                raise ValueError("Unresolved criterion needs incomplete indicator and manual flag")
            incomplete.append(ident)
        else:
            if not isinstance(status, str) or status not in catalog["statuses"][c["dimension"]]:
                raise ValueError("Invalid dimension-specific status")
            if item["checked"] != "ja":
                raise ValueError("Resolved status must have checked=ja")
            if not expected and status != "Not applicable":
                raise ValueError("Task-inapplicable criterion must be Not applicable")
            if c["dimension"] == "RE" and expected and status == "Not applicable":
                raise ValueError("Applicable RE cannot be dismissed for missing content")
        if c["dimension"] == "RE":
            if item["vc_claim_applicability"] is not None:
                raise ValueError("VC claim applicability is null for RE")
            if status == "Incorrect" and "re_incorrect" not in reasons:
                raise ValueError("RE Incorrect requires manual review")
        else:
            claim = item["vc_claim_applicability"]
            if claim not in ("present", "absent", "not_task_applicable", "unresolved"):
                raise ValueError("Invalid explanation-dependent VC applicability")
            if status is None:
                if claim != "unresolved":
                    raise ValueError("Unresolved VC must record unresolved claim assessment")
            elif not expected and claim != "not_task_applicable":
                raise ValueError("Task-inapplicable VC claim representation mismatch")
            elif expected and ((status == "Not applicable" and claim != "absent") or
                               (status != "Not applicable" and claim != "present")):
                raise ValueError("VC claim applicability/status mismatch")
        flags += int(item["manual_review"])
    if seen != set(criteria):
        raise ValueError("Criterion set mismatch")
    errors = value["additional_scientific_errors"]
    calculations = value["verification_calculations"]
    if not isinstance(errors, list) or not isinstance(calculations, list):
        raise ValueError("Additional errors and calculations must be arrays")
    for error in errors:
        exact_fields(error, ERROR_FIELDS, "additional error")
        quote_check(error["evidence_quote"], True)
        for key in ("description", "independent_verification"):
            text(error[key], key, True); authored.append(error[key])
        if error["manual_review"] is not True:
            raise ValueError("Additional scientific error requires manual review")
        flags += 1
    for calc in calculations:
        exact_fields(calc, CALC_FIELDS, "verification calculation")
        for key in CALC_FIELDS:
            text(calc[key], key, True)
        # Inputs/results may legitimately quote identity-bearing candidate data.
        authored.extend(calc[key] for key in ("tool", "calculation"))
    prose = "\n".join(authored)
    if IDENTITY.search(prose) or any(t and t.casefold() in prose.casefold() for t in forbidden_identity_terms):
        raise ValueError("Reviewer identity statements are prohibited in scientific content")
    return {"review": value, "structurally_valid": True, "complete": not incomplete,
            "incomplete_criterion_ids": incomplete, "manual_review_flags": flags,
            "additional_scientific_errors": len(errors)}


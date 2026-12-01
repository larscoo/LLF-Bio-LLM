"""Blinded human review preparation and trusted, explicitly authorized unblinding.

No inference, ratings, sample redraws, changes to issued judge packages or XLSM
masters. Generation requires six trusted imports and explicit research decisions.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import hmac
import json
from functools import lru_cache
from pathlib import Path
import random
import secrets
import shutil
import sys

from dataset_pipeline import rubric_v20 as rubric
from . import judge_import as judge
from . import judge_review_runtime as runtime
from . import human_workbook as workbook
from . import human_notes

VERSION = "1.0"
SAMPLE_SIZES = {10: (14, 38), 15: (21, 57)}
DISAGREEMENTS = ("binary", "ordinal", "criterion")
ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATION = ('llm_experiments/human_review.py', 'llm_experiments/human_workbook.py',
                  'llm_experiments/human_notes.py', 'llm_experiments/human_metrics.py',
                  'llm_experiments/judge_review_runtime.py', 'dataset_pipeline/rubric_v20.py')


def _key(alias, task_id):
    return alias + "/" + task_id


def validate_private_schema(name, value):
    """Validate the JSON Schema subset used by our versioned private contracts.

    Standard-library-only, like the judge runtime. Unsupported schema keywords
    fail explicitly rather than silently weakening validation after a schema edit.
    The exported schemas remain ordinary draft-2020-12 JSON Schemas.
    """
    root = runtime.read_json(ROOT / f'llm_experiments/schemas/human_review_{name}.v1.json')
    known = {'$schema', '$id', '$defs', '$ref', 'title', 'description', 'type', 'required', 'properties', 'additionalProperties',
             'minProperties', 'propertyNames', 'items', 'minItems', 'uniqueItems', 'pattern', 'minLength', 'minimum', 'const', 'enum'}
    types = {'object': dict, 'array': list, 'string': str, 'integer': int, 'boolean': bool, 'null': type(None)}
    def check(v, schema):
        if schema is True: return
        if schema is False: raise ValueError('Unexpected private artifact property')
        if set(schema) - known: raise ValueError('Unsupported private schema keyword')
        if '$ref' in schema:
            if not schema['$ref'].startswith('#/'): raise ValueError('External schema references prohibited')
            target = root
            for k in schema['$ref'][2:].split('/'): target = target[k]
            check(v, target)
        allowed = schema.get('type')
        if allowed is not None:
            allowed = [allowed] if isinstance(allowed, str) else allowed
            if not any(type(v) is types[t] for t in allowed): raise ValueError('Private artifact type mismatch')
        if 'const' in schema and runtime.value_hash(v) != runtime.value_hash(schema['const']): raise ValueError('Private artifact version/constant mismatch')
        if 'enum' in schema and not any(runtime.value_hash(v) == runtime.value_hash(e) for e in schema['enum']): raise ValueError('Private artifact enum mismatch')
        if isinstance(v, dict):
            if set(schema.get('required', [])) - set(v) or len(v) < schema.get('minProperties', 0): raise ValueError('Missing private artifact fields')
            for k, item in v.items():
                if 'propertyNames' in schema: check(k, schema['propertyNames'])
                check(item, schema.get('properties', {}).get(k, schema.get('additionalProperties', True)))
        if isinstance(v, list):
            if len(v) < schema.get('minItems', 0): raise ValueError('Incomplete private artifact list')
            if schema.get('uniqueItems') and len({runtime.value_hash(i) for i in v}) != len(v): raise ValueError('Duplicate private artifact items')
            for item in v: check(item, schema.get('items', True))
        if isinstance(v, str):
            import re
            if len(v) < schema.get('minLength', 0) or ('pattern' in schema and not re.search(schema['pattern'], v)): raise ValueError('Private artifact string mismatch')
        if 'minimum' in schema and v < schema['minimum']: raise ValueError('Private artifact number out of range')
    check(value, root)
    return True


@lru_cache(maxsize=2048)
def _aggregate_statuses(task_type, statuses, source_hashes):
    # Reuse the scientific aggregator itself. Cache only identical explicit
    # status vectors under identical source bytes, never reviewer prose.
    return rubric.aggregate(dict(statuses), task_type)


def _aggregate(review):
    statuses = tuple(sorted((c['criterion_id'], c['status']) for c in review['criterion_evaluations']))
    return deepcopy(_aggregate_statuses(review['task_type'], statuses,
                    (runtime.digest(rubric.TEMPLATE), runtime.digest(rubric.CATALOG_FILE))))


def sample_audit(sample, responses, *, main=True):
    """Only filter the immutable subsets, never draw/replace task IDs."""
    results = {}
    subsets = sample["subsets"]
    if not set(subsets["10_percent"]).issubset(subsets["15_percent"]): raise ValueError("Samples are not nested")
    kinds = {}
    for value in responses.values():
        c = value["candidate"]
        if c["task_id"] in kinds and kinds[c["task_id"]] != c["task_type"]: raise ValueError("Inconsistent task category")
        kinds[c["task_id"]] = c["task_type"]
    for percent, (task_count, response_count) in SAMPLE_SIZES.items():
        ids = subsets[f"{percent}_percent"]
        if len(set(ids)) != len(ids) or any(i not in kinds for i in ids): raise ValueError("Invalid predefined sample IDs")
        selected = {k for k, v in responses.items() if v["candidate"]["task_id"] in ids}
        counts = Counter(kinds[i] for i in ids)
        if main and (len(ids) != task_count or len(selected) != response_count or set(counts) != set(rubric.TASKS)
                     or set(counts.values()) != {2 if percent == 10 else 3}):
            raise ValueError("Predefined sample/eligibility counts differ from the approved study")
        workload = sample.get("eligible_review_workloads", {}).get(f"{percent}_percent", {})
        if workload:
            for alias, data in workload.items():
                expected = {k.split("/", 1)[1] for k in selected if k.startswith(alias + "/")}
                if set(data["eligible_task_ids"]) != expected: raise ValueError("Sampling workload manifest mismatch")
        results[percent] = selected
    return results


def select_responses(responses, sample, percent, scopes, *, main=True):
    if percent not in SAMPLE_SIZES: raise ValueError("Explicit sample size 10 or 15 is required")
    scopes = set(scopes)
    if not scopes or scopes - set(DISAGREEMENTS) - {"none"} or ("none" in scopes and len(scopes) > 1):
        raise ValueError("Explicit disagreement scope required: none, binary, ordinal, criterion or their union")
    samples = sample_audit(sample, responses, main=main)
    groups = {k: set() for k in (*DISAGREEMENTS, "manual")}; reasons = defaultdict(list)
    for key, data in responses.items():
        reviews = data["judges"]
        if set(reviews) != {"judge_a", "judge_b"}: raise ValueError("Both independent judge reviews required")
        a, b = (reviews[j] for j in ("judge_a", "judge_b"))
        aa, bb = _aggregate(a), _aggregate(b)
        # Missing/unresolved labels are manual cases, not completed disagreements.
        if aa["binary_label"] is not None and bb["binary_label"] is not None and aa["binary_label"] != bb["binary_label"]: groups["binary"].add(key)
        if aa["label"] != "no status" and bb["label"] != "no status" and aa["label"] != bb["label"]: groups["ordinal"].add(key)
        ca = {c["criterion_id"]: c["status"] for c in a["criterion_evaluations"]}
        cb = {c["criterion_id"]: c["status"] for c in b["criterion_evaluations"]}
        if set(ca) != set(cb): raise ValueError("Judges assessed different criterion sets")
        if ca != cb: groups["criterion"].add(key)
        for slot, review in reviews.items():
            flags = []
            for c in review["criterion_evaluations"]:
                if c["status"] is None: flags.append({"kind": "unresolved_assessment", "criterion_id": c["criterion_id"]})
                if c["manual_review"]: flags.append({"kind": "manual_flag", "criterion_id": c["criterion_id"], "reason_codes": c["manual_review_reasons"]})
            if any(c["status"] is None for c in review["criterion_evaluations"]): flags.append({"kind": "incomplete_review"})
            if review["additional_scientific_errors"]: flags.append({"kind": "additional_scientific_error", "count": len(review["additional_scientific_errors"])})
            if flags:
                groups["manual"].add(key); reasons[key].extend({"judge_slot": slot, **f} for f in flags)
        if key in samples[percent]: reasons[key].append({"kind": "stratified_validation", "sample_percent": percent})
        for scope in DISAGREEMENTS:
            if key in groups[scope] and scope in scopes: reasons[key].append({"kind": "judge_disagreement", "scope": scope})
    selected = samples[percent] | groups["manual"] | set().union(*(groups[s] for s in scopes if s != "none"))
    report = {"sample_percent": percent, "stratified_responses": len(samples[percent]),
              "disagreements": {k: len(groups[k]) for k in DISAGREEMENTS},
              "disagreement_overlaps": {a + "_and_" + b: len(groups[a] & groups[b]) for i, a in enumerate(DISAGREEMENTS) for b in DISAGREEMENTS[i + 1:]},
              "manual_responses": len(groups["manual"]), "selected_responses": len(selected),
              "validation_targeted_overlap": len(samples[percent] & (selected - samples[percent] | groups["manual"] | set().union(*(groups[s] for s in scopes if s != "none")))),
              "scope": sorted(scopes)}
    return selected, reasons, report


def load_main(experiment, imported):
    """Authenticate all six imports, their receipts, sources and exact coverage."""
    experiment, manifest = judge.experiment_data(experiment)
    if manifest["experiment_schema_version"] != "1.1": raise ValueError("Final human generation requires the eligible v1.1 main distribution")
    if len(imported) != 6: raise ValueError("Six main judge imports are required; final generation refused")
    if runtime.digest(rubric.TEMPLATE) != manifest["authoritative_template_sha256"]: raise ValueError("Rubric freeze changed")
    sample = runtime.read_json(experiment / "private/human_validation_sampling.json")
    if sample["dataset_sha256"] != manifest["dataset"]["task_input_set_sha256"]: raise ValueError("Sample/dataset mismatch")
    responses = {}; seen = set(); provenance = []
    catalog = rubric.load_catalog()
    configuration_path = ROOT / 'results/reviews/current_judge_configuration.v1_1.json'
    configuration = runtime.read_json(configuration_path)
    for directory in imported:
        directory = Path(directory)
        m, package, entries, source = judge.verified_import(experiment, directory)
        pid = package["package_id"]
        if pid in seen: raise ValueError("More than one current import for an assigned package")
        seen.add(pid)
        _, _, candidates, references, _ = judge.trusted_package(experiment, pid)
        if runtime.digest(ROOT / 'llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt') != package['files_sha256']['judge_prompt.txt']:
            raise ValueError('Authoritative scientific prompt differs from the issued judge prompt')
        _, report = runtime.inspect_reviews([directory / "validated_reviews.jsonl"], candidates, references, catalog)
        if report["invalid_reviews"] or report["missing_task_ids"] or report["duplicate_task_ids"]: raise ValueError("Main judge import is technically incomplete")
        snapshot = runtime.value_hash({"package_id": pid, "assessment_records": sorted(runtime.value_hash(runtime.read_json(p)) for p in (directory / "raw_returned_outputs/accepted").glob("*.json"))})
        receipt = experiment / "import_history" / (snapshot + ".json")
        if not receipt.is_file(): raise ValueError("Trusted main import receipt missing")
        record = runtime.read_json(receipt)
        if record["import_manifest_sha256"] != runtime.digest(directory / "import_manifest.json") or record["package_id"] != pid: raise ValueError("Main import receipt mismatch")
        metadata = source["execution_metadata"]
        assignment = configuration[package['judge_slot']]
        if str(metadata.get('model')).casefold() != assignment['model'].casefold() or str(metadata.get('reasoning_configuration')).casefold() != assignment['reasoning_effort'].casefold(): raise ValueError("Explicit per-session approved judge assignment metadata required")
        provenance.append({"package_id": pid, "import_manifest_sha256": runtime.digest(directory / "import_manifest.json"), "validated_reviews_sha256": source["validated_reviews_sha256"], "execution_metadata": metadata, "import_directory": str(directory.resolve()), "receipt_sha256": runtime.digest(receipt)})
        alias = package["candidate_alias"]
        for e in entries:
            r = e["validation"]["review"]; ident = r["task_id"]; key = _key(alias, ident)
            response = responses.setdefault(key, {"candidate": candidates[ident], "reference": references[ident], "judges": {}, "identity": {"candidate_alias": alias, "candidate_model": manifest["candidates"][alias]["model"], "original_run": manifest["candidates"][alias]["experiment_id"], "original_task_id": ident, "master_workbook": manifest["candidates"][alias]["master_workbook"], "stored_answer_correctness": manifest["candidates"][alias]["stored_answer_correctness"][ident]}})
            if package["judge_slot"] in response["judges"]: raise ValueError("Duplicate judge assessment")
            response["judges"][package["judge_slot"]] = r
    expected = {"judge_" + j + "_candidate_" + n for j in ("a", "b") for n in ("01", "02", "03")}
    if seen != expected or len(responses) != 352: raise ValueError("All six assigned main packages and 352 eligible responses are required")
    # Restore original response provenance privately, without inferring an ID.
    source_records = {}
    master_locations = {}
    for alias, meta in manifest["candidates"].items():
        if runtime.digest(ROOT / meta['master_workbook']) != meta['master_workbook_sha256']:
            raise ValueError('Original master workbook differs from the frozen source')
        master = rubric.workbook_source(ROOT / meta['master_workbook'])
        for sheet_name in ('Kriterienbewertung A', 'Kriterienbewertung B'):
            cells = master[sheet_name]['cells']
            for addr, ident in cells.items():
                if not addr.startswith('B') or not addr[1:].isdigit() or addr == 'B1': continue
                number = addr[1:]; criterion_id = cells.get('C'+number)
                if criterion_id:
                    destination = master_locations.setdefault(_key(alias, ident), {}).setdefault(sheet_name, {})
                    if criterion_id in destination: raise ValueError('Ambiguous master assessment location')
                    destination[criterion_id] = int(number)
        for relative, sha in meta["source_sha256"].items():
            if runtime.digest(ROOT / relative) != sha: raise ValueError("Original candidate source changed")
        for run in meta["source_run_metadata"]:
            filename = ROOT / run["source_directory"] / "responses.jsonl"
            for line, text in enumerate(filename.read_text().splitlines(), 1):
                if not text.strip(): continue
                response = runtime.strict_json(text)
                key = _key(alias, response["task_id"])
                if key in source_records: raise ValueError("Ambiguous original response association")
                source_records[key] = {"run_id": run["run_id"], "source_file": str(filename.relative_to(ROOT)), "source_file_sha256": runtime.digest(filename), "response_line": line, "task_id": response["task_id"], "response_sha256": runtime.value_hash(response), "public_explanation": response.get("explanation")}
    for key, value in responses.items():
        source = source_records[key]
        if source.pop("public_explanation") != value["candidate"]["explanation"]: raise ValueError("Original explanation association mismatch")
        value["identity"]["original_response_identifier"] = source
        value['identity']['original_master_criterion_rows'] = master_locations[key]
        expected_criteria = {c['id'] for c in catalog['catalogs'][value['candidate']['task_type']]['criteria']}
        if any(set(rows) != expected_criteria for rows in master_locations[key].values()): raise ValueError('Master criterion association is incomplete')
        value['identity']['master_reviewer_destination'] = None
    sample_audit(sample, responses)
    return {"manifest": manifest, "sample": sample, "responses": responses,
            "judge_configuration": {'configuration': configuration, 'sha256': runtime.digest(configuration_path)},
            "source_provenance": provenance, "experiment_manifest_sha256": runtime.digest(experiment / "private/experiment_manifest.json")}


def pseudonymize(context, selected, reasons, assignments, key, overlap=None):
    """Private HMAC key supplies both opaque IDs and reproducible category mixing."""
    if not isinstance(key, bytes) or len(key) < 32: raise ValueError("At least 256 bits of private randomization key required")
    responses = context["responses"]; kinds = {responses[k]["candidate"]["task_type"] for k in selected}
    if not kinds.issubset(assignments) or any(not isinstance(v, str) or not v.strip() for v in assignments.values()): raise ValueError("Every selected task category needs a named primary human reviewer")
    public = []; mapping = {}; groups = defaultdict(list)
    for k in sorted(selected): groups[responses[k]["candidate"]["task_type"]].append(k)
    for kind in rubric.TASKS:
        order = groups[kind]
        rng = random.Random(int.from_bytes(hmac.new(key, ("order/" + kind).encode(), hashlib.sha256).digest(), "big")); rng.shuffle(order)
        for private_key in order:
            d = responses[private_key]
            rid = "HR-" + hmac.new(key, ("primary/" + private_key).encode(), hashlib.sha256).hexdigest()[:32]
            if rid in mapping: raise ValueError("Review-ID collision")
            public.append({"review_id": rid, "candidate": deepcopy(d["candidate"]), "reference": workbook.reference_projection(d["reference"]), "reviewer": assignments[kind]})
            mapping[rid] = {**deepcopy(d["identity"]), "review_id": rid, "response_key": private_key,
                            "task_type": kind, "reviewer": assignments[kind], "assignment": "primary",
                            "sample_membership": {f'{p}_percent': d['candidate']['task_id'] in context['sample']['subsets'][f'{p}_percent'] for p in SAMPLE_SIZES},
                            "selection_reasons": reasons[private_key], "candidate_input_sha256": runtime.value_hash(d["candidate"])}
    secondary = []
    if overlap is not None:
        if overlap.get("enabled") is not True or overlap.get("approved") is not True or overlap.get("independent_distribution_confirmed") is not True: raise ValueError("Overlap requires explicit approval and isolated distribution confirmation")
        chosen = set()
        for item in overlap["responses"]:
            private_key = _key(item["candidate_alias"], item["task_id"]); reviewer = item["secondary_reviewer"]
            if private_key not in selected or private_key in chosen: raise ValueError("Invalid or duplicate predefined overlap response")
            if not isinstance(reviewer, str) or not reviewer.strip() or reviewer in assignments.values(): raise ValueError("Overlap reviewer must have no access role in the shared primary workbook")
            chosen.add(private_key)
            primary_id = next(r for r, v in mapping.items() if v["response_key"] == private_key)
            d = responses[private_key]; rid = "HR-" + hmac.new(key, ("secondary/" + private_key).encode(), hashlib.sha256).hexdigest()[:32]
            mapping[rid] = {**deepcopy(mapping[primary_id]), "review_id": rid, "primary_review_id": primary_id, "reviewer": reviewer, "assignment": "overlap"}
            secondary.append({"review_id": rid, "candidate": deepcopy(d["candidate"]), "reference": workbook.reference_projection(d["reference"]), "reviewer": reviewer})
        if not secondary: raise ValueError("Explicit nonempty overlap selection required")
    return public, secondary, mapping


def generate(experiment, imported, path, private, percent, scopes, assignments, *, approved=False, key=None, overlap=None):
    if not approved: raise ValueError("Researcher approval of sample, disagreement scope and reviewer assignments is required")
    # All gates run before any actual mapping/key/workbook is produced.
    context = load_main(experiment, imported)
    return _generate(context, path, private, percent, scopes, assignments, key=key, overlap=overlap)


def selection_report(experiment, imported, output):
    context = load_main(experiment, imported)
    report = {'not_a_selection_decision': True, 'candidate_response_mappings_included': False, 'configurations': []}
    for percent in SAMPLE_SIZES:
        for scopes in (['none'], ['binary'], ['ordinal'], ['criterion'], list(DISAGREEMENTS)):
            _, _, counts = select_responses(context['responses'], context['sample'], percent, scopes)
            report['configurations'].append(counts)
    runtime.write_json(output, report)
    return report


def _generate(context, path, private, percent, scopes, assignments, *, key=None, overlap=None, main=True):
    """Internal fixture seam; CLI has no synthetic/bypass/failure-override switch."""
    path, private = Path(path).resolve(), Path(private).resolve()
    if path.exists() or private.exists(): raise FileExistsError("Human artifacts are immutable; choose new destinations")
    if path.is_relative_to(private) or private == path.parent: raise ValueError("Private artifacts must be separate from the shared workbook")
    selected, reasons, report = select_responses(context["responses"], context["sample"], percent, scopes, main=main)
    key = secrets.token_bytes(32) if key is None else key
    public, secondary, mapping = pseudonymize(context, selected, reasons, assignments, key, overlap)
    if secondary and path.with_name("Human_Review_Overlap.xlsm").exists(): raise FileExistsError("Overlap output exists")
    reference_paths = [path.with_name(path.stem+'_References.html')]
    if secondary: reference_paths.append(path.with_name('Human_Review_Overlap_References.html'))
    if any(p.exists() for p in reference_paths): raise FileExistsError('Blinded scientific reference output exists')
    catalog = rubric.load_catalog()
    prompt = (ROOT / "llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt").read_text()
    private.mkdir(parents=True)
    results = {}; snapshots = {}
    for assignment, rows, output in [("primary", public, path), *([("overlap", secondary, path.with_name("Human_Review_Overlap.xlsm"))] if secondary else [])]:
        info = workbook.build_workbook(output, rows, catalog, prompt)
        reference = workbook.build_references(output.with_name(output.stem+'_References.html'), rows)
        reference_copy = assignment+'_references.html'
        shutil.copyfile(output.with_name(reference['file']), private/reference_copy)
        for rid, loc in info["locations"].items(): mapping[rid]["assessment_location"] = {"sheet": "Kriterienbewertung A", **loc}
        issued = private / (assignment + ".xlsm"); shutil.copyfile(output, issued)
        snapshots[assignment] = {r["review_id"]: r for r in rows}
        results[assignment] = {"workbook_sha256": runtime.digest(output), "issued_file": issued.name, "locations": info["locations"], "criterion_rows": info["criterion_rows"],
                               'scientific_reference':reference,'issued_reference_file':reference_copy}
    runtime.write_json(private / "human_review_mapping.json", {"schema_version": VERSION, "entries": mapping})
    runtime.write_json(private / "scientific_inputs.json", snapshots)
    runtime.write_json(private / "judge_assessments.json", {k: {slot: {"review": review, **_aggregate(review)} for slot, review in v["judges"].items()} for k, v in context["responses"].items() if k in selected})
    manifest = {"schema_version": VERSION, 'workbook_layout_version':workbook.LAYOUT_VERSION, "sample_percent": percent, "disagreement_scope": sorted(scopes),
                "researcher_decisions_approved": True, "selection_summary": report, "reviewer_assignments": assignments,
                "randomization": {"algorithm": "HMAC-SHA256 IDs and per-category Python Random shuffle", "private_key_hex": key.hex(), "python_version": sys.version},
                "dataset": context["manifest"]["dataset"], "rubric_version": catalog["version"], "template_sha256": runtime.digest(rubric.TEMPLATE),
                "sampling_manifest_sha256": context['manifest'].get('sampling_manifest_sha256', runtime.value_hash(context['sample'])),
                "rubric_sha256": runtime.digest(rubric.CATALOG_FILE), "scientific_prompt_sha256": runtime.digest(ROOT / "llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt"),
                "source_provenance": context["source_provenance"], "experiment_manifest_sha256": context["experiment_manifest_sha256"],
                "judge_configuration": context.get('judge_configuration', {'synthetic_fixture': True}),
                "implementation_sha256": {p: runtime.digest(ROOT / p) for p in IMPLEMENTATION},
                "files_sha256": {"human_review_mapping.json": runtime.digest(private / "human_review_mapping.json"), "scientific_inputs.json": runtime.digest(private / "scientific_inputs.json"), "judge_assessments.json": runtime.digest(private / "judge_assessments.json"),
                                 **{name:runtime.digest(private/name) for v in results.values() for name in (v['issued_file'],v['issued_reference_file'])}},
                "assignments": results, "organizational_self_blinding_only": True, "native_excel_verified": False,
                "human_assessments_are_adjudicated_ground_truth": False}
    validate_private_schema('mapping', runtime.read_json(private / 'human_review_mapping.json'))
    validate_private_schema('manifest', manifest)
    runtime.write_json(private / "human_review_manifest.json", manifest)
    return {**report, "criterion_rows": results["primary"]["criterion_rows"], "overlap_enabled": bool(secondary), "native_excel_verified": False}


def _private(private):
    private = Path(private); manifest = runtime.read_json(private / "human_review_manifest.json")
    validate_private_schema('manifest', manifest)
    if manifest["schema_version"] != VERSION: raise ValueError("Unsupported human review manifest")
    if manifest.get('workbook_layout_version') != workbook.LAYOUT_VERSION:
        raise ValueError('Legacy human workbook layout requires its pinned original implementation; never silently migrate assessments')
    for name, digest in manifest["files_sha256"].items():
        p = private / name
        if not p.resolve().is_relative_to(private.resolve()) or runtime.digest(p) != digest: raise ValueError("Private human provenance changed")
    if manifest["template_sha256"] != runtime.digest(rubric.TEMPLATE) or manifest["rubric_sha256"] != runtime.digest(rubric.CATALOG_FILE): raise ValueError("Human rubric source changed")
    if manifest['scientific_prompt_sha256'] != runtime.digest(ROOT / 'llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt'): raise ValueError('Human scientific prompt changed')
    if set(manifest['implementation_sha256']) != set(IMPLEMENTATION) or any(runtime.digest(ROOT / p) != sha for p, sha in manifest['implementation_sha256'].items()): raise ValueError('Human validation implementation changed; explicit version handling required')
    mapping_document = runtime.read_json(private / "human_review_mapping.json")
    validate_private_schema('mapping', mapping_document)
    mapping = mapping_document['entries']
    if len(mapping) != len(set(mapping)) or any(rid != m["review_id"] for rid, m in mapping.items()): raise ValueError("Human mapping identity mismatch")
    snapshots = runtime.read_json(private / "scientific_inputs.json")
    expected = {rid for a in manifest['assignments'].values() for rid in a['locations']}
    if set(mapping) != expected or len(expected) != sum(len(a['locations']) for a in manifest['assignments'].values()): raise ValueError('Missing or duplicate human assignment mapping')
    for assignment, meta in manifest['assignments'].items():
        if set(snapshots[assignment]) != set(meta['locations']): raise ValueError('Scientific input coverage differs from mapping')
        for rid, pub in snapshots[assignment].items():
            m = mapping[rid]
            if m['assignment'] != assignment or m['reviewer'] != pub['reviewer'] or m['original_task_id'] != pub['candidate']['task_id'] or m['candidate_input_sha256'] != runtime.value_hash(pub['candidate']): raise ValueError('Human mapping association mismatch')
    return private, manifest, mapping, snapshots


def import_workbook(private, submitted, output, *, assignment="primary", finalized=False):
    if not finalized: raise ValueError("Explicit independent human assessment finalization required before import")
    private, manifest, mapping, snapshots = _private(private)
    if assignment not in manifest["assignments"]: raise ValueError("Human assignment does not exist")
    output = Path(output)
    if output.exists(): raise FileExistsError("Human import destination exists")
    meta = manifest["assignments"][assignment]; locations = meta["locations"]
    actual = workbook.verify_submission(submitted, private / meta["issued_file"], locations)
    cells = actual["Kriterienbewertung A"]["cells"]; main_cells = actual["Aufgaben & Antworten"]["cells"]
    catalog = rubric.load_catalog(); records = []; errors = []
    for rid, loc in locations.items():
        pub = snapshots[assignment][rid]; candidate = deepcopy(pub["candidate"]); reference = deepcopy(pub["reference"])
        candidate["task_id"] = rid; reference["task_id"] = rid
        items = []
        for n in range(loc["criterion_first"], loc["criterion_last"] + 1):
            get = lambda col: cells.get(col + str(n), "")
            items.append({"criterion_id": get("C"), "dimension": get("D"), "description": get("E"), "applicability": get("F"),
                          "status": get("G") or None, "justification": get("H"), "evidence_quote": get("I"),
                          "checked": get("J"), "reviewer_note": get("K")})
        try:
            for item in items:
                item.update(human_notes.criterion_fields(item['status'],item['checked'],item['reviewer_note'],
                            item['dimension'],reference['task_applicability'][item['criterion_id']]))
            task_note = main_cells.get('I'+str(loc['task_row']),'')
            extra = human_notes.task_fields(task_note)
            workflow_status = main_cells.get('G'+str(loc['task_row']),'')
            if workflow_status not in ('open','in progress','reviewed'): raise ValueError('Invalid human review workflow status')
            review = {"review_schema_version": runtime.SCHEMA_VERSION, "rubric_version": "2.0", "task_id": rid,
                      "task_type": candidate["task_type"], "criterion_evaluations": items, **extra}
            checked = runtime.validate_review(review, candidate, reference, catalog)
            records.append({"human_schema_version": VERSION, "review_id": rid, "assignment": assignment, "reviewer": mapping[rid]["reviewer"],
                            "review": checked["review"], "complete": checked["complete"], "manual_review_flags": checked["manual_review_flags"],
                            **_aggregate(review), "independent_assessment": True,
                            'task_reviewer_note':task_note,'review_workflow_status':workflow_status,
                            "independence_basis": "researcher finalization assertion", "reviewer_identity_basis": "configured assignment, not independently authenticated", "adjudicated": False})
        except (ValueError, TypeError, KeyError) as e:
            errors.append({"review_id": rid, "error": str(e), "unmodified_criterion_records": items})
    snapshot = runtime.value_hash({"manifest_sha256": runtime.digest(private / "human_review_manifest.json"), "assignment": assignment, "records": records, "errors": errors})
    ledger = private / "import_history"; ledger.mkdir(exist_ok=True)
    receipt = ledger / (snapshot[:16] + ".json")
    if receipt.exists(): raise ValueError("Duplicate human assessment snapshot; prior import preserved")
    # Exclusive receipt also serializes same-snapshot imports from concurrent writers.
    with receipt.open("x", encoding="utf-8") as f:
        f.write(runtime.canonical({"snapshot_sha256": snapshot, "output": str(output.resolve()), "state": "reserved"}))
    output.mkdir(parents=True)
    shutil.copyfile(submitted, output / "submitted.xlsm")
    runtime.write_jsonl(output / "human_reviews.jsonl", records)
    runtime.write_jsonl(output / "invalid_records.jsonl", errors)
    report = {"expected_reviews": len(locations), "valid_reviews": len(records), "complete_reviews": sum(r["complete"] for r in records),
              "incomplete_reviews": sum(not r["complete"] for r in records), "invalid_reviews": len(errors), "missing_review_ids": [e["review_id"] for e in errors],
              "duplicate_review_ids": [], "unblinded": False, "scientific_truth_validated": False}
    runtime.write_json(output / "validation_report.json", report)
    runtime.write_json(output / "import_manifest.json", {"schema_version": VERSION, "private_manifest_sha256": runtime.digest(private / "human_review_manifest.json"),
        "assessment_snapshot_sha256": snapshot, "assignment": assignment, "finalization_confirmed": True,
        "files_sha256": {n: runtime.digest(output / n) for n in ("submitted.xlsm", "human_reviews.jsonl", "invalid_records.jsonl", "validation_report.json")}})
    runtime.write_json(ledger / (snapshot[:16]+'.done.json'), {'snapshot_sha256': snapshot, 'import_manifest_sha256': runtime.digest(output / 'import_manifest.json')})
    return report


def unblind(private, imported, output, *, authorized=False):
    if not authorized: raise ValueError("Explicit researcher authorization is required for unblinding")
    private, manifest, mapping, snapshots = _private(private)
    imported = Path(imported); provenance = runtime.read_json(imported / "import_manifest.json")
    if provenance["private_manifest_sha256"] != runtime.digest(private / "human_review_manifest.json"): raise ValueError("Human import belongs to a different private mapping")
    receipt = private / 'import_history' / (provenance['assessment_snapshot_sha256'][:16]+'.json')
    if not receipt.is_file() or runtime.read_json(receipt)['snapshot_sha256'] != provenance['assessment_snapshot_sha256']: raise ValueError('Human trusted import receipt missing')
    done = private / 'import_history' / (provenance['assessment_snapshot_sha256'][:16]+'.done.json')
    if not done.is_file() or runtime.read_json(done)['import_manifest_sha256'] != runtime.digest(imported / 'import_manifest.json'): raise ValueError('Human import did not complete or its manifest changed')
    for name, sha in provenance["files_sha256"].items():
        p = imported / name
        if not p.resolve().is_relative_to(imported.resolve()) or runtime.digest(p) != sha: raise ValueError("Human import changed")
    validation_report = runtime.read_json(imported / 'validation_report.json')
    if validation_report['invalid_reviews'] or validation_report['missing_review_ids'] or validation_report['duplicate_review_ids']: raise ValueError('Technical validation errors must be resolved before unblinding')
    output = Path(output)
    if output.exists(): raise FileExistsError("Unblinding output exists")
    rows = []; validation = []; targeted = []; matched = []
    judge_assessments = runtime.read_json(private / 'judge_assessments.json')
    for row in runtime.jsonl(imported / "human_reviews.jsonl"):
        identity = mapping[row["review_id"]]
        restored = {**deepcopy(row), "association": identity, "unblinding_authorized": True}
        restored['review']['task_id'] = identity['original_task_id']
        rows.append(restored)
        reasons = identity["selection_reasons"]
        in_sample = any(r["kind"] == "stratified_validation" for r in reasons)
        in_targeted = any(r["kind"] != "stratified_validation" for r in reasons)
        if in_sample: validation.append(restored)
        if in_targeted: targeted.append(restored)
        matched.append({**restored, "validation_sample_member": in_sample, "targeted_member": in_targeted,
                        "analysis_join_key": identity["response_key"], "human_role": identity["assignment"],
                        "judge_classifications": judge_assessments[identity['response_key']],
                        "judge_source_provenance": manifest["source_provenance"], "not_adjudicated_ground_truth": True})
    output.mkdir(parents=True)
    for name, values in (("human_assessments.jsonl", rows), ("validation_population.jsonl", validation), ("targeted_population.jsonl", targeted), ("matched_assessments.jsonl", matched)):
        runtime.write_jsonl(output / name, values)
    # Same A:K handoff contract as judge exports, with original IDs restored.
    excel = []; row_bindings = []
    for r in rows:
        for c in r["review"]["criterion_evaluations"]:
            excel.append([r["review"]["task_type"], r["association"]["original_task_id"], c["criterion_id"], c["dimension"], c["description"], c["applicability"], c["status"], c["justification"], c["evidence_quote"], c["checked"], c["reviewer_note"]])
            row_bindings.append({'data_row_index': len(excel)-1, 'review_id': r['review_id'], 'reviewer': r['reviewer'],
                'response_key': r['association']['response_key'], 'candidate_alias': r['association']['candidate_alias'],
                'task_id': r['association']['original_task_id'], 'criterion_id': c['criterion_id'],
                'master_workbook': r['association']['master_workbook'],
                'master_rows_by_sheet': {s: rows[c['criterion_id']] for s, rows in r['association'].get('original_master_criterion_rows', {}).items()},
                'destination_reviewer_sheet': None})
    runtime.write_json(output / "worksheet_rows.json", {"sheet_columns": "A:K", "rows": excel, "master_workbooks_unchanged": True,
        "row_associations": row_bindings, 'row_index_basis': 'zero-based index into rows; choose destination sheet explicitly'})
    runtime.write_json(output / "unblinding_manifest.json", {"schema_version": VERSION, "authorized": True, "human_import_manifest_sha256": runtime.digest(imported / "import_manifest.json"),
        "validation_sample_and_targeted_populations_separate": True, "human_is_adjudicated_ground_truth": False, "scientific_metrics_calculated": False})
    return {"unblinded_reviews": len(rows), "validation_population": len(validation), "targeted_population": len(targeted), "master_workbooks_changed": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); sub = p.add_subparsers(dest="command", required=True)
    g = sub.add_parser("generate"); g.add_argument("--experiment", type=Path, required=True); g.add_argument("--imported", type=Path, nargs="+", required=True)
    g.add_argument("--sample-percent", type=int, choices=(10, 15), required=True); g.add_argument("--disagreement-scope", choices=(*DISAGREEMENTS, "none"), nargs="+", required=True)
    g.add_argument("--assignments", type=Path, required=True); g.add_argument("--decisions-approved", action="store_true")
    g.add_argument("--workbook", type=Path, default=Path("results/reviews/Human_Review.xlsm")); g.add_argument("--private", type=Path, default=Path("results/reviews/private/human"))
    g.add_argument("--overlap", type=Path); g.add_argument("--key-file", type=Path)
    s = sub.add_parser('selection-report'); s.add_argument('--experiment', type=Path, required=True); s.add_argument('--imported', type=Path, nargs='+', required=True); s.add_argument('--output', type=Path, required=True)
    i = sub.add_parser("import"); i.add_argument("--private", type=Path, required=True); i.add_argument("--workbook", type=Path, required=True); i.add_argument("--output", type=Path, required=True); i.add_argument("--assignment", choices=("primary", "overlap"), default="primary"); i.add_argument("--finalized", action="store_true")
    u = sub.add_parser("unblind"); u.add_argument("--private", type=Path, required=True); u.add_argument("--imported", type=Path, required=True); u.add_argument("--output", type=Path, required=True); u.add_argument("--authorized", action="store_true")
    sub.add_parser("template-audit")
    a = p.parse_args(argv)
    if a.command == 'selection-report': result = selection_report(a.experiment, a.imported, a.output)
    elif a.command == "generate":
        result = generate(a.experiment, a.imported, a.workbook, a.private, a.sample_percent, a.disagreement_scope, runtime.read_json(a.assignments), approved=a.decisions_approved,
                          key=bytes.fromhex(a.key_file.read_text().strip()) if a.key_file else None, overlap=runtime.read_json(a.overlap) if a.overlap else None)
    elif a.command == "import": result = import_workbook(a.private, a.workbook, a.output, assignment=a.assignment, finalized=a.finalized)
    elif a.command == "unblind": result = unblind(a.private, a.imported, a.output, authorized=a.authorized)
    else: result = workbook.template_audit()
    print(runtime.canonical(result))


if __name__ == "__main__": main()

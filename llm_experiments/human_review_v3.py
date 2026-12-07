"""Consolidation-aware loader of frozen inputs and immutable execution evidence.

The v1 and v2 loaders stay byte-identical for existing pinned evidence. This
loader retains its private/package/source/sample/receipt/assessment gates and
uses a separately validated configuration resolution in memory. Generation
still requires explicit researcher decisions; no inference or imports occur.
"""
import argparse
from pathlib import Path

from . import human_review as original
from . import execution_confirmations as confirmations
from .review_consolidation import original_master

ROOT = original.ROOT
rubric = original.rubric
judge = original.judge
runtime = original.runtime
_key = original._key
sample_audit = original.sample_audit

def load_main(experiment, imported, *, execution_index):
    """Versioned context loader; all v1 technical/scientific gates are retained."""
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
    import_paths = {}
    for directory in imported:
        provenance_path = Path(directory) / 'import_manifest.json'
        pid = runtime.read_json(provenance_path)['package_id']
        if pid in import_paths:
            raise ValueError('More than one current import for an assigned package')
        import_paths[pid] = provenance_path
    supplementary = confirmations.resolve(ROOT, execution_index, import_paths)
    if not supplementary['configuration_gate_satisfied']:
        raise ValueError('Supplementary per-session configuration missing: ' + ', '.join(supplementary['pending']))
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
        metadata = supplementary["settings"][pid]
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
        # After authorized consolidation, require the registered current bytes
        # and the exact frozen original in its immutable backup. Never rebind
        # the experiment freeze to the new scientific assessment workbook.
        master = rubric.workbook_source(original_master(ROOT, meta))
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



def check(experiment, imported, execution_index):
    context = load_main(experiment, imported, execution_index=execution_index)
    return {'trusted_assignments': len(context['source_provenance']),
            'eligible_responses': len(context['responses']),
            'supplementary_configuration_gate': 'satisfied',
            'independent_full_execution_verification': False,
            'final_experimental_acceptance': False, 'human_package_generated': False,
            'native_excel_and_researcher_decision_gates_remain_required': True}


def generate(experiment, imported, path, private, percent, scopes, assignments, *,
             execution_index, approved=False, key=None, overlap=None):
    if not approved:
        raise ValueError('Researcher approval of sample, disagreement scope and reviewer assignments is required')
    context = load_main(experiment, imported, execution_index=execution_index)
    return original._generate(context, path, private, percent, scopes, assignments,
                              key=key, overlap=overlap)


def main(argv=None):
    # A read-only gate check is the only CLI operation in this acceptance task.
    # No command-line generation or implicit policy/default reviewer is added.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', type=Path, required=True)
    parser.add_argument('--imported', type=Path, nargs='+', required=True)
    parser.add_argument('--execution-index', type=Path, required=True)
    args = parser.parse_args(argv)
    print(runtime.canonical(check(args.experiment, args.imported, args.execution_index)))


if __name__ == '__main__':
    main()

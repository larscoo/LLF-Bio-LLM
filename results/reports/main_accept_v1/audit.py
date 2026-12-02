"""Read-only six-import audit and blinded counts; no generation or import.

Run from the repository root with a fresh --output directory. Identifiable
scientific records exist only in memory. Output contains counts and provenance.
"""
import argparse
from collections import Counter
import csv
from itertools import combinations
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import human_review as human
from llm_experiments import judge_handoff as handoff
from llm_experiments import judge_import as judge
from llm_experiments import judge_review_runtime as rt

EXPERIMENT = ROOT / 'results/reviews/rubric_v2_standalone_v1_1'
EXPECTED = {'01': (140, 920, [10]*14), '02': (133, 870, [10]*13+[3]),
            '03': (79, 500, [10]*7+[9])}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def binding(path):
    path = Path(path)
    return {'path': str(path.relative_to(ROOT)), 'sha256': rt.digest(path)}


def audit(output):
    output = Path(output)
    require(not output.exists(), 'Choose a fresh output directory')
    experiment, manifest = judge.experiment_data(EXPERIMENT)
    catalog = rubric.load_catalog()
    require(rt.digest(rubric.TEMPLATE) == manifest['authoritative_template_sha256'], 'Template freeze changed')
    require(catalog['source']['sha256'] == manifest['authoritative_template_sha256'], 'Catalog freeze mismatch')
    prompt = ROOT / 'llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt'
    reports = []
    responses = {}
    populations = {}
    source_bindings = []
    # Strict technical checks deliberately precede all workload calculations.
    # The final-generation loader and its configuration/approval gates are not
    # called with overrides, patched, or changed by this counts-only diagnostic.
    for slot in ('a', 'b'):
        for number, (expected, criteria, sizes) in EXPECTED.items():
            pid = f'judge_{slot}_candidate_{number}'
            imported = ROOT / f'results/reviews/imports/j{slot}_{number}'
            view = ROOT / (f'results/reviews/recovery/ja_v1/r/c{number}' if slot == 'a'
                           else f'results/reviews/recovery/jb{number}_v1/h/package')
            _, package, candidates, references, _ = judge.trusted_package(experiment, pid, view)
            _, _, entries, provenance = judge.verified_import(experiment, imported)
            preflight = handoff.preflight(view, experiment=experiment, package_id=pid)
            require(preflight['ready_for_technical_import'] and not preflight['provenance_issues'], 'Preflight failed: '+pid)
            require([b['tasks'] for b in preflight['batches']] == sizes, 'Batch sizes differ: '+pid)
            require(preflight['canonical_task_order_verified'], 'Task order differs: '+pid)
            require(rt.digest(prompt) == package['files_sha256']['judge_prompt.txt'], 'Scientific prompt changed')
            frozen_rubric = rt.read_json(view / 'rubric/rubrics.v2.json') if (view / 'rubric/rubrics.v2.json').exists() else None
            # package_data() authenticates every frozen file, including rubric,
            # methodology, prompt, schema, operational instructions and tools.
            records = rt.jsonl(imported / 'validated_reviews.jsonl')
            require(len(records) == expected == preflight['structurally_valid_reviews'], 'Review coverage differs: '+pid)
            require(sum(len(r['criterion_evaluations']) for r in records) == criteria == preflight['criterion_assessments'], 'Criterion coverage differs: '+pid)
            require(not preflight['missing_task_ids'] and not preflight['duplicate_task_ids'] and not preflight['invalid_reviews'], 'Invalid coverage: '+pid)
            require(not (imported / 'invalid_records.jsonl').read_bytes().strip(), 'Invalid import records retained: '+pid)
            accepted = {rt.read_json(p)['task_id']: rt.read_json(p) for p in (view / 'review_outputs/accepted').glob('*.json')}
            require({r['task_id']: r for r in records} == accepted, 'Canonical/import records differ: '+pid)
            require(handoff.inventory(imported / 'raw_returned_outputs') == handoff.inventory(view / 'review_outputs'), 'Raw persistence differs: '+pid)
            snapshot = rt.value_hash({'package_id': pid, 'assessment_records': sorted(rt.value_hash(r) for r in accepted.values())})
            receipt = experiment / 'import_history' / (snapshot+'.json')
            rec = rt.read_json(receipt)
            require(rec['package_id'] == pid and rec['assessment_snapshot_sha256'] == snapshot and rec['import_manifest_sha256'] == rt.digest(imported / 'import_manifest.json'), 'Import receipt differs: '+pid)
            require(Path(rec['output']).resolve() == imported.resolve(), 'Receipt destination differs: '+pid)
            validation = rt.read_json(imported / 'validation_report.json')
            require(all(validation[k] == preflight[k] for k in handoff.SUMMARY), 'Validation report differs: '+pid)
            aggregations = rt.jsonl(imported / 'aggregations.jsonl')
            require(aggregations == judge.aggregate_import(experiment, imported, None), 'Stored aggregation differs: '+pid)
            require(len(aggregations) == expected and all(not r['confirmed_by_researcher'] for r in aggregations), 'Aggregation confirmation changed: '+pid)
            rows = [[r['task_type'], r['task_id'], c['criterion_id'], c['dimension'], c['description'], c['applicability'], c['status'], c['justification'], c['evidence_quote'], c['checked'], c['reviewer_note']] for r in records for c in r['criterion_evaluations']]
            export = rt.read_json(imported / 'excel_ready/worksheet_rows.json')
            require(export['rows'] == rows and export['sheet_columns'] == 'A:K', 'JSON export differs: '+pid)
            require(len({tuple(row[:3]) for row in rows}) == criteria, 'Duplicate criterion keys: '+pid)
            with (imported / 'excel_ready/worksheet_rows.tsv').open(encoding='utf-8', newline='') as f:
                require(list(csv.reader(f, delimiter='\t')) == [export['headers']]+[['' if v is None else str(v) for v in row] for row in rows], 'TSV export differs: '+pid)
            sidecars = [{'task_id': r['task_id'], 'manual_review': [{'criterion_id': c['criterion_id'], 'reasons': c['manual_review_reasons']} for c in r['criterion_evaluations'] if c['manual_review']], 'additional_scientific_errors': r['additional_scientific_errors'], 'verification_calculations': r['verification_calculations']} for r in records]
            require(rt.jsonl(imported / 'excel_ready/manual_review_and_verification.jsonl') == sidecars, 'Scientific sidecars differ: '+pid)
            em = rt.read_json(imported / 'excel_ready/export_manifest.json')
            require(em['package_id'] == pid and em['rows'] == criteria and em['source_validated_reviews_sha256'] == provenance['validated_reviews_sha256'], 'Export manifest differs: '+pid)
            alias = package['candidate_alias']
            populations[(slot, number)] = set(candidates)
            require(list(candidates) == manifest['candidates'][alias]['eligible_task_ids'], 'Frozen eligible population differs')
            source_bindings.append({'package_id': pid, 'import_manifest': binding(imported / 'import_manifest.json'), 'import_receipt': binding(receipt), 'issued_manifest': binding(experiment / next(p['path'] for p in manifest['packages'] if p['package_id'] == pid) / 'package_manifest.json'), 'assessment_snapshot_sha256': snapshot, 'validated_reviews': binding(imported / 'validated_reviews.jsonl'), 'aggregation': binding(imported / 'aggregations.jsonl'), 'export_manifest': binding(imported / 'excel_ready/export_manifest.json')})
            reports.append({'package_id': pid, 'expected_reviews': expected, 'valid_reviews': len(records), 'complete_reviews': preflight['complete_reviews'], 'incomplete_reviews': preflight['incomplete_reviews'], 'criteria': criteria, 'missing': 0, 'invalid': 0, 'duplicates': 0, 'criterion_key_duplicates': 0, 'batch_sizes': sizes, 'preflight': 'pass', 'trusted_import_receipt': 'pass', 'original_raw_and_canonical_equality': 'pass', 'aggregation': 'pass', 'exports': 'pass'})
            for r in records:
                key = human._key(alias, r['task_id'])
                value = responses.setdefault(key, {'candidate': candidates[r['task_id']], 'reference': references[r['task_id']], 'judges': {}})
                require(value['candidate'] == candidates[r['task_id']] and value['reference'] == references[r['task_id']], 'Judge inputs/reference differ')
                require(package['judge_slot'] not in value['judges'], 'Duplicate judge response')
                value['judges'][package['judge_slot']] = r
    for number in EXPECTED:
        require(populations[('a', number)] == populations[('b', number)], 'Cross-judge eligible populations differ')
        pa = experiment / next(p['path'] for p in manifest['packages'] if p['package_id'] == 'judge_a_candidate_'+number)
        pb = experiment / next(p['path'] for p in manifest['packages'] if p['package_id'] == 'judge_b_candidate_'+number)
        require(rt.read_json(pa/'package_manifest.json')['files_sha256'] == rt.read_json(pb/'package_manifest.json')['files_sha256'], 'Cross-judge frozen content differs')
    require(len(responses) == 352, 'Unique response coverage differs')
    sample = rt.read_json(experiment / 'private/human_validation_sampling.json')
    samples = human.sample_audit(sample, responses)
    groups = {}
    for scope in human.DISAGREEMENTS:
        _, reasons, _ = human.select_responses(responses, sample, 10, [scope])
        groups[scope] = {key for key, why in reasons.items() if any(r['kind'] == 'judge_disagreement' and r['scope'] == scope for r in why)}
    _, reasons, _ = human.select_responses(responses, sample, 10, ['none'])
    reason_groups = {name: {key for key, why in reasons.items() if any(r['kind'] == name for r in why)} for name in ('manual_flag', 'unresolved_assessment', 'incomplete_review', 'additional_scientific_error')}
    groups['manual'] = set().union(*reason_groups.values())
    groups['sample_10'] = samples[10]
    groups['sample_15'] = samples[15]
    def count(keys):
        return {'responses': len(keys), 'criterion_rows': sum(len(responses[k]['reference']['task_applicability']) for k in keys), 'by_task_category': {t: sum(responses[k]['candidate']['task_type'] == t for k in keys) for t in rubric.TASKS}}
    scenarios = []
    policies = [()] + [c for n in range(1, 4) for c in combinations(human.DISAGREEMENTS, n)]
    for policy in policies:
        targeted = groups['manual'] | set().union(*(groups[s] for s in policy))
        s10, _, r10 = human.select_responses(responses, sample, 10, policy or ['none'])
        s15, _, r15 = human.select_responses(responses, sample, 15, policy or ['none'])
        require(s10 == samples[10] | targeted and s15 == samples[15] | targeted and s10 <= s15, 'Selection/incremental mismatch')
        scenarios.append({'policy': list(policy) or ['none'], 'targeted_union': count(targeted), 'with_10_percent': count(s10), 'with_15_percent': count(s15), 'incremental_to_15': count(s15-s10), 'sample_10_targeted_overlap': len(samples[10] & targeted), 'sample_15_targeted_overlap': len(samples[15] & targeted), 'existing_selector_reports_agree': r10['selected_responses'] == len(s10) and r15['selected_responses'] == len(s15)})
    overlaps = {a+'_and_'+b: count(groups[a] & groups[b]) for a,b in combinations(groups, 2)}
    public_counts = {'schema_version': '1.0', 'counts_only': True, 'not_a_selection_decision': True, 'response_identity_or_model_breakdowns_included': False, 'denominator_unique_eligible_responses': 352, 'groups': {g: count(s) for g,s in {**groups, **reason_groups}.items()}, 'disagreement_three_way_overlap': count(set.intersection(*(groups[s] for s in human.DISAGREEMENTS))), 'pairwise_overlaps': overlaps, 'scenarios': scenarios,
        'event_counts': {'criterion_manual_flag_records': sum(c['manual_review'] for d in responses.values() for r in d['judges'].values() for c in r['criterion_evaluations']), 'unresolved_criterion_assessment_records': sum(c['status'] is None for d in responses.values() for r in d['judges'].values() for c in r['criterion_evaluations']), 'additional_scientific_error_records': sum(len(r['additional_scientific_errors']) for d in responses.values() for r in d['judges'].values()), 'differing_paired_criterion_statuses': sum(a['status'] != b['status'] for d in responses.values() for cid in [None] for a,b in [(c, next(x for x in d['judges']['judge_b']['criterion_evaluations'] if x['criterion_id'] == c['criterion_id'])) for c in d['judges']['judge_a']['criterion_evaluations']])},
        'qualification': 'Planning uses existing sample_audit/select_responses on strictly authenticated technical imports. No production loader is overridden, no private response mapping is generated, and session metadata/approval/native Excel gates remain in force.'}
    # Only aggregate counts and hash-bound technical provenance leave memory.
    output.mkdir(parents=True)
    rt.write_json(output/'acceptance.json', {'schema_version': '1.0', 'technical_acceptance': 'passed', 'final_experimental_acceptance': False, 'assignments': reports, 'total_reviews': sum(r['valid_reviews'] for r in reports), 'total_criteria': sum(r['criteria'] for r in reports), 'identical_eligible_populations_per_candidate': True, 'frozen_scientific_content_preserved': True, 'sources': source_bindings, 'experiment_manifest': binding(experiment/'private/experiment_manifest.json'), 'template': binding(rubric.TEMPLATE), 'catalog': binding(rubric.CATALOG_FILE), 'scientific_prompt': binding(prompt), 'audit_implementation': binding(Path(__file__))})
    rt.write_json(output/'workload.json', public_counts)
    print('Six-import technical audit passed; counts-only outputs saved. No individual scientific records disclosed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    audit(parser.parse_args().output)

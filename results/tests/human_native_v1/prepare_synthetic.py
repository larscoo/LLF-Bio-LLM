"""Disposable native Excel acceptance package; synthetic fixtures only.

Run from the repository root. A fresh --output directory can reproduce the
package. This never calls the production final-generation gate or loads real
candidate/judge records, main samples, or response mappings.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import human_review as human, human_workbook as workbook
from llm_experiments import judge_review_runtime as runtime
from tests.test_human_review import fixture, complete_submission


def prepare(output):
    output = Path(output).resolve()
    path = output / 'Human_Review_Synthetic.xlsm'
    private = output / 'synthetic_private'
    if path.exists() or private.exists() or (output / 'verification.json').exists():
        raise FileExistsError('Synthetic acceptance artifacts already exist; choose a fresh directory')
    context = fixture()
    assert not context['source_provenance']
    catalog = rubric.load_catalog()
    for data in context['responses'].values():
        c, ref = data['candidate'], data['reference']
        assert c['task_id'].startswith('synthetic-')
        i = c['input']['number']
        c['question'] = ('SYNTHETIC NATIVE EXCEL ACCEPTANCE TEST\n'
                         f'Category: {c["task_type"]}; synthetic case {i + 1}.\n'
                         'This is a structural workflow fixture, not a biological question.\n'
                         'Assessments and applicability flags are test inputs only.')
        c['explanation'] = ('Synthetic explicit claim for structural tests only.\n'
                            'This disposable response is not a biological or model-evaluation result.')
        # Exercise both relevant and irrelevant conditional criteria, without
        # pretending that structural dummy inputs are biological reference data.
        conditions = {'always': True, 'stop_or_incomplete': i > 0,
                      'incomplete_codon_relevant': i == 2, 'template_strand': i == 1,
                      'overlap': i == 1}
        app = {x['id']: conditions[x['applicability']] for x in catalog['catalogs'][c['task_type']]['criteria']}
        ref['task_applicability'] = app
        ref['reference_evidence'] = {'synthetic_only': True, 'fixture_number': i + 1,
                                     'notice': 'Artificial applicability flags for technical acceptance; no biological gold answer.'}
        for review in data['judges'].values():
            for item in review['criterion_evaluations']:
                applies = app[item['criterion_id']]
                item.update(task_level_applicable=applies, status='Correct' if applies else 'Not applicable',
                            vc_claim_applicability=None if item['dimension'] == 'RE' else 'present' if applies else 'not_task_applicable')
            runtime.validate_review(review, c, ref, catalog)
        data['identity']['candidate_model'] = 'SYNTHETIC_MODEL_' + data['identity']['candidate_alias'][-2:]
        data['identity']['original_run'] = 'SYNTHETIC_NATIVE_ACCEPTANCE_ONLY'
        data['identity']['original_response_identifier']['response_sha256'] = runtime.value_hash(c)
    context['manifest']['dataset']['identifier'] = 'SYNTHETIC_NATIVE_ACCEPTANCE_ONLY'
    assignments = {kind: 'Synthetic reviewer ' + 'ABC'[i % 3] for i, kind in enumerate(rubric.TASKS)}
    key = hashlib.sha256(b'LLF disposable synthetic native acceptance v1; never use this public key for real reviews').digest()
    report = human._generate(context, path, private, 15, ['none'], assignments, key=key)
    manifest = runtime.read_json(private / 'human_review_manifest.json')
    snapshots = runtime.read_json(private / 'scientific_inputs.json')['primary']
    mapping = runtime.read_json(private / 'human_review_mapping.json')['entries']
    assert len(snapshots) == 57
    assert set(v['candidate']['task_type'] for v in snapshots.values()) == set(rubric.TASKS)
    counts = Counter(v['candidate']['task_id'] for v in snapshots.values())
    assert len(counts) == 21 and set(counts.values()).issubset({2, 3})
    assert len({v['candidate_model'] for v in mapping.values()}) == 3
    assert all(v['original_task_id'].startswith('synthetic-') for v in mapping.values())
    cells = workbook.worksheet_cells(path)
    assert not any(cells['Kriterienbewertung A']['cells'].get('G'+str(n), '') for n in range(2, report['criterion_rows']+2))
    workbook.verify_submission(path, private / 'primary.xlsm', manifest['assignments']['primary']['locations'])
    with ZipFile(path) as actual, ZipFile(rubric.TEMPLATE) as source:
        for name in ('xl/vbaProject.bin', 'xl/styles.xml', 'xl/theme/theme1.xml'):
            assert actual.read(name) == source.read(name)
        raw = b'\n'.join(actual.read(n) for n in actual.namelist())
        assert b'SYNTHETIC_MODEL_' not in raw and b'SECRET_MODEL' not in raw
        assert b'macro="KriterienAktualisieren"' not in actual.read('xl/drawings/drawing1.xml')
    # Transport positive control in temporary storage only. The delivered
    # workbook stays entirely unscored; this is not a native Excel round-trip.
    with tempfile.TemporaryDirectory(prefix='synthetic_human_import_') as temporary:
        temporary = Path(temporary)
        temporary_private = temporary / 'synthetic_private'
        shutil.copytree(private, temporary_private)
        complete_submission(temporary_private, temporary / 'completed.xlsm')
        imported = human.import_workbook(temporary_private, temporary / 'completed.xlsm', temporary / 'import', finalized=True)
        assert imported['complete_reviews'] == 57 and imported['invalid_reviews'] == 0
    assert not (private / 'import_history').exists()
    verification = {'synthetic_only': True, 'actual_candidate_or_judge_records_used': False,
                    'production_generation_decisions_selected': False,
                    'native_excel_verified': False, 'workbook': path.name,
                    'workbook_sha256': runtime.digest(path), 'rubric_version': catalog['version'],
                    'generator': 'llm_experiments.human_review._generate (synthetic fixture seam)',
                    'synthetic_configuration_only': {'sample_percent': 15, 'disagreement_scope': ['none']},
                    'responses': 57, 'original_synthetic_tasks': 21, 'synthetic_candidate_identities': 3,
                    'responses_per_original_task': dict(Counter(counts.values())),
                    'criterion_rows': report['criterion_rows'],
                    'responses_by_category': dict(Counter(v['candidate']['task_type'] for v in snapshots.values())),
                    'reviewers': assignments, 'criteria_initially_unscored': True,
                    'all_conditional_applicability_values_exercised': sorted({value for v in snapshots.values() for k,value in v['reference']['task_applicability'].items() if next(c for c in catalog['catalogs'][v['candidate']['task_type']]['criteria'] if c['id']==k)['applicability']!='always'}),
                    'vba_styles_theme_preserved': True,
                    'temporary_synthetic_import_positive_control': imported,
                    'final_human_distribution_or_actual_mapping_created': False}
    runtime.write_json(output / 'verification.json', verification)
    print(runtime.canonical({'synthetic_only': True, 'workbook': str(path), 'responses': 57,
                             'criterion_rows': report['criterion_rows'], 'native_excel_verified': False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent)
    prepare(parser.parse_args().output)

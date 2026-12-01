"""Read-only verification of preserved sources, imports and Excel-ready rows.

Prints a report; never updates scientific records, receipts or saved reports.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from llm_experiments import judge_handoff as handoff, judge_import as importer
from llm_experiments import judge_review_runtime as rt


def main():
    recovery = Path(__file__).resolve().parent
    baseline = rt.read_json(recovery/'baseline.json')
    changes = []
    for relative, old in baseline.items():
        p = ROOT/relative
        if not p.is_file(): changes.append({'path': relative, 'state': 'missing'})
        elif rt.digest(p) != old['sha256'] or p.stat().st_mode != old['mode']:
            changes.append({'path': relative, 'state': 'bytes_or_mode_changed'})
    allowed_changes = {'.gitattributes', 'results/tests/human_native_v1/~$Human_Review_Synthetic.xlsm'}
    assert not [c for c in changes if c['path'] not in allowed_changes], changes
    # The Excel owner/lock file is ephemeral. Its disappearance was observed;
    # this task neither removes it nor attributes its disappearance to an actor.
    preservation = rt.read_json(recovery/'preservation.json')
    source = ROOT/preservation['original_source']
    assert handoff.inventory(source) == {k:v['sha256'] for k,v in preservation['files'].items()}
    archive = recovery/preservation['archive']
    assert rt.digest(archive) == preservation['archive_sha256']
    with ZipFile(archive) as z:
        assert set(z.namelist()) == set(preservation['files'])
        assert all(hashlib.sha256(z.read(n)).hexdigest() == preservation['files'][n]['sha256'] for n in z.namelist())
    experiment = ROOT/'results/reviews/rubric_v2_standalone_v1_1'
    results = {}
    for n, reviews, criteria in (('01',140,920),('02',133,870),('03',79,500)):
        view = recovery/'r'/('c'+n)
        check = handoff.preflight(view,experiment=experiment,package_id='judge_a_candidate_'+n)
        assert check == rt.read_json(recovery/('c'+n+'_preflight.json'))
        assert check['ready_for_technical_import'] and check['complete_reviews'] == reviews
        assert check['criterion_assessments'] == criteria
        original = {rt.read_json(p)['task_id']:p.read_bytes() for p in (source/('candidate_'+n)/'review_outputs/accepted').glob('*.json')}
        current = {rt.read_json(p)['task_id']:p.read_bytes() for p in (view/'review_outputs/accepted').glob('*.json')}
        assert current == original
        imported = ROOT/'results/reviews/imports'/('ja_'+n)
        importer.verified_import(experiment, imported)
        records = rt.jsonl(imported/'validated_reviews.jsonl')
        assert {r['task_id']:r for r in records} == {k:json.loads(v) for k,v in original.items()}
        aggregations = rt.jsonl(imported/'aggregations.jsonl')
        assert aggregations == importer.aggregate_import(experiment, imported, None)
        assert len(aggregations) == reviews and all(not a['confirmed_by_researcher'] for a in aggregations)
        metadata = rt.read_json(imported/'import_manifest.json')
        assert not metadata['execution_metadata_complete']
        assert metadata['execution_metadata']['model'] is None
        assert metadata['execution_metadata']['reasoning_configuration'] is None
        exported = rt.read_json(imported/'excel_ready/worksheet_rows.json')
        expected = [[r['task_type'],r['task_id'],c['criterion_id'],c['dimension'],c['description'],
                     c['applicability'],c['status'],c['justification'],c['evidence_quote'],c['checked'],c['reviewer_note']]
                    for r in records for c in r['criterion_evaluations']]
        assert exported['rows'] == expected and len(expected) == criteria
        with (imported/'excel_ready/worksheet_rows.tsv').open(encoding='utf-8',newline='') as f:
            tabular = list(csv.reader(f,delimiter='\t'))
        assert tabular == [exported['headers']] + [[str(v) if v is not None else '' for v in row] for row in expected]
        assert not (imported/'invalid_records.jsonl').read_bytes()
        results['candidate_'+n] = {'reviews':reviews,'criteria':criteria,'technical_preflight':True,
                                  'scientific_records_and_exports_identical':True,'aggregation_reproduced':True,
                                  'actual_execution_confirmation':'pending'}
    paths = [str(p.relative_to(ROOT)) for base in (recovery,ROOT/'results/reviews/imports',experiment/'import_history')
             for p in base.rglob('*') if p.is_file()]
    for name in paths:
        for component in Path(name).parts:
            assert not re.search(r'[<>:"\\|?*\x00-\x1f]',component) and not component.endswith((' ','.')),name
            assert not re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?',component,re.I),name
        assert len(name) <= 150,name
    assert len({p.casefold() for p in paths}) == len(paths)
    diff = subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True)
    assert diff.returncode == 0,diff.stdout+diff.stderr
    assert not (ROOT/'results/reviews/Human_Review.xlsm').exists()
    assert not (ROOT/'results/reviews/private/human').exists()
    print(json.dumps({'baseline_files':len(baseline),'observed_baseline_differences':changes,
        'ephemeral_lock_note':'Baseline Excel owner file no longer exists; no recovery action removed or recreated it; actor unverified.',
        'all_other_existing_files_hash_and_mode_unchanged':True,'original_return_archive_and_source_verified':True,
        'archive_files':len(preservation['files']),'candidates':results,'git_diff_check':'pass',
        'new_artifact_paths_checked':len(paths),'maximum_relative_path_length':max(map(len,paths)),
        'windows_safe_new_names':True,'full_windows_checkout_path_note':'Maximum supported checkout prefix depends on the machine; prefer short external workspaces and ZIP transport.',
        'final_human_workbook_or_mapping_created':False},indent=2))


if __name__ == '__main__': main()

"""Read-only Judge B candidate_02 verification; no scientific results printed.

Does not rerun inference, import, mutate receipts, change records or write files.
"""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
from llm_experiments import judge_handoff as handoff,judge_import as importer,judge_review_runtime as rt


def main():
    evidence=Path(__file__).resolve().parent
    preservation=rt.read_json(evidence/'preservation.json')
    relocation=rt.read_json(evidence/'relocation.json')
    source=ROOT/preservation['active_return']
    source_expected={n:h for n,h in preservation['original_preservation']['files_sha256'].items() if n!='judge_b_candidate_02.zip'}
    assert handoff.inventory(source)==source_expected
    assert not (ROOT/relocation['original_path']).exists()
    assert rt.digest(ROOT/relocation['destination'])==relocation['sha256_before']==relocation['sha256_after']
    archive=evidence/'original_return.zip'
    assert rt.digest(archive)==preservation['original_preservation']['archive_sha256']
    with ZipFile(archive) as z:
        original=preservation['original_preservation']['files_sha256']
        assert set(z.namelist())==set(original)
        assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in original.items())
    experiment=ROOT/'results/reviews/rubric_v2_standalone_v1_1'
    view=evidence/'h/package'
    pm=rt.read_json(view/'package_manifest.json')
    for name in ('package_manifest.json',*pm['files_sha256']):assert (view/name).read_bytes()==(source/name).read_bytes()
    assert handoff.inventory(view/'review_outputs')==handoff.inventory(source/'review_outputs')
    report=handoff.preflight(view,experiment=experiment,package_id='judge_b_candidate_02')
    assert report==rt.read_json(evidence/'preflight.json')
    assert report['ready_for_technical_import'] and report['structurally_valid_reviews']==report['complete_reviews']==133
    assert report['criterion_assessments']==870 and report['incomplete_reviews']==report['invalid_reviews']==0
    assert not report['missing_task_ids'] and not report['duplicate_task_ids']
    assert [b['tasks'] for b in report['batches']]==[10]*13+[3]
    issued_archive=evidence/'h/original.zip'
    prepared=rt.read_json(evidence/'h/handoff.json')
    assert rt.digest(issued_archive)==prepared['original_preservation']['archive_sha256']
    with ZipFile(issued_archive) as z:
        assert set(z.namelist())==set(source_expected)
        assert all(hashlib.sha256(z.read(n)).hexdigest()==sha for n,sha in source_expected.items())
    imported=ROOT/'results/reviews/imports/jb_02'
    importer.verified_import(experiment,imported)
    records=rt.jsonl(imported/'validated_reviews.jsonl')
    accepted={rt.read_json(p)['task_id']:rt.read_json(p) for p in (source/'review_outputs/accepted').glob('*.json')}
    assert {r['task_id']:r for r in records}==accepted
    assert handoff.inventory(imported/'raw_returned_outputs')==handoff.inventory(source/'review_outputs')
    assert not (imported/'invalid_records.jsonl').read_bytes()
    actual=rt.jsonl(imported/'aggregations.jsonl')
    assert actual==importer.aggregate_import(experiment,imported,None)
    assert len(actual)==133 and all(not r['confirmed_by_researcher'] for r in actual)
    exported=rt.read_json(imported/'excel_ready/worksheet_rows.json')
    expected=[[r['task_type'],r['task_id'],c['criterion_id'],c['dimension'],c['description'],c['applicability'],
               c['status'],c['justification'],c['evidence_quote'],c['checked'],c['reviewer_note']]
              for r in records for c in r['criterion_evaluations']]
    assert exported['rows']==expected and len(expected)==870
    assert len({(r[0],r[1],r[2]) for r in expected})==870
    with (imported/'excel_ready/worksheet_rows.tsv').open(encoding='utf-8',newline='') as f:
        assert list(csv.reader(f,delimiter='\t'))==[exported['headers']]+[[str(v) if v is not None else '' for v in row] for row in expected]
    sidecars=rt.jsonl(imported/'excel_ready/manual_review_and_verification.jsonl')
    assert sidecars==[{'task_id':r['task_id'],'manual_review':[{'criterion_id':c['criterion_id'],'reasons':c['manual_review_reasons']} for c in r['criterion_evaluations'] if c['manual_review']],
                      'additional_scientific_errors':r['additional_scientific_errors'],'verification_calculations':r['verification_calculations']} for r in records]
    provenance=rt.read_json(imported/'import_manifest.json')
    assert provenance['execution_metadata']['model'] is None and provenance['execution_metadata']['reasoning_configuration'] is None
    assert not provenance['execution_metadata_complete']
    baseline=rt.read_json(evidence/'resume_baseline.json')
    assert all(rt.digest(ROOT/n)==h for n,h in baseline['tracked_files_sha256'].items())
    ledger=handoff.inventory(experiment/'import_history')
    before=baseline['existing_import_ledger_sha256']
    assert all(ledger.get(n)==h for n,h in before.items()) and len(ledger)==len(before)+1
    check=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True)
    assert check.returncode==0
    print(rt.canonical({'package_id':'judge_b_candidate_02','reviews':133,'criteria':870,
        'preflight':'pass','original_evidence_and_scientific_records_unchanged':True,
        'raw_archive_hashes_and_persistence':'pass','import_matches_canonical_records':True,
        'aggregation_reproduced_without_disclosing_results':True,'json_tsv_and_sidecars_match':True,
        'existing_ledger_entries_and_all_preexisting_tracked_files_unchanged':True,
        'actual_execution_confirmation':'pending','git_diff_check':'pass'}))


if __name__=='__main__':main()

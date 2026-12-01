"""Repeatable, synthetic-only native import and positive-control acceptance.

Never changes the manually edited workbook or its issued private metadata.
Use a fresh --output destination. No main judge assessments are loaded.
"""
import argparse
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from llm_experiments import human_review as human, human_workbook as workbook, human_extension as extension
from llm_experiments import judge_review_runtime as rt
from dataset_pipeline import rubric_v20 as rubric
from tests.test_human_review import fixture,complete_submission,edit_cells


def rejection(fn,contains):
    try:fn()
    except ValueError as e:
        if contains not in str(e):raise
        return str(e)
    raise AssertionError('Expected protection was not enforced')


def run(output):
    output=Path(output).resolve()
    if output.exists():raise FileExistsError('Acceptance output already exists')
    source=ROOT/'results/tests/human_native_v2'
    native=source/'Human_Review_Synthetic_Completed.xlsm';private=source/'synthetic_private'
    before=rt.digest(native);_,manifest,mapping,_=human._private(private)
    if any(not m['original_task_id'].startswith('synthetic-') for m in mapping.values()):raise ValueError('Synthetic data required')
    output.mkdir(parents=True)
    local=output/'private';shutil.copytree(private,local)
    results={'manual_workbook_sha256':before,'manual_ratings_programmatically_completed':False,
             'pinned_layout_version':manifest['workbook_layout_version']}
    results['manual_without_finalization']=rejection(lambda:human.import_workbook(local,native,output/'not_finalized'),'Explicit independent')
    results['manual_finalized_import']=rejection(lambda:human.import_workbook(local,native,output/'native_import',finalized=True),'VBA changed')
    results['manual_no_output_or_ledger_after_rejection']=not (output/'native_import').exists() and not (local/'import_history').exists()
    results['unauthorized_unblinding']=rejection(lambda:human.unblind(local,output/'native_import',output/'blocked'),'Explicit researcher authorization')
    # Every following rating is a programmatically generated synthetic control.
    positive=output/'positive.xlsm';complete_submission(local,positive)
    edit_cells(positive,output/'positive_note.xlsm',{'xl/worksheets/sheet2.xml':{'K2':'PROGRAMMATIC SYNTHETIC POSITIVE CONTROL; not a manual assessment'}})
    results['programmatic_complete']=human.import_workbook(local,output/'positive_note.xlsm',output/'complete_import',finalized=True)
    results['duplicate_import_rejected']=rejection(lambda:human.import_workbook(local,output/'positive_note.xlsm',output/'duplicate',finalized=True),'Duplicate')
    results['programmatic_unblinding']=human.unblind(local,output/'complete_import',output/'complete_unblinded',authorized=True)
    raw=rt.jsonl(output/'complete_import/human_reviews.jsonl');unblinded=rt.jsonl(output/'complete_unblinded/human_assessments.jsonl')
    by_id={r['review_id']:r for r in unblinded}
    for record in raw:
        restored=by_id[record['review_id']];identity=mapping[record['review_id']]
        assert restored['association']==identity and restored['review']['task_id']==identity['original_task_id']
        assert restored['review']['criterion_evaluations']==record['review']['criterion_evaluations']
    results['programmatic_mapping_and_all_criterion_fields_preserved']=True
    results['programmatic_criterion_rows']=sum(len(r['review']['criterion_evaluations']) for r in raw)
    results['programmatic_not_applicable_criteria']=sum(c['status']=='Not applicable' for r in raw for c in r['review']['criterion_evaluations'])
    unresolved=output/'unresolved.xlsm';complete_submission(local,unresolved,unresolved=True)
    results['programmatic_unresolved']=human.import_workbook(local,unresolved,output/'unresolved_import',finalized=True)
    incomplete=next(r for r in rt.jsonl(output/'unresolved_import/human_reviews.jsonl') if not r['complete'])
    assert incomplete['label']=='no status' and incomplete['binary_label'] is None
    results['unresolved_label_preserved']=True
    partial=output/'programmatic_partial.xlsm'
    edit_cells(local/'primary.xlsm',partial,{'xl/worksheets/sheet2.xml':{'G2':'Correct','K2':'PROGRAMMATIC PARTIAL CONTROL'}})
    results['programmatic_partial_validation_archive']=human.import_workbook(local,partial,output/'partial_import',finalized=True)
    results['invalid_partial_unblinding_rejected']=rejection(lambda:human.unblind(local,output/'partial_import',output/'partial_unblinded',authorized=True),'Technical validation errors')
    # Fresh 10% fixture and disjoint supplement. Existing scientific inputs,
    # assessments, row assignments and bytes are never rewritten.
    context=fixture();base=output/'initial';base_private=base/'private'
    human._generate(context,base/'Review_Batch_01.xlsm',base_private,10,['none'],{k:'Synthetic Human' for k in rubric.TASKS},key=b'i'*32)
    completed=base/'completed.xlsm';complete_submission(base_private,completed)
    human.import_workbook(base_private,completed,base/'import',finalized=True)
    initial_before={str(p):rt.digest(p) for p in base.rglob('*') if p.is_file()}
    supplement=output/'addition';supp_private=supplement/'private'
    results['incremental_extension']=extension.extend_context(context,base_private,[],supplement/'Review_Batch_02.xlsm',supp_private,approved=True,extension_reason='Synthetic conditional extension test only; no study extension decision')
    assert all(rt.digest(p)==sha for p,sha in initial_before.items())
    supp_done=supplement/'completed.xlsm';complete_submission(supp_private,supp_done)
    human.import_workbook(supp_private,supp_done,supplement/'import',finalized=True)
    results['incremental_population_views']=extension.unblind_chain(base_private,base/'import',[(supp_private,supplement/'import')],output/'combined',authorized=True)
    results['initial_assessments_and_workbook_bytes_preserved']=True
    results['manual_workbook_unchanged']=rt.digest(native)==before
    assert results['manual_workbook_unchanged']
    rt.write_json(output/'acceptance_results.json',results)
    print(rt.canonical({k:results[k] for k in ('programmatic_complete','programmatic_unresolved','incremental_extension','manual_workbook_unchanged')}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)

from pathlib import Path
import json, os, shutil
from llm_experiments import judge_review_runtime as rt, human_amendment as amended
from llm_experiments import human_workbook as wb, human_normalize as norm

root=Path.cwd();base=root/'results/reports/review_consolidation_v1';out=base/'final_v1'
submitted=base/'amendment_v1/Human_Review_Corrected_Native.xlsm'
corrected=base/'amendment_v1/Human_Review_Corrected.xlsm'
if not submitted.is_file():raise FileNotFoundError('Actual natively saved workbook not found')
if out.exists():raise FileExistsError('Final acceptance destination already exists')
baseline={str(p.relative_to(root)):rt.digest(p) for folder in ('results','llm_experiments','dataset_pipeline','docs','tests') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not p.name.startswith('~$')}
Path('/tmp/review_final_before.json').write_text(json.dumps(baseline))
out.mkdir(mode=0o700);(out/'evidence').mkdir(mode=0o700)
shutil.copyfile(submitted,out/'evidence/native_received.xlsm');os.chmod(out/'evidence/native_received.xlsm',0o444)
rt.write_json(out/'received.json',{'received_workbook':str(submitted.relative_to(root)),'received_sha256':rt.digest(submitted),
    'archive':'evidence/native_received.xlsm','archive_sha256':rt.digest(out/'evidence/native_received.xlsm'),
    'corrected_baseline_sha256':rt.digest(corrected),'researcher_confirmed_native_acceptance':{
        'warning_free_open':True,'navigation_and_sampled_dropdowns':True,'recalculated':True,'xlsm_save':True,
        'warning_free_close_and_reopen':True,'no_scientific_assessment_edits':True,
        'evidence_type':'explicit researcher statement in current conversation',
        'independently_observed_native_excel_execution':False},'programmatic_revalidation':'pending'})
try:
    private,manifest,_,_=amended.contract(root/'results/reviews/private/human')
    native_cells=wb.worksheet_cells(submitted);corrected_cells=wb.worksheet_cells(corrected)
    a=norm.entered_values(native_cells,manifest['assignments']['primary']['locations'])
    b=norm.entered_values(corrected_cells,manifest['assignments']['primary']['locations'])
    if a!=b:raise ValueError('Native save changed human-entered values or fixed reviewer assignments')
    report=amended.stage(private,submitted,out/'human_staging')
    if (report['valid_reviews'],report['complete_reviews'],report['present_criterion_rows'],report['invalid_reviews'],report['incomplete_reviews'])!=(75,75,542,0,0):
        raise ValueError('Native-saved human staging coverage differs')
    rt.write_json(out/'native_revalidation.json',{'status':'pass','human_inputs_match_corrected_baseline':True,
        'exact_nine_authorized_corrections_preserved':True,'remaining_533_ratings_and_supporting_values_unchanged':True,
        'responses':75,'criterion_assessments':542,'original_received_unchanged':rt.digest(submitted)==baseline[str(submitted.relative_to(root))],
        'researcher_native_acceptance_is_distinct_from_programmatic_checks':True,'staging_report':'human_staging/staging_report.json'})
    print(rt.canonical({'native_revalidation':'pass','complete_valid_responses':75,'criterion_assessments':542}))
except Exception as error:
    rt.write_json(out/'blocker.json',{'status':'blocked','stage':'native programmatic revalidation','error_type':type(error).__name__,'error':str(error),
        'finalized_import':False,'controlled_unblinding':False,'master_workbooks_modified':False})
    raise

from pathlib import Path
import json,os,shutil
from llm_experiments import judge_review_runtime as rt
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/native_recovery_v1'
if out.exists():raise FileExistsError('Choose a fresh recovery version; previous evidence is immutable')
baseline={str(p.relative_to(root)):rt.digest(p) for folder in ('results','llm_experiments','dataset_pipeline','docs','tests') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not p.name.startswith('~$')}
Path('/tmp/native_master_recovery_before.json').write_text(json.dumps(baseline))
out.mkdir(mode=0o700);(out/'evidence').mkdir(mode=0o700)
authority=Path('/Users/luisaplasczymonka/.codex/attachments/48ff5cdc-4004-491f-b11c-ac25d571b6fa/Pasted text.txt')
shutil.copyfile(authority,out/'evidence/researcher_request.txt')
text=authority.read_text();start=text.index('<?xml version=');end=text.index('</recoveryLog>',start)+len('</recoveryLog>')
(out/'evidence/recovery_log.xml').write_text(text[start:end]+'\n')
registry=rt.read_json(root/'results/reviews/consolidated/v1/workbooks.v1.json');preserved=[]
for model in registry['workbooks']:
    code=model['candidate_alias'][-2:]
    for role,key,sha in [('incompatible','path','published_sha256'),('original','backup','original_sha256')]:
        source=root/model[key];target=out/'evidence'/(('bad_' if role=='incompatible' else 'orig_')+code+'.xlsm')
        if rt.digest(source)!=model[sha]:raise ValueError('Registered source differs before archive: '+str(source))
        shutil.copyfile(source,target);os.chmod(target,0o444)
        if rt.digest(target)!=rt.digest(source):raise ValueError('Archive changed bytes')
        preserved.append({'role':role,'candidate_alias':model['candidate_alias'],'source':str(source.relative_to(root)),'archive':str(target.relative_to(out)),
            'sha256':rt.digest(source),'byte_identical':True})
diagnostic=root/'results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0_Excel_Repaired_Diagnostic.xlsm'
if diagnostic.exists():
    target=out/'evidence/repaired_02.xlsm';shutil.copyfile(diagnostic,target);os.chmod(target,0o444)
    preserved.append({'role':'Excel-repaired diagnostic only; never an authoritative scientific input','source':str(diagnostic.relative_to(root)),
        'archive':str(target.relative_to(out)),'sha256':rt.digest(diagnostic),'byte_identical':rt.digest(target)==rt.digest(diagnostic)})
rt.write_json(out/'preserved.v1.json',{'date':'2026-12-07','files':preserved,
    'recovery_log':{'archive':'evidence/recovery_log.xml','sha256':rt.digest(out/'evidence/recovery_log.xml'),
        'source':'exact XML excerpt supplied by researcher; separately stored original log not yet located',
        'authority_sha256':rt.digest(out/'evidence/researcher_request.txt')},
    'scientific_imports_or_exports_modified':False,'native_master_acceptance':'failed for all three, researcher-reported',
    'repair_operation_recorded':'Excel removed cell information from xl/worksheets/sheet4.xml'})
print('Archived all three incompatible masters, three original backups and the repaired diagnostic byte-for-byte.')

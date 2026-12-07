"""Current human contract 1.1 staging/import adapter for pinned layout 2.0.

Original native and judge implementations, schemas, receipts and issuances stay
immutable. A separately hash-bound authorized sidecar enables human-only optional
criterion documentation. Record shape and semantic duplicate hash stay unchanged
so valid legacy and amended imports share duplicate protection and exports.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile
from . import human_review as human, human_workbook as workbook, human_notes
from . import human_native as native, human_contract
from . import judge_review_runtime as rt

IMPLEMENTATION = ('llm_experiments/human_amendment.py', 'llm_experiments/human_contract.py',
                  'llm_experiments/schemas/human_review_documentation.v1_1.json')
verify_submission = native.verify_submission


def register(private, authority, *, authorized=False):
    """Append a versioned authorization, never rewrite the issued contract."""
    if not authorized:
        raise ValueError('Explicit researcher documentation amendment required')
    private, _, _, _ = native.contract(private)
    authority = Path(authority)
    destination = private/'human_contract.v1_1.json'
    if destination.exists():
        raise FileExistsError('Human documentation amendment already exists')
    evidence = private/'human_contract_authority.v1_1.txt'
    if evidence.exists():
        raise FileExistsError('Human contract authority already exists')
    shutil.copyfile(authority, evidence)
    document = {'human_documentation_contract_version': human_contract.VERSION,
        'private_manifest_sha256': rt.digest(private/'human_review_manifest.json'),
        'native_contract_sha256': rt.digest(private/'native_contract.v1.json'),
        'authority_file': evidence.name, 'authority_sha256': rt.digest(evidence),
        'researcher_authorized': True, 'criterion_justification_required': False,
        'criterion_quote_required_for_incorrect': False,
        'scientific_rubric_changed': False, 'judge_contract_changed': False,
        'implementation_sha256': {p:rt.digest(human.ROOT/p) for p in IMPLEMENTATION}}
    rt.write_json(destination, document)
    return document


def contract(private):
    context = native.contract(private)
    private = context[0]
    policy = rt.read_json(private/'human_contract.v1_1.json')
    if (policy.get('human_documentation_contract_version') != human_contract.VERSION
        or policy.get('researcher_authorized') is not True
        or policy.get('criterion_justification_required') is not False
        or policy.get('criterion_quote_required_for_incorrect') is not False
        or policy.get('scientific_rubric_changed') is not False
        or policy.get('judge_contract_changed') is not False
        or policy.get('private_manifest_sha256') != rt.digest(private/'human_review_manifest.json')
        or policy.get('native_contract_sha256') != rt.digest(private/'native_contract.v1.json')):
        raise ValueError('Human documentation authorization differs from issuance')
    evidence = private/policy['authority_file']
    if not evidence.resolve().is_relative_to(private.resolve()) or rt.digest(evidence) != policy['authority_sha256']:
        raise ValueError('Human amendment authority changed')
    hashes = policy['implementation_sha256']
    if set(hashes) != set(IMPLEMENTATION) or any(rt.digest(human.ROOT/p) != h for p,h in hashes.items()):
        raise ValueError('Human amendment implementation changed')
    return context


def assess(private, submitted, assignment='primary'):
    private,manifest,mapping,snapshots = contract(private)
    if assignment not in manifest['assignments']:
        raise ValueError('Human assignment does not exist')
    meta = manifest['assignments'][assignment]
    actual,proof = verify_submission(submitted,private/meta['issued_file'],meta['locations'])
    cells,main = actual['Kriterienbewertung A']['cells'],actual['Aufgaben & Antworten']['cells']
    catalog = workbook.rubric.load_catalog()
    records,errors = [],[]
    for rid,loc in meta['locations'].items():
        pub = snapshots[assignment][rid]
        candidate,reference = deepcopy(pub['candidate']),deepcopy(pub['reference'])
        candidate['task_id']=reference['task_id']=rid
        items=[]
        for n in range(loc['criterion_first'],loc['criterion_last']+1):
            get=lambda col:cells.get(col+str(n),'')
            items.append(dict(zip(('criterion_id','dimension','description','applicability','status','justification','evidence_quote','checked','reviewer_note'),
                                  [get(c) if c!='G' else get(c) or None for c in 'CDEFGHIJK'])))
        try:
            for item in items:
                item.update(human_notes.criterion_fields(item['status'],item['checked'],item['reviewer_note'],item['dimension'],reference['task_applicability'][item['criterion_id']]))
            note=main.get('I'+str(loc['task_row']),'')
            workflow=main.get('G'+str(loc['task_row']),'')
            if workflow not in ('open','in progress','reviewed'):
                raise ValueError('Invalid human review workflow status')
            review={'review_schema_version':rt.SCHEMA_VERSION,'rubric_version':'2.0','task_id':rid,'task_type':candidate['task_type'],
                    'criterion_evaluations':items,**human_notes.task_fields(note)}
            checked=human_contract.validate_review(review,candidate,reference,catalog)
            records.append({'human_schema_version':human.VERSION,'review_id':rid,'assignment':assignment,'reviewer':mapping[rid]['reviewer'],
                            'review':checked['review'],'complete':checked['complete'],'manual_review_flags':checked['manual_review_flags'],
                            **human._aggregate(review),'independent_assessment':True,'task_reviewer_note':note,'review_workflow_status':workflow,
                            'independence_basis':'researcher finalization assertion','reviewer_identity_basis':'configured assignment, not independently authenticated','adjudicated':False})
        except (ValueError,TypeError,KeyError) as error:
            errors.append({'review_id':rid,'error':str(error),'unmodified_criterion_records':items})
    with ZipFile(submitted) as archive:
        sheet=ET.fromstring(archive.read('xl/worksheets/sheet4.xml'))
        caches={c.get('r'):c.findtext('{*}v') for c in sheet.findall('.//{*}sheetData/{*}row/{*}c') if c.find('{*}f') is not None}
        shared=[''.join(t.text or '' for t in n.findall('.//{*}t')) for n in ET.fromstring(archive.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in archive.namelist() else []
        shared_addresses={c.get('r') for c in sheet.findall('.//{*}sheetData/{*}row/{*}c') if c.get('t')=='s'}
    compared=0
    for record in records:
        address='F'+str(meta['locations'][record['review_id']]['task_row'])
        value=caches.get(address)
        if value in (None,''):continue
        if address in shared_addresses:value=shared[int(value)]
        if value!=record['label']:
            raise ValueError('Excel cached classification differs from independent aggregation')
        compared+=1
    proof['cached_aggregations_compared']=compared
    proof['cached_aggregation_consistency']='pass' if compared else 'unavailable; no native recalculation claimed'
    report={'expected_reviews':len(meta['locations']),'present_reviews':len(records)+len(errors),
            'valid_reviews':len(records),'complete_reviews':sum(r['complete'] for r in records),
            'incomplete_reviews':sum(not r['complete'] for r in records),'invalid_reviews':len(errors),
            'invalid_review_ids':[e['review_id'] for e in errors],'missing_review_ids':[],
            'present_criterion_rows':sum(loc['criterion_last']-loc['criterion_first']+1 for loc in meta['locations'].values()),
            'human_documentation_contract_version':human_contract.VERSION,
            'duplicate_review_ids':[],'unblinded':False,'scientific_truth_validated':False}
    return private,manifest,records,errors,report,proof


def stage(private,submitted,output,assignment='primary'):
    output=Path(output)
    if output.exists():raise FileExistsError('Choose fresh staging destination')
    _,_,records,errors,report,proof=assess(private,submitted,assignment)
    output.mkdir(parents=True)
    # Staging never declares independent finalization or creates a ledger.
    for record in records:
        record['independent_assessment']=False
        record['independence_basis']='unfinalized staging only'
    rt.write_jsonl(output/'staged_reviews.jsonl',records)
    rt.write_jsonl(output/'invalid_records.jsonl',errors)
    rt.write_json(output/'staging_report.json',{**report,'staging_only':True,'trusted_import':False,'native_integrity':proof})
    return report


def import_workbook(private,submitted,output,*,assignment='primary',finalized=False):
    if not finalized:raise ValueError('Explicit independent human assessment finalization required before import')
    output=Path(output)
    if output.exists():raise FileExistsError('Human import destination exists')
    private,manifest,records,errors,report,proof=assess(private,submitted,assignment)
    if errors or report['incomplete_reviews'] or report['missing_review_ids'] or report['duplicate_review_ids']:
        raise ValueError('Complete valid human assessments required before finalized import')
    snapshot=rt.value_hash({'manifest_sha256':rt.digest(private/'human_review_manifest.json'),'assignment':assignment,'records':records,'errors':errors})
    ledger=private/'import_history';ledger.mkdir(exist_ok=True)
    receipt=ledger/(snapshot[:16]+'.json')
    if receipt.exists():raise ValueError('Duplicate human assessment snapshot; prior import preserved')
    with receipt.open('x',encoding='utf-8') as f:f.write(rt.canonical({'snapshot_sha256':snapshot,'output':str(output.resolve()),'state':'reserved'}))
    output.mkdir(parents=True)
    shutil.copyfile(submitted,output/'submitted.xlsm')
    rt.write_jsonl(output/'human_reviews.jsonl',records)
    rt.write_jsonl(output/'invalid_records.jsonl',errors)
    rt.write_json(output/'validation_report.json',report)
    rt.write_json(output/'native_integrity.json',proof)
    rt.write_json(output/'import_manifest.json',{'schema_version':human.VERSION,'native_import_version':'1.0',
        'human_documentation_contract_version':human_contract.VERSION,
        'human_contract_sha256':rt.digest(private/'human_contract.v1_1.json'),
        'native_contract_sha256':rt.digest(private/'native_contract.v1.json'),'private_manifest_sha256':rt.digest(private/'human_review_manifest.json'),
        'assessment_snapshot_sha256':snapshot,'assignment':assignment,'finalization_confirmed':True,
        'files_sha256':{n:rt.digest(output/n) for n in ('submitted.xlsm','human_reviews.jsonl','invalid_records.jsonl','validation_report.json','native_integrity.json')}})
    rt.write_json(ledger/(snapshot[:16]+'.done.json'),{'snapshot_sha256':snapshot,'import_manifest_sha256':rt.digest(output/'import_manifest.json')})
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('register');p.add_argument('--private',type=Path,required=True)
    p.add_argument('--authority',type=Path,required=True);p.add_argument('--authorized',action='store_true')
    for command in ('stage','import'):
        p=sub.add_parser(command);p.add_argument('--private',type=Path,required=True);p.add_argument('--workbook',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
        if command=='import':p.add_argument('--finalized',action='store_true')
    args=parser.parse_args(argv)
    if args.command=='register':
        register(args.private,args.authority,authorized=args.authorized)
        result={'human_documentation_contract_version':human_contract.VERSION,'registered':True}
    elif args.command=='stage':result=stage(args.private,args.workbook,args.output)
    else:result=import_workbook(args.private,args.workbook,args.output,finalized=args.finalized)
    print(rt.canonical({k:v for k,v in result.items() if k not in ('missing_review_ids','duplicate_review_ids','invalid_review_ids')}))


if __name__=='__main__':main()

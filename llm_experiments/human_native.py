"""Versioned layout-2 native-save verification, staging and trusted import.

Original pinned human modules remain unchanged. Shared scientific validation,
aggregation, semantic duplicate fingerprints and explicit unblinding are reused.
Only fresh issuances with a hash-bound native contract use this adapter.
"""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from . import human_review as human, human_workbook as workbook, human_notes
from . import human_acceptance as acceptance, vba_integrity
from . import human_ooxml
from . import judge_review_runtime as rt

ROOT = human.ROOT
IMPLEMENTATION = ('llm_experiments/human_native.py', 'llm_experiments/vba_integrity.py',
                  'llm_experiments/human_acceptance.py', 'llm_experiments/human_ooxml.py')


def register(private):
    """Append a policy sidecar to a fresh issuance; never rewrite its manifest."""
    private, manifest, _, _ = human._private(private)
    document = {'native_contract_version':'1.0', 'workbook_layout_version':'2.0',
                'private_manifest_sha256':rt.digest(private/'human_review_manifest.json'),
                'implementation_sha256':{p:rt.digest(ROOT/p) for p in IMPLEMENTATION},
                'policy':'all logical VBA streams exact; PROJECT GUID plus decoded-equivalent protection fields only; exact effective validation and conditional formatting',
                'scientific_contract_unchanged':True, 'native_excel_acceptance_passed':False}
    rt.write_json(private/'native_contract.v1.json',document)
    return document


def contract(private):
    private, manifest, mapping, snapshots = human._private(private)
    policy = rt.read_json(private/'native_contract.v1.json')
    if policy.get('native_contract_version') != '1.0' or policy.get('workbook_layout_version') != '2.0' or policy['private_manifest_sha256'] != rt.digest(private/'human_review_manifest.json'):
        raise ValueError('Native compatibility contract differs from issuance')
    if set(policy['implementation_sha256']) != set(IMPLEMENTATION) or any(rt.digest(ROOT/p)!=h for p,h in policy['implementation_sha256'].items()):
        raise ValueError('Native compatibility implementation changed; fresh versioned issuance required')
    return private,manifest,mapping,snapshots


def _macro_surface(parts):
    result = {}
    for name, data in parts.items():
        if not name.endswith(('.xml','.rels','.vml')):
            continue
        root = ET.fromstring(data)
        values = []
        for node in root.iter():
            for key,value in node.attrib.items():
                if key.split('}')[-1] in ('macro','onAction','codeName'):
                    values.append((node.tag,key.split('}')[-1],value))
            if node.tag.split('}')[-1] == 'FmlaMacro':
                values.append((node.tag,'text',node.text or ''))
            if node.tag.split('}')[-1] == 'definedName':
                values.append(('definedName',repr(sorted(node.attrib.items())),node.text or ''))
            if node.tag.split('}')[-1] == 'Relationship':
                target = node.get('Target','')
                if node.get('TargetMode','').casefold() == 'external' or re.match(r'(?i)(https?:|file:|\\\\)',target):
                    raise ValueError('External relationships prohibited')
                kind = node.get('Type','').split('/')[-1]
                if kind not in ('calcChain','sheetMetadata'):
                    values.append(('Relationship',kind,target))
        if values:
            result[name] = sorted(values)
    return result


def validation_audit(path):
    """Every populated criterion has exactly its dimension's literal list."""
    cells = workbook.worksheet_cells(path)
    rules = acceptance.native_rules(path)
    statuses = workbook.rubric.load_catalog()['statuses']
    counts = Counter()
    for sheet in ('Kriterienbewertung A','Kriterienbewertung B','_Kriterien_Vorlage'):
        for address,dimension in cells[sheet]['cells'].items():
            if not re.fullmatch(r'D[0-9]+',address) or dimension not in ('RE','VC'):
                continue
            row = int(address[1:])
            if row > 1000:
                raise ValueError('Native rules audit bound exceeded; versioned larger-range support required')
            found = rules[sheet]['validations'].get(str((7,row)),[])
            expected = '"'+','.join(statuses[dimension])+'"'
            if len(found)!=1 or dict(found[0][0]).get('type')!='list' or len(found[0][1])!=1 or found[0][1][0][2]!=expected:
                raise ValueError('Incorrect or overlapping '+dimension+' dropdown: '+sheet+'!G'+str(row))
            counts[sheet+':'+dimension]+=1
    if any(v['extension_rule_count'] for v in rules.values()):
        raise ValueError('Unreviewed extension conditional formatting rules')
    return {'populated_criterion_rows':dict(counts),'dimension_lists_and_nonoverlap':'pass'}


def verify_submission(path, issued, locations):
    before = rt.digest(path)
    xml_proof = human_ooxml.validate_package_xml(path)
    human_ooxml.validate_package_xml(issued)
    with ZipFile(path) as z, ZipFile(issued) as original:
        if len(z.namelist())!=len(set(z.namelist())) or len({n.casefold() for n in z.namelist()})!=len(z.namelist()):
            raise ValueError('Duplicate/ambiguous workbook part')
        a,b = {n:z.read(n) for n in z.namelist()},{n:original.read(n) for n in original.namelist()}
    allowed = {'xl/calcChain.xml','xl/metadata.xml'}
    if (a.keys()^b.keys())-allowed:
        raise ValueError('Workbook part inventory changed')
    def content_types(parts):
        return sorted(tuple(sorted(n.attrib.items())) for n in ET.fromstring(parts['[Content_Types].xml'])
                      if n.get('PartName','').lstrip('/') not in allowed)
    if content_types(a)!=content_types(b):
        raise ValueError('Executable workbook content types changed')
    if _macro_surface(a)!=_macro_surface(b):
        raise ValueError('Macro assignment, workbook dependency or code name changed')
    proof = vba_integrity.compare(b['xl/vbaProject.bin'],a['xl/vbaProject.bin'])
    validation_audit(issued)
    validation_audit(path)
    ra,rb = acceptance.native_rules(path),acceptance.native_rules(issued)
    if ra!=rb:
        raise ValueError('Effective validation/conditional formatting changed')
    # Use the unchanged immutable-cell/formula verifier on a temporary view.
    # It differs ONLY in a VBA binary already proved equivalent above. The
    # actual submitted archive is never repaired or normalized, and is the
    # exact file preserved by the importer below.
    with tempfile.TemporaryDirectory(prefix='human_native_verify_') as tmp:
        view = Path(tmp)/'view.xlsm'
        with ZipFile(view,'x',ZIP_DEFLATED) as z:
            for name,data in a.items():
                z.writestr(name,b['xl/vbaProject.bin'] if name=='xl/vbaProject.bin' else data)
        actual = workbook.verify_submission(view,issued,locations)
    if rt.digest(path)!=before:
        raise ValueError('Submitted workbook changed during verification')
    return actual,{'vba':proof,'native_rule_equivalence':'pass','immutable_inputs_and_formulas':'pass',
                   'ooxml':xml_proof,
                   'macro_assignments_dependencies_and_code_names':'pass','submitted_sha256':before,
                   'original_submission_rewritten':False,'temporary_verification_view_only':True}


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
            checked=rt.validate_review(review,candidate,reference,catalog)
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
    report={'expected_reviews':len(meta['locations']),'valid_reviews':len(records),'complete_reviews':sum(r['complete'] for r in records),
            'incomplete_reviews':sum(not r['complete'] for r in records),'invalid_reviews':len(errors),'missing_review_ids':[e['review_id'] for e in errors],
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
        'native_contract_sha256':rt.digest(private/'native_contract.v1.json'),'private_manifest_sha256':rt.digest(private/'human_review_manifest.json'),
        'assessment_snapshot_sha256':snapshot,'assignment':assignment,'finalization_confirmed':True,
        'files_sha256':{n:rt.digest(output/n) for n in ('submitted.xlsm','human_reviews.jsonl','invalid_records.jsonl','validation_report.json','native_integrity.json')}})
    rt.write_json(ledger/(snapshot[:16]+'.done.json'),{'snapshot_sha256':snapshot,'import_manifest_sha256':rt.digest(output/'import_manifest.json')})
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for command in ('stage','import'):
        p=sub.add_parser(command);p.add_argument('--private',type=Path,required=True);p.add_argument('--workbook',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
        if command=='import':p.add_argument('--finalized',action='store_true')
    args=parser.parse_args(argv)
    if args.command=='stage':result=stage(args.private,args.workbook,args.output)
    else:result=import_workbook(args.private,args.workbook,args.output,finalized=args.finalized)
    print(rt.canonical({k:v for k,v in result.items() if k not in ('missing_review_ids','duplicate_review_ids')}))


if __name__=='__main__':main()

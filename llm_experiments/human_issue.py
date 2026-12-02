"""Fresh blinded issuance using the accepted layout, loader and native policy.

No production import/unblinding or cloud upload. Original pinned modules and
acceptance evidence remain unchanged. A temporary draft is finalized before
exclusive publication; no existing issuance or manifest is overwritten.
"""
from collections import Counter
import argparse
from copy import deepcopy
from pathlib import Path
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from . import human_review as human, human_review_v2 as loader
from . import human_workbook as workbook, human_native as native
from . import human_ooxml as ooxml, human_study as study
from . import human_allocation as allocation, judge_review_runtime as rt
from . import human_vba_scan

ROOT = human.ROOT
CONFIG = ROOT / 'llm_experiments/human_study.v1_1.json'
ACCEPTANCE = ROOT / 'results/reports/human_accept_v6/acceptance.v1.json'
CONTEXT_EDITS = {'B2': 'Blinded independent explanation review under Rubric v2.0. No prior assessments are included.',
                 'B3': 'Use the public task and explanation with the matching blinded scientific reference companion.',
                 'A24': '', 'B24': ''}


def decisions(config=CONFIG):
    spec = rt.read_json(config)
    if (spec['study_version'] != '1.1' or spec['initial_sample_percent'] != 10 or
        spec['disagreement_scope'] != ['ordinal'] or not spec['include_all_mandatory_manual_cases'] or
        spec['secondary_overlap_enabled'] or not spec['production_generation_authorized'] or
        spec['simultaneous_editing_release_authorized'] or
        not spec['collaboration_acceptance_required_before_simultaneous_release']):
        raise ValueError('Authorized production decisions or release hold changed')
    for key in ('workload_source', 'authorization'):
        item = spec[key]
        if rt.digest(ROOT / item['path']) != item['sha256']:
            raise ValueError('Researcher authorization or aggregate workload changed')
    if not spec['authorization']['allocation_delegated'] or not spec['authorization']['generation_authorized']:
        raise ValueError('Explicit generation/allocation authorization required')
    names = study.require_final_assignments(config)
    optimized = allocation.optimize()
    stored = spec['reviewers']['allocation']
    if rt.digest(ROOT / stored['path']) != stored['sha256'] or rt.read_json(ROOT / stored['path']) != optimized:
        raise ValueError('Authenticated allocation report changed')
    if names != optimized['assignments'] or set(names.values()) != set(allocation.REVIEWERS):
        raise ValueError('Named category allocation differs from delegated optimum')
    return spec, names


def acceptance_gate(path=ACCEPTANCE):
    proof = rt.read_json(path)
    if proof['status'] != 'NATIVE_EXCEL_SYNTHETIC_ACCEPTANCE_PASSED' or not proof['synthetic_only']:
        raise ValueError('Successful native v6 acceptance required')
    for name, sha in {**proof['files_sha256'], **proof['pinned_implementation_sha256']}.items():
        if rt.digest(ROOT / name) != sha:
            raise ValueError('Hash-bound native acceptance evidence changed')
    expected = proof['independently_verified_artifact_evidence']
    if any(expected[k] != v for k, v in {'valid_responses':14,'complete_responses':14,
        'criterion_assessments':92,'exact_manual_target_entries':7,'unchanged_programmatic_assessments':85,
        'invalid_responses':0,'missing_responses':0,'duplicate_responses':0}.items()):
        raise ValueError('Native acceptance coverage differs')
    if not proof['trusted_import']['finalized'] or not proof['trusted_import']['semantic_duplicate_rejected'] or not proof['synthetic_unblinding']['passed']:
        raise ValueError('Native finalized import/duplicate/unblinding acceptance missing')
    return {'path': str(Path(path).relative_to(ROOT)), 'sha256': rt.digest(path),
            'native_ui_basis': 'researcher-confirmed; stored native workbook/import independently verified'}


def finalize_draft(draft, destination):
    """Sanitize non-scientific template context before first final issuance.

    Preserve all scientific rubric definitions, aggregation and structure.
    Remove obsolete Run-2 pilot provenance and outcome-metric study context from
    the public Methodik sheet only. The authoritative template is never edited.
    """
    ooxml.edit_cells(draft, destination, {'xl/worksheets/sheet5.xml': CONTEXT_EDITS})
    a, b = workbook.worksheet_cells(draft), workbook.worksheet_cells(destination)
    for name in workbook.SHEETS:
        expected = deepcopy(a[name])
        if name == 'Methodik':
            expected['cells'].update(CONTEXT_EDITS)
        # The semantic reader omits an empty inline string only in old sources.
        cells = lambda s: {k:v for k,v in s['cells'].items() if v != ''}
        if cells(expected) != cells(b[name]) or expected['formulas'] != b[name]['formulas']:
            raise ValueError('Unexpected scientific or formula change during draft finalization')
    with ZipFile(draft) as z, ZipFile(destination) as final:
        if any(z.read(n) != final.read(n) for n in z.namelist() if n != 'xl/worksheets/sheet5.xml'):
            raise ValueError('Unexpected package change during context finalization')


def rebind_fresh_draft(private, workbook_path):
    """Finalize hashes inside an unpublished temporary draft, never an issuance."""
    private, workbook_path = Path(private), Path(workbook_path)
    if (private/'native_contract.v1.json').exists() or (private/'import_history').exists():
        raise ValueError('Cannot rebind an issued or imported private package')
    manifest = rt.read_json(private/'human_review_manifest.json')
    meta = manifest['assignments']['primary']
    shutil.copyfile(workbook_path, private/meta['issued_file'])
    meta['workbook_sha256'] = rt.digest(workbook_path)
    manifest['files_sha256'][meta['issued_file']] = rt.digest(workbook_path)
    # This path is confined to the caller's private TemporaryDirectory draft.
    (private/'human_review_manifest.json').write_text(rt.canonical(manifest)+'\n')
    human._private(private)


def audit_public(path, reference, private, *, expected_responses, expected_criteria,
                 blank=True, forbidden_terms=()):
    """Independent role/coverage/blank-field audit; no individual IDs in result."""
    path, reference, private = Path(path), Path(reference), Path(private)
    _, manifest, mapping, snapshots = human._private(private)
    meta = manifest['assignments']['primary']
    ooxml.validate_package_xml(path)
    native.contract(private)
    native.verify_submission(path, private/meta['issued_file'], meta['locations'])
    typed = native.validation_audit(path)
    source = snapshots['primary']; sheets = workbook.worksheet_cells(path)
    main, criteria = sheets['Aufgaben & Antworten'], sheets['Kriterienbewertung A']
    if len(source) != expected_responses or len(meta['locations']) != expected_responses:
        raise ValueError('Unexpected response coverage')
    if len(set(mapping)) != expected_responses or set(source) != set(mapping):
        raise ValueError('Missing or duplicate opaque response IDs')
    if set(manifest['assignments']) != {'primary'}:
        raise ValueError('Unexpected overlapping human distribution')
    rows = 0; category_counts = Counter(); reviewer_counts = Counter()
    for rid, pub in source.items():
        loc = meta['locations'][rid]; row = str(loc['task_row']); kind = pub['candidate']['task_type']
        if mapping[rid]['reviewer'] != manifest['reviewer_assignments'][kind] or pub['reviewer'] != mapping[rid]['reviewer']:
            raise ValueError('Category reviewer reassignment')
        expected = {'A':kind,'B':rid,'C':pub['candidate'].get('difficulty',''),
                    'D':pub['candidate']['question'],'E':pub['candidate']['explanation'],
                    'H':pub['reviewer']}
        if any(main['cells'].get(k+row,'') != v for k,v in expected.items()):
            raise ValueError('Question, explanation or reviewer changed')
        if not re.fullmatch(r'HR-[a-f0-9]{32}', rid):
            raise ValueError('Nonopaque response identifier')
        if blank and (main['cells'].get('G'+row) != 'open' or main['cells'].get('I'+row,'')):
            raise ValueError('Production workflow or note prefilled')
        catalog = workbook.rubric.task_criteria(kind)
        indices = range(loc['criterion_first'],loc['criterion_last']+1)
        if len(indices) != len(catalog):raise ValueError('Wrong criterion count per response')
        for n, c in zip(indices,catalog):
            number = str(n)
            expected = {'A':kind,'B':rid,'C':c['id'],'D':c['dimension'],
                        'E':c['description'],'F':c['applicability']}
            if any(criteria['cells'].get(k+number,'') != v for k,v in expected.items()):
                raise ValueError('Criterion description, applicability or association changed')
            if blank and any(criteria['cells'].get(k+number,'') for k in 'GHIJK'):
                raise ValueError('Production scientific assessment field prefilled')
            if c['id'] not in pub['reference']['task_applicability']:
                raise ValueError('Missing frozen reference applicability')
            rows += 1
        if 'F'+row not in main['formulas']:raise ValueError('Missing explanation aggregate formula')
        category_counts[kind] += 1; reviewer_counts[pub['reviewer']] += 1
    if rows != expected_criteria or len(main['formulas']) != expected_responses:
        raise ValueError('Wrong total criterion/formula count')
    if any(k != k.rstrip('0123456789')+'1' for k in sheets['Kriterienbewertung B']['cells']):
        raise ValueError('Unexpected secondary reviewer records')
    if blank:
        hidden = sheets['_Kriterien_Vorlage']['cells']
        if any(v for k,v in hidden.items() if re.fullmatch(r'[G-K](?:[2-9]|[1-9][0-9]+)',k)):
            raise ValueError('Hidden criterion assessment prefilled')
    with tempfile.TemporaryDirectory(prefix='href_audit_') as tmp:
        generated=Path(tmp)/'reference.html'
        workbook.build_references(generated,sorted(source.values(), key=lambda p:meta['locations'][p['review_id']]['task_row']))
        if generated.read_bytes()!=reference.read_bytes():raise ValueError('Reference companion differs from scientific snapshots')
    ref_text=reference.read_text()
    for rid in source:
        if ref_text.count('id="'+rid+'"')!=1:raise ValueError('Missing/duplicate reference section')
    forbidden_keys=('candidate_01','candidate_02','candidate_03','judge_a','judge_b','sample_membership',
                    'selection_reasons','stored_answer_correctness','candidate_model','original_task_id',
                    'response_key','master_workbook','private_key_hex','judge_assessments')
    with ZipFile(path) as z:
        parts={n:z.read(n) for n in z.namelist()}
        with ZipFile(ROOT/'results/tests/human_native_v6/Human_Review_Synthetic.xlsm') as accepted:
            if set(parts)!=set(accepted.namelist()):raise ValueError('Unexpected public workbook package part')
            if parts['xl/vbaProject.bin']!=accepted.read('xl/vbaProject.bin'):raise ValueError('Issued VBA differs from accepted source')
        texts=[reference.read_text()]
        for name,data in parts.items():
            if name.endswith(('.xml','.rels','.vml')):
                root=ET.fromstring(data)
                texts.append(data.decode())
                texts.append(' '.join(root.itertext()))
            else:
                texts += [data.decode('latin1'),data.decode('utf-16le',errors='ignore')]
        combined='\n'.join(texts).casefold()
        if any(t.casefold() in combined for t in (*forbidden_keys,*forbidden_terms) if t):
            raise ValueError('Prohibited identity/provenance information found in public components')
        vba_source_audit=human_vba_scan.scan(parts['xl/vbaProject.bin'],(*forbidden_keys,*forbidden_terms))
        if ET.fromstring(parts['xl/sharedStrings.xml']).find('{*}si') is not None:
            raise ValueError('Unreferenced shared-string payload retained')
        if list(ET.fromstring(parts['docProps/core.xml'])) or list(ET.fromstring(parts['docProps/app.xml'])):
            raise ValueError('Public document metadata was not cleared')
    return {'responses':expected_responses,'criterion_rows':rows,'all_seven_categories':set(category_counts)==set(workbook.rubric.TASKS),
        'reviewers':dict(reviewer_counts),'original_questions_and_explanations_verbatim':True,
        'opaque_unique_ids':True,'correct_exclusive_assignments':True,'scientific_fields_blank':blank,
        'descriptions_conditions_and_frozen_reference_consistent':True,'formula_count':len(main['formulas']),
        'typed_dropdowns':typed,'effective_cf_immutable_inputs_vba_and_mc':'pass',
        'reference_companion_exact':'pass','public_package_inventory_and_metadata':'pass',
        'compressed_vba_source_blinding':vba_source_audit,
        'identity_and_private_field_scan':'pass','native_excel_ui_test_of_this_file':False}


def generate_production(experiment, imported, execution_index, *, config=CONFIG):
    spec, names = decisions(config)
    accepted = acceptance_gate()
    destination=ROOT/'results/reviews/Human_Review.xlsm'
    ref=destination.with_name('Human_Review_References.html')
    private=ROOT/'results/reviews/private/human'
    if any(p.exists() for p in (destination,ref,private)):
        raise FileExistsError('Production issuance already exists; preserve original artifacts')
    context=loader.load_main(experiment,imported,execution_index=execution_index)
    total=sum(len(d['judges']) for d in context['responses'].values())
    criteria=sum(len(r['criterion_evaluations']) for d in context['responses'].values() for r in d['judges'].values())
    if total!=704 or criteria!=4580:raise ValueError('Six-judge production coverage differs')
    selected, reasons, selection=human.select_responses(context['responses'],context['sample'],10,['ordinal'])
    if len(selected)!=75 or selection['stratified_responses']!=38:
        raise ValueError('Authorized initial sample/ordinal/mandatory union differs')
    forbidden=set()
    for data in context['responses'].values():
        ident=data['identity']
        forbidden.update((ident['candidate_model'],ident['original_run'],ident['original_task_id']))
    with tempfile.TemporaryDirectory(prefix='human_production_draft_') as tmp:
        draft=Path(tmp);wp=draft/'Human_Review.xlsm';dp=draft/'private'
        result=human._generate(context,wp,dp,10,['ordinal'],names,main=True)
        clean=draft/'final.xlsm';finalize_draft(wp,clean);rebind_fresh_draft(dp,clean)
        native.register(dp)
        audit=audit_public(clean,wp.with_name('Human_Review_References.html'),dp,
                           expected_responses=75,expected_criteria=542,forbidden_terms=forbidden)
        (dp/'production_issuance.v1.json').write_text(rt.canonical({'issuance_version':'1.0',
            'study_config_sha256':rt.digest(config),'native_acceptance':accepted,
            'native_contract_sha256':rt.digest(dp/'native_contract.v1.json'),
            'private_manifest_sha256':rt.digest(dp/'human_review_manifest.json'),
            'implementation_sha256':{str(p.relative_to(ROOT)):rt.digest(p) for p in (Path(__file__),ROOT/'llm_experiments/human_allocation.py',ROOT/'llm_experiments/human_vba_scan.py')},
            'public_audit':audit,'extension_activated':False,'simultaneous_release_authorized':False})+'\n')
        private.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(dp,private)
        private.chmod(0o700)
        for p in private.rglob('*'):
            p.chmod(0o700 if p.is_dir() else 0o600)
        with destination.open('xb') as stream:stream.write(clean.read_bytes())
        with ref.open('xb') as stream:stream.write(wp.with_name('Human_Review_References.html').read_bytes())
    return {'generation':'complete','trusted_assignments':len(context['source_provenance']),
            'trusted_reviews':total,'trusted_criteria':criteria,'selection':selection,
            'public_audit':audit,'workbook_sha256':rt.digest(destination),'reference_sha256':rt.digest(ref),
            'private_manifest_sha256':rt.digest(private/'human_review_manifest.json'),
            'native_contract_sha256':rt.digest(private/'native_contract.v1.json'),
            'production_import_performed':False,'study_unblinding_performed':False,
            'release_for_simultaneous_editing':'held pending synthetic collaboration acceptance'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--experiment',type=Path,required=True)
    p.add_argument('--imported',type=Path,nargs='+',required=True)
    p.add_argument('--execution-index',type=Path,required=True)
    p.add_argument('--config',type=Path,default=CONFIG)
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args()
    if a.report.exists():raise FileExistsError('Choose a fresh generation report')
    result=generate_production(a.experiment,a.imported,a.execution_index,config=a.config)
    rt.write_json(a.report,result)
    print(rt.canonical({k:result[k] for k in ('generation','trusted_assignments','trusted_reviews','trusted_criteria','release_for_simultaneous_editing')}))

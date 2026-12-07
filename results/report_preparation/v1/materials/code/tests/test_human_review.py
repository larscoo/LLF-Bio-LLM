"""Synthetic independent human assessments only; never generate actual mappings."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import human_review as human, human_workbook as workbook, human_metrics as metrics
from llm_experiments import judge_review_runtime as runtime
from llm_experiments import human_notes
from llm_experiments.judge_standalone import standalone_catalog


def fixture():
    catalog = standalone_catalog(rubric.load_catalog()); responses = {}; sample = {'subsets': {'10_percent': [], '15_percent': []}}
    for kind_index, kind in enumerate(rubric.TASKS):
        for i in range(3):
            ident = f'synthetic-{kind}-{i}'
            if i < 2: sample['subsets']['10_percent'].append(ident)
            sample['subsets']['15_percent'].append(ident)
            for n in range(1, 4):
                if n == 3 and ((i == 1 and kind_index < 4) or (i == 2 and kind_index < 2)): continue
                alias = f'candidate_{n:02d}'
                candidate = {'task_id': ident, 'task_type': kind, 'question': 'Synthetic question only.\nNo scientific run.',
                             'input': {'synthetic': True, 'number': i}, 'explanation': 'Synthetic explicit claim for structural tests only.\nSecond line.'}
                app = {c['id']: c['applicability'] == 'always' for c in catalog['catalogs'][kind]['criteria']}
                reference = {'task_id': ident, 'task_type': kind, 'input': candidate['input'], 'task_applicability': app,
                             'reference_answer': {'synthetic': True}, 'reference_evidence': {'synthetic': 'Reference fixture'},
                             'conventions': {'synthetic': True}, 'solver_provenance': {'PRIVATE_SENTINEL': 'SECRET_RUN'}}
                items = []
                for c in catalog['catalogs'][kind]['criteria']:
                    applies = app[c['id']]
                    items.append({'criterion_id': c['id'], 'dimension': c['dimension'], 'description': c['description'], 'applicability': c['applicability'],
                                  'task_level_applicable': applies, 'vc_claim_applicability': None if c['dimension'] == 'RE' else 'present' if applies else 'not_task_applicable',
                                  'status': 'Correct' if applies else 'Not applicable', 'justification': 'Synthetic independent review fixture.',
                                  'evidence_quote': 'Synthetic explicit claim', 'checked': 'ja', 'reviewer_note': '', 'manual_review': False, 'manual_review_reasons': []})
                review = {'review_schema_version': '2.1', 'rubric_version': '2.0', 'task_id': ident, 'task_type': kind,
                          'criterion_evaluations': items, 'additional_scientific_errors': [], 'verification_calculations': []}
                responses[human._key(alias, ident)] = {'candidate': candidate, 'reference': reference,
                    'judges': {'judge_a': deepcopy(review), 'judge_b': deepcopy(review)},
                    'identity': {'candidate_alias': alias, 'candidate_model': f'SECRET_MODEL_{n}', 'original_run': 'SECRET_RUN',
                                 'original_task_id': ident, 'master_workbook': f'PRIVATE_MASTER_{n}.xlsm',
                                 'master_reviewer_destination': None, 'original_master_criterion_rows': {s: {c['id']: j+2 for j,c in enumerate(catalog['catalogs'][kind]['criteria'])} for s in ('Kriterienbewertung A','Kriterienbewertung B')},
                                 'original_response_identifier': {'task_id': ident, 'response_sha256': runtime.value_hash(candidate)}, 'stored_answer_correctness': True}}
    return {'responses': responses, 'sample': sample, 'manifest': {'dataset': {'identifier': 'synthetic-only', 'dataset_sha256': '0'*64}},
            'source_provenance': [], 'experiment_manifest_sha256': '1'*64}


def edit_cells(source, destination, edits):
    with ZipFile(source) as z: parts = {n: z.read(n) for n in z.namelist()}
    for part, addresses in edits.items():
        root = ET.fromstring(parts[part]); cells = {c.get('r'): c for c in root.findall('.//{*}sheetData/{*}row/{*}c')}
        for address, value in addresses.items():
            if isinstance(value, tuple) and value[0] == 'formula':
                cell = cells[address]
                for c in list(cell): cell.remove(c)
                cell.attrib.pop('t', None); ET.SubElement(cell, workbook.tag('f')).text = value[1]
            else: workbook.native.set_text(cells[address], value)
        parts[part] = ET.tostring(root)
    with ZipFile(destination, 'w', ZIP_DEFLATED) as z:
        for name, value in parts.items(): z.writestr(name, value)


def complete_submission(private, destination, *, assignment='primary', unresolved=False):
    manifest = runtime.read_json(private/'human_review_manifest.json'); meta = manifest['assignments'][assignment]
    snapshots = runtime.read_json(private/'scientific_inputs.json')[assignment]
    cells = {}
    for rid, loc in meta['locations'].items():
        p = snapshots[rid]; criteria = rubric.task_criteria(p['candidate']['task_type'])
        for row, c in zip(range(loc['criterion_first'], loc['criterion_last']+1), criteria):
            app = p['reference']['task_applicability'][c['id']]
            for col, value in {'G': 'Correct' if app else 'Not applicable', 'H': 'Synthetic human assessment.',
                               'I': 'Synthetic explicit claim', 'J': 'ja', 'K': ''}.items(): cells[col+str(row)] = value
    if unresolved:
        row = min(m['criterion_first'] for m in meta['locations'].values())
        cells.update({f'G{row}': '', f'J{row}': 'in progress', f'K{row}': 'Manual review: unresolved assessment; rubric conflict'})
    edit_cells(private/meta['issued_file'], destination, {'xl/worksheets/sheet2.xml': cells})


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.context = fixture()

    def test_predefined_counts_nested_and_eligible_only(self):
        result = human.sample_audit(self.context['sample'], self.context['responses'])
        self.assertEqual((len(result[10]), len(result[15])), (38,57)); self.assertLess(result[10], result[15])
        self.assertNotIn('candidate_03/synthetic-transkription-1', result[15])

    def test_existing_sample_manifests_read_only_without_real_generation(self):
        private=human.ROOT/'results/reviews/rubric_v2_standalone_v1_1/private'
        sample=runtime.read_json(private/'human_validation_sampling.json')
        eligible=runtime.jsonl(private/'response_eligibility.jsonl')
        responses={human._key(r['candidate_alias'],r['task_id']):{'candidate':{'task_id':r['task_id'],'task_type':r['task_type']}} for r in eligible if r['evaluation_eligible']}
        result=human.sample_audit(sample,responses)
        self.assertEqual({p:len(ids) for p,ids in result.items()},{10:38,15:57})

    def test_no_sample_redraw_and_bad_manifests(self):
        for mutation in ('duplicate','unknown','not_nested'):
            s=deepcopy(self.context['sample'])
            if mutation=='duplicate': s['subsets']['10_percent'][0]=s['subsets']['10_percent'][1]
            if mutation=='unknown': s['subsets']['10_percent'][0]='unknown'
            if mutation=='not_nested': s['subsets']['15_percent'].pop(0)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): human.sample_audit(s,self.context['responses'])

    def test_explicit_decisions(self):
        for percent,scope in ((None,['none']),(10,[]),(10,['none','binary']),(10,['unknown'])):
            with self.assertRaises(ValueError):human.select_responses(self.context['responses'],self.context['sample'],percent,scope)

    def test_disagreements_union_flags_and_overlap(self):
        ctx=deepcopy(self.context);keys=sorted(ctx['responses']);key=keys[0]
        review=ctx['responses'][key]['judges']['judge_b'];review['criterion_evaluations'][0]['status']='Mostly correct'
        chosen,reasons,report=human.select_responses(ctx['responses'],ctx['sample'],10,['ordinal','criterion'])
        self.assertEqual(report['disagreements'],{'binary':0,'ordinal':1,'criterion':1})
        self.assertIn(key,chosen);self.assertEqual(len(chosen),len(set(chosen)))
        self.assertTrue(any(r['kind']=='judge_disagreement' for r in reasons[key]))
        review['criterion_evaluations'][0].update(status=None,manual_review=True,manual_review_reasons=['unresolved_assessment'])
        chosen,reasons,report=human.select_responses(ctx['responses'],ctx['sample'],10,['none'])
        self.assertEqual(report['manual_responses'],1);self.assertIn(key,chosen)
        self.assertTrue(any(r['kind']=='incomplete_review' for r in reasons[key]))

    def test_binary_disagreement_and_additional_error(self):
        ctx=deepcopy(self.context); key=next(iter(ctx['responses']));r=ctx['responses'][key]['judges']['judge_b']
        r['criterion_evaluations'][0]['status']='Missing'
        r['additional_scientific_errors']=[{'evidence_quote':'Synthetic explicit claim','description':'Synthetic error','independent_verification':'Synthetic check','manual_review':True}]
        selected,reasons,report=human.select_responses(ctx['responses'],ctx['sample'],10,['binary'])
        self.assertEqual(report['disagreements']['binary'],1);self.assertIn(key,selected)
        self.assertTrue(any(x['kind']=='additional_scientific_error' for x in reasons[key]))

    def test_opaque_ids_reproducible_and_no_candidate_aliases(self):
        ctx=self.context;chosen,reasons,_=human.select_responses(ctx['responses'],ctx['sample'],15,['none'])
        assignments={k:'Human-'+k for k in rubric.TASKS}
        a=human.pseudonymize(ctx,chosen,reasons,assignments,b'k'*32);b=human.pseudonymize(ctx,chosen,reasons,assignments,b'k'*32)
        self.assertEqual(a,b);self.assertEqual(len({p['review_id'] for p in a[0]}),57)
        self.assertNotEqual(a[0],human.pseudonymize(ctx,chosen,reasons,assignments,b'x'*32)[0])
        for p in a[0]:
            self.assertRegex(p['review_id'],r'^HR-[0-9a-f]{32}$');self.assertNotIn('candidate_',p['review_id'])
            self.assertEqual(p['reviewer'],assignments[p['candidate']['task_type']])
            self.assertNotIn('solver_provenance',p['reference'])
        self.assertLess(len({p['candidate']['task_id'] for p in a[0]}),len(a[0]))
        group=[a[2][p['review_id']]['candidate_alias'] for p in a[0] if p['candidate']['task_type']=='hamming']
        self.assertNotEqual(group,sorted(group))

    def test_overlap_disabled_and_independent_explicit_extension(self):
        ctx=self.context;selected,reasons,_=human.select_responses(ctx['responses'],ctx['sample'],10,['none']);assign={k:'Primary' for k in rubric.TASKS}
        public,secondary,mapping=human.pseudonymize(ctx,selected,reasons,assign,b'k'*32);self.assertEqual(secondary,[])
        item=mapping[public[0]['review_id']]
        overlap={'enabled':True,'approved':True,'independent_distribution_confirmed':True,'responses':[{'candidate_alias':item['candidate_alias'],'task_id':item['original_task_id'],'secondary_reviewer':'Independent'}]}
        p,s,m=human.pseudonymize(ctx,selected,reasons,assign,b'k'*32,overlap)
        self.assertEqual(len(s),1);self.assertNotIn(s[0]['review_id'],[x['review_id'] for x in p]);self.assertEqual(m[s[0]['review_id']]['primary_review_id'],public[0]['review_id'])
        overlap['responses'][0]['secondary_reviewer']='Primary'
        with self.assertRaises(ValueError):human.pseudonymize(ctx,selected,reasons,assign,b'k'*32,overlap)

    def test_final_generation_refused_without_six_imports_and_approval(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'Human_Review.xlsm';private=Path(d)/'private'
            with self.assertRaises(ValueError):human.generate('unused',[],path,private,10,['none'],{},approved=False)
            with patch.object(human.judge,'experiment_data',return_value=(Path(d),{'experiment_schema_version':'1.1'})):
                with self.assertRaisesRegex(ValueError,'Six main'):human.generate('unused',[],path,private,10,['none'],{},approved=True)
            self.assertFalse(path.exists());self.assertFalse(private.exists())


class WorkbookImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name);cls.private=cls.root/'private';cls.path=cls.root/'Human_Review.xlsm'
        ctx=fixture();cls.context=ctx
        cls.result=human._generate(ctx,cls.path,cls.private,10,['none'],{k:'Primary '+k for k in rubric.TASKS},key=b'k'*32)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_structure_and_vba_preservation(self):
        sheets=workbook.worksheet_cells(self.path);self.assertEqual(tuple(sheets),workbook.SHEETS)
        with ZipFile(self.path) as a,ZipFile(rubric.TEMPLATE) as b:
            for name in ('xl/vbaProject.bin','xl/styles.xml','xl/theme/theme1.xml'):
                self.assertEqual(a.read(name),b.read(name))
            self.assertNotIn('xl/calcChain.xml',a.namelist());self.assertNotIn(b'macro="KriterienAktualisieren"',a.read('xl/drawings/drawing1.xml'))
            for name in a.namelist():
                if name.endswith('.xml') or name.endswith('.rels'):ET.fromstring(a.read(name))
        self.assertEqual(len(sheets['Aufgaben & Antworten']['formulas']),38)
        self.assertEqual(len(sheets['Kriterienbewertung B']['cells']),11)

    def test_all_inputs_original_and_distinct_response_ids(self):
        m=runtime.read_json(self.private/'human_review_mapping.json')['entries'];s=workbook.worksheet_cells(self.path)['Aufgaben & Antworten']['cells']
        self.assertEqual(len(m),38)
        for rid,entry in m.items():
            n=str(entry['assessment_location']['task_row']);source=self.context['responses'][entry['response_key']]['candidate']
            self.assertEqual(s['B'+n],rid);self.assertEqual(s['C'+n],'');self.assertEqual(s['D'+n],source['question']);self.assertEqual(s['E'+n],source['explanation'])

    def test_private_json_schemas_match_generated_artifacts(self):
        for filename in ('mapping','manifest'):
            value=runtime.read_json(self.private/f'human_review_{filename}.json')
            self.assertTrue(human.validate_private_schema(filename,value))
            bad=deepcopy(value);bad['schema_version']='unrecognized'
            with self.assertRaises(ValueError):human.validate_private_schema(filename,bad)
        bad=runtime.read_json(self.private/'human_review_manifest.json');bad['researcher_decisions_approved']=1
        with self.assertRaises(ValueError):human.validate_private_schema('manifest',bad)

    def test_no_private_data_in_any_workbook_part(self):
        with ZipFile(self.path) as z:
            raw=b'\n'.join(z.read(n) for n in z.namelist())
            for forbidden in (b'SECRET_MODEL',b'SECRET_RUN',b'PRIVATE_MASTER',b'PRIVATE_SENTINEL',b'candidate_01',b'candidate_02',b'candidate_03',b'stratified_validation',b'judge_disagreement'):
                self.assertNotIn(forbidden,raw)
            self.assertNotIn(b'/Users/',z.read('xl/workbook.xml'))

    def test_dimension_dropdowns_and_current_color_rules(self):
        sheets=workbook.worksheet_cells(self.path);s=sheets['Kriterienbewertung A']
        self.assertTrue(s['validations']);priorities=[]
        for cf in s['conditional_formats']:
            for rule in cf['rules']:
                priorities.append(rule['attributes']['priority'])
                self.assertFalse(any('Insufficient' in f or 'Not assessable' in f for f in rule['formulas']))
        self.assertEqual(len(priorities),len(set(priorities)))
        self.assertIn('"Not applicable"',[f for cf in s['conditional_formats'] for r in cf['rules'] for f in r['formulas']])

    def test_template_fidelity_columns_styles_widths_and_navigation(self):
        def expanded_columns(root):
            return {n:{k:v for k,v in col.attrib.items() if k not in ('min','max')}
                    for col in (root.find(workbook.tag('cols')) or [])
                    for n in range(int(col.get('min')),int(col.get('max'))+1)}
        with ZipFile(self.path) as actual, ZipFile(rubric.TEMPLATE) as original:
            for i in (2,3,5,6):
                a,b=(ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')) for z in (actual,original))
                self.assertEqual(expanded_columns(a),expanded_columns(b))
                self.assertEqual(ET.tostring(a.find(workbook.tag('sheetViews'))),ET.tostring(b.find(workbook.tag('sheetViews'))))
            for i in (2,3):
                root=ET.fromstring(actual.read(f'xl/worksheets/sheet{i}.xml'))
                self.assertTrue(all(len(row)==11 for row in root.find(workbook.tag('sheetData'))))
            a,b=(ET.fromstring(z.read('xl/worksheets/sheet4.xml')) for z in (actual,original))
            widths_a,widths_b=expanded_columns(a),expanded_columns(b)
            for n,old in enumerate((1,2,3,4,5,7,8,9,14),1):self.assertEqual(widths_a[n],widths_b[old])
            self.assertEqual(len(a.find(workbook.tag('sheetData'))[0]),9)
            for sheet in (a,ET.fromstring(actual.read('xl/worksheets/sheet2.xml'))):
                self.assertIsNotNone(sheet.find(workbook.tag('hyperlinks')))
            self.assertEqual(ET.tostring(ET.fromstring(actual.read('xl/workbook.xml')).find(workbook.tag('definedNames'))),
                             ET.tostring(ET.fromstring(original.read('xl/workbook.xml')).find(workbook.tag('definedNames'))))
        source=rubric.workbook_source()['Aufgaben & Antworten']['formulas']['G2']['text']
        for addr,value in workbook.worksheet_cells(self.path)['Aufgaben & Antworten']['formulas'].items():
            self.assertEqual(value['text'],workbook.native.translate(source,int(addr[1:])-2))

    def test_reference_resource_is_blinded_complete_and_hash_bound(self):
        from html import unescape
        manifest=runtime.read_json(self.private/'human_review_manifest.json')
        reference=self.path.with_name(self.path.stem+'_References.html')
        text=unescape(reference.read_text())
        snapshots=runtime.read_json(self.private/'scientific_inputs.json')['primary']
        self.assertEqual(runtime.digest(reference),manifest['assignments']['primary']['scientific_reference']['sha256'])
        self.assertEqual(reference.read_bytes(),(self.private/'primary_references.html').read_bytes())
        for rid,p in snapshots.items():
            self.assertIn(rid,text);self.assertNotIn(p['candidate']['task_id'],text)
            self.assertIn(p['reference']['reference_evidence']['synthetic'],text)
            for cid in p['reference']['task_applicability']:self.assertIn(cid,text)
        for forbidden in ('SECRET_MODEL','SECRET_RUN','PRIVATE_MASTER','PRIVATE_SENTINEL','candidate_01','stratified_validation'):
            self.assertNotIn(forbidden,text)

    def test_fixed_reviewer_assignment_and_invented_technical_columns_refused(self):
        root,private=self._fresh_private();bad=root/'bad.xlsm'
        edit_cells(self.path,bad,{'xl/worksheets/sheet4.xml':{'H2':'Reassigned'}})
        with self.assertRaisesRegex(ValueError,'Immutable'):human.import_workbook(private,bad,root/'import',finalized=True)

    def _fresh_private(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name)
        import shutil
        shutil.copytree(self.private,root/'private');return root,root/'private'

    def test_completed_import_archive_and_explicit_unblinding(self):
        root,private=self._fresh_private();submitted=root/'completed.xlsm';complete_submission(private,submitted)
        with self.assertRaises(ValueError):human.import_workbook(private,submitted,root/'blocked')
        report=human.import_workbook(private,submitted,root/'import',finalized=True);self.assertEqual(report['complete_reviews'],38)
        self.assertEqual((root/'import/submitted.xlsm').read_bytes(),submitted.read_bytes())
        reviews=runtime.jsonl(root/'import/human_reviews.jsonl');self.assertFalse(any('association' in r for r in reviews))
        with self.assertRaisesRegex(ValueError,'Duplicate'):human.import_workbook(private,submitted,root/'duplicate',finalized=True)
        with self.assertRaises(ValueError):human.unblind(private,root/'import',root/'noauth')
        result=human.unblind(private,root/'import',root/'unblinded',authorized=True);self.assertEqual(result['unblinded_reviews'],38)
        rows=runtime.jsonl(root/'unblinded/matched_assessments.jsonl');self.assertEqual(len(metrics.analysis_population(rows,'validation')),38)
        self.assertEqual(len(metrics.analysis_population(rows,'targeted')),0)
        self.assertTrue(all(r['association']['original_task_id']==r['review']['task_id'] for r in rows))
        self.assertEqual(len(metrics.paired_classifications(rows,'judge_a','human_primary',membership='validation')),38)
        self.assertEqual(len(runtime.read_json(root/'unblinded/worksheet_rows.json')['rows']),self.result['criterion_rows'])
        excel=runtime.read_json(root/'unblinded/worksheet_rows.json')
        for binding,row in zip(excel['row_associations'],excel['rows']):
            self.assertEqual((binding['task_id'],binding['criterion_id']),(row[1],row[2]))
            self.assertEqual(set(binding['master_rows_by_sheet']),{'Kriterienbewertung A','Kriterienbewertung B'})

    def test_incomplete_preserved_not_silently_correct(self):
        root,private=self._fresh_private();submitted=root/'incomplete.xlsm';complete_submission(private,submitted,unresolved=True)
        report=human.import_workbook(private,submitted,root/'import',finalized=True)
        self.assertEqual(report['incomplete_reviews'],1);self.assertEqual(report['invalid_reviews'],0)
        rows=runtime.jsonl(root/'import/human_reviews.jsonl');incomplete=next(r for r in rows if not r['complete'])
        self.assertEqual(incomplete['label'],'no status');self.assertIsNone(incomplete['binary_label'])
        self.assertEqual(incomplete['review']['criterion_evaluations'][0]['manual_review_reasons'],['unresolved_assessment','rubric_conflict'])

    def test_unresolved_applicability_uses_existing_null_reason_contract(self):
        root,private=self._fresh_private();good=root/'good.xlsm';complete_submission(private,good)
        bad=root/'unresolved.xlsm'
        edit_cells(good,bad,{'xl/worksheets/sheet2.xml':{'G2':'','J2':'in progress','K2':'Applicability: unresolved'}})
        report=human.import_workbook(private,bad,root/'import',finalized=True)
        self.assertEqual(report['incomplete_reviews'],1);self.assertEqual(report['invalid_reviews'],0)
        item=next(r for r in runtime.jsonl(root/'import/human_reviews.jsonl') if not r['complete'])['review']['criterion_evaluations'][0]
        self.assertIsNone(item['task_level_applicable'])

    def test_human_additional_errors_and_calculations_preserved_separately(self):
        root,private=self._fresh_private();good=root/'good.xlsm';complete_submission(private,good)
        content={'additional_scientific_errors':[{'evidence_quote':'Synthetic explicit claim','description':'Synthetic independently noted error','independent_verification':'Synthetic verification fixture','manual_review':True}],
                 'verification_calculations':[{'tool':'synthetic Python fixture','calculation':'synthetic arithmetic','input':'1+1','result':'2'}]}
        note=('Additional error: Synthetic independently noted error\nEvidence: Synthetic explicit claim\nIndependent verification: Synthetic verification fixture\n\n'
              'Calculation: synthetic arithmetic\nTool: synthetic Python fixture\nInput: 1+1\nResult: 2')
        submitted=root/'with_checks.xlsm';edit_cells(good,submitted,{'xl/worksheets/sheet4.xml':{'I2':note}})
        report=human.import_workbook(private,submitted,root/'import',finalized=True);self.assertEqual(report['invalid_reviews'],0)
        r=next(r for r in runtime.jsonl(root/'import/human_reviews.jsonl') if r['manual_review_flags'])
        self.assertEqual(r['review']['additional_scientific_errors'],content['additional_scientific_errors'])
        self.assertEqual(r['review']['verification_calculations'],content['verification_calculations'])
        self.assertEqual(r['task_reviewer_note'],note)
        self.assertEqual(r['label'],'correct') # Shared rubric: preserve the flag; do not invent an aggregation override.

    def test_missing_assessments_reported_without_invention(self):
        root,private=self._fresh_private();report=human.import_workbook(private,self.path,root/'import',finalized=True)
        self.assertEqual(report['invalid_reviews'],38);self.assertEqual(report['valid_reviews'],0)
        self.assertEqual(runtime.jsonl(root/'import/human_reviews.jsonl'),[])
        with self.assertRaisesRegex(ValueError,'Technical validation'):human.unblind(private,root/'import',root/'blocked',authorized=True)

    def test_resaved_zip_duplicate_and_import_tampering(self):
        root,private=self._fresh_private();submitted=root/'completed.xlsm';complete_submission(private,submitted)
        human.import_workbook(private,submitted,root/'import',finalized=True)
        resaved=root/'resaved.xlsm'
        with ZipFile(submitted) as z,ZipFile(resaved,'w') as out:
            for name in reversed(z.namelist()):out.writestr(name,z.read(name))
        self.assertNotEqual(submitted.read_bytes(),resaved.read_bytes())
        with self.assertRaisesRegex(ValueError,'Duplicate'):human.import_workbook(private,resaved,root/'duplicate',finalized=True)
        (root/'import/human_reviews.jsonl').write_text('')
        with self.assertRaisesRegex(ValueError,'changed'):human.unblind(private,root/'import',root/'blocked',authorized=True)

    def test_generation_refuses_overwrite_and_bad_assignments(self):
        with self.assertRaises(FileExistsError):human._generate(self.context,self.path,self.private,10,['none'],{},key=b'k'*32)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):human._generate(self.context,Path(d)/'new.xlsm',Path(d)/'p',10,['none'],{},key=b'k'*32)

    def test_literal_formulas_unicode_and_crlf_inputs_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);context=deepcopy(self.context)
            for data in context['responses'].values():
                data['candidate']['question']='=Literal question\r\nαβ'
                data['candidate']['explanation']='=Literal explanation\r\nSynthetic explicit claim'
            human._generate(context,root/'book.xlsm',root/'p',10,['none'],{k:'Primary' for k in rubric.TASKS},key=b'k'*32)
            sheets=workbook.worksheet_cells(root/'book.xlsm');cells=sheets['Aufgaben & Antworten']['cells']
            self.assertEqual(cells['D2'],'=Literal question\r\nαβ');self.assertEqual(cells['E2'],'=Literal explanation\r\nSynthetic explicit claim')
            self.assertNotIn('D2',sheets['Aufgaben & Antworten']['formulas'])

    def test_overlap_generates_separate_blank_workbook_and_independent_import(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);private=root/'p';first=next(k for k in self.context['responses'] if self.context['responses'][k]['candidate']['task_id'] in self.context['sample']['subsets']['10_percent'])
            data=self.context['responses'][first]
            overlap={'enabled':True,'approved':True,'independent_distribution_confirmed':True,'responses':[{'candidate_alias':data['identity']['candidate_alias'],'task_id':data['candidate']['task_id'],'secondary_reviewer':'Secondary isolated reviewer'}]}
            human._generate(self.context,root/'Human_Review.xlsm',private,10,['none'],{k:'Primary' for k in rubric.TASKS},key=b'k'*32,overlap=overlap)
            self.assertTrue((root/'Human_Review_Overlap.xlsm').is_file())
            cells=workbook.worksheet_cells(root/'Human_Review_Overlap.xlsm')['Kriterienbewertung A']['cells']
            self.assertTrue(all(not value for addr,value in cells.items() if addr.startswith('G') and addr!='G1'))
            completed=root/'secondary.xlsm';complete_submission(private,completed,assignment='overlap')
            result=human.import_workbook(private,completed,root/'import',assignment='overlap',finalized=True)
            self.assertEqual(result['complete_reviews'],1)

    def test_targeted_and_sample_memberships_remain_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ctx=deepcopy(self.context);key=next(iter(ctx['responses']))
            ctx['responses'][key]['judges']['judge_a']['criterion_evaluations'][0].update(manual_review=True,manual_review_reasons=['rubric_conflict'])
            private=root/'p';human._generate(ctx,root/'book.xlsm',private,10,['none'],{k:'Primary' for k in rubric.TASKS},key=b'k'*32)
            completed=root/'done.xlsm';complete_submission(private,completed)
            human.import_workbook(private,completed,root/'import',finalized=True);human.unblind(private,root/'import',root/'u',authorized=True)
            v=runtime.jsonl(root/'u/validation_population.jsonl');t=runtime.jsonl(root/'u/targeted_population.jsonl')
            self.assertEqual(len(v),38);self.assertEqual(len(t),1);self.assertIn(t[0]['review_id'],{x['review_id'] for x in v})

    def test_provenance_and_input_tampering_rejected(self):
        for part,cell,value in [('xl/worksheets/sheet4.xml','B2','WRONG'),('xl/worksheets/sheet4.xml','E2','Changed explanation'),('xl/worksheets/sheet2.xml','C2','VC-FAKE'),('xl/worksheets/sheet2.xml','G2',('formula','1+1'))]:
            root,private=self._fresh_private();p=root/'bad.xlsm';edit_cells(self.path,p,{part:{cell:value}})
            with self.subTest(cell=cell),self.assertRaises(ValueError):human.import_workbook(private,p,root/'import',finalized=True)
        root,private=self._fresh_private();(private/'human_review_mapping.json').write_text('{}')
        with self.assertRaises(ValueError):human.import_workbook(private,self.path,root/'import',finalized=True)

    def test_invalid_status_and_manual_indicator_retained_as_errors(self):
        for col,value in [('G','Insufficient'),('G','Bogus'),('K','Manual review: unknown label')]:
            root,private=self._fresh_private();good=root/'good.xlsm';complete_submission(private,good);bad=root/'bad.xlsm'
            edit_cells(good,bad,{'xl/worksheets/sheet2.xml':{col+'2':value}})
            report=human.import_workbook(private,bad,root/'import',finalized=True);self.assertEqual(report['invalid_reviews'],1)


class HumanNotesTests(unittest.TestCase):
    def test_explicit_status_representation_and_no_ordinary_prose_inference(self):
        for status,app,claim in [('Correct',True,'present'),('Incorrect',True,'present'),('Not applicable',True,'absent'),('Not applicable',False,'not_task_applicable'),(None,True,'unresolved')]:
            f=human_notes.criterion_fields(status,'in progress' if status is None else 'ja','ordinary comment','VC',app)
            self.assertEqual(f['vc_claim_applicability'],claim)
            self.assertEqual(f['manual_review'],status is None)
        f=human_notes.criterion_fields('Incorrect','ja','verbatim note','RE',True)
        self.assertEqual(f['manual_review_reasons'],['re_incorrect'])
        self.assertEqual(human_notes.task_fields('A concern without a formal error claim.'),{'additional_scientific_errors':[],'verification_calculations':[]})

    def test_no_silent_applicability_overrides_or_malformed_error_blocks(self):
        with self.assertRaises(ValueError):human_notes.criterion_fields('Correct','ja','Applicability: no','RE',True)
        for note in ('Additional error: incomplete','Calculation: missing fields','Additional error: bad\nEvidence: x\nUnknown: y'):
            with self.subTest(note=note),self.assertRaises(ValueError):human_notes.task_fields(note)

    def test_multiple_errors_checks_unicode_continuations_and_explicit_flags(self):
        note='Additional error: α\nEvidence: β\nIndependent verification: γ\n  δ\n\nAdditional error: ε\nEvidence: ζ\nIndependent verification: η'
        fields=human_notes.task_fields(note)
        self.assertEqual(len(fields['additional_scientific_errors']),2)
        self.assertEqual(fields['additional_scientific_errors'][0]['independent_verification'],'γ\nδ')
        f=human_notes.criterion_fields(None,'in progress','Manual review: rubric conflict; reference conflict\nApplicability: unresolved','VC',True)
        self.assertIsNone(f['task_level_applicable']);self.assertEqual(set(f['manual_review_reasons']),{'rubric_conflict','reference_conflict','unresolved_applicability','unresolved_assessment'})


class AnalysisTests(unittest.TestCase):
    def test_synthetic_kappa_confusion_and_unresolved_denominators(self):
        a=metrics.agreement([('correct','correct'),('incorrect','incorrect'),('no status','correct')],binary=True)
        self.assertEqual(a['kappa'],1);self.assertEqual(a['evaluable_pairs'],2);self.assertEqual(a['unresolved_pairs'],1)
        self.assertEqual(a['by_label']['correct']['f1'],1)
        self.assertIsNone(metrics.agreement([('correct','correct')])['kappa'])
        self.assertEqual(metrics.agreement([('incorrect','incorrect'),('correct','correct')],weighting='quadratic')['kappa'],1)
        with self.assertRaises(ValueError):metrics.agreement([('bogus','correct')])

    def test_human_overlap_pairs_and_matched_caeer_populations(self):
        rows=[]
        for i,label in enumerate(('mostly incorrect','correct','correct')):
            rows.append({'analysis_join_key':str(i),'human_role':'primary','reviewer':'Primary','label':label,'validation_sample_member':True,'targeted_member':i==0,
                         'association':{'candidate_alias':'synthetic-candidate','stored_answer_correctness':True},'review':{'task_type':'hamming'},
                         'judge_classifications':{'judge_a':{'label':'correct'},'judge_b':{'label':'no status' if i==2 else 'mostly correct'}}})
        result=metrics.matched_caeer(rows,'human');strict=metrics.matched_caeer(rows,'human',strict=True)
        self.assertEqual((result['numerator'],result['denominator']),(1,2));self.assertEqual(strict['numerator'],0)
        overlap={**deepcopy(rows[0]),'human_role':'overlap','reviewer':'Independent','label':'incorrect'}
        pairs=metrics.paired_classifications(rows+[overlap],'human_primary','human_overlap',membership='validation')
        self.assertEqual(pairs,[('mostly incorrect','incorrect')])
        with self.assertRaises(ValueError):metrics.matched_caeer(rows+[overlap],'human')


class MainImportGateTests(unittest.TestCase):
    def test_all_six_trusted_imports_and_provenance_gates(self):
        # Trusted judge primitives are already regression-tested separately.
        # This isolates the new gate with 704 wholly synthetic review records.
        from contextlib import ExitStack
        with tempfile.TemporaryDirectory() as d, ExitStack() as stack:
            root=Path(d);exp=root/'experiment';(exp/'private').mkdir(parents=True);(exp/'import_history').mkdir()
            original_root=human.ROOT;prompt='llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt'
            (root/prompt).parent.mkdir(parents=True);(root/prompt).write_bytes((original_root/prompt).read_bytes())
            config={'judge_a':{'model':'GPT-6.2 Sol','reasoning_effort':'High'},'judge_b':{'model':'GPT-6.2 Astra','reasoning_effort':'High'}}
            (root/'results/reviews').mkdir(parents=True);runtime.write_json(root/'results/reviews/current_judge_configuration.v1_1.json',config)
            runtime.write_json(exp/'private/human_validation_sampling.json',{'dataset_sha256':'synthetic-input-hash'})
            runtime.write_json(exp/'private/experiment_manifest.json',{'fixture':True})
            manifest={'experiment_schema_version':'1.1','authoritative_template_sha256':runtime.digest(rubric.TEMPLATE),'dataset':{'task_input_set_sha256':'synthetic-input-hash'},'candidates':{}}
            c=deepcopy(next(v for v in fixture()['responses'].values() if v['candidate']['task_type']=='hamming'))
            trusted={};imports={};directories=[];master_cells={}
            for number,count in enumerate((140,133,79),1):
                alias=f'candidate_{number:02d}';source=root/'sources'/alias;source.mkdir(parents=True)
                candidates={};refs={};records=[];cells={}
                for i in range(count):
                    ident=f'synthetic-gate-{i}';candidate={**deepcopy(c['candidate']),'task_id':ident};reference={**deepcopy(c['reference']),'task_id':ident}
                    review={**deepcopy(c['judges']['judge_a']),'task_id':ident};records.append(review);candidates[ident]=candidate;refs[ident]=reference
                    for j, criterion in enumerate(review['criterion_evaluations']):
                        row=i*len(review['criterion_evaluations'])+j+2
                        cells['B'+str(row)]=ident;cells['C'+str(row)]=criterion['criterion_id']
                runtime.write_jsonl(source/'responses.jsonl',list(candidates.values()))
                master=root/f'master_{alias}.xlsm';master.write_bytes(b'synthetic master provenance fixture only');master_cells[str(master)]={s:{'cells':cells} for s in ('Kriterienbewertung A','Kriterienbewertung B')}
                manifest['candidates'][alias]={'model':'PRIVATE_SYNTHETIC_MODEL','experiment_id':'synthetic-only','master_workbook':master.name,'master_workbook_sha256':runtime.digest(master),'stored_answer_correctness':{i:True for i in candidates},'source_sha256':{str((source/'responses.jsonl').relative_to(root)):runtime.digest(source/'responses.jsonl')},'source_run_metadata':[{'run_id':'synthetic-only','source_directory':str(source.relative_to(root))}]}
                for slot in ('judge_a','judge_b'):
                    pid=slot+'_'+alias;directory=root/'imports'/pid;(directory/'raw_returned_outputs/accepted').mkdir(parents=True)
                    runtime.write_jsonl(directory/'validated_reviews.jsonl',records);runtime.write_json(directory/'import_manifest.json',{'fixture':pid})
                    for r in records:runtime.write_json(directory/'raw_returned_outputs/accepted'/(runtime.value_hash(r['task_id'])+'.json'),r)
                    package={'package_id':pid,'candidate_alias':alias,'judge_slot':slot,'files_sha256':{'judge_prompt.txt':runtime.digest(root/prompt)}}
                    entries=[{'validation':{'review':r}} for r in records]
                    provenance={'execution_metadata':{'model':config[slot]['model'],'reasoning_configuration':'High'},'validated_reviews_sha256':runtime.digest(directory/'validated_reviews.jsonl')}
                    imports[str(directory)]=(manifest,package,entries,provenance);trusted[pid]=(manifest,package,candidates,refs,rubric.load_catalog());directories.append(directory)
                    snapshot=runtime.value_hash({'package_id':pid,'assessment_records':sorted(runtime.value_hash(r) for r in records)})
                    runtime.write_json(exp/'import_history'/(snapshot+'.json'),{'package_id':pid,'import_manifest_sha256':runtime.digest(directory/'import_manifest.json')})
            original_reader=rubric.workbook_source
            stack.enter_context(patch.object(human,'ROOT',root));stack.enter_context(patch.object(human.judge,'experiment_data',return_value=(exp,manifest)))
            stack.enter_context(patch.object(human.judge,'verified_import',side_effect=lambda e,p:imports[str(p)]));stack.enter_context(patch.object(human.judge,'trusted_package',side_effect=lambda e,p:trusted[p]))
            stack.enter_context(patch.object(rubric,'workbook_source',side_effect=lambda path=rubric.TEMPLATE:master_cells.get(str(path)) or original_reader(path)))
            stack.enter_context(patch.object(human,'sample_audit')) # Sample semantics have independent real-manifest and synthetic tests.
            result=human.load_main(exp,directories);self.assertEqual(len(result['responses']),352);self.assertEqual(len(result['source_provenance']),6)
            self.assertTrue(all(v['identity']['original_response_identifier']['response_line']>=1 for v in result['responses'].values()))
            with self.assertRaises(ValueError):human.load_main(exp,directories[:-1]+[directories[0]])
            provenance=imports[str(directories[0])][3];provenance['execution_metadata']['reasoning_configuration']='not High'
            with self.assertRaisesRegex(ValueError,'assignment metadata'):human.load_main(exp,directories)
            provenance['execution_metadata']['reasoning_configuration']='High'
            receipt=next((exp/'import_history').glob('*.json'));receipt.unlink()
            with self.assertRaisesRegex(ValueError,'receipt missing'):human.load_main(exp,directories)


if __name__=='__main__': unittest.main()

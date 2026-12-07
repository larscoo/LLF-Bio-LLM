"""Synthetic-only policy, immutable scientific baseline and Excel formula tests."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile,ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_adjudication as adj,review_consolidation as c
from llm_experiments import review_workbooks as native,judge_review_runtime as rt,human_ooxml
from tests.test_review_consolidation import synthetic_entries
from tests.test_master_cell_order import native_ordered_fixture_parts


def state(label='correct',**changes):
    return {'present':True,'valid':True,'complete':True,'label':label,**changes}


def cases():
    result=[]
    for a,b,h in product(adj.LABELS,adj.LABELS,[None,*adj.LABELS]):
        s={'judge_a':state(a),'judge_b':state(b),'human':state(h,present=h is not None)}
        result.append({'eligible':True,'states':s,'expected':adj.decide(True,**s)})
    for slot,field,value in [('human','valid',False),('human','complete',False),('human','label','unknown'),('judge_a','complete',False),('judge_b','present',False)]:
        s={'judge_a':state(),'judge_b':state(),'human':state(present=slot=='human')};s[slot][field]=value
        result.append({'eligible':True,'states':s,'expected':adj.decide(True,**s)})
    s={'judge_a':state(),'judge_b':state(),'human':state()}
    result.append({'eligible':False,'states':s,'expected':adj.decide(False,**s)})
    return result


class AdjudicationPolicyTests(unittest.TestCase):
    def test_exact_ordinal_consensus_without_human(self):
        for label in adj.LABELS:
            d=adj.decide(True,state(label),state(label))
            self.assertEqual(d['final_explanation_classification'],label)
            self.assertEqual(d['adjudication_source'],'judge_consensus')
            self.assertEqual(d['final_binary_classification'],rubric.binary_label(label))

    def test_ordinal_disagreement_including_binary_agreement_is_unresolved(self):
        for a,b in product(adj.LABELS,repeat=2):
            if a==b:continue
            d=adj.decide(True,state(a),state(b))
            self.assertIsNone(d['final_explanation_classification']);self.assertTrue(d['requires_manual_adjudication'])
        self.assertEqual(rubric.binary_label('correct'),rubric.binary_label('mostly correct'))

    def test_human_overrides_all_judge_configurations_without_mutation(self):
        for a,b,h in product(adj.LABELS,repeat=3):
            states=[state(a),state(b),state(h)];before=deepcopy(states)
            d=adj.decide(True,*states)
            self.assertEqual(d['final_explanation_classification'],h)
            self.assertEqual(d['adjudication_source'],'human_review');self.assertEqual(states,before)

    def test_invalid_incomplete_or_unresolved_human_blocks_consensus(self):
        for changes in ({'valid':False},{'complete':False},{'label':None},{'label':'invalid'}):
            d=adj.decide(True,state(),state(),state(**changes))
            self.assertIsNone(d['final_explanation_classification']);self.assertEqual(d['rule'],'3')
            self.assertIn('no_judge_fallback',d['reason'])

    def test_missing_or_invalid_judges_never_form_consensus(self):
        for missing in (None,state(present=False),state(valid=False),state(complete=False),state(label=None)):
            self.assertTrue(adj.decide(True,missing,state())['requires_manual_adjudication'])
        self.assertEqual(adj.decide(True,None,None,state('incorrect'))['rule'],'1')

    def test_excluded_never_receive_classification(self):
        for case in cases():
            d=adj.decide(False,**case['states'])
            self.assertIsNone(d['final_explanation_classification']);self.assertIsNone(d['final_binary_classification'])
            self.assertEqual(d['adjudication_source'],'ineligible_response');self.assertFalse(d['requires_manual_adjudication'])


class AdjudicationWorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='adjudication_');cls.root=Path(cls.temp.name)
        cls.entries=synthetic_entries();cls.original=cls.root/'original.xlsm';cls.base=cls.root/'base.xlsm';cls.output=cls.root/'final.xlsm'
        parts,_=native.prepare_parts(rubric.TEMPLATE,[(e['task'],e['response']) for e in cls.entries])
        with ZipFile(cls.original,'x',ZIP_DEFLATED) as z:
            for name,data in native_ordered_fixture_parts(parts).items():z.writestr(name,data)
        c.build_workbook(cls.original,cls.base,cls.entries)
        cls.states={e['task']['id']:{s:state(c.aggregate(e['reviews'][s])['label']) for s in ('judge_a','judge_b','human')} for e in cls.entries}
        cls.decisions={tid:adj.decide(True,**s) for tid,s in cls.states.items()}
        cls.proof=adj.apply_workbook(cls.base,cls.output,cls.entries,cls.states,cls.decisions,applied_date='2026-12-07')

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_exact_layout_and_preserved_independent_work(self):
        out=rubric.workbook_source(self.output);before=rubric.workbook_source(self.base)
        self.assertEqual(out['Aufgaben & Antworten']['cells']['N1'],'Finale Bewertung')
        self.assertEqual(self.proof['main_layout']['main_columns'],21);self.assertEqual(len(out),9)
        with ZipFile(self.base) as old,ZipFile(self.output) as new:
            for i in (2,3,5,6,7,8):self.assertEqual(old.read(f'xl/worksheets/sheet{i}.xml'),new.read(f'xl/worksheets/sheet{i}.xml'))
            self.assertEqual(old.read('xl/vbaProject.bin'),new.read('xl/vbaProject.bin'))
        for address,value in before['Aufgaben & Antworten']['cells'].items():
            if address.startswith('N'):continue
            self.assertEqual(out['Aufgaben & Antworten']['cells'].get(address,''),value)
        self.assertEqual(c.validate_cell_storage(self.output)['physical_cell_order'],'pass')

    def test_each_final_is_formula_driven_with_source_provenance(self):
        out=rubric.workbook_source(self.output);main=out['Aufgaben & Antworten']
        for n in range(2,9):
            self.assertIn('COUNTIF',main['formulas']['N'+str(n)]['text'])
            self.assertEqual(out['Adjudikation']['cells']['I'+str(n)],'human_review')
            self.assertEqual(out['Adjudikation']['formulas']['J'+str(n)]['text'],"'Aufgaben & Antworten'!N"+str(n))
        self.assertFalse(self.proof['native_final_acceptance']=='passed')

    def test_scientific_changes_or_final_formula_tampering_rejected(self):
        for part,address,value in [('sheet2.xml','G2','Incorrect'),('sheet4.xml','N2','incorrect')]:
            bad=self.root/('bad_'+part+'.xlsm')
            human_ooxml.edit_cells(self.output,bad,{'xl/worksheets/'+part:{address:value}})
            with self.assertRaises((ValueError,KeyError)):
                adj.verify_workbook(bad,self.base,self.entries,self.states,self.decisions)

    def test_versioned_export_keeps_baseline_and_inputs_separate(self):
        states={e['response_key']:self.states[e['task']['id']] for e in self.entries}
        decisions={e['response_key']:self.decisions[e['task']['id']] for e in self.entries}
        rows=adj.export_analysis(self.entries,states,decisions,self.root/'export',authority={'synthetic':True})
        for e,row in zip(self.entries,rows):
            baseline=c.response_record(e)
            self.assertTrue(all(row[k]==v for k,v in baseline.items() if k not in ('adjudicated','adjudication_status')))
            self.assertIsNone(row['confirmed_explanation_classification'])
            self.assertEqual(row['pre_adjudication_response_sha256'],rt.value_hash(baseline))
            self.assertEqual(row['reviews'],baseline['reviews'])
            self.assertEqual(row['adjudication_status'],'finalized_human_review')
            self.assertEqual(row['adjudication']['pre_adjudication_status'],baseline['adjudication_status'])

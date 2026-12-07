"""Workbook-authoritative Rubric v2.0 and historical version isolation."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from dataset_pipeline import rubric_v20 as v2
from dataset_pipeline import rubrics


class RubricV20Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = v2.load_catalog()

    def statuses(self, kind='hamming', value='Correct'):
        return {c['id']: value for c in self.catalog['catalogs'][kind]['criteria']}

    def test_source_derived_counts_and_verbatim_workbook_text(self):
        criteria = [c for t in self.catalog['catalogs'].values() for c in t['criteria']]
        with zipfile.ZipFile(v2.TEMPLATE) as z:
            shared = [''.join(t.text or '' for t in item.findall('.//{*}t')) for item in ET.fromstring(z.read('xl/sharedStrings.xml'))]
            hidden = ET.fromstring(z.read('xl/worksheets/sheet6.xml'))
            values = {c.get('r'): shared[int(c.findtext('{*}v'))] for c in hidden.findall('.//{*}c') if c.get('t') == 's'}
        source_ids = [v for address,v in values.items() if address.startswith('C') and v.startswith(('RE-','VC-'))]
        self.assertEqual(len(criteria), len(source_ids))
        self.assertEqual({c['id'] for c in criteria}, set(source_ids))
        self.assertEqual(self.catalog['criterion_counts']['total'], len(source_ids))
        self.assertEqual(self.catalog['criterion_counts']['by_dimension'],dict(Counter(ident.split('-')[0] for ident in source_ids)))
        for c in criteria:
            row = c['source_cells']['description'].split('!')[1][1:]
            self.assertEqual(c['description'], values['E'+row])
            self.assertEqual(c['applicability'], values['F'+row])
        self.assertEqual(self.catalog['source']['sha256'], hashlib.sha256(v2.TEMPLATE.read_bytes()).hexdigest())

    def test_only_explicit_version_selects_v2(self):
        self.assertEqual(rubrics.load_catalog('2.0'), self.catalog)
        self.assertEqual(rubrics.load_catalog()['version'], '1.1')
        self.assertEqual(rubrics.load_catalog('1.0')['version'], '1.0')
        self.assertEqual(rubrics.load_catalog('1.1')['version'], '1.1')

    def test_criterion_content_or_metadata_drift_is_rejected(self):
        broken = deepcopy(self.catalog)
        broken['catalogs']['hamming']['criteria'][0]['description'] += ' '
        with self.assertRaises(ValueError): v2.validate_catalog(broken)
        broken = deepcopy(self.catalog); broken['version'] = '1.1'
        with self.assertRaises(ValueError): v2.validate_catalog(broken)

    def test_exact_status_lists_and_re_vc_separation(self):
        self.assertEqual(self.catalog['statuses']['RE'], ['Correct','Mostly correct','Mostly incorrect','Incorrect','Missing','Not applicable'])
        self.assertEqual(self.catalog['statuses']['VC'], ['Correct','Incorrect','Not applicable'])
        for value in ('Mostly correct','Mostly incorrect','Missing','Not assessable','Insufficient'):
            statuses = self.statuses(); statuses['VC-H1'] = value
            with self.assertRaises(ValueError): v2.validate_statuses(statuses, 'hamming', complete=True)
        for value in ('Mostly correct','Mostly incorrect','Missing'):
            statuses = self.statuses(); statuses['RE-H1'] = value
            v2.validate_statuses(statuses, 'hamming', complete=True)

    def test_missing_unknown_criteria_and_unrated_are_validated(self):
        missing = self.statuses(); missing.pop('RE-H1')
        with self.assertRaises(ValueError): v2.validate_statuses(missing, 'hamming')
        unknown = self.statuses(); unknown['VC-X1'] = 'Correct'
        with self.assertRaises(ValueError): v2.validate_statuses(unknown, 'hamming')
        unrated = self.statuses(); unrated['VC-H1'] = None
        v2.validate_statuses(unrated, 'hamming')
        with self.assertRaises(ValueError): v2.validate_statuses(unrated, 'hamming', complete=True)

    def test_template_specific_applicability_is_preserved(self):
        self.assertTrue(v2.applicability('transkription', {})['VC-T2'])
        self.assertTrue(v2.applicability('transkription', {'complement_required': True})['VC-T2'])
        self.assertTrue(v2.applicability('translation', {'has_stop': True})['VC-TR4'])
        self.assertTrue(v2.applicability('translation', {})['VC-TR4'])
        self.assertTrue(v2.applicability('translation', {'has_stop': True})['RE-TR3'])
        self.assertTrue(v2.applicability('translation', {'incomplete_codon_relevant': True})['VC-TR4'])
        app = v2.applicability('motivsuche', {})
        self.assertFalse(app['RE-M3']); self.assertFalse(app['VC-M3'])
        self.assertTrue(v2.applicability('motivsuche', {'overlapping_occurrences': True})['VC-M3'])
        statuses = self.statuses('motivsuche')
        with self.assertRaises(ValueError): v2.validate_statuses(statuses, 'motivsuche', app)
        statuses.update({'RE-M3': 'Not applicable', 'VC-M3': 'Not applicable'})
        v2.validate_statuses(statuses, 'motivsuche', app)

    def test_aggregation_matches_workbook_precedence(self):
        s = self.statuses()
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'correct')
        s['RE-H1'] = 'Mostly correct'
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'mostly correct')
        s['RE-H2'] = 'Mostly incorrect'
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'mostly incorrect')
        s['VC-H1'] = 'Incorrect'
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'incorrect')
        s['VC-H2'] = None
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'no status')
        self.assertTrue(v2.aggregate(s, 'hamming')['requires_adjudication'])
        s = self.statuses(); s['RE-H1'] = 'Missing'
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'incorrect')
        s = self.statuses(); s['VC-H1'] = 'Not applicable'
        self.assertEqual(v2.aggregate(s, 'hamming')['label'], 'correct')
        formula = self.catalog['workbook_aggregation_formula']
        self.assertLess(formula.index('IF(OR(_xlpm.total=0,_xlpm.empty>0)'), formula.index('IF(OR(_xlpm.bad>0,_xlpm.missing>0)'))

    def test_binary_classification_and_caeer_formula(self):
        self.assertEqual(v2.binary_label('mostly correct'), 'correct')
        self.assertEqual(v2.binary_label('mostly incorrect'), 'incorrect')
        self.assertIsNone(v2.binary_label('no status'))
        rows = [{'answer_correctness':True, 'explanation_label':v} for v in ('correct','mostly correct','mostly incorrect','incorrect','no status')]
        rows += [{'answer_correctness':False,'explanation_label':'incorrect'}]
        self.assertEqual(v2.caeer(rows)['numerator'], 2)
        self.assertEqual(v2.caeer(rows)['denominator'], 4)
        self.assertEqual(v2.caeer(rows)['value'], .5)
        self.assertEqual(v2.caeer(rows, strict=True)['value'], .25)
        self.assertIsNone(v2.caeer([])['value'])

    def test_binding_and_new_unassessed_record_do_not_transfer_v1_scores(self):
        kind = 'hamming'; features = {}
        record = {'id':'test-H', 'task_type':kind, 'difficulty':{'features':features},
                  'rubric':rubrics.bind(kind, features, {}, self.catalog)}
        self.assertEqual(record['rubric']['version'], '2.0')
        self.assertTrue(record['rubric']['catalog'].startswith('rubrics.v2.0.json'))
        assessment = rubrics.new_assessment(record)
        self.assertTrue(all(c['status'] is None for c in assessment['criterion_assessments'].values()))
        rubrics.validate_assessment(assessment, record)
        self.assertIsNone(rubrics.overall_classification(assessment, record)['label'])
        for c in assessment['criterion_assessments'].values(): c['status'] = 'Correct'
        assessment['explanation'] = 'Public scientific explanation.'
        result = rubrics.overall_classification(assessment, record)
        self.assertEqual(result['label'], 'correct')
        self.assertTrue(result['successful_explanation'])
        assessment['rubric_version'] = '1.1'
        with self.assertRaises(ValueError): rubrics.validate_assessment(assessment, record)

    def test_approved_definitions_and_actual_remaining_source_discrepancies(self):
        checks = {c['id']:c for c in self.catalog['template_verification']}
        for ident in ('RE_M1_SCOPE','UNRATED_PRECEDENCE','TERMINATION_CONDITION','STALE_HIDDEN_HEADER','VC_NO_EXPLICIT_CLAIM'):
            self.assertEqual(checks[ident]['status'],'resolved',ident)
        # These defects are actually still present, notwithstanding the request's
        # expectation that all previous findings had been resolved manually.
        issues = {c['id'] for c in self.catalog['ambiguities']}
        self.assertEqual(issues, {'FULL_RUN_DROPDOWNS','LEGACY_CONDITIONAL_FORMATTING'})
        self.assertEqual(checks['CAEER_LEGACY_TEXT']['status'], 'resolved')
        self.assertEqual(checks['MOTIF_COMPLETENESS_COVERAGE']['status'], 'resolved')
        rem1 = next(c for c in self.catalog['catalogs']['motivsuche']['criteria'] if c['id']=='RE-M1')
        self.assertEqual(rem1['description'], 'The explanation must describe how motif occurrences are identified by comparing the complete motif against candidate nucleotide windows in the given DNA sequence and identifying exact matches.')
        self.assertNotIn('validity and completeness',rem1['description'])
        source = v2.workbook_source()
        source['Methodik']['cells']['B24'] = 'P(E−|A+) uses confirmed incorrect and mostly incorrect explanations among correct answers.'
        changed = {c['id']:c for c in v2.verify_template(source)}
        self.assertEqual(changed['CAEER_LEGACY_TEXT']['status'],'resolved')
        # The verifier follows actual evidence and will reopen a previously fixed
        # issue rather than emitting a hard-coded all-resolved report.
        source['Methodik']['cells']['B21'] = 'Old ambiguous no-status wording.'
        self.assertEqual(next(c['status'] for c in v2.verify_template(source) if c['id']=='UNRATED_PRECEDENCE'),'unresolved')

    def test_new_source_criterion_count_is_not_rejected_by_prior_count_assumption(self):
        source = v2.workbook_source()
        last = max(int(k[1:]) for k in source['_Kriterien_Vorlage']['cells'] if k.startswith('C') and k[1:].isdigit())+1
        for sheet in ('_Kriterien_Vorlage','Kriterienbewertung A','Kriterienbewertung B'):
            cells=source[sheet]['cells']
            for col in ('A','C','D','E','F'):cells[col+str(last)]=cells[col+'8']
            cells['C'+str(last)]='RE-H3'
        with patch.object(v2,'workbook_source',return_value=source):catalog=v2.build_catalog()
        self.assertEqual(catalog['criterion_counts']['total'], self.catalog['criterion_counts']['total']+1)
        self.assertEqual(catalog['criterion_counts']['by_dimension']['RE'],self.catalog['criterion_counts']['by_dimension']['RE']+1)
        self.assertEqual(catalog['catalogs']['hamming']['criteria'][-1]['id'],'RE-H3')

    def test_vc_claim_absence_na_is_allowed_despite_always_task_condition(self):
        applicability=v2.applicability('hamming',{})
        self.assertTrue(applicability['VC-H1'])
        statuses=self.statuses();statuses['VC-H1']='Not applicable'
        v2.validate_statuses(statuses,'hamming',applicability,complete=True)
        self.assertEqual(v2.aggregate(statuses,'hamming',applicability)['label'],'correct')
        statuses['RE-H1']='Not applicable'
        with self.assertRaises(ValueError):v2.validate_statuses(statuses,'hamming',applicability,complete=True)

    def test_explicit_aggregation_regression_matrix(self):
        cases = [(['Correct','Correct',None], 'no status'),
                 (['Correct','Incorrect',None], 'no status'),
                 (['Correct','Incorrect','Correct'], 'incorrect'),
                 (['Correct','Missing','Correct'], 'incorrect'),
                 (['Correct','Mostly incorrect','Correct'], 'mostly incorrect'),
                 (['Correct','Mostly correct','Correct'], 'mostly correct'),
                 (['Correct','Not applicable','Correct'], 'correct')]
        for values,expected in cases:
            s=self.statuses();s['RE-H1'],s['RE-H2'],s['VC-H1']=values
            with self.subTest(values=values):self.assertEqual(v2.aggregate(s,'hamming')['label'],expected)
        self.assertEqual(v2.aggregate(self.statuses(value='Not applicable'),'hamming')['label'],'no status')


if __name__ == '__main__': unittest.main()

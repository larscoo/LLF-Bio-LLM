"""No inference: blinded preparation, invalid-output rejection and workbook mapping."""
from copy import deepcopy
import json
import contextlib
import io
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import judge

ROOT=Path(__file__).resolve().parents[1]


class JudgePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference=next(json.loads(s) for s in (ROOT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines() if json.loads(s)['task_type']=='hamming')
        cls.task={k:deepcopy(cls.reference[k]) for k in ('id','task_type','question','input','difficulty')}
        cls.candidate={'task_id':cls.task['id'],'answer':{'distanz':0},
            'explanation':'The sequences are compared at every position. The count of mismatches is zero.',
            'model':'SECRET_CANDIDATE_MODEL','answer_correct':False,
            'human_evaluations':{'score':'SECRET_HUMAN_LABEL'},'other_judge':'SECRET_PREVIOUS_JUDGE',
            'reasoning_content':'SECRET_PRIVATE_REASONING'}
        cls.payload=judge.prepare_input(cls.task,cls.candidate,cls.reference)

    def valid(self):
        return {'rubric_version':'2.0','task_id':self.task['id'],'task_type':'hamming',
            'criterion_evaluations':[{'criterion_id':c['id'],
                'status':'Correct' if c['applicable_to_task'] else 'Not applicable',
                'justification':'The explicitly supplied task and explanation support this criterion.',
                'evidence_quote':'The sequences are compared at every position.',
                'checked':'ja','reviewer_note':''} for c in self.payload['criteria']]}

    def test_blind_allowlist_excludes_metadata_and_only_current_task_criteria(self):
        text=judge.canonical(judge.build_messages(self.payload))
        for forbidden in ('SECRET_CANDIDATE_MODEL','SECRET_HUMAN_LABEL','SECRET_PREVIOUS_JUDGE','SECRET_PRIVATE_REASONING','answer_correct'):
            self.assertNotIn(forbidden,text)
        self.assertEqual({c['task_type'] for c in self.payload['criteria']},{'hamming'})
        self.assertEqual({c['id'] for c in self.payload['criteria']},{c['id'] for c in rubric.task_criteria('hamming')})
        self.assertEqual(self.payload['candidate']['explanation'],self.candidate['explanation'])
        self.assertNotIn('rubric',self.payload['task'])
        self.assertIn('methodology',self.payload)
        self.assertIn('status_definitions',self.payload)

    def test_judge_methodology_excludes_prior_pilot_provenance_and_obsolete_metric(self):
        catalog=rubric.load_catalog()
        source_cells={row['source_cell'] for row in catalog['methodology']}
        self.assertIn('Methodik!B2',source_cells)
        self.assertIn('Methodik!B24',source_cells)
        judge_cells={row['source_cell'] for row in self.payload['methodology']}
        self.assertNotIn('Methodik!B2',judge_cells)
        self.assertNotIn('Methodik!B3',judge_cells)
        self.assertNotIn('Methodik!B24',judge_cells)
        request=judge.canonical(judge.build_messages(self.payload))
        self.assertNotIn('Run-2 explanations',request)
        self.assertNotIn('Insufficient/Incorrect',request)
        self.assertNotIn('P(E−|A+)',request)
        self.assertIn('Methodik!B14',judge_cells)
        self.assertIn('Methodik!B29',judge_cells)

    def test_reference_record_must_match_input(self):
        wrong=deepcopy(self.reference);wrong['input']['dna_1']='AC'
        with self.assertRaises(ValueError):judge.prepare_input(self.task,self.candidate,wrong)

    def test_missing_public_explanation_does_not_fall_back_to_reasoning(self):
        wrong=deepcopy(self.candidate);wrong['explanation']=None
        with self.assertRaises(ValueError):judge.prepare_input(self.task,wrong,self.reference)

    def test_original_reference_binding_not_relabelled(self):
        before=deepcopy(self.reference)
        judge.prepare_input(self.task,self.candidate,self.reference)
        self.assertEqual(before,self.reference)
        self.assertEqual(self.reference['rubric']['version'],'1.1')

    def test_valid_output_uses_shared_aggregation_and_exact_sheet_rows(self):
        result=judge.validate_output(json.dumps(self.valid()),self.payload)
        self.assertEqual(result['aggregation']['label'],'correct')
        rows=judge.worksheet_rows(result)
        self.assertEqual(len(rows),len(self.payload['criteria']))
        self.assertTrue(all(len(row)==11 for row in rows))
        self.assertEqual(rows[0][:6],[self.task['task_type'],self.task['id'],self.payload['criteria'][0]['id'],'RE',self.payload['criteria'][0]['description'],self.payload['criteria'][0]['applicability']])
        self.assertEqual(rows[0][6:],[self.valid()['criterion_evaluations'][0][key] for key in ('status','justification','evidence_quote','checked','reviewer_note')])

    def test_missing_duplicate_unknown_ids_rejected(self):
        for variant in ('missing','duplicate','unknown'):
            value=self.valid()
            if variant=='missing':value['criterion_evaluations'].pop()
            elif variant=='duplicate':value['criterion_evaluations'][-1]=value['criterion_evaluations'][0]
            else:value['criterion_evaluations'][-1]['criterion_id']='VC-NOT_A_CRITERION'
            with self.subTest(variant=variant),self.assertRaises(ValueError):judge.validate_output(value,self.payload)

    def test_wrong_version_task_and_extra_overall_label_rejected(self):
        for key,value in [('rubric_version','1.1'),('task_id','wrong'),('task_type','alignment'),('overall','Correct')]:
            output=self.valid();output[key]=value
            with self.subTest(field=key),self.assertRaises(ValueError):judge.validate_output(output,self.payload)

    def test_dimension_specific_statuses_rejected(self):
        for dimension,status in [('RE','Insufficient'),('VC','Mostly correct'),('VC','Missing')]:
            value=self.valid();item=next(x for x in value['criterion_evaluations'] if x['criterion_id'].startswith(dimension+'-'));item['status']=status
            with self.subTest(dimension=dimension,status=status),self.assertRaises(ValueError):judge.validate_output(value,self.payload)

    def test_required_fields_completion_quotes_and_reviewer_anonymity(self):
        changes=[('justification',''),('checked','in progress'),('evidence_quote','Invented text'),
            ('reviewer_note','As an AI model, I believe this is correct.'),('reviewer_note','Model secret-judge-model checked this.')]
        for key,text in changes:
            output=self.valid();output['criterion_evaluations'][0][key]=text
            with self.subTest(field=key,text=text),self.assertRaises(ValueError):judge.validate_output(output,self.payload,['secret-judge-model'])
        output=self.valid();del output['criterion_evaluations'][0]['justification']
        with self.assertRaises(ValueError):judge.validate_output(output,self.payload)
        output=self.valid();output['criterion_evaluations'][0].update(status='Incorrect',evidence_quote='')
        with self.assertRaises(ValueError):judge.validate_output(output,self.payload)

    def test_malformed_and_duplicate_json_keys_rejected(self):
        for text in ('{','{"rubric_version":"2.0","rubric_version":"2.0"}','[]','null'):
            with self.subTest(text=text),self.assertRaises(ValueError):judge.validate_output(text,self.payload)

    def test_independent_judges_have_identical_requests_and_separate_metadata(self):
        configs=[{'reviewer_slot':'A','model':'PRIVATE_JUDGE_A','inference_parameters':{'temperature':0}},
                 {'reviewer_slot':'B','model':'PRIVATE_JUDGE_B','inference_parameters':{'temperature':0}}]
        jobs=judge.prepare_independent_jobs(self.task,self.candidate,configs,self.reference)
        self.assertEqual(jobs[0]['request'],jobs[1]['request'])
        for job in jobs:
            self.assertNotIn('PRIVATE_JUDGE',judge.canonical(job['request']))
            self.assertIn('PRIVATE_JUDGE',judge.canonical(job['internal_metadata']))
            self.assertFalse(job['internal_metadata']['inference_performed'])
            self.assertEqual(job['internal_metadata']['rubric_template_sha256'],rubric.load_catalog()['source']['sha256'])
            self.assertEqual(job['internal_metadata']['prompt_version'],judge.PROMPT_VERSION)
            self.assertFalse(job['internal_metadata']['live_evaluation_ready'])
            self.assertEqual(job['internal_metadata']['unresolved_template_ambiguities'],rubric.load_catalog().get('ambiguities',[]))
        with self.assertRaises(ValueError):judge.prepare_independent_jobs(self.task,self.candidate,[configs[0]],self.reference)
        with self.assertRaises(ValueError):judge.prepare_independent_jobs(self.task,self.candidate,[configs[0],configs[0]],self.reference)

    def test_cli_prepares_independent_files_and_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'new-preparation'
            argv=['judge','--run',str(ROOT/'results/runs/gpt-oss-120b/smoke'),
                '--dataset',str(ROOT/'datasets/pilot_v3'),'--output',str(output)]
            with patch.object(sys,'argv',argv),contextlib.redirect_stdout(io.StringIO()):judge.main()
            one=(output/'reviewer_1.requests.jsonl').read_bytes()
            self.assertEqual(one,(output/'reviewer_2.requests.jsonl').read_bytes())
            self.assertEqual(len(one.splitlines()),7)
            metadata=json.loads((output/'reviewer_1.internal_metadata.jsonl').read_text().splitlines()[0])
            self.assertIn('configuration_sha256',metadata['source_run'])
            self.assertIn('candidate_provenance',metadata)
            with patch.object(sys,'argv',argv),self.assertRaises(FileExistsError):judge.main()
            self.assertEqual(one,(output/'reviewer_1.requests.jsonl').read_bytes())

    def test_vc_without_checkable_claim_can_be_not_applicable_at_task_always(self):
        output=self.valid()
        for item in output['criterion_evaluations']:
            if item['criterion_id'].startswith('VC-'):
                item.update(status='Not applicable',evidence_quote='',
                    justification='No explicit independently verifiable claim relevant to this criterion is present.')
        result=judge.validate_output(output,self.payload)
        self.assertEqual(result['aggregation']['label'],'correct')
        for c in self.payload['criteria']:
            if c['dimension']=='VC':
                self.assertTrue(c['applicable_to_task'])
                variant=next(v for v in self.payload['output_schema']['properties']['criterion_evaluations']['items']['oneOf'] if v['properties']['criterion_id']['const']==c['id'])
                self.assertIn('Not applicable',variant['properties']['status']['enum'])

    def test_missing_required_coverage_does_not_force_vc_error(self):
        output=self.valid()
        for item in output['criterion_evaluations']:
            if item['criterion_id'].startswith('RE-'):
                item.update(status='Missing',evidence_quote='',justification='Required task-specific reasoning is absent.')
            else:
                item.update(status='Not applicable',evidence_quote='',justification='No explicit checkable claim for this VC is made.')
        result=judge.validate_output(output,self.payload)
        self.assertEqual(result['aggregation']['label'],'incorrect')
        self.assertTrue(all(item['status']=='Not applicable' for item in output['criterion_evaluations'] if item['criterion_id'].startswith('VC-')))

    def test_covered_re_with_demonstrated_vc_error_is_not_double_penalized(self):
        output=self.valid()
        vc=next(item for item in output['criterion_evaluations'] if item['criterion_id'].startswith('VC-'))
        vc.update(status='Incorrect',justification='Synthetic reviewer demonstration of an explicit scientific error; independent of coverage.')
        result=judge.validate_output(output,self.payload)
        self.assertEqual(result['aggregation']['label'],'incorrect')
        self.assertTrue(all(item['status']=='Correct' for item in output['criterion_evaluations'] if item['criterion_id'].startswith('RE-')))

    def test_incomplete_output_never_becomes_completed_review(self):
        for field,value in [('status',None),('checked','in progress')]:
            output=self.valid();output['criterion_evaluations'][0][field]=value
            output['criterion_evaluations'][-1]['status']='Incorrect'
            with self.subTest(field=field),self.assertRaises(ValueError):judge.validate_output(output,self.payload)
        decisions={c['id']:'Correct' for c in self.payload['criteria']}
        decisions[next(iter(decisions))]=None
        decisions[next(reversed(decisions))]='Incorrect'
        self.assertEqual(rubric.aggregate(decisions,'hamming')['label'],'no status')

    def test_updated_motif_re_description_and_source_provenance_are_dynamic(self):
        task=next(json.loads(s) for s in (ROOT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines() if json.loads(s)['task_type']=='motivsuche')
        payload=judge.prepare_input(task,{'task_id':task['id'],'answer':{},'explanation':'The windows are compared.'},task)
        criterion=next(c for c in payload['criteria'] if c['id']=='RE-M1')
        self.assertEqual(criterion['description'],rubric.workbook_source()['_Kriterien_Vorlage']['cells']['E20'])
        self.assertTrue(criterion['description'].startswith('The explanation must describe how motif occurrences are identified'))
        configs=json.loads((ROOT/'llm_experiments/judge_configurations.v2.0.json').read_text())
        self.assertEqual(configs['rubric_version'],rubric.VERSION)
        self.assertEqual(configs['prompt_version'],judge.PROMPT_VERSION)
        self.assertEqual(judge.PROMPT_VERSION,'rubric-v2.0-judge-preparation-1.1')

    def test_translation_vc_tr4_always_is_independent_of_incomplete_codon(self):
        task=next(json.loads(s) for s in (ROOT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines() if json.loads(s)['task_type']=='translation' and not json.loads(s)['difficulty']['features']['incomplete_codon_relevant'])
        payload=judge.prepare_input(task,{'task_id':task['id'],'answer':{},'explanation':'The codons are translated.'},task)
        criterion=next(c for c in payload['criteria'] if c['id']=='VC-TR4')
        self.assertEqual(criterion['applicability'],'always')
        self.assertTrue(criterion['applicable_to_task'])
        variant=next(v for v in payload['output_schema']['properties']['criterion_evaluations']['items']['oneOf'] if v['properties']['criterion_id']['const']=='VC-TR4')
        self.assertIn('Not applicable',variant['properties']['status']['enum'])
        self.assertIn('Correct',variant['properties']['status']['enum'])

    def test_task_applicability_and_schema_are_condition_specific(self):
        task=next(json.loads(s) for s in (ROOT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines() if json.loads(s)['task_type']=='motivsuche' and not json.loads(s)['difficulty']['features']['overlapping_occurrences'])
        payload=judge.prepare_input(task,{'task_id':task['id'],'answer':{},'explanation':'No overlapping occurrences exist.'},task)
        self.assertFalse(next(c['applicable_to_task'] for c in payload['criteria'] if c['id']=='RE-M3'))
        variants=payload['output_schema']['properties']['criterion_evaluations']['items']['oneOf']
        self.assertEqual(next(v['properties']['status']['enum'] for v in variants if v['properties']['criterion_id']['const']=='RE-M3'),['Not applicable'])


if __name__=='__main__':unittest.main()

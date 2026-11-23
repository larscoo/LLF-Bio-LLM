"""Offline catalogue grouping, fixed denominators and immutable source checks."""
import json
from pathlib import Path
import tempfile
import unittest
from scripts.build_results import catalogue,record_stats
from llm_experiments.run import summarize
from scripts.mercury.campaign import command,progress


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)

    def run_fixture(self,name,task_id,folder=None,max_tokens=1024):
        p=self.root/'results/runs'/(folder or name);p.mkdir(parents=True)
        row={'id':task_id,'task_type':'hamming','difficulty':{'level':'medium'}}
        record={'task_id':task_id,'task_type':'hamming','request_completed':True,'status':'completed','answer_correct':True,'response_seconds':1.0,'json_valid':True,'format_valid':True,'answer_schema_valid':True,'response_schema_valid':True}
        params={'backend':'ollama','model':'fixture','thinking':'true','temperature':0,'seed':42,'context_size':4096,'max_tokens':max_tokens,'structured_output':'schema'}
        data={'config.json':{'run_id':name,'parameters':params,'model_metadata':{'digest':'same-weights'},'dataset':{'manifest_sha256':'same-dataset'},'prompt':{'version':'1.0','sha256':'same-prompt'}},'selected_tasks.json':{'tasks':[row]},'response_schemas.json':{},'summary.json':summarize([row],[record],'finished')}
        for file,value in data.items():(p/file).write_text(json.dumps(value))
        (p/'responses.jsonl').write_text(json.dumps(record)+'\n')
        return p

    def plan(self):
        p=self.root/'results/provenance/campaigns/fixture';p.mkdir(parents=True)
        (p/'plan.json').write_text(json.dumps({'campaign_id':'fixture','cases':[{'run_id':'a','condition':'same','phase':'full','expected_count':1,'task_ids':['one']},{'run_id':'b','condition':'same','phase':'full','expected_count':1,'task_ids':['two']}]}))

    def test_partial_full_condition_keeps_planned_denominator(self):
        self.plan();self.run_fixture('a','one')
        c=catalogue(self.root)['experiments'][0]
        self.assertEqual(c['stats']['selected'],2);self.assertEqual(c['stats']['recorded'],1)
        self.assertEqual(c['stats']['success_rate'],.5);self.assertFalse(c['complete'])

    def test_disjoint_chunks_group_and_raw_files_are_unchanged(self):
        self.plan();p=self.run_fixture('a','one');q=self.run_fixture('b','two');before={f:f.read_bytes() for d in (p,q) for f in d.iterdir()}
        c=catalogue(self.root);self.assertEqual(len(c['experiments']),1);self.assertTrue(c['experiments'][0]['complete']);self.assertEqual(c['experiments'][0]['stats']['correct'],2)
        self.assertEqual(before,{f:f.read_bytes() for f in before})

    def test_duplicate_task_records_rejected(self):
        with self.assertRaises(ValueError):record_stats([{'task_id':'one'},{'task_id':'one'}],{'one'})

    def test_different_budgets_are_not_pooled(self):
        self.plan();self.run_fixture('a','one');self.run_fixture('b','two',max_tokens=2048)
        with self.assertRaisesRegex(ValueError,'different experimental conditions'):catalogue(self.root)

    def test_summary_tampering_is_detected(self):
        p=self.run_fixture('a','one');s=json.loads((p/'summary.json').read_text());s['overall']['correct_final_answers']=0;(p/'summary.json').write_text(json.dumps(s))
        with self.assertRaisesRegex(ValueError,'summary differs'):catalogue(self.root)

    def test_legacy_summary_can_omit_zero_truncation_metric(self):
        p=self.run_fixture('a','one');s=json.loads((p/'summary.json').read_text());s['overall'].pop('truncated_generations');(p/'summary.json').write_text(json.dumps(s))
        self.assertEqual(catalogue(self.root)['experiments'][0]['stats']['truncated'],0)

    def test_fabian_owner_and_repair_revisions_not_duplicated(self):
        self.run_fixture('a','one',folder='fabian/a');self.run_fixture('copy','one',folder='fabian/a/repair_revisions/copy')
        c=catalogue(self.root);self.assertEqual(c['run_count'],1);self.assertEqual(c['experiments'][0]['contributor'],'Fabian')

    def test_mercury_dispatch_requires_explicit_submit_and_preserves_flags(self):
        cmd=command('submit','20261118-deepseekfix','full',allow_smoke_truncation=True,dry_run=True,root=self.root)
        self.assertIn('--allow-smoke-truncation',cmd);self.assertIn('--dry-run',cmd)
        with self.assertRaises(ValueError):command('submit','20261118',root=self.root)
        with self.assertRaises(ValueError):command('submit','20261118','smoke',allow_smoke_truncation=True,root=self.root)
        self.assertIn('status',command('status','20261118',root=self.root))

    def test_status_hides_the_superseded_deepseek_preflight(self):
        folder=self.root/'results/provenance/campaigns/20261118';folder.mkdir(parents=True)
        fixed=self.root/'results/provenance/campaigns/20261118-deepseekfix';fixed.mkdir()
        (fixed/'plan.json').write_text('{}')
        (folder/'plan.json').write_text(json.dumps({'conditions':[{'id':'qwen38-medium'},{'id':'deepseek70-on'}],'cases':[{'condition':'qwen38-medium','phase':'smoke','run_id':'test','expected_count':7}]}))
        rows=progress('20261118',self.root)
        self.assertEqual({r['condition'] for r in rows},{'qwen38-medium'})
        self.assertEqual(rows[0]['selected'],7)

class BestSelectionTests(unittest.TestCase):
    def candidate(self,name,scope,correct,selected=7,complete=True,tokens=100):
        return {'id':name,'scope':scope,'complete':complete,'runs':['original'], 'parameters':{'model':'qwen3:32b','max_tokens':tokens},'stats':{'success_rate':correct/selected,'truncated':0,'format_errors':0,'failed_requests':0}}

    def test_separate_winners_for_seven_and_140_questions(self):
        from scripts.select_best_runs import winners
        chosen=winners({'experiments':[self.candidate('smoke','smoke',5),self.candidate('full','full',90,140)]})
        self.assertEqual({k:x['id'] for k,x in chosen.items()},{'qwen3-32b/smoke':'smoke','qwen3-32b/full':'full'})

    def test_incomplete_retry_and_repaired_candidates_do_not_win(self):
        from scripts.select_best_runs import winners
        candidates=[self.candidate('baseline','smoke',3),self.candidate('unfinished','smoke',7,complete=False),self.candidate('repaired','repaired',7),self.candidate('retry','retry',7)]
        self.assertEqual(winners({'experiments':candidates})['qwen3-32b/smoke']['id'],'baseline')

    def test_equal_scores_prefer_smaller_output_budget(self):
        from scripts.select_best_runs import winners
        chosen=winners({'experiments':[self.candidate('long','smoke',5,tokens=1000),self.candidate('short','smoke',5,tokens=500)]})
        self.assertEqual(chosen['qwen3-32b/smoke']['id'],'short')

if __name__=='__main__':unittest.main()

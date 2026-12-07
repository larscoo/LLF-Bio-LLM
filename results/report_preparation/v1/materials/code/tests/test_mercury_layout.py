"""Local-only migration and shared Mercury engine checks; no real model or Slurm."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import json,os,shutil,subprocess,sys,tarfile,tempfile,unittest
from unittest.mock import patch
from scripts.mercury import campaign as cli
engine=sys.modules['engine']
from llm_experiments.run import ROOT,prepare as prepare_run,execute,summarize,write_json
from llm_experiments.paths import resolve_recorded_file


class MercuryLayoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        for name in ('llm_experiments','reference_solvers','dataset_pipeline','benchmark'):
            shutil.copytree(ROOT/name,self.root/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        shutil.copytree(ROOT/'datasets/pilot_v3',self.root/'datasets/pilot_v3')
        shutil.copytree(ROOT/'scripts/mercury',self.root/'scripts/mercury',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        self.config={'conditions':[{'id':'fixture','model':'fixture:1','thinking':'true'}]}

    def create(self):
        self.file=engine.prepare(self.config,'fresh-test',self.root);self.folder=self.file.parent;self.plan=json.loads(self.file.read_text());return self.plan

    def fixture_smoke(self):
        if not hasattr(self,'plan'):self.create()
        c=next(c for c in self.plan['cases'] if c['phase']=='smoke')
        gold={r['question']:r for r in map(json.loads,(self.root/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines())}
        class Client:
            def metadata(self,model):return {'model':'fixture:1','digest':'frozen-model','ollama_version':'fixture-version','show':{'thinking':{'values':[False,True]}},'tag':{},'discovery_errors':[]}
            def request(self,route,payload):
                r=gold[payload['messages'][1]['content']];answer=r['gold_answer'] if r['task_type']!='transkription' else {'rna':'X'}
                api={'model':'fixture:1','done':True,'done_reason':'stop','message':{'content':json.dumps({'answer':answer,'explanation':'Fixture explanation.'}),'thinking':'Fixture reasoning.'}}
                return api,json.dumps(api)
        d=prepare_run(self.root/'datasets/pilot_v3',self.root/'results/runs',c['run_id'],mode='ids',task_ids=c['task_ids'],parameters={**c['parameters'],'backend':'ollama','model':c['model'],'thinking':c['thinking']});execute(d,Client())
        p=self.folder/'status'/c['group'];p.mkdir(parents=True);(p/'state.json').write_text('{"state":"finished"}')
        return d

    def test_prepare_is_offline_and_has_exact_7_and_140_coverage(self):
        with patch('subprocess.Popen') as process,patch('urllib.request.OpenerDirector.open') as http:
            p=self.create();engine.validate(p,self.folder,self.root);process.assert_not_called();http.assert_not_called()
        self.assertEqual(len(p['cases']),15);self.assertEqual(sum(c['expected_count'] for c in p['cases']),147)
        self.assertEqual(len({t for c in p['cases'] if c['phase']=='full' for t in c['task_ids']}),140)
        self.assertFalse((self.root/'experiments').exists());self.assertFalse((self.root/'mercury_artifacts').exists())

    def test_two_gpu_condition_is_frozen_and_requested_by_slurm(self):
        self.config['conditions'][0]['gpus']=2
        plan=self.create();engine.validate(plan,self.folder,self.root)
        self.assertTrue(all(case['gpus']==2 for case in plan['cases']))
        with patch('subprocess.run') as submit,patch('builtins.print') as output:
            cli.submit(plan,self.folder,'smoke',plan['conditions'],dry_run=True,root=self.root)
            submit.assert_not_called()
            self.assertTrue(any('--gres=gpu:a100:2' in str(call) for call in output.call_args_list))
        plan['cases'][0]['gpus']=1
        with self.assertRaisesRegex(ValueError,'declared condition'):engine.validate(plan,self.folder,self.root)

    def test_isolated_upload_package_matches_frozen_checksums(self):
        from scripts.mercury.build_campaign_package import build
        from hashlib import sha256
        self.config['conditions'][0]['gpus']=2;self.create()
        archive=self.root/'upload.tar.gz'
        with patch('builtins.print'):build('fresh-test',archive,root=self.root)
        with tarfile.open(archive) as tar:
            prefix='LLF-Bio-LLM-fresh-test/'
            checks=tar.extractfile(prefix+'SHA256SUMS').read().decode()
            for line in checks.splitlines():
                expected,name=line.split('  ',1)
                self.assertEqual(sha256(tar.extractfile(prefix+name).read()).hexdigest(),expected)
            self.assertIn(prefix+'project/scripts/mercury/run_job.sh',tar.getnames())
            self.assertFalse(any('/results/archives/runs/' in name for name in tar.getnames()))
        with self.assertRaises(FileExistsError):build('fresh-test',archive,root=self.root)

    def test_invalid_gpu_count_is_rejected_before_creating_a_plan(self):
        for count in (0,3,True,'2'):
            self.config['conditions'][0]['gpus']=count
            with self.assertRaisesRegex(ValueError,'one or two GPUs'):self.create()
            self.assertFalse((self.root/'results/provenance/campaigns/fresh-test').exists())

    def test_slurm_spooled_script_resolves_project_from_plan(self):
        self.create()
        spool=self.root/'slurm_spool/job123/slurm_script';spool.parent.mkdir(parents=True)
        shutil.copy2(self.root/'scripts/mercury/run_job.sh',spool)
        python=self.root/'.mercury-venv/bin/python';python.parent.mkdir(parents=True)
        python.write_text('#!'+sys.executable+'\nimport json,os,sys\nfrom pathlib import Path\nPath(os.environ["LLF_LAUNCH_TRACE"]).write_text(json.dumps({"cwd":os.getcwd(),"args":sys.argv[1:]}))\n')
        python.chmod(0o755)
        trace=self.root/'launch.json'
        for phase,index in (('smoke',None),('full','5')):
            env={**os.environ,'LLF_LAUNCH_TRACE':str(trace)}
            env.pop('SLURM_ARRAY_TASK_ID',None)
            if index:env['SLURM_ARRAY_TASK_ID']=index
            completed=subprocess.run(['bash',str(spool),str(self.file),phase,'fixture'],cwd=spool.parent,env=env,capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)
            launched=json.loads(trace.read_text())
            self.assertEqual(launched['cwd'],str(self.root.resolve()))
            self.assertEqual(launched['args'],[str(self.root/'scripts/mercury/run_job.py'),str(self.file),phase,'fixture',index or '0'])

    def test_full_only_has_140_tasks_and_no_smoke_gate(self):
        self.config['smoke_required']=False
        self.config['conditions'][0]['expected_digest']='a'*64
        self.create();engine.validate(self.plan,self.folder,self.root)
        self.assertEqual(len(self.plan['cases']),14)
        self.assertTrue(all(c['phase']=='full' for c in self.plan['cases']))
        self.assertEqual(sum(c['expected_count'] for c in self.plan['cases']),140)
        with patch.object(cli,'smoke_gate',side_effect=AssertionError('No smoke gate')),patch('subprocess.run') as sbatch,patch('builtins.print'):
            cli.submit(self.plan,self.folder,'full',self.plan['conditions'],dry_run=True,root=self.root)
            sbatch.assert_not_called()
        with self.assertRaises(ValueError):cli.submit(self.plan,self.folder,'smoke',self.plan['conditions'],dry_run=True,root=self.root)

    def test_full_only_requires_a_model_digest(self):
        self.config['smoke_required']=False
        with self.assertRaisesRegex(ValueError,'pinned model digests'):self.create()
        self.assertFalse((self.root/'results/provenance/campaigns/fresh-test').exists())

    def test_fresh_id_and_safe_paths_required(self):
        self.create()
        with self.assertRaises(ValueError):engine.prepare(self.config,'fresh-test',self.root)
        with self.assertRaises(ValueError):engine.prepare(self.config,'../unsafe',self.root)

    def test_snapshot_and_orchestrator_tampering_blocked(self):
        self.create();p=self.folder/'source_snapshot/llm_experiments/run.py';p.write_text('changed')
        with self.assertRaisesRegex(ValueError,'Frozen input'):engine.validate(self.plan,self.folder,self.root)

    def test_archived_plan_cannot_be_resubmitted(self):
        with patch('subprocess.run') as submit:
            with self.assertRaisesRegex(ValueError,'Historical'):cli.submit({'campaign_id':'old'},self.root,'smoke',[],root=self.root)
            submit.assert_not_called()

    def test_smoke_dry_run_does_not_submit_or_write_runtime(self):
        self.create();before={str(p) for p in self.folder.rglob('*')}
        with patch('subprocess.run') as submit,patch('builtins.print'):
            cli.submit(self.plan,self.folder,'smoke',self.plan['conditions'],dry_run=True,root=self.root);submit.assert_not_called()
        self.assertEqual(before,{str(p) for p in self.folder.rglob('*')})

    def test_scientific_errors_do_not_block_gate_and_truncation_requires_opt_in(self):
        d=self.fixture_smoke();g=engine.smoke_gate(self.plan,'fixture',self.folder,self.root);self.assertLess(g['overall']['correct_final_answers'],7)
        p=d/'responses.jsonl';rs=list(map(json.loads,p.read_text().splitlines()));rs[0]['status']='output_truncated';rs[0]['answer_correct']=None;rs[0]['api_response']['done_reason']='length';p.write_text(''.join(json.dumps(r)+'\n' for r in rs))
        selected=json.loads((d/'selected_tasks.json').read_text())['tasks'];write_json(d/'summary.json',summarize(selected,rs,'finished'))
        with self.assertRaises(ValueError):engine.smoke_gate(self.plan,'fixture',self.folder,self.root)
        self.assertTrue(engine.smoke_gate(self.plan,'fixture',self.folder,self.root,True)['allow_smoke_truncation'])

    def test_duplicate_submission_not_repeated(self):
        self.create();(self.folder/'submissions').mkdir();(self.folder/'logs').mkdir()
        with patch('subprocess.run',return_value=SimpleNamespace(stdout='1234\n',stderr='',returncode=0)) as submit,patch('builtins.print'):
            cli.submit(self.plan,self.folder,'smoke',self.plan['conditions'],root=self.root)
            cli.submit(self.plan,self.folder,'smoke',self.plan['conditions'],root=self.root)
            self.assertEqual(submit.call_count,1)

    def test_backup_contains_new_layout_and_refuses_overwrite(self):
        d=self.fixture_smoke();output=self.root/'results/archives/test.tar.gz'
        with patch('builtins.print'):cli.backup('fresh-test',output,self.root)
        with tarfile.open(output) as tar:
            names=tar.getnames();self.assertIn(str((d/'responses.jsonl').relative_to(self.root)),names)
            self.assertTrue(all(not n.startswith(('experiments/','mercury_artifacts/')) for n in names))
        with self.assertRaises(FileExistsError):cli.backup('fresh-test',output,self.root)

    def test_runtime_refuses_execution_without_gpu_allocation(self):
        self.create()
        with patch.object(engine,'ROOT',self.root),patch.dict(os.environ,{},clear=True),patch('subprocess.Popen') as process:
            with self.assertRaisesRegex(ValueError,'Slurm GPU'):engine.run_case(self.file,'smoke','fixture')
            process.assert_not_called()

    def test_historical_paths_follow_multiple_aliases_and_check_hash(self):
        p=self.root/'results/runs/fabian/a/config.json';p.parent.mkdir(parents=True);p.write_text('original')
        m=self.root/'results/provenance/layout/repository-cleanup-manifest.json';m.parent.mkdir(parents=True,exist_ok=True);m.write_text(json.dumps({'moves':[['experiments/fabian/runs','experiments/runs/fabian'],['experiments/runs','results/runs']]}))
        self.assertEqual(resolve_recorded_file('experiments/fabian/runs/a/config.json',engine.digest(p),self.root),p.resolve())
        with self.assertRaises(ValueError):resolve_recorded_file('experiments/fabian/runs/a/config.json','wrong',self.root)

if __name__=='__main__':unittest.main()

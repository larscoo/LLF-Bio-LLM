"""Offline coverage, technical smoke gate and batch safety checks."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT));sys.path.insert(0,str(HERE))
import run_campaign as campaign
import submit
from llm_experiments.run import prepare,execute,ROOT


class CampaignTests(unittest.TestCase):
    def setUp(self):self.plan=json.loads((HERE/'plan.json').read_text())

    def test_all_588_requests_and_exact_coverage(self):
        campaign.validate(self.plan,PROJECT)
        self.assertEqual(sum(c['expected_count'] for c in self.plan['cases']),588)
        self.assertEqual(len(self.plan['cases']),60)

    def test_duplicate_chunk_rejected(self):
        p=deepcopy(self.plan);full=[c for c in p['cases'] if c['phase']=='full']
        full[1]['task_ids']=full[0]['task_ids']
        with self.assertRaises(ValueError):campaign.validate(p,PROJECT)

    def test_full_command_records_schema_and_explicit_control(self):
        for case in self.plan['cases']:
            cmd=campaign.benchmark_command(case,'http://127.0.0.1:11499','python',PROJECT)
            self.assertEqual(cmd[cmd.index('--thinking')+1],case['thinking'])
            self.assertEqual(cmd[cmd.index('--structured-output')+1],'schema')
            self.assertIn('--require-verified-thinking',cmd)
            self.assertNotIn('--resume',cmd)

    def test_smoke_dry_run_never_submits_or_writes(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(submit,'HERE',Path(tmp)),patch.object(submit,'PROJECT',Path(tmp)),patch.object(submit.subprocess,'run') as run:
            submit.submit(self.plan,'smoke',[self.plan['conditions'][0]],True)
            run.assert_not_called();self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_full_array_dry_run_uses_fourteen_serial_blocks(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(submit,'HERE',Path(tmp)),patch.object(submit,'PROJECT',Path(tmp)),patch.object(submit,'smoke_gate',return_value={'digest':'pin'}),patch.object(submit.subprocess,'run') as run,patch('builtins.print') as output:
            submit.submit(self.plan,'full',[self.plan['conditions'][0]],True)
            command=output.call_args_list[-1].args[0]
            self.assertIn('--array=0-13%1',command)
            run.assert_not_called()

    def fixture(self,tmp):
        project=Path(tmp);case=next(c for c in self.plan['cases'] if c['condition']=='qwen38-medium' and c['phase']=='smoke')
        rows=[json.loads(x) for x in (PROJECT/'datasets/pilot_v3/dataset.jsonl').read_text().splitlines()];questions={r['question']:r for r in rows}
        class Client:
            def metadata(self,model):return {'model':'qwen3.8:27b','digest':'fixture-digest','ollama_version':'fixture-version','show':{'thinking':{'values':[False,'medium']}},'tag':{},'discovery_errors':[]}
            def request(self,path,payload):
                row=questions[payload['messages'][1]['content']];answer=row['gold_answer']
                if row['task_type']=='transkription':answer={'rna':'X'} # Scientific error must not block the technical gate.
                api={'model':'qwen3.8:27b','done':True,'done_reason':'stop','message':{'content':json.dumps({'answer':answer,'explanation':'Fixture explanation.'}),'thinking':'Fixture reasoning.'}}
                return api,json.dumps(api)
        directory=prepare(PROJECT/'datasets/pilot_v3',project/'experiments/runs',case['run_id'],mode='ids',task_ids=case['task_ids'],parameters={**case['parameters'],'backend':'ollama','model':case['model'],'thinking':case['thinking']})
        execute(directory,Client())
        state=project/'mercury_artifacts/campaigns/20261118/status'/case['group'];state.mkdir(parents=True);(state/'state.json').write_text('{"state":"finished"}')
        return project,directory

    def test_gate_accepts_scientific_errors_and_pins_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            project,directory=self.fixture(tmp)
            gate=campaign.smoke_gate(self.plan,'qwen38-medium',project)
            self.assertEqual(gate['digest'],'fixture-digest')
            self.assertLess(gate['overall']['correct_final_answers'],7)

    def test_gate_rejects_truncation_and_cannot_be_bypassed_by_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            project,directory=self.fixture(tmp);p=directory/'responses.jsonl';rows=[json.loads(l) for l in p.read_text().splitlines()]
            rows[0]['api_response']['done_reason']='length';p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            with self.assertRaisesRegex(ValueError,'failures/truncations'):campaign.smoke_gate(self.plan,'qwen38-medium',project)


    def test_submitted_job_is_not_submitted_again(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp,patch.object(submit,'HERE',Path(tmp)),patch.object(submit,'PROJECT',Path(tmp)),patch.object(submit.subprocess,'run',return_value=SimpleNamespace(stdout='12345\n',stderr='',returncode=0)) as run,patch('builtins.print'):
            (Path(tmp)/'submissions').mkdir()
            submit.submit(self.plan,'smoke',[self.plan['conditions'][0]])
            submit.submit(self.plan,'smoke',[self.plan['conditions'][0]])
            self.assertEqual(run.call_count,1)

    def test_ambiguous_submission_cannot_be_retried(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp,patch.object(submit,'HERE',Path(tmp)),patch.object(submit,'PROJECT',Path(tmp)),patch.object(submit.subprocess,'run',side_effect=subprocess.TimeoutExpired('sbatch',120)) as run,patch('builtins.print'):
            (Path(tmp)/'submissions').mkdir()
            with self.assertRaises(subprocess.TimeoutExpired):submit.submit(self.plan,'smoke',[self.plan['conditions'][0]])
            with self.assertRaisesRegex(ValueError,'Ambiguous'):submit.submit(self.plan,'smoke',[self.plan['conditions'][0]])
            self.assertEqual(run.call_count,1)

    def installer_fixture(self,tmp):
        import hashlib
        spec=importlib.util.spec_from_file_location('campaign_installer',HERE/'install.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        project=Path(tmp)/'project';here=project/'campaign';(here/'patch').mkdir(parents=True)
        (project/'module.py').write_text('before');(here/'patch/module.py').write_text('after')
        before=hashlib.sha256(b'before').hexdigest();after=hashlib.sha256(b'after').hexdigest()
        (here/'patch_manifest.json').write_text(json.dumps({'module.py':{'before':before,'after':after}}))
        (here/'plan.json').write_text(json.dumps({'source_sha256':{'module.py':after}}))
        return module,project,here

    def test_installer_preserves_original_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp,patch('builtins.print'):
            module,project,here=self.installer_fixture(tmp)
            module.install(project,here);module.install(project,here)
            self.assertEqual((project/'module.py').read_text(),'after')
            self.assertEqual((here/'source_backup/module.py').read_text(),'before')

    def test_installer_rejects_unexpected_server_edits_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            module,project,here=self.installer_fixture(tmp);(project/'module.py').write_text('user edit')
            with self.assertRaisesRegex(ValueError,'Unexpected'):module.install(project,here)
            self.assertEqual((project/'module.py').read_text(),'user edit')
            self.assertFalse((here/'source_backup').exists())

if __name__=='__main__':unittest.main()

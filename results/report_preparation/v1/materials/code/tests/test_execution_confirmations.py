"""Synthetic checks for reported settings and immutable supplement consumption."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from llm_experiments import execution_confirmations as consumer
from llm_experiments import human_review_v2 as human
from llm_experiments import judge_review_runtime as rt
from tests import test_execution_evidence as fixture_module


class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture_module.ExecutionEvidenceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.index = self.fixture.index
        self.path = self.fixture.path
        self.put = self.fixture.put
        self.ref = self.fixture.ref
        config = {'judge_a': {'model': 'GPT-6.2 Sol', 'reasoning_effort': 'High'},
                  'judge_b': {'model': 'GPT-6.2 Astra', 'reasoning_effort': 'High'}}
        self.index['approved_assignment'] = self.put('configuration.json', config)
        for session in self.index['sessions']:
            session['intended_configuration'] = config[session['judge_slot']]
            pid = session['package_id']
            session['issued_package_manifest'] = self.put(pid+'_issued.json', {'package_id': pid, 'expected_tasks': 1})
            session['original_import_manifest'] = self.put(pid+'_import.json', {'package_id': pid, 'package_manifest_sha256': session['issued_package_manifest']['sha256'], 'execution_metadata': {'model': None, 'reasoning_configuration': None, 'review_session_id': None, 'started_at': None, 'codex_environment': None}})
            session['original_import_receipt'] = self.put(pid+'_receipt.json', {'package_id': pid, 'import_manifest_sha256': session['original_import_manifest']['sha256'], 'assessment_snapshot_sha256': 'synthetic'})
        (self.root/'statement.txt').write_text('Synthetic researcher confirms Astra High for the complete run, unchanged.\n')

    def write(self):
        self.put(self.path.name, self.index)

    def envelope(self, session):
        return {'package_id': session['package_id'], 'assessment_snapshot_sha256': session['assessment_snapshot_sha256'],
                'bindings': {k: session[k] for k in ('original_import_manifest', 'original_import_receipt', 'issued_package_manifest')}}

    def populate(self):
        for session in self.index['sessions']:
            pid = session['package_id']
            if session['judge_slot'] == 'judge_a':
                name = pid+'.toml'
                (self.root/name).write_text('model="gpt-6.2-sol"\nreasoning_effort="high"\n[blinding]\ncandidate_alias="'+pid.removeprefix('judge_a_')+'"\n[session_isolation]\ntask_count=1\n')
                record = self.envelope(session) | {'evidence_class': 'provided_execution_record', 'source_record': self.ref(name), 'recorded_configuration': consumer.recorded_configuration(self.root/name, pid, 1)}
                session['recorded_session_configuration'] = self.put(pid+'_provided.json', record)
            else:
                record = self.envelope(session) | {'evidence_class': 'explicit_researcher_confirmation', 'assertion_scope': 'researcher_reported_full_execution', 'settings_unchanged_throughout_run': True, 'model': 'GPT-6.2 Astra', 'reasoning_configuration': 'High', 'source_statement': self.ref('statement.txt'), 'statement_quote': 'Synthetic researcher confirms Astra High for the complete run, unchanged.'}
                session['researcher_full_run_confirmation'] = self.put(pid+'_confirmed.json', record)
        self.write()

    def result(self):
        self.write()
        return consumer.resolve(self.root, self.path)

    def test_six_valid_supplements_resolve_without_rewriting_or_inventing_unknowns(self):
        self.populate()
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        result = consumer.resolve(self.root, self.path)
        self.assertTrue(result['configuration_gate_satisfied'])
        self.assertEqual(len(result['settings']), 6)
        self.assertFalse(result['generation_authorized'])
        for metadata in result['settings'].values():
            self.assertIsNone(metadata['review_session_id'])
            self.assertIsNone(metadata['started_at'])
            self.assertIsNone(metadata['codex_environment'])
            self.assertFalse(metadata['supplementary_execution_confirmation']['independently_verified_full_execution'])
        self.assertTrue(all(p.read_bytes() == content for p, content in before.items()))

    def test_pending_or_screenshot_only_evidence_is_not_full_run_confirmation(self):
        self.assertEqual(len(self.result()['pending']), 6)
        # Add a correctly attributed synthetic post-completion screenshot only.
        f = self.fixture
        f.config['judge_b']['model'] = 'GPT-6.2 Astra'
        session = self.index['sessions'][-1]
        observation = {'visible_project': 'Candidate 03 Judge B', 'visible_model': 'GPT-6.2 Astra', 'visible_reasoning_effort': 'High', 'evidence_class': 'researcher_provided_post_completion_screenshot', 'full_run_model_configuration_independently_verified': False, 'full_run_reasoning_configuration_independently_verified': False}
        (self.root/'screen.png').write_bytes(b'SYNTHETIC')
        session['evidence_status'] = observation['evidence_class']
        session['screenshot_amendment'] = self.put('screenshot.json', {'package_id': session['package_id'], 'observations': observation, 'screenshot': self.ref('screen.png'), 'bindings': {'existing_import_manifest': session['original_import_manifest'], 'existing_import_receipt': session['original_import_receipt']}})
        session['private_execution_metadata'] = self.put('screen_meta.json', {'package_id': session['package_id'], 'post_completion_ui_observation': observation, 'researcher_reported_actual_execution': {'model': 'GPT-6.2 Astra', 'reasoning_effort': 'High'}})
        self.assertEqual(len(self.result()['pending']), 6)

    def test_model_effort_scope_snapshot_and_unchanged_claim_conflicts_rejected(self):
        self.populate()
        baseline = deepcopy(self.index)
        session = self.index['sessions'][-1]
        ref = session['researcher_full_run_confirmation']
        original = rt.read_json(self.root/ref['path'])
        changes = [('model', 'gpt-6.2-sol'), ('reasoning_configuration', 'Low'), ('assertion_scope', 'screenshot_only'), ('assessment_snapshot_sha256', 'another'), ('settings_unchanged_throughout_run', False), ('statement_quote', 'Unsupported claim')]
        for key, value in changes:
            self.index = deepcopy(baseline)
            altered = deepcopy(original)
            altered[key] = value
            self.index['sessions'][-1]['researcher_full_run_confirmation'] = self.put(ref['path'], altered)
            with self.subTest(key=key), self.assertRaises(ValueError): self.result()
        self.put(ref['path'], original)

    def test_wrong_toml_alias_coverage_and_hash_changes_rejected(self):
        self.populate()
        session = self.index['sessions'][0]
        record_ref = session['recorded_session_configuration']
        record = rt.read_json(self.root/record_ref['path'])
        name = record['source_record']['path']
        path = self.root/name
        original = path.read_text()
        path.write_text(original+'# changed bytes\n')
        with self.assertRaisesRegex(ValueError, 'checksum'): self.result()
        path.write_text(original.replace('candidate_01', 'candidate_02'))
        with self.assertRaisesRegex(ValueError, 'attribution'): consumer.recorded_configuration(path, session['package_id'], 1)
        path.write_text(original)
        with self.assertRaisesRegex(ValueError, 'coverage'): consumer.recorded_configuration(path, session['package_id'], 2)

    def test_exact_consumed_imports_and_no_decision_approval_fail_closed(self):
        self.populate()
        paths = {s['package_id']: self.root/s['original_import_manifest']['path'] for s in self.index['sessions']}
        self.assertTrue(consumer.resolve(self.root, self.path, paths)['configuration_gate_satisfied'])
        with self.assertRaisesRegex(ValueError, 'Six exact'): consumer.resolve(self.root, self.path, {})
        other = self.root/'another.json'
        other.write_bytes(next(iter(paths.values())).read_bytes())
        paths[next(iter(paths))] = other
        with self.assertRaisesRegex(ValueError, 'another consumed'): consumer.resolve(self.root, self.path, paths)
        with patch.object(human, 'load_main') as loader, patch.object(human.original, '_generate') as generate:
            with self.assertRaisesRegex(ValueError, 'approval'):
                human.generate('synthetic', [], 'not_created.xlsm', 'not_created', 10, ['none'], {}, execution_index=self.path)
            loader.assert_not_called()
            generate.assert_not_called()

    def test_versioned_loader_retains_the_six_import_gate(self):
        with patch.object(human.judge, 'experiment_data', return_value=(self.root, {'experiment_schema_version': '1.1'})), patch.object(consumer, 'resolve') as resolve:
            with self.assertRaisesRegex(ValueError, 'Six main judge imports'):
                human.load_main(self.root, [], execution_index=self.path)
            resolve.assert_not_called()


if __name__ == '__main__':
    unittest.main()

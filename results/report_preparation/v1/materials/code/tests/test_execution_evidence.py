"""Synthetic-only supplement integrity checks; no scientific assessments."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from llm_experiments import execution_evidence as evidence
from llm_experiments import judge_review_runtime as rt


class ExecutionEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = {slot: {'model': model, 'reasoning_effort': 'High'} for slot, model in [('judge_a', 'Synthetic Sol'), ('judge_b', 'Synthetic Astra')]}
        self.put('configuration.json', self.config)
        sessions = []
        for pid in sorted(evidence.EXPECTED):
            slot = pid[:7]
            issued = self.put(pid+'_issued.json', {'package_id': pid})
            imported = self.put(pid+'_import.json', {'package_id': pid, 'package_manifest_sha256': issued['sha256'], 'execution_metadata': {'model': None}})
            receipt = self.put(pid+'_receipt.json', {'package_id': pid, 'import_manifest_sha256': imported['sha256'], 'assessment_snapshot_sha256': 'synthetic'})
            meta = self.put(pid+'_metadata.json', {'package_id': pid})
            sessions.append({'package_id': pid, 'judge_slot': slot, 'intended_configuration': self.config[slot], 'original_import_manifest': imported, 'original_import_receipt': receipt, 'issued_package_manifest': issued, 'private_execution_metadata': meta, 'assessment_snapshot_sha256': 'synthetic', 'evidence_status': 'pending', 'researcher_full_run_confirmation': None, 'independently_verified_full_execution': False, 'screenshot_amendment': None})
        self.index = {'schema_version': '1.0', 'revision': 1, 'previous_version': None, 'approved_assignment': self.ref('configuration.json'), 'sessions': sessions, 'generation_authorized': False, 'final_experimental_acceptance': False}
        self.path = self.root/'execution.v1.json'

    def ref(self, name):
        return {'path': name, 'sha256': rt.digest(self.root/name)}

    def put(self, name, value):
        # Mutation fixtures are deliberately rewritten inside a disposable
        # synthetic directory. Production artifacts retain exclusive writes.
        (self.root/name).write_text(rt.canonical(value)+'\n', encoding='utf-8')
        return self.ref(name)

    def check(self):
        self.put(self.path.name, self.index)
        return evidence.verify(self.root, self.path)

    def screenshot(self):
        session = self.index['sessions'][-1]
        pid = session['package_id']
        obs = {'visible_project': 'Candidate 03 Judge B', 'visible_model': 'Synthetic Astra', 'visible_reasoning_effort': 'High', 'evidence_class': 'researcher_provided_post_completion_screenshot', 'full_run_model_configuration_independently_verified': False, 'full_run_reasoning_configuration_independently_verified': False}
        (self.root/'screen.png').write_bytes(b'SYNTHETIC IMAGE FIXTURE')
        amendment = {'package_id': pid, 'observations': obs, 'screenshot': {**self.ref('screen.png'), 'bytes': 23}, 'bindings': {'existing_import_manifest': session['original_import_manifest'], 'existing_import_receipt': session['original_import_receipt']}}
        session['screenshot_amendment'] = self.put('screenshot.json', amendment)
        session['evidence_status'] = obs['evidence_class']
        session['private_execution_metadata'] = self.put(pid+'_metadata.json', {'package_id': pid, 'post_completion_ui_observation': obs, 'researcher_reported_actual_execution': {'model': 'Synthetic Astra', 'reasoning_effort': 'High'}})
        return session, amendment

    def test_pending_and_screenshot_are_not_promoted_to_execution_confirmation(self):
        self.assertEqual(self.check()['screenshot_sessions'], 0)
        self.screenshot()
        result = self.check()
        self.assertEqual(result['screenshot_sessions'], 1)
        self.assertFalse(result['generation_authorized'])
        self.assertFalse(result['full_run_configuration_independently_verified'])
        self.assertIsNone(self.index['sessions'][-1]['researcher_full_run_confirmation'])

    def test_tampered_import_receipt_metadata_and_image_fail(self):
        self.screenshot()
        self.check()
        session = self.index['sessions'][-1]
        for name in [session['original_import_manifest']['path'], session['original_import_receipt']['path'], session['private_execution_metadata']['path'], 'screen.png']:
            path = self.root/name
            original = path.read_bytes()
            path.write_bytes(original+b'changed')
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'checksum'):
                self.check()
            path.write_bytes(original)

    def test_wrong_candidate_duplicate_slot_and_unfounded_independent_claim_fail(self):
        baseline = deepcopy(self.index)
        for change in ('duplicate', 'slot', 'acceptance', 'generation', 'independent'):
            self.index = deepcopy(baseline)
            if change == 'duplicate': self.index['sessions'][-1] = deepcopy(self.index['sessions'][0])
            if change == 'slot': self.index['sessions'][0]['judge_slot'] = 'judge_b'
            if change == 'acceptance': self.index['final_experimental_acceptance'] = True
            if change == 'generation': self.index['generation_authorized'] = True
            if change == 'independent': self.index['sessions'][0]['independently_verified_full_execution'] = True
            with self.subTest(change=change), self.assertRaises(ValueError): self.check()
        self.index = deepcopy(baseline)
        session, amendment = self.screenshot()
        amendment['observations']['visible_project'] = 'Candidate 01 Judge B'
        session['screenshot_amendment'] = self.put('screenshot.json', amendment)
        with self.assertRaisesRegex(ValueError, 'attribution'): self.check()

    def test_revision_chain_requires_unchanged_consecutive_predecessor(self):
        self.check()
        previous = self.ref(self.path.name)
        self.path = self.root/'execution.v2.json'
        self.index.update(revision=2, previous_version=previous)
        self.assertEqual(self.check()['revision'], 2)
        (self.root/previous['path']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'checksum'): self.check()

    def test_absent_predecessor_traversal_and_unconfirmed_statement_rejected(self):
        self.index['revision'] = 2
        with self.assertRaisesRegex(ValueError, 'predecessor'): self.check()
        self.index['revision'] = 1
        self.index['sessions'][0]['original_import_manifest']['path'] = '../outside.json'
        with self.assertRaisesRegex(ValueError, 'relative'): self.check()


if __name__ == '__main__':
    unittest.main()

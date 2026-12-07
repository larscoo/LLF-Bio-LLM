"""Synthetic transport/recovery cases; do not rewrite scientific source artifacts."""
from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from zipfile import ZipFile

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import judge_handoff as handoff, judge_review_runtime as runtime, judge_import as importer
from tests.test_judge_standalone import fixture_experiment, synthetic_review


def completed_fixture(root):
    package,candidate,reference,catalog=fixture_experiment(root)
    review=synthetic_review(candidate,reference,catalog)
    submission=package/'review_outputs/submission_001.jsonl'
    runtime.write_jsonl(submission,[review])
    _,check=runtime.inspect_reviews([submission],{candidate['task_id']:candidate},{reference['task_id']:reference},catalog)
    runtime.write_json(package/'review_outputs/check_001.json',check)
    runtime.ingest(package,submission)
    report={**check,'retained_raw_invalid_reviews':0,'retained_raw_duplicate_task_ids':[]}
    runtime.write_json(package/'review_outputs/completion.json',report)
    return package,candidate,review


class HandoffTests(unittest.TestCase):
    def test_exact_crlf_reconstruction_and_non_eol_rejection(self):
        lf=b'{"scientific":"unchanged\\ninside-string"}\n';crlf=lf.replace(b'\n',b'\r\n');sha=hashlib.sha256(crlf).hexdigest()
        self.assertEqual(handoff.restore_hash_named_bytes(lf,sha),crlf)
        self.assertEqual(handoff.restore_hash_named_bytes(crlf,sha),crlf)
        with self.assertRaises(ValueError):handoff.restore_hash_named_bytes(lf,b'0'.decode()*64)
        with self.assertRaises(ValueError):handoff.restore_hash_named_bytes(b'{"scientific":"changed"}\n',sha)

    def test_current_protocol_full_preflight_and_sources_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            package,_,_=completed_fixture(Path(d));before=handoff.inventory(package)
            report=handoff.preflight(package)
            self.assertTrue(report['ready_for_technical_import']);self.assertEqual(report['complete_reviews'],1)
            self.assertFalse(report['actual_execution_configuration_verified']);self.assertEqual(before,handoff.inventory(package))

    def test_preflight_detects_raw_normalization_without_repair(self):
        with tempfile.TemporaryDirectory() as d:
            package,_,_=completed_fixture(Path(d));raw=next((package/'review_outputs/raw').glob('*.txt'));b=raw.read_bytes();raw.write_bytes(b.replace(b'\n',b'\r\n'))
            before=handoff.inventory(package);report=handoff.preflight(package)
            self.assertFalse(report['ready_for_technical_import']);self.assertEqual(before,handoff.inventory(package))
            self.assertTrue(any('hash mismatch' in issue for issue in report['provenance_issues']))

    def test_archive_and_projection_preserve_extras_without_duplicate_reviews(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package,_,review=completed_fixture(root)
            (package/'.codex').mkdir();(package/'.codex/config.toml').write_text('synthetic_transport=true\n')
            runtime.write_jsonl(package/'review_outputs/reviews.jsonl',[review])
            before=handoff.inventory(package)
            report=handoff.prepare_return(package,root/'transport',expected_manifest_sha256=runtime.digest(package/'package_manifest.json'))
            self.assertTrue(report['ready_for_technical_import']);self.assertEqual(report['structurally_valid_reviews'],1)
            self.assertEqual(handoff.inventory(package),before)
            self.assertFalse((root/'transport/package/.codex').exists())
            self.assertFalse((root/'transport/package/review_outputs/reviews.jsonl').exists())
            with ZipFile(root/'transport/original.zip') as z:
                self.assertEqual(set(z.namelist()),set(before))
                self.assertIn('review_outputs/reviews.jsonl',z.namelist())
            with self.assertRaises(FileExistsError):handoff.prepare_return(package,root/'transport')

    def test_package_hash_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package,_,_=completed_fixture(root)
            with self.assertRaises(ValueError):handoff.project_return(package,package/'review_outputs',root/'wrong',expected_manifest_sha256='0'*64)
            self.assertFalse((root/'wrong').exists())

    def test_incomplete_scientific_review_is_not_a_technical_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package,candidate,reference,catalog=fixture_experiment(root)
            review=synthetic_review(candidate,reference,catalog);review['criterion_evaluations'][0].update(status=None,checked='in progress',manual_review=True,manual_review_reasons=['unresolved_assessment'])
            submission=package/'review_outputs/submission_001.jsonl';runtime.write_jsonl(submission,[review])
            _,check=runtime.inspect_reviews([submission],{candidate['task_id']:candidate},{reference['task_id']:reference},catalog)
            runtime.write_json(package/'review_outputs/check_001.json',check);runtime.ingest(package,submission)
            runtime.write_json(package/'review_outputs/completion.json',{**check,'retained_raw_invalid_reviews':0,'retained_raw_duplicate_task_ids':[]})
            result=handoff.preflight(package);self.assertTrue(result['ready_for_technical_import']);self.assertEqual(result['incomplete_reviews'],1)

    def test_pending_actual_configuration_is_permitted_without_fabrication_and_duplicates_still_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package,_,_=completed_fixture(root);metadata=root/'pending.json'
            runtime.write_json(metadata,{'judge_slot':'judge_a','package_id':'judge_a_candidate_01','model':None,'reasoning_configuration':None,'execution_confirmation':{'status':'pending'},'intended_assignment':{'model':'GPT-6.2 Sol','reasoning_effort':'High'}})
            report=importer.import_reviews(root,'judge_a_candidate_01',package,root/'import',metadata)
            self.assertEqual(report['complete_reviews'],1)
            provenance=runtime.read_json(root/'import/import_manifest.json');self.assertIsNone(provenance['execution_metadata']['model']);self.assertFalse(provenance['execution_metadata_complete'])
            with self.assertRaisesRegex(ValueError,'Duplicate import'):importer.import_reviews(root,'judge_a_candidate_01',package,root/'duplicate',metadata)

    def test_master_metadata_copy_does_not_write_original_and_preserves_native_features(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=rubric.TEMPLATE;before=runtime.digest(source);catalog=rubric.load_catalog()
            result=handoff.reconcile_master_copy(source,root/'copy.xlsm',catalog)
            self.assertEqual(runtime.digest(source),before);self.assertEqual(result['metadata_changes'],[])
            self.assertFalse(result['judge_ratings_transferred']);self.assertTrue(result['formula_validation_CF_VBA_other_fields_preserved'])
            with self.assertRaises(FileExistsError):handoff.reconcile_master_copy(source,root/'copy.xlsm',catalog)


if __name__=='__main__':unittest.main()

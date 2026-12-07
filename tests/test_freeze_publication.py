"""Synthetic byte-publication lineage; no scientific reviews or workbooks fabricated."""
from pathlib import Path
import tempfile
import unittest
from llm_experiments import review_consolidation as c,judge_review_runtime as rt


class FreezePublicationTests(unittest.TestCase):
    def fixture(self,root):
        old=[];new=[];metadata=[];receipts={}
        for i in range(3):
            source=root/f'm{i}.bin';backup=root/f'frozen{i}.bin';stage=root/f'old{i}.bin'
            source.write_bytes(('synthetic frozen '+str(i)).encode());backup.write_bytes(source.read_bytes());stage.write_bytes(('synthetic legacy '+str(i)).encode())
            old.append({'path':source.name,'backup':backup.name,'stage':stage.name,'original_sha256':rt.digest(source),'published_sha256':rt.digest(stage)})
            metadata.append({'master_workbook':source.name,'master_workbook_sha256':rt.digest(source)})
        legacy=root/c.REGISTRY;legacy.parent.mkdir(parents=True)
        c.publish(root,old,legacy,researcher_authorized=True)
        for i in range(3):
            prior=root/f'prior{i}.bin';prior.write_bytes((root/f'm{i}.bin').read_bytes())
            accepted=root/f'accepted{i}.bin';accepted.write_bytes(('synthetic accepted '+str(i)).encode())
            proof=root/f'proof{i}.json';rt.write_json(proof,{'status':'pass','saved_sha256':rt.digest(accepted)})
            new.append({'path':f'm{i}.bin','backup':prior.name,'stage':accepted.name,'original_sha256':rt.digest(prior),'published_sha256':rt.digest(accepted)})
            receipts[f'm{i}.bin']={'path':proof.name,'sha256':rt.digest(proof)}
        authority=root/'authority.txt';authority.write_text('Synthetic publication authorization')
        successor=root/c.FINAL_REGISTRY;successor.parent.mkdir(parents=True)
        options={'researcher_authorized':True,'native_receipts':receipts,'previous_registry':{'path':c.REGISTRY,'sha256':rt.digest(legacy)},'authority':{'path':authority.name,'sha256':rt.digest(authority)}}
        return old,new,metadata,successor,options

    def test_successful_publication_retains_frozen_originals_and_exact_native_bytes(self):
        with tempfile.TemporaryDirectory(prefix='freeze_pub_') as tmp:
            root=Path(tmp);old,new,meta,target,options=self.fixture(root);legacy=(root/c.REGISTRY).read_bytes()
            c.publish(root,new,target,**options)
            self.assertEqual((root/c.REGISTRY).read_bytes(),legacy)
            for record,metadata in zip(new,meta):
                self.assertEqual((root/record['path']).read_bytes(),(root/record['stage']).read_bytes())
                self.assertEqual(rt.digest(c.original_master(root,metadata)),metadata['master_workbook_sha256'])
            self.assertTrue(rt.read_json(target)['native_excel_acceptance_of_consolidated_masters'])
            self.assertTrue(rt.read_json(target)['adjudication_performed'])

    def test_repeat_is_read_only_and_later_researcher_edits_are_preserved(self):
        with tempfile.TemporaryDirectory(prefix='freeze_repeat_') as tmp:
            root=Path(tmp);old,new,meta,target,options=self.fixture(root)
            c.publish(root,new,target,**options);sha=rt.digest(target)
            self.assertEqual(c.publish(root,new,target,**options)['status'],'verified_existing_read_only')
            self.assertEqual(rt.digest(target),sha)
            (root/new[0]['path']).write_bytes(b'Synthetic later researcher decision')
            with self.assertRaises(ValueError):c.publish(root,new,target,**options)
            with self.assertRaises(ValueError):c.original_master(root,meta[0])
            self.assertEqual((root/new[0]['path']).read_bytes(),b'Synthetic later researcher decision')

    def test_missing_or_mismatched_native_receipts_refuse_before_publication(self):
        for invalid in ('missing','mismatched'):
            with self.subTest(invalid=invalid),tempfile.TemporaryDirectory(prefix='freeze_proof_') as tmp:
                root=Path(tmp);old,new,meta,target,options=self.fixture(root)
                if invalid=='missing':options['native_receipts'].pop('m0.bin')
                else:
                    proof=root/'wrong.json';rt.write_json(proof,{'status':'pass','saved_sha256':'0'*64})
                    options['native_receipts']['m0.bin']={'path':proof.name,'sha256':rt.digest(proof)}
                with self.assertRaises(ValueError):c.publish(root,new,target,**options)
                self.assertFalse(target.exists())
                self.assertEqual(rt.digest(root/'m0.bin'),old[0]['published_sha256'])

    def test_evidence_tampering_does_not_rebind_historical_source(self):
        for field in ('receipt','authority','predecessor'):
            with self.subTest(field=field),tempfile.TemporaryDirectory(prefix='freeze_tamper_') as tmp:
                root=Path(tmp);old,new,meta,target,options=self.fixture(root)
                c.publish(root,new,target,**options)
                path=root/({'receipt':'proof0.json','authority':'authority.txt','predecessor':c.REGISTRY}[field])
                # Keep historical JSON syntactically readable; byte binding must reject it.
                path.write_bytes(path.read_bytes()+b' ')
                with self.assertRaises(ValueError):c.original_master(root,meta[0])

    def test_final_manifest_verification_detects_changed_frozen_inputs(self):
        with tempfile.TemporaryDirectory(prefix='freeze_seal_') as tmp:
            root=Path(tmp);old,new,meta,target,options=self.fixture(root)
            c.publish(root,new,target,**options)
            source=root/'input.txt';source.write_text('Synthetic immutable candidate input')
            rt.write_json(root/c.FINAL_DATASET,{'dataset_version':'1.0','bindings':[{'path':'input.txt','sha256':rt.digest(source)}]})
            self.assertEqual(c.verify_publication(root)['provenance_bindings'],'pass')
            source.write_text('Synthetic modified input')
            with self.assertRaises(ValueError):c.verify_publication(root)

"""Synthetic native review controls and read-only historical VBA evidence."""
from copy import deepcopy
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile,ZIP_DEFLATED
import xml.etree.ElementTree as ET
import io
import re
from xml.sax.saxutils import quoteattr

from llm_experiments import vba_integrity as vba,human_native as native,human_synthetic as synthetic
from llm_experiments import human_review as human,human_study as study,judge_review_runtime as rt
from llm_experiments.human_ooxml import edit_cells


def serialize(root, source, part):
    """Keep mutation fixtures MC-valid so each tests its intended guard."""
    with ZipFile(source) as archive: raw=archive.read(part)
    bindings=dict(value for _,value in ET.iterparse(io.BytesIO(raw),events=['start-ns']))
    text=ET.tostring(root,encoding='unicode')
    opening=text[:text.index('>')]
    missing=''.join(' xmlns'+(':'+p if p else '')+'='+quoteattr(uri)
                    for p,uri in bindings.items()
                    if not re.search(r'\bxmlns'+(':'+re.escape(p) if p else '')+r'=',opening))
    return (opening+missing+text[len(opening):]).encode()


def repack(source,target,changes):
    with ZipFile(source) as z:parts={n:z.read(n) for n in z.namelist()}
    parts.update(changes)
    with ZipFile(target,'x',ZIP_DEFLATED) as z:
        for name,data in parts.items():z.writestr(name,data)


class VbaIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=human.ROOT
        with ZipFile(cls.root/'results/tests/human_native_v2/synthetic_private/primary.xlsm') as z:cls.issued=z.read('xl/vbaProject.bin')
        with ZipFile(cls.root/'results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm') as z:cls.saved=z.read('xl/vbaProject.bin')

    def test_actual_native_serialization_preserves_source_compiled_and_security_semantics(self):
        result=vba.compare(self.issued,self.saved)
        self.assertFalse(result['binary_identical'])
        self.assertEqual(result['logical_streams'],18)
        self.assertEqual(result['byte_identical_non_project_streams'],17)
        self.assertTrue(result['all_source_and_compiled_streams_identical'])
        self.assertTrue(result['project_security_semantics_identical'])
        self.assertFalse(result['source_only_or_recompiled_cache_exceptions_allowed'])

    def test_source_and_compiled_cache_changes_are_rejected(self):
        compound=vba.Compound(self.issued)
        for name in ('VBA/KriterienSync','VBA/_VBA_PROJECT','VBA/__SRP_0','VBA/dir'):
            prefix=compound.streams[name][:16];offset=self.issued.find(prefix)
            self.assertGreaterEqual(offset,0)
            changed=bytearray(self.issued);changed[offset]^=1
            with self.subTest(name=name),self.assertRaises(ValueError):vba.compare(self.issued,bytes(changed))

    def test_project_metadata_and_malformed_security_changes_fail_closed(self):
        changed=self.issued.replace(b'Name="VBAProject"',b'Name="BadProject"')
        self.assertNotEqual(changed,self.issued)
        with self.assertRaises(ValueError):vba.compare(self.issued,changed)
        project=vba.Compound(self.issued).streams['PROJECT']
        with self.assertRaises(ValueError):vba.project_semantics(project.replace(b'CMG="',b'CMG="00',1))
        changed=bytearray(self.issued);changed[30]=12
        with self.assertRaises(ValueError):vba.compare(self.issued,bytes(changed))
        with self.assertRaises(ValueError):vba.Compound(self.issued[:-1])


class NativeReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='native3_')
        cls.base=Path(cls.tmp.name)/'package'
        cls.plan=synthetic.prepare(cls.base)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='native_case_');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.private=self.root/'private';shutil.copytree(self.base/'synthetic_private',self.private)
        self.complete=self.base/'programmatic_complete.xlsm'
        self.manifest=rt.read_json(self.private/'human_review_manifest.json')

    def test_small_package_has_all_categories_multiple_responses_and_exact_dimension_lists(self):
        self.assertEqual((self.plan['responses'],self.plan['criterion_rows']),(14,92))
        self.assertEqual(len(self.plan['manual_criterion_targets']),7)
        audit=native.validation_audit(self.base/'Human_Review_Synthetic.xlsm')
        self.assertEqual(audit['dimension_lists_and_nonoverlap'],'pass')
        snapshots=rt.read_json(self.private/'scientific_inputs.json')['primary']
        by_task={}
        for public in snapshots.values():
            key=public['candidate']['task_id'];reference=public['reference']
            if key in by_task:self.assertEqual(reference,by_task[key])
            else:by_task[key]=reference
        with ZipFile(self.base/'Human_Review_Synthetic.xlsm') as z:
            raw=b'\n'.join(z.read(n) for n in z.namelist())
            for value in (b'SECRET_MODEL',b'SYNTHETIC_IDENTITY_',b'candidate_01',b'candidate_02',b'selection_reasons'):
                self.assertNotIn(value,raw)

    def test_valid_native_vba_complete_import_exact_archive_notes_aggregation_and_duplicates(self):
        with ZipFile(human.ROOT/'results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm') as z:binary=z.read('xl/vbaProject.bin')
        saved=self.root/'saved.xlsm';repack(self.complete,saved,{'xl/vbaProject.bin':binary})
        report=native.import_workbook(self.private,saved,self.root/'import',finalized=True)
        self.assertEqual((report['valid_reviews'],report['complete_reviews'],report['invalid_reviews']),(14,14,0))
        self.assertEqual(saved.read_bytes(),(self.root/'import/submitted.xlsm').read_bytes())
        records=rt.jsonl(self.root/'import/human_reviews.jsonl')
        self.assertEqual(sum(len(r['review']['criterion_evaluations']) for r in records),92)
        self.assertEqual({r['label'] for r in records},{'correct','mostly correct','mostly incorrect','incorrect'})
        self.assertTrue(any(r['review']['additional_scientific_errors'] and r['review']['verification_calculations'] for r in records))
        self.assertTrue(any(c['reviewer_note']=='Optional synthetic reviewer note.' for r in records for c in r['review']['criterion_evaluations']))
        before={p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()}
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            native.import_workbook(self.private,self.complete,self.root/'again',finalized=True)
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            human.import_workbook(self.private,self.complete,self.root/'legacy_again',finalized=True)
        self.assertFalse((self.root/'again').exists())
        self.assertEqual(before,{p.name:rt.digest(p) for p in (self.private/'import_history').iterdir()})
        with self.assertRaises(ValueError):human.unblind(self.private,self.root/'import',self.root/'not_authorized')
        result=human.unblind(self.private,self.root/'import',self.root/'unblinded',authorized=True)
        self.assertEqual(result['unblinded_reviews'],14)

    def test_finalization_and_policy_integrity_required(self):
        with self.assertRaisesRegex(ValueError,'finalization'):
            native.import_workbook(self.private,self.complete,self.root/'not_created')
        self.assertFalse((self.private/'import_history').exists())
        policy=rt.read_json(self.private/'native_contract.v1.json');policy['private_manifest_sha256']='bad'
        (self.private/'native_contract.v1.json').write_text(rt.canonical(policy))
        with self.assertRaisesRegex(ValueError,'contract'):
            native.import_workbook(self.private,self.complete,self.root/'not_created',finalized=True)

    def test_partial_staging_does_not_finalize_or_invent_and_unresolved_is_preserved(self):
        report=native.stage(self.private,self.base/'Human_Review_Synthetic.xlsm',self.root/'stage')
        self.assertEqual((report['valid_reviews'],report['invalid_reviews']),(7,7))
        self.assertFalse((self.private/'import_history').exists())
        partial=self.root/'unresolved.xlsm';synthetic.complete(self.base,partial,unresolved=True)
        report=native.import_workbook(self.private,partial,self.root/'import',finalized=True)
        self.assertEqual((report['complete_reviews'],report['incomplete_reviews'],report['invalid_reviews']),(13,1,0))
        unresolved=next(r for r in rt.jsonl(self.root/'import/human_reviews.jsonl') if not r['complete'])
        self.assertEqual(unresolved['label'],'no status');self.assertIsNone(unresolved['binary_label'])

    def test_wrong_vc_dropdown_overlap_invalid_vc_status_and_immutable_input_are_rejected(self):
        with ZipFile(self.complete) as z:raw=z.read('xl/worksheets/sheet2.xml')
        root=ET.fromstring(raw);cells={c.get('r'):c for c in root.findall('.//{*}sheetData/{*}row/{*}c')}
        row=next(n for n in range(2,94) if cells['D'+str(n)].findtext('.//{*}t')=='VC')
        validations=root.find('{*}dataValidations');wrong=deepcopy(validations[0]);wrong.set('sqref','G'+str(row));validations.append(wrong)
        bad=self.root/'bad_dv.xlsm';repack(self.complete,bad,{'xl/worksheets/sheet2.xml':serialize(root,self.complete,'xl/worksheets/sheet2.xml')})
        with self.assertRaisesRegex(ValueError,'dropdown'):native.assess(self.private,bad)
        rating=self.root/'bad_status.xlsm';edit_cells(self.complete,rating,{'xl/worksheets/sheet2.xml':{'G'+str(row):'Mostly correct'}})
        report=native.import_workbook(self.private,rating,self.root/'invalid_import',finalized=True)
        self.assertEqual(report['invalid_reviews'],1)
        with self.assertRaisesRegex(ValueError,'Technical validation'):human.unblind(self.private,self.root/'invalid_import',self.root/'blocked',authorized=True)
        changed=self.root/'input.xlsm';edit_cells(self.complete,changed,{'xl/worksheets/sheet4.xml':{'D2':'Changed immutable question'}})
        with self.assertRaisesRegex(ValueError,'Immutable'):native.assess(self.private,changed)

    def test_macro_assignment_or_executable_named_range_changes_are_rejected(self):
        with ZipFile(self.complete) as z:root=ET.fromstring(z.read('xl/workbook.xml'))
        names=root.find('{*}definedNames')
        if names is None:names=ET.SubElement(root,workbook_tag('definedNames'))
        ET.SubElement(names,workbook_tag('definedName'),{'name':'Auto_Open'}).text='Unauthorized macro entry'
        changed=self.root/'macro.xlsm';repack(self.complete,changed,{'xl/workbook.xml':serialize(root,self.complete,'xl/workbook.xml')})
        with self.assertRaisesRegex(ValueError,'Macro assignment'):native.assess(self.private,changed)
        names[-1].set('name','_xlnm._FilterDatabase')
        disguised=self.root/'filter_macro.xlsm';repack(self.complete,disguised,{'xl/workbook.xml':serialize(root,self.complete,'xl/workbook.xml')})
        with self.assertRaisesRegex(ValueError,'Macro assignment'):native.assess(self.private,disguised)

    def test_native_validation_grouping_and_revision_uids_are_semantically_equivalent(self):
        with ZipFile(self.complete) as z:root=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
        validations=root.find('{*}dataValidations');rule=validations[0];areas=rule.get('sqref').split()
        rule.set('sqref',areas[0])
        rule.set('{http://schemas.microsoft.com/office/spreadsheetml/2014/revision}uid','{SYNTHETIC-REVISION}')
        for area in areas[1:]:
            copied=deepcopy(rule);copied.set('sqref',area);validations.append(copied)
        validations.set('count',str(len(validations)))
        saved=self.root/'regrouped.xlsm';repack(self.complete,saved,{'xl/worksheets/sheet2.xml':serialize(root,self.complete,'xl/worksheets/sheet2.xml')})
        self.assertEqual(native.assess(self.private,saved)[4]['complete_reviews'],14)

    def test_stale_native_classification_cache_is_not_accepted(self):
        with ZipFile(self.complete) as z:root=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
        c=next(c for c in root.findall('.//{*}sheetData/{*}row/{*}c') if c.get('r')=='F2')
        c.set('t','str');value=c.find('{*}v')
        if value is None:value=ET.SubElement(c,workbook_tag('v'))
        value.text='unauthorized cached class'
        changed=self.root/'cache.xlsm';repack(self.complete,changed,{'xl/worksheets/sheet4.xml':serialize(root,self.complete,'xl/worksheets/sheet4.xml')})
        with self.assertRaisesRegex(ValueError,'cached classification'):native.assess(self.private,changed)


def workbook_tag(name):return '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'+name


class ApprovedWorkloadTests(unittest.TestCase):
    def test_ordinal_counts_and_provisional_category_allocation_are_authentic_and_not_approved(self):
        result=study.workload();scenario=result['approved_scenario']
        self.assertEqual((scenario['with_10_percent']['responses'],scenario['with_10_percent']['criterion_rows']),(75,542))
        self.assertEqual((scenario['with_15_percent']['responses'],scenario['with_15_percent']['criterion_rows']),(91,645))
        self.assertEqual((scenario['incremental_to_15']['responses'],scenario['incremental_to_15']['criterion_rows']),(16,103))
        proposed=result['provisional_allocation']
        self.assertEqual([proposed['initial'][r]['criterion_rows'] for r in ('Reviewer 1','Reviewer 2')],[291,251])
        self.assertEqual([proposed['extended'][r]['criterion_rows'] for r in ('Reviewer 1','Reviewer 2')],[321,324])
        with self.assertRaisesRegex(ValueError,'pending'):study.require_final_assignments()


if __name__=='__main__':unittest.main()

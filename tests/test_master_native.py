"""Synthetic native serialization equivalence, without repairing submissions."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile,ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import master_native as n,review_consolidation as c,review_workbooks as native,human_ooxml
from tests.test_review_consolidation import synthetic_entries
from tests.test_master_cell_order import native_ordered_fixture_parts


class NativeMasterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='native_master_');cls.root=Path(cls.temp.name)
        entries=synthetic_entries();source=cls.root/'source.xlsm';cls.issued=cls.root/'issued.xlsm'
        parts,_=native.prepare_parts(rubric.TEMPLATE,[(e['task'],e['response']) for e in entries])
        with ZipFile(source,'x',ZIP_DEFLATED) as z:
            for name,data in native_ordered_fixture_parts(parts).items():z.writestr(name,data)
        c.build_workbook(source,cls.issued,entries)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_complete_synthetic_workbook_validates_read_only(self):
        result=n.verify(self.issued,self.issued)
        self.assertEqual(result['status'],'pass');self.assertFalse(result['submission_modified'])
        self.assertTrue(result['vba']['all_source_and_compiled_streams_identical'])

    def test_relationship_id_relabeling_preserves_identity_and_targets(self):
        data=n.parts(self.issued)
        for part in ('xl/workbook.xml','xl/_rels/workbook.xml.rels'):
            data[part]=data[part].replace(b'rIdConsolidated1',b'rIdSyntheticRename')
        target=self.root/'relabel.xlsm'
        with ZipFile(target,'x',ZIP_DEFLATED) as z:
            for name,raw in data.items():z.writestr(name,raw)
        self.assertEqual(n.verify(target,self.issued)['status'],'pass')

    def test_changed_assessment_rejected_after_serialization(self):
        target=self.root/'modified.xlsm'
        human_ooxml.edit_cells(self.issued,target,{'xl/worksheets/sheet2.xml':{'G2':'Incorrect'}})
        with self.assertRaisesRegex(ValueError,'immutable data'):n.verify(target,self.issued)

    def test_unexpected_package_parts_and_style_edits_fail_closed(self):
        import re
        for kind in ('unknown_part','changed_style'):
            data=n.parts(self.issued)
            if kind=='unknown_part':data['xl/unexpected.bin']=b'Synthetic unexpected binary'
            else:
                part='xl/worksheets/sheet2.xml';raw=data[part]
                match=re.search(rb'<c\b[^>]*\br="G2"[^>]*>',raw)
                opening=match[0]
                if re.search(rb'\bs="[0-9]+"',opening):changed=re.sub(rb'\bs="[0-9]+"',b's="9999"',opening)
                else:changed=opening[:-1]+b' s="9999">'
                data[part]=raw[:match.start()]+changed+raw[match.end():]
            target=self.root/(kind+'.xlsm')
            with ZipFile(target,'x',ZIP_DEFLATED) as z:
                for name,raw in data.items():z.writestr(name,raw)
            with self.subTest(kind=kind),self.assertRaises(ValueError):n.verify(target,self.issued)

    def test_shared_formula_expansion_preserves_relative_and_absolute_references(self):
        data={'xl/workbook.xml':b'<workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Synthetic" r:id="r1"/></sheets></workbook>',
              'xl/_rels/workbook.xml.rels':b'<Relationships><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>',
              'xl/worksheets/sheet1.xml':b'<worksheet><sheetData><row r="2"><c r="N2"><f t="shared" si="1" ref="N2:N3">G2+$A$1</f></c></row><row r="3"><c r="N3"><f t="shared" si="1"/></c></row></sheetData></worksheet>'}
        self.assertEqual(n.formulas(data)['Synthetic'],{'N2':'G2+$A$1','N3':'G3+$A$1'})

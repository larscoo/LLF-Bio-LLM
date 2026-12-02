"""Recovery-warning regression: MC string prefixes are not XML expanded names."""
import hashlib
from pathlib import Path
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from llm_experiments import human_ooxml as xml, human_synthetic as synthetic
from llm_experiments import human_native as native, human_review as human
from llm_experiments import human_workbook as workbook, judge_review_runtime as rt


class CompatibilityPrefixTests(unittest.TestCase):
    def test_all_compatibility_prefix_lists_and_qnames_resolve_in_local_scope(self):
        start = f'<root xmlns:mc="{xml.MC}" xmlns:e="urn:extra"'
        for attribute, value in [('Ignorable', 'e'), ('MustUnderstand', 'e'),
                                 ('PreserveElements', 'e:*'), ('PreserveAttributes', 'e:id'),
                                 ('ProcessContent', 'e:container')]:
            with self.subTest(attribute=attribute):
                xml.check_xml((start+f' mc:{attribute}="{value}"/>').encode())
                with self.assertRaisesRegex(ValueError, 'undeclared prefix'):
                    xml.check_xml((start+f' mc:{attribute}="missing"/>').encode())
        xml.check_xml((start+'><child xmlns:f="urn:local" mc:Ignorable="f"/></root>').encode())
        with self.assertRaisesRegex(ValueError, 'undeclared prefix'):
            xml.check_xml((start+'><child xmlns:f="urn:local"/><sibling mc:Ignorable="f"/></root>').encode())
        xml.check_xml((start+'><mc:AlternateContent><mc:Choice Requires="e"/></mc:AlternateContent></root>').encode())
        with self.assertRaisesRegex(ValueError, 'undeclared prefix'):
            xml.check_xml((start+'><mc:AlternateContent><mc:Choice Requires="unknown"/></mc:AlternateContent></root>').encode())

    def test_real_historical_files_pin_the_generation_boundary(self):
        root=human.ROOT/'results/tests'
        for path in (workbook.rubric.TEMPLATE, root/'human_native_v2/synthetic_private/primary.xlsm',
                     root/'human_native_v2/Human_Review_Synthetic_Completed.xlsm',root/'human_native_v5/base.xlsm'):
            self.assertEqual(xml.validate_package_xml(path)['compatibility_prefix_resolution'],'pass')
        for version in (3,4,5):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, 'sheet2.xml: Ignorable references undeclared prefix'):
                xml.validate_package_xml(root/f'human_native_v{version}/Human_Review_Synthetic.xlsm')


class CellEditTests(unittest.TestCase):
    def test_changes_only_selected_cells_and_preserves_outer_markup_and_cr_text(self):
        source=human.ROOT/'results/tests/human_native_v5/base.xlsm'
        original=source.read_bytes()
        with tempfile.TemporaryDirectory(prefix='cells6_') as tmp:
            target=Path(tmp)/'edited.xlsm'
            edits={'xl/worksheets/sheet2.xml':{'G2':'Correct','H2':'Literal <tag> & text\r\nsecond line','J2':'ja'},
                   'xl/worksheets/sheet4.xml':{'G2':'reviewed'}}
            xml.edit_cells(source,target,edits)
            self.assertEqual(xml.validate_package_xml(target)['compatibility_prefix_resolution'],'pass')
            with ZipFile(source) as a, ZipFile(target) as b:
                for name in a.namelist():
                    before,after=a.read(name),b.read(name)
                    if name not in edits:
                        self.assertEqual(before,after)
                        continue
                    outer=lambda raw:re.sub(rb'<sheetData>.*?</sheetData>',b'<sheetData/>',raw,flags=re.S)
                    self.assertEqual(outer(before),outer(after))
                    def without_edits(raw):
                        root=ET.fromstring(raw)
                        for row in root.findall('./{*}sheetData/{*}row'):
                            for c in list(row):
                                if c.get('r') in edits[name]:row.remove(c)
                        return ET.tostring(root)
                    self.assertEqual(without_edits(before),without_edits(after))
            self.assertEqual(workbook.worksheet_cells(target)['Kriterienbewertung A']['cells']['H2'],edits['xl/worksheets/sheet2.xml']['H2'])
            with self.assertRaises(FileExistsError):xml.edit_cells(source,target,edits)
            with self.assertRaisesRegex(ValueError,'missing address'):
                xml.edit_cells(source,Path(tmp)/'missing.xlsm',{'xl/worksheets/sheet2.xml':{'G999':'Incorrect'}})
        self.assertEqual(source.read_bytes(),original)

    def test_full_sheet_reserialization_is_rejected_even_when_cells_unchanged(self):
        source=human.ROOT/'results/tests/human_native_v5/base.xlsm'
        with tempfile.TemporaryDirectory(prefix='bad_mc6_') as tmp:
            target=Path(tmp)/'bad.xlsm'
            with ZipFile(source) as a, ZipFile(target,'x',ZIP_DEFLATED) as b:
                for name in a.namelist():
                    raw=a.read(name)
                    if name=='xl/worksheets/sheet2.xml':raw=ET.tostring(ET.fromstring(raw))
                    b.writestr(name,raw)
            # Ordinary XML parsing and the semantic reader both miss the defect.
            self.assertEqual(workbook.worksheet_cells(source),workbook.worksheet_cells(target))
            with self.assertRaisesRegex(ValueError,'OOXML markup compatibility'):
                native.verify_submission(target,source,{})
            with self.assertRaisesRegex(ValueError,'OOXML markup compatibility'):
                native.verify_submission(target,target,{})

    def test_fresh_package_retains_all_v5_synthetic_inputs_targets_and_ratings(self):
        old=human.ROOT/'results/tests/human_native_v5'
        with tempfile.TemporaryDirectory(prefix='kit6_') as tmp:
            out=Path(tmp)/'kit';plan=synthetic.prepare(out)
            self.assertEqual(plan,rt.read_json(old/'manual_plan.json'))
            self.assertEqual(workbook.worksheet_cells(out/'Human_Review_Synthetic.xlsm'),
                             workbook.worksheet_cells(old/'Human_Review_Synthetic.xlsm'))
            self.assertEqual((out/'Human_Review_Synthetic_References.html').read_bytes(),
                             (old/'Human_Review_Synthetic_References.html').read_bytes())
            for name in ('base.xlsm','Human_Review_Synthetic.xlsm','programmatic_complete.xlsm'):
                self.assertEqual(xml.validate_package_xml(out/name)['compatibility_prefix_resolution'],'pass')
            self.assertFalse((out/'synthetic_private/import_history').exists())
            self.assertFalse((out/'Human_Review_Synthetic_Completed.xlsm').exists())
            native.contract(out/'synthetic_private')


if __name__=='__main__':unittest.main()

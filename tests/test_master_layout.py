"""Presentation-only A:U layout and retained dependency regression checks."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from llm_experiments import review_consolidation as c, review_workbooks as native
from tests.test_review_consolidation import synthetic_entries
from tests.test_master_cell_order import native_ordered_fixture_parts


class MainLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='master_layout_')
        cls.root=Path(cls.temp.name);cls.entries=synthetic_entries()
        cls.source=cls.root/'source.xlsm';cls.output=cls.root/'layout.xlsm'
        parts,_=native.prepare_parts(rubric.TEMPLATE,[(e['task'],e['response']) for e in cls.entries])
        with ZipFile(cls.source,'x',ZIP_DEFLATED) as z:
            for name,data in native_ordered_fixture_parts(parts).items():z.writestr(name,data)
        cls.proof=c.build_workbook(cls.source,cls.output,cls.entries)

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def mutated(self,part,mutator):
        with ZipFile(self.output) as z:parts={n:z.read(n) for n in z.namelist()}
        root=ET.fromstring(parts[part]);mutator(root);parts[part]=ET.tostring(root)
        target=self.root/'invalid.xlsm'
        with ZipFile(target,'w',ZIP_DEFLATED) as z:
            for name,data in parts.items():z.writestr(name,data)
        return target

    def test_exact_21_headers_and_bounds_without_hidden_replacements(self):
        proof=c.validate_main_layout(self.output)
        self.assertEqual(proof['main_columns'],21)
        source=rubric.workbook_source(self.output)['Aufgaben & Antworten']['cells']
        self.assertEqual([source[c.column(n)+'1'] for n in range(1,22)],c.MAIN_HEADERS)
        with ZipFile(self.output) as z:
            root=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
            self.assertEqual(root.find(native.tag('autoFilter')).get('ref'),'A1:U8')
            self.assertTrue(all(int(n.get('max'))<=21 and n.get('hidden','0')=='0' for n in root.findall('./{*}cols/{*}col')))
            self.assertTrue(all(c._cell_position(n.get('r'))[1]<=21 for n in root.findall('./{*}sheetData/{*}row/{*}c')))
        self.assertEqual(self.proof['validation']['main_layout_version'],'1.1')

    def test_nine_sheet_identities_and_vba_preserved(self):
        with ZipFile(self.output) as z,ZipFile(self.source) as old:
            sheets=list(ET.fromstring(z.read('xl/workbook.xml')).find(native.tag('sheets')))
            originals=list(ET.fromstring(old.read('xl/workbook.xml')).find(native.tag('sheets')))
            self.assertEqual([s.get('name') for s in sheets],[*c.human_xml.SHEETS,*c.EXTRA_SHEETS])
            self.assertEqual([s.attrib for s in sheets[:6]],[s.attrib for s in originals])
            self.assertEqual(z.read('xl/vbaProject.bin'),old.read('xl/vbaProject.bin'))
            draw=ET.fromstring(z.read('xl/drawings/drawing1.xml'))
            self.assertTrue(all(int(n.text)<21 for n in draw.findall('.//{*}col')))
            self.assertTrue(all(int(n.text)>8 for n in draw.findall('.//{*}row')))
            self.assertNotIn(b'macro="KriterienAktualisieren"',z.read('xl/drawings/drawing1.xml'))

    def test_reference_scope_text_literals_and_crossing_ranges(self):
        for formula in ('V2', '$AT$2', 'SUM(A1:AT7)', 'SUM($A:$AT)', 'SUM(2:2)', "'Aufgaben & Antworten'!W2"):
            with self.subTest(formula=formula):self.assertTrue(c.removed_column_references(formula,'Aufgaben & Antworten'))
        for formula in ('U2', 'AU2', 'SUM(A1:U7)', 'IF(U2="V2",1,0)', "'Kriterienbewertung A'!V2"):
            with self.subTest(formula=formula):self.assertFalse(c.removed_column_references(formula,'Aufgaben & Antworten'))
        self.assertFalse(c.removed_column_references('V2','Kriterienbewertung A'))
        self.assertTrue(c.removed_column_references("'Aufgaben & Antworten'!$V$2",'Übersicht'))

    def test_extra_main_cells_and_column_definitions_rejected(self):
        for kind in ('cell','column'):
            def mutate(root):
                if kind=='cell':ET.SubElement(root.find('./{*}sheetData/{*}row'),native.tag('c'),{'r':'V1'})
                else:ET.SubElement(root.find(native.tag('cols')),native.tag('col'),{'min':'22','max':'22','hidden':'1'})
            target=self.mutated('xl/worksheets/sheet4.xml',mutate)
            with self.subTest(kind=kind),self.assertRaises(ValueError):c.validate_main_layout(target)

    def test_retained_formula_cannot_use_removed_column(self):
        for part,formula in [('sheet4.xml','V2'),('sheet1.xml',"'Aufgaben & Antworten'!W2"),('sheet9.xml',"SUM('Aufgaben & Antworten'!A2:AT7)")]:
            def mutate(root):
                cell=root.find('./{*}sheetData/{*}row/{*}c')
                f=cell.find(native.tag('f'))
                if f is None:f=ET.SubElement(cell,native.tag('f'))
                f.text=formula
            target=self.mutated('xl/worksheets/'+part,mutate)
            with self.subTest(part=part),self.assertRaisesRegex(ValueError,'depends on removed'):c.validate_main_layout(target)

    def test_named_and_validation_dependencies_rejected(self):
        def named(root):ET.SubElement(root.find(native.tag('definedNames')),native.tag('definedName'),{'name':'SyntheticBad'}).text="'Aufgaben & Antworten'!V2"
        target=self.mutated('xl/workbook.xml',named)
        with self.assertRaisesRegex(ValueError,'Defined name'):c.validate_main_layout(target)
        def validation(root):root.find('./{*}dataValidations/{*}dataValidation/{*}formula1').text='V2'
        target=self.mutated('xl/worksheets/sheet4.xml',validation)
        with self.assertRaisesRegex(ValueError,'Workbook control'):c.validate_main_layout(target)

    def test_aggregation_stays_formula_driven_and_scientific_records_unchanged(self):
        before=rubric.workbook_source(self.source)['Aufgaben & Antworten']['formulas']
        after=rubric.workbook_source(self.output)['Aufgaben & Antworten']
        for address,formula in before.items():self.assertEqual(after['formulas'][address],formula)
        for n in range(2,9):
            self.assertIn('COUNTIFS',after['formulas']['Q'+str(n)]['text'])
            self.assertEqual(after['cells'].get('N'+str(n),''),'')
        self.assertEqual(self.proof['criterion_counts'],{'judge_a':46,'judge_b':46,'human':46})
        self.assertEqual(c.validate_cell_storage(self.output)['physical_cell_order'],'pass')


if __name__=='__main__':unittest.main()

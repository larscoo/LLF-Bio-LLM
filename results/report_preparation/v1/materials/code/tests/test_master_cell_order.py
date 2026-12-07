"""Reproduce the native Excel repair caused by sparse-row cell appends."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile,ZIP_DEFLATED

from llm_experiments import review_consolidation as c,review_workbooks as native
from tests.test_review_consolidation import synthetic_entries
from dataset_pipeline import rubric_v20 as rubric


def native_ordered_fixture_parts(parts):
    """Model a native-saved original, without changing any synthetic cell data.

    The legacy raw template-population helper can itself append missing source
    fields. Production originals were subsequently native-saved and are ordered.
    Only the INPUT fixture is normalized; consolidation output must pass as-is.
    """
    result=dict(parts)
    for name,raw in parts.items():
        if not name.startswith('xl/worksheets/') or not name.endswith('.xml'):continue
        rows=c._rows(raw)
        for row in rows:row[:]=sorted(row,key=lambda cell:c._cell_position(cell.get('r'))[1])
        result[name]=native.replace_data(raw,rows).encode()
    return result


class SparseCellRegressionTests(unittest.TestCase):
    def test_missing_original_columns_are_inserted_between_existing_columns(self):
        row=ET.Element(native.tag('row'),{'r':'9'})
        for col in ('A','B','C','D','E','F','G','J','M','O'):
            ET.SubElement(row,native.tag('c'),{'r':col+'9'})
        for col in ('H','I','K','L'):c._cell(row,col,'Synthetic reviewer field')
        self.assertEqual([x.get('r') for x in row],['A9','B9','C9','D9','E9','F9','G9','H9','I9','J9','K9','L9','M9','O9'])

    def test_column_order_is_numeric_across_z_and_aa(self):
        row=ET.Element(native.tag('row'),{'r':'1'})
        for col in ('A','Z','AB'):ET.SubElement(row,native.tag('c'),{'r':col+'1'})
        c._cell(row,'AA','Synthetic header');c._cell(row,'H','Synthetic header')
        self.assertEqual([x.get('r') for x in row],['A1','H1','Z1','AA1','AB1'])

    def test_existing_cell_updates_retain_position_style_and_formula_attributes(self):
        row=ET.Element(native.tag('row'),{'r':'2'})
        cell=ET.SubElement(row,native.tag('c'),{'r':'G2','s':'12','t':'str'})
        ET.SubElement(cell,native.tag('f'),{'t':'shared','si':'3','ref':'G2:G9'}).text='A2'
        ET.SubElement(row,native.tag('c'),{'r':'O2'})
        c._cell(row,'G',formula='A2',cached='Synthetic result')
        self.assertEqual(cell.get('s'),'12')
        self.assertEqual(cell.find(native.tag('f')).attrib,{'t':'shared','si':'3','ref':'G2:G9'})
        self.assertEqual(row[0],cell)

    def test_complete_sparse_nine_task_master_preserves_every_imported_field(self):
        entries=synthetic_entries()
        for original in entries[:2]:
            item=deepcopy(original);tid=item['task']['id']+'-sparse'
            item['task']['id']=tid;item['response_key']='candidate_01/'+tid
            item['human']['review_id']+='-sparse'
            for review in item['reviews'].values():review['task_id']=tid
            entries.append(item)
        with tempfile.TemporaryDirectory(prefix='sparse_master_') as tmp:
            root=Path(tmp);source=root/'original.xlsm';target=root/'corrected.xlsm'
            parts,_=native.prepare_parts(rubric.TEMPLATE,[(e['task'],e['response']) for e in entries])
            parts=native_ordered_fixture_parts(parts)
            with ZipFile(source,'x',ZIP_DEFLATED) as z:
                for name,data in parts.items():z.writestr(name,data)
            before=rubric.workbook_source(source)['Aufgaben & Antworten']['cells']
            # The original template's later rows really omit the blank cells.
            self.assertTrue(all(col+'9' not in before for col in ('H','I','K','L')))
            c.build_workbook(source,target,entries)
            result=c.validate_workbook(target,source,entries)
            self.assertEqual(result['original_responses'],9)
            after=rubric.workbook_source(target)['Aufgaben & Antworten']['cells']
            self.assertEqual([after[col+'9'] for col in ('H','I','K','L')],['reviewed','GPT-6.2 Sol High','reviewed','GPT-6.2 Astra High'])
            self.assertEqual(c.validate_cell_storage(target)['physical_cell_order'],'pass')
            # Simulate the former append behavior; old semantic readers retain
            # all four fields, but the new physical-storage guard must reject it.
            with ZipFile(target) as z:bad_parts={n:z.read(n) for n in z.namelist()}
            sheet=ET.fromstring(bad_parts['xl/worksheets/sheet4.xml'])
            row=sheet.find('.//'+native.tag('row')+'[@r="9"]')
            cells={x.get('r'):x for x in row}
            for col in ('H','I','K','L'):row.remove(cells[col+'9'])
            offset=list(row).index(cells['O9'])+1
            for index,col in enumerate(('H','I','K','L')):row.insert(offset+index,cells[col+'9'])
            bad_parts['xl/worksheets/sheet4.xml']=ET.tostring(sheet)
            broken=root/'append_bug.xlsm'
            with ZipFile(broken,'x',ZIP_DEFLATED) as z:
                for name,data in bad_parts.items():z.writestr(name,data)
            self.assertEqual(rubric.workbook_source(broken)['Aufgaben & Antworten']['cells'],after)
            with self.assertRaisesRegex(ValueError,'Non-increasing cell order'):
                c.validate_cell_storage(broken)

    def test_duplicate_cells_and_row_mismatches_fail_closed(self):
        for reference in ('A2','B3'):
            with self.subTest(reference=reference),tempfile.TemporaryDirectory(prefix='cell_guard_') as tmp:
                path=Path(tmp)/'invalid.xlsm'
                raw=f'<worksheet xmlns="{native.NS}"><sheetData><row r="2"><c r="A2"/><c r="{reference}"/></row></sheetData></worksheet>'
                with ZipFile(path,'x',ZIP_DEFLATED) as z:z.writestr('xl/worksheets/sheet4.xml',raw)
                with self.assertRaises(ValueError):c.validate_cell_storage(path)


if __name__=='__main__':unittest.main()

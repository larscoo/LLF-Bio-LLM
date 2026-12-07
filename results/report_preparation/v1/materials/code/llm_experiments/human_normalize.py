"""Explicit, lossless-value normalization against an authenticated issuance.

Never an import exception. Validate original immutable cells/formulas and VBA
semantics first, reconstruct a fresh copy using issued OOXML, then require all
original native integrity guards. No scientific status is changed or inferred.
"""
from collections import defaultdict
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from . import human_native as native, human_ooxml as ooxml
from . import human_workbook as workbook, human_acceptance as acceptance
from . import judge_review_runtime as rt, vba_integrity


def entered_values(cells, locations):
    """Key every input by stable Review-ID and criterion ID, not current order."""
    result = {}
    criteria = cells['Kriterienbewertung A']['cells']
    main = cells['Aufgaben & Antworten']['cells']
    for rid, loc in locations.items():
        row = loc['task_row']
        if main.get('B'+str(row)) != rid:
            raise ValueError('Review-ID association changed')
        result[(rid, 'task')] = tuple(main.get(col+str(row), '') for col in 'GHI')
        for n in range(loc['criterion_first'], loc['criterion_last']+1):
            if criteria.get('B'+str(n)) != rid:
                raise ValueError('Criterion Review-ID association changed')
            cid = criteria.get('C'+str(n))
            key = (rid, cid)
            if not cid or key in result:
                raise ValueError('Missing/duplicate criterion association')
            result[key] = tuple(criteria.get(col+str(n), '') for col in 'GHIJK')
    return result


def normalize(private, submitted, destination, *, authorized=False):
    if not authorized:
        raise ValueError('Explicit researcher structural normalization authorization required')
    private, manifest, _, _ = native.contract(private)
    submitted, destination = Path(submitted), Path(destination)
    if destination.exists():
        raise FileExistsError('Choose a fresh normalized workbook path')
    before = rt.digest(submitted)
    meta = manifest['assignments']['primary']
    issued = private/meta['issued_file']
    ooxml.validate_package_xml(submitted)
    a, b = workbook.worksheet_cells(submitted), workbook.worksheet_cells(issued)
    if tuple(a) != workbook.SHEETS or tuple(b) != workbook.SHEETS:
        raise ValueError('Worksheet structure changed')
    editable = defaultdict(set)
    for loc in meta['locations'].values():
        editable['Aufgaben & Antworten'].update(c+str(loc['task_row']) for c in 'GI')
        editable['Kriterienbewertung A'].update(c+str(n) for n in range(loc['criterion_first'], loc['criterion_last']+1) for c in 'GHIJK')
    for name in workbook.SHEETS:
        if a[name]['formulas'] != b[name]['formulas']:
            raise ValueError('Formula change cannot be normalized')
        if a[name]['state'] != b[name]['state'] and not (name == '_Kriterien_Vorlage' and a[name]['state'] == 'hidden' and b[name]['state'] == 'visible'):
            raise ValueError('Unexpected worksheet visibility change')
        for addr in (a[name]['cells'].keys() | b[name]['cells'].keys()) - editable[name] - b[name]['formulas'].keys():
            if a[name]['cells'].get(addr, '') != b[name]['cells'].get(addr, ''):
                raise ValueError('Immutable human input changed: '+name+'!'+addr)
    with ZipFile(submitted) as z, ZipFile(issued) as original:
        pa, pb = ({n:x.read(n) for n in x.namelist()} for x in (z, original))
    allowed_parts = {'xl/calcChain.xml', 'xl/metadata.xml'}
    if (pa.keys() ^ pb.keys()) - allowed_parts:
        raise ValueError('Unexpected package inventory change')
    def content_types(parts):
        return sorted(tuple(sorted(n.attrib.items())) for n in ET.fromstring(parts['[Content_Types].xml'])
                      if n.get('PartName','').lstrip('/') not in allowed_parts)
    if content_types(pa) != content_types(pb):
        raise ValueError('Content types changed')
    vba = vba_integrity.compare(pb['xl/vbaProject.bin'], pa['xl/vbaProject.bin'])
    # Precisely bounded native metadata exceptions; do not accept executable
    # names, macro entry changes, dependency changes or arbitrary filter names.
    def surface(parts, received):
        parts = dict(parts)
        root = ET.fromstring(parts['xl/workbook.xml'])
        version = root.find('{*}fileVersion')
        original_version = ET.fromstring(pb['xl/workbook.xml']).find('{*}fileVersion')
        if version is not None and original_version is not None:
            current = version.get('codeName')
            if current != original_version.get('codeName'):
                if not received or current != '{00000000-0000-0000-0000-000000000000}':
                    raise ValueError('Unexpected fileVersion codeName change')
                version.set('codeName', original_version.get('codeName'))
        names = root.find('{*}definedNames')
        original_names = ET.fromstring(pb['xl/workbook.xml']).find('{*}definedNames')
        originals = {acceptance._xml_signature(n) for n in original_names} if original_names is not None else set()
        max_criterion = max(l['criterion_last'] for l in meta['locations'].values())
        max_task = max(l['task_row'] for l in meta['locations'].values())
        allowed = {'1': "'Kriterienbewertung A'!$A$1:$K$"+str(max_criterion),
                   '3': "'Aufgaben & Antworten'!$A$1:$I$"+str(max_task)}
        if names is not None:
            for node in list(names):
                if acceptance._xml_signature(node) in originals:
                    continue
                expected = allowed.get(node.get('localSheetId'))
                if (not received or node.attrib != {'name':'_xlnm._FilterDatabase','hidden':'1','localSheetId':node.get('localSheetId')}
                        or expected is None or node.text != expected):
                    raise ValueError('Unexpected named range change')
                names.remove(node)
            if not len(names):
                root.remove(names)
        parts['xl/workbook.xml'] = ET.tostring(root)
        return native._macro_surface(parts)
    if surface(pa, True) != surface(pb, False):
        raise ValueError('Macro assignments, dependencies or codeNames changed')
    # Restore defective status controls only. Changes anywhere else are not
    # assumed to be harmless and require separate investigation.
    ra, rb = acceptance.native_rules(submitted), acceptance.native_rules(issued)
    differences = {}
    permitted = {str((7, n)) for loc in meta['locations'].values() for n in range(loc['criterion_first'],loc['criterion_last']+1)}
    for name in workbook.SHEETS:
        differences[name] = {}
        if ra[name]['extension_rule_count'] != rb[name]['extension_rule_count']:
            raise ValueError('Unexpected extension formatting change')
        for kind in ('validations', 'conditional_formats'):
            addresses = [addr for addr in ra[name][kind].keys() | rb[name][kind].keys() if ra[name][kind].get(addr) != rb[name][kind].get(addr)]
            if addresses and (name != 'Kriterienbewertung A' or not set(addresses).issubset(permitted)):
                raise ValueError('Unexpected rule change outside human status cells')
            differences[name][kind] = sorted(addresses)
    originals = entered_values(a, meta['locations'])
    edits = {'xl/worksheets/sheet2.xml':{}, 'xl/worksheets/sheet4.xml':{}}
    for name, part in (('Kriterienbewertung A','xl/worksheets/sheet2.xml'), ('Aufgaben & Antworten','xl/worksheets/sheet4.xml')):
        edits[part] = {addr:a[name]['cells'].get(addr,'') for addr in editable[name]}
    ooxml.edit_cells(issued, destination, edits)
    actual, proof = native.verify_submission(destination, issued, meta['locations'])
    restored = entered_values(actual, meta['locations'])
    if restored != originals or rt.digest(submitted) != before:
        raise ValueError('Human input preservation failed')
    criteria = [v for (rid,cid),v in originals.items() if cid != 'task']
    return {'original_sha256':before, 'issued_sha256':rt.digest(issued), 'normalized_sha256':rt.digest(destination),
            'original_preserved':True, 'original_native_vba_equivalence':vba,
            'native_allowed_inventory_differences':sorted(pa.keys() ^ pb.keys()),
            'normalized_vba':'exact issued binary; equivalent to original received VBA',
            'responses_preserved':len(meta['locations']), 'criterion_rows_preserved':len(criteria),
            'nonempty_ratings_preserved':sum(bool(v[0]) for v in criteria),
            'editable_values_and_reviewer_assignments_exact':True,
            'stable_associations_sha256':rt.value_hash([[list(k),list(v)] for k,v in sorted(originals.items())]),
            'restored_rule_differences':differences, 'integrity':proof,
            'native_excel_retest':'pending; original received native caches checked separately; normalized caches require recalculation'}


def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path,required=True)
    p.add_argument('--workbook',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--authorized',action='store_true')
    a=p.parse_args(argv)
    if a.report.exists():raise FileExistsError('Choose a fresh normalization report')
    result=normalize(a.private,a.workbook,a.output,authorized=a.authorized)
    rt.write_json(a.report,result)
    print(rt.canonical({k:result[k] for k in ('original_preserved','responses_preserved','criterion_rows_preserved','nonempty_ratings_preserved')}))


if __name__=='__main__':main()

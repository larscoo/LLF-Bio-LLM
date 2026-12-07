"""Lossless surrounding markup for synthetic cell edits and strict MC checks.

ElementTree parses expanded XML names, but cannot preserve namespace bindings
used only inside string-valued mc:Ignorable/Requires/QName attributes. Never
serialize an entire Excel sheet to change a few synthetic assessment cells.
This module does not repair submitted workbooks or grant import exceptions.
"""
from copy import deepcopy
import io
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from . import human_workbook as workbook

MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
XML = 'http://www.w3.org/XML/1998/namespace'


def check_xml(data, part='<xml>'):
    """Resolve compatibility prefix/QName values in their actual local scope.

    XML well-formedness alone does not validate these string-valued attributes.
    This is a focused MC check, not a complete OOXML schema implementation.
    """
    if len(data) > 32 * 1024 * 1024 or b'<!DOCTYPE' in data or b'<!ENTITY' in data:
        raise ValueError('Unsupported XML size or DTD: ' + part)
    scopes, pending = [], {}
    try:
        for event, item in ET.iterparse(io.BytesIO(data), events=('start-ns', 'start', 'end')):
            if event == 'start-ns':
                pending[item[0]] = item[1]
            elif event == 'start':
                scope = {**(scopes[-1] if scopes else {'xml': XML}), **pending}
                scopes.append(scope)
                pending = {}
                for key, value in item.attrib.items():
                    name = key.removeprefix('{' + MC + '}')
                    prefixes = None
                    if key.startswith('{' + MC + '}'):
                        if name in ('Ignorable', 'MustUnderstand'):
                            prefixes = value.split()
                        elif name in ('PreserveElements', 'PreserveAttributes', 'ProcessContent'):
                            prefixes = [q.split(':', 1)[0] for q in value.split()]
                    elif item.tag == '{' + MC + '}Choice' and key == 'Requires':
                        prefixes = value.split()
                    if prefixes is not None:
                        for prefix in prefixes:
                            if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', prefix) or not scope.get(prefix):
                                raise ValueError(f'OOXML markup compatibility: {part}: {name} references undeclared prefix {prefix!r}')
            else:
                scopes.pop()
    except ET.ParseError as error:
        raise ValueError(f'Invalid XML in {part}: {error}') from error


def validate_package_xml(path):
    """Read-only ZIP/XML/MC gate; original bytes and namespace rules stay intact."""
    count = 0
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or len({n.casefold() for n in names}) != len(names):
            raise ValueError('Duplicate/ambiguous workbook part')
        if sum(n.file_size for n in archive.infolist()) > 64 * 1024 * 1024:
            raise ValueError('Workbook expanded size exceeds supported bound')
        if archive.testzip() is not None:
            raise ValueError('Workbook ZIP CRC mismatch')
        for name in names:
            if name.endswith(('.xml', '.rels', '.vml')):
                check_xml(archive.read(name), name)
                count += 1
    return {'zip_crc': 'pass', 'xml_well_formedness': 'pass',
            'compatibility_prefix_resolution': 'pass', 'xml_parts_checked': count,
            'complete_schema_validation': False, 'native_excel_compatibility_verified': False}


def edit_cells(source, destination, edits):
    """Edit existing synthetic cells, preserving every surrounding XML byte.

    The approved generator emits default-namespace, unprefixed sheetData/cells.
    Reject other lexical layouts rather than rewrite namespace declarations.
    File creation is exclusive. This is not a submission migration/import API.
    """
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise FileExistsError('Choose a fresh synthetic workbook destination')
    validate_package_xml(source)
    with ZipFile(source) as archive:
        parts = {n: archive.read(n) for n in archive.namelist()}
    for part, addresses in edits.items():
        raw = parts[part].decode('utf-8')
        sheet = ET.fromstring(raw)
        cells = {c.get('r'): c for c in sheet.findall('./{*}sheetData/{*}row/{*}c')}
        data = re.search(r'<sheetData(?:\s[^>]*)?>.*?</sheetData>', raw, flags=re.S)
        if data is None or not set(addresses).issubset(cells):
            raise ValueError('Unsupported cell edit layout or missing address')
        found = set()

        def replace(match):
            address = re.search(r'\br="([A-Z]+[0-9]+)"', match[0])
            if address is None or address[1] not in addresses:
                return match[0]
            address = address[1]
            if address in found:
                raise ValueError('Duplicate cell address')
            found.add(address)
            cell = deepcopy(cells[address])
            value = addresses[address]
            if isinstance(value, tuple) and value[0] == 'formula':
                for child in list(cell):
                    cell.remove(child)
                cell.attrib.pop('t', None)
                ET.SubElement(cell, workbook.tag('f')).text = value[1]
            else:
                if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', value) or len(value.encode('utf-16-le')) // 2 > 32767:
                    raise ValueError('Cell text cannot be represented losslessly in Excel')
                workbook.native.set_text(cell, value)
            return ET.tostring(cell, encoding='unicode').replace('\r', '&#13;')

        block = re.sub(r'<c(?=[\s>])[^>]*?(?:/>|>.*?</c>)', replace, data[0], flags=re.S)
        if found != set(addresses):
            raise ValueError('Unsupported lexical cell layout')
        parts[part] = (raw[:data.start()] + block + raw[data.end():]).encode('utf-8')
        check_xml(parts[part], part)
    with destination.open('xb') as stream, ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
        for name, value in parts.items():
            archive.writestr(name, value)

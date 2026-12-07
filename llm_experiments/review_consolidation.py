"""Traceable master consolidation of already validated independent reviews.

No inference, adjudication, performance statistics or scientific reinterpretation.
Use frozen aggregation and the accepted OOXML row/cell writer. Publication is
separate from staging; a hash registry makes repeat execution read-only and keeps
the original frozen master available to provenance consumers after publication.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import csv
import os
import re
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as rt, review_workbooks as native
from . import human_workbook as human_xml, human_ooxml as ooxml

VERSION = '1.0'
REGISTRY = 'results/reviews/consolidated/v1/workbooks.v1.json'
FINAL_REGISTRY = 'results/reviews/consolidated/freeze_v1/workbooks.v1.json'
FINAL_DATASET = 'results/reviews/consolidated/freeze_v1/dataset.v1.json'
HUMAN_SHEET = 'Kriterienbewertung Human'
EXTRA_SHEETS = (HUMAN_SHEET, 'Prüfnotizen', 'Adjudikation')
CRITERION_EXTRA = ['Manuelle Prüfung','Prüfgründe','Prüfer','Review-ID / Quelle']
# Presentation version is independent of the immutable scientific dataset seal.
MAIN_LAYOUT_VERSION = '1.1'
MAIN_HEADERS = [
    'Aufgabentyp', 'Task-ID', 'Schwierigkeit', 'Aufgabenstellung', 'Erklärung (Original)',
    'Antwortkorrektheit (erst nach Bewertung eintragen)', 'Bewertung Erklärung (A)',
    'Review-Status (A)', 'Reviewer (A)', 'Bewertung Erklärung (B)', 'Review-Status (B)',
    'Reviewer (B)', 'Übereinstimmung', 'Finale Bewertung (manuell bestätigt)',
    'Modell (erst nach Bewertung eintragen)', 'Modellantwort (Original)',
    'Bewertung Erklärung (Human)', 'Review-Status (Human)', 'Reviewer (Human)',
    'Erklärung bewertbar', 'Ausschlussgrund']
EXTRA_HEADERS = MAIN_HEADERS[15:]
NOTE_HEADERS = ['Quelle','Task-ID','Human Review-ID','Prüfer','Typ','Kriterium-ID',
                'Beschreibung / Notiz','Wörtlicher Beleg','Unabhängige Prüfung',
                'Werkzeug','Eingabe','Ergebnis','Manuelle Prüfung']
ADJ_HEADERS = ['Modell','Task-ID','Aufgabentyp','Prüfanlass','Bewertung A','Bewertung B',
               'Bewertung Human','Reviewer Human','Adjudikationsstatus',
               'Bestätigte Klassifikation','Begründung','Adjudikator','Datum',
               'Validierung 10%','Gezielte Auswahl','Binär A/B','Ordinal A/B',
               'Kriterienabweichung','Zusätzliche Fehler']


def column(number):
    result=''
    while number:
        number,rem=divmod(number-1,26);result=chr(65+rem)+result
    return result


def _bound_reference(root, reference):
    path=Path(root)/reference['path']
    if (not path.resolve().is_relative_to(Path(root).resolve()) or path.is_symlink()
            or not path.is_file() or rt.digest(path)!=reference['sha256']):
        raise ValueError('Publication evidence binding changed')
    return path


def _native_publication_matches(root, legacy_record):
    """Follow an explicit native-publication successor, retaining the old registry."""
    root=Path(root);path=root/FINAL_REGISTRY
    if not path.is_file():return False
    doc=rt.read_json(path)
    if (doc.get('consolidation_version')!=VERSION or doc.get('native_excel_acceptance_of_consolidated_masters') is not True
            or doc.get('adjudication_performed') is not True):raise ValueError('Invalid native publication successor')
    previous=doc['previous_registry']
    if previous['path']!=REGISTRY:raise ValueError('Native publication has wrong predecessor')
    _bound_reference(root,previous);_bound_reference(root,doc['authority'])
    found=[r for r in doc['workbooks'] if r['path']==legacy_record['path']]
    if len(found)!=1:raise ValueError('Missing/duplicate native publication successor')
    record=found[0]
    if record['original_sha256']!=legacy_record['published_sha256']:raise ValueError('Publication lineage gap')
    for field,sha in [('backup','original_sha256'),('stage','published_sha256'),('path','published_sha256')]:
        _bound_reference(root,{'path':record[field],'sha256':record[sha]})
    receipt=rt.read_json(_bound_reference(root,doc['native_receipts'][record['path']]))
    if receipt.get('status')!='pass' or receipt.get('saved_sha256')!=record['published_sha256']:
        raise ValueError('Native publication receipt mismatch')
    return True


def original_master(root, metadata):
    """Resolve frozen bytes without weakening the old master hash requirement."""
    root=Path(root);current=root/metadata['master_workbook'];expected=metadata['master_workbook_sha256']
    if rt.digest(current)==expected:return current
    registry=root/REGISTRY
    if not registry.is_file():raise ValueError('Original master workbook differs from the frozen source')
    document=rt.read_json(registry)
    if document.get('consolidation_version')!=VERSION:raise ValueError('Unsupported consolidation registry')
    found=[r for r in document['workbooks'] if r['path']==metadata['master_workbook']]
    if len(found)!=1:raise ValueError('Missing/duplicate registered original master')
    record=found[0];backup=root/record['backup']
    if (not backup.resolve().is_relative_to(root.resolve()) or record['original_sha256']!=expected
            or rt.digest(backup)!=expected or (rt.digest(current)!=record['published_sha256']
                and not _native_publication_matches(root,record))):
        raise ValueError('Registered master/backup changed; subsequent decisions preserved')
    return backup


def aggregate(review):
    # The existing cache includes both frozen source hashes and the exact status
    # vector; it reuses the authoritative scientific aggregator unchanged.
    from .human_review import _aggregate
    return _aggregate(review)


def review_summary(review, eligible=True):
    if not eligible:
        if review is not None:raise ValueError('Excluded response has a scientific review')
        return {'state':'excluded','label':None,'binary_label':None,'manual_review':False,'additional_errors':0}
    if review is None:
        return {'state':'not_selected','label':None,'binary_label':None,'manual_review':False,'additional_errors':0}
    result=aggregate(review)
    unresolved=any(c['status'] is None or c['task_level_applicable'] is None for c in review['criterion_evaluations'])
    return {'state':'reviewed_unresolved' if unresolved else 'reviewed_complete',
            'label':None if result['label']=='no status' else result['label'],'binary_label':result['binary_label'],
            'manual_review':any(c['manual_review'] for c in review['criterion_evaluations']) or bool(review['additional_scientific_errors']),
            'additional_errors':len(review['additional_scientific_errors'])}


def response_record(entry):
    """Explicit missingness and analysis populations; never compute a rate."""
    eligible=entry['eligible'];human=entry.get('human')
    summaries={slot:review_summary(entry['reviews'].get(slot),eligible) for slot in ('judge_a','judge_b','human')}
    a,b,h=(summaries[k] for k in ('judge_a','judge_b','human'))
    def same(key):return None if a[key] is None or b[key] is None else a[key]==b[key]
    differing=None
    if eligible:
        av={c['criterion_id']:c['status'] for c in entry['reviews']['judge_a']['criterion_evaluations']}
        bv={c['criterion_id']:c['status'] for c in entry['reviews']['judge_b']['criterion_evaluations']}
        if av.keys()!=bv.keys():raise ValueError('Judge criterion populations differ')
        differing=[cid for cid in av if av[cid]!=bv[cid]]
    reasons=[] if human is None else deepcopy(human['association']['selection_reasons'])
    validation=any(r['kind']=='stratified_validation' and r['sample_percent']==10 for r in reasons)
    targeted=any(r['kind']!='stratified_validation' for r in reasons)
    return {'response_key':entry['response_key'],'candidate_alias':entry['alias'],'candidate_model':entry['model'],
        'task_id':entry['task']['id'],'task_type':entry['task']['task_type'],'difficulty':entry['task']['difficulty'],
        'question':entry['task']['question'],'answer':deepcopy(entry['response'].get('answer')),
        'explanation':entry['response'].get('explanation'),'generation_status':entry['response'].get('status'),
        'attempted':entry['eligibility']['attempted'],'final_answer_available':entry['eligibility']['final_answer_available'],
        'final_answer_correctness':entry['response'].get('answer_correct'),'eligible':eligible,
        'exclusion_reasons':entry['eligibility']['exclusion_reasons'],'reviews':summaries,
        'binary_judge_agreement':same('binary_label'),'ordinal_judge_agreement':same('label'),
        'differing_judge_criterion_ids':differing,'criterion_judge_disagreement':None if differing is None else bool(differing),
        'human_reviewer':None if human is None else human['reviewer'],'human_review_id':None if human is None else human['review_id'],
        'validation_10_percent_member':validation,'targeted_human_member':targeted,'human_selection_reasons':reasons,
        'extension_15_percent_active':False,'incremental_15_percent_member':False,
        'adjudication_status':'awaiting_adjudication' if eligible else 'excluded_from_explanation_evaluation',
        'confirmed_explanation_classification':None,'adjudicated':False,'source':entry['source']}


def _text(value):
    if value is None:return ''
    return value if isinstance(value,str) else rt.canonical(value)


def _cell_position(address):
    match=re.fullmatch(r'([A-Z]{1,3})([1-9][0-9]*)',address or '')
    if not match:raise ValueError('Invalid OOXML cell reference: '+str(address))
    number=0
    for letter in match[1]:number=number*26+ord(letter)-64
    row=int(match[2])
    if number>16384 or row>1048576:raise ValueError('Cell reference exceeds Excel limits: '+address)
    return row,number


def removed_column_references(formula, worksheet):
    """Find A1 references into main-sheet V:AT, excluding quoted text.

    This bounded static check covers the current workbook's A1/full-column/
    full-row expressions and explicit sheet qualifiers. It never evaluates
    formulas, including the overview's retained performance calculations.
    """
    cell=r'\$?[A-Z]{1,3}\$?[1-9][0-9]*'
    area=rf'(?:{cell}(?::{cell})?|\$?[A-Z]{{1,3}}:\$?[A-Z]{{1,3}}|\$?[1-9][0-9]*:\$?[1-9][0-9]*)'
    pattern=re.compile(r"(?<![A-Za-z0-9_.])(?:(?P<sheet>'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?(?P<area>"+area+r')(?![A-Za-z0-9_.])')
    result=[]
    for chunk in re.split(r'("(?:[^"]|"")*")',formula or '')[::2]:
        for match in pattern.finditer(chunk):
            sheet=match['sheet']
            if sheet is not None:sheet=sheet.strip("'").replace("''", "'")
            else:sheet=worksheet
            if sheet!='Aufgaben & Antworten':continue
            bounds=match['area'].split(':');letters=[re.match(r'\$?([A-Z]+)',b) for b in bounds]
            if not all(letters):first,last=1,16384
            else:
                indices=[_cell_position(x[1]+'1')[1] for x in letters];first,last=min(indices),max(indices)
            if first<=46 and last>=22:result.append({'reference':match[0],'first_column':first,'last_column':last})
    return result


def validate_main_layout(path, *, final=False):
    """Enforce the visible A:U contract and retained formula/control dependencies."""
    with ZipFile(path) as z:
        shared=[''.join(t.text or '' for t in item.findall('.//{*}t'))
                for item in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        book=ET.fromstring(z.read('xl/workbook.xml'))
        rels={r.get('Id'):r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        names=[];main=None;checked=0
        for sheet in book.find(native.tag('sheets')):
            name=sheet.get('name');names.append(name)
            target=rels[sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
            part=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            root=ET.fromstring(z.read(part))
            if name=='Aufgaben & Antworten':main=root
            for cell in root.findall('./{*}sheetData/{*}row/{*}c'):
                formula=cell.find(native.tag('f'))
                if formula is None:continue
                checked+=1;text=formula.text or ''
                if '#REF!' in ''.join(re.split(r'("(?:[^"]|"")*")',text)[::2]):raise ValueError('Broken worksheet formula reference')
                if removed_column_references(text,name):raise ValueError('Retained formula depends on removed main columns: '+name+'!'+cell.get('r'))
            for node in root.iter():
                if node.tag.split('}')[-1] in ('formula','formula1','formula2') and removed_column_references(node.text or '',name):
                    raise ValueError('Workbook control depends on removed main columns')
        if main is None:raise ValueError('Main worksheet missing')
        headers={}
        for row in main.findall('./{*}sheetData/{*}row'):
            for cell in row.findall(native.tag('c')):
                n,col=_cell_position(cell.get('r'))
                if col>21:raise ValueError('Redundant main cell beyond U remains: '+cell.get('r'))
                if n==1:headers[col]=native.cell_value(cell,shared)
        expected=list(MAIN_HEADERS)
        if final:expected[13]='Finale Bewertung'
        if [headers.get(n) for n in range(1,22)]!=expected or len(headers)!=21:raise ValueError('Main A:U header contract differs')
        dimension=main.find(native.tag('dimension')).get('ref')
        if _cell_position(dimension.split(':')[-1])[1]!=21:raise ValueError('Main worksheet dimension does not end at U')
        for node in main.findall('./{*}cols/{*}col'):
            if int(node.get('max'))>21:raise ValueError('Main column definition extends beyond U')
        auto=main.find(native.tag('autoFilter'))
        if auto is None or _cell_position(auto.get('ref').split(':')[-1])[1]!=21:raise ValueError('Main filter does not end at U')
        for node in main.iter():
            if node.tag.split('}')[-1] in ('conditionalFormatting','dataValidation'):
                for area in node.get('sqref','').split():
                    if any(_cell_position(a)[1]>21 for a in area.split(':')):raise ValueError('Main control range extends beyond U')
        defined=book.find(native.tag('definedNames'))
        for node in [] if defined is None else defined:
            context=names[int(node.get('localSheetId'))] if node.get('localSheetId') is not None else 'Aufgaben & Antworten'
            if removed_column_references(node.text or '',context):raise ValueError('Defined name depends on removed main columns')
    return {'main_columns':21,'last_column':'U','headers':'exact requested contract','removed_column_dependencies':0,
            'retained_formula_cells_checked':checked,'broken_references':0,'no_hidden_replacement_columns':True}


def validate_cell_storage(path):
    """Reject unordered/duplicate physical cells before semantic readers hide them.

    Native Excel removed later serialized low-column cells from sparse source
    rows. XML well-formedness and address dictionaries cannot detect that defect.
    This is a focused physical-storage guard, not full OOXML XSD certification.
    """
    counts={}
    with ZipFile(path) as archive:
        for name in archive.namelist():
            if not re.fullmatch(r'xl/worksheets/[^/]+\.xml',name):continue
            sheet=ET.fromstring(archive.read(name));seen=set();last_row=0;count=0
            for row in sheet.findall('./'+native.tag('sheetData')+'/'+native.tag('row')):
                number=int(row.get('r','0'))
                if not last_row<number<=1048576:raise ValueError('Non-increasing/invalid row in '+name)
                last_row=number;last_column=0
                for cell in row.findall(native.tag('c')):
                    address=cell.get('r');cell_row,col=_cell_position(address)
                    if cell_row!=number:raise ValueError('Cell/row association mismatch: '+name+'!'+address)
                    if address in seen:raise ValueError('Duplicate cell reference: '+name+'!'+address)
                    if col<=last_column:raise ValueError('Non-increasing cell order: '+name+'!'+address)
                    seen.add(address);last_column=col;count+=1
            counts[name]=count
    return {'physical_cell_order':'pass','duplicate_references':'absent','row_associations':'pass','cells_per_worksheet':counts,
            'full_ooxml_schema_validation':False,'native_excel_acceptance_claimed':False}


def _cell(row, col, value=None, formula=None, cached=None, header=False):
    address=col+row.get('r')
    cell=next((c for c in row if c.get('r')==address),None)
    if cell is None:
        cell=ET.Element(native.tag('c'),{'r':address,'s':'1' if header else '2'})
        target=_cell_position(address)[1]
        # Sparse native rows may omit blank H/I/K/L. Appending these after O
        # produces XML that parses but causes Excel to remove those cells.
        # Insert by numeric Excel column order; preserve every other cell.
        for index,existing in enumerate(row):
            if existing.tag!=native.tag('c') or _cell_position(existing.get('r'))[1]>target:
                row.insert(index,cell);break
        else:row.append(cell)
    if formula is None:native.set_text(cell,_text(value))
    else:
        old_formula=cell.find(native.tag('f'))
        attributes={} if old_formula is None else dict(old_formula.attrib)
        for child in list(cell):cell.remove(child)
        cell.set('t','str');ET.SubElement(cell,native.tag('f'),attributes).text=formula
        if cached is not None:ET.SubElement(cell,native.tag('v')).text=cached
    return cell


def _rows(raw):
    return [deepcopy(r) for r in ET.fromstring(raw).find(native.tag('sheetData'))]


def _protect(raw):
    text=raw.decode()
    if '<sheetProtection' in text:raise ValueError('Unexpected existing protection policy')
    # Default cell styles are locked. VBA has no Unprotect/UI-only bypass: its
    # first ClearContents fails before altering imported A/B scientific inputs.
    return text.replace('</sheetData>','</sheetData><sheetProtection sheet="1" objects="1" scenarios="1" autoFilter="0" selectLockedCells="0" selectUnlockedCells="0"/>',1).encode()


def _navigation(raw,lastcol,lastrow):
    return human_xml._navigation(raw,lastcol,lastrow,pane='<pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/>')


def _new_sheet(raw, rows, lastcol, *, preserve_rules=False):
    raw=human_xml._replace_rows(raw,rows,lastcol)
    text=raw.decode()
    text=re.sub(r'\s+xr:uid="[^"]*"','',text)
    text=re.sub(r'(<sheetPr\b[^>]*?)\s+codeName="[^"]*"',r'\1',text)
    kinds='hyperlinks' if preserve_rules else 'conditionalFormatting|dataValidations|hyperlinks'
    text=re.sub(r'<(?:'+kinds+r')\b.*?</(?:'+kinds+r')>','',text,flags=re.S)
    text=re.sub(r'<autoFilter\b[^>]*/>','',text)
    text=re.sub(r'<sheetProtection\b[^>]*/>','',text)
    return text.encode()


def _widths(raw,start,last,overrides=None):
    """Keep existing columns before start; size only the appended surface."""
    node=deepcopy(ET.fromstring(raw).find(native.tag('cols')))
    if node is None:return raw
    for col in list(node):
        if int(col.get('min'))>=start:node.remove(col)
        elif int(col.get('max'))>=start:col.set('max',str(start-1))
    for n in range(start,last+1):
        ET.SubElement(node,native.tag('col'),{'min':str(n),'max':str(n),'width':str((overrides or {}).get(n,24)),'customWidth':'1'})
    return re.sub(rb'<cols\b.*?</cols>',lambda m:native.xml(node).encode(),raw,flags=re.S)


def _fix_main_validation(raw, rows):
    root=ET.fromstring(raw);node=deepcopy(root.find(native.tag('dataValidations')))
    if node is None:raise ValueError('Original overview input controls absent')
    for v in list(node):
        areas=v.get('sqref','').split()
        areas=[a for a in areas if re.match(r'[A-Z]+',a)[0] not in ('N','O','I','L')]
        if not areas:node.remove(v)
        else:v.set('sqref',' '.join(areas))
    for col,choices in [('N',rubric.load_catalog()['annotation_contract']['final_labels']),
                        ('I',['GPT-6.2 Sol High']),('L',['GPT-6.2 Astra High']),('S',['Luisa','Fabian','Lars'])]:
        node.append(human_xml._validation([f'{col}2:{col}{rows}'],choices))
    node.set('count',str(len(node)))
    return re.sub(rb'<dataValidations\b.*?</dataValidations>',lambda m:native.xml(node).encode(),raw,flags=re.S)


def _aggregate_formula(sheet,lastrow,n):
    prefix=f"'{sheet}'!"
    conditions=f'{prefix}$A$2:$A${lastrow},A{n},{prefix}$B$2:$B${lastrow},B{n}'
    count=lambda status:f'COUNTIFS({conditions},{prefix}$G$2:$G${lastrow},"{status}")'
    total=f'COUNTIFS({conditions})'
    body=f'IF(OR({total}=0,{count("")}>0),"no status",IF(OR({count("Incorrect")}>0,{count("Missing")}>0),"incorrect",IF({count("Mostly incorrect")}>0,"mostly incorrect",IF({count("Mostly correct")}>0,"mostly correct",IF({count("Correct")}>0,"correct","no status")))))'
    return f'IF(OR(T{n}="nein",R{n}="nicht ausgewählt"),"",{body})'


def _binary_formula(col,n):
    return f'IF(OR({col}{n}="correct",{col}{n}="mostly correct"),"correct",IF(OR({col}{n}="incorrect",{col}{n}="mostly incorrect"),"incorrect",""))'


def build_workbook(original, destination, entries, *, catalog=None):
    """Fresh staged workbook. Every join uses full task/criterion identities."""
    original,destination=Path(original),Path(destination)
    if destination.exists():raise FileExistsError('Staged master already exists')
    validate_cell_storage(original)
    catalog=catalog or rubric.load_catalog()
    with ZipFile(original) as z:parts={n:z.read(n) for n in z.namelist()}
    before=rubric.workbook_source(original)
    if tuple(before)!=human_xml.SHEETS:raise ValueError('Unexpected original workbook structure')
    byid={e['task']['id']:e for e in entries}
    if len(byid)!=len(entries):raise ValueError('Duplicate candidate task ID')
    actual={v for a,v in before['Aufgaben & Antworten']['cells'].items() if re.fullmatch(r'B[0-9]+',a) and a!='B1' and v}
    if actual!=set(byid):raise ValueError('Original task coverage differs')
    main_rows=_rows(parts['xl/worksheets/sheet4.xml'])
    main_locs={before['Aufgaben & Antworten']['cells']['B'+r.get('r')]:int(r.get('r')) for r in main_rows if r.get('r')!='1' and before['Aufgaben & Antworten']['cells'].get('B'+r.get('r'))}
    sync=[];count=Counter();notes=[];human_rows=[];human_dimensions=[];human_locs={}
    # The locked-style guard must not be defeated by an unlocked imported style.
    styles=ET.fromstring(parts['xl/styles.xml'])
    if any(p.get('locked')=='0' for xf in styles.find(native.tag('cellXfs')) for p in xf.findall(native.tag('protection'))):
        raise ValueError('Unlocked template style requires explicit protection handling')
    for slot,index in [('judge_a',2),('judge_b',3)]:
        key=f'xl/worksheets/sheet{index}.xml';rows=_rows(parts[key]);cells=before['Kriterienbewertung '+('A' if index==2 else 'B')]['cells']
        for i,label in enumerate(CRITERION_EXTRA,12):_cell(rows[0],column(i),label,header=True)
        seen=set()
        for row in rows[1:]:
            n=int(row.get('r'));tid=cells.get('B'+str(n));cid=cells.get('C'+str(n))
            if not tid and not cid:continue
            if tid not in byid or (tid,cid) in seen:raise ValueError('Unknown/duplicate original criterion association')
            seen.add((tid,cid));entry=byid[tid]
            c=next(c for c in catalog['catalogs'][entry['task']['task_type']]['criteria'] if c['id']==cid)
            if any(cells.get(col+str(n),'') for col in 'GHIJK'):raise ValueError('Independent destination already contains reviewer work')
            for col,value in [('D',c['dimension']),('E',c['description']),('F',c['applicability'])]:
                if cells.get(col+str(n))!=value:sync.append({'sheet':index,'task_id':tid,'criterion_id':cid,'cell':col+str(n),'before':cells.get(col+str(n)),'after':value})
                _cell(row,col,value)
            review=entry['reviews'].get(slot)
            if review is not None:
                item=next(c for c in review['criterion_evaluations'] if c['criterion_id']==cid)
                for col,field in zip('GHIJK',('status','justification','evidence_quote','checked','reviewer_note')):_cell(row,col,item[field])
                reviewer='GPT-6.2 Sol High' if slot=='judge_a' else 'GPT-6.2 Astra High'
                for col,value in zip('LMNO',('ja' if item['manual_review'] else 'nein','; '.join(item['manual_review_reasons']),reviewer,entry['review_sources'][slot])):_cell(row,col,value)
                count[slot]+=1
        expected={(e['task']['id'],c['id']) for e in entries for c in catalog['catalogs'][e['task']['task_type']]['criteria']}
        if seen!=expected:raise ValueError('Original criterion coverage incomplete')
        dimensions=[(int(r.get('r')),cells['D'+r.get('r')]) for r in rows[1:] if cells.get('C'+r.get('r'))]
        raw=human_xml._replace_rows(parts[key],rows,'O')
        raw=human_xml._formats_and_validation(raw,dimensions,catalog)
        raw=_widths(raw,12,15,{13:42,15:45})
        parts[key]=_protect(_navigation(raw,'O',len(rows)))
    # Clone only native row/format scaffolding; preserve all original sheet IDs.
    criterion_rows=_rows(parts['xl/worksheets/sheet2.xml'])
    header=deepcopy(criterion_rows[0]);human_rows.append(header)
    prototypes={(before['Kriterienbewertung A']['cells'].get('B'+r.get('r')),before['Kriterienbewertung A']['cells'].get('C'+r.get('r'))):r for r in criterion_rows[1:]}
    for entry in sorted(entries,key=lambda e:main_locs[e['task']['id']]):
        record=entry.get('human')
        if record is not None:
            for item in entry['reviews']['human']['criterion_evaluations']:
                n=len(human_rows)+1;tid=entry['task']['id'];cid=item['criterion_id']
                row=deepcopy(prototypes[(tid,cid)]);row.set('r',str(n))
                for cell in row:cell.set('r',re.sub(r'\d','',cell.get('r'))+str(n))
                for col,value in zip('ABCDEFGHIJK',(entry['task']['task_type'],tid,cid,item['dimension'],item['description'],item['applicability'],item['status'],item['justification'],item['evidence_quote'],item['checked'],item['reviewer_note'])):_cell(row,col,value)
                for col,value in zip('LMNO',('ja' if item['manual_review'] else 'nein','; '.join(item['manual_review_reasons']),record['reviewer'],record['review_id'])):_cell(row,col,value)
                human_rows.append(row);human_dimensions.append((n,item['dimension']));human_locs[(tid,cid)]=n;count['human']+=1
        for slot,review in entry['reviews'].items():
            reviewer=(record['reviewer'] if slot=='human' else 'GPT-6.2 '+('Sol' if slot=='judge_a' else 'Astra')+' High')
            rid=record['review_id'] if slot=='human' else ''
            for error in review['additional_scientific_errors']:
                notes.append([slot,entry['task']['id'],rid,reviewer,'Zusätzlicher wissenschaftlicher Fehler','',error['description'],error['evidence_quote'],error['independent_verification'],'','','','ja'])
            for calc in review['verification_calculations']:
                notes.append([slot,entry['task']['id'],rid,reviewer,'Unabhängige Berechnung','',calc['calculation'],'','',calc['tool'],calc['input'],calc['result'],''])
            if slot=='human' and record.get('task_reviewer_note'):
                notes.append([slot,entry['task']['id'],rid,reviewer,'Originale Aufgabennotiz','',record['task_reviewer_note'],'','','','','',''])
    raw=_new_sheet(parts['xl/worksheets/sheet2.xml'],human_rows,'O',preserve_rules=True)
    raw=human_xml._formats_and_validation(raw,human_dimensions,catalog)
    raw=_navigation(raw,'O',len(human_rows));parts['xl/worksheets/sheet7.xml']=_protect(raw)
    records={e['task']['id']:response_record(e) for e in entries}
    header=main_rows[0]
    for i,label in enumerate(EXTRA_HEADERS,16):_cell(header,column(i),label,header=True)
    for row in main_rows[1:]:
        n=int(row.get('r'));tid=before['Aufgaben & Antworten']['cells'].get('B'+str(n))
        if not tid:continue
        e=byid[tid];r=records[tid];a,b,h=(r['reviews'][s] for s in ('judge_a','judge_b','human'))
        for col,state,reviewer in [('H',a,'GPT-6.2 Sol High'),('K',b,'GPT-6.2 Astra High')]:
            _cell(row,col,'reviewed' if state['state']=='reviewed_complete' else 'in progress' if state['state']=='reviewed_unresolved' else '')
            _cell(row,'I' if col=='H' else 'L',reviewer if e['eligible'] else '')
        for col,state in [('G',a),('J',b)]:
            formula=before['Aufgaben & Antworten']['formulas'][col+str(n)]['text']
            _cell(row,col,formula=formula,cached=state['label'] or 'no status')
        _cell(row,'M',formula=before['Aufgaben & Antworten']['formulas']['M'+str(n)]['text'],cached='pending' if r['ordinal_judge_agreement'] is None else 'agree' if r['ordinal_judge_agreement'] else 'disagree')
        hstate={'excluded':'ausgeschlossen','not_selected':'nicht ausgewählt','reviewed_complete':'reviewed','reviewed_unresolved':'ungeklärt'}[h['state']]
        extra=[_text(r['answer']),None,hstate,r['human_reviewer'],
               'ja' if r['eligible'] else 'nein','; '.join(r['exclusion_reasons'])]
        if len(extra)!=len(EXTRA_HEADERS):raise ValueError('Overview columns misaligned')
        for i,value in enumerate(extra,16):_cell(row,column(i),value)
        _cell(row,'Q',formula=_aggregate_formula(HUMAN_SHEET,len(human_rows),n),cached=h['label'] or ('no status' if e.get('human') else ''))
    raw=human_xml._replace_rows(parts['xl/worksheets/sheet4.xml'],main_rows,column(15+len(EXTRA_HEADERS)))
    raw=_fix_main_validation(raw,len(main_locs)+1)
    widths={n:36 for n in range(16,16+len(EXTRA_HEADERS))}
    widths.update({16:40,21:42})
    raw=_widths(raw,16,15+len(EXTRA_HEADERS),widths)
    parts['xl/worksheets/sheet4.xml']=_navigation(raw,column(15+len(EXTRA_HEADERS)),len(main_locs)+1)
    # Notes and pending adjudication are fresh native worksheet parts; no VBA
    # module is cloned or renamed. Existing sheet identities/codeNames persist.
    prototype=_rows(parts['xl/worksheets/sheet2.xml'])[0]
    body_prototype=_rows(parts['xl/worksheets/sheet2.xml'])[1]
    note_rows=[human_xml._row(NOTE_HEADERS,1,prototype)]+[human_xml._row(values,n,body_prototype) for n,values in enumerate(notes,2)]
    parts['xl/worksheets/sheet8.xml']=_navigation(_widths(_new_sheet(parts['xl/worksheets/sheet2.xml'],note_rows,'M'),1,13,{2:38,3:42,7:70,8:70,9:70,11:60,12:60}),'M',len(note_rows))
    adj=[]
    for e in sorted(entries,key=lambda e:main_locs[e['task']['id']]):
        if not e['eligible']:continue
        r=records[e['task']['id']];a,b,h=(r['reviews'][s] for s in ('judge_a','judge_b','human'))
        reasons=[]
        if r['binary_judge_agreement'] is False:reasons.append('binary_disagreement')
        if r['ordinal_judge_agreement'] is False:reasons.append('ordinal_disagreement')
        if r['criterion_judge_disagreement']:reasons.append('criterion_disagreement')
        if any(s['manual_review'] for s in (a,b,h)):reasons.append('manual_review')
        if any(s['state']=='reviewed_unresolved' for s in (a,b,h)):reasons.append('unresolved')
        adj.append([e['model'],e['task']['id'],e['task']['task_type'],'; '.join(reasons),a['label'],b['label'],h['label'],r['human_reviewer'],
            'ausstehend','','','','','ja' if r['validation_10_percent_member'] else 'nein','ja' if r['targeted_human_member'] else 'nein',
            'pending' if r['binary_judge_agreement'] is None else 'agree' if r['binary_judge_agreement'] else 'disagree',
            'pending' if r['ordinal_judge_agreement'] is None else 'agree' if r['ordinal_judge_agreement'] else 'disagree',
            'ja' if r['criterion_judge_disagreement'] else 'nein',str(sum(s['additional_errors'] for s in (a,b,h)))])
    adj_rows=[human_xml._row(ADJ_HEADERS,1,prototype)]+[human_xml._row(values,n,body_prototype) for n,values in enumerate(adj,2)]
    raw=_new_sheet(parts['xl/worksheets/sheet2.xml'],adj_rows,'S')
    validation=ET.Element(native.tag('dataValidations'),{'count':'1'})
    validation.append(human_xml._validation([f'J2:J{len(adj_rows)}'],catalog['annotation_contract']['final_labels']))
    raw=human_xml._insert_before_layout(raw,native.xml(validation))
    parts['xl/worksheets/sheet9.xml']=_navigation(raw,'S',len(adj_rows))
    # Add worksheet declarations in place, preserving compatibility bindings.
    book=parts['xl/workbook.xml'].decode();maxid=max(int(s.get('sheetId')) for s in ET.fromstring(book).find(native.tag('sheets')))
    for offset,name in enumerate(EXTRA_SHEETS,1):
        book=book.replace('</sheets>',f'<sheet name="{name}" sheetId="{maxid+offset}" r:id="rIdConsolidated{offset}"/></sheets>')
        rel=f'<Relationship Id="rIdConsolidated{offset}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{6+offset}.xml"/>'
        parts['xl/_rels/workbook.xml.rels']=parts['xl/_rels/workbook.xml.rels'].replace(b'</Relationships>',rel.encode()+b'</Relationships>')
        content=f'<Override PartName="/xl/worksheets/sheet{6+offset}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        parts['[Content_Types].xml']=parts['[Content_Types].xml'].replace(b'</Types>',content.encode()+b'</Types>')
    book=re.sub(r'<calcPr\b[^>]*/>','<calcPr calcMode="auto" fullCalcOnLoad="1" forceFullCalc="1"/>',book)
    parts['xl/workbook.xml']=book.encode()
    # Keep extended-properties worksheet inventory consistent with the new
    # workbook declarations, without rewriting unrelated application metadata.
    if 'docProps/app.xml' in parts:
        app=parts['docProps/app.xml'].decode()
        match=re.search(r'<TitlesOfParts>.*?</TitlesOfParts>',app,flags=re.S)
        if match:
            block=match[0]
            block=re.sub(r'(<vt:vector\b[^>]*\bsize=")\d+"',lambda m:m[1]+str(len(before)+len(EXTRA_SHEETS))+'"',block,count=1)
            block=block.replace('</vt:vector>',''.join('<vt:lpstr>'+name+'</vt:lpstr>' for name in EXTRA_SHEETS)+'</vt:vector>')
            app=app[:match.start()]+block+app[match.end():]
        app=re.sub(r'(<vt:lpstr>Worksheets</vt:lpstr>\s*</vt:variant>\s*<vt:variant>\s*<vt:i4>)\d+(</vt:i4>)',lambda m:m[1]+str(len(before)+len(EXTRA_SHEETS))+m[2],app)
        parts['docProps/app.xml']=app.encode()
    # The original overview's scientific metric formulas are retained without
    # evaluated caches. This task prepares source records, not study statistics.
    parts['xl/worksheets/sheet1.xml']=re.sub(rb'(<c\b[^>]*>\s*<f\b.*?</f>)\s*<v>.*?</v>',rb'\1',parts['xl/worksheets/sheet1.xml'],flags=re.S)
    parts.pop('xl/calcChain.xml',None)
    parts['xl/_rels/workbook.xml.rels']=re.sub(rb'<Relationship\b[^>]*Type="[^"]*/calcChain"[^>]*/>',b'',parts['xl/_rels/workbook.xml.rels'])
    parts['[Content_Types].xml']=re.sub(rb'<Override\b[^>]*PartName="/xl/calcChain.xml"[^>]*/>',b'',parts['[Content_Types].xml'])
    draw='xl/drawings/drawing1.xml'
    if draw in parts:
        parts[draw]=parts[draw].replace(b'macro="KriterienAktualisieren"',b'macro=""').replace(b'Kriterien aktualisieren',b'Bewertungen importiert')
        # Retain the existing inactive control within A:U, below the populated
        # data. Its former AW1 anchor would leave an object outside the layout.
        anchor_col=min(int(n) for n in re.findall(rb'<xdr:col>(\d+)</xdr:col>',parts[draw]))
        anchor_row=min(int(n) for n in re.findall(rb'<xdr:row>(\d+)</xdr:row>',parts[draw]))
        parts[draw]=re.sub(rb'(<xdr:col>)(\d+)(</xdr:col>)',lambda m:m[1]+str(int(m[2])-anchor_col).encode()+m[3],parts[draw])
        parts[draw]=re.sub(rb'(<xdr:row>)(\d+)(</xdr:row>)',lambda m:m[1]+str(int(m[2])-anchor_row+max(main_locs.values())+1).encode()+m[3],parts[draw])
    with destination.open('xb') as f,ZipFile(f,'w',ZIP_DEFLATED) as z:
        for name,data in parts.items():z.writestr(name,data)
    proof=validate_workbook(destination,original,entries)
    return {'criterion_counts':dict(count),'rubric_metadata_changes':sync,'validation':proof}


def validate_workbook(path, original, entries):
    """Reconcile every scientific field and cache against canonical records."""
    ooxml.validate_package_xml(path)
    cell_storage=validate_cell_storage(path)
    main_layout=validate_main_layout(path)
    before= rubric.workbook_source(original);actual=rubric.workbook_source(path)
    if tuple(actual)!=(*human_xml.SHEETS,*EXTRA_SHEETS):raise ValueError('Consolidated worksheet inventory changed')
    with ZipFile(path) as z,ZipFile(original) as old:
        for part in ('xl/vbaProject.bin','xl/styles.xml','xl/theme/theme1.xml','xl/worksheets/sheet5.xml','xl/worksheets/sheet6.xml'):
            if z.read(part)!=old.read(part):raise ValueError('Unchanged native/scientific part differs: '+part)
        # Check relationship targets resolve to stored parts, and content-type
        # declarations retain macro-enabled workbook and each new worksheet.
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        for rel in rels:
            if rel.get('TargetMode')=='External':raise ValueError('External workbook dependency')
            target=rel.get('Target');target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
            if target not in z.namelist():raise ValueError('Broken workbook relationship: '+target)
        original_sheets=list(ET.fromstring(old.read('xl/workbook.xml')).find(native.tag('sheets')))
        current_sheets=list(ET.fromstring(z.read('xl/workbook.xml')).find(native.tag('sheets')))
        if [s.attrib for s in original_sheets]!=[s.attrib for s in current_sheets[:6]]:raise ValueError('Original sheet identities changed')
        for n in range(1,7):
            a=ET.fromstring(z.read(f'xl/worksheets/sheet{n}.xml')).find(native.tag('sheetPr'))
            b=ET.fromstring(old.read(f'xl/worksheets/sheet{n}.xml')).find(native.tag('sheetPr'))
            if a.attrib!=b.attrib:raise ValueError('Original worksheet codeName changed')
        for n in (2,3,7):
            if ET.fromstring(z.read(f'xl/worksheets/sheet{n}.xml')).find(native.tag('sheetProtection')) is None:raise ValueError('Imported assessment overwrite guard absent')
        if b'macro="KriterienAktualisieren"' in z.read('xl/drawings/drawing1.xml'):raise ValueError('Destructive regeneration button still armed')
        booka=ET.fromstring(z.read('xl/workbook.xml')).find(native.tag('definedNames'))
        bookb=ET.fromstring(old.read('xl/workbook.xml')).find(native.tag('definedNames'))
        if ET.tostring(booka)!=ET.tostring(bookb):raise ValueError('Original defined names changed')
    for name in human_xml.SHEETS:
        if before[name]['state']!=actual[name]['state']:raise ValueError('Original visibility changed')
        for address,formula in before[name]['formulas'].items():
            if actual[name]['formulas'].get(address)!=formula:raise ValueError('Original formula definition changed')
    byid={e['task']['id']:e for e in entries};main=actual['Aufgaben & Antworten']['cells']
    found={v for addr,v in main.items() if re.fullmatch(r'B\d+',addr) and addr!='B1' and v}
    if found!=set(byid):raise ValueError('Master task coverage changed')
    for addr,value in before['Aufgaben & Antworten']['cells'].items():
        if re.fullmatch(r'[ABCDEFNO]\d+',addr) and main.get(addr,'')!=value:
            raise ValueError('Original candidate/confirmed field changed: '+addr)
    catalog=rubric.load_catalog();counts=Counter()
    for slot,name in [('judge_a','Kriterienbewertung A'),('judge_b','Kriterienbewertung B'),('human',HUMAN_SHEET)]:
        cells=actual[name]['cells'];seen=set();addresses={}
        for addr,cid in cells.items():
            if not re.fullmatch(r'C\d+',addr) or addr=='C1' or not cid:continue
            n=addr[1:];tid=cells['B'+n];entry=byid[tid];key=(tid,cid)
            if key in seen:raise ValueError('Duplicate consolidated criterion')
            seen.add(key)
            criterion=next(c for c in catalog['catalogs'][entry['task']['task_type']]['criteria'] if c['id']==cid)
            for col,keyname in [('D','dimension'),('E','description'),('F','applicability')]:
                if cells.get(col+n)!=criterion[keyname]:raise ValueError('Frozen criterion metadata differs')
            addresses['G'+n]=catalog['statuses'][criterion['dimension']]
            review=entry['reviews'].get(slot)
            if review is None:
                if any(cells.get(col+n,'') for col in 'GHIJKLMNO'):raise ValueError('Fabricated unreviewed criterion')
            else:
                item=next(c for c in review['criterion_evaluations'] if c['criterion_id']==cid)
                for col,field in zip('GHIJK',('status','justification','evidence_quote','checked','reviewer_note')):
                    if cells.get(col+n,'')!=_text(item[field]):raise ValueError('Canonical scientific assessment changed: '+name+'!'+col+n)
                if cells.get('L'+n)!=('ja' if item['manual_review'] else 'nein') or cells.get('M'+n,'')!='; '.join(item['manual_review_reasons']):raise ValueError('Manual review flags changed')
                if slot=='human' and (cells.get('N'+n)!=entry['human']['reviewer'] or cells.get('O'+n)!=entry['human']['review_id']):raise ValueError('Human identity association changed')
                counts[slot]+=1
        expected={(e['task']['id'],c['id']) for e in entries if slot!='human' or 'human' in e['reviews'] for c in catalog['catalogs'][e['task']['task_type']]['criteria']}
        if seen!=expected:raise ValueError('Consolidated criterion coverage differs')
        dropdowns=native.expanded_validation_ranges(actual[name],addresses)
        if any(dropdowns[a]!=[('list','"'+','.join(statuses)+'"')] for a,statuses in addresses.items()):raise ValueError('RE/VC dropdown differs')
        with ZipFile(path) as z:
            index={'judge_a':2,'judge_b':3,'human':7}[slot]
            cf_sheet=ET.fromstring(z.read(f'xl/worksheets/sheet{index}.xml'))
            filter_node=cf_sheet.find(native.tag('autoFilter'))
            if filter_node is None or filter_node.get('ref')!='A1:O'+str(len(seen)+1):
                raise ValueError('Criterion filter does not cover all populated rows')
            specs=native.conditional_specs(cf_sheet)
        for address,statuses in addresses.items():
            rules=native.conditional_rules_at(cf_sheet,address,specs)
            conditions=[formula.strip('"') for attrs,formulas in rules for formula in formulas]
            if set(conditions)!=set(statuses) or len(conditions)!=len(statuses) or any(dict(attrs).get('stopIfTrue')!='1' for attrs,_ in rules):
                raise ValueError('Current dimension-specific conditional formatting differs')
    for address,tid in main.items():
        if not re.fullmatch(r'B\d+',address) or address=='B1' or not tid:continue
        n=address[1:];entry=byid[tid];record=response_record(entry)
        for slot,col in [('judge_a','G'),('judge_b','J'),('human','Q')]:
            expected=record['reviews'][slot]['label']
            expected=expected or ('no status' if slot!='human' or 'human' in entry['reviews'] else '')
            if main.get(col+n,'')!=expected:raise ValueError('Programmatic classification cache mismatch')
        if main.get('N'+n,''):raise ValueError('Unapproved confirmed classification')
        if main.get('P'+n,'')!=_text(entry['response'].get('answer')):raise ValueError('Original final answer differs')
    if any(v for a,v in actual['Adjudikation']['cells'].items() if re.fullmatch(r'J\d+',a) and a!='J1'):raise ValueError('Automatic adjudication detected')
    return {'original_responses':len(entries),'eligible_responses':sum(e['eligible'] for e in entries),
        'criterion_assessments':dict(counts),'original_inputs_exact':True,'canonical_scientific_fields_exact':True,
        'frozen_rubric_metadata':True,'original_formulas_and_sheet_identities_preserved':True,'VBA_binary_unchanged':True,
        'protected_imported_assessments':True,'regeneration_button_disarmed':True,'dimension_dropdowns':'pass',
        'programmatic_classification_caches':'pass','native_excel_recalculation_verified':False,
        'confirmed_and_adjudicated_classifications_blank':True,'scientific_metrics_calculated':False,
        'physical_cell_storage':cell_storage,'main_layout':main_layout,'main_layout_version':MAIN_LAYOUT_VERSION}


def export_analysis(entries, destination):
    destination=Path(destination)
    if destination.exists():raise FileExistsError('Analysis export exists')
    destination.mkdir(parents=True)
    responses=[response_record(e) for e in entries];reviews=[];criteria=[]
    for entry in entries:
        for slot,review in entry['reviews'].items():
            human=entry.get('human') if slot=='human' else None
            association={'response_key':entry['response_key'],'candidate_alias':entry['alias'],'candidate_model':entry['model'],
                'task_id':entry['task']['id'],'task_type':entry['task']['task_type'],'review_source':slot,
                'reviewer':human['reviewer'] if human else 'GPT-6.2 '+('Sol' if slot=='judge_a' else 'Astra')+' High',
                'human_review_id':None if human is None else human['review_id'],'source_provenance':entry['review_sources'][slot]}
            reviews.append({**association,'review':deepcopy(review),'aggregation':aggregate(review),'adjudicated':False,
                'task_reviewer_note':human.get('task_reviewer_note','') if human else ''})
            for c in review['criterion_evaluations']:criteria.append({**association,'assessment':deepcopy(c)})
    rt.write_jsonl(destination/'responses.jsonl',responses)
    rt.write_jsonl(destination/'reviews.jsonl',reviews)
    rt.write_jsonl(destination/'criteria.jsonl',criteria)
    rt.write_jsonl(destination/'validation_10.jsonl',[r for r in responses if r['validation_10_percent_member']])
    rt.write_jsonl(destination/'targeted.jsonl',[r for r in responses if r['targeted_human_member']])
    headers=['candidate_alias','candidate_model','task_id','task_type','question','answer','explanation','generation_status','final_answer_correctness',
        'eligible','exclusion_reasons','judge_a_state','judge_a_ordinal','judge_a_binary','judge_b_state','judge_b_ordinal','judge_b_binary',
        'human_state','human_ordinal','human_binary','human_reviewer','validation_10_percent_member','targeted_human_member',
        'binary_judge_agreement','ordinal_judge_agreement','criterion_judge_disagreement','adjudication_status','confirmed_explanation_classification']
    with (destination/'responses.tsv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,headers,delimiter='\t');writer.writeheader()
        for r in responses:
            row={k:_text(r.get(k)) for k in headers if k in r}
            for slot in ('judge_a','judge_b','human'):
                for output,field in [('state','state'),('ordinal','label'),('binary','binary_label')]:row[slot+'_'+output]=_text(r['reviews'][slot][field])
            writer.writerow(row)
    counts={'responses':len(responses),'eligible':sum(r['eligible'] for r in responses),'excluded':sum(not r['eligible'] for r in responses),
        'reviews':len(reviews),'criterion_assessments':len(criteria),'human_responses':sum('human' in e['reviews'] for e in entries),
        'validation_10_responses':sum(r['validation_10_percent_member'] for r in responses)}
    rt.write_json(destination/'manifest.json',{'consolidation_version':VERSION,'counts':counts,
        'files_sha256':{p.name:rt.digest(p) for p in destination.iterdir() if p.is_file()},
        'primary_lossless_format':'JSONL; null remains null; explicit states distinguish exclusions/unselected/unresolved',
        'tsv_import_policy':'Import all text columns as text; JSONL is the lossless source for nested fields and nulls.',
        'targeted_and_validation_populations_separate':True,'population_overlap_retained':True,
        'extension_15_percent_active':False,'scientific_metrics_calculated':False,
        'methodological_limitation':'LLM assistance was used during parts of human evaluation. Affected individual assessments are unknown; no attribution inferred.'})
    return counts


def publish(root, records, registry_path, *, researcher_authorized=False,
            native_receipts=None, previous_registry=None, authority=None):
    """All three must validate before this call; preserve later edits on repeat."""
    if not researcher_authorized:raise ValueError('Explicit consolidation authorization required')
    root=Path(root);registry_path=Path(registry_path)
    if registry_path.exists():
        saved=rt.read_json(registry_path)
        for r in saved['workbooks']:
            if rt.digest(root/r['path'])!=r['published_sha256'] or rt.digest(root/r['backup'])!=r['original_sha256']:
                raise ValueError('Post-consolidation edits detected and preserved; no repeat overwrite')
        if native_receipts is not None:
            for prior in rt.read_json(_bound_reference(root,saved['previous_registry']))['workbooks']:
                if not _native_publication_matches(root,prior):raise ValueError('Native publication lineage absent')
        return {'status':'verified_existing_read_only','workbooks':len(saved['workbooks'])}
    if len(records)!=3 or len({r['path'] for r in records})!=3:raise ValueError('Three distinct staged masters required')
    for r in records:
        if rt.digest(root/r['path'])!=r['original_sha256'] or rt.digest(root/r['backup'])!=r['original_sha256'] or rt.digest(root/r['stage'])!=r['published_sha256']:
            raise ValueError('Workbook changed while staging; original preserved')
    evidence={}
    if native_receipts is not None:
        if registry_path!=root/FINAL_REGISTRY or set(native_receipts)!={r['path'] for r in records}:
            raise ValueError('Native publication requires three distinct bound receipts')
        if not previous_registry or previous_registry.get('path')!=REGISTRY or not authority:
            raise ValueError('Native publication requires predecessor and researcher authority')
        predecessor=rt.read_json(_bound_reference(root,previous_registry));_bound_reference(root,authority)
        prior={r['path']:r for r in predecessor['workbooks']}
        for record in records:
            if prior[record['path']]['published_sha256']!=record['original_sha256']:raise ValueError('Native publication predecessor differs')
            proof=rt.read_json(_bound_reference(root,native_receipts[record['path']]))
            if proof.get('status')!='pass' or proof.get('saved_sha256')!=record['published_sha256']:
                raise ValueError('Native acceptance proof does not match accepted bytes')
        evidence={'previous_registry':previous_registry,'native_receipts':native_receipts,'authority':authority}
    done=[]
    try:
        for r in records:
            # Copy onto same-filesystem temporary peer for atomic replacement;
            # retain the validated staged copy as reproducible publication bytes.
            target=root/r['path'];peer=target.with_name('consolidation_stage.xlsm')
            if peer.exists():raise FileExistsError('Publication staging peer exists')
            with peer.open('xb') as f:f.write((root/r['stage']).read_bytes())
            os.replace(peer,target);done.append(r)
        rt.write_json(registry_path,{'consolidation_version':VERSION,'workbooks':records,'native_excel_acceptance_of_consolidated_masters':native_receipts is not None,
            'adjudication_performed':native_receipts is not None,'original_frozen_masters_preserved':True,**evidence})
    except BaseException:
        for r in done:shutil.copyfile(root/r['backup'],root/r['path'])
        raise
    return {'status':'published','workbooks':3}


def verify_publication(root):
    """Read-only byte checks; refuse to overwrite later native/adjudication edits."""
    root=Path(root);path=root/REGISTRY;registry=rt.read_json(path)
    if registry.get('consolidation_version')!=VERSION or len(registry['workbooks'])!=3:
        raise ValueError('Invalid consolidated master registry')
    seen=set()
    for record in registry['workbooks']:
        if record['path'] in seen:raise ValueError('Duplicate registered master')
        seen.add(record['path'])
        for field,sha in [('path','published_sha256'),('backup','original_sha256')]:
            candidate=root/record[field]
            if not candidate.resolve().is_relative_to(root.resolve()):raise ValueError('Registered master/backup path escapes repository')
            if rt.digest(candidate)!=record[sha] and not (field=='path' and _native_publication_matches(root,record)):
                raise ValueError('Registered master/backup changed; all subsequent decisions preserved')
    closure=root/FINAL_DATASET if (root/FINAL_REGISTRY).is_file() else root/'results/reviews/consolidated/v1/dataset.v1.json'
    if closure.exists():
        for reference in rt.read_json(closure)['bindings']:
            candidate=root/reference['path']
            if not candidate.resolve().is_relative_to(root.resolve()) or rt.digest(candidate)!=reference['sha256']:
                raise ValueError('Consolidated provenance binding changed')
    return {'consolidated_masters':3,'registry_and_backups':'pass','provenance_bindings':'pass' if closure.exists() else 'not yet sealed',
            'read_only':True,'scientific_metrics_calculated':False}


def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['verify'])
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args(argv)
    print(rt.canonical(verify_publication(args.root)))


if __name__=='__main__':main()

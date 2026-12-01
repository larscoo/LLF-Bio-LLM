"""Non-destructive judge transport, persistence preflight and master-copy metadata.

Uses the frozen judge validators without changing their requirements. No model,
scientific rating, execution confirmation, normalization of originals or master
overwrite. Only an exact, hash-proven EOL reconstruction is available explicitly.
"""
import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from . import judge_review_runtime as runtime
from . import judge_import as importer
from . import review_workbooks as native

SUMMARY = ('expected_tasks', 'structurally_valid_reviews', 'complete_reviews', 'incomplete_reviews',
           'invalid_reviews', 'missing_task_ids', 'duplicate_task_ids', 'manual_review_flags', 'additional_scientific_errors')


def inventory(root):
    root = Path(root)
    if any(p.is_symlink() for p in root.rglob('*')): raise ValueError('Symlinks are not accepted in a returned package')
    return {str(p.relative_to(root)): runtime.digest(p) for p in sorted(root.rglob('*')) if p.is_file()}


def archive_original(source, output):
    source, output = Path(source), Path(output)
    before = inventory(source)
    if output.exists() or output.resolve().is_relative_to(source.resolve()): raise ValueError('Select a fresh archive outside the returned package')
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, 'x', ZIP_DEFLATED) as z:
        for relative in before: z.write(source / relative, relative)
    with ZipFile(output) as z:
        if set(z.namelist()) != set(before) or any(hashlib.sha256(z.read(n)).hexdigest() != h for n,h in before.items()): raise ValueError('Original archive verification failed')
    if inventory(source) != before: raise ValueError('Source changed during archival')
    return {'archive_sha256': runtime.digest(output), 'files_sha256': before}


def operational_output(relative):
    p = Path(relative)
    return (p.parts[0] in ('accepted', 'raw', 'revisions') or
            len(p.parts) == 1 and (p.name in ('completion.json', 'errata.json') or
            re.fullmatch(r'(submission_\d+\.jsonl|check_[A-Za-z0-9_]+\.json|batch_[0-9a-f]{64}\.json)', p.name) is not None))


def project_return(issued, outputs, destination, *, expected_manifest_sha256=None):
    """Explicit projection; excluded transport copies must be separately archived."""
    issued, outputs, destination = Path(issued), Path(outputs), Path(destination)
    if destination.exists(): raise FileExistsError('Returned view destination exists')
    manifest = runtime.read_json(issued / 'package_manifest.json')
    if expected_manifest_sha256 and runtime.digest(issued / 'package_manifest.json') != expected_manifest_sha256: raise ValueError('Issued manifest does not match trusted assignment')
    if runtime.value_hash(manifest['files_sha256']) != manifest['package_content_sha256']: raise ValueError('Invalid frozen inventory')
    for relative, sha in manifest['files_sha256'].items():
        p = issued / relative
        if not p.resolve().is_relative_to(issued.resolve()) or p.is_symlink() or runtime.digest(p) != sha: raise ValueError('Frozen package content differs')
    original_outputs = inventory(outputs)
    destination.mkdir(parents=True)
    for relative in ('package_manifest.json', *manifest['files_sha256']):
        target = destination / relative; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(issued / relative, target)
    (destination / 'review_outputs').mkdir()
    excluded = {}
    for relative, sha in original_outputs.items():
        if operational_output(relative):
            target = destination / 'review_outputs' / relative; target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(outputs / relative, target)
            if runtime.digest(target) != sha: raise ValueError('Returned output copy changed')
        else: excluded[relative] = sha
    runtime.package_data(destination)
    return {'package_id': manifest['package_id'], 'frozen_content_files': len(manifest['files_sha256']),
            'excluded_transport_artifacts_sha256': excluded, 'scientific_assessments_rewritten': False}


def restore_hash_named_bytes(content, expected_sha256):
    """Recover EOL bytes only if a preexisting SHA256 names the exact result."""
    if hashlib.sha256(content).hexdigest() == expected_sha256: return content
    reconstructed = content.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    if hashlib.sha256(reconstructed).hexdigest() != expected_sha256: raise ValueError('No exact hash-proven CRLF reconstruction')
    if reconstructed.replace(b'\r\n', b'\n') != content.replace(b'\r\n', b'\n'): raise ValueError('Change exceeds physical line endings')
    # Unescaped newlines inside JSON strings are invalid. Parsing every JSONL
    # record independently ensures no scientific string change is hidden here.
    a = [runtime.strict_json(s) for s in content.decode('utf-8').splitlines() if s.strip()]
    b = [runtime.strict_json(s) for s in reconstructed.decode('utf-8').splitlines() if s.strip()]
    if a != b: raise ValueError('Scientific records differ after reconstruction')
    return reconstructed


def preflight(package, *, experiment=None, package_id=None):
    package = Path(package)
    if experiment is not None:
        if not package_id: raise ValueError('Private package ID is required')
        _, pm, candidates, refs, catalog = importer.trusted_package(experiment, package_id, package)
    else: pm, candidates, refs, catalog = runtime.package_data(package)
    out = package / 'review_outputs'
    entries, report = runtime.inspect_reviews(runtime.accepted_paths(package), candidates, refs, catalog)
    current = {e['task_id']: e['validation']['review'] for e in entries if 'validation' in e}
    issues = []; batches = []; order = []; seen = set()
    revisions = {}
    for p in (out / 'revisions').glob('*.json'):
        if p.stem != runtime.digest(p): issues.append('Revision archive hash mismatch: '+p.name)
        old = runtime.read_json(p)
        if runtime.validate_review(old, candidates[old['task_id']], refs[old['task_id']], catalog)['complete']: issues.append('Completed review appears in revision history')
        revisions.setdefault(old['task_id'], []).append(old)
    raw_entries, raw_report = runtime.inspect_reviews(sorted((out / 'raw').glob('*.txt')), candidates, refs, catalog)
    for p in (out / 'raw').glob('*.txt'):
        if p.stem != runtime.digest(p): issues.append('Raw archive filename/content hash mismatch: '+p.name)
    for p in runtime.accepted_paths(package):
        if p.stem != runtime.value_hash(runtime.read_json(p)['task_id']): issues.append('Accepted task filename mismatch')
    for number, path in enumerate(sorted(out.glob('submission_[0-9][0-9][0-9].jsonl')), 1):
        records = runtime.jsonl(path); ids = [r['task_id'] for r in records]
        _, batch = runtime.inspect_reviews([path], candidates, refs, catalog)
        raw = out / 'raw' / (runtime.digest(path)+'.txt'); receipt = out / ('batch_'+runtime.digest(path)+'.json')
        if not raw.is_file() or raw.read_bytes() != path.read_bytes(): issues.append('Submission/raw bytes differ: '+path.name)
        if not receipt.is_file(): issues.append('Persistence receipt missing: '+path.name)
        else:
            r = runtime.read_json(receipt)
            if r.get('persisted_task_ids') != ids or r.get('existing_record_conflicts') or any(r.get(k) != batch[k] for k in SUMMARY): issues.append('Persistence receipt inconsistent: '+path.name)
        check = out / f'check_{number:03}.json'
        if not check.is_file() or any(runtime.read_json(check).get(k) != batch[k] for k in SUMMARY): issues.append('Batch check missing/inconsistent: '+path.name)
        for record in records:
            ident = record['task_id']
            if record != current.get(ident) and record not in revisions.get(ident, []): issues.append('Submission is neither accepted nor preserved incomplete revision: '+ident)
            if ident not in seen: order.append(ident); seen.add(ident)
        if not 0 < len(records) <= pm['batch_size']: issues.append('Unexpected batch size')
        batches.append({'submission': path.name, 'tasks': len(ids), 'sha256': runtime.digest(path)})
    if order != pm['task_order']: issues.append('Initial submission coverage/order differs from issued order')
    supplied = runtime.read_json(out / 'completion.json') if (out/'completion.json').exists() else {}
    expected_report = {**report, 'retained_raw_invalid_reviews': raw_report['invalid_reviews'], 'retained_raw_duplicate_task_ids': raw_report['duplicate_task_ids']}
    if any(supplied.get(k) != v for k,v in expected_report.items() if k != 'errors'): issues.append('Completion report inconsistent')
    if report['missing_task_ids'] or report['duplicate_task_ids'] or report['invalid_reviews']: issues.append('Current accepted review coverage/structure incomplete')
    if (out/'.ingest-lock').exists(): issues.append('Writer lock is still present')
    return {'package_id': pm['package_id'], 'frozen_package_verified': True, 'privately_authenticated': experiment is not None,
            **expected_report, 'criterion_assessments': sum(len(e['validation']['review']['criterion_evaluations']) for e in entries if 'validation' in e),
            'batches': batches, 'canonical_task_order_verified': order == pm['task_order'], 'provenance_issues': issues,
            'ready_for_technical_import': not issues, 'actual_execution_configuration_verified': False, 'scientific_truth_validated': False}


def prepare_return(source, output, *, expected_manifest_sha256=None):
    """Archive everything, then project a clean copy without changing any bytes."""
    source, output = Path(source), Path(output)
    if output.exists() or output.resolve().is_relative_to(source.resolve()): raise FileExistsError('Choose a fresh external return directory')
    output.mkdir(parents=True)
    archive = archive_original(source, output/'original.zip')
    projection = project_return(source, source/'review_outputs', output/'package', expected_manifest_sha256=expected_manifest_sha256)
    check = preflight(output/'package')
    runtime.write_json(output/'handoff.json', {'original_preservation': archive, 'projection': projection, 'preflight': check,
        'copy_only_package_to_researcher': True, 'execution_metadata_separate': True})
    return check


def reconcile_master_copy(source, output, catalog):
    """Only E/F criterion metadata in a fresh copy; preserve all assessments."""
    source, output = Path(source), Path(output)
    if output.exists(): raise FileExistsError('Master copy destination exists')
    criteria = {c['id']: c for v in catalog['catalogs'].values() for c in v['criteria']}
    before = rubric.workbook_source(source); changes = []
    with ZipFile(source) as z: parts = {i.filename: (i, z.read(i.filename)) for i in z.infolist()}
    with ZipFile(source) as z:
        shared = [''.join(t.text or '' for t in e.findall('.//{*}t')) for e in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
        wb = ET.fromstring(z.read('xl/workbook.xml')); rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        for s in wb.find('{*}sheets'):
            name = s.get('name')
            if name not in ('Kriterienbewertung A', 'Kriterienbewertung B', '_Kriterien_Vorlage'): continue
            target = rels[s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
            part = target.lstrip('/') if target.startswith('/') else 'xl/'+target
            root = ET.fromstring(parts[part][1]); rows = list(root.find(native.tag('sheetData')))
            for row in rows[1:]:
                cells = {re.sub(r'\d', '', c.get('r')): c for c in row}
                ident = native.cell_value(cells['C'], shared) if 'C' in cells else ''
                if ident not in criteria: continue
                for col, key in (('E', 'description'), ('F', 'applicability')):
                    old = native.cell_value(cells[col], shared); new = criteria[ident][key]
                    if old != new:
                        if any(native.cell_value(cells[c], shared) for c in ('G','H','I','J','K') if c in cells): raise ValueError('Existing assessment under outdated metadata requires manual reconciliation')
                        changes.append({'sheet': name, 'cell': cells[col].get('r'), 'criterion_id': ident, 'field': key, 'before': old, 'after': new})
                        native.set_text(cells[col], new)
            text = native.replace_data(parts[part][1], rows)
            text = re.sub(r'<sheetData>.*?</sheetData>', lambda m: m[0].replace('\r', '&#13;'), text, flags=re.S)
            parts[part] = (parts[part][0], text.encode())
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('xb') as f, ZipFile(f, 'w') as target:
        for info, content in parts.values(): target.writestr(info, content)
    actual = rubric.workbook_source(output)
    changed_cells = {(c['sheet'], c['cell']) for c in changes}
    for name, original in before.items():
        if original['formulas'] != actual[name]['formulas'] or original['state'] != actual[name]['state'] or original['validations'] != actual[name]['validations'] or original['conditional_formats'] != actual[name]['conditional_formats']: raise ValueError('Master functionality changed')
        for addr in set(original['cells']) | set(actual[name]['cells']):
            if (name, addr) not in changed_cells and original['cells'].get(addr) != actual[name]['cells'].get(addr): raise ValueError('Unapproved master cell changed')
    with ZipFile(source) as a, ZipFile(output) as b:
        for name in a.namelist():
            if name not in ('xl/worksheets/sheet2.xml','xl/worksheets/sheet3.xml','xl/worksheets/sheet6.xml') and a.read(name) != b.read(name): raise ValueError('Unrelated native workbook part changed')
    return {'original_master': str(source), 'original_sha256': runtime.digest(source), 'copy': str(output), 'copy_sha256': runtime.digest(output),
            'metadata_changes': changes, 'judge_ratings_transferred': False, 'original_master_unchanged': True,
            'formula_validation_CF_VBA_other_fields_preserved': True, 'native_excel_verified': False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('command', choices=('preflight','prepare')); p.add_argument('--package', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--experiment', type=Path); p.add_argument('--package-id'); p.add_argument('--expected-manifest-sha256')
    a = p.parse_args(argv)
    if a.command == 'preflight':
        result = preflight(a.package, experiment=a.experiment, package_id=a.package_id); a.output.parent.mkdir(parents=True, exist_ok=True); runtime.write_json(a.output, result)
    else: result = prepare_return(a.package, a.output, expected_manifest_sha256=a.expected_manifest_sha256)
    print(runtime.canonical({k: result[k] for k in ('package_id','structurally_valid_reviews','complete_reviews','incomplete_reviews','ready_for_technical_import','provenance_issues')}))
    return 0 if result['ready_for_technical_import'] else 2


if __name__ == '__main__': raise SystemExit(main())

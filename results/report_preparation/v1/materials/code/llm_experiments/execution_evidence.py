"""Read-only validation of supplementary execution-evidence indexes.

Indexes preserve original imports/receipts and describe evidence rather than
overriding execution settings. This module grants no generation or acceptance
permission. Future revisions must hash-bind their unchanged predecessor.
"""
import argparse
from pathlib import Path
import re

from . import judge_review_runtime as rt

VERSION = '1.0'
EXPECTED = {f'judge_{slot}_candidate_{n:02}' for slot in ('a', 'b') for n in (1, 2, 3)}


def _file(root, reference):
    if not isinstance(reference, dict) or set(reference) != {'path', 'sha256'}:
        raise ValueError('Expected exact path/SHA256 binding')
    name = reference['path']
    if not isinstance(name, str) or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('Evidence path must be repository-relative')
    path = root / name
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError('Evidence file is unavailable or outside repository')
    if not isinstance(reference['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', reference['sha256']) or rt.digest(path) != reference['sha256']:
        raise ValueError('Evidence checksum mismatch')
    return path


def _bindings(root, value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            _file(root, value)
        else:
            for item in value.values():
                _bindings(root, item)
    elif isinstance(value, list):
        for item in value:
            _bindings(root, item)


def verify(root, path):
    """Verify bindings and non-promotion semantics; return technical counts only.

    Cryptographic integrity authenticates bytes against this index. It does not
    independently authenticate researcher statements, image authenticity or the
    displayed settings during an entire execution.
    """
    root = Path(root).resolve()
    path = Path(path).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Index must be within repository')
    index = rt.read_json(path)
    if index.get('schema_version') != VERSION or type(index.get('revision')) is not int or index['revision'] < 1:
        raise ValueError('Unsupported supplemental evidence index version')
    if index.get('final_experimental_acceptance') is not False or index.get('generation_authorized') is not False:
        raise ValueError('Evidence indexes cannot grant acceptance or generation')
    _bindings(root, index)
    previous = index.get('previous_version')
    if index['revision'] == 1:
        if previous is not None:
            raise ValueError('First revision cannot name a predecessor')
    else:
        if previous is None:
            raise ValueError('Later revision requires hash-bound predecessor')
        predecessor = _file(root, previous)
        old = rt.read_json(predecessor)
        if old.get('revision') != index['revision'] - 1:
            raise ValueError('Evidence revisions must be consecutive')
        verify(root, predecessor)
    config = rt.read_json(_file(root, index['approved_assignment']))
    sessions = index['sessions']
    if len(sessions) != 6 or {s['package_id'] for s in sessions} != EXPECTED:
        raise ValueError('Exactly six unique assigned sessions required')
    screenshots = 0
    for session in sessions:
        pid = session['package_id']
        slot = session['judge_slot']
        if slot not in ('judge_a', 'judge_b') or not pid.startswith(slot+'_'):
            raise ValueError('Judge slot/package mismatch')
        source = rt.read_json(_file(root, session['original_import_manifest']))
        receipt = rt.read_json(_file(root, session['original_import_receipt']))
        issued = rt.read_json(_file(root, session['issued_package_manifest']))
        metadata = rt.read_json(_file(root, session['private_execution_metadata']))
        if any(d.get('package_id') != pid for d in (source, receipt, issued, metadata)):
            raise ValueError('Evidence belongs to a different assigned session')
        if receipt['import_manifest_sha256'] != session['original_import_manifest']['sha256'] or source['package_manifest_sha256'] != session['issued_package_manifest']['sha256'] or receipt['assessment_snapshot_sha256'] != session['assessment_snapshot_sha256']:
            raise ValueError('Supplement/import/receipt/frozen assignment mismatch')
        if session['intended_configuration'] != config[slot]:
            raise ValueError('Intended assignment differs from approved configuration')
        reported = metadata.get('researcher_reported_actual_execution') or {}
        # Separate statements remain nullable. A supplied screenshot alone is
        # never promoted to a full-run researcher or independent confirmation.
        confirmation = session.get('researcher_full_run_confirmation')
        if confirmation is not None:
            statement = rt.read_json(_file(root, confirmation))
            if statement.get('package_id') != pid or statement.get('assertion_scope') != 'researcher_reported_full_execution':
                raise ValueError('Explicit session-bound researcher statement required')
        if session.get('independently_verified_full_execution') is not False:
            raise ValueError('No independent full-execution proof is supported by this contract')
        amendment = session.get('screenshot_amendment')
        if amendment is None:
            if metadata.get('post_completion_ui_observation') or session['evidence_status'] != 'pending':
                raise ValueError('Missing screenshot provenance or incorrect pending status')
            continue
        evidence = rt.read_json(_file(root, amendment))
        observation = evidence['observations']
        if evidence['package_id'] != pid or observation.get('visible_project') != 'Candidate '+pid[-2:]+' Judge '+slot[-1].upper():
            raise ValueError('Screenshot candidate attribution differs')
        if observation != metadata.get('post_completion_ui_observation'):
            raise ValueError('Screenshot observation differs from private metadata')
        if evidence['bindings']['existing_import_manifest'] != session['original_import_manifest'] or evidence['bindings']['existing_import_receipt'] != session['original_import_receipt']:
            raise ValueError('Screenshot binds another import')
        # Amendments include additional byte-size/source labels alongside these
        # two checksum keys; verify the exact file reference explicitly.
        _file(root, {k: evidence['screenshot'][k] for k in ('path', 'sha256')})
        _bindings(root, evidence.get('bindings', {}))
        if session['evidence_status'] != 'researcher_provided_post_completion_screenshot' or observation['evidence_class'] != session['evidence_status']:
            raise ValueError('Unsupported screenshot evidence classification')
        if observation.get('full_run_model_configuration_independently_verified') is not False or observation.get('full_run_reasoning_configuration_independently_verified') is not False:
            raise ValueError('Screenshot cannot independently verify full execution')
        if reported.get('model') != observation['visible_model'] or reported.get('reasoning_effort') != observation['visible_reasoning_effort']:
            raise ValueError('Reported and observed selector metadata conflict')
        screenshots += 1
    return {'schema_version': VERSION, 'revision': index['revision'], 'sessions': 6,
            'screenshot_sessions': screenshots, 'integrity': 'pass',
            'full_run_configuration_independently_verified': False,
            'generation_authorized': False, 'final_experimental_acceptance': False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--index', type=Path, required=True)
    args = parser.parse_args(argv)
    print(rt.canonical(verify(args.root, args.index)))


if __name__ == '__main__':
    main()

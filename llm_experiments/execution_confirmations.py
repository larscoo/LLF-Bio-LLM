"""Versioned supplementary configuration consumer; never rewrites an import.

Retains execution_evidence v1 and its hash-bound history. Provided execution
records and explicit researcher statements can establish reported settings, not
independent full-run proof, model build versions, or generation permission.
"""
from copy import deepcopy
from pathlib import Path
import tomllib

from . import execution_evidence as legacy
from . import judge_review_runtime as rt

MODEL_IDS = {'gpt-6.2-sol': 'GPT-6.2 Sol', 'gpt-6.2-astra': 'GPT-6.2 Astra'}


def _model(value):
    for ident, display in MODEL_IDS.items():
        if isinstance(value, str) and value.casefold() in (ident, display.casefold()):
            return display
    raise ValueError('Unknown or unsupported recorded judge model')


def recorded_configuration(path, package_id, expected_tasks):
    """Extract only explicit fields from the three supported TOML record shapes."""
    with Path(path).open('rb') as f:
        data = tomllib.load(f)
    run = data.get('review_run', {})
    isolation = data.get('session_isolation', {})
    alias = data.get('blinding', {}).get('candidate_alias')
    if not package_id.startswith('judge_a_candidate_'):
        raise ValueError('Supported TOML records belong to Judge A')
    if run.get('package_id', package_id) != package_id or alias != package_id.removeprefix('judge_a_'):
        raise ValueError('Recorded candidate/package attribution differs')
    count = run.get('tasks_reviewed', isolation.get('tasks_reviewed', isolation.get('task_count')))
    if count != expected_tasks:
        raise ValueError('Recorded task coverage differs from frozen assignment')
    raw_model = run.get('model', data.get('model'))
    if isinstance(raw_model, dict):
        raw_model = raw_model.get('id')
    raw_effort = run.get('model_reasoning_effort', data.get('reasoning_effort'))
    effort_source = None
    if isinstance(raw_effort, dict):
        effort_source = raw_effort.get('source')
        raw_effort = raw_effort.get('level')
    if not isinstance(raw_effort, str) or raw_effort.casefold() != 'high':
        raise ValueError('Recorded reasoning effort is not High')
    return {'model': _model(raw_model), 'reasoning_configuration': 'High',
            'raw_model': raw_model, 'raw_reasoning_effort': raw_effort,
            'settings_source_claim': run.get('model_settings_source', effort_source),
            'reported_chat_id': isolation.get('chat_id'),
            'reported_turn_id': isolation.get('review_turn_id'),
            'reported_execution_environment': isolation.get('surface'),
            'reported_isolation_fields': isolation,
            'model_version': None, 'started_at': None, 'completed_at': None,
            'settings_unchanged_throughout_run': None,
            'independently_verified_full_execution': False}


def _bound(root, envelope, session):
    legacy._bindings(root, envelope)
    expected = {'original_import_manifest': session['original_import_manifest'],
                'original_import_receipt': session['original_import_receipt'],
                'issued_package_manifest': session['issued_package_manifest']}
    if envelope.get('package_id') != session['package_id'] or envelope.get('bindings') != expected:
        raise ValueError('Supplementary configuration belongs to another import/session')
    if envelope.get('assessment_snapshot_sha256') != session['assessment_snapshot_sha256']:
        raise ValueError('Supplementary assessment snapshot differs')


def resolve(root, index_path, imported_manifests=None):
    """Authenticate all six supplementary assertions and return scoped metadata.

    Pending sessions stay pending. A TOML summary is a provided record, not an
    independently authenticated session log or a researcher full-run statement.
    Optional imported_manifests binds the exact six directories being consumed.
    """
    root = Path(root).resolve()
    legacy.verify(root, index_path)
    index = rt.read_json(index_path)
    config = rt.read_json(legacy._file(root, index['approved_assignment']))
    if imported_manifests is not None and set(imported_manifests) != legacy.EXPECTED:
        raise ValueError('Six exact imported assignments are required')
    resolved = {}
    pending = []
    summaries = []
    for session in index['sessions']:
        pid = session['package_id']
        if imported_manifests is not None:
            actual = Path(imported_manifests[pid]).resolve()
            if actual != legacy._file(root, session['original_import_manifest']).resolve():
                raise ValueError('Supplement references another consumed import')
        assignment = config[session['judge_slot']]
        original = rt.read_json(legacy._file(root, session['original_import_manifest']))['execution_metadata']
        settings = None
        evidence_class = 'pending'
        ref = session.get('recorded_session_configuration')
        if ref is not None:
            envelope = rt.read_json(legacy._file(root, ref))
            _bound(root, envelope, session)
            if envelope.get('evidence_class') != 'provided_execution_record':
                raise ValueError('Unsupported recorded configuration evidence class')
            issued = rt.read_json(legacy._file(root, session['issued_package_manifest']))
            extracted = recorded_configuration(legacy._file(root, envelope['source_record']), pid, issued['expected_tasks'])
            if envelope.get('recorded_configuration') != extracted:
                raise ValueError('Recorded settings differ from supplied TOML bytes')
            settings = extracted
            evidence_class = 'provided_execution_record'
        ref = session.get('researcher_full_run_confirmation')
        if ref is not None:
            statement = rt.read_json(legacy._file(root, ref))
            _bound(root, statement, session)
            source = legacy._file(root, statement['source_statement'])
            quote = statement.get('statement_quote')
            if not isinstance(quote, str) or not quote.strip() or quote not in source.read_text(encoding='utf-8'):
                raise ValueError('Researcher statement is not preserved verbatim')
            if statement.get('assertion_scope') != 'researcher_reported_full_execution' or statement.get('evidence_class') != 'explicit_researcher_confirmation' or statement.get('settings_unchanged_throughout_run') is not True:
                raise ValueError('Explicit unchanged full-run researcher confirmation required')
            confirmed = {'model': _model(statement.get('model')), 'reasoning_configuration': statement.get('reasoning_configuration')}
            if settings and any(settings[k] != confirmed[k] for k in confirmed):
                raise ValueError('Researcher and recorded configuration conflict')
            settings = {**confirmed, 'settings_unchanged_throughout_run': True}
            evidence_class = 'explicit_researcher_confirmation'
        if settings is None:
            pending.append(pid)
            summaries.append({'package_id': pid, 'configuration_gate': 'pending', 'evidence_class': evidence_class})
            continue
        if settings['model'] != assignment['model'] or settings['reasoning_configuration'] != assignment['reasoning_effort']:
            raise ValueError('Supplementary settings conflict with approved assignment')
        if session.get('screenshot_amendment'):
            observation = rt.read_json(legacy._file(root, session['screenshot_amendment']))['observations']
            if observation['visible_model'] != settings['model'] or observation['visible_reasoning_effort'] != settings['reasoning_configuration']:
                raise ValueError('Screenshot conflicts with supplementary confirmation')
        for key in ('model', 'reasoning_configuration'):
            if original.get(key) is not None:
                normalized = _model(original[key]) if key == 'model' else str(original[key]).casefold()
                expected = settings[key] if key == 'model' else settings[key].casefold()
                if normalized != expected:
                    raise ValueError('Original and supplementary execution metadata conflict')
        # In-memory effective settings only; original metadata and unknown
        # identifiers/environment/timestamps remain unchanged on disk.
        effective = deepcopy(original)
        effective.update({k: settings[k] for k in ('model', 'reasoning_configuration')})
        effective['supplementary_execution_confirmation'] = {
            'index': {'path': str(Path(index_path).resolve().relative_to(root)), 'sha256': rt.digest(index_path)},
            'evidence_class': evidence_class, 'settings_unchanged_throughout_run': settings['settings_unchanged_throughout_run'],
            'independently_verified_full_execution': False,
            'reported_execution_fields': settings}
        resolved[pid] = effective
        summaries.append({'package_id': pid, 'configuration_gate': 'satisfied', 'evidence_class': evidence_class,
                          'model': settings['model'], 'reasoning_effort': settings['reasoning_configuration'],
                          'independently_verified_full_execution': False})
    return {'settings': resolved, 'pending': pending, 'sessions': summaries,
            'configuration_gate_satisfied': not pending, 'final_experimental_acceptance': False,
            'generation_authorized': False}

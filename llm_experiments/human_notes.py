"""Explicit human-readable notes to the unchanged scientific review contract.

No prose classification or scientific inference: only labelled declarations and
logical representations already determined by an explicit rating are converted.
Original notes remain verbatim in the imported assessment.
"""
MANUAL_LABELS = {
    'inappropriate RE reasoning': 're_incorrect',
    'unresolved assessment': 'unresolved_assessment',
    'unresolved applicability': 'unresolved_applicability',
    'rubric conflict': 'rubric_conflict',
    'reference conflict': 'reference_conflict',
    'additional scientific error': 'additional_scientific_error',
}


def criterion_fields(status, checked, note, dimension, applicable):
    reasons = []
    unresolved_applicability = False
    for line in note.splitlines():
        prefix, colon, value = line.partition(':')
        if colon and prefix.strip().casefold() == 'manual review':
            for label in value.split(';'):
                key = label.strip().casefold()
                labels = {k.casefold(): v for k,v in MANUAL_LABELS.items()}
                if key not in labels: raise ValueError('Unknown Manual review label: '+label.strip())
                reasons.append(labels[key])
        if colon and prefix.strip().casefold() == 'applicability':
            if value.strip().casefold() != 'unresolved': raise ValueError('Applicability declaration must be unresolved; frozen applicability cannot be overridden')
            unresolved_applicability = True
    if unresolved_applicability:
        applicable = None; reasons.append('unresolved_applicability')
    if status is None and checked in ('in progress','nein'): reasons.append('unresolved_assessment')
    if dimension == 'RE' and status == 'Incorrect': reasons.append('re_incorrect')
    reasons = list(dict.fromkeys(reasons))
    claim = None if dimension == 'RE' else ('unresolved' if status is None else
            'not_task_applicable' if applicable is False else 'absent' if status == 'Not applicable' else 'present')
    return {'task_level_applicable': applicable, 'vc_claim_applicability': claim,
            'manual_review': bool(reasons), 'manual_review_reasons': reasons}


def task_fields(note):
    """Parse optional plain-text error/check blocks; unrelated prose stays prose.

    Additional error: description
    Evidence: verbatim quotation
    Independent verification: check

    Calculation: description
    Tool: tool or manual method
    Input: input
    Result: result

    Blank lines end a block. Indented lines continue the preceding field.
    Incomplete/unknown labelled block fields fail instead of disappearing.
    """
    errors, calculations = [], []
    current = None; field = None
    def finish():
        nonlocal current, field
        if current is None: return
        kind, values = current
        required = {'description','evidence_quote','independent_verification'} if kind == 'error' else {'calculation','tool','input','result'}
        if set(values) != required or any(not v.strip() for v in values.values()):
            raise ValueError('Incomplete '+kind+' notes block')
        (errors if kind == 'error' else calculations).append({**values, 'manual_review': True} if kind == 'error' else values)
        current = None; field = None
    names = {'evidence':'evidence_quote','independent verification':'independent_verification',
             'tool':'tool','input':'input','result':'result'}
    for line in note.splitlines():
        if not line.strip(): finish(); continue
        if current is not None and line[:1].isspace():
            current[1][field] += '\n'+line.lstrip(); continue
        prefix, colon, value = line.partition(':'); key = prefix.strip().casefold()
        if colon and key in ('additional error','calculation'):
            finish(); kind = 'error' if key == 'additional error' else 'calculation'
            field = 'description' if kind == 'error' else 'calculation'
            current = (kind, {field: value.strip()}); continue
        if current is not None:
            if not colon or key not in names or names[key] in current[1]: raise ValueError('Unknown or duplicate notes block field')
            field = names[key]; current[1][field] = value.strip()
    finish()
    return {'additional_scientific_errors': errors, 'verification_calculations': calculations}

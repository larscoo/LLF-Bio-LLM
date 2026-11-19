"""Offline campaign progress and aggregation across disjoint full-run blocks."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
plan=json.loads((HERE/'plan.json').read_text())
for phase in ('smoke','full'):
    print('\n'+phase.upper())
    for c in plan['conditions']:
        cases=[r for r in plan['cases'] if r['phase']==phase and r['condition']==c['id']]
        records=[]
        for r in cases:
            file=PROJECT/'experiments/runs'/r['run_id']/'responses.jsonl'
            if file.exists():
                for line in file.read_text().splitlines():
                    try:records.append(json.loads(line))
                    except json.JSONDecodeError:pass # A writer may still be finishing its last line.
        counts={name:sum(r['status']==name for r in records) for name in ('output_truncated','invalid_response_format','request_failed')}
        good=sum(r['answer_correct'] is True for r in records)
        print(f"{c['id']:20} {len(records):3}/{sum(r['expected_count'] for r in cases):3} recorded; correct={good}; truncated={counts['output_truncated']}; format={counts['invalid_response_format']}; failed={counts['request_failed']}")

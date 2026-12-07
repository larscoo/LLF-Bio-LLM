"""Exhaustive, counts-only three-reviewer allocation; no response identities."""
from itertools import product

from dataset_pipeline import rubric_v20 as rubric
from . import human_study as study

REVIEWERS = ('Luisa', 'Fabian', 'Lars')
OBJECTIVES = ('initial_criterion_range', 'initial_criterion_squared_deviation',
              'initial_response_range', 'initial_response_squared_deviation',
              'extended_criterion_range', 'extended_criterion_squared_deviation',
              'extended_response_range', 'extended_response_squared_deviation')


def optimize():
    authenticated = study.workload()
    scenario = authenticated['approved_scenario']
    tasks = tuple(rubric.TASKS)
    rows = authenticated['criterion_rows_by_task']

    def evaluate(vector):
        result = {}
        scores = []
        for label, key in (('initial', 'with_10_percent'), ('extended', 'with_15_percent')):
            counts = scenario[key]['by_task_category']
            result[label] = {name: {'responses': sum(counts[t] for t, a in zip(tasks, vector) if a == i),
                'criterion_rows': sum(counts[t] * rows[t] for t, a in zip(tasks, vector) if a == i)}
                for i, name in enumerate(REVIEWERS)}
            for field in ('criterion_rows', 'responses'):
                values = [result[label][name][field] for name in REVIEWERS]
                scores.extend((max(values) - min(values), sum((3 * v - sum(values)) ** 2 for v in values)))
        return tuple(scores), result

    options = [(evaluate(v), v) for v in product(range(3), repeat=len(tasks)) if set(v) == {0, 1, 2}]
    (score, totals), vector = min(options, key=lambda o: (o[0][0], o[1]))
    alignment = tasks.index('alignment')
    combined = [o for o in options if sum(a == o[1][alignment] for a in o[1]) > 1]
    (combined_score, combined_totals), _ = min(combined, key=lambda o: (o[0][0], o[1]))
    allocation = {t: REVIEWERS[a] for t, a in zip(tasks, vector)}
    workloads = {}
    for name in REVIEWERS:
        initial, extended = totals['initial'][name], totals['extended'][name]
        workloads[name] = {'categories': [t for t in tasks if allocation[t] == name],
            'initial': initial, 'extended': extended,
            'incremental': {k: extended[k] - initial[k] for k in initial},
            'initial_criterion_percentage': initial['criterion_rows'] * 100 / 542,
            'initial_response_percentage': initial['responses'] * 100 / 75}
    return {'allocation_version': '1.0', 'counts_only': True, 'task_order': list(tasks),
        'reviewer_order': list(REVIEWERS), 'feasible_labelled_allocations': len(options),
        'unlabelled_partitions': len(options) // 6,
        'objectives_lexicographic': list(OBJECTIVES), 'selected_objective': list(score),
        'squared_deviation_definition': 'sum((3 * reviewer_workload - total_workload)^2); exact integer arithmetic',
        'tie_break': 'lexicographically smallest reviewer-index vector in authoritative task order; reviewer order is the user-supplied Luisa, Fabian, Lars',
        'equally_optimal_labelled_allocations': sum(o[0][0] == score for o in options),
        'assignment_vector': list(vector), 'assignments': allocation, 'workloads': workloads,
        'alignment_standalone': sum(a == vector[alignment] for a in vector) == 1,
        'best_alignment_combined': {'objective': list(combined_score), 'totals': combined_totals},
        'initial_total': {'responses': 75, 'criterion_rows': 542},
        'extended_total': {'responses': 91, 'criterion_rows': 645},
        'incremental_total': {'responses': 16, 'criterion_rows': 103},
        'extension_activated': False,
        'complexity_interpretation': 'Criterion rows are workload proxies, not measured time. Alignment has nine criteria per response and a large indivisible category. No reviewer expertise or timing is inferred.'}

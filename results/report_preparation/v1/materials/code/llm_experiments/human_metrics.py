"""Paired-analysis primitives, used only on explicitly selected matched records.

No study data is loaded and no metrics run during generation/import/unblinding.
One human judgment is an independent assessment, not adjudicated ground truth.
"""
from collections import Counter
from dataset_pipeline import rubric_v20 as rubric

ORDINAL = ("incorrect", "mostly incorrect", "mostly correct", "correct")


def agreement(pairs, *, binary=False, weighting=None):
    if weighting not in (None, "linear", "quadratic"): raise ValueError("Explicit weighting must be linear or quadratic")
    if binary and weighting is not None: raise ValueError("Weighted kappa is an ordinal measure")
    labels = ("incorrect", "correct") if binary else ORDINAL
    included = []; unresolved = 0
    for a, b in pairs:
        if a not in (*ORDINAL, "no status", None) or b not in (*ORDINAL, "no status", None): raise ValueError("Unknown explanation classification")
        if a in (None, "no status") or b in (None, "no status"):
            unresolved += 1; continue
        included.append((rubric.binary_label(a), rubric.binary_label(b)) if binary else (a, b))
    matrix = [[0 for _ in labels] for _ in labels]
    for a, b in included: matrix[labels.index(a)][labels.index(b)] += 1
    n = len(included); row = [sum(r) for r in matrix]; col = [sum(r[j] for r in matrix) for j in range(len(labels))]
    power = 2 if weighting == "quadratic" else 1
    weight = lambda i, j: (abs(i - j) / (len(labels) - 1)) ** power if weighting else int(i != j)
    observed = sum(matrix[i][j] * weight(i, j) for i in range(len(labels)) for j in range(len(labels))) / n if n else None
    expected = sum(row[i] * col[j] * weight(i, j) for i in range(len(labels)) for j in range(len(labels))) / n ** 2 if n else None
    rates = {}
    for i, label in enumerate(labels):
        precision = matrix[i][i] / col[i] if col[i] else None
        recall = matrix[i][i] / row[i] if row[i] else None
        rates[label] = {"precision": precision, "recall": recall,
                        "f1": 2 * matrix[i][i] / (row[i] + col[i]) if row[i] + col[i] else None}
    return {"labels": list(labels), "confusion_matrix": matrix, "evaluable_pairs": n, "unresolved_pairs": unresolved,
            "agreement": sum(matrix[i][i] for i in range(len(labels))) / n if n else None,
            "kappa": 1 - observed / expected if expected else None, "weighting": weighting, "by_label": rates,
            "rows_are_comparison_reference_not_scientific_ground_truth": True}


def analysis_population(rows, membership, *, candidate=None, task_type=None):
    if membership not in ("validation", "targeted"): raise ValueError("Keep validation and targeted populations explicitly separate")
    chosen = {}; field = "validation_sample_member" if membership == "validation" else "targeted_member"
    for r in rows:
        if not r[field]: continue
        if candidate is not None and r["association"]["candidate_alias"] != candidate: continue
        if task_type is not None and r["review"]["task_type"] != task_type: continue
        key = (r["analysis_join_key"], r["human_role"], r["reviewer"])
        if key in chosen: raise ValueError("Duplicate independent assessment in matched analysis")
        chosen[key] = r
    return list(chosen.values())


def matched_caeer(rows, reviewer, *, strict=False):
    """Caller selects validation/targeted scope first; stored answer correctness only."""
    observations = []
    seen = set()
    for r in rows:
        if r["analysis_join_key"] in seen: raise ValueError("Do not double count overlapping human assignments")
        seen.add(r["analysis_join_key"])
        labels = {"human": r["label"], **{k: v["label"] for k, v in r["judge_classifications"].items()}}
        if any(v == "no status" for v in labels.values()): continue
        observations.append({"answer_correctness": r["association"]["stored_answer_correctness"], "explanation_label": labels[reviewer]})
    return rubric.caeer(observations, strict=strict)


def paired_classifications(rows, left, right, *, membership, candidate=None, task_type=None):
    """Prepare matched judge/human or human/human pairs, without computing metrics."""
    allowed = {'judge_a', 'judge_b', 'human_primary', 'human_overlap'}
    if left not in allowed or right not in allowed or left == right: raise ValueError('Specify two different independent assessors')
    grouped = {}
    for row in analysis_population(rows, membership, candidate=candidate, task_type=task_type):
        key = row['analysis_join_key']; case = grouped.setdefault(key, {})
        for slot, result in row['judge_classifications'].items():
            if slot in case and case[slot] != result['label']: raise ValueError('Inconsistent judge association')
            case[slot] = result['label']
        role = 'human_' + row['human_role']
        if role in case: raise ValueError('Duplicate human role for candidate response')
        case[role] = row['label']
    return [(case[left], case[right]) for case in grouped.values() if left in case and right in case]

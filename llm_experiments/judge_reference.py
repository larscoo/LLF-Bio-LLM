"""Standalone factual evidence projection; existing deterministic solvers only."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from benchmark.evaluate import _reference
from dataset_pipeline.properties import reference_properties
from dataset_pipeline import rubric_v20 as rubric
from .judge_review_runtime import canonical, digest, value_hash

REFERENCE_SCHEMA_VERSION = "1.0"
SOLVER_FILES = ("__init__.py", "_common.py", "transkription.py", "hamming.py", "translation.py",
                "motivsuche.py", "alignment.py", "phylogenetik.py")


def conventions(kind, data):
    common = {"positions": "1-based", "input_orientation": "As explicitly specified in the original task"}
    extra = {
        "transkription": {"RNA_output_orientation": "5->3", "strand_type": data.get("strangtyp"),
                          "DNA_input_orientation": data.get("richtung"), "processing": "No splicing or RNA processing"},
        "hamming": {"alignment": "Existing position-wise alignment; no gaps or realignment"},
        "translation": {"genetic_code": "standard", "first_codon_position": data.get("leseraster"),
                        "incomplete_terminal_codon_policy": data.get("unvollstaendig"), "termination": "First in-frame stop; omit stop symbol"},
        "motivsuche": {"matching": "Exact forward-strand windows, including overlaps"},
        "alignment": {"method": "Global linear-gap alignment", "scoring": {k: data.get(k) for k in ("match", "mismatch", "luecke")},
                      "acceptance": "Any valid equally optimal alignment is acceptable; the stored traceback is representative only"},
        "phylo_distanz": {"distance": "Sum branch lengths on the unique connecting path", "tree": "Newick"},
        "phylo_verwandtschaft": {"relatedness": "Rooted topology and MRCA ancestry, not branch-length proximity", "tree": "Rooted Newick"}}
    return {**common, **extra[kind]}


def export_references(records, root):
    root = Path(root)
    provenance = {"implementation": "existing deterministic reference_solvers and dataset_pipeline.properties",
        "files_sha256": {"reference_solvers/" + name: digest(root / "reference_solvers" / name) for name in SOLVER_FILES}}
    provenance["files_sha256"]["dataset_pipeline/properties.py"] = digest(root / "dataset_pipeline/properties.py")
    results = []
    for record in records:
        kind, data = record["task_type"], record["input"]
        evidence, features = reference_properties(kind, data)
        gold, _ = _reference({"typ": kind, "eingabe": data})
        # Historical factual evidence is verified, never relabelled or repaired.
        if (evidence != record["rubric"]["reference_evidence"] or features != record["difficulty"]["features"]
                or gold != record["gold_answer"]):
            raise ValueError("Stored reference evidence/features/answer disagree with solver: " + record["id"])
        extra = {}
        if kind == "hamming":
            extra = {"sequence_lengths": [len(data["dna_1"]), len(data["dna_2"])],
                "positionwise_comparisons": [{"position": i, "base_1": a, "base_2": b, "equal": a == b}
                    for i, (a, b) in enumerate(zip(data["dna_1"], data["dna_2"]), 1)]}
        elif kind == "transkription":
            extra = {"input_mapping": {"A": "U", "T": "A", "G": "C", "C": "G"} if data["strangtyp"] == "matrize"
                     else {"A": "A", "T": "U", "G": "G", "C": "C"}}
        elif kind == "translation":
            from reference_solvers.translation import CODON_TABLE
            extra = {"standard_genetic_code": CODON_TABLE}
        elif kind == "alignment":
            extra = {"optimal_alignment_count_capped": features["optimal_alignment_count_capped"],
                "count_cap_semantics": "1 = unique optimum; 2 = at least two optimal tracebacks, not an exhaustive enumeration",
                "arbitrary_candidate_alignment_verifier": "tools/scientific_verification/verify.py",
                "representative_only": True}
        elif kind == "motivsuche":
            pos = evidence["positionen"]
            extra = {"overlapping_occurrence_pairs": [[a, b] for i, a in enumerate(pos) for b in pos[i + 1:] if b - a < len(data["motiv"])],
                     "no_matches": not pos}
        results.append({"reference_schema_version": REFERENCE_SCHEMA_VERSION, "task_id": record["id"],
            "task_type": kind, "input": deepcopy(data), "conventions": conventions(kind, data),
            "reference_answer": deepcopy(gold), "reference_evidence": deepcopy(evidence),
            "verification_details": extra, "applicability_features": deepcopy(features),
            "task_applicability": rubric.applicability(kind, features), "input_sha256": value_hash(data),
            "solver_provenance": deepcopy(provenance)})
    return results

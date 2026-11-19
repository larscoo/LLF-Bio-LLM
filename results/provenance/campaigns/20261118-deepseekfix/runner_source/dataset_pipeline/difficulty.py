"""Difficulty v1.0: deterministic task-specific heuristics, not cognitive validation."""
from .properties import reference_properties

VERSION = "1.0"


def _band(value, low, high):
    return 0 if value <= low else 1 if value <= high else 2


def from_features(kind, f):
    """Integer score components are persisted to make each classification auditable."""
    if kind == "transkription":
        parts = {"length": _band(f["sequence_length"], 18, 27),
                 "template_strand": int(f["complement_required"]),
                 "reversal": int(f["reversal_required"])}
        easy, medium = 1, 2
    elif kind == "hamming":
        parts = {"length": _band(f["sequence_length"], 18, 27),
                 "mismatch_count": _band(f["mismatch_count"], 3, 10),
                 "mixed_positions": int(f["comparison_class"] == "partially_different")}
        easy, medium = 1, 3
    elif kind == "translation":
        parts = {"codons_processed": _band(f["processed_codons"], 4, 7),
                 "frame_offset": int(f["reading_frame"] > 1),
                 "stop_handling": int(f["has_stop"]),
                 "early_termination": int(f["terminates_early"]),
                 "incomplete_codon_handling": int(f["incomplete_codon_relevant"])}
        easy, medium = 1, 3
    elif kind == "motivsuche":
        parts = {"candidate_windows": _band(f["window_count"], 16, 25),
                 "motif_length": int(f["motif_length"] >= 4),
                 "multiple_occurrences": int(f["occurrence_count"] >= 3),
                 "overlap": int(f["overlapping_occurrences"]),
                 "absence_check": int(f["motif_absent"])}
        easy, medium = 1, 3
    elif kind == "alignment":
        parts = {"dp_cells": _band(f["dp_cell_count"], 25, 49),
                 "length_difference": int(f["length_difference"] >= 2),
                 "gaps": int(f["representative_gap_count"] >= 2),
                 "mismatches": int(f["representative_mismatch_count"] >= 2),
                 "multiple_optima": int(f["multiple_optimal_alignments"]),
                 "scoring_tradeoff": int(f["gap_pair_preferred_to_mismatch"])}
        easy, medium = 2, 5
    elif kind == "phylo_distanz":
        parts = {"taxa": int(f["taxon_count"] >= 6),
                 "path_edges": _band(f["path_edge_count"], 2, 4),
                 "depth": int(f["tree_depth"] >= 4),
                 "internal_path": int(f["path_internal_node_count"] >= 3)}
        easy, medium = 2, 4
    elif kind == "phylo_verwandtschaft":
        parts = {"taxa": int(f["taxon_count"] >= 6),
                 "depth": int(f["tree_depth"] >= 4),
                 "relevant_branching": int(f["relevant_internal_node_count"] >= 3),
                 "mrca_separation": int(f["mrca_depth_separation"] >= 2),
                 "tie": int(f["tie"])}
        easy, medium = 1, 3
    else:
        raise ValueError(f"Unknown task type: {kind}")
    score = sum(parts.values())
    return {"version": VERSION, "level": "easy" if score <= easy else "medium" if score <= medium else "hard",
            "score": score, "components": parts, "features": f}


def classify(kind, data):
    return from_features(kind, reference_properties(kind, data)[1])

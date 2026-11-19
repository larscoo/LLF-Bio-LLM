"""Checkable instance properties from public solver APIs; no explanation judgements."""
from reference_solvers.transkription import transcribe
from reference_solvers.hamming import hamming
from reference_solvers.translation import translate
from reference_solvers.motivsuche import find_motif
from reference_solvers.alignment import align
from reference_solvers.phylogenetik import solve


def optimal_alignment_count_capped(d, matrix):
    """Count optimal paths exactly up to two (0, 1, or at least 2), not all paths."""
    a, b = d["dna_1"], d["dna_2"]
    count = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    count[0][0] = 1
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            if i == j == 0:
                continue
            ways = 0
            if i and j and matrix[i][j] == matrix[i - 1][j - 1] + (d["match"] if a[i - 1] == b[j - 1] else d["mismatch"]):
                ways += count[i - 1][j - 1]
            if i and matrix[i][j] == matrix[i - 1][j] + d["luecke"]:
                ways += count[i - 1][j]
            if j and matrix[i][j] == matrix[i][j - 1] + d["luecke"]:
                ways += count[i][j - 1]
            count[i][j] = min(2, ways)
    return count[-1][-1]


def _tree_features(tree):
    nodes = {n["knoten"]: n for n in tree["knoten"]}
    depths = {}

    def depth(name):
        if name not in depths:
            parent = nodes[name]["elternknoten"]
            depths[name] = 0 if parent is None else depth(parent) + 1
        return depths[name]

    for name in nodes:
        depth(name)
    internal = {n["elternknoten"] for n in nodes.values() if n["elternknoten"] is not None}
    children = {name: [] for name in nodes}
    for n in nodes.values():
        if n["elternknoten"] is not None:
            children[n["elternknoten"]].append(n["knoten"])
    return {"taxon_count": len(nodes) - len(internal), "internal_node_count": len(internal),
            "tree_depth": max(depths.values()),
            "max_children": max(map(len, children.values()))}, nodes, depths, internal


def reference_properties(kind, d):
    """Return structured solver evidence and factual (not performance-based) features."""
    if kind == "transkription":
        r = transcribe(d["dna"], d["strangtyp"], d["richtung"])
        f = {"sequence_length": len(d["dna"]), "strand_type": d["strangtyp"],
             "input_orientation": d["richtung"], "complement_required": d["strangtyp"] == "matrize",
             "reversal_required": r["umgekehrt"],
             "reverse_complement_required": d["strangtyp"] == "matrize" and r["umgekehrt"]}
        evidence = {k: v for k, v in r.items() if k not in ("eingabe", "regel")}
    elif kind == "hamming":
        r = hamming(d["dna_1"], d["dna_2"])
        n, mismatches = len(d["dna_1"]), r["distanz"]
        f = {"sequence_length": n, "mismatch_count": mismatches,
             "comparison_class": "identical" if mismatches == 0 else "completely_different" if mismatches == n else "partially_different"}
        if n:
            f["mismatch_proportion"] = mismatches / n
        evidence = {k: v for k, v in r.items() if k != "eingabe"}
    elif kind == "translation":
        r = translate(d["rna"], d["leseraster"], d["unvollstaendig"])
        available = max(0, len(d["rna"]) - d["leseraster"] + 1)
        stop = r["stopp_position"]
        f = {"complete_codons_in_frame": available // 3,
             "processed_codons": len(r["codons"]), "reading_frame": d["leseraster"],
             "first_stop_position": stop,
             "first_stop_codon_index": None if stop is None else (stop - d["leseraster"]) // 3 + 1,
             "has_stop": stop is not None,
             "terminal_incomplete_length": available % 3,
             "incomplete_codon_relevant": bool(r["ignorierter_codonrest"]),
             "terminates_early": stop is not None and bool(r["rest_nach_stopp"])}
        evidence = {k: v for k, v in r.items() if k != "eingabe"}
    elif kind == "motivsuche":
        r = find_motif(d["dna"], d["motiv"])
        positions = r["positionen"]
        f = {"sequence_length": len(d["dna"]), "motif_length": len(d["motiv"]),
             "window_count": len(r["fenster"]), "occurrence_count": len(positions),
             "overlapping_occurrences": any(b - a < len(d["motiv"]) for a, b in zip(positions, positions[1:])),
             "motif_absent": not positions}
        evidence = {k: v for k, v in r.items() if k not in ("eingabe", "suchrichtung")}
    elif kind == "alignment":
        r = align(d["dna_1"], d["dna_2"], d["match"], d["mismatch"], d["luecke"])
        columns = r["alignment_spalten"]
        ways = optimal_alignment_count_capped(d, r["dp_matrix"])
        f = {"sequence_length_1": len(d["dna_1"]), "sequence_length_2": len(d["dna_2"]),
             "length_difference": abs(len(d["dna_1"]) - len(d["dna_2"])),
             "dp_cell_count": len(d["dna_1"]) * len(d["dna_2"]),
             "match": d["match"], "mismatch": d["mismatch"], "gap": d["luecke"],
             "representative_gap_count": sum("-" in (c["zeichen_1"], c["zeichen_2"]) for c in columns),
             "representative_mismatch_count": sum(c["zeichen_1"] != c["zeichen_2"] and "-" not in (c["zeichen_1"], c["zeichen_2"]) for c in columns),
             "optimal_alignment_count_capped": ways, "multiple_optimal_alignments": ways == 2,
             "gap_pair_preferred_to_mismatch": d["mismatch"] < 2 * d["luecke"]}
        evidence = {k: v for k, v in r.items() if k not in ("eingabe", "zeilen", "spalten", "tie_break")}
    elif kind in ("phylo_distanz", "phylo_verwandtschaft"):
        tree = solve(d["newick"], [(d["taxon_1"], d["taxon_2"])]) if kind == "phylo_distanz" else solve(d["newick"], relatedness=(d["a"], d["b"], d["c"]))
        f, nodes, depths, internal = _tree_features(tree)
        evidence = {"root": tree["wurzel"], "nodes": tree["knoten"]}
        if kind == "phylo_distanz":
            r = tree["distanzen"][0]
            f.update(path_edge_count=len(r["aeste"]),
                     path_internal_node_count=sum(n in internal for n in r["pfad"]))
            evidence["distance"] = r
        else:
            r = tree["verwandtschaft"]
            ab, ac = r["mrca_ab"]["knoten"], r["mrca_ac"]["knoten"]
            top = ab if depths[ab] <= depths[ac] else ac
            relevant = {top}
            for taxon in (d["a"], d["b"], d["c"]):
                node = next(n["knoten"] for n in nodes.values() if n["knoten"] not in internal and n["nachfahren_taxa"] == [taxon])
                while node != top:
                    relevant.add(node)
                    node = nodes[node]["elternknoten"]
            f.update(mrca_ab_depth=depths[ab], mrca_ac_depth=depths[ac],
                     mrca_depth_separation=abs(depths[ab] - depths[ac]), tie=ab == ac,
                     relevant_internal_node_count=len(relevant & internal))
            evidence["relationship"] = {k: v for k, v in r.items() if k != "begruendung"}
    else:
        raise ValueError(f"Unknown task type: {kind}")
    return evidence, f

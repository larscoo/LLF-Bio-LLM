"""Beispiele, Fehlerfälle und unabhängige Orakel; nur unittest/Standardbibliothek."""
import itertools
from importlib import import_module
import json
import io
from contextlib import redirect_stdout
from unittest.mock import patch
import math
from pathlib import Path
import subprocess
import sys
import unittest

from reference_solvers.transkription import transcribe
from reference_solvers.hamming import hamming
from reference_solvers.translation import translate, CODON_TABLE
from reference_solvers.motivsuche import find_motif
from reference_solvers.alignment import align, check_alignment
from reference_solvers.phylogenetik import parse_newick, distance, compare_relatedness, solve
from reference_solvers import phylogenetik


class SequenceTests(unittest.TestCase):
    def test_transcription_all_orientations(self):
        for dna, strand, direction in [
            ("ATGCCA", "codierend", "5->3"), ("ACCGTA", "codierend", "3->5"),
            ("TACGGT", "matrize", "3->5"), ("TGGCAT", "matrize", "5->3")]:
            with self.subTest(strand=strand, direction=direction):
                result = transcribe(dna, strand, direction)
                self.assertEqual(result["rna"], "AUGCCA")
                self.assertEqual(result["rna_richtung"], "5->3")
                for step in result["basenschritte"]:
                    self.assertEqual(dna[step["eingabeposition"] - 1], step["dna"])
        self.assertEqual(transcribe("", "matrize", "5->3")["rna"], "")

    def test_hamming(self):
        result = hamming("ACGTAC", "ATGTTC")
        self.assertEqual(result["distanz"], 2)
        self.assertEqual(result["positionen"], [2, 5])
        self.assertEqual(result["abweichungen"], [
            {"position": 2, "base_1": "C", "base_2": "T"},
            {"position": 5, "base_1": "A", "base_2": "T"}])
        self.assertEqual(hamming("", "")["distanz"], 0)
        self.assertEqual(hamming("AC", "AC")["distanz"], 0)
        self.assertEqual(hamming("AC", "TG")["distanz"], 2)

    def test_translation_example_stop_and_frames(self):
        result = translate("AUGGCUUUUUAA")
        self.assertEqual(result["protein"], "MAF")
        self.assertEqual([c["codon"] for c in result["codons"]], ["AUG", "GCU", "UUU", "UAA"])
        self.assertEqual(result["stopp_position"], 10)
        self.assertIsNone(result["codons"][-1]["aminosaeure"])
        self.assertEqual(translate("GCU")["protein"], "A")  # kein AUG erforderlich
        self.assertEqual(translate("CAUG", 2)["protein"], "M")
        self.assertEqual(translate("CCAUG", 3)["protein"], "M")
        for stop in ("UAA", "UAG", "UGA"):
            result = translate(stop + "AUGA")
            self.assertEqual(result["protein"], "")
            self.assertEqual(result["rest_nach_stopp"], "AUGA")
        self.assertEqual(translate("")["protein"], "")
        self.assertEqual(translate("A", 3)["uebersprungenes_praefix"], "A")

    def test_translation_incomplete(self):
        for rna in ("A", "AU", "AUGA", "AUGAC"):
            with self.subTest(rna=rna), self.assertRaisesRegex(ValueError, "Unvollständiges Codon"):
                translate(rna)
        result = translate("AUGAC", incomplete="ignorieren")
        self.assertEqual(result["protein"], "M")
        self.assertEqual(result["ignorierter_codonrest"], "AC")
        self.assertEqual(translate("UAAA")["rest_nach_stopp"], "A")

    def test_standard_code_all_64_codons(self):
        # Unabhängig nach Aminosäuren gruppierte Standardtabelle (NCBI table 1).
        groups = {
            "F": "UUU UUC", "L": "UUA UUG CUU CUC CUA CUG", "I": "AUU AUC AUA", "M": "AUG",
            "V": "GUU GUC GUA GUG", "S": "UCU UCC UCA UCG AGU AGC", "P": "CCU CCC CCA CCG",
            "T": "ACU ACC ACA ACG", "A": "GCU GCC GCA GCG", "Y": "UAU UAC", "*": "UAA UAG UGA",
            "H": "CAU CAC", "Q": "CAA CAG", "N": "AAU AAC", "K": "AAA AAG", "D": "GAU GAC",
            "E": "GAA GAG", "C": "UGU UGC", "W": "UGG", "R": "CGU CGC CGA CGG AGA AGG",
            "G": "GGU GGC GGA GGG"}
        expected = {codon: amino for amino, codons in groups.items() for codon in codons.split()}
        self.assertEqual(len(expected), 64)
        self.assertEqual(CODON_TABLE, expected)
        for codon, amino in expected.items():
            self.assertEqual(translate(codon)["protein"], "" if amino == "*" else amino)

    def test_motif(self):
        self.assertEqual(find_motif("ATATATA", "ATA")["positionen"], [1, 3, 5])
        self.assertEqual(find_motif("AAAA", "AA")["positionen"], [1, 2, 3])
        self.assertEqual(find_motif("ACGT", "TT")["positionen"], [])
        self.assertEqual(find_motif("A", "AA")["positionen"], [])
        self.assertEqual(find_motif("", "A")["positionen"], [])
        self.assertEqual(find_motif("AC", "AC")["positionen"], [1])
        self.assertEqual(find_motif("CAT", "ATG")["positionen"], [])  # kein Rückwärtskomplement

    def test_invalid_sequences_and_settings(self):
        calls = [lambda: hamming("A", "AA"), lambda: find_motif("AC", ""),
                 lambda: transcribe("A", "unbekannt", "5->3"),
                 lambda: transcribe("A", "matrize", "vorwaerts"),
                 lambda: translate("AUG", 0), lambda: translate("AUG", True),
                 lambda: translate("AUG", 1, "abschneiden")]
        for invalid in ("N", "a", "A C", "A\n", "A-", 123, None):
            calls += [lambda x=invalid: transcribe(x, "codierend", "5->3"),
                      lambda x=invalid: hamming(x, "A"),
                      lambda x=invalid: find_motif("AC", x),
                      lambda x=invalid: translate(x)]
        calls += [lambda: translate("ATG"), lambda: hamming("U", "A")]
        for call in calls:
            with self.assertRaises(ValueError):
                call()


def enumerate_alignments(a, b):
    """Vollständige Enumeration ohne DP/Scoreoptimierung, nur für kurze Testfälle."""
    if not a and not b:
        yield "", ""
    if a and b:
        for x, y in enumerate_alignments(a[1:], b[1:]):
            yield a[0] + x, b[0] + y
    if a:
        for x, y in enumerate_alignments(a[1:], b):
            yield a[0] + x, "-" + y
    if b:
        for x, y in enumerate_alignments(a, b[1:]):
            yield "-" + x, b[0] + y


def independent_score(a, b, match, mismatch, gap):
    gaps = a.count("-") + b.count("-")
    matches = sum(x == y for x, y in zip(a, b))
    mismatches = len(a) - gaps - matches
    return matches * match + mismatches * mismatch + gaps * gap


class AlignmentTests(unittest.TestCase):
    def test_example_matrix(self):
        result = align("ACGT", "AGT")
        self.assertEqual((result["alignment_1"], result["alignment_2"], result["score"]), ("ACGT", "A-GT", 1))
        self.assertEqual(result["dp_matrix"], [[0, -2, -4, -6], [-2, 1, -1, -3],
                                             [-4, -1, 0, -2], [-6, -3, 0, -1], [-8, -5, -2, 1]])
        self.assertTrue(check_alignment("ACGT", "AGT", "ACGT", "A-GT", 1)["akzeptiert"])

    def test_alternative_optima_and_tie_rule(self):
        result = align("AA", "A")
        self.assertEqual((result["alignment_1"], result["alignment_2"]), ("AA", "-A"))
        for second in ("A-", "-A"):
            self.assertTrue(check_alignment("AA", "A", "AA", second, -1)["akzeptiert"])
        self.assertFalse(check_alignment("AA", "A", "AA", "A-", 9)["score_korrekt"])
        result = check_alignment("A", "A", "A-", "-A", -4)
        self.assertTrue(result["score_korrekt"])
        self.assertFalse(result["optimal"])
        self.assertFalse(result["akzeptiert"])

    def test_exhaustive_independent_oracle(self):
        strings = ["".join(chars) for n in range(4) for chars in itertools.product("AC", repeat=n)]
        for first, second in itertools.product(strings, repeat=2):
            for scores in ((1, -1, -2), (2, -5, -1), (0, 0, 0)):
                candidates = list(enumerate_alignments(first, second))
                optimum = max(independent_score(a, b, *scores) for a, b in candidates)
                result = align(first, second, *scores)
                with self.subTest(first=first, second=second, scores=scores):
                    self.assertEqual(result["score"], optimum)
                    a, b = result["alignment_1"], result["alignment_2"]
                    self.assertIn((a, b), candidates)
                    self.assertEqual(independent_score(a, b, *scores), optimum)
                    for x, y in candidates:
                        if independent_score(x, y, *scores) == optimum:
                            self.assertTrue(check_alignment(first, second, x, y, optimum, *scores)["akzeptiert"])

    def test_invalid_alignments(self):
        for a, b in [("A", "AA"), ("C", "A"), ("A-", "A-"), ("N", "A")]:
            with self.assertRaises(ValueError):
                check_alignment("A", "A", a, b)
        for scores in [(1.5, -1, -2), (True, -1, -2), (1, -1, 2)]:
            with self.assertRaises(ValueError):
                align("A", "A", *scores)
        with self.assertRaises(ValueError):
            align("N", "A")
        with self.assertRaises(ValueError):
            check_alignment("A", "A", "A", "A", float("nan"))


class PhylogenyTests(unittest.TestCase):
    def test_example_and_sibling_order(self):
        reference = solve("((A:2,B:2):3,C:5);", [("A", "B"), ("A", "C")], ("A", "B", "C"))
        self.assertEqual([x["distanz"] for x in reference["distanzen"]], [4, 10])
        self.assertEqual(reference["verwandtschaft"]["naeher_mit"], "B")
        self.assertEqual([x["laenge"] for x in reference["distanzen"][1]["aeste"]], [2, 3, 5])
        for tree in ("(C:5,(B:2,A:2):3);", "((B:2,A:2):3,C:5);"):
            actual = solve(tree, [("A", "B"), ("A", "C")], ("A", "B", "C"))
            for key in ("distanzen", "verwandtschaft", "knoten", "wurzel"):
                self.assertEqual(actual[key], reference[key])

    def test_independent_graph_distances(self):
        # Explizit separat aufgebauter ungerichteter Graph + Floyd–Warshall.
        tree = parse_newick("((A:1.25,B:2.5)X:3,(C:0,D:7)Y:4)R;")
        names = "ABCDXYR"
        graph = {(a, b): 0 if a == b else math.inf for a in names for b in names}
        for a, b, length in [("A", "X", 1.25), ("B", "X", 2.5), ("X", "R", 3),
                             ("C", "Y", 0), ("D", "Y", 7), ("Y", "R", 4)]:
            graph[a, b] = graph[b, a] = length
        for k in names:
            for i in names:
                for j in names:
                    graph[i, j] = min(graph[i, j], graph[i, k] + graph[k, j])
        for a, b in itertools.product("ABCD", repeat=2):
            self.assertEqual(distance(tree, a, b)["distanz"], graph[a, b])

    def test_topology_not_weighted_distance(self):
        tree = parse_newick("((A:1,B:100):0,C:1);")
        self.assertLess(distance(tree, "A", "C")["distanz"], distance(tree, "A", "B")["distanz"])
        self.assertEqual(compare_relatedness(tree, "A", "B", "C")["naeher_mit"], "B")
        self.assertEqual(compare_relatedness(tree, "A", "C", "B")["naeher_mit"], "B")
        # Tie auch in aufgelöstem Baum: B und C bilden die Schwestergruppe zu A.
        for text in ("(A,B,C);", "(A,(B,C));"):
            result = compare_relatedness(parse_newick(text), "A", "B", "C")
            self.assertIsNone(result["naeher_mit"])
            self.assertEqual(result["mrca_ab"], result["mrca_ac"])

    def test_missing_lengths_and_root_stem(self):
        tree = parse_newick("((A:2,B:2),C:5);")
        self.assertEqual(compare_relatedness(tree, "A", "B", "C")["naeher_mit"], "B")
        with self.assertRaisesRegex(ValueError, "explizite Astlängen"):
            distance(tree, "A", "B")  # verlangt Längen im ganzen Baum
        root = parse_newick("(A:0,B:0):99;")
        self.assertEqual(distance(root, "A", "B")["distanz"], 0)
        self.assertEqual(distance(root, "A", "A")["pfad"], ["A"])
        self.assertEqual(distance(parse_newick("A;"), "A", "A")["distanz"], 0)

    def test_names_and_numeric_formats(self):
        tree = parse_newick(" ( 'A one' : .5, 'B''two': 2e-1 ) Root ; ")
        self.assertAlmostEqual(distance(tree, "A one", "B'two")["distanz"], .7)
        result = solve("((A,B),C)__internal_1;", relatedness=("A", "B", "C"))
        names = [n["knoten"] for n in result["knoten"]]
        self.assertEqual(len(set(names)), len(names))

    def test_invalid_newick_and_taxa(self):
        invalid = [None, "", "(A,B)", "(A,B);C;", "(A,);", "();", "(A);", "(A,B;",
                   "(A,A);", "(A,B)A;", "(A:-1,B:2);", "(A:nan,B:2);", "(A:inf,B:2);",
                   "(A:1e999,B:2);", "(A:,B:2);", "(A:'2',B:2);",
                   "(A[comment],B);", "('A,B);", "('',B);"]
        for text in invalid:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_newick(text)
        deep_tree = "A"
        for i in range(201):
            deep_tree = f"({deep_tree},B{i})"
        with self.assertRaisesRegex(ValueError, "Baum zu tief"):
            parse_newick(deep_tree + ";")
        tree = parse_newick("((A:1,B:1):1,C:1)R;")
        for taxon in ("D", "R", None):
            with self.assertRaises(ValueError):
                distance(tree, "A", taxon)
        with self.assertRaises(ValueError):
            compare_relatedness(tree, "A", "A", "C")
        with self.assertRaises(ValueError):
            solve("(A,B);", ["AB"])
        with self.assertRaises(ValueError):
            solve("(A,B);", relatedness="ABC")
        with self.assertRaisesRegex(ValueError, "Zahlenbereich"):
            distance(parse_newick("(A:1e308,B:1e308);"), "A", "B")


class ExecutionTests(unittest.TestCase):
    def test_sequence_output_modes(self):
        cases = [
            ("transkription", transcribe("TGGCAT", "matrize", "5->3")),
            ("hamming", hamming("ACGTAC", "ATGTTC")),
            ("translation", translate("AUGGCUUUUUAA")),
            ("motivsuche", find_motif("ATATATA", "ATA")),
            ("alignment", align("ACGT", "AGT")),
        ]
        for name, result in cases:
            module = import_module("reference_solvers." + name)
            original = json.dumps(result, sort_keys=True)
            with self.subTest(module=name):
                for mode in ("text", "json"):
                    output = io.StringIO()
                    with patch.object(module, "AUSGABEFORMAT", mode), redirect_stdout(output):
                        module.present(result)
                    if mode == "json":
                        self.assertEqual(json.loads(output.getvalue()), result)
                    else:
                        self.assertEqual(output.getvalue(), module.format_report(result) + "\n")
                self.assertEqual(json.dumps(result, sort_keys=True), original)
                with patch.object(module, "AUSGABEFORMAT", "xml"), self.assertRaises(ValueError):
                    module.present(result)

    def test_sequence_report_edge_cases(self):
        modules = {name: import_module("reference_solvers." + name)
                   for name in ("transkription", "hamming", "translation", "motivsuche", "alignment")}
        report = modules["transkription"].format_report(transcribe("TGGCAT", "matrize", "5->3"))
        self.assertIn("Reihenfolge umgekehrt: ja", report)
        self.assertIn("RNA (5′→3′): AUGCCA", report)
        self.assertIn("(leer)", modules["transkription"].format_report(transcribe("", "codierend", "5->3")))
        self.assertIn("identisch", modules["hamming"].format_report(hamming("", "")))
        report = modules["translation"].format_report(translate("CAUGAC", 2, "ignorieren"))
        self.assertIn("Protein: M", report)
        self.assertIn("Übersprungenes Präfix: C", report)
        self.assertIn("Codonrest: AC", report)
        self.assertIn("Rest nach Stopp: A", modules["translation"].format_report(translate("UAAA")))
        self.assertIn("Keine vollständigen Codons", modules["translation"].format_report(translate("")))
        self.assertIn("keine ([])", modules["motivsuche"].format_report(find_motif("AC", "TT")))
        self.assertIn("Kein vollständiges Fenster", modules["motivsuche"].format_report(find_motif("", "A")))
        self.assertIn("Optimaler Score: 0", modules["alignment"].format_report(align("", "")))
        result = align("A", "A")
        result["pruefung"] = check_alignment("A", "A", "A-", "-A", 5)
        report = modules["alignment"].format_report(result)
        self.assertIn("5 — falsch", report)
        self.assertIn("Optimal: nein", report)
        self.assertIn("nicht akzeptiert", report)
        result["pruefung"] = check_alignment("A", "A", "A", "A")
        self.assertIn("Kein separater Score behauptet", modules["alignment"].format_report(result))

    def test_phylogeny_output_modes(self):
        result = solve("((A:2,B:2):3,C:5);", [("A", "B"), ("A", "C")], ("A", "B", "C"))
        output = io.StringIO()
        with patch.object(phylogenetik, "AUSGABEFORMAT", "json"), redirect_stdout(output):
            phylogenetik.present(result)
        self.assertEqual(json.loads(output.getvalue()), json.loads(json.dumps(result)))
        with patch.object(phylogenetik, "AUSGABEFORMAT", "xml"), self.assertRaises(ValueError):
            phylogenetik.present(result)
        report = phylogenetik.format_report(result)
        self.assertIn("2 + 2 = 4", report)
        self.assertIn("2 + 3 + 5 = 10", report)
        self.assertIn("A ist näher mit B verwandt als mit C.", report)

    def test_phylogeny_report_edge_cases(self):
        report = phylogenetik.format_report(solve("(A,B,C);", relatedness=("A", "B", "C")))
        self.assertIn("nicht angegeben", report)
        self.assertIn("gleich nah", report)
        self.assertIn("Keine Distanzabfragen", report)
        report = phylogenetik.format_report(solve("A;", [("A", "A")]))
        self.assertIn("0 = 0", report)
        self.assertIn("Kein Verwandtschaftsvergleich", report)
        report = phylogenetik.format_report(solve("(A:0.25,B:0.5):9;", [("A", "B")]))
        self.assertIn("0.25 + 0.5 = 0.75", report)
        self.assertIn("Wurzelast 9", report)

    def test_all_six_standalone_examples(self):
        root = Path(__file__).resolve().parents[1]
        expected = {"transkription": "RNA (5′→3′): AUGCCA", "hamming": "Hamming-Distanz: 2",
                    "translation": "Protein: MAF", "motivsuche": "Startpositionen: 1, 3, 5",
                    "alignment": "Optimaler Score: 1", "phylogenetik": "A ↔ B:  4"}
        for module, answer in expected.items():
            with self.subTest(module=module):
                process = subprocess.run([sys.executable, str(root / "reference_solvers" / f"{module}.py")],
                                         capture_output=True, text=True, check=True, cwd=root, timeout=10)
                if module == "phylogenetik":
                    self.assertIn("A ↔ B:  4", process.stdout)
                    self.assertIn("A ↔ C:  10", process.stdout)
                    self.assertIn("A ist näher mit B verwandt als mit C.", process.stdout)
                    self.assertIn("├──", process.stdout)
                self.assertIn(answer, process.stdout)
                self.assertEqual(process.stderr, "")


if __name__ == "__main__":
    unittest.main()

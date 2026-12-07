"""Bewertungsregeln gegen handgeschriebene Beispiele und Fehlerszenarien."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from benchmark.evaluate import evaluate, load_document, format_report

ROOT = Path(__file__).resolve().parents[1]


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.tasks, _ = load_document(ROOT / 'benchmark/examples/aufgaben.json')
        self.answers, _ = load_document(ROOT / 'benchmark/examples/antworten.json')

    def run_case(self, index, answer=None, steps=None):
        task = self.tasks['aufgaben'][index]
        submission = deepcopy(self.answers['laeufe'][0]['antworten'][index])
        if answer is not None:
            submission['antwort'] = answer
        if steps is not None:
            submission['zwischenschritte'] = steps
        result = evaluate({'version': 1, 'aufgaben': [task]}, {'version': 1, 'laeufe': [
            {'id': 'test', 'modell': 'Handrechnung', 'antworten': [submission]}]})
        return result['laeufe'][0]['ergebnisse'][0]

    def test_demonstration_scores(self):
        before = deepcopy((self.tasks, self.answers))
        report = evaluate(self.tasks, self.answers)
        good, bad = [r['zusammenfassung'] for r in report['laeufe']]
        self.assertEqual((good['endantworten_korrekt'], good['vollstaendig_korrekt']), (8, 8))
        self.assertEqual((bad['endantworten_korrekt'], bad['vollstaendig_korrekt']), (4, 2))
        self.assertEqual((bad['pflichtschritte'], bad['pflichtschritte_korrekt']), (11, 7))
        self.assertEqual(bad['fehlend'], 1)
        self.assertEqual((self.tasks, self.answers), before)
        self.assertIn('50.0%', format_report(report))
        self.assertEqual(report, evaluate(self.tasks, self.answers))

    def test_missing_answers_not_dropped(self):
        self.answers['laeufe'][0]['antworten'] = []
        summary = evaluate(self.tasks, self.answers)['laeufe'][0]['zusammenfassung']
        self.assertEqual(summary['aufgaben'], 8)
        self.assertEqual(summary['fehlend'], 8)
        self.assertEqual(summary['endantwort_quote'], 0)
        self.assertEqual(summary['pflichtschritte'], 11)

    def test_alternative_alignment_and_incorrect_proposals(self):
        for second in ('A-', '-A'):
            self.assertTrue(self.run_case(4, {'score': -1, 'alignment_1': 'AA', 'alignment_2': second})['endantwort_korrekt'])
        for answer in [
            {'score': -1, 'alignment_1': 'AA-', 'alignment_2': '--A'},
            {'score': -6, 'alignment_1': 'AA-', 'alignment_2': '--A'},
            {'score': -1, 'alignment_1': 'AA-', 'alignment_2': 'A--'},
            {'score': -1, 'alignment_1': 'AC', 'alignment_2': 'A-'},
            {'score': None, 'alignment_1': 'AA', 'alignment_2': 'A-'},
            {'score': True, 'alignment_1': 'AA', 'alignment_2': 'A-'},
            {'score': -1}]:
            with self.subTest(answer=answer):
                self.assertFalse(self.run_case(4, answer)['endantwort_korrekt'])

    def test_types_missing_fields_and_extra_fields(self):
        for value in (True, '2', 2.0, None):
            self.assertFalse(self.run_case(1, {'distanz': value})['endantwort_korrekt'])
        self.assertFalse(self.run_case(1, {})['endantwort_korrekt'])
        self.assertEqual(self.run_case(1, {'distanz': 2, 'extra': 1})['status'], 'ungueltig')
        self.assertEqual(self.run_case(1, steps={'unbekannt': 5})['status'], 'ungueltig')
        self.assertFalse(self.run_case(3, {'positionen': [1, 3, 3, 5]})['endantwort_korrekt'])

    def test_required_optional_steps_and_free_text(self):
        case = self.run_case(1, steps={})
        self.assertTrue(case['endantwort_korrekt'])
        self.assertFalse(case['vollstaendig_korrekt'])
        case = self.run_case(1, steps={'positionen': [2, 5], 'abweichungen': []})
        self.assertTrue(case['vollstaendig_korrekt'])
        self.assertEqual(next(c for c in case['pruefungen'] if c.get('pflicht') is False)['status'], 'falsch')
        self.answers['laeufe'][0]['antworten'][0]['erklaerung'] = 'Diese Erklärung ist absichtlich falsch.'
        report = evaluate(self.tasks, self.answers)
        self.assertEqual(report['laeufe'][0]['zusammenfassung']['vollstaendig_korrekt'], 8)
        self.assertFalse(report['laeufe'][0]['ergebnisse'][0]['erklaerung_bewertet'])

    def test_phylogeny_tolerance_order_and_tie(self):
        self.assertTrue(self.run_case(5, {'distanz': 4 + 1e-13})['endantwort_korrekt'])
        for value in (4.01, True, '4'):
            self.assertFalse(self.run_case(5, {'distanz': value})['endantwort_korrekt'])
        self.tasks['aufgaben'][7]['eingabe']['newick'] = '(C:5,(B:2,A:2):3);'
        self.assertTrue(self.run_case(7)['vollstaendig_korrekt'])
        self.assertTrue(self.run_case(7, steps={'mrca_ab_taxa': ['B', 'A'], 'mrca_ac_taxa': ['C', 'A', 'B']})['vollstaendig_korrekt'])
        self.assertFalse(self.run_case(7, steps={'mrca_ab_taxa': ['A', 'A', 'B'], 'mrca_ac_taxa': ['A', 'B', 'C']})['vollstaendig_korrekt'])
        self.tasks['aufgaben'][7]['eingabe']['newick'] = '(A,B,C);'
        case = self.run_case(7, {'naeher_mit': None}, {'mrca_ab_taxa': ['A', 'B', 'C'], 'mrca_ac_taxa': ['A', 'B', 'C']})
        self.assertTrue(case['vollstaendig_korrekt'])
        self.assertFalse(self.run_case(7, {})['endantwort_korrekt'])  # fehlend ist nicht null

    def test_invalid_benchmark_and_identity_fail_fast(self):
        mutations = [
            lambda t, a: t.update(version=True),
            lambda t, a: t.update(aufgaben=[]),
            lambda t, a: t['aufgaben'].append(deepcopy(t['aufgaben'][0])),
            lambda t, a: t['aufgaben'][0].update(typ='unbekannt'),
            lambda t, a: t['aufgaben'][0]['eingabe'].update(dna='N'),
            lambda t, a: t['aufgaben'][0].update(pruefschritte=['falsch']),
            lambda t, a: t['aufgaben'][0].update(pruefschritte=['umgekehrt', 'umgekehrt']),
            lambda t, a: a['laeufe'].append(deepcopy(a['laeufe'][0])),
            lambda t, a: a['laeufe'][0]['antworten'].append(deepcopy(a['laeufe'][0]['antworten'][0])),
            lambda t, a: a['laeufe'][0]['antworten'][0].update(aufgabe_id='unbekannt'),
        ]
        for mutation in mutations:
            tasks, answers = deepcopy(self.tasks), deepcopy(self.answers)
            mutation(tasks, answers)
            with self.assertRaises(ValueError):
                evaluate(tasks, answers)

    def test_invalid_answer_isolated(self):
        self.answers['laeufe'][0]['antworten'][0]['antwort'] = 'AUGCCA'
        report = evaluate(self.tasks, self.answers)
        summary = report['laeufe'][0]['zusammenfassung']
        self.assertEqual(summary['ungueltig'], 1)
        self.assertEqual(summary['endantworten_korrekt'], 7)
        self.assertEqual(summary['pflichtschritte'], 11)

    def test_json_loader_rejects_ambiguous_or_nonfinite_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.json'
            for data in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":1e999}', '{'):
                path.write_text(data)
                with self.assertRaises(ValueError):
                    load_document(path)

    def test_cli_export_and_error_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            args = [sys.executable, str(ROOT / 'benchmark/evaluate.py')]
            process = subprocess.run(args + ['--bericht', str(path), '--format', 'json'],
                                     cwd=directory, text=True, capture_output=True, timeout=10)
            self.assertEqual(process.returncode, 0, process.stderr)
            report = json.loads(process.stdout)
            self.assertEqual(report, json.loads(path.read_text()))
            self.assertEqual(len(report['quellen']['aufgaben_sha256']), 64)
            process = subprocess.run(args + ['--aufgaben', str(Path(directory) / 'missing.json')],
                                     text=True, capture_output=True, timeout=10)
            self.assertEqual(process.returncode, 2)
            self.assertIn('abgebrochen', process.stderr)
            process = subprocess.run(args + ['--bericht', str(ROOT / 'benchmark/examples/aufgaben.json')],
                                     text=True, capture_output=True, timeout=10)
            self.assertEqual(process.returncode, 2)
            self.assertIn('überschreiben', process.stderr)


if __name__ == '__main__':
    unittest.main()

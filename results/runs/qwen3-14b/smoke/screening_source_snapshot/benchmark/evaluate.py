"""Deterministische Benchmark-Auswertung; keine Modell- oder Netzwerkaufrufe."""
# ==================== AUFGABE HIER EINTRAGEN ====================
from pathlib import Path

BEISPIELE = Path(__file__).resolve().parent / "examples"
AUFGABEN_DATEI = BEISPIELE / "aufgaben.json"
ANTWORTEN_DATEI = BEISPIELE / "antworten.json"
BERICHT_DATEI = None  # z. B. Path("auswertung.json"); None = keine Datei schreiben
AUSGABEFORMAT = "text"  # "text" oder "json"
# ===============================================================

import argparse
import hashlib
import json
import math
import sys

# Auch direkt als `python3 benchmark/evaluate.py` ausführbar.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from reference_solvers._common import table
from reference_solvers.transkription import transcribe
from reference_solvers.hamming import hamming
from reference_solvers.translation import translate
from reference_solvers.motivsuche import find_motif
from reference_solvers.alignment import align, check_alignment
from reference_solvers.phylogenetik import solve

VERSION = 1
REL_TOL = 1e-12
ABS_TOL = 1e-12


def _object(value, required, optional=(), where="Objekt"):
    if not isinstance(value, dict):
        raise ValueError(f"{where} muss ein JSON-Objekt sein.")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"{where}: fehlende Felder {sorted(missing)}, unbekannte Felder {sorted(extra)}.")


def _name(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where} muss eine nichtleere Zeichenkette sein.")


def _list(value, where):
    if not isinstance(value, list):
        raise ValueError(f"{where} muss eine Liste sein.")


def _version(document, field):
    _object(document, ("version", field), where="Datei")
    if type(document["version"]) is not int or document["version"] != VERSION:
        raise ValueError("Unterstützte Dateiversion: 1.")
    _list(document[field], field)
    if not document[field]:
        raise ValueError(f"{field} darf nicht leer sein.")


def _reference(task):
    """Antwortvertrag und unabhängig von Antworten berechnete Zwischenwerte."""
    kind, data = task["typ"], task["eingabe"]
    if kind == "transkription":
        _object(data, ("dna", "strangtyp", "richtung"), where="Transkription-Eingabe")
        r = transcribe(data["dna"], data["strangtyp"], data["richtung"])
        answer = {"rna": r["rna"]}
        keys = ("orientierte_dna", "verwendete_dna_richtung", "umgekehrt", "basenschritte")
    elif kind == "hamming":
        _object(data, ("dna_1", "dna_2"), where="Hamming-Eingabe")
        r = hamming(data["dna_1"], data["dna_2"])
        answer = {"distanz": r["distanz"]}
        keys = ("positionen", "abweichungen")
    elif kind == "translation":
        _object(data, ("rna", "leseraster", "unvollstaendig"), where="Translation-Eingabe")
        r = translate(data["rna"], data["leseraster"], data["unvollstaendig"])
        answer = {"protein": r["protein"]}
        keys = ("codons", "stopp_position", "uebersprungenes_praefix", "ignorierter_codonrest", "rest_nach_stopp")
    elif kind == "motivsuche":
        _object(data, ("dna", "motiv"), where="Motivsuche-Eingabe")
        r = find_motif(data["dna"], data["motiv"])
        answer = {"positionen": r["positionen"]}
        keys = ("fenster",)
    elif kind == "alignment":
        _object(data, ("dna_1", "dna_2", "match", "mismatch", "luecke"), where="Alignment-Eingabe")
        r = align(data["dna_1"], data["dna_2"], data["match"], data["mismatch"], data["luecke"])
        answer = {key: r[key] for key in ("score", "alignment_1", "alignment_2")}
        keys = ("dp_matrix",)
    elif kind in ("phylo_distanz", "phylo_verwandtschaft"):
        if kind == "phylo_distanz":
            _object(data, ("newick", "taxon_1", "taxon_2"), where="Baumdistanz-Eingabe")
            tree = solve(data["newick"], [(data["taxon_1"], data["taxon_2"])])
            r = tree["distanzen"][0]
            clades = {n["knoten"]: n["nachfahren_taxa"] for n in tree["knoten"]}
            return {"distanz": r["distanz"]}, {
                "pfad_taxa": [clades[node] for node in r["pfad"]],
                "astlaengen": [edge["laenge"] for edge in r["aeste"]],
                "mrca_taxa": r["gemeinsamer_vorfahre"]["nachfahren_taxa"]}
        _object(data, ("newick", "a", "b", "c"), where="Verwandtschaft-Eingabe")
        r = solve(data["newick"], relatedness=(data["a"], data["b"], data["c"]))["verwandtschaft"]
        return {"naeher_mit": r["naeher_mit"]}, {
            "mrca_ab_taxa": r["mrca_ab"]["nachfahren_taxa"],
            "mrca_ac_taxa": r["mrca_ac"]["nachfahren_taxa"]}
    else:
        raise ValueError(f"Unbekannter Aufgabentyp: {kind!r}.")
    return answer, {key: r[key] for key in keys}


def _equal(actual, expected, tolerant=False):
    """Keine bool/int-Verwechslung; Toleranz nur für Baumdistanz-Zahlen."""
    if tolerant and type(expected) in (float, int):
        if type(actual) not in (float, int):
            return False
        try:
            return math.isfinite(actual) and math.isclose(actual, expected, rel_tol=REL_TOL, abs_tol=ABS_TOL)
        except OverflowError:
            return False
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(_equal(actual[k], v, tolerant) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(_equal(a, b, tolerant) for a, b in zip(actual, expected))
    return actual == expected


def _check(field, actual, expected, present=True, tolerant=False):
    return {"feld": field, "status": "fehlend" if not present else "korrekt" if _equal(actual, expected, tolerant) else "falsch",
            "erwartet": expected, "erhalten": actual}


def _taxa_equal(actual, expected):
    """Reihenfolge innerhalb einer Nachfahrenmenge trägt keine Bedeutung."""
    return (isinstance(actual, list) and all(isinstance(x, str) for x in actual)
            and len(actual) == len(set(actual)) and set(actual) == set(expected))


def _case(task, submission, reference):
    answer, steps = reference
    required = task.get("pruefschritte", [])
    checks = []
    result = {"aufgabe_id": task["id"], "typ": task["typ"], "status": "fehlend",
              "endantwort_korrekt": False, "vollstaendig_korrekt": False,
              "pruefungen": checks, "fehler": None,
              "erklaerung_bewertet": False}
    if submission is None:
        for field in answer:
            checks.append(_check("antwort." + field, None, answer[field], False))
        for field in required:
            checks.append({**_check("zwischenschritte." + field, None, steps[field], False), "pflicht": True})
        return result
    try:
        _object(submission, ("aufgabe_id", "antwort"), ("zwischenschritte", "erklaerung"), "Antwortdatensatz")
        if "erklaerung" in submission and not isinstance(submission["erklaerung"], str):
            raise ValueError("erklaerung muss Text sein; sie wird nicht bewertet.")
        _object(submission["antwort"], (), answer.keys(), "antwort")
        given = submission.get("zwischenschritte", {})
        _object(given, (), steps.keys(), "zwischenschritte")
    except ValueError as error:
        result.update(status="ungueltig", fehler=str(error))
        # Pflichtschritte bleiben im Nenner, auch bei ungültigem Antwortformat.
        for field in required:
            checks.append({**_check("zwischenschritte." + field, None, steps[field], False), "pflicht": True})
        return result
    supplied = submission["antwort"]
    if task["typ"] == "alignment":
        data = task["eingabe"]
        for field in answer:
            if field not in supplied:
                checks.append(_check("antwort." + field, None, answer[field], False))
        if all(field in supplied for field in answer):
            try:
                if type(supplied["score"]) is not int:
                    raise ValueError("score muss eine ganze Zahl sein.")
                validation = check_alignment(data["dna_1"], data["dna_2"], supplied["alignment_1"],
                                             supplied["alignment_2"], supplied["score"],
                                             data["match"], data["mismatch"], data["luecke"])
                result["alignment_pruefung"] = validation
                checks += [_check("antwort.score", supplied["score"], answer["score"]),
                           _check("antwort.alignment_optimal", validation["optimal"], True),
                           _check("antwort.score_konsistent", validation["score_korrekt"], True)]
            except ValueError as error:
                result["fehler"] = str(error)
                checks.append(_check("antwort.alignment_gueltig", False, True))
    else:
        for field, expected in answer.items():
            checks.append(_check("antwort." + field, supplied.get(field), expected, field in supplied,
                                 task["typ"] == "phylo_distanz"))
    result["endantwort_korrekt"] = all(c["status"] == "korrekt" for c in checks)
    for field in sorted(set(required) | given.keys()):
        tolerant = task["typ"] == "phylo_distanz" and field == "astlaengen"
        check = _check("zwischenschritte." + field, given.get(field), steps[field], field in given, tolerant)
        if task["typ"].startswith("phylo_") and field.endswith("_taxa") and field in given:
            actual, expected = given[field], steps[field]
            if field == "pfad_taxa":
                correct = (isinstance(actual, list) and len(actual) == len(expected)
                           and all(_taxa_equal(a, e) for a, e in zip(actual, expected)))
            else:
                correct = _taxa_equal(actual, expected)
            check["status"] = "korrekt" if correct else "falsch"
        checks.append({**check, "pflicht": field in required})
    result["vollstaendig_korrekt"] = result["endantwort_korrekt"] and all(
        c["status"] == "korrekt" for c in checks if c.get("pflicht"))
    result["status"] = "korrekt" if result["vollstaendig_korrekt"] else "falsch"
    return result


def _summary(cases):
    required = [c for case in cases for c in case["pruefungen"] if c.get("pflicht")]
    optional = [c for case in cases for c in case["pruefungen"] if c.get("pflicht") is False]
    n = len(cases)
    correct = sum(case["endantwort_korrekt"] for case in cases)
    complete = sum(case["vollstaendig_korrekt"] for case in cases)
    return {"aufgaben": n, "endantworten_korrekt": correct, "endantwort_quote": correct / n if n else None,
            "vollstaendig_korrekt": complete, "vollstaendig_quote": complete / n if n else None,
            "fehlend": sum(case["status"] == "fehlend" for case in cases),
            "ungueltig": sum(case["status"] == "ungueltig" for case in cases),
            "pflichtschritte": len(required), "pflichtschritte_korrekt": sum(c["status"] == "korrekt" for c in required),
            "optionale_schritte": len(optional), "optionale_schritte_korrekt": sum(c["status"] == "korrekt" for c in optional)}


def evaluate(tasks_document, answers_document):
    """Auswertung ohne Dateizugriff. Ungültiger Benchmark/Zuordnungen: ValueError."""
    _version(tasks_document, "aufgaben")
    _version(answers_document, "laeufe")
    tasks, references = {}, {}
    for task in tasks_document["aufgaben"]:
        _object(task, ("id", "typ", "eingabe"), ("pruefschritte",), "Aufgabe")
        _name(task["id"], "Aufgaben-ID")
        _name(task["typ"], "Aufgabentyp")
        if task["id"] in tasks:
            raise ValueError(f"Doppelte Aufgaben-ID: {task['id']}.")
        try:
            reference = _reference(task)
            required = task.get("pruefschritte", [])
            _list(required, "pruefschritte")
            if any(not isinstance(key, str) for key in required) or len(set(required)) != len(required):
                raise ValueError("pruefschritte müssen eindeutige Feldnamen sein.")
            if set(required) - reference[1].keys():
                raise ValueError(f"Unbekannte Prüfschritte: {sorted(set(required) - reference[1].keys())}.")
        except ValueError as error:
            raise ValueError(f"Aufgabe {task['id']}: {error}") from error
        tasks[task["id"]], references[task["id"]] = task, reference
    runs, seen = [], set()
    for run in answers_document["laeufe"]:
        _object(run, ("id", "modell", "antworten"), where="Lauf")
        _name(run["id"], "Lauf-ID")
        _name(run["modell"], "Modellbezeichnung")
        if run["id"] in seen:
            raise ValueError(f"Doppelte Lauf-ID: {run['id']}.")
        seen.add(run["id"])
        _list(run["antworten"], "antworten")
        submissions = {}
        for submission in run["antworten"]:
            if not isinstance(submission, dict) or not isinstance(submission.get("aufgabe_id"), str):
                raise ValueError("Jeder Antwortdatensatz benötigt eine aufgabe_id als Zeichenkette.")
            task_id = submission["aufgabe_id"]
            if task_id not in tasks or task_id in submissions:
                raise ValueError(f"Unbekannte oder doppelte Aufgaben-ID im Lauf {run['id']}: {task_id}.")
            submissions[task_id] = submission
        cases = [_case(task, submissions.get(task_id), references[task_id]) for task_id, task in tasks.items()]
        runs.append({"id": run["id"], "modell": run["modell"], "zusammenfassung": _summary(cases),
                     "nach_typ": {kind: _summary([c for c in cases if c["typ"] == kind])
                                  for kind in sorted({c["typ"] for c in cases})}, "ergebnisse": cases})
    return {"version": VERSION, "bewertungsregel": "strukturierte_felder_v1",
            "toleranz_baumdistanzen": {"relativ": REL_TOL, "absolut": ABS_TOL},
            "hinweis": "Freitext-Erklärungen werden nicht bewertet. Fehlende Antworten zählen als nicht korrekt.",
            "laeufe": runs}


def format_report(report):
    lines = ["BENCHMARK-AUSWERTUNG", "═" * 72, "", report["hinweis"], ""]
    for run in report["laeufe"]:
        s = run["zusammenfassung"]
        lines += [f"Lauf: {run['id']} | Modell: {run['modell']}",
                  f"Endantworten korrekt: {s['endantworten_korrekt']}/{s['aufgaben']} ({s['endantwort_quote']:.1%})",
                  f"Endantwort + Pflichtschritte korrekt: {s['vollstaendig_korrekt']}/{s['aufgaben']} ({s['vollstaendig_quote']:.1%})",
                  f"Pflichtschritte: {s['pflichtschritte_korrekt']}/{s['pflichtschritte']} korrekt",
                  f"Zusätzlich eingereichte Schritte: {s['optionale_schritte_korrekt']}/{s['optionale_schritte']} korrekt (separat bewertet)",
                  f"Fehlende Antworten: {s['fehlend']} | Ungültige Formate: {s['ungueltig']}", "",
                  table(["Aufgabe", "Typ", "Endantwort", "Gesamt"],
                        [(c["aufgabe_id"], c["typ"], "korrekt" if c["endantwort_korrekt"] else "nicht korrekt", c["status"])
                         for c in run["ergebnisse"]]), ""]
        for case in run["ergebnisse"]:
            if case["fehler"]:
                lines.append(f"  {case['aufgabe_id']}: {case['fehler']}")
            for check in case["pruefungen"]:
                if check["status"] != "korrekt":
                    lines.append(f"  {case['aufgabe_id']} / {check['feld']}: {check['status']}")
                    lines.append("    Erwartet: " + json.dumps(check["erwartet"], ensure_ascii=False))
                    lines.append("    Erhalten: " + json.dumps(check["erhalten"], ensure_ascii=False))
        lines.append("")
    return "\n".join(lines)


def _reject_constant(value):
    raise ValueError(f"Nichtendliche JSON-Zahl ist unzulässig: {value}.")


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Doppelter JSON-Schlüssel: {key}.")
        result[key] = value
    return result


def load_document(path):
    raw = Path(path).read_bytes()
    document = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant, object_pairs_hook=_unique_pairs)
    # Auch gültige JSON-Schreibweisen wie 1e999 dürfen kein inf einschleusen.
    json.dumps(document, allow_nan=False)
    return document, hashlib.sha256(raw).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aufgaben", type=Path, default=AUFGABEN_DATEI)
    parser.add_argument("--antworten", type=Path, default=ANTWORTEN_DATEI)
    parser.add_argument("--bericht", type=Path, default=BERICHT_DATEI, help="JSON-Bericht speichern")
    parser.add_argument("--format", choices=("text", "json"), default=AUSGABEFORMAT)
    args = parser.parse_args(argv)
    try:
        if args.format not in ("text", "json"):
            raise ValueError("AUSGABEFORMAT muss 'text' oder 'json' sein.")
        if args.bericht and args.bericht.resolve() in (args.aufgaben.resolve(), args.antworten.resolve()):
            raise ValueError("Der Bericht darf keine Eingabedatei überschreiben.")
        tasks, task_hash = load_document(args.aufgaben)
        answers, answer_hash = load_document(args.antworten)
        report = evaluate(tasks, answers)
        report["quellen"] = {"aufgaben_sha256": task_hash, "antworten_sha256": answer_hash}
        root = Path(__file__).resolve().parents[1]
        sources = [Path(__file__).resolve()] + sorted((root / "reference_solvers").glob("*.py"))
        report["quellen"]["code_sha256"] = {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources}
        serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
        if args.bericht:
            args.bericht.write_text(serialized + "\n", encoding="utf-8")
        print(serialized if args.format == "json" else format_report(report))
        return 0
    except (ValueError, OSError) as error:
        print(f"Auswertung abgebrochen: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

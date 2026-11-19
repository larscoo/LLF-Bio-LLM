"""Needleman–Wunsch für DNA sowie Prüfung beliebiger Alignment-Vorschläge."""

# ==================== AUFGABE HIER EINTRAGEN ====================
DNA_1 = "ACGT"
DNA_2 = "AGT"
MATCH = 1
MISMATCH = -1
LUECKE = -2  # pro Zeichen, auch an den Enden
VORSCHLAG = ("ACGT", "A-GT")  # None oder zwei Alignment-Zeilen
BEHAUPTETER_SCORE = 1
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# ===============================================================


if __package__:
    from ._common import sequence, run, present_result, table, report_header
else:
    from _common import sequence, run, present_result, table, report_header


def _scores(match, mismatch, gap):
    if any(type(x) is not int for x in (match, mismatch, gap)):
        raise ValueError("Match, Mismatch und Lücke müssen ganze Zahlen sein.")
    if gap > 0:
        raise ValueError("Die Lückenstrafe muss kleiner oder gleich 0 sein.")


def _columns(first, second, match, mismatch, gap):
    result = []
    total = 0
    for i, (a, b) in enumerate(zip(first, second), 1):
        value = gap if "-" in (a, b) else match if a == b else mismatch
        total += value
        result.append({"spalte": i, "zeichen_1": a, "zeichen_2": b,
                       "score": value, "kumulativer_score": total})
    return result


def align(first, second, match=1, mismatch=-1, gap=-2):
    sequence(first, "DNA 1")
    sequence(second, "DNA 2")
    _scores(match, mismatch, gap)
    n, m = len(first), len(second)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i * gap
    for j in range(1, m + 1):
        dp[0][j] = j * gap
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            substitution = match if first[i - 1] == second[j - 1] else mismatch
            dp[i][j] = max(dp[i - 1][j - 1] + substitution,
                           dp[i - 1][j] + gap, dp[i][j - 1] + gap)
    i, j = n, m
    a, b, trace = [], [], [{"i": i, "j": j, "score": dp[i][j]}]
    while i or j:
        if i and j and dp[i][j] == dp[i - 1][j - 1] + (match if first[i - 1] == second[j - 1] else mismatch):
            a.append(first[i - 1])
            b.append(second[j - 1])
            i -= 1
            j -= 1
        elif i and dp[i][j] == dp[i - 1][j] + gap:
            a.append(first[i - 1])
            b.append("-")
            i -= 1
        else:
            a.append("-")
            b.append(second[j - 1])
            j -= 1
        trace.append({"i": i, "j": j, "score": dp[i][j]})
    a, b = "".join(reversed(a)), "".join(reversed(b))
    return {"eingabe": {"dna_1": first, "dna_2": second},
            "bewertung": {"match": match, "mismatch": mismatch, "luecke": gap},
            "score": dp[n][m], "alignment_1": a, "alignment_2": b,
            "dp_matrix": dp, "zeilen": "-" + first, "spalten": "-" + second,
            "tie_break": "diagonal, oben, links (beim Rückweg)",
            "traceback": trace, "alignment_spalten": _columns(a, b, match, mismatch, gap)}


def check_alignment(first, second, aligned_first, aligned_second, claimed_score=None,
                    match=1, mismatch=-1, gap=-2):
    """Fehlgeformte Vorschläge: ValueError; gültige, aber suboptimale: akzeptiert=False."""
    sequence(first, "DNA 1")
    sequence(second, "DNA 2")
    sequence(aligned_first, "Alignment 1", "ACGT-")
    sequence(aligned_second, "Alignment 2", "ACGT-")
    _scores(match, mismatch, gap)
    if claimed_score is not None and type(claimed_score) is not int:
        raise ValueError("Der behauptete Score muss eine ganze Zahl oder None sein.")
    if len(aligned_first) != len(aligned_second):
        raise ValueError("Alignment-Zeilen müssen gleich lang sein.")
    if aligned_first.replace("-", "") != first or aligned_second.replace("-", "") != second:
        raise ValueError("Nach Entfernen der Lücken müssen die Originalsequenzen entstehen.")
    if any(a == b == "-" for a, b in zip(aligned_first, aligned_second)):
        raise ValueError("Eine Alignment-Spalte darf nicht zwei Lücken enthalten.")
    columns = _columns(aligned_first, aligned_second, match, mismatch, gap)
    score = sum(c["score"] for c in columns)
    optimum = align(first, second, match, mismatch, gap)["score"]
    score_correct = claimed_score is None or claimed_score == score
    return {"alignment_1": aligned_first, "alignment_2": aligned_second,
            "originalsequenzen_korrekt": True, "keine_doppelten_luecken": True,
            "score": score, "behaupteter_score": claimed_score,
            "score_korrekt": score_correct, "optimaler_score": optimum,
            "optimal": score == optimum, "akzeptiert": score_correct and score == optimum,
            "alignment_spalten": columns}


def example():
    result = align(DNA_1, DNA_2, MATCH, MISMATCH, LUECKE)
    if VORSCHLAG is not None:
        if not isinstance(VORSCHLAG, (list, tuple)) or len(VORSCHLAG) != 2:
            raise ValueError("VORSCHLAG muss zwei Alignment-Zeilen enthalten oder None sein.")
        result["pruefung"] = check_alignment(DNA_1, DNA_2, *VORSCHLAG,
                                            BEHAUPTETER_SCORE, MATCH, MISMATCH, LUECKE)
    return result


def format_report(result):
    source, scoring = result["eingabe"], result["bewertung"]
    first, second = result["alignment_1"], result["alignment_2"]
    markers = "".join(" " if "-" in (a, b) else "|" if a == b else "."
                      for a, b in zip(first, second))
    lines = report_header("GLOBALES ALIGNMENT")
    lines += [f"DNA 1: {source['dna_1'] or '(leer)'}", f"DNA 2: {source['dna_2'] or '(leer)'}",
              f"Bewertung: Match {scoring['match']:+d}, Mismatch {scoring['mismatch']:+d}, Lücke {scoring['luecke']:+d}",
              "Lückenstrafe gilt auch an den Enden.", "", f"Optimaler Score: {result['score']}", "",
              f"  {first or '(leer)'}", f"  {markers}", f"  {second or '(leer)'}",
              "", "| = Match; . = Mismatch; - = Lücke", "", "SPALTENBEWERTUNG", "",
              table(["Spalte", "DNA 1", "DNA 2", "Beitrag", "Summe"],
                    [(s["spalte"], s["zeichen_1"], s["zeichen_2"], f"{s['score']:+d}", s["kumulativer_score"])
                     for s in result["alignment_spalten"]]), "",
              "DP-MATRIX (Zeilen: DNA 1; Spalten: DNA 2; ∅: leeres Präfix)", "",
              table(["", "∅"] + list(source["dna_2"]),
                    [[label] + row for label, row in zip(["∅"] + list(source["dna_1"]), result["dp_matrix"])]),
              "", "Rückweg: " + " → ".join(f"({s['i']},{s['j']})" for s in result["traceback"]),
              f"Bei Gleichstand: {result['tie_break']}"]
    if "pruefung" in result:
        check = result["pruefung"]
        lines += ["", "PRÜFUNG DES VORSCHLAGS", "", f"  {check['alignment_1'] or '(leer)'}",
                  f"  {check['alignment_2'] or '(leer)'}", "",
                  "Originalsequenzen korrekt; keine Spalten mit zwei Lücken.",
                  f"Berechneter Score: {check['score']}; optimaler Score: {check['optimaler_score']}"]
        if check["behaupteter_score"] is None:
            lines.append("Kein separater Score behauptet.")
        else:
            lines.append(f"Behaupteter Score: {check['behaupteter_score']} — " + ("korrekt" if check["score_korrekt"] else "falsch"))
        lines += ["Optimal: " + ("ja" if check["optimal"] else "nein"),
                  "Ergebnis: " + ("akzeptiert" if check["akzeptiert"] else "nicht akzeptiert")]
    return "\n".join(lines)


def present(result):
    present_result(result, AUSGABEFORMAT, format_report)


if __name__ == "__main__":
    run(example, presenter=present)

"""Exakte Motivsuche auf dem Eingabestrang, mit überlappenden Treffern."""

# ==================== AUFGABE HIER EINTRAGEN ====================
DNA = "ATATATA"
MOTIV = "ATA"
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# ===============================================================


if __package__:
    from ._common import sequence, run, present_result, table, report_header
else:
    from _common import sequence, run, present_result, table, report_header


def find_motif(dna, motif):
    sequence(dna, "DNA")
    sequence(motif, "Motiv", allow_empty=False)
    windows = [{"position": i + 1, "fenster": dna[i:i + len(motif)],
                "treffer": dna[i:i + len(motif)] == motif}
               for i in range(len(dna) - len(motif) + 1)]
    return {"eingabe": {"dna": dna, "motiv": motif},
            "positionen": [w["position"] for w in windows if w["treffer"]],
            "fenster": windows, "suchrichtung": "links nach rechts auf dem Eingabestrang"}


def format_report(result):
    source = result["eingabe"]
    lines = report_header("MOTIVSUCHE")
    lines += [f"DNA:   {source['dna'] or '(leer)'}", f"Motiv: {source['motiv']}", "",
              f"Treffer: {len(result['positionen'])}",
              "Startpositionen: " + (", ".join(map(str, result["positionen"])) or "keine ([])"),
              "", "GEPRÜFTE FENSTER", "",
              table(["Startposition", "Fenster", "Treffer"],
                    [(s["position"], s["fenster"], "ja" if s["treffer"] else "nein")
                     for s in result["fenster"]])]
    if not result["fenster"]:
        lines.append("Kein vollständiges Fenster: Die DNA ist kürzer als das Motiv.")
    lines += ["", "Positionen ab 1; Überlappungen berücksichtigt.",
              "Gesucht wird nur auf dem Eingabestrang, ohne Rückwärtskomplement."]
    return "\n".join(lines)


def present(result):
    present_result(result, AUSGABEFORMAT, format_report)


if __name__ == "__main__":
    run(lambda: find_motif(DNA, MOTIV), presenter=present)

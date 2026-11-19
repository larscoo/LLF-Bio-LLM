"""DNA → RNA; Ausgabe und strukturierte Ergebnisse mit Orientierung."""

# ==================== AUFGABE HIER EINTRAGEN ====================
DNA = "ATGCCA"
STRANGTYP = "codierend"  # "codierend" oder "matrize"
RICHTUNG = "5->3"       # "5->3" oder "3->5" entlang der Eingabe
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# ===============================================================


if __package__:
    from ._common import sequence, run, present_result, table, report_header
else:
    from _common import sequence, run, present_result, table, report_header


def transcribe(dna, strand, direction):
    sequence(dna, "DNA")
    if strand not in ("codierend", "matrize"):
        raise ValueError("Strangtyp muss 'codierend' oder 'matrize' sein.")
    if direction not in ("5->3", "3->5"):
        raise ValueError("Richtung muss '5->3' oder '3->5' sein.")
    target = "5->3" if strand == "codierend" else "3->5"
    reverse = direction != target
    oriented = dna[::-1] if reverse else dna
    rule = "T→U; A/C/G unverändert" if strand == "codierend" else "A→U, T→A, C→G, G→C (komplementär)"
    rna = oriented.replace("T", "U") if strand == "codierend" else oriented.translate(str.maketrans("ATCG", "UAGC"))
    return {
        "eingabe": {"dna": dna, "strangtyp": strand, "richtung": direction},
        "umgekehrt": reverse, "orientierte_dna": oriented,
        "verwendete_dna_richtung": target, "regel": rule,
        "basenschritte": [{"eingabeposition": len(dna) - i if reverse else i + 1,
                           "dna": base, "rna_position": i + 1, "rna": rna[i]}
                          for i, base in enumerate(oriented)],
        "rna": rna, "rna_richtung": "5->3",
    }


def format_report(result):
    source = result["eingabe"]
    lines = report_header("TRANSKRIPTION")
    lines += [f"DNA:        {source['dna'] or '(leer)'}",
              f"Strangtyp:  {source['strangtyp']}",
              f"Richtung:   {source['richtung']}", "",
              f"RNA (5′→3′): {result['rna'] or '(leer)'}", "",
              "VORGEHEN", "",
              "Reihenfolge umgekehrt: " + ("ja" if result["umgekehrt"] else "nein"),
              f"Verwendete DNA ({result['verwendete_dna_richtung']}): {result['orientierte_dna'] or '(leer)'}",
              f"Regel: {result['regel']}", "",
              table(["DNA-Position", "DNA-Base", "RNA-Position", "RNA-Base"],
                    [(s["eingabeposition"], s["dna"], s["rna_position"], s["rna"])
                     for s in result["basenschritte"]])]
    return "\n".join(lines)


def present(result):
    present_result(result, AUSGABEFORMAT, format_report)


if __name__ == "__main__":
    run(lambda: transcribe(DNA, STRANGTYP, RICHTUNG), presenter=present)

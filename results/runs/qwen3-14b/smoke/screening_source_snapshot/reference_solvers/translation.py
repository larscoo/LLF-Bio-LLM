"""RNA → Protein nach dem Standard-Code, ohne Startcodonsuche."""

# ==================== AUFGABE HIER EINTRAGEN ====================
RNA = "AUGGCUUUUUAA"  # immer 5'→3'
LESERASTER = 1        # 1, 2, 3: erste Codonbase an dieser Position (1-basiert)
UNVOLLSTAENDIG = "fehler"  # "fehler" oder "ignorieren"; nur vor einem Stopp relevant
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# ===============================================================


from itertools import product

if __package__:
    from ._common import sequence, run, present_result, table, report_header
else:
    from _common import sequence, run, present_result, table, report_header

# Standard-Code: Basenreihenfolge U,C,A,G für jede der drei Codonpositionen.
CODON_TABLE = dict(zip(("".join(c) for c in product("UCAG", repeat=3)),
                      "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"))


def translate(rna, frame=1, incomplete="fehler"):
    sequence(rna, "RNA", "ACGU")
    if type(frame) is not int or frame not in (1, 2, 3):
        raise ValueError("Leseraster muss eine ganze Zahl 1, 2 oder 3 sein.")
    if incomplete not in ("fehler", "ignorieren"):
        raise ValueError("Unvollständige Codons: 'fehler' oder 'ignorieren' wählen.")
    steps, protein = [], []
    stop, tail, after_stop = None, "", ""
    for start in range(frame - 1, len(rna), 3):
        codon = rna[start:start + 3]
        if len(codon) < 3:
            if incomplete == "fehler":
                raise ValueError(f"Unvollständiges Codon '{codon}' ab Position {start + 1}.")
            tail = codon
            break
        amino = CODON_TABLE[codon]
        steps.append({"position": start + 1, "codon": codon,
                      "aminosaeure": None if amino == "*" else amino, "stopp": amino == "*"})
        if amino == "*":
            stop = start + 1
            after_stop = rna[start + 3:]
            break
        protein.append(amino)
    return {"eingabe": {"rna": rna, "leseraster": frame, "unvollstaendig": incomplete},
            "uebersprungenes_praefix": rna[:frame - 1], "codons": steps,
            "protein": "".join(protein), "stopp_position": stop,
            "ignorierter_codonrest": tail, "rest_nach_stopp": after_stop}


def format_report(result):
    source = result["eingabe"]
    lines = report_header("TRANSLATION")
    lines += [f"RNA (5′→3′): {source['rna'] or '(leer)'}",
              f"Leseraster: {source['leseraster']} (erste Codonbase an dieser Position)",
              f"Unvollständige Codons: {source['unvollstaendig']}", "",
              f"Protein: {result['protein'] or '(leer)'}", "", "CODON-ZUORDNUNGEN", "",
              table(["Startposition", "Codon", "Zuordnung"],
                    [(s["position"], s["codon"], "Stopp" if s["stopp"] else s["aminosaeure"])
                     for s in result["codons"]]), ""]
    if not result["codons"]:
        lines.append("Keine vollständigen Codons im gewählten Leseraster.")
    if result["stopp_position"] is not None:
        lines.append(f"Abbruch beim Stoppcodon an Position {result['stopp_position']}; Stopp zählt nicht als Aminosäure.")
    else:
        lines.append("Kein Stoppcodon im verarbeiteten Bereich.")
    for key, label in [("uebersprungenes_praefix", "Übersprungenes Präfix"),
                       ("ignorierter_codonrest", "Ignorierter unvollständiger Codonrest"),
                       ("rest_nach_stopp", "Nicht übersetzter Rest nach Stopp")]:
        if result[key]:
            lines.append(f"{label}: {result[key]}")
    lines += ["", "Standard-Code; keine automatische Startcodonsuche."]
    return "\n".join(lines)


def present(result):
    present_result(result, AUSGABEFORMAT, format_report)


if __name__ == "__main__":
    run(lambda: translate(RNA, LESERASTER, UNVOLLSTAENDIG), presenter=present)

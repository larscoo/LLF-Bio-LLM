"""Hamming-Distanz zweier gleich langer DNA-Sequenzen."""

# ==================== AUFGABE HIER EINTRAGEN ====================
DNA_1 = "ACGTAC"
DNA_2 = "ATGTTC"
AUSGABEFORMAT = "text"  # "text" für lesbare Darstellung, "json" für Rohdaten
# ===============================================================


if __package__:
    from ._common import sequence, run, present_result, table, report_header
else:
    from _common import sequence, run, present_result, table, report_header


def hamming(first, second):
    sequence(first, "DNA 1")
    sequence(second, "DNA 2")
    if len(first) != len(second):
        raise ValueError("Die DNA-Sequenzen müssen gleich lang sein.")
    differences = [{"position": i, "base_1": a, "base_2": b}
                   for i, (a, b) in enumerate(zip(first, second), 1) if a != b]
    return {"eingabe": {"dna_1": first, "dna_2": second},
            "distanz": len(differences), "abweichungen": differences,
            "positionen": [item["position"] for item in differences]}


def format_report(result):
    source = result["eingabe"]
    first, second = source["dna_1"], source["dna_2"]
    markers = "".join("^" if a != b else " " for a, b in zip(first, second))
    lines = report_header("HAMMING-DISTANZ")
    lines += [f"DNA 1:  {first or '(leer)'}", f"DNA 2:  {second or '(leer)'}",
              f"        {markers}", "", f"Hamming-Distanz: {result['distanz']}",
              "Positionen: " + (", ".join(map(str, result["positionen"])) or "keine"), ""]
    if result["abweichungen"]:
        lines += ["ABWEICHUNGEN (^)", "",
                  table(["Position", "DNA 1", "DNA 2"],
                        [(s["position"], s["base_1"], s["base_2"]) for s in result["abweichungen"]])]
    else:
        lines.append("Die Sequenzen sind identisch; es gibt keine Abweichungen.")
    lines += ["", "Positionen werden ab 1 gezählt."]
    return "\n".join(lines)


def present(result):
    present_result(result, AUSGABEFORMAT, format_report)


if __name__ == "__main__":
    run(lambda: hamming(DNA_1, DNA_2), presenter=present)

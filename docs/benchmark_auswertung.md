# Lokale Benchmark-Auswertung

Die Auswertung vergleicht **gespeicherte strukturierte Antworten** mit den Referenz-Solvern. Sie benötigt Python ab 3.10 und ausschliesslich die Standardbibliothek. Es gibt keine LLM-Anbindung, keine Netzwerkaufrufe und kein automatisches Interpretieren von Freitext. Ein optionales Feld `erklaerung` wird aufbewahrt in der Eingabedatei, aber **nicht bewertet**. Eine korrekte Endantwort belegt keine korrekte natürlichsprachliche Erklärung.

## Sofort ausprobieren

Vom Repository-Hauptverzeichnis:

```sh
python3 benchmark/evaluate.py
```

Ohne Parameter werden [acht Beispielaufgaben](../benchmark/examples/aufgaben.json) und [zwei synthetische Antwortläufe](../benchmark/examples/antworten.json) ausgewertet. Diese Antworten sind von Hand erstellte Demonstrationen, **keine Resultate echter Modelle**. Der erste Lauf enthält ausschliesslich korrekte Antworten, darunter ein alternatives optimales Alignment. Im zweiten sind Fehler, fehlende Zwischenwerte und eine fehlende Antwort enthalten.

| Demonstration | Endantworten korrekt | Endantwort und Pflichtschritte korrekt | Pflichtschritte korrekt |
| --- | --- | --- | --- |
| `demo-korrekt` | 8/8 (100 %) | 8/8 (100 %) | 11/11 |
| `demo-mit-fehlern` | 4/8 (50 %) | 2/8 (25 %) | 7/11 |

Oben in [benchmark/evaluate.py](../benchmark/evaluate.py) lassen sich `AUFGABEN_DATEI`, `ANTWORTEN_DATEI`, `BERICHT_DATEI` und `AUSGABEFORMAT` einstellen. `BERICHT_DATEI=None` bedeutet: keine Datei schreiben. Alternativ:

```sh
python3 benchmark/evaluate.py --aufgaben benchmark/examples/aufgaben.json --antworten benchmark/examples/antworten.json --bericht auswertung.json
python3 -m benchmark.evaluate --format json
```

`--bericht` schreibt einen JSON-Bericht, unabhängig von der Konsolendarstellung. Eine vorhandene Berichtsdatei wird ersetzt; sie darf keine der Eingabedateien sein. Das Zielverzeichnis muss existieren. Standardmässig erscheint ein Textbericht mit Quoten, einer Ergebnistabelle je Lauf sowie Feldvergleichen bei Fehlern. Die JSON-Ausgabe enthält zusätzlich Auswertungen je Aufgabentyp, sämtliche Einzelprüfungen und SHA-256-Prüfsummen der beiden Eingabedateien sowie des Evaluators und der Solverdateien. Für Reproduzierbarkeit die Dateien zusammen mit dem Bericht archivieren; ein Hash allein ersetzt kein Archiv.

## Eigene Aufgaben und Antworten

Aufgaben und Antworten sind getrennte UTF-8-JSON-Dateien. Der Evaluator berechnet Referenzwerte ausschliesslich aus den Aufgaben. Eine Antwort kann weder die Eingabe noch die Bewertungsparameter ändern. Pflichtschritte werden **vor** dem Modellvergleich im Aufgabensatz festgelegt. Für einen fairen Vergleich erhalten alle Läufe denselben Aufgabensatz und dieselben Antwortvorgaben.

Minimale Aufgabendatei:

```json
{
  "version": 1,
  "aufgaben": [
    {
      "id": "hamm-1",
      "typ": "hamming",
      "eingabe": {"dna_1": "ACGTAC", "dna_2": "ATGTTC"},
      "pruefschritte": ["positionen"]
    }
  ]
}
```

Passende Antwortdatei:

```json
{
  "version": 1,
  "laeufe": [
    {
      "id": "modell-a-versuch-1",
      "modell": "Eigene Modellbezeichnung",
      "antworten": [
        {
          "aufgabe_id": "hamm-1",
          "antwort": {"distanz": 2},
          "zwischenschritte": {"positionen": [2, 5]},
          "erklaerung": "Optionaler unveränderter Originaltext, nicht automatisch bewertet."
        }
      ]
    }
  ]
}
```

Für weitere Modelle oder Wiederholungen weitere Einträge in `laeufe` mit eindeutiger Lauf-ID anlegen. Die Modellbezeichnung ist frei wählbar. Wiederholungen werden getrennt berichtet, nicht stillschweigend gemittelt. Alle Läufe werden gegen alle Aufgaben bewertet. Eine ausgelassene Aufgabe gilt als fehlende Antwort.

Die strukturierte Antwort muss aus einer gespeicherten Modellantwort stammen oder vom Modell bereits in diesem Format geliefert worden sein. Beim manuellen Übertragen keine falschen Werte korrigieren. Originalausgabe und Übertragung sollten für eine spätere Prüfung erhalten bleiben. Dieses Werkzeug extrahiert keine Felder aus beliebigem Fliesstext, Markdown-Codeblöcken oder rohen API-Antworten.

## Antwortvertrag der Aufgabentypen

Alle genannten Eingabefelder sind erforderlich. `pruefschritte` ist optional; ohne Liste gelten keine Zwischenwerte als Pflicht. Der Inhalt von `antwort` muss die unten aufgeführten Endantwortfelder enthalten. Die übrigen prüfbaren Felder gehören unter `zwischenschritte` und werden nur dann erwartet, wenn sie als Pflicht festgelegt oder zusätzlich eingereicht wurden.

| `typ` | Felder in `eingabe` | Felder in `antwort` | Erlaubte Felder in `zwischenschritte` |
| --- | --- | --- | --- |
| `transkription` | `dna`, `strangtyp`, `richtung` | `rna` | `orientierte_dna`, `verwendete_dna_richtung`, `umgekehrt`, `basenschritte` |
| `hamming` | `dna_1`, `dna_2` | `distanz` | `positionen`, `abweichungen` |
| `translation` | `rna`, `leseraster`, `unvollstaendig` | `protein` | `codons`, `stopp_position`, `uebersprungenes_praefix`, `ignorierter_codonrest`, `rest_nach_stopp` |
| `motivsuche` | `dna`, `motiv` | `positionen` | `fenster` |
| `alignment` | `dna_1`, `dna_2`, `match`, `mismatch`, `luecke` | `score`, `alignment_1`, `alignment_2` | `dp_matrix` |
| `phylo_distanz` | `newick`, `taxon_1`, `taxon_2` | `distanz` | `pfad_taxa`, `astlaengen`, `mrca_taxa` |
| `phylo_verwandtschaft` | `newick`, `a`, `b`, `c` | `naeher_mit` | `mrca_ab_taxa`, `mrca_ac_taxa` |

Die sechs biologischen Aufgabentypen werden also über sieben Kennungen abgebildet, da die Phylogenetik zwei Untertypen hat. Alle Sequenz-, Raster-, Orientierungs- und Scoring-Konventionen entsprechen der [Solver-Dokumentation](aufgabentypen_und_referenzsolver.md). Beispiele: `strangtyp="codierend"`, `richtung="5->3"`, `leseraster=1`, `unvollstaendig="fehler"`; Match 1, Mismatch −1, Lücke −2.

Strukturierte Sequenz-Zwischenwerte entsprechen den gleichnamigen Solverfeldern:

- `basenschritte`: Liste von Objekten mit `eingabeposition`, `dna`, `rna_position`, `rna`.
- `abweichungen`: Liste mit `position`, `base_1`, `base_2`.
- `codons`: Liste mit `position`, `codon`, `aminosaeure`, `stopp`. Stopp: `aminosaeure=null`, `stopp=true`.
- `fenster`: Liste mit `position`, `fenster`, `treffer`.
- `dp_matrix`: vollständige Liste von Zeilen einschliesslich Initialisierungszeile/-spalte.
- `stopp_position`: 1-basierte Startposition des Stopps oder `null`, wenn kein Stopp auftrat.

Es wird immer das ganze eingereichte Feld geprüft, nicht nur ein passender Ausschnitt. Listen sind grundsätzlich geordnet: Positionen aufsteigend, Codons in Leserichtung, Matrixzeilen in Sequenzreihenfolge. Zusätzliche oder doppelte Einträge gelten nicht als korrekt. Gross-/Kleinschreibung, Sequenzzeichen und Typen werden nicht stillschweigend normalisiert. Beispielsweise sind `2`, `2.0`, `"2"` und `true` für eine ganzzahlige Hamming-Antwort nicht austauschbar; nur `2` ist korrekt.

### Alternative Alignments

Für Alignments wird der Vorschlag mit `check_alignment()` geprüft: Originalsequenzen, keine Doppel-Lückenspalten, tatsächlicher Score und Optimalität. Jede optimale Lösung mit korrektem behauptetem Score wird akzeptiert. Für `AA` und `A` mit Standardbewertung sind sowohl `AA / A-` als auch `AA / -A` mit Score −1 korrekt.

Als Zwischenwert wird hier nur die DP-Matrix unterstützt. Ein anderer gültiger Traceback soll nicht wegen einer abweichenden Gleichstandsentscheidung als falsch bewertet werden. Unbekannte Felder wie ein zusätzlich eingereichter `traceback` werden daher nicht stillschweigend ignoriert, sondern als ungültiges Antwortformat gemeldet.

### Baumdistanzen und Vorfahren

Interne Knotennamen werden nicht als Bewertungsgrundlage verwendet. Stattdessen wird jeder Knoten durch die Menge seiner Nachfahrentaxa beschrieben. Die Reihenfolge der Namen innerhalb einer solchen Menge ist beliebig; Duplikate sind ungültig. Die Reihenfolge der Knoten entlang eines Pfades bleibt relevant: vom ersten zum zweiten abgefragten Taxon.

Für A→C im Baum `((A:2,B:2):3,C:5);`:

```json
{
  "antwort": {"distanz": 10},
  "zwischenschritte": {
    "pfad_taxa": [["A"], ["A", "B"], ["A", "B", "C"], ["C"]],
    "astlaengen": [2, 3, 5],
    "mrca_taxa": ["A", "B", "C"]
  }
}
```

`astlaengen` muss zum Pfad in derselben Richtung gehören. Für einen Verwandtschaftsvergleich ist `naeher_mit` der tatsächliche Taxonname von B oder C. `null` bedeutet gleiche Verwandtschaft bzw. anhand des vorgegebenen Baums nicht weiter aufgelöst. Ein fehlendes Feld ist nicht dasselbe wie `null`.

Nur Baumdistanzen und Astlängen werden numerisch mit `math.isclose(rel_tol=1e-12, abs_tol=1e-12)` verglichen; ganze und gebrochene JSON-Zahlen sind dort zulässig. Boolesche Werte und Zahlen als Text sind unzulässig. Die Toleranz ist Teil der Bewertungsregel und steht im Bericht; sie kann bei extrem kleinen Distanzen Unterschiede unter 1e-12 als gleich behandeln. Die Standard-Solvergrenzen, insbesondere explizite Astlängen für gewichtete Distanzen, bleiben bestehen.

## Kennzahlen und Fehlerbehandlung

Die Ergebnisse sind **deskriptive Prüfquoten**, keine statistisch abgesicherte Rangliste und keine Bewertung der Erklärungsqualität. Pro Lauf und Aufgabentyp werden ermittelt:

- **Endantwortquote:** Anzahl vollständig korrekter Endantworten geteilt durch die Anzahl aller Aufgaben. Jede Aufgabe hat gleiches Gewicht; beim Alignment müssen Score und Alignment gemeinsam korrekt sein.
- **Quote Endantwort + Pflichtschritte:** Anteil der Aufgaben mit korrekter Endantwort und sämtlichen im Aufgabensatz geforderten Zwischenfeldern.
- **Pflichtschritte:** Anzahl korrekter Pflichtfelder und deren Gesamtzahl. Ein Feld wie eine ganze Codonliste zählt als ein Schritt; es gibt keine Teilpunkte für einzelne Listeneinträge.
- **Optionale Schritte:** Zusätzlich eingereichte, erlaubte Zwischenfelder werden separat geprüft und gezählt. Sie verändern die beiden Hauptquoten nicht. Ein Fall kann daher bei falschem optionalem Schritt weiterhin den Status `korrekt` haben; das falsche Zusatzfeld bleibt sichtbar. Für verbindliche Bewertung muss das Feld vorab in `pruefschritte` stehen.

Alle Aufgaben bleiben im Nenner, auch bei fehlenden oder ungültigen Antworten. Die Gesamtquote ist ein Durchschnitt über Aufgaben, kein ungewichteter Durchschnitt der Typquoten. Aufgabenreiche Typen tragen entsprechend mehr zur Gesamtquote bei. Für ausgewogene Vergleiche die Verteilung der Typen kontrollieren oder die getrennten Typquoten betrachten.

Fallstatus:

| Status | Bedeutung |
| --- | --- |
| `korrekt` | Endantwort und alle Pflichtschritte sind korrekt. |
| `falsch` | Antwortdatensatz vorhanden, aber Endantwort oder mindestens ein Pflichtschritt falsch/fehlend. Auch strukturell unzulässige Alignment-Vorschläge fallen hierunter und erhalten eine Fehlermeldung. |
| `fehlend` | Kein Antwortdatensatz für diese Aufgabe. |
| `ungueltig` | Antwortdatensatz besitzt ein ungültiges Objektformat oder unbekannte Felder. Andere Aufgaben werden trotzdem ausgewertet. |

Falsche Feldtypen innerhalb bekannter Felder werden als falsche Antworten gewertet. Fehlende bekannte Antwortfelder werden einzeln als `fehlend` ausgewiesen. Ein ungültiger Datensatz zählt mit allen seinen Pflichtschritten als nicht korrekt.

Dagegen brechen ungültige Aufgaben, unbekannte/doppelte Aufgaben-IDs, doppelte Lauf-IDs und ungültige Dateistrukturen die gesamte Auswertung ab: Solche Fehler machen die Zuordnung oder die Referenzgrundlage unzuverlässig. Doppelte JSON-Schlüssel, `NaN`, `Infinity` und Zahlenüberläufe beim Einlesen werden zurückgewiesen.

Exit-Code 0 bedeutet: Auswertung erfolgreich durchgeführt, **auch wenn Antworten falsch waren**. Exit-Code 2 bedeutet Eingabe-/Dateifehler oder ungültige CLI-Argumente. Es wird kein Teilbericht geschrieben, wenn die Auswertung wegen ungültiger Daten abbricht.

## Python-Schnittstelle und Tests

```python
from benchmark.evaluate import evaluate, load_document

aufgaben, _ = load_document("benchmark/examples/aufgaben.json")
antworten, _ = load_document("benchmark/examples/antworten.json")
bericht = evaluate(aufgaben, antworten)
```

`evaluate()` nimmt bereits geladene JSON-Objekte an, führt keine Datei- oder Netzwerkzugriffe aus und verändert die Eingaben nicht. Dateiprüfsummen und Codeprüfsummen ergänzt der Programmeinstieg beim Aufruf über das Skript/CLI. Für externe JSON-Dateien den strikten Loader verwenden.

```sh
python3 -m unittest discover -s tests -v
```

Erfolgreich geprüft: **32 Testmethoden**, davon 10 für den Evaluator und 22 für die Solver und ihre Ausgaben. Evaluator-Tests prüfen handberechnete Demonstrationsquoten, fehlende Antworten im Nenner, Pflicht-/Zusatzschritte, unbeachteten Freitext, alternative und fehlerhafte Alignments, Zahlentypen, Distanz-Toleranzen, Geschwisterreihenfolge, Gleichstand bei Verwandtschaft, doppelte IDs/JSON-Schlüssel, ungültige Daten und einen tatsächlichen CLI-Aufruf mit JSON-Export.

| Nummer | Aufgabentyp | Eingabe / Beispielaufgabe | Erwartete Lösung | Berechnungs- oder Prüfverfahren | Python-Skript |
| --- | --- | --- | --- | --- | --- |
| 1 | Transkription | Codierende DNA, 5′-ATGCCA-3′ | RNA 5′-AUGCCA-3′ | Orientierung herstellen, T→U bzw. Matrize komplementieren | [transkription.py](../reference_solvers/transkription.py) |
| 2 | Hamming-Distanz | ACGTAC und ATGTTC | Distanz 2; Positionen 2, 5 | Ungleiche Basen an korrespondierenden Positionen zählen | [hamming.py](../reference_solvers/hamming.py) |
| 3 | Translation | AUGGCUUUUUAA, Leseraster 1 | MAF; Stopp bei UAA | Standard-Code, Codons ab vorgegebener Position bis zum ersten Stopp | [translation.py](../reference_solvers/translation.py) |
| 4 | Motivsuche | ATA in ATATATA | Positionen 1, 3, 5 | Jedes vollständige Fenster prüfen, einschliesslich Überlappungen | [motivsuche.py](../reference_solvers/motivsuche.py) |
| 5 | Globales Sequenzalignment | ACGT und AGT | ACGT / A-GT, Score 1 | Needleman–Wunsch; Vorschläge nach Struktur, Score und Optimalität prüfen | [alignment.py](../reference_solvers/alignment.py) |
| 6 | Phylogenetische Bauminterpretation und Baumdistanzen | `((A:2,B:2):3,C:5);` | d(A,B)=4; d(A,C)=10; A näher mit B verwandt | Astlängen auf Verbindungspfad summieren; jüngste gemeinsame Vorfahren vergleichen | [phylogenetik.py](../reference_solvers/phylogenetik.py) |

# Aufgabentypen und deterministische Referenz-Solver

## Zweck, Ausführung und gemeinsame Konventionen

Die sechs Solver berechnen Referenzantworten und strukturierte Zwischenwerte für einen Forschungsbenchmark. Sie können beispielsweise einzelne Basentransformationen, Codonzuordnungen, Alignment-Spalten oder einen behaupteten Baumpfad überprüfbar machen. **Damit werden beliebige natürlichsprachliche LLM-Erklärungen nicht vollständig automatisch bewertet.** Die Auswahl und Zuordnung prüfbarer Aussagen aus solchen Erklärungen bleibt eine gesonderte Aufgabe. Eine richtige Endantwort allein belegt keine richtige Erklärung.

GC-Gehalt gehört nicht zur Auswahl. Die Solver enthalten keine LLM-Aufrufe, Modelltests, Baumrekonstruktion oder UPGMA-Implementierung. Die separate [Datensatzpipeline](dataset_pipeline.md) nutzt diese Solver zur Erzeugung neuer Fragen und Referenzantworten; Erklärungen und deren Bewertung bleiben offen.

**Voraussetzung:** Python ab 3.10, ausschliesslich Standardbibliothek, keine Installation mit `pip` und kein Netzwerkzugriff erforderlich. Geprüft mit Python 3.12.15. Die Forschungsunterlagen in `Deliverables/` und `Literature/` bleiben unverändert.

1. Im gewünschten Skript den Bereich **„AUFGABE HIER EINTRAGEN“** am Dateianfang bearbeiten.
2. Das Skript mit `python3 reference_solvers/<skript>.py` aus dem Repository-Hauptverzeichnis starten. Ohne Änderungen läuft das eingebaute Beispiel.
3. Die Ausgabe enthält Eingabe, Endantwort und Zwischenwerte. Alle sechs Solver zeigen standardmässig lesbare Textberichte: Basen- und Codontabellen, markierte Unterschiede, Motivfenster, Alignment samt DP-Matrix bzw. Baumdarstellung mit Pfaden und Verwandtschaftserklärung. Mit `AUSGABEFORMAT="json"` im jeweiligen Aufgabenbereich lässt sich auf eingerücktes JSON zur automatischen Weiterverarbeitung umstellen. JSON-Ausgaben optional mit `> ergebnis.json` speichern. Die Rückgabewerte der Funktionen bleiben unabhängig vom Ausgabeformat strukturiert.

Alle sechs Skripte sind einzeln ausführbar; die benachbarte Datei `_common.py` muss vorhanden bleiben. Alternativ funktioniert z. B. `python3 -m reference_solvers.translation` vom Repository-Hauptverzeichnis. Beim Import entsteht keine Ausgabe.

Wiederverwendung ohne Prozessaufruf:

```python
from reference_solvers.hamming import hamming
from reference_solvers.alignment import check_alignment

result = hamming("ACGTAC", "ATGTTC")
assert result["distanz"] == 2
assert check_alignment("AA", "A", "AA", "A-", -1)["akzeptiert"]
```

Die öffentlichen Solver liefern `dict`-Ergebnisse mit Listen, Zeichenketten, Zahlen, booleschen Werten und `None` (JSON: `null`). Ausnahme: `parse_newick` liefert einen internen `Node`-Baum zur Wiederverwendung; `solve` liefert dessen serialisierbare Darstellung. Eingabefehler ergeben `ValueError` mit Beschreibung, bei direkter Skriptausführung eine Meldung `Ungültige Eingabe: …` und einen von null verschiedenen Exit-Code.

Sequenzen sind reine Zeichenketten in **Grossbuchstaben**, ohne Leerraum, FASTA-Header, Richtungsmarkierungen oder Lücken. DNA: `ACGT`, RNA: `ACGU`. Es gibt keine stille Bereinigung, Grossschreibung oder IUPAC-Mehrdeutigkeitsbehandlung. Auch ignorierte RNA-Präfixe und Bereiche hinter einem Stopp müssen gültige RNA enthalten. Leere Sequenzen sind als mathematische Randfälle erlaubt; ein Motiv muss nichtleer sein. Alle biologischen Positionsangaben beginnen bei **1**. DP-Koordinaten beginnen dagegen bei **0**, da sie Präfixlängen darstellen.

## 1. Transkription

**Kontext und Abgrenzung.** Gesucht ist die zur vorgegebenen DNA gehörende RNA-Sequenz. Der codierende Strang entspricht der RNA bis auf T/U; die Matrize ist dazu antiparallel und komplementär. Dies ist ein vereinfachtes Sequenzmodell ohne Introns, Spleissen, weitere RNA-Prozessierung oder Promotorerkennung. Die Aufgabenreferenz behandelt den codierenden Strang; unsere explizite Behandlung beider Strangtypen und Richtungen erweitert diese Aufgabe. [Rosalind RNA](https://rosalind.info/problems/rna/)

**Eingabe / Ausgabe.** `transcribe(dna, strand, direction)` verlangt `strand="codierend"` oder `"matrize"` und `direction="5->3"` oder `"3->5"` ausdrücklich. `direction` beschreibt die Richtung von links nach rechts in der eingegebenen Zeichenkette. `rna` ist stets 5′→3′. `orientierte_dna`, `verwendete_dna_richtung`, `umgekehrt` und `regel` erläutern die Transformation; `basenschritte` ordnet jeder ursprünglichen Eingabeposition eine RNA-Position und Base zu.

**Algorithmus und Konventionen.** Sei R die Umkehrung der Zeichenreihenfolge, U die Ersetzung T→U und K die Abbildung A→U, T→A, C→G, G→C:

| Eingabetyp | RNA in 5′→3′ |
| --- | --- |
| Codierend, 5′→3′ | U(DNA) |
| Codierend, 3′→5′ | U(R(DNA)) |
| Matrize, 3′→5′ | K(DNA) |
| Matrize, 5′→3′ | K(R(DNA)) |

Der codierende Strang wird also vor der Basenabbildung nach 5′→3′ orientiert, die Matrize nach 3′→5′. Laufzeit und Platz einschliesslich Zwischenschritten: O(n).

**Vollständig gelöstes Beispiel.** `DNA="ATGCCA"`, `STRANGTYP="codierend"`, `RICHTUNG="5->3"`: keine Umkehrung; A→A, T→U, G→G, C→C, C→C, A→A; RNA **AUGCCA** in 5′→3′. Dieselbe RNA entsteht aus der Matrize 3′-TACGGT-5′ oder 5′-TGGCAT-3′ und aus dem codierenden Strang 3′-ACCGTA-5′.

**Prüfbare Schritte.** Ob eine Umkehrung erforderlich war, welche ursprüngliche Base verwendet wurde, jede Basenabbildung und die endgültige Orientierung lassen sich getrennt vergleichen. Bei Umkehrung stammt RNA-Position i von DNA-Eingabeposition n−i+1.

```sh
python3 reference_solvers/transkription.py
```

**Grenzen / Fehlerfälle.** Falscher Strangtyp, unbekannte Richtungsangabe, RNA-Basen in DNA oder mehrdeutige Basen werden zurückgewiesen. Das blosse T→U-Ersetzen auf einer Matrize wäre falsch; eine Zeichenumkehrung ist noch keine Komplementierung. Leere DNA ergibt leere RNA.

## 2. Hamming-Distanz

**Kontext und Abgrenzung.** Die Hamming-Distanz zählt Basenunterschiede an korrespondierenden Positionen. Die Sequenzen werden bereits als gleich lang und positionsweise vergleichbar vorausgesetzt. Sie misst weder eine allgemeine Editierdistanz noch die tatsächliche historische Zahl von Mutationen. [Rosalind HAMM](https://rosalind.info/problems/hamm/)

**Eingabe / Ausgabe.** `hamming(first, second)` nimmt zwei lückenlose DNA-Zeichenketten gleicher Länge. Ergebnisfelder: `distanz`, `positionen` und `abweichungen` mit `position`, `base_1`, `base_2`; `eingabe` enthält beide Originale.

**Formel.** Für Länge n gilt d(s,t) = Σᵢ₌₁ⁿ 𝟙[sᵢ ≠ tᵢ]. Der Solver durchläuft jedes Basenpaar einmal und zählt die aufgelisteten Abweichungen. Laufzeit O(n), Ergebnisplatz O(k) für k Abweichungen.

**Vollständig gelöstes Beispiel.**

| Position | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| ACGTAC | A | C | G | T | A | C |
| ATGTTC | A | T | G | T | T | C |
| Beitrag zur Distanz | 0 | 1 | 0 | 0 | 1 | 0 |

Die Endantwort ist **2**, mit Abweichungen **2: C/T** und **5: A/T**. Prüfbar sind die einzelnen Basenpaare, ihre 1-basierten Positionen und `distanz == len(abweichungen)`.

```sh
python3 reference_solvers/hamming.py
```

**Grenzen / Fehlerfälle.** Ungleiche Längen oder Lücken werden abgelehnt und nicht durch Abschneiden oder Alignment korrigiert. Identische Sequenzen, einschliesslich zweier leerer Sequenzen, haben Distanz 0. Gleiche Länge allein belegt keine biologische Homologie.

## 3. Translation

**Kontext und Abgrenzung.** Codons einer RNA werden nach dem Standard-Genetischen-Code in Aminosäuren übersetzt. Die Ausgabe verwendet Einbuchstabencodes. Es gibt keine ORF- oder Startcodonsuche und keine Prüfung, ob ein biologisch vollständiges Protein entsteht. [Rosalind PROT](https://rosalind.info/problems/prot/)

Die Zuordnung ist der **Standard-Code, Tabelle 1**. Besondere Initiationsregeln werden nicht angewandt: Auch das erste Codon erhält seine normale Zuordnung. Organellenspezifische Codes, Selenocystein-Rekodierung und andere Sonderfälle sind ausgeschlossen. [NCBI: Standard Genetic Code](https://www.ncbi.nlm.nih.gov/Taxonomy/Utils/wprintgc.cgi#SG1)

**Eingabe / Ausgabe.** `translate(rna, frame=1, incomplete="fehler")` erwartet RNA in 5′→3′. `frame` ist eine ganze Zahl 1, 2 oder 3 und bezeichnet die **Position der ersten Base des ersten Codons**. Raster 2 überspringt genau eine Base, Raster 3 genau zwei; es wird nicht nach AUG gesucht. `protein` ist die Endantwort. `codons` enthält pro verarbeitetem vollständigem Codon `position`, `codon`, `aminosaeure` und `stopp`. Bei einem Stopp ist `aminosaeure=None`.

**Algorithmus und Restbehandlung.** Ab Position f werden Triplets f…f+2, f+3…f+5 usw. nachgeschlagen. UAA, UAG und UGA beenden die Übersetzung sofort; sie werden nicht ins Protein aufgenommen. Ohne Stopp werden alle vollständigen Codons übersetzt. Laufzeit und Platz O(n).

- `incomplete="fehler"` (Standard): Ein erreichter Rest von einer oder zwei Basen führt zu `ValueError`.
- `incomplete="ignorieren"`: Dieser Rest bleibt unübersetzt und steht in `ignorierter_codonrest`.
- Ein bereits gefundenes Stoppcodon beendet die Übersetzung vorher: Alles dahinter steht in `rest_nach_stopp`, auch wenn dieser Bereich keine durch drei teilbare Länge hat.
- `uebersprungenes_praefix` enthält die wegen des Rasters ausgelassenen Basen. Liegt die erste Codonposition hinter dem Sequenzende, gibt es keine Codons und das Protein ist leer.

**Vollständig gelöstes Beispiel.**

| Startposition | Codon | Zuordnung | Protein bisher |
| --- | --- | --- | --- |
| 1 | AUG | M, Methionin | M |
| 4 | GCU | A, Alanin | MA |
| 7 | UUU | F, Phenylalanin | MAF |
| 10 | UAA | Stopp | MAF |

`AUGGCUUUUUAA` mit Raster 1 ergibt **MAF**, `stopp_position=10`, kein Codonrest. Prüfschritte sind Rasterpositionen, Tripletzerlegung, Tabellenzuordnungen und Abbruch beim ersten Stopp. Zusätzlich: `AUGAC` löst standardmässig einen Fehler aus; mit `ignorieren` ergibt es M und den Rest AC. `UAAA` ergibt ein leeres Protein und den Rest A nach dem Stopp.

```sh
python3 reference_solvers/translation.py
```

**Grenzen / Fehlerfälle.** T statt U, mehrdeutige Zeichen, Raster ausserhalb 1–3 und unbekannte Restmodi sind ungültig. Es werden keine negativen Leseraster und keine Gegenstränge unterstützt. Ein fehlendes Start- oder Stoppcodon ist nach dieser Aufgabenabgrenzung kein Eingabefehler.

## 4. Motivsuche

**Kontext und Abgrenzung.** Gesucht sind alle exakten Vorkommen einer vorgegebenen kurzen DNA-Sequenz im angegebenen Strang. Ein Treffer allein sagt nichts über die biologische Funktion eines Motivs aus. [Rosalind SUBS](https://rosalind.info/problems/subs/)

**Eingabe / Ausgabe.** `find_motif(dna, motif)` verlangt ein nichtleeres DNA-Motiv. `positionen` enthält alle 1-basierten Startpositionen, aufsteigend sortiert; ohne Treffer ist es `[]`. `fenster` enthält für jede mögliche Startposition das untersuchte Teilstück und `treffer=True/False`.

**Algorithmus.** Für Motivlänge m und DNA-Länge n wird an jeder Position i von 1 bis n−m+1 geprüft, ob DNA[i…i+m−1] = Motiv. Die Schrittweite ist immer 1, auch nach einem Treffer. Überlappungen bleiben erhalten. Es gibt keine automatische Rückwärtskomplement-Suche. Positionen beziehen sich auf die Zeichenkette, wie sie eingegeben wurde. Laufzeit O(nm); aufgrund der bewusst ausgegebenen Fenster auch bis zu O(nm) Platz.

**Vollständig gelöstes Beispiel.** Für DNA `ATATATA` und Motiv `ATA` ergeben sich die Fenster 1: ATA ✓, 2: TAT ✗, 3: ATA ✓, 4: TAT ✗, 5: ATA ✓. Ergebnis: **[1, 3, 5]**. Die einzelnen Fenster, Trefferentscheidungen und die Vollständigkeit der Positionsliste sind prüfbar.

```sh
python3 reference_solvers/motivsuche.py
```

**Grenzen / Fehlerfälle.** Ein leeres Motiv wird abgelehnt. Ein längeres Motiv als die DNA oder eine leere DNA liefert keine Fenster und keine Treffer. Keine regulären Ausdrücke, Mehrdeutigkeitscodes, Mismatches oder Insertions-/Deletions-Toleranz. Beispiel ohne Treffer: TT in ACGT ergibt `[]`; ATG in CAT ebenfalls, obwohl das Rückwärtskomplement passen würde.

## 5. Globales Sequenzalignment

**Kontext und eigene Anpassung.** Zwei DNA-Sequenzen werden über ihre gesamte Länge ausgerichtet. Unser **eigenes vereinfachtes DNA-Bewertungsschema** ist Match +1, Mismatch −1 und jedes Lückenzeichen −2, auch an den Enden. Die Rosalind-Aufgabe GLOB behandelt dagegen Proteine mit BLOSUM62 und linearer Lückenstrafe −5. Unsere Beispiele sind daher keine direkten GLOB-Testfälle. [Rosalind GLOB](https://rosalind.info/problems/glob/)

**Eingabe / Ausgabe.** `align(first, second, match=1, mismatch=-1, gap=-2)` nimmt lückenlose DNA; Scores müssen ganze Zahlen sein und `gap <= 0`. Das Ergebnis enthält `score`, `alignment_1`, `alignment_2`, `dp_matrix`, `traceback` und `alignment_spalten`. Zeilen gehören zur ersten, Spalten zur zweiten Sequenz. `zeilen` und `spalten` geben Beschriftungen an; ihr anfängliches `-` steht für das leere Präfix. Die unveränderten Eingaben und das tatsächlich verwendete Bewertungsschema werden ebenfalls ausgegeben.

**Needleman–Wunsch.** D[i,j] ist der optimale Score für die Präfixe der Längen i und j. Mit Lückenwert g und Substitutionswert s(a,b) gilt:

```text
D[0,0] = 0
D[i,0] = i*g
D[0,j] = j*g
D[i,j] = max(
    D[i-1,j-1] + s(first[i-1], second[j-1]),
    D[i-1,j]   + g,
    D[i,j-1]   + g
)
```

Der optimale Gesamtscore steht in D[n,m]. Der Rückweg führt von (n,m) nach (0,0). Bei Gleichstand gilt strikt **diagonal vor oben vor links**. Diagonal verbraucht beide Basen, oben nur eine Base der ersten Sequenz (Lücke in der zweiten), links nur eine der zweiten. Diese Regel liefert reproduzierbar ein optimales Alignment, behauptet aber keine Eindeutigkeit. Laufzeit und DP-Platz O(nm), bei leeren Dimensionen O(n+m+1).

**Vollständig gelöstes Beispiel.** Für `ACGT` und `AGT` entsteht:

| D | ∅ | A | G | T |
| --- | ---: | ---: | ---: | ---: |
| ∅ | 0 | −2 | −4 | −6 |
| A | −2 | 1 | −1 | −3 |
| C | −4 | −1 | 0 | −2 |
| G | −6 | −3 | 0 | −1 |
| T | −8 | −5 | −2 | **1** |

Rückweg: (4,3) → (3,2) → (2,1) → (1,1) → (0,0).

```text
ACGT
A-GT
```

Spaltenbeiträge: A/A = +1, C/− = −2, G/G = +1, T/T = +1. Summe **1**. Prüfbar sind Initialisierung, einzelne DP-Zellen, jeder Rückwegschritt, Rekonstruktion der Originale und die Spaltensumme.

**Prüfung vorgeschlagener Alignments.**

```python
from reference_solvers.alignment import check_alignment

result = check_alignment("AA", "A", "AA", "A-", claimed_score=-1)
assert result["akzeptiert"]
```

`check_alignment(first, second, aligned_first, aligned_second, claimed_score=None, match=1, mismatch=-1, gap=-2)` prüft:

1. Erlaubte Zeichen und gleiche Länge der beiden Alignment-Zeilen.
2. Nach Entfernung von `-` exakt die jeweiligen Originalsequenzen.
3. Keine Spalte mit zwei Lücken.
4. Neuberechnung des Scores aus den Spalten; Gleichheit mit `claimed_score`, falls angegeben.
5. Gleichheit des berechneten Scores mit dem unabhängig vom Vorschlag ermittelten DP-Optimum.

Strukturfehler lösen `ValueError` aus. Ein strukturell gültiger Vorschlag mit falschem behauptetem Score oder suboptimalem Alignment liefert `akzeptiert=False` mit `score_korrekt`, `optimal`, dem berechneten und dem optimalen Score. `claimed_score=None` bedeutet, dass kein separater Score behauptet wurde; `score_korrekt=True` bedeutet dann nur, dass kein Widerspruch vorliegt. Zur Prüfung einer eingereichten Score-Antwort muss der Wert übergeben werden.

Für `AA` / `A` sind sowohl `AA` / `A-` als auch `AA` / `-A` optimal mit Score −1. Beide werden akzeptiert; der deterministische Solver gibt aufgrund der Rückwegregel `AA` / `-A` aus. Es findet **kein Vergleich ausschliesslich mit einer Alignment-Musterzeichenkette** statt.

```sh
python3 reference_solvers/alignment.py
```

Das eingebaute Beispiel führt auch die Prüfung von `VORSCHLAG` und `BEHAUPTETER_SCORE` aus; `VORSCHLAG=None` schaltet diese aus.

**Grenzen / Fehlerfälle.** Keine lokalen, semiglobalen oder affinen Alignments; keine BLOSUM-Matrix, freien Endlücken oder vorgegebenen Lücken in den Originalen. Leere Sequenzen sind erlaubt und werden vollständig mit Endlücken ausgerichtet. Volle DP-Matrix und ausführliche Ausgabe sind für kurze Benchmarkaufgaben gedacht; lange Sequenzen benötigen quadratischen Speicher.

## 6. Phylogenetische Bauminterpretation und Baumdistanzen

**Kontext und Abgrenzung.** Ein bereits vorgegebener gewurzelter Baum wird interpretiert, nicht rekonstruiert. Die gewichtete Entfernung ist die Summe der Astlängen auf dem eindeutigen Verbindungspfad. [Rosalind NKEW](https://rosalind.info/problems/nkew/)

Unsere Aufgabenvariante beschränkt Abfragen auf benannte Blätter (Taxa) und ergänzt einen topologischen Verwandtschaftsvergleich. **Astlängen sind Distanzeinheiten, nicht automatisch evolutionäre Zeit.** Der Baum wird als gewurzelt vorausgesetzt: Der äusserste Newick-Knoten ist die vorgegebene Wurzel. Aus einer blossen Newick-Zeichenkette wird keine biologisch richtige Wurzel geschätzt.

**Eingabe / Ausgabe.** `solve(newick, distance_pairs=(), relatedness=None)` nimmt eine Newick-Zeichenkette, eine Liste von Taxonpaaren und optional ein Tripel `(A, B, C)`. Es liefert `distanzen`, `verwandtschaft`, `knoten` und `wurzel` sowie die Eingaben. Zur Wiederverwendung:

```python
from reference_solvers.phylogenetik import parse_newick, distance, compare_relatedness

root = parse_newick("((A:2,B:2):3,C:5);")
assert distance(root, "A", "B")["distanz"] == 4
assert compare_relatedness(root, "A", "B", "C")["naeher_mit"] == "B"
```

**Newick-Konventionen.** Unterstützt werden ein Baum mit abschliessendem Semikolon, mindestens zwei Kinder je internem Knoten (auch Polytomien), optional benannte interne Knoten, Blattnamen, nichtnegative endliche Astlängen einschliesslich 0, Dezimalzahlen und Exponenten. Ein einzelnes benanntes Blatt ist ebenfalls zulässig. Einfach zitierte Namen erlauben Leerzeichen und Sonderzeichen; ein enthaltenes `'` wird als `''` geschrieben. Unzitierter Leerraum trennt Syntaxelemente; Unterstriche bleiben Unterstriche. Alle expliziten Knoten- und Taxonnamen müssen eindeutig sein.

Astlängen gehören jeweils zur Kante vom genannten Knoten zu seinem Elternknoten. Für **jede gewichtete Distanzabfrage werden explizite Längen an allen Nichtwurzelknoten des Baums verlangt**, auch ausserhalb des gerade untersuchten Pfads. Fehlende Längen werden nicht als 0 interpretiert. Für reine Topologie dürfen sie fehlen (`DISTANZPAARE=[]`). Eine optionale Länge am Wurzelknoten beschreibt keine Kante innerhalb des Baums und wird nicht summiert; `wurzelast_ignoriert` weist sie aus.

Unbenannte interne Knoten werden nach ihren lexikografisch sortierten Nachfahrentaxa geordnet und kollisionsfrei `__internal_1`, `__internal_2`, … genannt. Vorhandene Namen werden nicht überschrieben. Dadurch bleiben die Namen und Ergebnisse beim Vertauschen von Geschwisterästen gleich; eine Änderung des Taxonbestands kann die Nummerierung ändern.

**Untertyp 1: gewichtete Distanz.** Für Taxa x,y mit jüngstem gemeinsamen Vorfahren L gilt d(x,y) = Σ der Astlängen entlang x→L→y. Der Solver bildet die Vorfahrenketten, findet den ersten gemeinsamen Knoten und setzt den Pfad zusammen. `distance` gibt `distanz`, `pfad`, die gerichtete Auflistung der durchlaufenen `aeste` mit `von`, `nach`, `laenge` und `gemeinsamer_vorfahre` zurück. Gleiche Taxa sind hier erlaubt und haben Distanz 0.

**Untertyp 2: Verwandtschaft.** A, B, C müssen verschiedene vorhandene Taxa sein. Sei U = MRCA(A,B), V = MRCA(A,C), wobei MRCA der jüngste gemeinsame Vorfahre ist:

- Ist U ein echter Nachfahre von V, ist A näher mit B verwandt.
- Ist V ein echter Nachfahre von U, ist A näher mit C verwandt.
- Ist U = V, ergibt sich `naeher_mit=None` und `beziehung="gleich_nah_oder_nicht_aufgeloest"`. Die Baumtopologie unterscheidet dann die Verwandtschaft von A zu B und C nicht weiter. Dies kann bei einer Polytomie oder bei einer Schwestergruppe (B,C) zu A auftreten; es bedeutet nicht automatisch, dass der ganze Baum unaufgelöst ist.

Beide Vorfahren liegen auf derselben Wurzelkette von A. Entscheidend ist ihre **Vorfahrenbeziehung**, nicht Blattreihenfolge, Knotenzahl, numerische Tiefe oder gewichtete Distanz. Auch Null-Längen ändern die vorgegebene Topologie nicht. Zur Kontrolle werden `mrca_ab`, `mrca_ac` mit den jeweiligen Nachfahrentaxa und `vorfahren_a_blatt_bis_wurzel` ausgegeben.

**Vollständig gelöstes Beispiel.** In `((A:2,B:2):3,C:5);` heisst der gemeinsame Vorfahre von A,B `__internal_1`, die Wurzel `__internal_2`:

```text
__internal_2 (Wurzel)
├── 3 ── __internal_1
│        ├── 2 ── A
│        └── 2 ── B
└── 5 ── C
```

A→`__internal_1`→B verwendet 2+2 = **4**. A→`__internal_1`→`__internal_2`→C verwendet 2+3+5 = **10**. MRCA(A,B) ist `__internal_1`, ein echter Nachfahre von MRCA(A,C) = `__internal_2`; damit ist **A näher mit B verwandt**. Prüfbar sind alle Pfadknoten, Kantenlängen, Summen, gemeinsamen Vorfahren und deren Vorfahrenbeziehung.

Ein Gegenbeispiel zur Verwendung gewichteter Distanzen für Verwandtschaft ist `((A:1,B:100):0,C:1);`: d(A,B)=101 und d(A,C)=2, trotzdem bleibt A topologisch näher mit B verwandt. `(A,B,C);` und `(A,(B,C));` liefern für den Vergleich von A mit B oder C beide „gleich nah oder nicht weiter aufgelöst“.

```sh
python3 reference_solvers/phylogenetik.py
```

**Grenzen / Fehlerfälle.** Der dokumentierte Newick-Teilumfang ist bewusst begrenzt: keine Kommentare wie `[&R]`, Extended Newick, Netzwerke, unbenannten Blätter, unären inneren Knoten oder mehreren Bäume in einer Zeichenkette. Mehr als 200 Kanten Wurzeltiefe werden mit einer Fehlermeldung abgelehnt. Fehlende/mehrdeutige Namen, negative oder nichtendliche Längen, unbekannte Taxa und interne Knoten als Abfragetaxa werden zurückgewiesen. Keine UPGMA-, Rooting- oder molekulare-Uhr-Schätzung.

Längen werden als Python-`float` gespeichert und mit `math.fsum` summiert; Dezimalwerte unterliegen binärer Rundung. Bei späterer Bewertung solcher Zahlen eine dokumentierte Toleranz verwenden, z. B. `math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)` für übliche Grössenordnungen. Überlauf bei Längen oder Distanzen ist ein Fehler; extrem kleine Werte können wie üblich bei `float` unterlaufen. Interne IDs sind Hilfsnamen, keine zusätzlichen biologischen Aussagen. Eine Abfrage benötigt O(N+h) Zeit für N Knoten und Höhe h; gespeicherte Nachfahrenmengen können insgesamt O(N²) Platz beanspruchen.

## Validierung und Forschungsnutzung

Tests aus dem Repository-Hauptverzeichnis ausführen:

```sh
python3 -m unittest discover -s tests -v
```

Die Tests stehen in [tests/test_reference_solvers.py](../tests/test_reference_solvers.py). Erfolgreich ausgeführt: **22 Testmethoden**, einschliesslich aller sechs Skripte als tatsächlicher Subprozess mit eingebauten Beispielen und Prüfung ihrer Endantworten. Für alle Solver werden zusätzlich Text- und JSON-Ausgabe sowie Darstellungsrandfälle geprüft.

| Bereich | Prüfungen |
| --- | --- |
| Transkription | Vier Kombinationen aus Strangtyp/Richtung, Originalpositionen, leere DNA, ungültige Einstellungen und Zeichen |
| Hamming | Beispiel mit Basenpaaren, identische/komplett verschiedene/leere Sequenzen, ungleiche Länge |
| Translation | Beispiel, alle drei Raster, fehlendes AUG, alle drei Stopps, Rest nach Stopp, unvollständige Codons in beiden Modi, leere Eingabe, ungültige Einstellungen |
| Codontabelle | Alle 64 Codons gegen eine separat nach Aminosäuren gruppierte Standard-Code-Tabelle |
| Motivsuche | Überlappungen, kein Treffer, Motiv länger als DNA, leere DNA, leeres Motiv als Fehler, keine implizite Gegenstrangsuche |
| Alignment | Beispiel samt kompletter DP-Matrix, deterministischer Gleichstand, alternative optimale Vorschläge, falscher Score, suboptimaler Vorschlag, Strukturfehler |
| Unabhängiges Alignment-Orakel | Alle 225 Paare von Sequenzen der Längen 0–3 über A/C, jeweils drei Bewertungsschemata: **675 Fälle**. Vollständige Enumeration aller möglichen Alignments ohne DP, unabhängige Scoreberechnung und Prüfung aller alternativen Optima |
| Phylogenetik | Beispiel, vertauschte Geschwisteräste einschliesslich stabiler IDs/Pfade, Polytomien und gleiche Verwandtschaft, Topologie gegen irreführende Gewichte, fehlende/Null-Längen, ignorierter Wurzelast, unbekannte Taxa und fehlerhafte Syntax |
| Unabhängiges Baumdistanz-Orakel | Separat von Hand aufgebauter ungerichteter Graph; Floyd–Warshall statt Vorfahrenketten. Vergleich aller 16 geordneten Blattpaare, einschliesslich identischer Taxa, Dezimal- und Null-Längen |

Die erschöpfenden kleinen Alignmentfälle und das unabhängige Graphverfahren ergänzen konkrete Beispiele; sie sind keine formalen Beweise für beliebig grosse Eingaben. Für spätere Benchmarkauswertungen müssen die Eingabekonventionen und Bewertungsschemata zusammen mit den Ergebnissen gespeichert werden. Zwischenwerte sollten anhand ihrer Bedeutung geprüft werden: Ein anderer optimaler Alignment-Pfad oder anders benannte interne Baumknoten können dieselbe korrekte Lösung darstellen.

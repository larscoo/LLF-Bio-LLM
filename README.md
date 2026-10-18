# LLF-Bio-LLM

## Local LLM pilot (LM Studio or Ollama)

```sh
python3 -m llm_experiments.run --backend lmstudio --lmstudio-api native --base-url http://127.0.0.1:1234/v1 --mode smoke --model qwen/qwen3-8b --temperature 0 --thinking false
```

Collects seven answers with scientific explanations using the existing dataset
and answer evaluator. Use `--selection stratified` for 21 questions or
`--prepare-only` to save selection/configuration without HTTP requests. Explanations
remain unassessed; existing datasets and reference solvers are preserved.
LM Studio uses its native API by default, with request-level `reasoning: "off"`
for `--thinking false`. Response metadata checks for consistency with that control.
See [LM Studio setup and backend differences](docs/lmstudio_backend.md) or
[Ollama setup, result formats and resume](docs/local_llm_experiments.md).

## Generate a question-and-answer dataset

```sh
python3 -m dataset_pipeline.generate
```

Creates **140 new English questions and reference-solver answers** in
`datasets/pilot_v3/`: 20 per question type across all six solver families
(phylogenetics has distance and relatedness subtypes). The seed and sample size
are configurable. Existing output directories are never overwritten.

- `dataset.jsonl`: questions, inputs, gold answers, difficulty, rubric/evidence and null reference explanations.
- `questions.jsonl`: questions only, for future model runs without exposing answers.
- `tasks.json`: compatible inputs for the existing answer-only evaluator.
- `manifest.json`: generation settings, counts and source/data hashes.
- `rubrics.v1.1.json`: seven shared explanation catalogs, 46 criteria (21 RE, 25 VC).

Questions use original wording guided by Rosalind's input/output structure and
BioinformaticsBench's explicit response formats. Difficulty is a deterministic
heuristic; Rubric v1.1 defines explanation criteria and validates human annotation
records without automatically judging explanation text. Neither is empirically validated. No model calls or external
dependencies are needed. The original `datasets/pilot_v1/` is preserved, including
all 140 IDs, inputs and gold answers. Only translation question wording is clarified.

```sh
python3 -m dataset_pipeline.generate --seed 42 --per-type 50 --output datasets/pilot_350
```

See [generation, dataset schema, source mappings and validation](docs/dataset_pipeline.md).
See [exact difficulty rules](docs/difficulty_and_rubric.md) and
[Rubric v1.1 annotation guidelines and migration report](docs/rubric_v1.1_migration.md).
Historical v1.0 catalogs, datasets and experiment results remain unchanged.
Use `python3 -m dataset_pipeline.migrate_rubric --source datasets/pilot_v2 --output datasets/NEW_DIRECTORY --new-assessments`
to rebind an existing dataset safely; old criterion scores are never copied.

```sh
python3 -m dataset_pipeline.validate --run-tests --report docs/dataset_validation_v3.json
```

## Deterministische Referenz-Solver

Sechs Bioinformatik-Aufgabentypen mit eingebauten Beispielen, strukturierten
Ergebnissen und automatisierten Tests. Python ab 3.10; keine externen Abhängigkeiten.

Die Aufgabenvariablen im Bereich **AUFGABE HIER EINTRAGEN** des jeweiligen Skripts
ändern und das Skript starten, beispielsweise:

```sh
python3 reference_solvers/transkription.py
python3 reference_solvers/hamming.py
python3 reference_solvers/translation.py
python3 reference_solvers/motivsuche.py
python3 reference_solvers/alignment.py
python3 reference_solvers/phylogenetik.py
```

→ siehe: [Aufgab entypen, Konventionen, gelöste Beispiele und Prüfverfahren](docs/aufgabentypen_und_referenzsolver.md)

Alle Tests einschliesslich der sechs ausführbaren Beispiele:

```sh
python3 -m unittest discover -s tests -v
```

Die Solver prüfen Endantworten und strukturierte Zwischenwerte. Eine vollständige
automatische Bewertung beliebiger natürlichsprachlicher Erklärungen leisten sie nicht.

## Dateien und Funktionsweise

Die sechs Solver funktionieren nach demselben Prinzip: **Oben die Aufgabenvariablen
ändern, Datei starten, Ergebnis und Zwischenschritte erhalten.** Die
Berechnung steckt jeweils in Funktionen, die sich auch importieren lassen.

| Datei | Wie sie funktioniert |
| --- | --- |
| [transkription.py](reference_solvers/transkription.py) | Liest DNA, Strangtyp und Richtung. Dreht die Sequenz bei Bedarf um. Beim codierenden Strang ersetzt sie T durch U; bei der Matrize bildet sie die komplementären RNA-Basen. Ergebnis ist immer RNA in 5′→3′. |
| [hamming.py](reference_solvers/hamming.py) | Prüft, ob beide DNA-Sequenzen gleich lang sind. Vergleicht dann Position für Position und sammelt unterschiedliche Basenpaare. Die Anzahl dieser Unterschiede ist die Hamming-Distanz. |
| [translation.py](reference_solvers/translation.py) | Zerlegt RNA ab dem gewählten Leseraster in Dreiergruppen. Schlägt jedes Codon in der genetischen Codontabelle nach und baut die Aminosäuresequenz auf. Beim ersten Stoppcodon endet die Übersetzung. Unvollständige Codons verursachen je nach Einstellung einen Fehler oder werden protokolliert und ignoriert. |
| [motivsuche.py](reference_solvers/motivsuche.py) | Schiebt ein Fenster mit der Länge des Motivs jeweils eine Base weiter durch die DNA. Vergleicht jedes Fenster mit dem Motiv und speichert passende Startpositionen. Dadurch werden auch überlappende Treffer gefunden. |
| [alignment.py](reference_solvers/alignment.py) | Baut eine Needleman–Wunsch-Matrix auf: Jede Zelle enthält den besten Score für zwei Sequenzpräfixe. Ein Rückweg durch die Matrix erzeugt ein optimales Alignment. `check_alignment()` prüft zusätzlich eingereichte Alignments auf gültige Struktur, richtigen Score und Optimalität. |
| [phylogenetik.py](reference_solvers/phylogenetik.py) | Liest den Newick-Text in eine Baumstruktur mit Eltern- und Kindknoten ein. Für Distanzen findet es den Verbindungspfad und summiert dessen Astlängen. Für Verwandtschaft vergleicht es die jüngsten gemeinsamen Vorfahren – unabhängig von den Astlängen. |

Die unterstützenden Dateien:

| Datei | Aufgabe |
| --- | --- |
| [_common.py](reference_solvers/_common.py) | Gemeinsame Hilfsfunktionen: Sequenzalphabet prüfen, Texttabellen formatieren, Text-/JSON-Ausgabe auswählen und Eingabefehler verständlich melden. |
| [\_\_init\_\_.py](reference_solvers/__init__.py) | Kennzeichnet `reference_solvers` als Python-Paket; enthält selbst keine Berechnung. |
| [tests/test_reference_solvers.py](tests/test_reference_solvers.py) | Prüft Beispiele, Randfälle und ungültige Eingaben. Kontrolliert Alignments zusätzlich durch vollständiges Ausprobieren kleiner Fälle und Baumdistanzen mit einem separaten Graphverfahren. |
| [docs/aufgabentypen_und_referenzsolver.md](docs/aufgabentypen_und_referenzsolver.md) | Erklärt Aufgaben, Annahmen, Algorithmen, Beispiele, Ausgabeformate und Grenzen ausführlich. |

### Lesbare Ausgabe und JSON

Alle sechs Skripte zeigen standardmässig lesbare Textberichte mit Eingabe,
Endantwort und den wesentlichen Zwischenschritten:

- Transkription: Orientierung, Transformationsregel und Basenzuordnungen.
- Hamming-Distanz: markierte Abweichungen und eine Tabelle der Basenpaare.
- Translation: Codontabelle mit Zuordnungen, Stopp und gegebenenfalls Resten.
- Motivsuche: Trefferpositionen und geprüfte Fenster.
- Alignment: ausgerichtete Sequenzen, Spaltenbewertung, DP-Matrix und Vorschlagsprüfung.
- Phylogenetik: Baumdarstellung, Verbindungspfade und Verwandtschaftserklärung.

JSON dient der automatischen Benchmark-Auswertung:
Programme können Endantworten und Zwischenwerte damit direkt einlesen,
speichern und vergleichen. Die Textberichte erleichtern das Prüfen von Hand.

### Baumdarstellung

`phylogenetik.py` zeigt standardmässig einen Baum, die Distanzrechnungen mit
Verbindungspfaden und eine verständliche Erklärung der Verwandtschaft.
Interne Knoten erhalten in der Darstellung kurze Bezeichnungen wie `V1` und `V2`;
die Zuordnung zu den ursprünglichen Knotennamen steht unter dem Baum.

Im Aufgabenbereich jedes Skripts lässt sich mit `AUSGABEFORMAT = "json"` wieder die vollständige
JSON-Ausgabe einschalten. Der Standard ist `AUSGABEFORMAT = "text"`.
Alle Berechnungsfunktionen liefern unabhängig vom Ausgabeformat weiterhin strukturierte Ergebnisse.

## Gespeicherte Benchmark-Antworten auswerten

Die lokale Auswertung vergleicht strukturierte Antworten mit den Referenz-Solvern.
Sie berichtet korrekte Endantworten und vorab festgelegte Pflichtschritte getrennt.
Fehlende Antworten bleiben im Nenner; alternative optimale Alignments werden akzeptiert.
Es werden keine Modelle aufgerufen und keine Freitext-Erklärungen automatisch bewertet.

```sh
python3 benchmark/evaluate.py
python3 benchmark/evaluate.py --aufgaben benchmark/examples/aufgaben.json --antworten benchmark/examples/antworten.json --bericht auswertung.json
```

Ohne Parameter laufen acht Beispielaufgaben mit zwei **synthetischen Antwortläufen**;
diese sind keine echten Modellergebnisse. Eigene Dateien lassen sich oben im Skript
oder über die CLI-Parameter einstellen.

| Datei | Aufgabe |
| --- | --- |
| [benchmark/evaluate.py](benchmark/evaluate.py) | Berechnet Referenzen, prüft Antworten und Zwischenwerte und erstellt Text-/JSON-Berichte. |
| [benchmark/examples/aufgaben.json](benchmark/examples/aufgaben.json) | Acht kleine Aufgaben mit Eingaben und vorab festgelegten Pflichtschritten. |
| [benchmark/examples/antworten.json](benchmark/examples/antworten.json) | Ein korrektes und ein absichtlich fehlerhaftes synthetisches Antwortbeispiel. |
| [tests/test_benchmark.py](tests/test_benchmark.py) | Prüft Bewertungsregeln, Fehlerfälle und den JSON-Export. |
| [docs/benchmark_auswertung.md](docs/benchmark_auswertung.md) | Dateiformate, erlaubte Antwortfelder, Kennzahlen, Grenzen und Anleitung für eigene Läufe. |

### Einheitliches Antwortformat für verschiedene LLMs

Für spätere Modelltests kann jedem LLM dieselbe Aufgabe mit der Anweisung gegeben
werden: **„Antworte ausschliesslich mit einem JSON-Objekt im vorgegebenen Schema,
ohne Markdown-Codeblock oder zusätzlichen Text.“** Die verlangten Felder und
Zwischenwerte müssen vor den Tests festgelegt und allen Modellen gleich vorgegeben
werden. Die tatsächlich bewerteten Pflichtschritte stehen in `pruefschritte` der
Aufgabendatei.

Eine ausgefüllte Beispielantwort für die Hamming-Aufgabe sieht so aus (die
Lösungswerte werden dem Modell natürlich nicht vorgegeben):

```json
{
  "aufgabe_id": "hamm-1",
  "antwort": {
    "distanz": 2
  },
  "zwischenschritte": {
    "positionen": [2, 5]
  },
  "erklaerung": "Die Sequenzen unterscheiden sich an Position 2 und 5."
}
```

Das LLM liefert den Antworttext. Dieser kann zunächst manuell und später durch
ein Testprogramm gespeichert werden. Eine automatische LLM-Anbindung ist noch
nicht implementiert. Das einzelne Antwortobjekt wird in die Liste `antworten`
eines Laufs innerhalb der Antwortdatei eingetragen; das vollständige Dateiformat
zeigt die [Anleitung](docs/benchmark_auswertung.md#eigene-aufgaben-und-antworten).
Die Werte beim Übertragen unverändert übernehmen und die Originalausgabe aufbewahren.

### Mehrere Antworten zur gleichen Aufgabe

Das Skript unterstützt verschiedene Modelle und wiederholte Versuche durch
getrennte Einträge in `laeufe`, beispielsweise mit diesen Lauf-IDs:

- `modell-a-versuch-1`
- `modell-b-versuch-1`
- `modell-a-versuch-2`

Alle Läufe verwenden dieselbe Aufgaben-ID, etwa `hamm-1`, und werden gegen dieselbe
Referenz geprüft. **Pro Lauf darf jede Aufgabe nur einmal vorkommen.** Weitere
Antworten desselben Modells benötigen eigene Lauf-IDs. Das Feld `modell` bezeichnet
das verwendete Modell; die Lauf-ID identifiziert den jeweiligen Versuch.
Die Auswertung berichtet jeden Lauf separat sowie Ergebnisse je Aufgabentyp.

Auch unterschiedliche korrekte Lösungen werden berücksichtigt: Alternative
optimale Alignments werden akzeptiert. Bei Baumvorfahren ist die Reihenfolge der
genannten Nachfahrentaxa unerheblich. Andere Felder müssen den dokumentierten
Konventionen entsprechen, beispielsweise Motivpositionen in aufsteigender Reihenfolge.

Bewertet werden die strukturierten Antworten und Zwischenwerte. Das freie Feld
`erklaerung` wird **nicht automatisch bewertet**; aus einer korrekten Endantwort
lässt sich deshalb keine korrekte natürlichsprachliche Erklärung ableiten.

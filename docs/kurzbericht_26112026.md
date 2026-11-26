**Was ich heute umgesetzt habe:**


- Sechs isolierte und verblindete Review-Packages für die LLM-as-a-Judge Evaluation erstellt.
- Judge-Konfiguration festgelegt: Judge A = GPT-6.2 Sol (High), Judge B = GPT-6.2 Astra (High).
- Beide technischen Smoke Tests erfolgreich durchgeführt (14 Reviews, keine Validierungsfehler).
- Trusted Import, Wiederaufnahme unterbrochener Reviews, deterministische Aggregation und Excel-ready Export erfolgreich überprüft.
- Alle sechs Main-Packages erneut validiert. Sämtliche 278 automatisierten Tests bestanden.

Damit ist die technische Infrastruktur bereit. Es bestehen keine offenen Implementierungsblocker. Der direkte Import in die Excel-Master-Workbooks wurde allerdings noch nicht getestet.

**Nächste Schritte:**

1. Human Validation Sample verbindlich festlegen (10 % oder 15 %).
2. Finale Experimentkonfiguration inklusive Judge-Zuordnung, Ausführungsumgebung und Blinding bestätigen.
3. Experimental Freeze durchführen.
4. Main LLM Evaluation und unabhängige Human Evaluation starten.
5. Anschliessend Disagreement Reviews, Meta-Evaluation und wissenschaftliche Auswertung durchführen.

**Wie startet man einen Main Run?**

1. Das entsprechende Package unter `results/reviews/rubric_v2_standalone_v1_1/` auswählen (`judge_a` bzw. `judge_b`, jeweils `candidate_01` bis `candidate_03`).
2. Das einzelne Package in einen isolierten Arbeitsordner ausserhalb des Hauptrepositories kopieren.
3. Ein neues, unabhängiges Projekt in der vorgesehenen Ausführungsumgebung erstellen und ausschliesslich diesen Ordner bereitstellen.
4. Das entsprechende Judge-Modell mit Reasoning Effort High auswählen, Memory und Custom Instructions deaktivieren, externe Zugriffe ausschliessen und die tatsächliche Session-Konfiguration dokumentieren.
5. Den vorbereiteten Initial Prompt unter `results/reviews/` verwenden und die Evaluation starten. Die Verarbeitung erfolgt in Batches von 10.
6. Nach Abschluss die vollständigen Review Outputs ins Hauptrepository zurückführen und den Trusted Import, die Aggregation und den Excel-ready Export durchführen.

Insgesamt sind sechs unabhängige Main Runs mit zusammen 704 Reviews vorgesehen.

Der ausführliche technische Prüfbericht befindet sich unter `results/reports/smoke_final_acceptance/`.
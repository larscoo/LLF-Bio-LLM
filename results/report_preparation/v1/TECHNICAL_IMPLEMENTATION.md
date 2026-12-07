# Technical implementation and reproduction

The package includes a current [source snapshot](materials/code), the 140-task dataset, deterministic reference evidence, public responses, privacy-preserving independent/final assessment exports, exact prompts and verified analysis outputs. Source collection preserves bytes and source SHA256 values; current code is distinguished from historical executed code hashes in each generation configuration. The Git revision and uncommitted state are recorded in manifest.json, not treated as a fully clean experiment commit.

The dataset_pipeline modules generate inputs, render questions, compute solver answers, assign heuristic difficulty and validate datasets. reference_solvers implements the six deterministic solver families; benchmark/evaluate.py and the existing inference evaluation adapters score final answers. llm_experiments separates task selection, request configuration, backends (Ollama and historical LM Studio), strict response/schema processing, stored provenance and scientific review preparation. Candidate generation is distinct from explanation judging. The final Mercury inference uses Ollama native chat with model digest pinning and schema output; historical LM Studio smoke behavior is not the final inference environment.

Standalone review modules build isolated frozen assignments and scientific reference companions; runtime validators, handoff/preflight and trusted import retain original assessments/receipts with duplicate protection. Human workbook modules preserve OOXML/VBA/layout and enforce input immutability; the native adapter recognizes permitted Excel serialization without weakening scientific field checks. Human Contract v1.1 is a separate explicitly authorized documentation amendment, not a change to scientific criteria. Consolidation preserves independent reviews; review_adjudication applies the authorized response-level priority policy. Master XLSM files are secondary reconciliation, not the primary analysis source.

The analysis_* modules verify frozen checksums/populations, calculate approved metrics and bootstrap uncertainty, verify key numbers independently, and write tables/figures. The existing scientific functions are reused; the documented validated catalogue cache changes neither frozen source nor formulas. Reproduction is deterministic under pinned software; preserved results include all plotting data and percentile diagnostics. The analysis receipt records **20 targeted and 429 complete repository regression tests passed**, 1,088 independent numerical checks, unchanged frozen inputs, and 85 byte-identical scientific files in a fresh process. These are existing verified results, not newly run tests during documentation packaging.

## Dependencies and commands

Generation/reference/inference orchestration requires Python 3.10+ and standard library; final recorded candidate runs used Python 3.13.13 and Ollama 0.40.15. Analysis used Python 3.12.16, NumPy 2.5.5, Matplotlib 3.10.8 and openpyxl 3.1.5. Human/judge XLSX preparation also uses the bundled Node artifact runtime; native macro execution/acceptance requires Microsoft Excel. Model weights, Ollama binaries, the proprietary desktop runtime and native Excel are not bundled. The literature inventory tool additionally uses pypdf for local bibliographic extraction.

From a complete repository checkout with the frozen evidence present, previously documented commands are:

```sh
python3 -m dataset_pipeline.generate --seed 42 --per-type 20 --output datasets/report_reproduction
python3 -m dataset_pipeline.validate --dataset datasets/report_reproduction
python3 -m unittest discover -s tests -v
python3 -m llm_experiments.review_consolidation verify
python3 -m llm_experiments.scientific_analysis --output results/analysis/report_reproduction
```

These commands are provided as references and were **not executed** for this packaging task. Choose fresh paths; never overwrite frozen data. Generation under a different Python/source version may differ; use the original content hashes and recorded source versions. Current default generation is not guaranteed byte-equivalent to historical pilot_v3 migration. No model-generation command is needed to write the report; exact historical configurations and campaign guides are included as evidence.

The ZIP is portable for **scientific writing**, with all required result tables, figures, scientific text/evidence and source code. It is not a byte-complete forensic mirror of all 1,530 frozen bindings: original raw API/hidden reasoning, private human mappings, master workbooks, transport archives and personal screenshot/chat evidence are intentionally omitted. Full-checkout integrity/import commands depend on that external frozen archive. Their absence is explicit in the source inventory; do not claim the writing ZIP alone can pass the original full-freeze gate. Machine-readable public/scientific views retain the original task/answer/explanation/rating values and source links, while removing reviewer names/opaque human IDs. The finalized mappings remain privately preserved in the repository.

Original copied documentation retains historical relative links and pending statements. Consult the package source inventory for local equivalents and the final freeze/report for current status. New guide links resolve within this package. No source code, datum, statistical method or workbook was changed by collection.

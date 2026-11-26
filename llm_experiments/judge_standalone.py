"""Build frozen isolated Codex review packages. No inference or scientific ratings.

Only derived artifacts under a fresh output directory are created. Original
datasets, inference results, the authoritative prompt/template and master review
workbooks remain read-only.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from dataset_pipeline import rubric_v20 as rubric
from . import judge
from .judge_reference import export_references, REFERENCE_SCHEMA_VERSION, SOLVER_FILES
from . import judge_review_runtime as runtime
from .review_workbooks import discover, source_pairs
from .selection import load_dataset
from .judge_eligibility import POLICY_VERSION, eligibility_record, inventory_summary, filter_validation_sample

ROOT = Path(__file__).resolve().parents[1]
INFRASTRUCTURE_VERSION = "1.1"
CONFIG = Path(__file__).with_name("judge_standalone_config.v1.1.json")
PROMPT = Path(__file__).with_name("prompts") / "Scientific Evaluation Prompt — Rubric v2.txt"
OPERATIONS = Path(__file__).with_name("prompts") / "standalone_review_instructions.md"


def select_sources(models, root=ROOT):
    """Select by verified campaign metadata and recorded model, not path labels."""
    included, excluded = discover(root); by_model = defaultdict(list)
    for experiment in included:
        pairs, hashes = source_pairs(experiment, root)
        recorded = {r.get("model") for t, r in pairs}
        if len(recorded) != 1:
            raise ValueError("Full experiment contains mixed candidate models")
        by_model[next(iter(recorded))].append((experiment, pairs, hashes))
    result = []
    for model in models:
        eligible = by_model[model]
        if len(eligible) != 1:
            raise ValueError(f"Ambiguous or missing full run for {model}: {[e[0]['experiment_id'] for e in eligible]}")
        experiment, pairs, hashes = eligible[0]
        result.append({"model": model, "experiment": experiment, "pairs": pairs, "source_sha256": hashes})
    return result, excluded


def master_workbook(source, root=ROOT):
    """Join stored workbook cells to original run records; never read ratings into inputs."""
    expected = {t["id"]: (t, r) for t, r in source["pairs"]}
    matches = []
    for path in (Path(root) / source["experiment"]["directory"]).glob("*.xlsm"):
        sheets = rubric.workbook_source(path)
        if "Aufgaben & Antworten" not in sheets:
            continue
        cells = sheets["Aufgaben & Antworten"]["cells"]
        rows = {int(a[1:]): v for a, v in cells.items() if re.fullmatch(r"B[0-9]+", a) and a != "B1" and v}
        if len(rows) != 140 or set(rows.values()) != set(expected) or len(set(rows.values())) != len(rows):
            continue
        for row, ident in rows.items():
            task, response = expected[ident]
            correct = response.get("answer_correct")
            if type(correct) not in (bool, type(None)):
                raise ValueError("Unexpected stored answer correctness")
            values = {"A": task["task_type"], "D": task["question"], "E": response.get("explanation") or "",
                      "F": "correct" if correct is True else "incorrect" if correct is False else "",
                      "O": response["model"]}
            if any(cells.get(col + str(row), "") != v for col, v in values.items()):
                raise ValueError("Master/run value mismatch: " + str(path) + " " + ident)
        matches.append(path)
    if len(matches) != 1:
        raise ValueError("Master workbook is ambiguous or missing: " + source["experiment"]["experiment_id"])
    return matches[0]


def nested_sample(tasks, seed):
    """One seeded shuffled ordering per category; independent of any outcome."""
    rng = random.Random(seed); order = {}; subsets = {"10_percent": [], "15_percent": []}
    for kind in rubric.TASKS:
        ids = sorted(t["id"] for t in tasks if t["task_type"] == kind)
        if len(ids) != 20 or len(set(ids)) != 20:
            raise ValueError("Sampling requires twenty unique tasks per category")
        rng.shuffle(ids); order[kind] = ids
        subsets["10_percent"].extend(ids[:2]); subsets["15_percent"].extend(ids[:3])
    return {"algorithm_version": "matched-stratified-nested-1.0",
            "algorithm": "Python random.Random(seed); fixed rubric task order; sort full IDs, then shuffle each category once; take prefixes 2 and 3. Selection uses task ID/type only.",
            "seed": seed, "randomized_order_by_task_type": order, "subsets": subsets,
            "expected_counts": {"10_percent": {"task_ids": 14, "candidate_explanations": 42, "reviews_per_human": 42},
                                "15_percent": {"task_ids": 21, "candidate_explanations": 63, "reviews_per_human": 63}},
            "chosen_subset": None, "disagreement_selection": "Not generated; keep separate after independent reviews"}


def standalone_catalog(catalog):
    """Scientific definitions only; omit historical pilot/candidate provenance."""
    keep = ("version", "catalogs", "applicability_conditions", "statuses", "annotation_contract", "criterion_counts", "aggregation_basis")
    value = {k: deepcopy(catalog[k]) for k in keep}
    value["source"] = {"authority": "Frozen extraction from authoritative Rubric v2.0 workbook", "sha256": catalog["source"]["sha256"]}
    value["methodology"] = [deepcopy(m) for m in catalog["methodology"] if m["source_cell"] in judge.JUDGE_METHODOLOGY_CELLS]
    return value


def transcription_audit(catalog, records):
    """Report source semantics without changing or inventing a criterion."""
    criteria = {c["id"]: c for c in catalog["catalogs"]["transkription"]["criteria"]}
    supported = (all(criteria[k]["applicability"] == "always" for k in ("RE-T2", "RE-T3", "VC-T2"))
        and all(all(term in criteria[k]["description"].casefold() for term in ("template", "coding")) for k in ("RE-T2", "RE-T3", "VC-T2")))
    strata = Counter((r["input"]["strangtyp"], r["input"]["richtung"]) for r in records if r["task_type"] == "transkription")
    return {"both_strand_types_and_orientations_explicitly_supported": supported,
        "strata": [{"strand": k[0], "orientation": k[1], "tasks": n} for k, n in sorted(strata.items())],
        "criteria_preserved_verbatim": True, "existing_solver_and_features_support_all_four_cases": True,
        "issue": None if supported else "RE-T2/RE-T3 always require template-based reasoning on coding-strand tasks; VC-T2 excludes coding-strand mappings. Pending authoritative revision; do not reinterpret."}


def methodology_text(catalog):
    parts = ["# Authoritative Rubric v2.0 methodology", "",
             "Verbatim scientific methodology cells from the frozen authoritative workbook follow. Historical pilot provenance and analysis-only metric text are not evaluation inputs.", ""]
    for method in catalog["methodology"]:
        parts.extend(["## " + method["topic"] + " (" + method["source_cell"] + ")", "", method["text"], ""])
    audit = transcription_audit(catalog, [])
    if audit["issue"]:
        parts.extend(["## Documented source conflict — no reinterpretation", "", audit["issue"],
            "If this conflict prevents a reliable criterion assessment, follow the authoritative prompt's unresolved-assessment and rubric-conflict provisions.", ""])
    parts.extend([
        "The workbook's generic Not applicable cell is interpreted together with the unchanged authoritative scientific prompt, which explicitly restricts explanation-dependent claim absence to VC. Missing RE content never makes an applicable RE inapplicable.", ""])
    return "\n".join(parts)


def check_xlsx(path, candidates, forbidden_terms=()):
    """Inspect all stored parts, not merely the visible sheet, for leakage."""
    sheets = rubric.workbook_source(path)
    if set(sheets) != {"Review inputs"} or sheets["Review inputs"]["state"] != "visible":
        raise ValueError("Unexpected or hidden input sheet")
    sheet = sheets["Review inputs"]
    if sheet["formulas"]:
        raise ValueError("Blinded input must be values-only")
    expected = {"A1": "Task ID", "B1": "Task category", "C1": "Original question",
                "D1": "Complete input (JSON)", "E1": "Original public explanation"}
    for n, r in enumerate(candidates, 2):
        expected.update({"A"+str(n): r["task_id"], "B"+str(n): r["task_type"], "C"+str(n): r["question"],
                         "E"+str(n): r["explanation"] or ""})
        if runtime.strict_json(sheet["cells"]["D"+str(n)]) != r["input"]:
            raise ValueError("Excel/JSON input mismatch")
    for address, text in expected.items():
        if sheet["cells"].get(address, "") != text:
            raise ValueError("Excel/JSON exact text mismatch: " + address)
    if any(a not in expected and not re.fullmatch(r"D(?:[2-9]|[1-9][0-9]+)", a) and v for a, v in sheet["cells"].items()):
        raise ValueError("Unexpected Excel cell value")
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if any(term in name.lower() for term in ("vba", "comment", "external", "person", "customxml", "connection")):
                raise ValueError("Prohibited workbook part: " + name)
            if name.endswith(".xml"):
                node = ET.fromstring(z.read(name))
                if node.findall(".//{*}f"):
                    raise ValueError("Formula/cache in blinded input")
                if name.startswith("docProps/"):
                    values = " ".join(node.itertext())
                    if any(t.casefold() in values.casefold() for t in forbidden_terms if t):
                        raise ValueError("Candidate identity in workbook properties")
        external = [name for name in z.namelist() if name.endswith(".rels") and
                    any(e.get("TargetMode") == "External" for e in ET.fromstring(z.read(name)))]
        if external:
            raise ValueError("External relationship in blinded workbook")
    return {"exact_rows": len(candidates), "values_only": True, "hidden_sheets": 0, "prohibited_metadata": False}


def author_inputs(jobs, node=None, node_modules=None):
    """Use bundled artifact-tool only; never open the macro-enabled masters."""
    bundled = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node"
    node = Path(node) if node else bundled / "bin/node"
    node_modules = Path(node_modules) if node_modules else bundled / "node_modules"
    if not node.is_file() or not (node_modules / "@oai/artifact-tool").exists():
        raise ValueError("Bundled artifact runtime unavailable; supply --node and --node-modules")
    with tempfile.TemporaryDirectory(prefix="standalone-input-authoring-") as tmp:
        temp = Path(tmp)
        (temp / "node_modules").symlink_to(node_modules, target_is_directory=True)
        builder = temp / "build.mjs"
        shutil.copyfile(ROOT / "scripts/build_blinded_judge_inputs.mjs", builder)
        runtime.write_json(temp / "jobs.json", jobs)
        result = subprocess.run([str(node), str(builder), str(temp / "jobs.json")], check=True, capture_output=True, text=True)
    library = runtime.read_json(node_modules / "@oai/artifact-tool/package.json")
    return {"node_version": subprocess.check_output([str(node), "--version"], text=True).strip(),
            "artifact_tool_version": library["version"],
            "authoring": "bundled @oai/artifact-tool", "inspection": result.stdout}


def previous_review_overlap(task_ids, root=ROOT):
    """Inventory explicit historical ratings and development examples, privately."""
    wanted = set(task_ids); findings = []; inspected = {}; problems = []
    for path in sorted((Path(root) / "results/archives/runs").rglob("*assess*.jsonl")):
        if "retry_backup" in path.parts or "repair_revisions" in path.parts:
            continue
        inspected[str(path.relative_to(root))] = runtime.digest(path)
        for row in runtime.jsonl(path):
            ident = row.get("task_id")
            criteria = row.get("criterion_assessments", {})
            reviewed = any(isinstance(v, dict) and v.get("status") is not None for v in criteria.values())
            if ident in wanted:
                findings.append({"task_id": ident, "source": str(path.relative_to(root)),
                    "kind": "previously rated" if reviewed or row.get("label") is not None else "previous review/development material; no confirmed rating"})
    for directory in (Path(root) / "Deliverables/reviews", Path(root) / "docs"):
        for path in sorted(directory.glob("*.xls*")):
            if path.name.startswith("~$") or "Template" in path.name:
                continue
            inspected[str(path.relative_to(root))] = runtime.digest(path)
            try:
                sheets = rubric.workbook_source(path)
                ids = {v for s in sheets.values() for v in s["cells"].values() if v in wanted}
                findings.extend({"task_id": ident, "source": str(path.relative_to(root)), "kind": "previous workbook review/development example"} for ident in sorted(ids))
            except (ValueError, KeyError, zipfile.BadZipFile) as exc:
                problems.append({"source": str(path.relative_to(root)), "error": str(exc)})
    unique = {runtime.canonical(row): row for row in findings}
    return {"findings": list(unique.values()), "inspected_sha256": inspected, "inspection_errors": problems,
            "limitation": "This inventories repository-stored review/development artifacts only. A stored rating does not establish independent human validation. Off-repository or unrecorded prior exposure cannot be ruled out. No tasks are excluded or resampled."}


def build(output, configuration=CONFIG, node=None, node_modules=None):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Choose a fresh experiment directory; historical packages are never overwritten")
    config = runtime.read_json(configuration)
    if config.get("infrastructure_version") != INFRASTRUCTURE_VERSION or len(config["candidate_models"]) != 3 or len(set(config["candidate_models"])) != 3:
        raise ValueError("Expected three unique candidate models and supported configuration version")
    if config.get("eligibility_policy_version") != POLICY_VERSION:
        raise ValueError("Unsupported response eligibility policy")
    previous = (ROOT / config["previous_distribution"]).resolve()
    if previous == output or output.is_relative_to(previous):
        raise ValueError("Do not write inside the previous frozen distribution")
    previous_manifest = runtime.read_json(previous / "private/experiment_manifest.json")
    for relative, sha in runtime.read_json(previous / "private/freeze.json")["files_sha256"].items():
        path = previous / relative
        if not path.resolve().is_relative_to(previous) or runtime.digest(path) != sha:
            raise ValueError("Previous frozen distribution changed: " + relative)
    for p in previous_manifest["packages"]:
        if runtime.digest(previous / p["path"] / "package_manifest.json") != p["manifest_sha256"]:
            raise ValueError("Previous package manifest changed")
        runtime.verify_package(previous / p["path"])
    previous_sample = runtime.read_json(previous / "private/human_validation_sampling.json")
    if config["sampling_seed"] != previous_sample["seed"]:
        raise ValueError("The existing human sample seed must be preserved")
    if type(config["batch_size"]) is not int or config["batch_size"] < 1 or type(config["sampling_seed"]) is not int:
        raise ValueError("Batch size and sampling seed must be integers")
    if len(config["judges"]) != 2 or {j["judge_slot"] for j in config["judges"]} != {"judge_a", "judge_b"}:
        raise ValueError("Exactly two independent judge slots required")
    judge_models = [j.get("model") for j in config["judges"] if j.get("model")]
    if len(judge_models) == 2 and len(set(judge_models)) != 2:
        raise ValueError("The confirmed design requires two different judge models")
    catalog = rubric.load_catalog()  # Fail closed on derived/source drift.
    frozen = standalone_catalog(catalog)
    sources, excluded = select_sources(config["candidate_models"])
    selected, dataset_manifest = load_dataset(ROOT / config["dataset"])
    dataset = {r["id"]: r for r in runtime.jsonl(ROOT / config["dataset"] / "dataset.jsonl")}
    if len(dataset) != 140 or Counter(r["task_type"] for r in dataset.values()) != Counter({k: 20 for k in rubric.TASKS}):
        raise ValueError("Expected the verified seven-category 140-task dataset")
    order = sorted(dataset, key=lambda k: (rubric.TASKS.index(dataset[k]["task_type"]), k))
    transcription = transcription_audit(catalog, list(dataset.values()))
    if transcription["issue"]:
        raise ValueError("Cannot freeze packages before the announced authoritative transcription revision: " + transcription["issue"])
    preserved = {str(rubric.TEMPLATE.relative_to(ROOT)): runtime.digest(rubric.TEMPLATE),
                 str(PROMPT.relative_to(ROOT)): runtime.digest(PROMPT)}
    preserved[str((ROOT / config["dataset"] / "manifest.json").relative_to(ROOT))] = runtime.digest(ROOT / config["dataset"] / "manifest.json")
    for path in sorted(previous.rglob("*")):
        if path.is_file():
            preserved[str(path.relative_to(ROOT))] = runtime.digest(path)
    for name in dataset_manifest["files_sha256"]:
        path = ROOT / config["dataset"] / name; preserved[str(path.relative_to(ROOT))] = runtime.digest(path)
    candidate_sets = {}; private_candidates = {}; xlsx_jobs = []; limitations = []; eligibility = []
    # All source checks precede publication; no implicit fallback to another run.
    for index, source in enumerate(sources, 1):
        alias = "candidate_" + str(index).zfill(2)
        pairs = {t["id"]: (t, r) for t, r in source["pairs"]}
        if set(pairs) != set(dataset):
            raise ValueError("Task IDs differ across selected runs")
        for ident, (task, response) in pairs.items():
            if any(task.get(k) != dataset[ident].get(k) for k in ("id", "task_type", "question", "input")) or task["difficulty"]["features"] != dataset[ident]["difficulty"]["features"]:
                raise ValueError("Run/dataset input, question, conventions or features mismatch: " + ident)
            if response.get("explanation") is not None and not isinstance(response["explanation"], str):
                raise ValueError("Non-text stored explanation")
        master = master_workbook(source)
        preserved.update(source["source_sha256"]); preserved[str(master.relative_to(ROOT))] = runtime.digest(master)
        for path in sorted((ROOT / source["experiment"]["directory"]).rglob("*")):
            if path.is_file() and not path.name.startswith("~$") and path.name != "run.lock":
                preserved[str(path.relative_to(ROOT))] = runtime.digest(path)
        run_ids = {}
        for relative in source["experiment"]["source_runs"]:
            run_id = runtime.read_json(ROOT / relative / "config.json")["run_id"]
            for task in runtime.read_json(ROOT / relative / "selected_tasks.json")["tasks"]:
                run_ids[task["id"]] = run_id
        inventory = [eligibility_record(alias, source["model"], source["experiment"]["experiment_id"], run_ids[k], pairs[k][1]) for k in order]
        eligibility.extend(inventory)
        eligible_ids = [r["task_id"] for r in inventory if r["evaluation_eligible"]]
        candidate_sets[alias] = [{"task_id": k, "task_type": dataset[k]["task_type"], "question": dataset[k]["question"],
            "input": deepcopy(dataset[k]["input"]), "explanation": pairs[k][1]["explanation"]} for k in eligible_ids]
        missing = [k for k in order if pairs[k][1].get("explanation") is None]
        identity = [r["task_id"] for r in candidate_sets[alias] if isinstance(r["explanation"], str)
                    and re.search(r"\b(?:qwen|gpt[ -]?oss|openai|anthropic|claude|codex|deepseek|as an? (?:ai|language model))\b", r["explanation"], re.I)]
        if identity:
            limitations.append({"candidate_alias": alias, "potential_identity_disclosure_task_ids": identity,
                                "action": "Original explanations preserved; researcher must assess residual blinding limitation"})
        private_candidates[alias] = {"model": source["model"], "experiment_id": source["experiment"]["experiment_id"],
            "source_runs": source["experiment"]["source_runs"], "source_sha256": source["source_sha256"],
            "master_workbook": str(master.relative_to(ROOT)), "master_workbook_sha256": runtime.digest(master),
            "master_criterion_metadata_matches_current_template": rubric.workbook_source(master)["_Kriterien_Vorlage"]["cells"] == rubric.workbook_source()["_Kriterien_Vorlage"]["cells"],
            "unavailable_explanation_ids": missing, "identity_disclosure_ids": identity,
            "eligible_task_ids": eligible_ids, "excluded_task_ids": [r["task_id"] for r in inventory if not r["evaluation_eligible"]],
            "attempted_tasks": len(inventory),
            "stored_answer_correctness": {k: pairs[k][1].get("answer_correct") for k in order},
            "original_generation_status": {k: pairs[k][1].get("status") for k in order}}
        private_candidates[alias]["source_run_metadata"] = [
            {"source_directory": relative, **{k: runtime.read_json(ROOT / relative / "config.json").get(k)
                for k in ("run_id", "parameters", "dataset", "resolved_model", "model_metadata", "request_configuration_sha256")}}
            for relative in source["experiment"]["source_runs"]]
    references = export_references([dataset[k] for k in order], ROOT)
    sample = deepcopy(previous_sample)
    task_input_hash = runtime.value_hash([{"task_id": k, "task_type": dataset[k]["task_type"], "input": dataset[k]["input"]} for k in order])
    if sample["dataset_sha256"] != task_input_hash or any(set(ids) - set(dataset) for ids in sample["subsets"].values()):
        raise ValueError("Existing sample belongs to a different dataset")
    for alias, metadata in private_candidates.items():
        old = previous_manifest["candidates"][alias]
        if (old["model"], old["experiment_id"], old["source_runs"]) != (metadata["model"], metadata["experiment_id"], metadata["source_runs"]):
            raise ValueError("Preserve the originally selected candidate runs and alias mapping")
    overlap = previous_review_overlap(order)
    preserved.update(overlap["inspected_sha256"])
    sample.update(dataset_identifier=config["dataset"], dataset_sha256=runtime.value_hash([{"task_id": k, "task_type": dataset[k]["task_type"], "input": dataset[k]["input"]} for k in order]),
                  candidates={alias: {"model": v["model"], "experiment_id": v["experiment_id"],
                    "original_run_ids": [r["run_id"] for r in v["source_run_metadata"]]} for alias, v in private_candidates.items()})
    sample["descriptive_answer_correctness"] = {name: {alias: {
        "correct": sum(v["stored_answer_correctness"][k] is True for k in ids),
        "incorrect": sum(v["stored_answer_correctness"][k] is False for k in ids),
        "unavailable": sum(v["stored_answer_correctness"][k] is None for k in ids)}
        for alias, v in private_candidates.items()} for name, ids in sample["subsets"].items()}
    sample["previous_exposure_overlap"] = {name: sorted(set(ids) & {r["task_id"] for r in overlap["findings"]}) for name, ids in sample["subsets"].items()}
    human_inputs, workloads = filter_validation_sample(sample, eligibility, candidate_sets)
    sample["eligibility_policy_version"] = POLICY_VERSION
    sample["eligible_review_workloads"] = workloads
    sample["selection_preserved_from_sha256"] = runtime.digest(previous / "private/human_validation_sampling.json")
    summary = inventory_summary(eligibility)
    output.mkdir(parents=True, exist_ok=False); private = output / "private"; private.mkdir()
    runtime.write_json(private / "authoritative_rubric.v2.0.json", catalog)
    runtime.write_json(private / "source_preservation.json", preserved)
    runtime.write_json(private / "human_validation_sampling.json", sample)
    runtime.write_json(private / "previous_review_overlap.json", overlap)
    runtime.write_json(private / "blinding_limitations.json", limitations)
    runtime.write_json(private / "transcription_verification.json", transcription)
    runtime.write_jsonl(private / "reference_information.jsonl", references)
    runtime.write_json(private / "configuration.json", config)
    runtime.write_jsonl(private / "response_eligibility.jsonl", eligibility)
    runtime.write_json(private / "eligibility_summary.json", summary)
    # Private human-validation inputs include both nested memberships. No ratings.
    for name, ids in sample["subsets"].items():
        runtime.write_jsonl(private / ("human_validation_" + name + ".jsonl"), human_inputs[name])
    package_dirs = []
    for alias, rows in candidate_sets.items():
        package = output / "judge_review_packages/judge_a" / alias
        (package / "references").mkdir(parents=True)
        (package / "review_inputs").mkdir()
        (package / "review_outputs").mkdir()
        tools = package / "tools"; (tools / "scientific_verification/reference_solvers").mkdir(parents=True)
        shutil.copyfile(PROMPT, package / "judge_prompt.txt")
        shutil.copyfile(OPERATIONS, package / "review_instructions.md")
        runtime.write_json(package / "rubric.v2.0.json", frozen)
        runtime.write_json(package / "output_schema.json", runtime.output_schema(frozen))
        (package / "methodology.md").write_text(methodology_text(frozen), encoding="utf-8")
        runtime.write_jsonl(package / "references/reference_information.jsonl", references)
        runtime.write_jsonl(package / "review_inputs" / (alias + ".jsonl"), rows)
        shutil.copyfile(Path(runtime.__file__), tools / "validate_reviews.py")
        shutil.copyfile(ROOT / "llm_experiments/judge_scientific_verification.py", tools / "scientific_verification/verify.py")
        shutil.copyfile(ROOT / "dataset_pipeline/properties.py", tools / "scientific_verification/reference_properties.py")
        for name in SOLVER_FILES:
            shutil.copyfile(ROOT / "reference_solvers" / name, tools / "scientific_verification/reference_solvers" / name)
        (package / "README.md").write_text(f"# Isolated scientific review input\n\nRead `review_instructions.md`, `judge_prompt.txt`, `rubric.v2.0.json`, `methodology.md` and `output_schema.json` before reviewing. Use only this individual package. No access to a parent distribution directory is permitted. The researcher assigns the judge model separately. Review exactly the {len(rows)} supplied task records in the manifest order. Do not add tasks from the reference file to the review inventory. No reviews have been performed.\n", encoding="utf-8")
        xlsx_jobs.append({"input": str(package / "review_inputs" / (alias + ".jsonl")),
                          "output": str(package / "review_inputs" / (alias + ".xlsx")),
                          "preview": str(private / (alias + "_preview.png"))})
        package_dirs.append((alias, package))
    software = author_inputs(xlsx_jobs, node, node_modules)
    checks = {}
    for alias, package in package_dirs:
        checks[alias] = check_xlsx(package / "review_inputs" / (alias + ".xlsx"), candidate_sets[alias], config["candidate_models"])
        private_candidates[alias]["candidate_inputs_sha256"] = {
            extension: runtime.digest(package / "review_inputs" / (alias + "." + extension)) for extension in ("jsonl", "xlsx")}
        b = output / "judge_review_packages/judge_b" / alias
        b.parent.mkdir(exist_ok=True)
        shutil.copytree(package, b)
    manifests = []
    for slot in ("judge_a", "judge_b"):
        for alias in candidate_sets:
            p = output / "judge_review_packages" / slot / alias
            hashes = {str(f.relative_to(p)): runtime.digest(f) for f in sorted(p.rglob("*")) if f.is_file()}
            eligible_order = [r["task_id"] for r in candidate_sets[alias]]
            m = {"package_schema_version": "1.1", "infrastructure_version": INFRASTRUCTURE_VERSION,
                 "package_id": slot + "_" + alias, "judge_slot": slot, "candidate_alias": alias,
                 "expected_tasks": len(eligible_order), "task_order": eligible_order, "batch_size": config["batch_size"],
                 "candidate_input": "review_inputs/" + alias + ".jsonl", "files_sha256": hashes,
                 "package_content_sha256": runtime.value_hash(hashes), "review_schema_version": runtime.SCHEMA_VERSION,
                 "reference_schema_version": REFERENCE_SCHEMA_VERSION, "rubric_version": "2.0",
                 "prompt_sha256": runtime.digest(PROMPT), "judge_model_configuration": "Assigned privately by researcher before review"}
            runtime.write_json(p / "package_manifest.json", m)
            runtime.verify_package(p)
            manifests.append({"path": str(p.relative_to(output)), "package_id": m["package_id"],
                              "manifest_sha256": runtime.digest(p / "package_manifest.json"), "content_sha256": m["package_content_sha256"]})
    runtime.write_json(private / "input_verification.json", checks)
    for relative, sha in preserved.items():
        if runtime.digest(ROOT / relative) != sha:
            raise ValueError("A read-only source changed during preparation: " + relative)
    sessions = [{**deepcopy(next(j for j in config["judges"] if j["judge_slot"] == p["package_id"].rsplit("_candidate_", 1)[0])),
                 "package_id": p["package_id"], "batch_size": config["batch_size"],
                 "task_order_sha256": runtime.value_hash(runtime.read_json(output / p["path"] / "package_manifest.json")["task_order"])} for p in manifests]
    runtime.write_json(private / "session_metadata.template.json", {"sessions": sessions,
        "instructions": "Create one separate private execution metadata JSON per session. Populate only known values. Do not edit the frozen experiment manifest or deliver this file to judges."})
    manifest = {"experiment_schema_version": "1.1", "infrastructure_version": INFRASTRUCTURE_VERSION,
        "purpose": "Infrastructure preparation only; no scientific reviews or model inference performed",
        "candidates": private_candidates, "dataset": {"identifier": config["dataset"], "manifest_sha256": runtime.digest(ROOT / config["dataset"] / "manifest.json"),
            "dataset_sha256": runtime.digest(ROOT / config["dataset"] / "dataset.jsonl"), "task_ids": order, "task_input_set_sha256": sample["dataset_sha256"]},
        "authoritative_template_sha256": runtime.digest(rubric.TEMPLATE), "rubric_sha256": runtime.digest(package_dirs[0][1] / "rubric.v2.0.json"),
        "scientific_prompt": {"path": str(PROMPT.relative_to(ROOT)), "sha256": runtime.digest(PROMPT)},
        "reference_schema_version": REFERENCE_SCHEMA_VERSION, "reference_sha256": runtime.digest(private / "reference_information.jsonl"),
        "output_schema_version": runtime.SCHEMA_VERSION, "output_schema_sha256": runtime.digest(package_dirs[0][1] / "output_schema.json"),
        "operational_instructions_sha256": runtime.digest(OPERATIONS), "packages": manifests,
        "sampling_seed": config["sampling_seed"], "sampling_manifest_sha256": runtime.digest(private / "human_validation_sampling.json"),
        "eligibility_policy_version": POLICY_VERSION, "eligibility_manifest_sha256": runtime.digest(private / "response_eligibility.jsonl"),
        "eligibility_summary_sha256": runtime.digest(private / "eligibility_summary.json"),
        "previous_distribution": str(previous.relative_to(ROOT)),
        "previous_experiment_manifest_sha256": runtime.digest(previous / "private/experiment_manifest.json"),
        "aggregation": {"implementation": "dataset_pipeline.rubric_v20.aggregate", "version": "2.0-saved-workbook-blank-first",
                        "source_sha256": runtime.digest(ROOT / "dataset_pipeline/rubric_v20.py")},
        "judges": config["judges"], "review_sessions": sessions, "batch_size": config["batch_size"], "task_order": order,
        "software": {"python": sys.version, **software},
        "implementation_sha256": {str(f.relative_to(ROOT)): runtime.digest(f) for f in [Path(__file__), Path(runtime.__file__),
            ROOT / "llm_experiments/judge_reference.py", ROOT / "llm_experiments/judge_import.py",
            ROOT / "llm_experiments/judge_eligibility.py", ROOT / "llm_experiments/judge_metrics.py",
            ROOT / "llm_experiments/judge_scientific_verification.py", ROOT / "scripts/build_blinded_judge_inputs.mjs"]},
        "readiness": {"technical_smoke_test_pending": True, "judge_model_selection_pending": True,
                      "main_evaluation_ready": False, "unavailable_inputs_pending_policy": False,
                      "transcription_rubric_conflict_pending": not transcription["both_strand_types_and_orientations_explicitly_supported"]},
        "source_template_findings": catalog["ambiguities"], "excluded_experiments": excluded,
        "candidate_records": 420, "available_public_explanations": sum(r["public_explanation_available"] for r in eligibility),
        "eligible_responses": summary["total"]["eligible"], "excluded_responses": summary["total"]["excluded"],
        "planned_reviews": summary["total"]["expected_llm_reviews"], "source_preservation_verified": True}
    from .judge_metrics import scientific_metrics
    runtime.write_json(private / "completion_conditioned_metrics.json", scientific_metrics(manifest, eligibility))
    manifest["completion_conditioned_metrics_sha256"] = runtime.digest(private / "completion_conditioned_metrics.json")
    runtime.write_json(private / "experiment_manifest.json", manifest)
    frozen_files = [p for p in private.iterdir() if p.is_file() and p.suffix not in (".png",)]
    runtime.write_json(private / "freeze.json", {"freeze_schema_version": "1.0",
        "files_sha256": {str(p.relative_to(output)): runtime.digest(p) for p in sorted(frozen_files)},
        "instruction": "Retain a trusted copy of this freeze file outside returned reviewer workspaces; hashes detect drift, not cryptographic authorship."})
    (output / "README.md").write_text("# Private review distribution\n\nNever give this parent directory or `private/` to a reviewer. Copy exactly one individual `judge_review_packages/<slot>/<candidate>/` directory into a fresh isolated Codex workspace. Configure the judge privately first. See the repository documentation for commands, limitations and smoke-test prerequisites. No scientific reviews have been performed.\n", encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--configuration", type=Path, default=CONFIG)
    parser.add_argument("--node", type=Path)
    parser.add_argument("--node-modules", type=Path)
    args = parser.parse_args(argv)
    result = build(args.output, args.configuration, args.node, args.node_modules)
    print(json.dumps({"packages": len(result["packages"]), "candidate_records": result["candidate_records"],
                      "eligible_responses": result["eligible_responses"], "excluded_responses": result["excluded_responses"],
                      "expected_scientific_reviews": result["planned_reviews"], "main_evaluation_ready": False}))


if __name__ == "__main__":
    main()

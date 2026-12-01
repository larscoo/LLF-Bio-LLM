"""Package-local deterministic verification; never assigns rubric ratings."""
import argparse
import json
from pathlib import Path
import sys

from reference_properties import reference_properties
from reference_solvers.alignment import check_alignment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_id")
    parser.add_argument("--alignment-1")
    parser.add_argument("--alignment-2")
    parser.add_argument("--score", type=int)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "tools"))
    from validate_reviews import package_data
    _, candidates, references, _ = package_data(root)
    if args.task_id not in references:
        parser.error("Unknown task ID")
    reference = references[args.task_id]; data = reference["input"]
    evidence, features = reference_properties(reference["task_type"], data)
    if evidence != reference["reference_evidence"] or features != reference["applicability_features"]:
        raise ValueError("Frozen reference does not match vendored deterministic solver")
    result = {"task_id": args.task_id, "input": data, "reference_evidence": evidence,
              "applicability_features": features, "reference_verified": True}
    if any(v is not None for v in (args.alignment_1, args.alignment_2, args.score)):
        if reference["task_type"] != "alignment" or any(v is None for v in (args.alignment_1, args.alignment_2, args.score)):
            parser.error("Alignment verification requires an alignment task, both aligned strings and score")
        result["candidate_alignment_verification"] = check_alignment(data["dna_1"], data["dna_2"],
            args.alignment_1, args.alignment_2, args.score, data["match"], data["mismatch"], data["luecke"])
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

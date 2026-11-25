# Datasets

| Dataset | Role |
| --- | --- |
| `datasets/pilot_v1/` | Preserved original question corpus |
| `datasets/pilot_v2/` | Historical clarified question/rubric version |
| `datasets/pilot_v3/` | Standard 140-question English benchmark for current Mercury runs |

Each dataset includes questions, structured task inputs, reference answers and a manifest with hashes. Existing versions are retained; generation does not overwrite an existing dataset directory.

- [Generation and file schema](dataset_pipeline.md)
- [Task definitions and reference solvers](aufgabentypen_und_referenzsolver.md)
- [Difficulty rules and rubric](difficulty_and_rubric.md)
- [Rubric v1.1 migration and annotation guidelines](rubric_v1.1_migration.md)
- [Rubric v2.0 explanation review and judge preparation](rubric_v2_judge_preparation.md) — explicit post-run review; original dataset versions stay unchanged
- [Manual review workbooks](../Deliverables/reviews)

To generate a **new** dataset, choose a new output directory:

```bash
python3 -m dataset_pipeline.generate --seed 42 --per-type 20 \
  --output datasets/NEW_DATASET_DIRECTORY
```

This creates a separate dataset and makes no model requests. Do not regenerate the dataset used by recorded experiments in place. Recorded dataset hashes must continue to match their originals.

# Scientific analysis v1.0

The approved `Statistical_Analysis_Plan.md` (7 December 2026) is the methodological
authority. The command verifies the final experimental freeze before calculating
outcomes, uses the machine-readable exports, and preserves all frozen files.

In an isolated Python 3.12 environment with NumPy 2.5.5, Matplotlib 3.10.8 and
openpyxl 3.1.5 available, run from the repository root:

```sh
python3 -m llm_experiments.scientific_analysis --output results/analysis/v1
```

Use a fresh versioned output directory for a subsequent run; existing scientific
outputs are never overwritten. The approved v1.0 SAP checksum is pinned: an amended
plan needs a new analysis version, not a silent change to this implementation.
The actual software versions and command are recorded per run. The implementation
uses NumPy for the seeded task-cluster bootstrap, existing frozen CAEER/agreement
functions for point estimates, independent direct-count verification, and
Matplotlib for PDF/300-dpi PNG figures. No SciPy/sklearn dependency or unapproved
confirmatory test is introduced.

All analysis populations are fixed before resampling. Bootstrap designs resample
original task IDs within category, preserve repeated draws and retain associated
candidate responses/reviewer pairs together: 10,000 replicates, seed 42, 95%
percentile intervals, suppressing intervals below 95% valid replicates. Each cohort
resets the seed and reuses its paired design across metrics. Model-specific
proportions use the SAP Wilson formula; pooled repeated-task estimates do not use
independent-response Wilson intervals. NA is never replaced by zero.

The catalog cache serves an equal deep copy of an already validated frozen rubric
only during calculations, checks source bytes and restores the original loader.
It changes no metric formula or source file. Current final publication lineage
resolves original frozen sources; the old pre-publication loader is not used as a
checksum authority for newly published native masters.

Primary human validation uses only the frozen 38 eligible sampled responses from
14 task IDs. The remaining 37 targeted reviews are separate; overlapping selection
flags do not cause double counting. Agreement and judge validity use independent
assessments. Scientific outcomes use final adjudicated classifications, which are
not an independent human gold standard. All source identities, eligibility and
sample memberships remain unchanged.

Outputs include descriptive/meta-evaluation/scientific/sensitivity JSON and CSV,
five main tables, six figure pairs with plotting data and captions, independent
verification, actual targeted/full regression logs, an English report and a
checksum manifest. The manifest records the approved SAP, frozen input manifest,
analysis code, seeds, software, commands, output hashes and any deviations.

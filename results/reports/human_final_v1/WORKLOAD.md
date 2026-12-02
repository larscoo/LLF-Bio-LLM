# Three-reviewer aggregate workload allocation

Authority: explicit researcher delegation, 2026-12-02. Source: authenticated `results/reports/main_accept_v1/verified/workload.json`. Counts only; no individual response identities, candidate-specific results or judge assessments are included.

## Selected assignment

| Reviewer | Entire assigned categories | Initial responses | Initial criteria | Initial criteria share | Additional responses / criteria | Extended responses / criteria |
|---|---|---:|---:|---:|---|---|
| Luisa | Transcription, Translation, Phylogenetic relatedness | 25 | 156 | 28.78% | +6 / +38 | 31 / 194 |
| Fabian | Hamming distance, Motif search, Phylogenetic distance | 23 | 143 | 26.38% | +8 / +47 | 31 / 190 |
| Lars | Global alignment | 27 | 243 | 44.83% | +2 / +18 | 29 / 261 |
| Total | Seven exclusive categories | 75 | 542 | 100% | +16 / +103 | 91 / 645 |

Percentages refer to criterion rows, the primary workload proxy; rounding may sum to 99.99%. Initial response shares are Luisa 33.33%, Fabian 30.67%, Lars 36.00%. The optional extension is **not activated**. These same assignments are frozen for any later approved extension.

## Deterministic optimization

Enumerated all 3^7 labelled assignments and retained the 1,806 surjective assignments (301 unlabelled partitions) in which each reviewer receives at least one whole category. Every category is exclusive and unsplit. The exact lexicographic objective is:

1. Initial criterion-row range, then initial criterion-row squared deviation.
2. Initial response-count range, then response-count squared deviation.
3. Extended criterion-row range and squared deviation, then extended response-count range and squared deviation.
4. Lexicographically smallest reviewer-index vector in authoritative task order, using the user-supplied reviewer order Luisa, Fabian, Lars.

Squared deviation is calculated as sum((3 * workload - total)^2), using exact integers. It is a workload balance measure, not a scientific performance or agreement metric. Six labelled optima differ only by reviewer-name permutation; the deterministic tie-break assigns names without inferring expertise or preferences. The selected vector is [0,1,0,1,2,1,0]. `allocation.json` records the complete objective and reproducibility data.

## Trade-offs

Perfect initial balance (25 responses and 180.7 criteria each) is impossible under whole-category assignment: alignment alone has 27 responses and 243 criteria. Assigning it alone achieves the globally minimal initial criterion-row range of 100 (243 minus 143), with response counts 25/23/27. Combining alignment with another category has a best possible criterion-row range of 132, with workloads 138/268/136 and response counts 22/32/21 under the corresponding deterministic assignment.

The optional extended targets are approximately 30.3 responses and 215 criteria each. The selected unchanged assignment yields 31/31/29 responses and 194/190/261 criteria, a criterion-row range of 71 and response range of 2. Exchanging the two initially equal eight-response/six-criterion categories gives the same initial balance but an extended criterion range of 77, so the selected assignment is preferred at the extension priority.

Alignment includes nine rubric criteria and requires independent checks of alignment/scoring claims; row counts reflect part of that burden. Other tasks also vary scientifically. No unsupported time estimates or reviewer-specific expertise weights were invented. Lars has the largest criterion-row workload as an unavoidable consequence of category indivisibility, not an assumption about his availability.

The initial 38-response predefined validation population, ordinal disagreements and all mandatory cases remain deduplicated into 75 responses. The nested validation population would contain 57 responses if later approved. No sample redraw, eligibility change, replacement, secondary overlap or optional extension occurred.

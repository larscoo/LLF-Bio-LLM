# Approved ordinal workload and provisional reviewer allocation — 2026-12-02

This report contains only pooled category-level workload counts. It contains no
response IDs, individual selection reasons, candidate identities, judge ratings,
disagreement directions, classification distributions or scientific performance
results. Reviewer 1/2 are provisional role labels, not finalized people.

Approved policy: predefined stratified 10% validation, ordinal disagreements
(including binary), all mandatory manual cases, deduplicated by eligible response,
whole-category primary assignment and no secondary overlap. Optional extension
uses the predefined nested 15% sample and the same targeted policy. No sample was
drawn, replaced or reselected in this task.

| Population | Validation responses | All unique responses | Criterion rows | Added responses / rows |
|---|---|---|---|---|
| Initial predefined 10% + ordinal + mandatory | 38 | 75 | 542 | — |
| Optional nested 15% + same targeted policy | 57 | 91 | 645 | 16 / 103 |

Counts are authenticated against the existing `main_accept_v1/verified/workload.json`
SHA256 and checked against current rubric criterion counts per category. The
immutable actual eligibility/sample manifests and individual judge records were
not needed for this comparison. Every selected case is counted once in the total
while validation, disagreement and mandatory memberships remain distinguishable
privately. The original 10% population stays separately identifiable for analysis.

## Provisional allocation and alternatives

| Allocation | Reviewer 1 categories | Reviewer 2 categories | Initial responses R1/R2 | Initial rows R1/R2 | Extended responses R1/R2 | Extended rows R1/R2 |
|---|---|---|---|---|---|---|
| Provisional | Global alignment; Transcription | Hamming distance; Motif search; Phylogenetic distance; Phylogenetic relatedness; Translation | 35 / 40 | 291 / 251 | 39 / 52 | 321 / 324 |
| Alternative 1 | Hamming distance; Motif search; Phylogenetic distance; Phylogenetic relatedness; Transcription | Global alignment; Translation | 42 / 33 | 257 / 285 | 54 / 37 | 328 / 317 |
| Alternative 2 | Motif search; Phylogenetic distance; Phylogenetic relatedness; Transcription | Global alignment; Hamming distance; Translation | 37 / 38 | 232 / 310 | 46 / 45 | 288 / 357 |

The proposed split meets the researcher's expected response counts: 35/40
initially, 39/52 after extension. Its criterion workload is 291/251 initially and
321/324 after extension. Criterion-row totals, not response counts alone, expose
the different rubric lengths.

Alternative 1 slightly reduces combined and worst-case row imbalance across both
sizes: row gaps 28 and 11, compared with 40 and 3 provisionally. It worsens response
balance to 42/33 and 54/37. Alternative 2 nearly equalizes response counts (37/38,
46/45), but increases row imbalance (232/310, 288/357). Neither alternative improves
all balance measures over the provisional allocation. The provisional split is a
reasonable count-based compromise, especially if the extension is used; that is
not approval of identities or categories.

The comparison examined 63 nonempty whole-category partitions after removing
mirrored role assignments. Alternatives summarize row-balance and response-balance
objectives without selecting a study allocation automatically. Row counts are
workload proxies, not measured time: global alignment verification may require a
different effort per criterion than simpler categories. No timing assumptions or
performance outcomes were used.

## Category workload

| Category | Initial responses | Initial rows | Extended responses | Extended rows | Added responses | Added rows |
|---|---|---|---|---|---|---|
| Transcription | 8 | 48 | 10 | 60 | 2 | 12 |
| Hamming distance | 5 | 25 | 8 | 40 | 3 | 15 |
| Translation | 6 | 42 | 8 | 56 | 2 | 14 |
| Motif search | 10 | 70 | 12 | 84 | 2 | 14 |
| Global alignment | 27 | 243 | 29 | 261 | 2 | 18 |
| Phylogenetic distance | 8 | 48 | 11 | 66 | 3 | 18 |
| Phylogenetic relatedness | 11 | 66 | 13 | 78 | 2 | 12 |

The optional extension depends only on available time and manual-review workload,
not observed agreement, CAEER, accuracy or other scientific results. Previously
issued/completed responses, ratings, notes, IDs and reviewer assignments must be
preserved, including unfinished work. Issue only the 16 additional deduplicated
responses/103 rows. Do not request reassessment or conflate the conditional nested
extension with an independent replication or the targeted populations with a
representative validation sample.

Approved decisions are in `llm_experiments/human_study.v1.json`. Final named
reviewers remain null/unapproved and the production assignment guard refuses them.
No actual human response mapping or production workbook was generated.

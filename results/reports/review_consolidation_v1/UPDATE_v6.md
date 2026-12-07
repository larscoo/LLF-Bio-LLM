# Update v6 — simplified master pilot, native gate pending

The shared generator now uses the requested A–U layout (21 columns). Only a new
Qwen3.5-122B pilot was generated; no production master was replaced or regenerated.

See [layout report](layout_v1/REPORT.md), [readiness](layout_v1/readiness.v6.json)
and [native acceptance checklist](layout_v1/NATIVE_CHECK.md). All 389 regression
tests pass. Scientific data, mappings, exports, imports and previous pilots remain
unchanged. Other model regeneration requires successful native Excel acceptance
and actual saved-copy revalidation of this simplified pilot.

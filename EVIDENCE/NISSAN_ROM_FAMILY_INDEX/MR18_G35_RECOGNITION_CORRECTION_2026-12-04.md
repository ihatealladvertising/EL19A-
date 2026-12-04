# MR18 / G35 recognition and evolution correction (WO90057)

**Date:** 2026-12-04
**WO:** WO90057 (parent WO90052)
**Schema:** `nissan-calibration-concept-recognition-v2`, evidence version `nissan-calibration-recognition-evidence-v2`
**Findings disposition:** RECORD_ONLY — identity/classification corrections only; no calibration semantics changed.

The WO90052 outputs for both cohorts are treated as an initial pilot. This note records the corrected method and replaces their concept/event identities; pair populations and unresolved cases are conserved.

## Source pin

`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_rom_full_geometry_table_objects.tsv.gz`, expected and observed SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`, schema `nissan-rom-full-geometry-table-objects-v1`. The caller's `--expected-sha256` is now passed into `load_full_geometry_objects`; a mismatch raises before any output is written, and the expected/observed hashes are recorded in each output's `source` block.

## Corrections

1. **Concept identity across the observation graph.** Candidate pairs link observations; concept groups are the union-find closure over the explicit structural bases `exact_payload_and_geometry` and `exact_payload_representation_conflict`. A concept ID is `concept:` plus the SHA-256 of its sorted instance set, so it does not change with pair enumeration order and no longer collapses to one concept per pair. Observations with no supporting pair, or whose row is unavailable, remain ungrouped (abstention) rather than being forced into a concept.
2. **Unique event identity.** `event_id` now hashes evidence version, pair ID, both observation IDs, both image IDs and the event class. Equivalent payload transitions on different pairs therefore receive different IDs; uniqueness is asserted over the whole run.
3. **No unsupported `metadata_only`.** Structural equality yields `no_observed_change`. `metadata_only` is emitted only when an explicit metadata source reports a metadata change for that pair, and the recognition module never invents one.
4. **Feature-wise events.** Each independently supported change is its own event: `payload_changed`, `geometry_representation_changed`, `axis_changed`, `address_relocation`. A relocation with a payload, geometry or axis change now carries those additional events instead of being labelled pure relocation.
5. **Portable tests.** `tests/test_calibration_recognition.py` is now a unittest module with no absolute paths, covering graph concepts, pair-order stability, distinct event IDs, composite relocation, the metadata rule, abstention, source-pin match/mismatch and bounded-run pin enforcement. It runs in the existing `sh7058-scanner-tests.yml` workflow.

## Regenerated outputs

Regenerated from the pinned pair/geometry artifacts only (no ROM or corpus rescan); lineage `table_candidate_pairs.tsv` and `run_manifest.json` inputs were reused unchanged.

| Cohort | Pairs covered (before → after) | Recognition reports | Concepts (before → after) | Events (before → after) |
|---|---:|---:|---:|---:|
| MR18 (4 images) | 3,100 → 3,100 | 3,100 | 3,055 → 213 | 3,100 → 6,263 |
| G35 VQ35DE (4 images) | 3,320 → 3,320 | 3,320 | 3,304 → 147 | 3,320 → 5,743 |

Event classes:

| Class | MR18 | G35 | Note |
|---|---:|---:|---|
| `address_relocation` | 2,799 | 3,304 | pure-relocation pilot count preserved |
| `payload_changed` | 45 | 16 | includes the 25/16 former `payload_only` pairs and co-occurring changes |
| `geometry_representation_changed` | 1,263 | 1,200 | equals the source `exact_payload_representation_conflicts`; previously hidden inside relocation |
| `axis_changed` | 2,041 | 1,223 | former `axis_only` plus co-occurring axis differences |
| `no_observed_change` | 115 | 0 | replaces the unsupported `metadata_only` count (115 MR18) |
| `unresolved` | 0 | 0 | every pair is now classified feature by feature |

Every pair carries one or more events (`events_per_pair` covers 3,100 / 3,320 pairs); all 6,263 and 5,743 event IDs are unique in both the JSON and TSV; concept instances total 839 (MR18) and 711 (G35) across 213 and 147 concepts, including 213 and 147 concepts with more than one instance. All pair candidates and unresolved calls are conserved; nothing was dropped.

## Limitations

- Concept grouping is a structural transitive closure over the two explicit pair bases. It is not proof that two observations are the same physical calibration; it records that the published matcher links them.
- The G35 cohort JSON was reconstructed from the pinned lineage run manifest's `requested_image_ids`, because the pilot stored its cohort only inside that manifest. Its four image IDs are unchanged.
- The MR18 `metadata_only` pilot count had no metadata source and is reclassified as `no_observed_change`. It is not evidence that metadata did not change.
- Event classes remain structural: `nissan-calibration-concept-recognition-v2` supersedes the pilot schema, and the old `evolution_events.tsv` columns gain `pair_id`.

# Nissan Calibration Template Library v0.1

## Purpose

This is the first reference-template layer built from the pinned cross-ROM registry. It is consumed as a separate evidence provider by the Nissan auto-definer and can also inform `el19a_stage3_crossmatch.py` and the SH705x workbench. It is **not** a new ROM scanner or ranker.

The library keeps distinct evidence grains separate:

- XML table declarations and name families;
- name + geometry variants;
- strict table-payload exemplars attached to exact ROM identity/address/payload/geometry links;
- explicit static axis vectors embedded in XML;
- table-name co-occurrence in the same strictly labelled ROM image.

All donor names, axis labels, displayed units and axis vectors remain donor evidence. Every generated record is marked `is_target_proof=FALSE`.

## Built counts

| Output | Rows / unique items |
|---|---:|
| Table-name family profiles | 782 names |
| Name + geometry variants | 1,231 |
| Strict payload exemplar occurrences | 1,410 |
| Exact static-axis templates | 101 |
| Static-axis template occurrences | 2,720 |
| Table-name co-occurrence pairs | 2,222 |
| Strictly labelled decoded ROM images | 43 (21 SH7058 1 MiB; 21 SH7055 512 KiB; 1 outside these cohorts) |

There are 7,050 axis declarations in the source definitions. Of these, 2,720 have explicit `static_values` in XML and were indexed. The remaining 4,330 axis declarations do not embed values in the XML registry inputs; many are references to axis data in a ROM and need extraction from the paired binary.

## Ignition-trim evidence surfaced

Strict payload/geometry labels in the current registry report:

| Donor XML table name | Strictly linked ROM images | SH7058 1 MiB | SH7055 512 KiB | Distinct strict payload hashes |
|---|---:|---:|---:|---:|
| Cold Ignition Trim | 14 | 10 | 4 | 9 |
| Regular Ignition Trim | 8 | 1 | 6 | 3 |
| High Octane Ignition Trim | 20 | 9 | 10 | 10 |

These are counts of exact linked ROM images, not independent statistical votes. The strict co-occurrence index finds:

- Cold + High Octane: 13 ROM images (9 SH7058 1 MiB, 4 SH7055 512 KiB)
- High Octane + Regular: 7 ROM images (6 SH7055 512 KiB, 1 outside the two cohorts)
- Cold + Regular: 1 ROM image (SH7058 1 MiB)
- No ROM in this strict-label subset contains all three names together.

This does not resolve the EL19A subtype placements. It does show why a simple three-name order assumption is unsafe. The counts also differ from broader XML-only exemplar counts because this library's payload exemplar rows require strict paired evidence.

## Outputs

- `nissan_table_family_profiles_v0_1.tsv` — name-level coverage, geometry multiplicity, strict label coverage, scaling variants.
- `nissan_table_geometry_variants_v0_1.tsv` — distinct storage/shape variants for each name; incompatible variants are not flattened.
- `nissan_payload_exemplar_index_v0_1.tsv` — one row per strict declaration/ROM exemplar with source hashes, ROM SHA/FID, address and payload SHA-256.
- `nissan_axis_value_templates_v0_1.tsv` — exact static vectors after numeric-string normalization, with raw and normalized arrays, role, monotonicity, value count and source families.
- `nissan_axis_template_occurrences_v0_1.tsv` — complete source occurrence crosswalk for the axis templates.
- `nissan_table_family_cooccurrence_v0_1.tsv` — table-name pairs observed in the same strictly labelled ROM image, by cohort.
- `nissan_template_library_manifest_v0_1.json` — input/output SHA-256 manifest and explicit method/limitations.

## Important limits

1. Table payloads are indexed by SHA-256; raw table value vectors are not present in the source registry TSVs used here.
2. Only XML axes with embedded `static_values` become vector templates. Dynamically stored axes still need their exact paired ROM bytes to decode.
3. Exact static-vector matching is not fuzzy matching and does not establish a universal Nissan axis convention.
4. Exact-FID linked ROM counts are identity coverage, not proof that a table payload or semantic label is correct. Strict exemplar counts are narrower.
5. Distinct ROM SHA and XML document counts are not treated as independent donor votes. Shared definitions and near-duplicate ROMs need separate correlation controls before any voting model.
6. This remains donor-side evidence, not target proof. In full mode, an exact payload + geometry match can provide a provisional table name. A provisional axis name additionally requires an exact target axis-vector + role match and an independently matched target table from the same donor table-name family. Conflicting names abstain. These labels do not establish semantic equivalence.
7. Table scaling and axis values, addresses, units, and conversions are not copied from a table-payload match. The source-pinned strict payload records do not supply a complete round-trip table scaling definition; exact axis-vector matches use values read from the target ROM and do not transfer donor breakpoints or addresses. Unresolved fields retain raw scaling.
8. The distinct `.template_library_matches.json` report preserves source ROM/XML/address provenance, scaling variants, exact axis vectors and co-occurrence context. Co-occurrence remains context only, not a vote.

## Axis-name family gate

A provisional target axis name requires both an exact numeric vector/role match and a table-family join: the target table must independently match the same donor table name by exact payload and geometry. Axis-vector matches associated only with unrelated donor table families, or with no exact target table match, abstain. Conflicting target table names and axis names also abstain.

## Rebuild

Python standard library only:

```bash
python build_nissan_template_library.py \
  --input-dir inputs \
  --output-dir output
```

The input copies in `inputs/` are the exact three registry TSVs named in the manifest. The build was rerun into a clean output directory and reproduced all six TSV outputs byte-for-byte.

## Tests

The original builder has six synthetic unit tests covering numeric vector normalization, geometry-variant preservation, strict-only payload exemplars, axis-vector deduplication with occurrence retention, deterministic repeat builds, and the donor-to-target semantic barrier. The repository integration has focused tests for pinned loading, exact matching, processor/geometry separation, conflicts, provisional name behavior and unchanged conservative output.

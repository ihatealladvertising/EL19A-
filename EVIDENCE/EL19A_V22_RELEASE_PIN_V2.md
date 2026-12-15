# WO90311 — V22 Release Pin V2 (Corrected)

**Status:** Phase A release identity and structural inventory verified. WO90311 remains **IN_PROGRESS** because the original 2,066-candidate source is unrecoverable and the remaining acceptance items are not all satisfied.

## Target identity

| Artifact | Path | Bytes | SHA-256 | Git blob SHA-1 |
|---|---|---:|---|---|
| Target ROM | `VERSA f501.bin` | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | Not recorded here |
| V22 XML | `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | 373,537 | `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` | `d7c58fb9d93cca479a307d8d269cdb73afec94c0` |
| V22 release manifest | `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json` | 4,045 | `d6655c8344ac820fc8859de0777b0f3164b135868cf9f350511ce50ecfb089f4` | `3fa1786277aa7d4fe8b9a204c4b822c4ca754460` |
| V22 reader source | `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json` | 114,613 | `e307fa1e9b1d9997243ce1d86255099ec4e01ce88baf497a7211eebe0a572728` | `ecfc9b7087fa32e960e316689b440b63a6b3a075` |
| Root/axis inventory | `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` | 164,153 | `00ff3d83df6c96040ddf5dff5db5f4a667e41db9c3a7af94448bbef72ec89b6f` | See GitHub file history |

SHA-256 values above were computed over the exact UTF-8 repository file contents. Git blob SHA-1 values are separate Git object identifiers and must not be labelled SHA-256. The earlier Phase-A report claiming the V22 artifacts were missing is superseded and incorrect.

## Structural parse

The pinned XML contains **374 top-level calibration roots** and **384 direct child axis table elements**, for 758 table elements total.

| Population | Count | Rule |
|---|---:|---|
| 3D roots | 50 | Top-level table `type="3D"` |
| 2D roots | 284 | Top-level table `type="2D"` |
| 1D roots | 40 | Top-level table `type="1D"` |
| X Axis | 47 | Direct child table `type="X Axis"` |
| Y Axis | 156 | Direct child table `type="Y Axis"` |
| Static X Axis | 3 | Direct child table `type="Static X Axis"` |
| Static Y Axis | 178 | Direct child table `type="Static Y Axis"` |
| **All direct child axis elements** | **384** | Sum of the four child-axis types |

Thus **203** means the non-static X/Y child elements (47 + 156), while **384** includes those plus 181 static-grid axis child elements (3 + 178). These are element populations, not unique address counts; shared ROM axis addresses recur across roots. Static axes have no `storageaddress` and are marked `static_inline` in the inventory. Addressed root and dynamic-axis records use the producer's `file_offset` address-space label.

The previously reported **152** loader count is retained as a historical metric, but it is not reproduced by the current direct parse of the pinned XML: the current XML has 156 explicit Y Axis child elements. It must not be silently substituted for 156 or treated as the total axis-element count. The row-level inventory now supplies the full auditable population and exact per-root slot relationships.

## Inventory rules and output

Generator: `tools/v22_xml_inventory.py`

Command:

```bash
python tools/v22_xml_inventory.py \
  --xml CALIBRATIONS/EL19A_SH7058_tunable_v22.xml \
  --out EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv
```

The TSV has one row per top-level root and one row per direct child axis. It records root identity, stable per-root child slot, XML name/type, storage address and numeric address, address space, dimensions, storage type, endian, scaling, and category. Static axes are preserved even without a storage address. The inventory contains 758 data rows (374 roots + 384 axis child elements).

## Direct-read dataset boundary

The original 2,066-candidate dataset referenced by WO90296 was not found in the available workspace, source artifacts, catalogue outputs, or discovery scripts. Its required reconciliation is therefore `UNRECOVERABLE_MISSING_ARTIFACT`. The available 2,739 `scalar_candidates` population is a different, verifiable dataset; it is not a replacement for the missing source. Existing actual-V22 reconciliation of the 2,739 population remains separately scoped and does not close the 2,066-row acceptance item.

## Regression test

Added:
- `tools/v22_direct_read_join.py`
- `tests/test_v22_direct_read_join.py`

The fixture uses producer-shaped fields `base`, `base_hex`, `address`, `address_hex`, and `address_space`. It exercises a known root match, axis-only match, absent address, same numeric address in an incompatible address space, and rejection of the obsolete `target_hex`-only schema. Address-space mismatch is never silently coerced into a match.

Five equivalent fixture cases were executed in the analysis harness and passed. The committed repository test file is the reproducible regression test; it still needs to be run in the repository's normal test environment.

## Remaining blockers

1. Original 2,066-candidate source: `UNRECOVERABLE_MISSING_ARTIFACT`; no reconstruction or substitution permitted.
2. Run the committed regression test in the repository test environment and record its actual result.
3. Produce the separately scoped available-2,739 reconciliation summary if required by the workstream; do not label it as the 2,066 reconciliation.
4. Create the required 100-row V2 triage findings artifact if still required by the acceptance checklist.
5. Convert the four root-level generator scripts to portable CLI tools under `tools/` or formally waive that requirement.

No V22 XML, target ROM, V23 calibration output, or WO90278 evidence was modified.

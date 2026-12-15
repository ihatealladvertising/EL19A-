# WO90311 — V22 Release Pin V2 (Corrected)

**Status:** Phase A release identity and structural inventory verified. WO90311 remains **IN_PROGRESS** because the original 2,066-candidate source is unrecoverable and the remaining acceptance items are not all satisfied.

## Target identity

| Artifact | Path | Bytes | SHA-256 | Git blob SHA-1 |
|---|---|---:|---|---|
| Target ROM | `VERSA f501.bin` | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | Not recorded here |
| V22 XML | `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | 373,537 | `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` | `d7c58fb9d93cca479a307d8d269cdb73afec94c0` |
| V22 release manifest | `CALIBRATIONS/EL19A_SH7058_tunable_v22_manifest.json` | 4,045 | `d6655c8344ac820fc8859de0777b0f3164b135868cf9f350511ce50ecfb089f4` | `3fa1786277aa7d4fe8b9a204c4b822c4ca754460` |
| V22 reader source | `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json` | 114,613 | `e307fa1e9b1d9997243ce1d86255099ec4e01ce88baf497a7211eebe0a572728` | `ecfc9b7087fa32e960e316689b440b63a6b3a075` |
| Root/axis inventory | `EVIDENCE/EL19A_V22_ROOT_AXIS_INVENTORY_V2.tsv` | 163,505 | `33c5cd1a27dace7e1013024801c396ca353b66c6e4e7c33725031fef7eb5852d` | See GitHub file history |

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

The isolated repository CI workflow `.github/workflows/v22-regression-tests.yml` completed successfully in run [49467772496](https://github.com/ihatealladvertising/EL19A-/actions/runs/49467772496). It regenerated the 758-row inventory and byte-compared it successfully with the committed TSV, then ran both committed test modules: 7 tests passed (2 inventory tests and 5 direct-read join tests).

## Remaining blockers

1. Original 2,066-candidate source: `UNRECOVERABLE_MISSING_ARTIFACT`; no reconstruction or substitution permitted.
2. Original 2,066-candidate source remains `UNRECOVERABLE_MISSING_ARTIFACT`; the available 2,739-candidate reconciliation is separate and cannot satisfy it.
3. The corrected 100-row V2 triage artifacts now exist: `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V2.tsv` and `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V2_FINDINGS.md`.
4. Convert the four root-level generator scripts to portable CLI tools under `tools/` or formally waive that requirement. The new inventory/join utilities are portable; this does not satisfy the legacy-script requirement.

No V22 XML, target ROM, V23 calibration output, or WO90278 evidence was modified.


## Corrected CFG candidate screening (Phase E)

The earlier Phase E byte-window `CANDIDATE_TABLE` results are withdrawn. The old generator counted distinct bytes in a fixed 32-byte window and did not decode U16 elements. The corrected width-aware, non-semantic screen is documented in `EVIDENCE/EL19A_CFG_CANDIDATE_SCREENING_V2.md` and generated by `tools/v22_cfg_candidate_screen.py`.

Using the pinned ROM SHA-256, big-endian U16, and CFG helper-described dimensions as bounded decode shapes:
- `0x0D8D6`: 512 bytes, 125 distinct bytes, 149 distinct U16 elements.
- `0x0DAB6`: 32 bytes, 18 distinct bytes, 10 distinct U16 elements.

The helper shapes are not independently verified object extents. Both rows remain `candidate_table_status=NOT_ESTABLISHED` and `semantic_disposition=UNRESOLVED`; no V23 promotion is made. Isolated CI run [49469216968](https://github.com/ihatealladvertising/EL19A-/actions/runs/49469216968) regenerated and byte-compared the screen and passed all 10 focused tests.


## CFG role/count arithmetic audit

`tools/v22_cfg_role_audit.py` reproduces the role and reconciliation counts in `EVIDENCE/EL19A_CFG_V22_ROLE_AUDIT_V2.json` and `EVIDENCE/EL19A_CFG_V22_ROLE_AUDIT_V2.md`. The preserved sweep has 589 observations, 291 unique table addresses, 116 axis1 addresses, 31 axis2 addresses, 146 unique axis addresses, and 425 combined unique addresses. Thirteen addresses appear in multiple observation roles. The disjoint reconciliation partition is 289 ROOT_MATCH + 134 AXIS_MATCH + 1 ROOT_ABSENT + 1 HOLD = 425. V22 root/axis membership overlaps at 17 addresses (292 roots + 148 axes - 17 = 423 represented).

Isolated run [49470063215](https://github.com/ihatealladvertising/EL19A-/actions/runs/49470063215) passed all deterministic inventory, role-audit, and width-aware screening comparisons and all 13 focused tests.


## Reproducible 100-row triage output

`tools/v22_triage_slice.py` regenerates `EVIDENCE/EL19A_DIRECT_READ_TRIAGE_SLICE_01_V2.tsv` from the preserved original V1 candidate rows and the actual-V22 membership TSV. It checks address-set identity, rejects duplicate addresses, preserves source order/evidence, and updates only V22 status/note fields. The isolated workflow regenerated and byte-compared this TSV successfully in run [49470476820](https://github.com/ihatealladvertising/EL19A-/actions/runs/49470476820).

The same run passed all 16 focused tests across inventory, address joining, width-aware screening, CFG role arithmetic, and triage reconciliation. The missing 2,066-candidate source/schema remains unrecoverable; the join test exercises only the available 2,739-candidate producer-shaped fields.

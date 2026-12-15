# EL19A/M4R master-tree reproducibility (WO90049)

**Status:** COMPLETE — BOUNDED; builder and replay published, exact byte reproduction verified.
**Owner:** `chatgpt-worker-wo90049-2026-12-04`
**Builder:** `tools/build_el19a_m4r_master_tree.py`
**Tests:** `tests/test_build_el19a_m4r_master_tree.py` (10 tests, `python -m unittest tests.test_build_el19a_m4r_master_tree` → OK)
**Findings disposition:** RECORD_ONLY. No calibration object's identity, geometry, axes or XML disposition changes.

## 1. What was missing

The committed definition `CALIBRATIONS/EL19A_M4R_master_tree_v1.xml` (441 calibration objects, 434 axis declarations, SHA-256 `06cb4347ba03fdb7c73f1e2aae95608a475049f884a5805a616fcb221a828de2`, blob of commits `907b881e` + `7110bc73`) was authored directly. Only the second stage —
`tools/apply_el19a_m4r_master_tree_reader_overlay.py` with
`CALIBRATIONS/EL19A_M4R_master_tree_reader_axis_overlay_v1.json` — was checked in. No base builder, and no procedure that separated the two stages, existed in any commit (`git log --all -S 'EL19A_M4R_master_tree_v1'` shows only the XML, its manifest, the overlay and the evidence note).

## 2. Two-stage procedure now implemented

| Stage | Input (hash-pinned) | Output |
|---|---|---|
| base | committed XML + pinned overlay (inverse) | `…v1.base.xml`, SHA-256 `50422084c0e107ab8cd3daa18caa00199cf59ac0b95c1f2776b8a733052826c6` |
| overlay | base XML + pinned overlay + `VERSA f501.bin` | `…v1.xml`, SHA-256 `06cb4347…28de2` — byte-identical to the committed XML |

Pinned inputs, as recorded in the build manifest:

- committed XML: 330676 bytes, `06cb4347…28de2`
- overlay `EL19A_M4R_master_tree_reader_axis_overlay_v1.json`: `fe3fd59b66f66ea62d29627e8a7ab9cb49a628bc7cd3025f6a970f7854bdbe8b`
- coverage crosswalk `EL19A_M4R_master_tree_coverage.tsv`: `569a82bae5437974a63e2204fdbf753939fe3af4ab8e3521fa6f92d112e71c3c`
- Stage-3 leads `EVIDENCE/STAGE3_EL19A_UNIFIED_LEADS.json`: `93403956bb001945f4aefeec192bd4c18ff5f306c7a44d61e499d84a78afa073`
- target ROM `VERSA f501.bin`: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

The base stage inverts the 28 pinned patches (19 `x_y_orientation_corrected`, 8 `rom_axis_addresses_added`, 1 `single_axis_address_corrected`) by requiring each table to be in its recorded after-state. A partial or conflicting after-state is refused, not guessed. The overlay stage is replayed through the existing tool; on the committed XML it is a fixed point (28/28 already applied, 0 applied). Two clean runs produce identical bytes; the manifest's three output hashes are identical across runs.

## 3. Verification commands and results

```
python tools/build_el19a_m4r_master_tree.py --mode check   → exit 0
python -m unittest tests.test_build_el19a_m4r_master_tree   → 10 tests OK
python -m unittest tests.test_apply_el19a_master_tree_reader_overlay → 5 tests OK (unchanged)
```

Asserted: final stage equals the committed bytes exactly; base stage is a distinct stage and contains no overlay-only marker (`[ORIENTATION_CORRECTED_FROM_V10:`, `[AXIS_WIRED:`, `[AXIS_FIXED:`); overlay replay is idempotent; the XML declaration, element order, attribute order and the absent trailing newline are reproduced exactly.

Two renderer defects had to be fixed by the builder rather than by editing pinned artifacts:

1. `apply_overlay` re-serializes the declaration as `encoding='utf-8'`; the committed artifact uses `UTF-8`. The builder normalizes the declaration and re-verifies the composed bytes.
2. On Windows a text-mode write turns every newline into CRLF (334668 vs 330676 bytes). The builder writes bytes so the pinned hashes are platform-independent.

## 4. Evidence-derivability measurement (the honest boundary)

Object identity/geometry is fully derivable from preserved evidence; authoring strings are not.

- **Object attributes: 441/441 exact.** The evidence-only base stage built from the coverage crosswalk alone reproduces `name`, `category`, `type`, `scaling`, `storagetype`, `endian`, `sizey`, `storageaddress` and the `sizex` convention (emitted for 1D/3D, omitted for 2D) with 0 mismatches against the committed objects.
- **Axis declarations: 132/434 carriable.** 132 axis declarations match an axis (type + name + data list) in a pinned EL19A baseline XML exactly (`EL19A_release1_conservative_v10.xml`, `EL19A_release1_conservative.xml`, `EL19A_1.2.xml`, `EL19A_1.3.xml`). The remaining 302 have no baseline or register source: their labels, breakpoint lists and query domains are editorial text, not reproducible from target evidence.
- **Descriptions: 5/441 fully derivable.** Description strings embed `Source=… | Stage3=<tier>(score=…)` (derivable from the Stage-3 leads record for the address) plus hand-written tails (`m4r_lead=…`, `wo70046_top_candidates=…`, `juke_1tv1b_hits=…`, `v6_cw=…`, axis orientation notes, FND references). Only 5 objects reduce to the purely derivable form; the other 436 carry editorial text.
- Object provenance by class (BASE stage, identical to the committed tree): `v10_baseline` 260, `EL19A_CALIBRATION_ADDRESS_REGISTER` 120 (116 target candidates + 4 supplemental FND), `scalar_candidate_reconciliation_v1` 47, `array_extent_register_v1` 12, `direct_index_object_register_v1` 2.

**Consequence:** the tree is now regenerable byte-for-byte, but not yet evidence-independent. The base stage is obtained by inverting the pinned overlay from the committed XML; an evidence-only builder would have to supply the 302 axis declarations and 436 description strings as declared editorial inputs. The build manifest records this limitation; no value is invented to close the gap.

## 5. Stale pins found and left unchanged

- **Overlay `audit_scope.reference_table_count = 372`** is the number of top-level tables that carry axis declarations (372 of 441), not the top-level table count; `apply_overlay` compares it against every top-level table, so it rejects the current 441-object tree. The builder validates the real object count (441) itself and replays the overlay with that stale check disabled. Recorded, not "fixed" by editing the overlay.
- **Manifest XML hash `e9c311ce…5d5d`** is the hash of the *first* revision of the XML added in `907b881e` (339860 bytes), not of the committed tree (`06cb4347…28de2`, after `7110bc73` rewrote 373 lines). `CALIBRATIONS/EL19A_M4R_master_tree_v1_manifest.md` was not modified by this work order; the discrepancy is recorded here and in `CONTROL/WO90049.md` for a manifest-owner correction.

## 6. Files

- `tools/build_el19a_m4r_master_tree.py` (new; base, overlay, evidence-only and check modes)
- `tests/test_build_el19a_m4r_master_tree.py` (new)
- `CALIBRATIONS/EL19A_M4R_master_tree_v1_build_manifest.json` (new; additive build/stage metadata — emits source hashes, stage hashes, count reconciliation and limitations)
- `EVIDENCE/EL19A_M4R_MASTER_TREE_REPRODUCIBILITY_2026-12-04.md` (this report)
- `CONTROL/WO90049.md` (work-order closeout)

Read-only and unchanged: the committed XML, the overlay JSON, the coverage crosswalk, Stage-3 leads, `EL19A_release1_conservative_v10.xml`, Findings, workbook, ROM/A2L/LST inputs.

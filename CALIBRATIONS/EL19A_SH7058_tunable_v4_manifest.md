# EL19A SH7058 Tunable Definition V4 — descriptive raw-grid axes

**Status:** PUBLISHED — additive label-only successor to v3 under active `dec5-shift`.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Artifact pins

| Artifact | Git blob SHA-1 | Characters |
|---|---|---:|
| v3 source | 7635ecec554aea5f586b37b2a3a112ce328eef7f | 275,584 |
| v4 output | b49ff33b084da0bf330cbc5c42824a0c6e16d146 | 282,871 |
| Regression module | e77780aad16f6cc72718abbbaec2a021e0b04a08 | 68,578 |

v3 remains byte-for-byte preserved. v4 was generated directly from the pinned v3 content.

## Purpose and change

The v3 XML still contained 152 static axes named `Implicit Grid (computed stub)`. Those nodes already had concrete UWORD vectors and numeric values in RomRaider, but the generic name hid the vector/cardinality and encouraged readers to mistake a known raw grid for an absent axis.

v4 renames exactly those 152 static axes. The 0x0D8D6 table contains two additional generic labels with `(X)` and `(Y)` suffixes; these are included in the 152 total and use the same exact 16-point UWORD grid description. Each label now describes the literal number of points, start/end and step. No physical unit or semantic calibration identity is added. The exception is `0x0FEE0`, whose static `0..63` vector is explicitly a presentation index according to its target reader record; it is labelled as such, with its physical unit left unresolved.

## Exact vector populations renamed

| Count | Literal UWORD vector | New description family |
|---:|---|---|
| 66 | `0, 32, 64, 96, 128, 160, 192, 224` | 8-point raw UWORD grid, step 32 |
| 45 | `0, 16, 32, 48, 64, 80, 96, 112, 128, 144, 160, 176, 192, 208, 224, 240` | 16-point raw UWORD grid, step 16 |
| 18 | `0x0000..0xF000`, step `0x1000` | 16-point raw UWORD grid |
| 13 | `0x0000..0xE000`, step `0x2000` | 8-point raw UWORD grid |
| 6 | `0, 64, 128, 192` | 4-point raw UWORD grid, step 64 |
| 2 | `0x0000..0xC000`, step `0x4000` | 4-point raw UWORD grid |
| 1 | `0..248`, step `8` | 32-point raw UWORD grid |
| 1 | `0..63`, step `1` | 64-point static presentation index (`0x0FEE0`) |

Total: 152 renamed axes; eight exact vector populations. The labels use `physical unit unresolved` because the vectors alone do not establish RPM, load, temperature, throttle, torque or other engineering units.

## Preservation guarantees

- 313 top-level calibration objects; 336 axes; 649 inline scaling declarations; zero root-level scaling declarations.
- No table or axis address, X/Y role, axis storage type, endian, scaling reference, inline scaling attributes, axis data value or calibration payload is changed.
- For all 152 changed axes, only the `name` attribute differs from v3. The regression compares every top-level table, every axis attribute other than the changed name, every inline scaling attribute and every axis data value between v3 and v4.
- Existing ignition axes and the v3 temperature-derived/provisional-load axes are unchanged because this is a strict label-only successor to v3.
- v3/v2/v1 are retained unchanged.

## Validation boundary

Build-time structural checks and exact remote readback passed. A dedicated regression was added to `tools/test_romraider_xml_export.py` to assert the strict RomRaider XML structure and complete v3-to-v4 axis/vector/scaling preservation. GitHub Actions status is recorded in WO90084 after completion.

**RomRaider desktop GUI validation has not been performed.** Raw-axis descriptions are better surfaced, but physical tuning domains remain open work in WO90042 and other target reader investigations.
## GitHub Actions result

- Preliminary workflow: run #470 (`47554857859`), head commit `4fe01f70de11f648b7fd559f277aedc8f650829d`, passed the v4 regression before the two suffixed 0x0D8D6 labels were corrected.
- Final XML/test correction is in commit `c1ea5ab267655990946a1711b7c0645e59b8afd1`; workflow run #471 (`47555153532`) is the acceptance run for all 152 labels and the expanded regression, and `test_tunable_v4_labels_all_static_grids_without_changing_axis_data` passed.
- The preceding v3 regression `test_tunable_v3_expands_non_ignition_axes_and_preserves_ignition_axes` also passed.
- Final acceptance run #471 (`47555153532`) completed with the v4 regression passing. Overall workflow conclusion remains FAILURE — 519 tests run, one unrelated existing failure in `tools/test_sh705x_discovery_v2.py:231`, `test_opt_in_enhanced_call_window_vs_untouched_baseline` (expected `base_calls[0]["table"] is None`, received `36864`). No v3/v4 RomRaider XML regression failed. Five tests were skipped.
- Do not describe the broad CI workflow as green. The XML-specific regression status is PASS; the broader repository suite remains blocked by the independent discovery-v2 failure.

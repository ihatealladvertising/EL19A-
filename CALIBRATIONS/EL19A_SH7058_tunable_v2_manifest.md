# EL19A SH7058 Tunable Definition V2 — inline scaling manifest

**Status:** PUBLISHED — current `dec5-shift` RomRaider-compatible successor to v1.
**Protocol:** `dec5-shift` (see `CONTROL/DEC5_SHIFT_AND_PROTOCOL_PROFILES.md`).
**Target:** Nissan EL19A / MR18DE MT / FID `8CMCKRN5` / SH7058 `SH705822N`.
**Target ROM:** repository-root `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Published artifacts

| Artifact | Git blob SHA-1 | SHA-256 | Bytes / characters |
|---|---|---|---:|
| `CALIBRATIONS/EL19A_SH7058_tunable_v1.xml` (immutable source baseline) | `ad5d107379d30d213f904f5a5e1d32c9e47d81ff` | `90df5527a9ab32a90b882f6f123b908b76808f203a4ce64f4294307761c4689a` | 173,930 |
| `CALIBRATIONS/EL19A_SH7058_tunable_v2.xml` (current output) | `1fc095f2708f53d87a5bcf8aa70e6e15d6b16a7e` | `3dc54603f9f4c3ca21cc2666071fa4dbf9a60abbef45a43f4a3c79f48e4e10d3` | 275,382 |

v1 is preserved byte-for-byte. v2 changes the XML scaling declaration placement only; it does not change any table value, stored axis value, axis address, table address, type, endian, geometry, dimension, orientation, category, title, or conversion expression.

## Structural comparison and disposition

- 313 top-level calibration table objects are preserved.
- 336 nested axis table objects are preserved.
- 649 table/axis nodes have a `scaling=` reference; v2 places exactly one same-name inline `<scaling ... />` definition inside each of those 649 consuming nodes.
- v2 has zero root-level `<rom>/<scaling>` elements.
- v1 has 22 root-level scale declarations and no inline scaling children; those declarations were moved to their consumers.
- Removing inline scale declarations from v2, removing the 22 root-level declarations from v1, and collapsing empty table wrappers back to self-closing tags yields exact character equality across the remaining XML: 170,082 non-scaling characters are identical.
- All 649 scaling references resolve to an inline definition; there are no missing definitions.

## RPM breakpoint assignments preserved from v1

The 13 physical RPM-scaled axes are unchanged. Their scaling expressions and inverse `to_byte` expressions are retained exactly in the corresponding inline scaling child.

| Parent table address | Parent table | Axis role / address | Scaling | Storage |
|---:|---|---|---|---|
| `0x09B2E` | Cold Ignition Timing Map | Y / `0x0E4BC` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×16 |
| `0x09C2E` | High Octane Ignition Timing Map | Y / `0x0E4BC` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×16 |
| `0x0A0E2` | Throttle / Engine Load vs Coarse RPM Map A | Y / `0x0E006` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×4 |
| `0x0A272` | Throttle / Engine Load vs Coarse RPM Map B | Y / `0x0E006` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×4 |
| `0x0AB22` | Raw 8×8 lookup surface | Y / `0x0E24D` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×8 |
| `0x0AFF2` | EL13A-difference 4×4 surface | Y / `0x0E5CC` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×4 |
| `0x0AFF2` | EL13A-difference 4×4 surface | X / `0x0E5C8` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×4 |
| `0x0B012` | Knock Slice Map 1 | Y / `0x0E0BE` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×16 |
| `0x0B112` | Knock Slice Map 2 | Y / `0x0E0BE` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×16 |
| `0x0B212` | Knock Slice Map 3 | Y / `0x0E0BE` | `Axis_RPM_x50` (`x*50`, `x/50`) | UBYTE ×16 |
| `0x0B756` | Variable Additive Accumulator Lookup Surface | X / `0x0FD3C` | `Axis_RPM_x12p5` (`x*12.5`, `x/12.5`) | UWORD ×8 |
| `0x0B956` | Raw 16×16 surface | Y / `0x10994` | `Axis_RPM_x12p5` (`x*12.5`, `x/12.5`) | UWORD ×16 |
| `0x0BB56` | Raw constant 16×16 surface | Y / `0x0F8F2` | `Axis_RPM_x3p125` (`x*3.125`, `x/3.125`) | UWORD ×16 |

**RPM scaling totals:** 10 × `Axis_RPM_x50`; 2 × `Axis_RPM_x12p5`; 1 × `Axis_RPM_x3p125`.

### Explicit non-change: QDSPT / Rev-Hang presentation

The two user-finalized tables at `0x0E678` and `0x0E688` still carry the static axis label `RPM`, `Raw_UWORD` scaling and the stored presentation sequence `0, 16, 32, …, 240`. This v2 representation-only correction does not assign an RPM multiplier or reinterpret their timer-derived runtime query. Keep the screenshot-finalized table presentation and the separate runtime query-domain evidence distinct.

## Implementation and validation

- Exporter: `tools/romraider_xml_export.py`, blob `5f3e5d9037abf89088d26f1052c854a667ad3b6d`. The generator now attaches each scaling definition to the table/axis that consumes it. The validator offers strict inline mode for newly generated definitions while continuing to audit historical root-scaling XML.
- CI test module: `tools/test_romraider_xml_export.py`, blob `0a1cf0f3d399354661496d5c9589f02ee23f5963`.
- The three new workflow-invoked regressions passed in GitHub Actions run `47545444955`: strict root-vs-inline validation; evidence-gated 1D preview inline scales; and v2 313/336/13-RPM-axis integrity.
- The broader Actions job remains **FAILED**, not green: 517 tests ran, 5 skipped, and one unrelated existing test failed: `tools.test_sh705x_discovery_v2.ImplicitGridAndEnhancedDiscoveryTests.test_opt_in_enhanced_call_window_vs_untouched_baseline`, at `tools/test_sh705x_discovery_v2.py:231`, where `base_calls[0]["table"]` was `36864` rather than the test's expected `None`. The RomRaider inline-scaling regressions all passed in that same run.
- The ordinary workbench XML audit path remains compatible with both historical root-level scaling and new inline scaling.
- Remote readback: v2 XML was fetched after publication and matched the generated content; v1 blob identity remains `ad5d107379d30d213f904f5a5e1d32c9e47d81ff`.

## RomRaider desktop validation boundary

**Desktop RomRaider GUI validation has not yet been performed.** The repository-side structural and automated regressions establish correct inline declarations and retained RPM expressions, but they do not substitute for opening v2 in the user's RomRaider installation and visually confirming RPM breakpoint labels and displayed numeric values. The old v1 should remain preserved for comparison; use v2 as the current tunable definition.

External format reference: [RomRaider issue #193](https://github.com/RomRaider/RomRaider/issues/193).
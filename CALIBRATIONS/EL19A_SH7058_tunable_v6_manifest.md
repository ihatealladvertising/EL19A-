# EL19A SH7058 Tunable Definition V6 — complete ignition-family restoration

**Status:** PUBLISHED — additive successor to v5 under active dec5-shift.
**Target ROM:** VERSA f501.bin, 1 MiB.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Artifact pins

| Artifact | Git blob SHA-1 | Characters |
|---|---|---:|
| v5 source | fa1ce92d1cd7e9d838113275dae1976b30ed4bcc | 284,512 |
| v6 output | 5470bf392901276e337e0410f0a22c673866bed4 | 285,622 |
| Regression module | 22af3488a588e5ab0227b7e12972e9641c403c03 | 78,829 |

v5 remains byte-for-byte preserved. v6 is built directly from the published v5 artifact.

## Structural result

- 316 top-level calibration objects.
- 343 axes.
- 659 inline scaling declarations.
- Zero root-level scaling declarations.
- Three separate ignition-family placements: 0x09B2E, 0x09C2E and 0x09DAE.
- v1–v5 remain preserved predecessors.

## Ignition-family correction

The v5 definition had only 0x09B2E and 0x09C2E, reused unsupported Cold and High Octane labels, and applied an unsupported degrees conversion to map bytes. v6 restores the third separately read placement at 0x09DAE and uses neutral candidate-family titles for all three. Their map data stays Raw_UBYTE.

Pinned ROM comparison:
- 0x09B2E vs 0x09C2E: 47/256 raw differences, of which 25 are low-seven-bit and 22 are bit-seven differences.
- 0x09C2E vs 0x09DAE: zero differences; the two ROM placements are byte-identical but remain separate objects/callsites.

The names Cold, High Octane and High Detonation are not promoted as EL19A per-address meanings. WO90063 establishes the map data as intermediate raw offsets/index modifiers, not ignition-degree values.

## Axis presentation

For all three maps:
- X at ROM 0x0E4AC: x*200/255 percent (inverse x*255/200), grounded in the FFFF84A4→FFFF849A snapshot and PID 0x43 encoding.
- Y at ROM 0x0E4BC: x*50 RPM (inverse x/50), grounded in the FFFF85DA→FFFF85B2 snapshot, PID 0x0C encoding and target reader ×4 breakpoint comparison.

These are display conversions for stored ROM breakpoints; runtime query operands and reader arithmetic are unchanged.

## Preservation guarantees

The v6 regression checks all three separate map roots, raw map scaling, both axis display conversions, exact 0x09C2E/0x09DAE placement contents and the distinct 0x09B2E payload, direct target ROM hashes and difference counts, preservation of 0x0A452 and 0x0B012/0x0B112/0x0B212, byte-identical serialization of every unrelated v5 root object, and strict XML validation.

## Evidence

FND-000003, FND-000030, FND-000032, REC-000033, REC-000041, WO70085, WO90062 and WO90063 govern the target interpretation. See EVIDENCE/EL19A_IGNITION_V6_RESTORATION_V1.md and REC-000045.

**Validation boundary:** automated v6 regression is wired into the scanner/workbench suite; CI outcome will be recorded in WO90085. RomRaider desktop GUI import has not been performed.
## CI readback — 2026-12-05

- V6 ignition-family regression passed in SH705x Scanner & Workbench Regression Tests run #473 (`47566506663`): `test_tunable_v6_restores_complete_ignition_family_without_semantic_overpromotion ... ok`.
- Work-Order Metadata Validation run #1096 (`47566506664`) passed.
- The full scanner/workbench workflow concluded FAILURE after 521 tests, one failure and five skipped. Its sole failure is the unrelated pre-existing discovery-v2 test `test_opt_in_enhanced_call_window_vs_untouched_baseline` at `tools/test_sh705x_discovery_v2.py:231` (`36864` returned instead of `None`); the same test failed in run #472. No v6 XML regression failed.
- RomRaider desktop GUI import remains unverified.

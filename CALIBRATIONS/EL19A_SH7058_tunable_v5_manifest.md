# EL19A SH7058 Tunable Definition V5 — ETC / correction-family query reconciliation

**Status:** PUBLISHED — additive successor to v4 under active dec5-shift.
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.

## Artifact pins

| Artifact | Git blob SHA-1 | Characters |
|---|---|---:|
| v4 source | b49ff33b084da0bf330cbc5c42824a0c6e16d146 | 282,871 |
| v5 output | fa1ce92d1cd7e9d838113275dae1976b30ed4bcc | 284,512 |
| Regression module | 65016afd3e44fd9957ebc4e057f9212793dfe803 | 73,310 |

v4 remains byte-for-byte preserved. v5 was generated directly from the published v4 content.

## Structural result

- 315 top-level calibration objects.
- 341 axes.
- 656 inline scaling declarations.
- Zero root-level scaling declarations.
- Four target-backed objects added: 0x0C956, 0x119C4, 0x0D656 and 0x123C4.
- Two objects removed from the active XML because they remain formal structural holds: 0x0D8D6 and 0x0DAB6.
- v1, v2, v3 and v4 remain preserved predecessors.

## Changes

### Snapshot-derived RPM query axes

REC-000041 proves U16 FFFF85DA is mirrored to U16 FFFF85B2 by sub_20DCE and PID 0x0C represents that cell at 12.5 RPM/count. v5 applies x × 12.5 RPM only to ROM vectors consumed by FFFF85B2:
- 0x0B756 X axis 0x0FCFC.
- 0x0B956 Y axis 0x0FDAC.

The complementary query U16 FFFF8494 remains raw on 0x0B756 Y / 0x0FD3C and 0x0B956 X / 0x10994. This corrects two v4 X/Y reversals; it does not assign an engineering domain to FFFF8494.

### Correction placements and mirror relationships

The exact mirror pairs are 0x0C756/0x119C4, 0x0C956/0x11BC4, 0x0CD56/0x11FC4, 0x0D456/0x121C4 and 0x0D656/0x123C4. v4 did not include four of these target-backed placements. v5 adds them as separate map objects and preserves their distinct addresses and axis storage.

The D456/D656 normal pair returns separate values and is weighted into FFFF1002. The 121C4/123C4 mirror pair is also called and weighted into FFFF1028. WO65347 proves sequential invocation rather than an exclusive transmission-mode selector. Generic correction names are used; no physical units are guessed.

The CD56/11FC4 pair retains the signed-centred FFFF1D72 + 0x8000 self-re-entry relationship and the 0x0FEC0 axis/curve dual role. X/Y orientation is corrected while both vectors remain raw.

### Structural hold

0x0D8D6 is a 16×16 UWORD object and 0x0DAB6 is a 16×1 UWORD object whose declared extent lies inside the last 32 bytes of 0x0D8D6. Existing audits classify this as HOLD_STRUCTURAL_CONFLICT. v5 excludes both; this is not a claim that either target object is unused or invalid.

## Preservation and validation guarantees

The v5 regression:
- checks strict RomRaider XML validation, both scaling references and inline scaling names, object/axis/scaling counts and no root-level scaling;
- checks corrected B756/B956 query axes and x × 12.5 conversion placement;
- checks C756/C956, CD56/11FC4 and D456/D656 / mirror X/Y roles;
- checks four added target/mirror objects and D8D6/DAB6 structural exclusions;
- compares stored axis data vectors for every retained v4 table, ensuring no original axis values changed.

All table payloads continue to be read from their original target ROM addresses. No payload bytes or target ROM locations are rewritten.

## Explicit semantic boundaries

FFFF8494 remains a raw query of unknown physical domain. C756/C956, CD56/11FC4 and weighted D456/D656 families retain generic correction labels and raw breakpoints. E678/E688 keep the scoped user-finalized screenshot RPM presentation; their timer-derived runtime query is physically unresolved. 0x0EE08 remains on the fixed implicit UBYTE query grid with no physical query identity. ROM scalars 0x0848A, 0x0848B and 0x08550 remain raw/unresolved. The 0x0F136/0x0F13E/0x0F146/0x0F326 byte-difference pattern does not justify semantic promotion.

## Validation boundary

The v5-specific regression passed in SH705x Scanner & Workbench Regression Tests run #472 (`47559750760`). The full scanner/workbench suite concluded FAILURE after 520 tests: one unrelated existing failure in `tools/test_sh705x_discovery_v2.py:231`, `test_opt_in_enhanced_call_window_vs_untouched_baseline` (`36864` received instead of `None`); five tests skipped. No v5 XML regression failed. Work-Order Metadata Validation run #1094 (`47559891674`) passed after a separate metadata-only repair. **RomRaider desktop GUI validation has not been performed.**
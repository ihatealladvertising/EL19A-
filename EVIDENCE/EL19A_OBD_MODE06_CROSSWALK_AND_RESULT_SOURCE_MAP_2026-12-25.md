# EL19A OBD Mode $06 descriptor crosswalk and result-source map

**Date:** 2026-12-25  
**Target:** `VERSA f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N  
**Scope:** descriptor inventory, response/result-source interpretation, and broad OEM monitor-family cross-reference  
**Status:** additive evidence; protocol-family identifications are confidence graded; manufacturer-specific TIDs remain provisional  
**Calibration/XML impact:** none. The Mode $06 descriptor/result table is diagnostic metadata and live result data, not a tunable calibration table.

## 1. Executive result

The table beginning at ROM `0x16750` contains **43 descriptors**, each with a **0x20-byte stride**. The last descriptor begins at `0x16C90`; the row family therefore occupies `0x16750–0x16CAF` (exclusive end `0x16CB0`).

The target code establishes the family as an OBD Mode $06 monitor/test-result definition table:

- OBD response selector `0x46` dispatches to `loc_BAE96`.
- `loc_BAE96` walks the 32-byte records.
- `sub_BADE4` parses one of the repeated source descriptors.
- `sub_BACF2` builds the Mode $06 result records at RAM base `FFFFA058`.
- Each descriptor row supplies three typed, scaled memory-source definitions. These refer to live RAM result/bound fields and, in some cases, ROM constants.

This completes the broad descriptor inventory and provides defensible monitor-family groupings. It does **not** establish every manufacturer-specific TID's exact Nissan test name, nor does it identify every result writer. The descriptor table is a diagnostic reporting structure; it must not be promoted as a tuneable map.

## 2. Complete MID/TID/UASID inventory

| MID | TID | UASID | Descriptor ROM | Working family |
|---:|---:|---:|---:|---|
| 01 | 83 | 0B | 16750 | B1S1 upstream A/F sensor |
| 01 | 84 | 0B | 16770 | B1S1 upstream A/F sensor |
| 01 | 85 | 0B | 16790 | B1S1 upstream A/F sensor |
| 01 | 86 | 0B | 167B0 | B1S1 upstream A/F sensor |
| 01 | 87 | 04 | 167D0 | B1S1 family; individual test unresolved |
| 01 | 88 | 04 | 167F0 | B1S1 family; individual test unresolved |
| 01 | 89 | 84 | 16810 | B1S1 family; individual test unresolved |
| 01 | 8A | 84 | 16830 | B1S1 family; individual test unresolved |
| 01 | 8B | 0B | 16850 | B1S1 family; individual test unresolved |
| 02 | 07 | 0C | 16870 | B1S2 downstream O2 sensor |
| 02 | 08 | 0C | 16890 | B1S2 downstream O2 sensor |
| 02 | 80 | 0C | 168B0 | B1S2 family; manufacturer-specific test unresolved |
| 02 | 81 | 0C | 168D0 | B1S2 family; manufacturer-specific test unresolved |
| 21 | 80 | 01 | 168F0 | Catalyst monitor, B1 |
| 21 | 82 | 01 | 16910 | Catalyst monitor, B1 |
| 39 | 80 | 0C | 16930 | EVAP fuel-cap monitor family |
| 3B | 80 | 05 | 16950 | EVAP leak monitor, ~1 mm class lead |
| 3C | 80 | 05 | 16970 | EVAP smaller-leak monitor family |
| 3D | 83 | 0C | 16990 | EVAP purge-flow monitor family |
| 41 | 81 | 0B | 169B0 | B1S1 upstream A/F sensor heater |
| 42 | 80 | 0C | 169D0 | B1S2 downstream O2 sensor heater |
| 81 | 80 | 2F | 169F0 | Fuel-system monitor; percentage result |
| 81 | 81 | 24 | 16A10 | Fuel-system family; count-based test unresolved |
| A1 | 80 | 24 | 16A30 | General misfire monitor |
| A1 | 81 | 24 | 16A50 | General misfire monitor |
| A1 | 82 | 24 | 16A70 | General misfire monitor |
| A1 | 83 | 24 | 16A90 | General misfire monitor |
| A1 | 88 | 24 | 16AB0 | General misfire monitor |
| A1 | 89 | 24 | 16AD0 | General misfire monitor |
| A1 | 8A | 24 | 16AF0 | General misfire monitor |
| A1 | 8B | 24 | 16B10 | General misfire monitor |
| A1 | 8C | 24 | 16B30 | General misfire monitor |
| A1 | 91 | 24 | 16B50 | General misfire monitor |
| A1 | 92 | 24 | 16B70 | General misfire monitor |
| A1 | 93 | 24 | 16B90 | General misfire monitor; excess-emissions test lead |
| A2 | 0B | 24 | 16BB0 | Cylinder 1 misfire counter, ten-cycle EWMA |
| A2 | 0C | 24 | 16BD0 | Cylinder 1 misfire counter, current cycle |
| A3 | 0B | 24 | 16BF0 | Cylinder 2 misfire counter, ten-cycle EWMA |
| A3 | 0C | 24 | 16C10 | Cylinder 2 misfire counter, current cycle |
| A4 | 0B | 24 | 16C30 | Cylinder 3 misfire counter, ten-cycle EWMA |
| A4 | 0C | 24 | 16C50 | Cylinder 3 misfire counter, current cycle |
| A5 | 0B | 24 | 16C70 | Cylinder 4 misfire counter, ten-cycle EWMA |
| A5 | 0C | 24 | 16C90 | Cylinder 4 misfire counter, current cycle |

## 3. Strongest individual identification: per-cylinder misfire counters

The A2–A5 records form a consistent four-cylinder array. All eight descriptors use UASID `0x24` (count units; one count per bit) and 16-bit result values.

| MID / cylinder | TID 0B: ten-cycle EWMA source | TID 0C: current-cycle source |
|---|---:|---:|
| A2 / cylinder 1 | `FFFFB46E` | `FFFFB464` |
| A3 / cylinder 2 | `FFFFB470` | `FFFFB466` |
| A4 / cylinder 3 | `FFFFB472` | `FFFFB468` |
| A5 / cylinder 4 | `FFFFB474` | `FFFFB46A` |

The TID meanings are independently corroborated by several published Mode $06 manufacturer definitions (GM GMLAN, Mitsubishi, Honda, Subaru, and Volvo data). Honda's description also gives the EWMA relationship as current count weighted by 0.1 plus prior average weighted by 0.9. The repeated target-side cylinder/address pattern and UASID confirm that these are diagnostic misfire counts rather than calibration tables.

**Confidence:** high for per-cylinder identity, units, and TID 0B/0C roles. The values are Mode $06 diagnostic outputs; do not treat them as misfire-threshold calibration surfaces.

## 4. Broad monitor-family crosswalk

The following is the best-supported family-level interpretation. The numeric MID groups are useful semantic anchors, but a donor TID match is not automatically an exact Nissan TID definition.

| MID | Working family | Confidence / boundary |
|---:|---|---|
| 01 | Bank 1 Sensor 1 upstream A/F sensor monitor | High at family level. TIDs 83–86 have close cross-OEM A/F sensor continuity/conduction, range, and response-test matches. TIDs 87–8B remain individually unresolved. |
| 02 | Bank 1 Sensor 2 downstream O2 sensor monitor | High at family level. TIDs 07/08 are especially strong generic minimum/maximum sensor-voltage test matches; TIDs 80/81 remain manufacturer-specific. |
| 21 | Bank 1 catalyst monitor | High at family level; TIDs 80/82 are manufacturer-specific and their individual test labels remain open. |
| 39 | EVAP fuel-cap missing monitor family | Moderate family-level cross-reference. Renault DDT contains UDS identifier 22F639 labelled for fuel-cap-missing monitoring; it is not the same protocol identifier as Mode $06 MID 39. |
| 3B | EVAP leak monitor, approximately 1 mm / 0.04-inch class | Moderate family-level cross-reference. Renault DDT UDS identifier 22F63B describes a 1 mm leak diagnostic; this is not proof of exact Mode $06 TID equivalence. |
| 3C | EVAP smaller leak monitor, approximately 0.5 mm / 0.02-inch class | Moderate family-level cross-OEM Mode $06 lead. No direct Renault 22F63C match was found. |
| 3D | EVAP purge-flow monitor | Moderate family-level cross-OEM match; exact TID 83 label remains provisional. |
| 41 | Bank 1 Sensor 1 upstream A/F sensor heater | High at family level from Mode $06 cross-OEM mapping. |
| 42 | Bank 1 Sensor 2 downstream O2 sensor heater | High at family level from Mode $06 cross-OEM mapping. |
| 81 | Fuel-system monitor family | High at family level. TID 80 is a percent result (UASID 2F); TID 81 is count-based (UASID 24) and unresolved. |
| A1 | General misfire monitor | High at family level. A1 TID 93 is a plausible excess-emissions misfire test from Volvo/Jaguar cross-references; keep the individual label provisional because TIDs above 0x80 are manufacturer-defined. Target has no corresponding TID 94 entry. |
| A2–A5 | Per-cylinder misfire monitor | High. See the exact counter mapping above. |

### Important cross-reference separation

Renault DDT identifiers `22F639`, `22F63B`, `22F641`, `22F642`, `22F681`, and `22F6A1` are manufacturer-specific UDS data identifiers (service `0x22`). They are useful semantic/schema references for EVAP, heater, fuel-system, and misfire diagnostic families, but they are **not** literal OBD Mode $06 MIDs or TIDs. In particular, do not map the DDT suffixes 641/642 numerically onto Mode $06 MIDs 41/42: the target Mode $06 family assignment follows the Mode $06 cross-OEM references, not coincident identifier suffixes.

The donor `19BE2A.xdf` is VQ40DE metadata, not an EL19A target symbol source. No direct target-side XDF identity or scaling claim is made here. The CF48D material is a different ECU/application and serves only as an architectural cross-check.

## 5. UASID / unit decoding

| UASID | Current decoding | Notes |
|---:|---|---|
| 01 | Unsigned raw | No physical unit assigned. |
| 04 | Unresolved | Do not infer from neighboring records. |
| 05 | Unsigned raw, 0.0000305 per bit | Physical unit not established for these target records. |
| 0B | Voltage, 0.001 V per bit | Used by several upstream A/F sensor results. |
| 0C | Voltage, 0.01 V per bit | Used by downstream sensor and EVAP/purge family records. |
| 24 | Counts, one count per bit | Used by misfire records and MID 81 TID 81. |
| 2F | Percent, 0.01% per bit | Used by MID 81 TID 80. |
| 84 | Signed raw, 0.001 per bit | Physical unit not established. |

These are decoded UASID conventions, not proof that every value in a family has the same physical meaning. Keep `0x04` unresolved.

## 6. MID 02 TIDs 07/08: downstream sensor voltage extrema

MID 02 TIDs 07 and 08 use UASID `0x0C`, decoded as voltage at 0.01 V per bit. Their TID values have clean SAE/generic Mode $06 cross-reference matches for minimum and maximum sensor voltage over the test cycle. This is one of the more specific non-misfire mappings in the inventory.

The other MID 02 entries, TIDs 80 and 81, are not assigned those generic meanings. They remain separate manufacturer-specific tests.

## 7. MID 81 TID 80: target-side percentage result trace

Descriptor `0x169F0` (MID 81 / TID 80 / UASID 2F) reads:

- test value: `U16[FFFFA05C]`;
- minimum: `U16[FFFFA05E]`;
- maximum source: `U8[ROM 0x08975] × 100`.

The target calculation in `sub_BACF2` converts `U16[FFFFB318]` to the test-value field `FFFFA05C` using `floor(value × 100 / 256)`. A separate initialization path in `sub_288B4` writes `0x6400` to `FFFFB318`; under this conversion that produces `10000` UASID units, i.e. 100.00% with UASID `0x2F`.

The ROM bound bytes are `0x08976 = 0x4D` (minimum source) and `0x08975 = 0x85` (maximum source), each multiplied by 100 in the descriptor calculation. This is a diagnostic percentage result, **not** a direct live STFT/LTFT read and not a tunable fuel-trim map.

MID 81 TID 81 at `0x16A10` reads `U8[FFFFB316]`, uses a ROM maximum at `0x83F6`, and reports UASID `0x24` counts. Its individual meaning remains unresolved.

## 8. Result storage and writer boundary

The Mode $06 descriptors read live RAM result slots. The response/serialization code is not itself the calculation producer. Literal static XREFs do not directly enumerate the result writers because the descriptor records indirect through RAM addresses/shared result structures.

Important clusters from this pass:

| Monitor group | Result RAM locations / related bounds |
|---|---|
| MID 01 | `FFFFB3F4–FFFFB41E`, `FFFFA066–FFFFA06E`; ROM references include `0x9168`, `0x9590`, `0x95A2`, `0x95A4`, `0x96E8` |
| MID 02 | `FFFFB44C–FFFFB44F`; ROM references include `0x85A7`, `0x8C0A`, `0x8C23`, `0x8C24` |
| MID 21 | `FFFFB420`, `FFFFB422`; related RAM `FFFFB37C`, `FFFFB442` |
| MID 39 | `FFFFA058`; ROM reference `0x86E7` |
| MID 3B / 3C | `FFFFB428`, `FFFFB42A`; ROM reference `0x88E3` |
| MID 3D | `FFFFB446`, `FFFFB448` |
| MID 41 | `FFFFB402`; ROM references `0x913A`, `0x913C` |
| MID 42 | `FFFFB31D`; ROM references `0x8C0C`, `0x8C0D` |
| MID 81 | `FFFFA05C`, `FFFFA05E`, `FFFFB316`, `FFFFB318`; ROM references `0x83F6`, `0x8975`, `0x8976` |
| MID A1 | `FFFFB42C–FFFFB440`; shared limit/result fields include `FFFFB408`, `FFFFB410`, `FFFFA060`, `FFFFA062` |
| MID A2–A5 | `FFFFB464–FFFFB474` |

The MID A1 block contains twelve entries (TIDs 80–83, 88–8C, and 91–93). Do not count it as thirteen.

This is a result-source inventory, not a complete producer census. A missing direct literal XREF is not evidence that a writer does not exist; the next trace must follow the shared result-state update paths or the producer's indirect destination.

## 9. Separate active calibration lead: ROM 0x0E9AC

The same broad pass checked whether an M4R threshold-curve lead might explain a Mode $06 misfire result. Keep the objects separate:

- M4R master-tree metadata gives a weak `id_knks_thd_add` lead for an operating-monitor threshold curve, classified as weak/unresolved and cross-architecture.
- In the EL19A target, ROM `0x0E9AC` is actively read by two code paths: `0x55FFA` and `0x7D072`. Both use axis `0x0F51E` and helper `sub_22F28`. The curve values descend approximately 30 to 4 over an axis spanning 10 to 160.
- This proves an active target threshold lookup, but the two callers have not established that it is a misfire or knock threshold. Do not label `0x0E9AC` from the M4R name.
- CF48D has three 16×16 UBYTE misfire maps at `0x9EF1`, `0x9CF1`, and `0x9DF1`, using CF48D axes `0xB369` and `0xB389`. These are different-application references only; no address or calibration identity transfers to f501.

## 10. Confidence and disposition

**Promote as diagnostic semantic conclusions (not calibration definitions):**
- Mode $06 table at `0x16750`: 43 rows, 0x20 stride — high confidence.
- A2–A5 cylinder counter mapping and TID 0B/0C roles — high confidence.
- MID 01/02/21/41/42/A1/A2–A5 monitor-family grouping — high confidence at family level, subject to the individual TID limits above.
- MID 02 TID 07/08 voltage extrema — high confidence generic cross-reference.
- MID 81 TID 80 percent result calculation — high confidence target-side dataflow.

**Keep provisional / unresolved:**
- Individual manufacturer-specific TIDs within MID 01, MID 02, MID 21, MID 81 and most of MID A1.
- Exact Nissan semantics for EVAP TIDs 39/3B/3C/3D beyond their monitor-family cross-reference.
- UASID `0x04` and physical meaning of UASID `0x05` / `0x84` values.
- Writers for the descriptor-indirected RAM result fields.
- Meaning of the active `0x0E9AC` threshold curve.

## 11. Next bounded work

1. Keep the descriptor-response implementation and semantic crosswalk closed as a broad inventory; do not start a new scanner or repeat the full inventory.
2. If a follow-up is warranted, prioritize a small producer-side sample for A2–A5 result slots and MID 01/MID 02 result slots by following shared state updates, not by rerunning literal XREF searches.
3. Resolve only the high-payoff residual individual tests: MID 01 TIDs 87–8B, MID 02 TIDs 80/81, MID 21 TIDs 80/82, MID 81 TID 81, and A1 TIDs other than the TID 93 lead.
4. Keep `0x0E9AC` on its own work path until the actual callers reveal its monitor/control role.

## 12. Change control

- Record-only additive update.
- No ROM bytes or source disassembly modified.
- No RomRaider XML or XDF changed.
- No work order created, claimed, closed, or otherwise changed.
- No scanner/tool code changed.
- The previously published `EVIDENCE/EL19A_RUNTIME_DATA_BLOCK_16678_INVESTIGATION_2026-12-24.md` remains intact and continues to document the earlier unresolved state; this note is its additive successor for the Mode $06 subregion only.

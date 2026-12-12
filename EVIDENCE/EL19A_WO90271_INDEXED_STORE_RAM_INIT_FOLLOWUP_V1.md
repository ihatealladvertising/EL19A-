# WO90271 — Indexed-store and RAM initialization follow-up V1

**Disposition:** RECORD_ONLY. Parent WO90271 remains IN_PROGRESS; integration gate remains UNLOCKED. WO90272–WO90275 were not modified. No ROM, calibration, LST, A2L/XML, scanner/tooling, Findings, or family-index changes.

## Pinned target

- ROM: VERSA f501.bin, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, FID `8CMCKRN5`, SH705822N.
- Listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Relevant source-pair offsets from GBR/work-area base `FFFF2F00`: A `0x0E3–0x0E4`; B `0x129–0x12A`; C `0x1BB–0x1BC`.

## 1. Indexed-store narrowing

The existing source-writer audit preserves 252 EADICT indexed-store candidates with base `FFFF2F00` and 397 WO65118 unresolved indexed-store sites annotated with that base. They are different populations and are not additive.

A separate exploratory linear register-definition pass over the pinned LST identified 313 explicit indexed stores whose base register was locally established as `FFFF2F00`. In 308 stores, the local pass recovered a constant R0 index; five remained unknown. None of the 308 recovered index/width spans intersects any of the three source-pair byte ranges. The five unknown-index sites remain unresolved. The pass is a local linear def-use filter, not a path-sensitive CFG proof; it does not promote or globally exclude any candidate. It should be used to prioritize CFG review, not replace the two preserved unresolved-index snapshots.

The exact previously resolved `sub_B0850` stores remain bounded negatives:
- `0xB0934 -> FFFF331F`
- `0xB0960 -> FFFF320D`
- `0xB096E -> FFFF3127`
- `0xB0986 -> FFFF317D`
- `0xB09AA -> FFFF331E`

None intersects A, B or C. The stale EADICT `FFFF3028` pair-B candidate remains corrected by WO65803 to `FFFF2F94` at PCs `0x64D7C/0x64DA6`.

**Disposition:** BOUNDED_NEGATIVE for recovered constant-index spans only; unresolved for five local unknowns and all remaining path-sensitive/pointer-based candidates. No upstream writer or physical meaning is assigned to the three service source pairs.

## 2. FFFF3348 initialization and bulk-copy paths

The exact target instruction sequence remains:
- `sub_35F38`: PC `0x35F6C` reads `U8[FFFF3348]`;
- PC `0x35F8A` reads the same previous-sample byte;
- PC `0x35FC8` writes current `U8[FFFF8591]` to `FFFF3348`.

The listing's only explicit `memory_copy_bytes` helper is at `0x53C`. It copies a byte count from source R5 to destination R4. All four checked callsites have non-`FFFF2F00` destinations:
- `0x87C` in `ripemd160_calculate_digest`: destination is the local stack buffer (R4 = R15 + 0x14).
- `0x4170` in `sub_4150`: destination is the HCAN1 message-buffer region (R4 = HCAN1 MB28 base), not the 2F00 work area.
- `0x42EA` in `sub_42DA`: destination is the local stack buffer (R4 = R15).
- `0x433E` in the following CAN receive path: destination is the local stack buffer (R4 = R15).

The normal reset vector reaches `Poweron_Reset` at `0x264C`, which calls `sub_2AA4` and then `sub_3A0`. The examined `sub_2AA4` initialization chain includes `sub_275C`, whose explicit fill loops initialize separate ranges `FFFF7000–FFFF7234`, `FFFF7238–FFFF7240`, `FFFF7244–FFFF7247`, `FFFF8000–FFFF825D`, `FFFF8260–FFFF83CC`, `FFFF83D0–FFFF83E0`, and `FFFF83E4–FFFF840C`. These ranges do not include `FFFF3348` or the `FFFF2F00` work area. The remaining early reset helpers examined in this chain configure peripheral registers; no write to `FFFF3348` is established there.

This narrows the known startup fill and named bulk-copy paths, but does not exclude an alternate startup path, an unlabelled copy/clear loop, a dynamic pointer write, retained-RAM behavior, or a later runtime writer. The first-read value of `FFFF3348` therefore remains unresolved.

## 3. Next discriminator

1. Path-sensitively resolve the five constant-index-pass unknowns and the EADICT/WO65118 residual candidates only where local CFG shows a possible effective-address span intersecting A/B/C. Stop on a proven transfer origin per pair; do not perform another unbounded global writer census.
2. Continue the `FFFF3348` search through the remaining startup callees and any RAM block-copy/clear helper whose destination interval can include `FFFF3348`. Require destination pointer plus copy extent, or a concrete indexed effective address; do not infer from a base pointer alone.
3. Preserve `sub_35F38)'s current previous-sample role and the corrected separate PID accumulator ownership. No VSS/odometer identity, distance unit, sensor source, or sample cadence is inferred.

**Evidence boundary:** the exploratory 313-store pass is not a path-sensitive CFG analysis. Its 308 constant-index negatives are bounded leads only; the five unknowns and preserved 252/397 unresolved snapshots remain open.

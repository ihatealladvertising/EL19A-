# EL19A ETC, Torque, Dashpot and Transmission-Diff Trace V1

**Work order:** WO90042  
**Target:** Nissan EL19A / MR18DE / SH7058 / FID 8CMCKRN5.  
**Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Active output:** CALIBRATIONS/EL19A_SH7058_tunable_v5.xml.  
**Disposition:** Bounded target-reader, axis-role, placement and software-dataflow completion. Physical names and units remain raw wherever target evidence does not establish them.

## Result

WO90042 resolves target-side query orientation, diagnostic-anchored RPM conversion for the axes that consume FFFF85B2, correction-bank placement relationships, and first output/blend consumers for the principal ETC/torque-family surfaces. It does not establish that every surface represents pedal position, torque, throttle angle or a particular transmission mode. v5 therefore advances the working definition without inventing those semantics.

v5 contains **315 top-level calibration objects, 341 axes and 656 inline scaling declarations**, with zero root-level scaling declarations. It is an additive successor to v4; v1–v4 remain preserved.

## 1. Snapshot-derived RPM axes: 0x0B756 and 0x0B956

U16 FFFF85DA is copied to U16 FFFF85B2 by sub_20DCE's 40-byte mirror block at PC 0x20F08. Mode 01 PID 0x0C serializes FFFF85DA using 12.5 RPM per source count. Both map readers consume FFFF85B2 directly, so their associated ROM breakpoints can use x × 12.5 RPM without inferring the timer clock.

- **0x0B756:** sub_22CF8 at 0x39FE2. X=ROM axis 0x0FCFC, queried by U16 FFFF85B2, now RPM x12.5. Y=0x0FD3C, queried by U16 FFFF8494, remains raw. Result FFFF86E2 later contributes to FFFF3456. Stored X values 96..320 display as 1200..4000 RPM.
- **0x0B956:** sub_22D30 at 0x96A08. X=0x10994, queried by U16 FFFF8494, remains raw. Y=0x0FDAC, queried by U16 FFFF85B2, now RPM x12.5. Result FFFF27DE has a first identified consumer at PC 0x972DE.

v4 reversed both maps' X/Y roles and put the RPM conversion on the wrong vector. v5 corrects both the child-table roles and their RomRaider scaling references. FFFF8494 remains raw; no RPM/load/pedal/torque identity is assigned to it.

The 0x0B7D6 companion remains a separate constant 0x8000 neutral contribution. WO65180 records 0x0B756 and 0x0B7D6 as sequential parallel accumulator contributions ending at FFFF3456 and FFFF3458, not an exclusive normal/alternate selection. The final physical meaning of those output accumulators is unresolved.

## 2. Correct mirror placements: C756/C956 and 119C4/11BC4

The original WO90042 shorthand pairing was wrong. Target payload comparisons and reader records establish:
- 0x0C756 ↔ 0x119C4.
- 0x0C956 ↔ 0x11BC4.
- 0x0C756 and 0x0C956 are separate 16×16 UWORD surfaces.
- Normal axes are X=0x0FCBC and Y=0x0FCDC; mirror axes are X=0x1298E and Y=0x129AE. Physical units remain unresolved and the vectors stay raw.

Normal sub_22D30 calls at 0x6BB24 and 0x6BB40 stage results at FFFF1570 and FFFF1572. Mirror sub_230B0 calls at 0x69CC4 and 0x69CA8 stage results at FFFF1768 and FFFF176A. Different consumer counts do not establish a physical drive/neutral or CVT/AT mode identity. v5 adds the missing target-backed C956 and 119C4 placements and corrects the XML X/Y roles.

## 3. Signed-centred CD56/11FC4 relationship

0x0CD56 and 0x11FC4 are byte-identical placements with distinct axes:
- Normal: X=0x0E2C9 (UBYTE raw), Y=0x0FEC0 (UWORD raw).
- Mirror: X=0x128AE (UBYTE raw), Y=0x129EE (UWORD raw).

The target-side row-wise consumer at sub_690C6 reads 0x0CD56 and uses U16 FFFF1D72 + 0x8000 as a centred query against 0x0FEC0, staging results at FFFF1614 and FFFF161A. FFFF1D72 is itself produced by a prior lookup in this family; signed-centred self-re-entry is established, but physical engineering units are not. 0x0FEC0 retains its separate curve/axis dual role.

## 4. Weighted correction pairs: D456/D656 and 121C4/123C4

The exact mirror pairs are 0x0D456 ↔ 0x121C4 and 0x0D656 ↔ 0x123C4. D456 and D656 are independent surfaces, not copies of one another. Normal axes are X=0x0F6F2 and Y=0x1133A; mirror axes are X=0x128DE and Y=0x12E18. Physical domains remain raw UWORD.

WO65347 proves that both normal entries are called sequentially. Their results FFFF10C6 and FFFF10C8 are weighted with U16 FFFF158C:
((65536 - w) * FFFF10C6 + w * FFFF10C8) >> 16 -> U16 FFFF1002.

Both mirror entries are also called sequentially; results FFFF1732 and FFFF1734 are blended using the same weight:
((65536 - w) * FFFF1732 + w * FFFF1734) >> 16 -> U16 FFFF1028.

These are weighted software correction surfaces, not mutually exclusive transmission-mode banks. The target evidence does not establish torque, pedal, throttle or actuator units. v5 adds target-backed D656 and 123C4 and fixes all X/Y roles.

## 5. Dashpot and adjacent curves

- **0x0E678 / 0x0E688:** preserve the user-finalized screenshot values and 0–6000 RPM presentation axis. This is a scoped display exception. Runtime sub_22E10 uses an implicit 0,16,…,240 grid and q=min(U16 FFFF85AE >> 1, 0xFF); timer-to-RPM equivalence and airflow units remain unproven.
- **0x0EE08:** sub_22E10 calls at 0x3BEAC, 0x3BEC6 and 0x3F3C8 use a fixed UBYTE query grid 0,16,…,240 with final-point clamp. Query producer and physical units remain unresolved; keep raw.
- **0x0EFA4:** FND-000038 records an additional sequential QDSPT-family contribution. Result staging at FFFF13EA is consumed in sub_4110C with x4 arithmetic and contributes to UWORD FFFF1014. Physical units and actuator endpoint remain unresolved.
- **0x0848A / 0x0848B / 0x08550:** remain unresolved raw ROM scalars. Keep ROM addresses distinct from similarly numbered FFFF RAM addresses; do not invent ms, percent or Celsius conversions.
- **0x0F136 / 0x0F13E / 0x0F146 / 0x0F326:** retain as raw or constant/static-index items. Byte-difference patterns alone do not establish function or physical units.

## 6. Structural hold: 0x0D8D6 / 0x0DAB6

0x0D8D6 is a 16×16 UWORD map ending at 0x0DAD5. 0x0DAB6 is a 16×1 UWORD object whose declared extent lies inside the map's final 32 bytes. Existing structural audits classify both as HOLD_STRUCTURAL_CONFLICT. The evidence does not justify selecting one geometry, merging them, or treating one as a proven alias. v5 excludes both from the active XML while retaining the evidence and unresolved boundary.

## 7. Definition and validation

v5 is built directly from v4; v1–v4 remain unchanged. The regression checks strict XML validation, axis reference and inline scaling agreement, corrected RPM/query axes, all corrected mirror/X/Y roles, the four added target placements, the two held objects' exclusion, and exact preservation of axis data vectors across retained v4 tables.

RomRaider desktop GUI import remains outstanding and has not been claimed.

## 8. Formal records and remaining boundaries

Formal records: FND-000041 and REC-000044. Prior source reports: WO65180, WO65191, WO65293, WO65296, WO65323, WO65347 and WO70097. RPM source lineage: REC-000041. E678/E688 display exception: FND-000001 / REC-000001. Sequential 0x0EFA4 contribution: FND-000038.

Unresolved: the physical domain of U16 FFFF8494; physical names and units for C756/C956, CD56/11FC4 and weighted D456/D656 correction families; terminal physical roles for FFFF3456/FFFF3458, FFFF1002/FFFF1028 and FFFF1570/FFFF1572; E678/E688 timer-to-RPM runtime conversion; and 0x0EE08 query producer/domain.

**WO90042 disposition:** bounded target-reader, structure, axis-role and software-dataflow investigation complete. Engineering-unit claims are promoted only where target query and conversion are established; other axes and data remain raw.

# WO90303 — FFFF9878 shared-query cohort audit

**Status:** BOUNDED COMPLETE  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**V22 input:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (373,492 bytes; Git blob SHA-1 `d7c58fb9d93cca479a307d8d269cdb73afec94c0`)  
**Scope:** Reported eleven-member U16[FFFF9878] cohort only. No XML edits.

## Executive finding

The reported eleven-address list is not homogeneous. Direct inspection of the pinned V22 XML and existing target-side query traces establishes:

- **Ten addresses are 16-point U16 lookup tables queried by U16[FFFF9878].**
- **0x09F7E is not a member of that U16 cohort.** V22 defines it as a 4×4 UBYTE 3D object with a different explicit Y axis at 0x0DE7E. The current evidence packet does not establish an FFFF9878 query for it. It was incorrectly included in the reported eleven-address batch and must be treated as a separate structural object, not silently counted as an eleventh cohort member.

This corrects the earlier eleven-table batch description. The ten genuine cohort members are:

`0x10206, 0x10226, 0x10246, 0x10CC2, 0x10CE2, 0x12A4E, 0x12A6E, 0x12A8E, 0x12D18, 0x12D38`.

## 1. Member inventory and V22 geometry

All ten confirmed query members are 16-point U16_BE 2D lookup objects (16×1), with explicit axes:

| Address | V22 geometry/storage | Axis | Caller / selection | Immediate sink |
|---|---|---|---|---|
| 0x10206 | 2D 16×1 U16_BE | 0x109B4 | sub_6F69E; selector bit clear | FFFF2B4E |
| 0x10226 | 2D 16×1 U16_BE | 0x109B4 | sub_6F69E; selector bit clear | FFFF2B50 |
| 0x10246 | 2D 16×1 U16_BE | 0x109B4 | sub_6F69E; selected scale lookup | FFFF29AC |
| 0x10CC2 | 2D 16×1 U16_BE | 0x109B4 | sub_6F69E; selector bit set | FFFF2B4E |
| 0x10CE2 | 2D 16×1 U16_BE | 0x109B4 | sub_6F69E; selector bit set | FFFF2B50 |
| 0x12A4E | 2D 16×1 U16_BE | 0x12C3E | sub_6F8EC; selector bit clear | blend staging FFFF2C76 |
| 0x12A6E | 2D 16×1 U16_BE | 0x12C3E | sub_6F8EC; selector bit clear | blend staging FFFF2C76 |
| 0x12A8E | 2D 16×1 U16_BE | 0x12C3E | sub_6F8EC; selected scale lookup | FFFF2C8E |
| 0x12D18 | 2D 16×1 U16_BE | 0x12C3E | sub_6F8EC; selector bit set | blend staging FFFF2C76 |
| 0x12D38 | 2D 16×1 U16_BE | 0x12C3E | sub_6F8EC; selector bit set | blend staging FFFF2C76 |

V22's axis metadata identifies 0x109B4 and 0x12C3E as normalized APS internal-count axes (not percent). The V22 labels/scalings for individual curves vary; the target-side facts below take precedence over any donor symbol association.

### Discrepant address 0x09F7E

V22 entry:
- Type: 3D, 4×4.
- Storage: UBYTE, big-endian byte storage.
- Explicit Y axis: 0x0DE7E, four entries.
- V22 category currently says `[System & Non-Tunable // Constant Surfaces]`.

The category label is a definition annotation, not independent proof of runtime non-use. No FFFF9878 reader/caller is established in the evidence reviewed for 0x09F7E. Its membership in the eleven-address query batch is **NOT SUPPORTED**. Keep it outside this cohort and preserve its separate classification pending its own target consumer audit.

## 2. Shared query contract

The reader/query evidence identifies U16[FFFF9878] as an unsigned 16-bit query value. The two reader contexts are distinct:

- `sub_6F69E` uses the 16-point axis at 0x109B4 for the first family.
- `sub_6F8EC` uses the 16-point axis at 0x12C3E for the second family.

No signed query interpretation is present in the cited reader records: the helper argument is passed as a UWORD query. Do not infer a physical unit from the UWORD width.

The query value is staged from U16[FFFF992E] by the `sub_20DCE` block snapshot at 0x20F48:

`U16[FFFF9878] <- U16[FFFF992E]`

The source word is written at 0x65226 by `sub_65174` as:

`base = max(0, U16[FFFF9858] - U16[ROM 0x942E] - 6)`

then capped by the selected ceiling (800 or 1000), with the documented FFFF361B.bit2 override selecting 800. The ROM word at 0x942E is 8. This establishes the numeric producer expression and copy relation, but **does not establish the physical meaning of FFFF9858**.

The snapshot routine copies a 0xB6-byte block from FFFF9916 to FFFF9860. This proves field correspondence; it does not prove the snapshot always precedes every consumer or establish runtime freshness.

## 3. Consumer topology and selector logic

### Family A — sub_6F69E, axis 0x109B4

The selector is `U8[FFFF1E13].bit3`:

- Clear: query 0x10206 and 0x10226.
- Set: query 0x10CC2 and 0x10CE2.

The paired results are staged at FFFF2B4E and FFFF2B50. They are blended using U16[FFFF28E6] (table 0x0C3D6), producing FFFF2286. A further lookup through 0x10246 supplies the scaling factor at FFFF29AC; when the optional factor path is not selected, the factor is 0x8000. The result is scaled/clamped and written to U16[FFFF1000] at 0x6F884. Existing CFG evidence identifies downstream consumers at 0x0C756, 0x10266 and 0x10D42.

Thus 0x10246 is not merely a companion data curve: it is a separate same-query scaling lookup in the same calculation path.

### Family B — sub_6F8EC, axis 0x12C3E

The same selector bit selects:

- Clear: 0x12A4E and 0x12A6E.
- Set: 0x12D18 and 0x12D38.

The paired values are blended into FFFF2C76. A separate lookup through 0x12A8E supplies the factor at FFFF2C8E, which scales the blend to FFFF2C78. This is a separate output path from Family A; shared query source does not make the axes or outputs interchangeable.

## 4. Classification of FFFF9878

**Confirmed:** UWORD query input to two distinct lookup families, with unsigned 16-bit argument width.

**Not a table selector:** the selector between curve variants is FFFF1E13.bit3, not FFFF9878. FFFF9878 is the numeric interpolation/query input passed to each lookup.

**Not proven physical domain:** upstream source FFFF9858 remains unresolved. The V22 normalized APS internal-count axis labels are consistent with the target-side family and V22 axis metadata, but they do not independently identify the physical origin of FFFF9858 or prove a pedal sensor calibration/voltage conversion.

**Update cadence/freshness:** unresolved. A block snapshot is established; scheduling and guarantee of freshness relative to each lookup reader are not.

## 5. Evidence and limitations

Reviewed:
- `CONTROL/WO90303.md` — scope, gates, acceptance.
- `CONTROL/WO90300.md`, `CONTROL/WO90301.md`, `CONTROL/WO90311.md` — prerequisite status and V22 baseline context.
- `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` — direct inspection of all eleven storage-address entries.
- `EVIDENCE/EL19A_WO90232_CFG_QUERY_EXPANSION_V7.md` and companion TSV — target query, reader, selection, and consumer traces.
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF9878_QUERY_SOURCE_PROVENANCE_V1.md` — corrected FFFF9878 read effective address, source/snapshot chain, and FFFF9858 boundary.
- `CONTROL/WO90232.md`, `CONTROL/WO90043.md`, `FINDINGS/records/FND-000068.md` — related consumer/axis corrections.

No new LST disassembly was performed in this bounded pass; target instruction-level assertions above are inherited from the cited existing trace artifacts. The V22 XML was read directly. The Git blob SHA-1 is recorded only as an object identifier, not mislabeled as a SHA-256.

## 6. Acceptance

- [x] All eleven reported addresses enumerated.
- [x] Ten actual U16[FFFF9878] members identified with V22 geometry and target reader/caller evidence.
- [x] The 0x09F7E discrepancy documented; not falsely promoted as an eleventh cohort member.
- [x] Query width/signedness recorded as UWORD/unsigned.
- [x] Two distinct axes, caller contexts, selector branches, and output paths kept separate.
- [x] Producer expression and snapshot copy recorded.
- [x] Physical domain and runtime freshness remain explicitly unresolved.
- [x] No physical semantics inferred from donor labels.
- [x] No XML, ROM, LST, A2L, scanner, or unrelated WO changes.

**Result:** WO90303 bounded objective satisfied by correcting the reported cohort membership and preserving the unresolved upstream domain/freshness boundary.

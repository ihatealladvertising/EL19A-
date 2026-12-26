# EL19A Gemini-path residual ROM and V23 gap adjudication — 2026-12-26

**Work order:** `CONTROL/WO90381.md`  
**Disposition:** RECORD_ONLY; target-side structural findings and definition-gap adjudication.  
**Production changes:** none. No ROM, listing, A2L, calibration cell, XML, XDF, generator, scanner, test or CI workflow was modified.

## 1. Pinned target and source boundary

- Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- ROM MD5: `46991697c502052752a2cabcb84c9e27`.
- Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Current main V23 XML: `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`, SHA-256 `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`.
- Current V23 structure read from main: **472 unique roots** (330 2D, 66 3D, 76 1D) and **462 nested axes**.

The report distinguishes target instruction evidence, payload evidence, structural inference, donor-only comparison and unresolved physical semantics. File offsets are not conflated with `FFFFxxxx` RAM addresses. A zero-hit literal pointer scan is not treated as proof of inactivity where computed/indexed access remains possible.

## 2. Executive disposition

The useful new omissions from Gemini's sequence are three target-read structures, not three proven tunable calibration maps:

1. `0x09ADE`: one 8×8 UBYTE constant lookup, 64 cells all `0x64` (100), indexed by two threshold-bin searches.
2. `0x0AFD2` and `0x0AFE2`: two missing 4×4 UBYTE siblings of the already-defined `0x0AFC2`; all three selected payloads are zero-filled and are read through the same helper family.
3. The current V23 root `0x0AFC2` and its two siblings are structural/helper-backed objects, not established varying calibration surfaces. `0x0AFF2` is a separate object and is not part of this three-way branch family.

The `0x0D8D6` / `0x0DAB6` / `0x0DAD6` conflict is an extent/selector issue, not a new map discovery. The 16×16 UWORD surface at `0x0D8D6` occupies `[0x0D8D6,0x0DAD6)`. A computed 0x20-byte row pointer is based at `0x0DAB6), but the known caller bypasses selector zero. The address `0x0DAB6` is physically inside the last 32 bytes of the `0x0D8D6` extent and must not be exposed as a separate overlapping XML object. The current 4×16 root at `0x0DAD6` is the first four rows following that extent; its current “4 Cyl × 16 RPM / Knock Slice” title is not target-proven.

The DTC SupMask question has already been resolved by the 2026-12-26 trace and `FND-000037`: `0x12844–0x12897` is an 84-byte static group/subcode mask vector. It is distinct from the 198-entry descriptor/option pointer list and from the still-unlocated runtime/request status-mask equivalent. OBD Mode $01 support structures around `0x0DFBC` are not the DTC SupMask.

## 3. New target structure: `0x09ADE` threshold-binned 8×8 constant lookup

### 3.1 Exact vectors, index logic and extent

The controlling source is `CONTROL/ARCHIVE/2026-12-13/WO64993.md`; the pinned target listing instructions are in the block at `0x81FE0–0x8203A`.

| Item | Address / values | Target role |
|---|---|---|
| First threshold vector | `0x0DEC8–0x0DECF`: `22 24 26 28 2A 2C 38 40` | Eight ascending UBYTE thresholds; row/bin search |
| Second threshold vector | `0x0DED0–0x0DED7`: `78 7D 82 87 8C 91 96 9B` | Eight ascending UBYTE thresholds; column/bin search |
| First query | `U8[FFFF859C+8]` = `U8[FFFF85A4]` | Compared against first vector |
| Second query | `U8[FFFF84B4+6]` = `U8[FFFF84BA]` | Compared against second vector |
| Lookup payload | `0x09ADE–0x09B1D`, end-exclusive `0x09B1E` | 64 UBYTE values, 8×8 row-major |
| Selected byte | PC `0x82030` | Value read from the indexed 8×8 payload |
| Conditional store | PC `0x8203A` | Store to `FFFF1054+0x13A = FFFF118E` on the equality branch |

Both index loops initialize at 1, compare threshold entries 1 through 7, increment while the query is at or above the current threshold, and saturate at index 8. Index zero is not explicitly searched. The effective byte address is:

`address = (0x09ADE - 9) + 8 × row_index + column_index`

For row and column indices 1 through 8, this selects exactly `0x09ADE–0x09B1D`. No interpolation helper is called; the vectors are discrete threshold/binning vectors, not conventional calibration axes.

All 64 payload cells equal `0x64`. The selected byte is conditionally stored to `FFFF118E) only when `byte FFFF1CA6 == R11` at the comparison around `0x82036`; the alternate branch obtains a separate byte source. This bounds the result path; it does not establish the final physical meaning of the state byte.

### 3.2 Descriptor-bank boundary and semantics

The previously resolved descriptor/configuration bank at `0x09A66` is 30 records × 4 bytes = 120 bytes, `[0x09A66,0x09ADE)`, per `REC-000040`. Therefore `0x09ADE` begins immediately after that bank; it is not the 31st descriptor record and does not overlap the descriptor extent.

`FFFF84BA` is AN27-derived in the signal-path evidence, but the specific physical meaning of its role in this binning routine is not independently promoted here. `FFFF85A4` is treated as a reader-local UBYTE query; its global physical meaning is not inferred from this consumer. Although Gemini suggested a VVT-monitor interpretation, the bounded target path does not prove that label. The defensible classification is **constant threshold-binned monitor/decision lookup; function identity unresolved; not a varying tuneable map**.

This object is absent from V23 and is recorded in `FND-000091`. Its future V24 representation, if included, should be a 8×8 raw UBYTE / non-tunable diagnostic or internal-monitor object with explicit threshold-bin axes, not an RPM/load/Celsius calibration surface.

## 4. Branch-selected 4×4 UBYTE family: `0x0AFC2`, `0x0AFD2`, `0x0AFE2`

The target branch/pointer sequence in `sub_6D750` around `0x6D7AC–0x6D7DE` selects one of three ROM bases and passes the selected base to `sub_22B44`:

| Pointer literal | Selected base | Extent | Payload |
|---|---:|---|---|
| `off_6D948` | `0x0AFC2` | `[0x0AFC2,0x0AFD2)` | 16 UBYTE zeroes |
| `off_6D940` | `0x0AFD2` | `[0x0AFD2,0x0AFE2)` | 16 UBYTE zeroes |
| `off_6D944` | `0x0AFE2` | `[0x0AFE2,0x0AFF2)` | 16 UBYTE zeroes |

The four-point UBYTE vectors supplied to this helper family are `0x0E3EF` and `0x0E3F3`. The existing V23 root `0x0AFC2` already carries these vector children. The exact axis orientation in V23 is X=`0x0E3EF`, Y=`0x0E3F3`; retain that orientation pending any later contradictory target evidence.

Current XML disposition:
- `0x0AFC2`: already present as a 4×4 UBYTE helper-backed constant object.
- `0x0AFD2`: omitted root; new target-reader-backed sibling.
- `0x0AFE2`: omitted root; new target-reader-backed sibling.
- `0x0AFF2`: **not** a fourth member of this pointer-selected family. It is a separate helper-backed 4×4 object with its own reader/axis context (including a separate call near `0x5B3C0)); preserve its separate provenance.

All three selected payloads are zero in this stock ROM. The helper relationship and 4×4 extent are target-backed; physical subsystem identity and tunability are not. Record the structural finding in `FND-000092`. A future V24 XML may expose the missing siblings as constant/non-tunable structural objects, with raw UBYTE scaling and no guessed physical labels.

## 5. Reconcile `0x0D8D6`, `0x0DAB6`, and `0x0DAD6`

### 5.1 Exact extent relationship

- V23 root `0x0D8D6`: 16×16 UWORD BE, 512 bytes, `[0x0D8D6,0x0DAD6)). Its helper path is `sub_22AFC` / `sub_2354C`, with fixed raw query grid `0, 4096, …, 61440) on both dimensions (reuse `FND-000017`).
- Computed row-bank anchor: `0x0DAD6 - 0x20 = 0x0DAB6).
- Selector formula in `sub_434C4`:
  `row_ptr = 0x0DAB6 + 0x20 × U8[FFFF85C4]`.
- Every row is 0x20 bytes = 16 big-endian UWORD values.
- Selector zero would arithmetically select `0x0DAB6`, but the identified caller `sub_436F6` tests the selector and returns by the `sub_435EC` path when it is zero. It bypasses `sub_434C4` at `0x437B8`. The controlling source is `EVIDENCE/EL19A_WO90278_SELECTOR_ZERO_GATE_AND_STARTUP_ORDER_V3.md`; it supersedes the earlier V2 claim that selector zero was consumed by the DAD6 reader.

Thus `0x0DAB6–0x0DAD5` is the final 32-byte row of the physical `0x0D8D6` extent, not a separate independently editable row object. The known DAD6 caller bypasses selector zero, but that fact does not create a non-overlapping standalone extent at DAB6. Retain the bank-zero hold and do not add a root there.

### 5.2 DAD6 row window and selector limits

The current V23 root `0x0DAD6` covers four rows, selectors 1–4:

| Selector | Row start | Row end-exclusive | Target observation |
|---:|---:|---:|---|
| 1 | `0x0DAD6` | `0x0DAF6` | 16 UWORD BE |
| 2 | `0x0DAF6` | `0x0DB16` | 16 UWORD BE |
| 3 | `0x0DB16` | `0x0DB36` | 16 UWORD BE |
| 4 | `0x0DB36` | `0x0DB56` | 16 UWORD BE |

The later controlling V9 record, `EVIDENCE/EL19A_WO90278_EXTENDED_SELECTOR_MAP_AND_DAD6_256_SLOT_BANK_V9.md`, establishes the *addressable byte-selector arithmetic* as a 256-slot, 0x20-byte-stride bank, `[0x0DAB6,0x0FAB6)`, with last row start `0x0FA96`. It also records four all-`0xFF` rows at selectors 5–8 (`0x0DB56`, `0x0DB76`, `0x0DB96`, `0x0DBB6`) and additional structured data in higher slots. This is an addressability/bank-layout result, **not** proof that all 256 slots are valid tuneable calibration curves.

The V9 normal Path-A producer/consumer reconciliation bounds the seeded Path-A selector pipeline to 0–4 after its first status-7 seed, with selector zero bypassing this reader. It does not establish one global physical meaning for `FFFF85C4` or for every possible row family. More recent `WO90377` startup/phase notes establish a separate Path-B initial zero-fill for relevant state bytes; they still do not convert this row selector into a cylinder identifier or establish an RPM query. The bank’s physical purpose remains unresolved.

### 5.3 Correction to the current XML label

V23 currently titles `0x0DAD6` “Knock Detection Threshold / Knock Slice Map (4 Cyl x 16 RPM)”. The target trace establishes:
- a byte selector at `FFFF85C4` for this particular row lookup;
- row stride 0x20 and 16 UWORD cells;
- a query word `U16[FFFF85DA]` supplied to the row helper;
- the first four rows at DAD6, DAF6, DB16 and DB36 are the normal Path-A seeded rows described above.

It does **not** prove:
- that selector values 1–4 correspond to physical cylinders;
- that `FFFF85DA` is RPM or has a specific conversion;
- that the returned row data are knock thresholds or a knock-slice calibration;
- that all rows in the 256-slot addressable bank share one physical calibration meaning.

Therefore the current V23 name is over-specific. `REC-000097` records the correction and preserves the old title as historical context. In V24 use a neutral selector-indexed UWORD row-window name and raw cell/query presentation until physical semantics are independently proven. Do not edit V23 in this package.

## 6. DTC SupMask / descriptor / status-mask separation

The exact 2026-12-26 target trace `EVIDENCE/EL19A_DTC_SUPMASK_DESCRIPTOR_TRACE_2026-12-26.md` and existing `FND-000037` now establish three separate DTC objects:
1. 198×12-byte DTC record array `[0x12E38,0x13780)`;
2. 198-entry big-endian pointer list `[0x13780,0x13A98)` whose entries point to UWORD option/descriptor data, not executable handlers;
3. an 84-byte static group/subcode SupMask vector `[0x12844,0x12898)). In `sub_331E8`, record byte +0 selects the SupMask byte and record byte +1 selects a one-hot subcode bit. The predicate passes 127 of 198 slots in that selector-7 list path.

This is **not** a global “monitor supported” verdict and is not a substitute for the still-unlocated runtime/request-supplied DTC status-mask analogue of M4R `vDTCMASK`. The V23 `0x12844` root is currently a one-byte anchor; a future V24 representation should declare the established 84-byte vector with raw UBYTE values and a clear non-tunable diagnostic classification.

The nearby `0x0DFBC) data is separately associated with OBD Mode $01 PID-support/response processing. Do not relabel that block as the DTC SupMask. The `0x0DE86` protocol response payload and `0x0DEC8/0x0DED0` monitor lookup vectors are also distinct objects.

## 7. Existing findings reused; do not repeat

### `0x0F426): prior donor semantic already rejected

`FND-000081` / `REC-000083` are controlling. The target uses a 16-point UBYTE lookup at `0x0F426–0x0F435`, queried by `U8[FFFF84B8]` through `sub_22E10` at `0x6E3E8), stages to `FFFF2BF6`, and bounded consumers copy the byte to internal status records `FFFF3085` and `FFFF3031`. No target RPM conversion, fuel-cut state, injector/ignition command or peripheral endpoint is established. The exact Juke `mTTXNEL` payload match is structural corroboration only; its title, coolant-axis conversion and RPM multiplier do not transfer. The V23 title is stale relative to REC-000083 and should be corrected during a V24 XML pass. No new finding is created here.

### `0x0E1D2): eight points, not sixteen

The existing V23 object at `0x0E1D2` is 8×1 UBYTE. Its reader is the `sub_22DF8` eight-point fixed-grid path with step-16 query grid values `0,16,…,112). The batch note that called it a 16-point surface is inconsistent with this helper call’s bound/index arithmetic. Keep the current eight-point geometry; do not add a duplicate or expand the extent.

### DTC SupMask

Reuse `FND-000037` and its 2026-12-26 additive correction. No separate finding is needed for the 84-byte vector in this package; the open question is the distinct runtime/request status mask.

## 8. Other residuals: bounded non-promotion

| Address / interval | Existing evidence | Disposition |
|---|---|---|
| `0x0CF56–0x0D156` | A populated 512-byte 16×16 UWORD-shaped block immediately after the V23 `0x0CD56` extent; cross-ROM correspondence is a donor lead, but no EL19A reader or axis relationship is established. The rest of `0x0CF56–0x0D456` includes a mostly-zero 512-byte sub-block and a 256-byte zero block. | Strong map-shaped candidate only. Do not promote to V23/V24 without a target-side reader or computed/indexed consumer trace. |
| `0x0C456–0x0C756` | Six aligned 128-byte UWORD-like sub-blocks can be carved structurally, but no target helper call or axis relation is proven for the six starts. `0x0C456` is the exact end of the rooted `0x0C3D6` 8×8 UWORD object. | Residual data / candidate bank, not six proven maps. No promotion. |
| `0x0BD56–0x0C0D6` | `0x0BD56` is the exact exclusive end of the reader-backed `0x0BB56` 16×16 UWORD surface. Following bytes include a 256-byte sequence block, 128-byte index-like block and 512 zero bytes; no target reader/axis link has been established. | Boundary plus unclassified residual structures. Do not create a new root at the boundary. |
| `0x11DC4–0x11FC4` | A 512-byte 16×16 UWORD-shaped matrix between existing roots. The containing R14 area is classified as active/unclassified data, but no EL19A target helper-backed start or computed reader has been proven. EM43A’s same-address matrix is a different ROM/FID; the Tiida 8-byte UBYTE donor description is also not transferable. | Strong map-shaped candidate but target reader unproven. No XML promotion or donor semantic transfer. |

For these four residual groups, exact 32-bit big-endian literal pointer searches returned no hits for the candidate starts examined. That is only a bounded negative for literal absolute pointers; it does not exclude register-base arithmetic, computed pointers, indices or branch-selected addressing.

## 9. V23 definition gap ledger and safe V24 scope

The current V23 root/axis census is 472 / 462, not the older counts still asserted by the XDF bridge script and workflow. Current V23 XML source hash is `b4651b7787f11d70450c632a15416846feb16ac56e4659befa4a55c847dce3cf`. The build helper `tools/build_xdf_el19a_xml.py` expects `c2f19196de163e68b426c7eeba2ab97564dfafd3fe4752e107270b89448a9880`; `.github/workflows/xdf-el19a-v23-bridge.yml` expects `496ec3070bf4e8e0423c35f3d6687142a8198cc27cf66ee20e69c4132c448d7b`; and `tests/test_xdf_el19a_bridge.py` retains old 431-root / 446-axis catalog assertions. The three baselines are incompatible with the currently published V23 file.

Do not force a regeneration through stale gates or rewrite historical pin values to make the current file appear to match them. Recommended V24 scope, after an explicit release/build work order:
1. Add neutral, raw, non-tunable definitions for `0x09ADE`, `0x0AFD2`, and `0x0AFE2); preserve `0x0AFC2` and separate `0x0AFF2`.
2. Expand the `0x12844` anchor from one byte to the target-established 84-byte SupMask vector, referencing FND-000037.
3. Replace unsupported functional wording for `0x0DAD6`; preserve exact 4×16 UWORD raw extent and clearly separate it from the 256-slot addressable row bank and DAB6 overlap.
4. Remove the donor-only `mTTXNEL` title/category from `0x0F426) and implement the already-required REC-000083 raw internal-qualification description.
5. Preserve `0x0E1D2` at eight points.
6. Reconcile the current source XML hash, manifest, exporter/builder pin, workflow pin, XDF provenance and tests; then regenerate XDF and run the complete definition gates from a single canonical V24 source.

No XML/XDF or build-system edits are made by WO90381. This report makes a release blocker visible without silently changing the release artifact.

## 10. Formal Findings / Reconciliations

- `FND-000091`: target structure and threshold-binned constant lookup at `0x09ADE), exact 8×8 UBYTE extent, all-`0x64` cells, query vectors and conditional store; physical function unresolved.
- `FND-000092`: the branch-selected `0x0AFC2/0x0AFD2/0x0AFE2` 4×4 UBYTE family; all-zero target payloads, helper-backed extents, axes and separate `0x0AFF2` boundary.
- `REC-000097`: correction of the V23 `0x0DAD6` “4 Cyl × 16 RPM / Knock Slice” interpretation and preservation of the nested DAB6/D8D6 extent conflict and selector-zero gate.
- Reuse `FND-000037` for DTC SupMask and `FND-000081` / `REC-000083` for `0x0F426`. No duplicate formal records for settled findings.

## 11. Publication boundary

This WO records evidence and corrects interpretation indexes only. No ROM/LST/A2L, calibration cell, XML/XDF, script, scanner, CI workflow or test file was changed. Readback of all report, table, Findings, index, Project-State, README, integration and WO changes is required before closing the work order.

**Confidence summary:** HIGH for the exact 0x09ADE and branch-selected 4×4 storage/reader mechanics; HIGH for DAD6 row arithmetic and zero-selector bypass as documented in controlling V3/V9 evidence; HIGH for reuse of the existing DTC and 0F426 findings; LOW/UNRESOLVED for physical purpose of new constant lookups, DAD6 row family and residual matrix-shaped blocks.
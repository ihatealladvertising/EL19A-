# WO90232 — P1715 callback threshold-source and snapshot writer reconciliation V1

**Status:** Bounded target-side source/gate reconciliation published under WO90232. This supplements the P1715 sink report; it does not close the callback, prove runtime occurrence, assign physical units, or change a calibration definition.

## 1. Scope and pinned target

Target: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

The investigation follows the P1715/slot-90 gates in callback slot 12 (`0x218A8 → loc_862F0`) backwards through the 96-byte `FFFF8534 → FFFF84D4` snapshot and the literal-base writers of its source words. Instruction references are from `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`; target ROM constants are taken from the listing's pinned ROM data bytes.

## 2. Snapshot relationship used by P1715

`sub_20DCE` sets source base `R2=FFFF8534`, destination base `R1=FFFF84D4`, and calls `copy_longwords_by_size` at `0x20EF0` with `R0=0x60` in the delay slot at `0x20EF2`. This is the 96-byte bank copy.

The P1715 callback reads destination-bank fields which correspond to these source-bank offsets:

| Callback field | Snapshot source | Copy offset | Use in P1715 path |
|---|---|---:|---|
| `U16[FFFF8502]` | `U16[FFFF8562]` | `+0x2E` | `x` in first outside-band check and second absolute-difference check |
| `U16[FFFF8510]` | `U16[FFFF8570]` | `+0x3C` | Multiplicand in upper/lower threshold generation |
| `U8[FFFF852A]` | `U8[FFFF858A]` | `+0x56` | Must be at least `0x64` (100) for both P1715 call paths |

These are snapshot images. This report does not infer that the callback and the source-bank update are simultaneous, nor does it establish the scheduling interval or global writer exclusivity.

## 3. FFFF8562 / FFFF8570 writers: literal-base census and target gates

### 3.1 Formula writers present in code but suppressed by this ROM

The target ROM contains:

- `ROM[0x8CD3] = 0x80` (bit 7 set).
- `ROM[0x87C8] = 0x00` (bit 7 clear).

This changes the disposition of two apparent formula writers:

**`0x69820` — U16 FFFF8562 formula path.** The routine loads ROM byte `0x8CD3`, tests bit 7, and branches around the calculation when it is set. The calculation is therefore **not taken on pinned VERSA f501**. If enabled on a different configuration, it would compute:

`U16[FFFF8562] = min((U16[FFFF85D4] * 0x32) >> 4, 0xFFFF)`

The source word `FFFF85D4` is read, but no direct literal GBR-relative store to that source word with `GBR=FFFF8534` was found in this bounded scan. Its upstream producer remains unresolved. The following filter/consumer logic can still read `FFFF8562` and update adjacent `FFFF8564`; that does not make the disabled source formula active.

**`sub_69B24` — U16 FFFF8570 formula path.** It applies the same `ROM[0x8CD3].bit7` gate and skips the source write on this pinned ROM. If enabled on another configuration, the source expression immediately before the helper is:

- `U16[0x9534] = 0x4937` (big-endian target ROM word).
- `D32[FFFF2BF8]` is loaded from `FFFF2150 + 0x0AC8`.
- Five arithmetic-right shifts produce `asr(D32[FFFF2BF8], 5)`; the code multiplies this value by five in `R1`, then the `JSR` delay slot doubles `R1` before entry to `sub_21AC0`.
- The returned `R0` is saturated to UWORD and would be written to `FFFF8570`.

Thus the dormant formula is `min(sub_21AC0(0x4937, 10 * asr(D32[FFFF2BF8],5)), 0xFFFF)`. No physical unit is assigned to the helper result or the DWord input. The later logic reads `FFFF8570` and updates `FFFF8572` / downstream state; it does not make the skipped FFFF8570 formula active.

### 3.2 Event-dispatched sentinel path

The command/event dispatcher around `0xB04D2–0xB0534` compares the current stack word against event values:

- In the second phase, `0x4A60` selects `sub_B3864` (`0xB0532`).
- In the second phase, `0x4A80` selects `sub_B38B2` (`0xB0528`).

The two event helpers use `mov #IVECT1` encodings for their source-bank stores, but the pinned opcodes are `E2 00`, i.e. **immediate zero**, not `0x8000`. The symbol/comment name does not override the encoded immediate. Their target-ROM gates differ:

**`sub_B38B2` / event `0x4A80`:** its guards require `ROM[0x8CD3].bit7=1`, `ROM[0x87C8].bit7=0`, and `U8[FFFF361C].bit2=0`. The first two are satisfied by the pinned ROM constants `0x80` and `0x00`. When the dynamic `FFFF361C.bit2=0` condition also holds, it:
- writes `0xFFFF` to `U16[FFFF1914]` via `FFFF1860+0xB4`;
- writes `0x0000` to `U16[FFFF8562]` at `0xB38DA`;
- writes `0x0000` to `U16[FFFF8570]` at `0xB38DE`;
- performs associated status bookkeeping including `FFFF9916+0xAC`.

**`sub_B3864` / event `0x4A60`:** it requires `ROM[0x8CD3].bit7=1`, `ROM[0x87C8].bit7=1`, and `U8[FFFF361C].bit2=0`. Its second guard is false for the pinned target because `ROM[0x87C8]=0x00`; this event path therefore returns before its zero-valued source-word writes. The `E2 00` immediate at `0xB3884` is zero; the stores at `0xB389C/0xB389E write `0x0000` to FFFF8570/FFFF8562.

For the current pinned target, **event `0x4A80` through `sub_B38B2` is the one identified target-compatible event path that can clear both source words to zero**, subject to its dynamic `FFFF361C.bit2` guard and the event actually being dispatched. This does not prove that the event occurs in a vehicle session or that there are no additional computed/alternate-base writers.

## 4. FFFF858A: consumers and bounded literal-writer negative

The source byte `U8[FFFF858A]` has at least three target consumers:

1. `sub_34A90`, read at `0x34AAE` with `GBR=FFFF8534`; the path compares it against `0x64` and also checks `U16[FFFF85DA] > 0x18`.
2. `sub_34B10`, read at `0x34B26` with `GBR=FFFF8534`; it applies the corresponding `0x64` / `FFFF85DA` threshold pair under its separate mode branch.
3. `sub_B7890`, read at `0xB79DE` with `GBR=FFFF8534`; it compares the byte unsigned-greater-or-equal to `ROM[0x8F22]=0x83`. Its other guards include `FFFF99F1.bit7=0`, `FFFF860D.bit5=1`, `FFFF1D48 != 0`, and `(FFFF8602 & 0x11) != 0`; passing sets bit 5 in `FFFF3F3F`.

The bounded literal store scan found no `GBR=FFFF8534, displacement=0x56` byte store. The inspected `C0 56` opcodes at `0x351B0`, `0x56AF6`, `0x64294`, `0x7451C`, `0x98ED0`, and `0x9C134` resolve to other GBR bases / other absolute destinations. This is **not** a global no-writer proof: indexed stores, computed pointers, callbacks, copied aliases, and alternate bases are not excluded. The producer of `FFFF858A` and its physical interpretation remain unresolved.

## 5. Effect on the P1715 threshold chain

The previously published P1715 callback report remains the authority for the sink gates and threshold formulas. This addendum narrows their source interpretation:

- `FFFF8502` is the periodic snapshot of `FFFF8562`, whose two identified direct literal-source writers are the dormant `0x69820` formula and the event-gated `0x4A80 → sub_B38B2` sentinel; the `0x4A60 → sub_B3864` sentinel is blocked by the pinned `0x87C8` constant.
- `FFFF8510` is the periodic snapshot of `FFFF8570`, whose two identified direct literal-source writers are the dormant `sub_69B24` formula and the same event-gated sentinel path.
- `FFFF852A` is the periodic snapshot of `FFFF858A`; its source writer remains unresolved. The P1715 gate `FFFF852A >= 100` cannot be promoted to a physical temperature, pressure, speed, or load test.

The callback-local threshold calculations in `FFFF1288/FFFF128A` consume snapshot UWORD `FFFF8510`, tracked state `FFFF1584/1586`, `FFFF13D8`, `FFFF1440`, and selector/state `FFFF1FBA`. The callback itself updates `FFFF1584/1586` by rate-limiting the `sub_21AC0(0x19, U16[FFFF1914])` result with ROM step words at `0x9298/0x929A`; it also sets `FFFF1FBA=0x64` at `0x863AC` when `FFFF1DD5.bit4` and `FFFF1E44+4.bit6` disagree. The physical meaning/upstream source of `FFFF1914`, the reset/clear path of `FFFF1FBA`, `FFFF361C.bit2`, and actual event-dispatch occurrence remain open. No physical-unit assignment is made to `FFFF8502`, `FFFF8510`, `FFFF852A`, or the threshold pair.

## 6. Coverage limits

- The writer check is a static literal GBR-relative opcode census for the named offsets and a review of their matching base setup. It is narrower than a whole-ECU write census.
- No claim is made that the event dispatch or P1715 callback executes in a specific runtime cycle.
- Snapshot freshness is periodic and not shown to be simultaneous with the source writers.
- The DTC pointer table / DTC-record population one-to-one boundary from the earlier P1715 report remains unchanged.
- This is supplemental WO90232 parent-side evidence only. `CONTROL/WO90258.md` and its authoritative Population A inventories/dependency matrices are not modified; Population B remains 158.
- No XML, reader-source JSON, table axes, Z scalings, ROM bytes, or map roles were changed. WO90232 remains IN_PROGRESS.

## 7. Evidence anchors

- Snapshot copy: `sub_20DCE`, `0x20EEA–0x20EF2` (`FFFF8534 → FFFF84D4`, length `0x60`).
- Source writers and target gates: `0x69802–0x69820` (`sub_69820` formula path); `sub_69B24` (`0x69B24–0x69B6E`); dispatcher `0xB04D2–0xB0534`; `sub_B38B2` (`0xB38B2–0xB38EC`); `sub_B3864` (`0xB3864–0xB38B0`).
- P1715 readers/gates: `0x34AAE`, `0x34B26`, `0xB79DE`; ROM constants `0x8CD3=0x80`, `0x87C8=0x00`, `0x8F22=0x83`, `0x9534=0x4937`.


## Checkpoint erratum — 0x4A60 / 0x4A80 event-source UWORD stores are zero (2026-12-29)

Opcode re-read of the pinned LST resolves the immediate encoded at both event helpers: `E2 00` is `mov #0,r2`. The symbol/comment alias `IVECT1` is not a literal `0x8000`.

- `sub_B38B2` / event `0x4A80`: after the 8CD3, 87C8 and FFFF3616+6 guards pass, `r2=0` is stored to UWORD FFFF8562 at 0xB38DA and UWORD FFFF8570 at 0xB38DE.
- `sub_B3864` / event `0x4A60`: it also encodes `E2 00` at 0xB3884 and its UWORD stores at 0xB389C/0xB389E are zero; the pinned 87C8=0 gate exits before those stores.
- This supersedes every prior statement in this report that described either event helper as seeding 0x8000 into FFFF8562/FFFF8570.

No target runtime event occurrence is inferred.

## Checkpoint correction — event IDs and FFFF1914 payload ancestry (2026-12-29)

The pinned listing shows one `callback_process_records_dispatch_30` routine (`0xB01F4`) with two sequential event-dispatch phases. Earlier references to 'two dispatchers' are imprecise. The first phase extracts event payloads; the second phase runs event-specific sentinel/clear handlers.

**First phase / payload writers:**
- Event `0x4A80` selects `sub_B0F3E` at `0xB041E`. On pinned f501, its `0x8CD3.bit7=1` and `0x87C8.bit7=0` gates pass. It assembles U16 from `FFFF2F00+0x19D/+0x19E` into `FFFF1914`, then the following two UWORDs at +0x19F/+0x1A1 into `FFFF8562` / `FFFF8570`.
- Event `0x2EC0` selects `sub_B199A` at `0xB03A8`. Its `0x8CD3.bit7=1` gate passes. From `FFFF2EE4+0x1C3`, it writes the first UWORD to `FFFF8570`, the next to `FFFF8562`, and the third from +0x1C7/+0x1C8 to `FFFF1914`.
- Event `0x4A60` selects `sub_B0E6C`, not either of the two identified `FFFF1914` payload writers.

**Second phase / sentinel and clear handlers:**
- `0x4A80 → sub_B38B2`: conditional target-compatible route (`FFFF3616+6.bit2=0`); writes `FFFF1914=0xFFFF`, `FFFF8562=0`, `FFFF8570=0`.
- `0x4A60 → sub_B3864`: blocked on pinned f501 because `ROM[0x87C8].bit7=0` but this handler requires it set; its source-word stores, if reached, are zero.
- `0x2E80 → sub_B3A0E` and `0x2EC0 → sub_B3A74`: each has a conditional `FFFF1914=0xFFFF` sentinel write and zero clears to the paired source words.

Accordingly, the event ID associated with the target-compatible `sub_B38B2` path is `0x4A80`, not `0x4A60`. The earlier 0x8000 description also remains withdrawn: the source-word clear opcodes encode `E2 00` / immediate zero. The upstream producers of event-buffer bytes at `FFFF2F00+0x19D` and `FFFF2EE4+0x1C3`, and actual runtime event occurrences, remain unresolved.

See `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` for the consolidated three-object source and lifecycle report.

## Additive bounded source audit — event payload population (2026-12-29)

The exact payload consumers are confirmed, but this review did not identify the upstream writers for the byte fields themselves:

- `sub_B0F3E` / event 0x4A80 reads three BE UWORDs from `FFFF2F00+0x19D..+0x1A2`; the first word (`+0x19D/+0x19E`) is written to FFFF1914.
- `sub_B199A` / event 0x2EC0 reads UWORDs at `FFFF2EE4+0x1C3`, `+0x1C5`, and `+0x1C7`; the third (`+0x1C7/+0x1C8`) is written to FFFF1914.
- `sub_B0FD8` (event 0x4AA0) uses FFFF2EE4+0x12D and nearby status/metadata, not +0x1C7.
- `sub_B1726` reads FFFF2F00+0x19D and writes derived outputs to FFFF2EE4+0x410/+0x412 and FFFF2F00+0x353; it does not populate the source field.
- The same displacement 0x19D appears at 0x47C08 with base FFFF1054, so that store is not a writer to FFFF2F00+0x19D.

The upstream event-buffer population for FFFF2F00+0x19D/+0x1A2 and FFFF2EE4+0x1C7/+0x1C8 remains unresolved. These payloads are not promoted to sensor or physical-unit readings. See `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` section 7.
# EL19A FFFF14E0 / FFFF1C64 query-source chain — V6 correction

Date: 2026-12-05  
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V6 supersedes V5's statement that the producer/clock of FFFF14E0 was unresolved. It also corrects the bounded negative in WO65104 / WO65282 / WO66047 that the observed ICR0A capture was stored only to FFFF1A64. The 0x25D9C→FFFF1A64 store is real, but it is not the only destination of ICR0A.

## 1. Exact ICR0A → FFFF14E0 store

Within `INT_ATU02_ICI0A` (entry 0x25D5A), a second ICR0A read occurs in the dispatch path at 0x268B2:

| PC | Instruction / operand | Effective action |
|---|---|---|
| 0x2674C–0x26750 | `cmp/eq #0x0B,r0`; if equal branch to `loc_2689A` | Selects the R0=0x0B subpath |
| 0x2689A–0x268A0 | Read UBYTE FFFF8684; `tst #0x80`; `bt loc_268E4` | If bit 7 is clear, skip this capture/update block; the block executes when bit 7 is set |
| 0x268AE | `mov.w word_26994,r6`, literal FFFFF420 (`ATUII_ICR0DH_W` base) | Establishes ATU-II ICR0 register block |
| 0x268B2 | `mov.l @(0x14,r6),r2` | Reads 32-bit FFFFF434–FFFFF437 = **ATU-II ICR0A** |
| 0x268B4–0x268B8 | Load FFFF1054; load offset 0x48C | Destination base and offset |
| 0x268BA | `mov.l r2,@(r0,r10)` | Stores captured UDWORD to FFFF1054+0x48C = **FFFF14E0** |
| 0x268DE–0x268E0 | Load and call `sub_2088C` | Common delta-update routine follows the fresh capture store |

The target MMIO census independently names FFFFF434 as `ATUII_ICR0AH_W` and includes read PC 0x268B2. The annotated LST confirms the base-plus-offset arithmetic and the immediate RAM store.

The earlier ICR0A read at 0x25D9C and store at 0x25DA0 to FFFF1A64 remains valid. Additional ICR0A reads at 0x262A2 and 0x262C4 feed FFFF8658-related state. These distinct consumers do not negate the separate 0x268B2→0x268BA FFFF14E0 path.

## 2. Relationship to the shared update routine

The 0x268BA store is immediately before the 0x268E0 call to `sub_2088C`. That routine executes:
1. `sub_257AC` at 0x208A6;
2. `sub_25804` at 0x208AC;
3. then its nine-entry callback group.

Thus, on this ATU02 branch, the current ICR0A sample is refreshed into FFFF14E0 before both delta calculations consume it.

The second established caller is `INT_ATU12_IMI1AE` at 0x276A8. The inspected ATU12 handler calls `sub_2088C` but has no corresponding explicit ICR0A-to-FFFF14E0 store. That invocation therefore uses the value currently held in FFFF14E0 unless an unmodelled dynamic/transport writer intervenes. Do not treat the two interrupt calls as two independent fresh samples.

## 3. Updated FFFF1C64 lineage

The V5 trace remains correct downstream of FFFF14E0:

- `sub_25804` returns without updating when FFFF1E64.bit0 is set.
- Otherwise, if UBYTE FFFF20C4 is nonzero, it stores UDWORD 0xFFFFFFFF to FFFF1C64.
- If FFFF20C4 is zero, it reads current UDWORD FFFF14E0 and previous UDWORD FFFF8654, performs the underflow-adjusted unsigned difference, shifts right five, and stores to FFFF1C64.
- On either non-early-return path, its RTS delay slot refreshes FFFF8654 from FFFF14E0.
- `loc_347C4` then uses FFFF1C64 and ROM byte 0x8A0A in its quotient path (or IVE​​CT1 0x044E on the status/zero-divisor fallback), shifts the UWORD result right one, and writes FFFF85EA.
- `sub_20DCE` copies FFFF85EA to FFFF85C2 in its 40-byte source FFFF85C4 → destination FFFF859C snapshot.
- `sub_3964C` floors UWORD FFFF85C2 at 0x20 and stores FFFF196C. The default UWORD 0x20 write at 0x29048 remains.

## 4. What is now established — and what is not

Established:
- FFFF14E0 has a direct software producer from the ATU-II ICR0A 32-bit capture register at FFFFF434–FFFFF437, through the gated INT_ATU02 path.
- The same ATU02 path calls the common delta routine after writing the fresh sample.
- FFFF1C64 is a shifted, underflow-adjusted difference of current and previous FFFF14E0 samples, or the invalid marker 0xFFFFFFFF.
- The complete static software arithmetic chain to the FFFF196C raw UWORD query is traced.

Still unresolved:
- The actual active ATU-II channel-0 counter clock/prescaler and whether the device's documented φ/32 setting is the active runtime configuration.
- The physical capture event, selected input edge, external signal and pin route.
- The source/initialization of previous-sample UDWORD FFFF8654 before its first update.
- Exact cadence/ordering when INT_ATU12 invokes the shared update routine without refreshing FFFF14E0.
- Complete dynamic alias, DMA/DTC and bulk-copy writer census for FFFF14E0 / FFFF1C64.
- Physical units or a defensible RPM, frequency or elapsed-time conversion. The 48,000,000 arithmetic numerator in the separate FFFF85E4 path does not establish the clock.

## 5. Correction to prior bounded findings

The statement in WO65104 / WO65282 / WO66047 that the ICR0A sample was stored to FFFF1A64 and **not** FFFF14E0 is superseded by the additional path:
`INT_ATU02_ICI0A` → 0x268B2 read ICR0A → 0x268BA store FFFF14E0 → 0x268E0 call `sub_2088C`.

The original 0x25D9C→0x25DA0 FFFF1A64 path is still correct, but it is not exclusive. This correction is additive and does not reopen or change the status metadata of those historical work orders.

## 6. v7 integration constraints

- FFFF196C remains a raw UWORD query with 0x20 default/floor. Its software source chain is now traced to an ATU-II ICR0A capture sample, but no physical conversion is authorized.
- Preserve reader-specific helper multipliers and exact map × dimension × reader × query joins.
- Six successor-only axis corrections remain mandatory: 0x0A0E2 Y; 0x0AFF2 X/Y; 0x0B012 Y; 0x0B112 Y; 0x0B212 Y.
- Keep constant surface 0x0ADF2 unchanged with static raw axes.
- Do not modify v6 or production XML.

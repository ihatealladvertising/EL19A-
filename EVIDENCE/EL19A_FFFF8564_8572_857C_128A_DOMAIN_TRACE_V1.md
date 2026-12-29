# EL19A FFFF8564 / FFFF8572 / FFFF857C / FFFF128A — bounded source-domain reconciliation V1

**Date:** 2026-12-29
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N / big-endian / 1 MiB
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
**Disposition:** RECORD_ONLY — internal state lineage materially advanced; no physical units or terminal actuator assigned.

## 1. Result at a glance

| RAM word | Established role | Producer / update family | Physical domain |
|---|---|---|---|
| FFFF8564 | filtered UWORD state copied from FFFF8562 | loc_697F4; first-copy latch and then ROM-weighted smoothing | unresolved; source formula suppressed on pinned f501, event path can clear source |
| FFFF8572 | filtered UWORD state copied from FFFF8570 | sub_69B24; first-copy latch and then ROM-weighted smoothing | unresolved; normal source formula suppressed on pinned f501 |
| FFFF857C | filtered UWORD output derived from signed D32 FFFF34A8 | sub_36012; nonlinear fixed-point calculation and ROM-weighted smoothing | unresolved; operating-torque/QH0 relationship is a contextual clue, not a unit proof |
| FFFF128A | callback-local lower threshold for P1715 qualification | loc_862F0 / sub_862D4; selected formulas from tracked state | raw comparison domain shared with FFFF8502, engineering units unresolved |

These are not four independent sensor channels. The first three are working-state/filter words; FFFF128A is a computed threshold.

## 2. Common snapshot layout

sub_20DCE copies 0x60 bytes from FFFF8534 to FFFF84D4 before dispatching the 122-entry callback table. The resulting source/snapshot pairs relevant here are:

| Live source | Snapshot alias | Offset |
|---|---|---:|
| FFFF855E | FFFF84FE | +0x2A |
| FFFF8562 | FFFF8502 | +0x2E |
| FFFF8564 | FFFF8504 | +0x30 |
| FFFF8570 | FFFF8510 | +0x3C |
| FFFF8572 | FFFF8512 | +0x3E |
| FFFF857C | FFFF851C | +0x48 |

The callback consumers therefore read a periodic snapshot, not necessarily a value written in the same callback pass. No claim of simultaneity or snapshot freshness is made.

## 3. FFFF8564 — low-pass state fed by FFFF8562

### 3.1 Source calculation and target gate

loc_697F4 establishes GBR=FFFF8534. It contains a candidate formula for FFFF8562:

`FFFF8562 = min((U16[FFFF85D4] * 0x32) >> 4, 0xFFFF)`

The formula is guarded by ROM[0x8CD3].bit7. On the pinned f501 image ROM[0x8CD3]=0x80, so the branch at 0x69804 skips the calculation and does not execute the formula store at 0x69820.

### 3.2 First-copy and smoothing behavior

After that gate, loc_697F4 reads the first-write latch U8[FFFF1E44+7].bit7:

- If clear, it copies U16[FFFF8562] directly to U16[FFFF8564] at 0x69830 and sets the latch bit at 0x69838.
- If set, it reads the current source FFFF8562, prior state FFFF8564, and U8[0x8E22], then performs a bounded weighted blend. The core is `((256-w)*old + w*new) >> 8`, with UWORD saturation and a one-count progress correction when integer rounding would otherwise leave the old value unchanged while the target is above it. The result is stored to FFFF8564 at 0x69870.

The target startup fill loop writes U32=0x0000264C across FFFF8500..FFFF889C. Thus the initialized UWORDs at FFFF8562 and FFFF8564 are 0x264C and 0x0000 respectively. This is only the initializer state; the later callback/event sequence may overwrite them.

### 3.3 Target-compatible event clear; prior 0x8000 claim withdrawn

The earlier P1715 source-lineage note incorrectly described the event 0x4A80 / sub_B38B2 source-bank stores as 0x8000. The pinned listing at 0xB38D4 is bytes `E2 00`, decoded as `mov #0,r2` (the symbol/comment is IVECT1, but the instruction immediate is unambiguously zero). That zero is stored to:

- FFFF8562 at 0xB38DA;
- FFFF8570 at 0xB38DE.

sub_B38B2 is the second-phase event 0x4A80 route. Its gates require ROM[0x8CD3].bit7=1, ROM[0x87C8].bit7=0, and U8[FFFF3616+6].bit2=0. The two ROM gates are satisfied by pinned values 0x80 and 0x00; the dynamic state-bit gate must also pass and the event must actually be dispatched.

sub_B3864 is the second-phase event 0x4A60 route. It also has zero stores in its body (`E2 00` at 0xB3884), but requires ROM[0x87C8].bit7=1 and therefore exits on pinned f501, where the byte is 0x00.

Consequently, the identified target-compatible 0x4A80 event path can clear FFFF8562 (and FFFF8570) to zero; it does not seed either with 0x8000. No runtime event occurrence is asserted.

## 4. FFFF8572 — low-pass state fed by FFFF8570

sub_69B24 establishes GBR=FFFF8534. Its source recomputation of FFFF8570 is guarded by ROM[0x8CD3].bit7. With pinned ROM[0x8CD3]=0x80, the candidate formula is skipped at 0x69B38 and the code branches to the later filtering logic.

The source formula present for other configurations uses ROM UWORD[0x9534]=0x4937 and D32[FFFF2BF8] through sub_21AC0, followed by UWORD saturation. Its physical units remain unresolved, and it is not an active computed source update on pinned f501.

The later first-write latch is U8[FFFF1E44+9].bit7:

- If clear, copy U16[FFFF8570] to U16[FFFF8572] at 0x69B80, then set the latch.
- If set, use ROM byte 0x8E22 to blend the new FFFF8570 value with the old FFFF8572 value, round, clamp to UWORD, and store the filtered state at 0x69BCA.

The startup fill initializes U16[FFFF8570]=0x0000 and U16[FFFF8572]=0x264C. The event 0x4A80 / sub_B38B2 path can later clear FFFF8570 to zero under its dynamic guard. The identified target paths therefore establish an internally filtered query state, not an independent physical sensor reading.

FFFF8572 feeds loc_69DA4 as a dynamic query. The existing UNM_159 trace remains authoritative for that reader: zero selects the 0x0FA7 fallback, while nonzero paths use the value in scaled-division/bound calculations. The 0x095A6/0x095B4 interval is 4007 upper cap / 789 lower floor.

## 5. FFFF857C — filtered output from D32[FFFF34A8]

sub_36012, called by loc_35CF8 at 0x35CFC, establishes GBR=FFFF8534 and reads a signed longword at FFFF3454+0x54 = FFFF34A8 (0x36024). Negative input is replaced by zero; nonnegative input is arithmetic-shifted right four bits.

The first fixed-point candidate is formed by multiplying that shifted value by 18, shifting right 17, and saturating to UWORD; it is staged at FFFF856C (store at 0x3605C). The routine then uses ROM UWORD[0x9534]=0x4937 in sub_21AC0 arithmetic with the candidate and its complementary 0xFFFF-relative factor. A second helper pass uses FFFF856C if the first result does not exceed the UWORD ceiling; the output is bounded before the state update.

The resulting value is blended with the prior U16[FFFF857C] using U8[0x8E22]. Its weighted average has the same 8-bit weight structure as the other filters, with a one-count correction to avoid a stationary result when the filtered value should move. The final store to FFFF857C is at 0x360BA.

The snapshot copy maps FFFF857C to FFFF851C. FFFF856C similarly snapshots to FFFF850C; the existing torque/QH0 surface analysis pairs FFFF850C with FFFF84FE via a max-selection before queries to 0x0C756 / 0x0C956. That links the state family to operating-torque/QH0 calculations, but does not identify FFFF34A8's physical origin or assign units to FFFF857C.

**Unresolved:** no target-proven sensor, physical quantity, or engineering conversion has been joined to D32[FFFF34A8]. A separate read of the same DWord exists elsewhere, but no established producer chain assigns its source semantics. Do not label FFFF857C as RPM, load, pressure, speed, temperature, or torque units.

## 6. FFFF128A — computed lower qualification threshold

loc_862F0 (callback slot 12; containing function sub_862D4) builds the lower/upper threshold pair FFFF128A / FFFF1288 before its P1715 call at 0x86572. Define the tracked word `q = sub_21AC0(0x19, U16[FFFF1914])` as the helper result in R7. The callback updates two local rate-limited state words:

- FFFF1584 tracks q, decreasing toward q by the ROM[0x9298] step and increasing toward q by the ROM[0x929A] step.
- FFFF1586 also tracks q, but uses the opposite pairing of those two step values: its down-step is ROM[0x929A], and its up-step is ROM[0x9298].

The exact UWORD state stores occur at 0x8633C/0x86352 for FFFF1584 and 0x86370/0x86382 for FFFF1586. This corrects the earlier broad statement that their producers were wholly unresolved: the local callback update law is visible. The upstream physical meaning of FFFF1914, the helper result, and the step constants remains unresolved.

The callback-local family selector FFFF1FBA is based at FFFF1F9A+0x20. At 0x86384–0x863AC the code compares FFFF1DD5.bit4 with FFFF1E44+4.bit6; if they disagree, it stores byte 0x64 to FFFF1FBA at 0x863AC. The following code tests FFFF1FBA for zero. This is a confirmed local setter, not a fully closed selector lifecycle: its reset/clear path and full upstream meaning remain open.

FFFF128A is then selected from these branches:

1. If FFFF1FBA is nonzero: `FFFF128A = max(0, (U16[FFFF8510] * U16[FFFF1584] >> 10) - 600)`.
2. If FFFF1FBA is zero and FFFF1DD5.bit4 is set: the same FFFF8510 × FFFF1584 / 1024 lower-threshold calculation is used.
3. If FFFF1FBA is zero and FFFF1DD5.bit4 is clear: `FFFF128A = max(0, (U16[FFFF13D8] * 25 >> 3) - 600)`.

These formulas are visible in the branch groups 0x863B8–0x863E6, 0x86428–0x8645A, and 0x864A4–0x864D2. Each subtracts ROM UWORD 0x9296+2 = 0x0258 (600), clamps below zero to zero, and stores to UWORD FFFF1054+0x236 = FFFF128A.

FFFF13D8 has a known raw lineage through FFFF85D8 / FFFF85B0 (sub_39650), but its physical scale remains unassigned. FFFF8510 snapshots FFFF8570, whose target-side nonzero formula is gated off. Therefore FFFF128A is a dynamically calculated lower bound in the same raw comparison domain as FFFF8502; it is not an independently measured physical signal.

The first P1715 call at 0x86572 is permitted when `FFFF8502 > FFFF1288 + 600` OR `FFFF8502 < FFFF128A - 600`, in addition to the callback's other status guards. The second call has separate gates and refreshes FFFF1288 from FFFF8510 and FFFF1440; it does not redefine FFFF128A.

## 7. Final boundary and confidence

- **High confidence:** address relationships; callback and subroutine identities; 8CD3 / 87C8 target gate polarity; the first-copy and weighted-filter arithmetic; D32[FFFF34A8] read; local FFFF1584/1586 slew updates; FFFF1FBA local setter; three FFFF128A formula branches; and the event 0x4A80 UWORD clear writes from opcode bytes.
- **Medium confidence:** the common interpretation of FFFF8564 / FFFF8572 / FFFF857C as filtered internal state words feeding callback/torque qualification logic.
- **Unresolved:** physical units or sensor origin for FFFF8562/64, FFFF8570/72, D32[FFFF34A8]/FFFF857C, FFFF1914, FFFF13D8, and the callback's local state/step variables; reset/clear lifecycle of FFFF1FBA; actual runtime occurrence of event 0x4A80 and callback invocations.

Do not assign RPM, vehicle speed, load, temperature, pressure, airflow, torque, injector or throttle units to these values without a separate target-proven conversion or terminal sink.

No ROM, XML/XDF definition, axes/scaling, calibration data, or tool source was changed.

## Event-ID mapping correction (2026-12-29)

The target listing identifies one `callback_process_records_dispatch_30` routine (`0xB01F4`) with two sequential phases. The first phase extracts payload records; the second phase applies event-specific sentinel/clear handlers. The second-phase mapping is `0x4A80 → sub_B38B2` (target-compatible subject to `FFFF361C.bit2=0`) and `0x4A60 → sub_B3864` (blocked on f501 by `ROM[0x87C8].bit7=0`). `sub_B38B2` clears FFFF8562/FFFF8570 to zero (`E2 00`); the corrected event ID is 0x4A80, not 0x4A60.

See `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` for the corresponding event-payload source trace and expanded FFFF1914 / FFFF1FBA / FFFF34A8 disposition.
# EL19A Fuel Sink-First Trace V1

**Work order:** WO90041 (claimed by `buffy-20261205-wo90041`, CLOSED)
**Target ROM:** `VERSA f501.bin` (EL19A, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
**Disassembly source:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`

## 0. Scope and method

Trace EL19A fuel delivery backward from proven OBD/actuator sinks. Evidence graded OBSERVED / INFERRED / UNRESOLVED. No protected baseline XML modified. Disposition RECORD_ONLY (routine trace; no material calibration claim changed).

## 1. OBD Mode 01 PID 0x44 sink (Commanded Equivalence Ratio) — PROVEN handler, scaling partial

**Handler location:** `0x000B9B14..0x000B9B68` (PID `0x44`).

OBSERVED (instruction-level):

```
000B9B14  cmp/eq  #0x44, r0          ; PID 0x44 (commanded equiv ratio)
000B9B1A  mov.w   @(h'10,r15), r0
000B9B24  extu.w  r6, r0
000B9B26  mov.b   r9, @(r0,r2)       ; response byte 0 = 0x44
000B9B28  mov.w   @(2,gbr), r0       ; r0 = word[FFFF1C78+2] = FFFF1C7A  (multiplier candidate)
000B9B2A  mov.l   off_B9C38, r3      ; r3 = 0xFFFF1C78
000B9B2C  extu.w  r0, r14
000B9B2E  mov.l   off_B9C3C, r6      ; r6 = sub_21BE4 (unsigned divide/quotient helper)
000B9B30  mov     #0x22, r0
000B9B32  mov.w   @(r0,r3), r2       ; r2 = word[FFFF1C78+0x22] = FFFF1C9A
000B9B34  mov.w   word_B9C18, r0     ; r0 = 0x0E5B (constant 3675)
000B9B36  extu.w  r2, r2
000B9B38  mul.l   r14, r2            ; MAC = word[FFFF1C7A] * word[FFFF1C9A]
000B9B3A  jsr     @r6               ; sub_21BE4 (quotient of MAC / 0x0E5B)
000B9B3C  sts     macl, r1
000B9B3E  mov     #0xFFFF, r6
000B9B40  extu.w  r6, r6             ; r6 = 0xFFFF (clamp ceiling)
000B9B42  cmp/hi  r6, r0
000B9B44  bf/s    loc_B9B4A
000B9B46  mov     r0, r2
000B9B48  mov     #0xFFFF, r2        ; clamp to 0xFFFF
loc_B9B4A:
000B9B4A  mov.w   @(h'10,r15), r0
000B9B4C  extu.w  r2, r4
000B9B4E  ...
000B9B5C  mov.b   r5, @(r0,r14)      ; response byte 1 = high byte of result
000B9B68  mov.b   r4, @(r0,r14)      ; response byte 2 = low byte  (little-endian word)
```

INFERRED: OBD 0x44 returns a 16-bit commanded equivalence ratio packed as two bytes. The value is `clamp((word[FFFF1C7A] * word[FFFF1C9A]) / 0x0E5B, 0, 0xFFFF)`. `0x0E5B = 3675`. The numerator is a product of two RAM words. Standard OBD 0x44 scaling is `value/32768` (1.0 = stoich), so the result is an equivalence ratio in fixed point. The two input words are **not** yet traced to their fueling sources in this pass (they are the product of a fueling sub-chain that includes injector pulse width and target AFR).

UNRESOLVED: which fueling variables feed `FFFF1C7A` and `FFFF1C9A`; the divide-by-3675 constant's justification; whether this is a true commanded equivalence ratio or a scaled injector duty.

## 2. Target Fuel Compensation Map `0x0A552` — classified, not promoted

OBSERVED (from annotated listing):

- `0x0A552`: 16×16 UBYTE, reader `sub_22C78` (16×16 UBYTE, Y breakpoints scaled ×4 via `sub_2344C`, X raw via `sub_233CC`).
- Axes: X = `0x0E339` (raw), Y = `0x0E291` (breakpoints ×4).
- Callers: `0x29188` and `0x37CC6` (both pass axes `0xE291`/`0xE339`).
- Values: `112..138` with `128 = 1.000 lambda` neutral point (per WO text).
- Axis `0x0E291` is the scaled (×4) variant; `0x0E339` is raw.

INFERRED: `0x0A552` is a fuel-compensation multiplier map (128 = 1.0) whose Y axis is a scaled RPM/load-domain quantity. The "VVT hypothesis" attached to it in prior notes is unproven; this report does not promote it as VVT. It is a fuel-compensation surface until a downstream consumer trace says otherwise.

UNRESOLVED: exact query RAM cells feeding `0x0E291`/`0x0E339`; output sink of the lookup result; whether the two callers (0x29188, 0x37CC6) represent banked/mirrored or distinct fueling paths.

## 3. Mystery surface `0x0C0D6` — located, callers unresolved

OBSERVED: `0x0C0D6` is a 16×16 UWORD surface (values 143..1600), axes `Y=0x0FB02`, `X=0x0FBF0`. It is the #2 largest calibrated 3D difference between EL19A and EL13A (150 of 256 bytes differ; 367 of 512 vs 8W83B).

UNRESOLVED in this pass: caller list not extracted; `0x0FB02`/`0x0FBF0` query RAM cells not resolved against the snapshot/query domain map; output sink not traced. Requires a dedicated caller-xref pass (not done here).

## 4. Paired UWORD curves and injector cluster — not traced in this pass

The following remain unresolved and are recorded as out of scope for this bounded pass:

- `0x10206` / `0x10CC2` (16×1, shared Y=0x109B4, diff_el13a=13 each).
- `0x10286` (16×1, Y=0x1072C, diff_el13a=26, quarantined).
- `0x10BC8` (8×1, Y=0x10BD8, diff_el13a=9).
- `0x12A4E` / `0x12D18` (16×1, shared Y=0x12C3E, diff_el13a=13 each).
- `0x0ED64` (fuel cut, diff_el13a=11).
- Injector latency / K-multiplier scalars in `0x08200..0x09300` and `0x10Bxx..0x15xxx`.
- `0x0AC62..0x0AD22` transient throttle maps (`F226`/`F22E` axes); `0x0AB62`/`0x0AB72` fuel cut tables.

These need a caller-xref + consumer-trace pass that is beyond this WO's bounded budget; recorded as unresolved rather than guessed.

## 5. Disposition

**RECORD_ONLY.** The OBD 0x44 handler arithmetic and the `0x0A552` classification are recorded; no material calibration claim is changed. No formal finding allocated.

## 6. Outputs

- `EVIDENCE/EL19A_FUEL_SINK_FIRST_TRACE_V1.md`
- `EVIDENCE/el19a_fuel_sink_first_trace_v1.json`
- `CONTROL/WO90041.md` (CLOSED)

## 7. Unresolved boundaries

1. Feeders of `FFFF1C7A`/`FFFF1C9A` in the OBD 0x44 product.
2. Justification of divide-by-`0x0E5B` (3675).
3. Callers/output sink of `0x0C0D6`.
4. Physical axes and consumers of the paired UWORD curves.
5. Injector latency / K-multiplier scalars and scalings.
6. Whether `0x0A552` is fuel compensation vs. another multiplier (VVT unproven).
EOF
echo done
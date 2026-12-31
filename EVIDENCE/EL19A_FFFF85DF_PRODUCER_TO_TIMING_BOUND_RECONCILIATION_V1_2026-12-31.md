# EL19A FFFF85DF producer-to-timing-bound reconciliation — V1

**Date:** 2026-12-31  
**Disposition:** Additive target-evidence reconciliation; RECORD_ONLY. This note joins the established FFFF85DF producer arithmetic and selector with its separately documented timing-correction consumer.  
**Target:** Stock Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Result

`FFFF85DF` is a target-produced UBYTE state/bound input on the ignition timing-correction path. It is formed from the larger of two UWORD inputs, with an optional signed state adjustment, and then selected by independent status gates.

The target evidence establishes the software arithmetic and the conditional role of the byte in the timing-correction bound path. It does **not** establish physical units, sensor identity, an absolute spark-advance limit, or a physical actuator command.

This is an integration/correction record. It does not reopen the B-family misfire classification, the Gap-4 ETC/peripheral census, or the already-traced callback arithmetic.

## 2. Producer and candidate arithmetic

The producer is `prepare_85DF_and_19BF`, entry `0x59B58`. It sets GBR to `FFFF1C78` and selects the larger of:

- `M1 = UWORD[FFFF1CAE]` (GBR + `0x36`)
- `M2 = UWORD[FFFF1CCC]` (GBR + `0x54`)

Define:

```
M = max(M1, M2)
d = signed_byte(U8[FFFF19D1])
```

Two byte candidates are prepared:

**Baseline candidate (R13):**

```
b = min(floor(M / 256), 0x7F)
```

This is the capped high byte of the selected maximum UWORD.

**Adjusted candidate (R5):**

```
a = min(trunc_toward_zero((M + 256*d) / 256), 0x7F)
```

The signed adjustment is implemented as fixed-point addition of `M + 256*d`. For a negative intermediate result, the code adds 255 before byte extraction so the result follows truncation toward zero rather than an arithmetic-shift floor. The adjusted path has an upper cap of `0x7F`; no separate lower clamp is established in the recorded instruction trace. Preserve the resulting byte as raw state rather than assigning a physical unit.

The source fields `FFFF1CAE` and `FFFF1CCC` do not have resolved target producers in the bounded pointer-root audit in WO64828. Their physical domains and units therefore remain unknown. `FFFF19D1` is the signed internal state byte updated by `calculate_and_update_1C01`; it is not assigned a sensor or physical meaning here.

## 3. Store selection and gate polarity

The selected payload is written to:

```
FFFF85DF = FFFF85C4 + 0x1B
```

The three confirmed write sites are:

| PC | Payload | Condition |
|---|---|---|
| `0x59BF2` | `0x00` | `(U8[FFFF3616] & 0x0C) != 0` |
| `0x59C02` | R13 = baseline `b` | Override mask is clear and `FFFF1E68.bit2` is clear |
| `0x59C04` | R5 = adjusted `a` | Override mask is clear and `FFFF1E68.bit2` is set |

Thus the mask in `FFFF3616` has priority over the baseline/adjusted selector. When that mask is clear, `FFFF1E68.bit2` selects between the two calculated candidates.

### Correction to the older callback record

WO64847 §32–45 described the `FFFF3616 & 0x0C` branch as storing `0x1B`. The later address-rooted write-site record in WO64828 and the corrected access account in WO65062 identify `0x1B` as the **structure offset** used to address `FFFF85C4+0x1B), not the payload; the payload at `0x59BF2` is zero. Retain the older wording as historical and use the address/payload distinction recorded here. No existing work-order file is rewritten by this additive note.

## 4. Companion FFFF85E0 callback path

The wrapper `callback_update_85E0` at `0x59CAE` calls `prepare_85DF_and_19BF`, then uses the same `FFFF1E68.bit2` state to choose its companion output:

- When `FFFF1E68.bit2` is set, it copies `FFFF85DF` to `FFFF85E0` (read/copy/store sequence around `0x59CA2–0x59CA6`).
- When the bit is clear, it derives a separate capped high-byte value from `UWORD[FFFF1CA8+0x24]` (= `FFFF1CCC`) and writes that to `FFFF85E0`.

This confirms a conditional internal staging relationship. The bounded later-consumer review in WO64828/WO65062 did not establish a further direct consumer or physical ADC/actuator endpoint for `FFFF85E0`. Do not conflate that unresolved `85E0` endpoint with the separately observed direct timing-path reads of `FFFF85DF`.

## 5. Timing-correction consumer

The three-map timing-path evidence establishes that `FFFF85DF` participates in the conditional bound calculation applied to the working correction state:

```
FFFF1CE2 - FFFF85DF
        ↓
conditional correction/bound composition
        ↓
FFFF1992 (store at PC 0x470B6)
        ↓
ordinary command branch: FFFF85CB = 112 - S8[FFFF1992]
        ↓
PID-0E / ATU-II Timer11 command path
```

The access record includes the timing-side reads at `0x46BDE` and `0x47014`. The byte is therefore not merely an otherwise-unused callback field: it contributes to the target's state-dependent timing-correction bound path.

The downstream timing logic still applies its own state selection, slew/ramp behavior, signed/global bounds and optional correction ceilings. The result is not a direct copy of `FFFF85DF`, and changing the byte by one does not imply a one-degree change at every operating point. The existing three-map report remains authoritative for the detailed downstream composition and branch gates.

## 6. Bit distinctions and interpretation limits

Keep these separate:

- `FFFF1E68.bit2`: selects the adjusted versus baseline `FFFF85DF` candidate and controls the `FFFF85DF → FFFF85E0` copy branch.
- `FFFF1E68.bit7`: a separate runtime gate for the conditional `0x0A0F2` lookup; that lookup bounds a correction component and is not an unconditional total-advance ceiling.
- `FFFF1E73.bit7`: the separately traced decel/timing-context status path. It is not interchangeable with `FFFF1E68.bit2`.

Accordingly, do not label `FFFF85DF` as an RPM limiter, pedal/throttle demand, knock retard, or absolute ignition-advance ceiling. The B-family `0x0B012/0x0B112/0x0B212` surfaces remain in the separately classified rotational-roughness/misfire qualification path; this record does not create a B-family-to-`FFFF85DF` or knock-retard edge.

## 7. Evidence status

| Item | Status |
|---|---|
| `M = max(UWORD[FFFF1CAE], UWORD[FFFF1CCC])` | Target arithmetic recorded; physical meaning and upstream producers unresolved |
| Baseline and signed-adjusted candidate equations | Instruction-level equations retained from WO64847 |
| `FFFF3616 & 0x0C` override priority and zero payload | Address-rooted write-site result recorded in WO64828 / WO65062 |
| `FFFF1E68.bit2` candidate selector | Target-confirmed |
| `FFFF85DF` as a timing-correction bound input | Target-confirmed consumer relationship; physical units unknown |
| `FFFF85DF → FFFF85E0` conditional copy | Target-confirmed internal callback path |
| Further physical endpoint for `FFFF85E0` | Not established |
| Physical meaning / engineering units of `FFFF85DF` | Unresolved |

## 8. Source records and change control

This note reuses, without replacing, the following target evidence:

- `CONTROL/WO64828.md` — address-rooted `FFFF85DF` producer selection, `FFFF1E68.bit2` and `FFFF3616` gates, `FFFF85E0` callback path, and unresolved input producers.
- `CONTROL/WO64847.md` — baseline and signed-adjusted candidate equations; its `0x1B` payload description is corrected above.
- `CONTROL/WO65062.md` — corrected `FFFF85DF` write-site and reader inventory.
- `EVIDENCE/EL19A_THREE_MAP_TO_FINAL_TIMING_PATH_2026-12-28.md` — `FFFF1CE2` / `FFFF85DF` conditional bound, `FFFF1992`, final command coordinate and Timer11 path.
- `EVIDENCE/EL19A_KNOCK_CORRECTION_SOURCE_PRODUCER_UPDATE_2026-12-29.md` — separate knock-source boundary; no combustion-knock-to-retard bridge is promoted by this note.

**Disposition:** RECORD_ONLY. No ROM, annotated listing, calibration values, axes/scalings, XML/XDF, scripts, scanner, ECU state, or work-order lifecycle changed. B-family and Gap-4 evidence remain untouched.

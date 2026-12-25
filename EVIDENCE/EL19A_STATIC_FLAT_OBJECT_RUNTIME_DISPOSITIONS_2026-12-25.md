# EL19A stock-flat calibration objects — runtime-effect dispositions

**Date:** 2026-12-25  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Mode:** additive evidence reconciliation; no calibration-byte, XML, or tool changes.

## Decision rule

A flat payload answers only what the pinned stock image stores. It does not, by itself, answer whether firmware reads the object, whether the result affects arithmetic or state, whether a runtime branch can select it, or whether changing its value is safe and meaningful.

Use separate dispositions:

- **Active stock-flat input:** a reader and consequential arithmetic/state use are established, although the stored cells are uniform.
- **Active neutral/zero contribution:** the reader is real, but the current constant causes a unity, zero, or other neutral contribution on the traced path.
- **Value-inert on one bounded path:** the lookup is read, but another operand or clamp makes that value immaterial on that path. This is not a global no-use proof.
- **Stock-disabled sentinel:** a branch-selected field is read, but the stock sentinel intentionally disables the feature/threshold.
- **Unresolved:** access, downstream effect, physical role, or tunability is not closed. Missing evidence is not evidence of no reader.

None of these categories alone proves that an object is safe to tune. Conversely, none of the first four is grounds to delete an address merely because its ROM payload is constant.

## Targeted object dispositions

### Alternate hard rev-limiter thresholds: `0x095DC` / `0x095E4`

**Finding:** `FND-000090`; **reconciliation:** `REC-000096`.

The target routine `sub_48024` tests `U8[FFFF1D7C].bit5` and loads two distinct threshold pairs:

- bit 5 clear: entry `U16[0x095D6] = 0x020C` (6,550 RPM at 12.5 RPM/LSB), recovery `U16[0x095DE] = 0x01F4` (6,250 RPM);
- bit 5 set: entry `U16[0x095DC] = 0xFFFE`, recovery `U16[0x095E4] = 0xFFFE`.

The alternate fields are therefore actual branch-selected threshold inputs, not merely adjacent filler or unreferenced all-`FFFE` words. Their current target values are disabled sentinels, so the alternate pair disables its threshold intervention in this stock image. The normal pair and the downstream injector-cut path are independently proven in WO90228 V14.

The selector bit is also written by a target-side state path: `sub_5A48C` reads the all-zero vector at `0x0E658`, then (when ROM option `0x87C8.bit7` is clear, as it is in this ROM) uses `FFFF8531` and the prior value of `FFFF1D7C.bit5` to choose strict thresholds `>0` or `>2`, and writes the predicate back to bit 5. The producers/physical meaning of `FFFF8531` and the operational meaning of bit 5 remain unresolved. This proves a conditional state-update path exists; it does not prove what operating condition activates it in a vehicle.

**Definition consequence:** the current V23 placement of these two objects under “Verified Non-Tunable & Sentinels” overstates what the sentinel proves. The values are disabled in the stock ROM, but the locations are live alternate threshold fields in the firmware's control flow. Keep the existing raw UWORD display for now so `0xFFFE` is not rendered as a fictitious RPM value. At the next authorized V23 definition pass, represent their function in the Rev Limiters group and retain an explicit “stock alternate thresholds disabled by 0xFFFE” note. Do not apply ordinary RPM scaling to the sentinel without a sentinel-aware presentation.

### Constant data that still contributes to correction arithmetic

- **`0x0A412`:** the 8×8 UBYTE table contains only `0x26`. The target lookup in `sub_4AF24` stores its constant result in `FFFF12FE`; `sub_4AFD2` subsequently reads that field as a multiplier in the signed difference calculation, shifts/clamps the result and writes `FFFF16B6`. This is an active stock-flat correction coefficient, not unused data. Its physical meaning and units remain unresolved. Sources: `CONTROL/WO65123.md`, `FINDINGS/records/FND-000034.md`.
- **`0x0F3EE`:** the 16×1 UBYTE lookup is all `0x80`; call `0x40FF4` uses `U8[FFFF84B8]` on the implicit 0,16,…,224 grid and stages the result at `FFFF2778`. The later `sub_AC902` / `sub_AC428` correction path reads `U16[FFFF2778]` as a parameter and updates `FFFF2A6C`; the following blend writes `FFFF2A6E` and feeds later correction/state logic. The lookup's high byte is known to be `0x80`; the adjacent low byte and the parameter's physical meaning remain unresolved. This later consumer evidence supersedes the earlier WO70010 stop note that no downstream tracing was needed. Sources: `CONTROL/WO70010.md`, `EVIDENCE/EL19A_WO90228_0EA54_VSS_CORRECTION_CHAIN_V17.md`.
- **`0x0ADF2` / `0x0AF72`:** two separate lookups stage results at `FFFF1708` / `FFFF1707`; `sub_AE9EA` later selects/interpolates the pair using `FFFF84BA` and ROM bounds `0x8F09/0x8F0A), storing the combined result at `FFFF1CA5`. `0x0ADF2` is all `0x80` and is the neutral companion to varying `0x0AF72`. Preserve them as a raw paired state-dependent family. The 350Z intake-cam resemblance is not target proof of VVT, degree scaling or cam-actuator linkage. Source: `EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md`, `CONTROL/WO65037.md`.
- **`0x0C2D6` / `0x10D7A`:** the former is an 8×8 UWORD surface and the latter a 16×1 UWORD curve, both filled with `0x1000`. The target uses them in the `sub_6FADC` compensation arithmetic; `0x1000` is unity in Q12 representation. The result reaches `FFFF3470`. Retain the bounded query qualifications: `0x0C2D6` has a stock row query of zero and a descending column axis. No extra physical meaning or donor scaling is assigned. Sources: `CONTROL/WO70009.md`, `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md`.
- **`0x0D856`:** the 8×8 UWORD_BE surface is uniformly `0x8000`, but is read by `sub_22CF8` inside `sub_6B160` with dedicated axes `0x104BC/0x104AC`; its result enters multiplication/saturation and is staged at `FFFF164C`. It is an active stock-flat correction surface. Its physical function remains unresolved. Source: `FINDINGS/records/FND-000024.md`.
- **`0x0BB56` / `0x11744`:** separate 16×16 UWORD surfaces filled with `0x8000`. The traced helper paths treat these values as signed-centred zero contributions in separate auxiliary correction calculations. Preserve both placements and their individual axes/readers; do not merge them or import donor semantics. Source: `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md`.

### Constant / near-constant candidates without VVT proof

- **`0x0F952`:** constant 32, actual `sub_22F54` reader with axis `0x0F942`; no cam-phase query or VVT consumer is established.
- **`0x103AC`:** constant 58; no target VVT-specific query/consumer is established. Keep its existing raw/provisional description.
- **`0x1063C`:** constant 256 with an actual reader in `sub_44FDA`. In the traced calculation, the paired value and this lookup both resolve to the same 256 floor, so `max(root, 0x0100)` leaves the root's stock contribution inert on that path. Do not generalize that bounded result into a global no-use claim.
- **`0x1074C` / `0x1075C`:** separate constant `0x8000` UWORD vectors with separate `sub_22F54` calls and separate axes `0x112FA/0x1130A`; neither has a demonstrated cam-angle axis or VVT consumer.

These are not confirmed VVT tables. Preserve the target reader and structural evidence where established, but do not adopt broad donor `mTVTBASE` or injection-function hypotheses as target semantics. Source: `EVIDENCE/EL19A_VVT_CANDIDATE_VALUE_PATTERN_REVIEW_2026-12-22.md`, `EVIDENCE/EL19A_VVT_DN_AIR_QUANTITY_CLASSIFICATION_2026-12-25.md`, `CONTROL/WO90197.md`.

### Existing strong non-tunable / no-contribution cases remain distinct

This review does not reverse the bounded dispositions for:

- **`0x0FF60`:** the all-zero pedal auxiliary curve is read on an active path, but its constant result disables the auxiliary pedal-threshold comparison in the traced target logic.
- **`0x10C28`:** its all-zero vector is read by helper and direct-selector paths, but both traced contributions are zero/no-op; the overlapping `0x10C32` and `0x10C42` windows remain reader aliases, not independent editable objects.
- **`0x0E658`:** the all-zero vector is not a generic dead curve: its result is the constant-zero operand in the conditional hysteresis-like update of `FFFF1D7C.bit5` described above.

The distinction is per-object and per-consumer. The fact that a constant object is read does not automatically make it tunable; the fact that a constant's current output is neutral does not make the address unused.

## Builder / XML follow-up boundary

The current curated V23 XML stores `0x095DC` and `0x095E4` as Raw_UWORD under a verified-sentinel bucket. The existing builder classifies every singleton UWORD `0xFFFE` as a verified non-tunable sentinel based on payload pattern. This is too broad without a target-consumer exception. This checkpoint records the required next action: teach the existing V23 disposition stage to preserve branch-selected target roles for these addresses, keep the sentinel display raw, and avoid treating the generic pattern as proof of non-use. The builder, V23 XML, V22 baseline, reader-source files, and calibration values were **not** changed in this evidence-only update.

## Source evidence

- `EVIDENCE/EL19A_WO90228_REV_LIMIT_IGNITION_FUEL_V14.md` and `CONTROL/WO90228.md` — hard limiter branch selection and end-to-end injector cut.
- `EVIDENCE/EL19A_UNM116_ZERO_VECTOR_STATE_TRACE_V1.md`, `FINDINGS/records/FND-000049.md`, `FINDINGS/reconciliations/REC-000050.md` — bit-5 state updater and enabled target ROM gate.
- `CONTROL/WO65123.md` / `FINDINGS/records/FND-000034.md` — `0x0A412` correction coefficient.
- `CONTROL/WO70010.md` and `EVIDENCE/EL19A_WO90228_0EA54_VSS_CORRECTION_CHAIN_V17.md` — `0x0F3EE` lookup and later consumer.
- `EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md` / `CONTROL/WO65037.md` — `0x0ADF2/0x0AF72` pair.
- `CONTROL/WO70009.md`, `FINDINGS/records/FND-000024.md`, `EVIDENCE/EL19A_0x65XXX_0x6FXXX_ETC_BATCH_SOLVE_V1.md` — unity and flat correction surfaces.
- `CONTROL/WO90197.md` and the VVT candidate review — `0x1063C` bounded value-inert path and non-VVT qualifications.

**Boundary:** this is a targeted evidence checkpoint, not a blanket classification of every static/near-constant object. No objects were deleted, no unresolved candidates were downgraded, and no work-order lifecycle was changed.

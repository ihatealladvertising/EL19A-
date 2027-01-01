# EL19A 7,000 rpm ETC boundary and Sport re-grid design V2

**Date:** 2026-12-31  
**Status:** DESIGN PROPOSAL ONLY — not applied, not calibrated, not release-approved.  
**Target:** stock engineering reference `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**Target ROM:** SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; 1,048,576 bytes.  
**Sport authority:** Sport is the sole active development priority. The engine-speed ceiling remains 7,000 rpm; this proposal does not authorize operation or calibration beyond it.

## 1. High-side ETC result: bounded software trace, actuator path not proven

### What is established

The target has two distinct RPM-indexed TVO upper-opening schedules:

| Object | Reader | Stored RPM breakpoints | Query | Result path |
|---|---|---|---|---|
| `0x0F3D6` / axis `0x0F3C6` | `sub_22EFC`, caller near `0x65848` | 0, 25, 50, 700, 2,200, 2,600, 2,800, 3,200 rpm | `U8[FFFF85A9]` | interpolant ×13; dynamic bounds `4×U16[FFFF9866]` / `4×U16[FFFF9868]`; `FFFF2BD8 → FFFF33EA` |
| `0x0F3DE` / axis `0x0F3CE` | `sub_22EFC`, caller near `0x68238` | same | same | interpolant ×13; fixed clamp 908..2908; `FFFF2BDA → FFFF2C92` |

The query byte is target-calibrated at 25 rpm/count and saturates at 6,375 rpm. Both table axes end at 3,200 rpm, so the last cell is held above that point. Both stock payloads are `FF FF 43 43 A8 C4 E0 FF`; the top entry is 255, the maximum UBYTE value.

These objects are genuinely part of the target-TVO limiting model. They are **not** proven throttle-motor movement-rate maps, and the matching payload/axes do not prove two modes or two different physical actuators.

### Where the trace stops

The staged values do not terminate at a demonstrated throttle command:

- `FFFF33EA` is consumed by further internal 32-point lookup / flow-potential calculations, including `0x0F712` through `sub_22FAC`.
- `FFFF2C92` is consumed by the mirror 32-point lookup `0x128FE` / `0x12D58`, yielding internal state such as `FFFF1784`.
- `sub_810A0` forms the absolute difference between `FFFF33EA` and `FFFF2C92`. `sub_810BC` checks the low byte and a `0x5C` threshold, and can call `sub_71F74` with event/service argument `0x4E`. The established endpoint is an internal status/event path, not an ETC motor or external command.

The wider ETC/QH0 chain calculates torque, inverse-model, ADNVPTD and TVO states. The known `0x0FEE0` path conditions a filtered ADC4-derived software value; it is not proof of actual throttle-blade feedback. The target's ROM-wide peripheral census did not identify an ETC H-bridge/motor register. `ATUII_BFR7B` is variable PWM but is not proven to be the ETC actuator. No unique HCAN1 command frame, external controller command, actuator driver input, polarity, connector or physical blade-angle endpoint has been joined.

The canonical V23 XML also describes scalar `0x0957E` (stock raw 545 / `0x0221`) as an absolute upper bound read near `0x658F6` on `FFFF33EA`. That scalar is not RPM-indexed and its exact instruction path was not revalidated in this bounded pass; it cannot be substituted for a high-side RPM soft limiter.

### Explicit exclusions

- `0x102E6`: constant eight-word `0xFFFF` lookup; maximum/no-limit-compatible result on the traced path.
- `0x0F0B2`: vehicle-speed-indexed lower-side RPM threshold / degraded-mode candidate, not a high-side rev cut.
- `0x0F2DA`: RPM-scheduled upper bound for a TP-like fuel working value at `FFFF8496`, not a throttle command.
- `0x0F3D6` / `0x0F3DE`: TVO upper-opening schedules; no instruction-joined 7,000 rpm intervention through an actual motor/controller command.
- Hard injector cut `0x095D6` / `0x095DE`: separate intervention, stock normal branch 6,550 / 6,250 rpm.

**Conclusion:** the ROM-only search is closed at a bounded software boundary, not at the physical actuator. No distinct high-side 7,000 rpm soft-throttle cut has been proven. This is not proof that no indirect/off-chip supervisor exists. The existing TVO schedules cannot be relabelled as that missing soft limiter. Do not tune them to invent one.

The one-shot Stage-1 plan must not claim a complete 7,000 rpm soft-limiter strategy until the relevant external throttle/controller interface is established. The stock hard injector cut is below 7,000 rpm and must be addressed separately in any Stage-1 design; this proposal does not set hard-cut values.

## 2. Re-grid design method

Both 16×16 surfaces use a target-specific lookup contract:

1. The row (RPM) axis is stored as UBYTE. The helper compares the UWORD RPM query against **four times** each stored row breakpoint.
2. The column helper compares the second query against the X axis as raw UBYTE.
3. Search is descending; the lower knot is selected. Exact knots use fraction zero. Out-of-range values clamp to an endpoint.
4. Interpolate columns first, then rows. For Q16 fraction (f), `sub_231C8` computes:
   - `A + ((B-A)*f >> 16)` if `B >= A`;
   - `A - ((A-B)*f >> 16)` if `B < A`.
   The result truncates toward A; it is not rounded to nearest.
5. Warm ignition cells require an additional rule: mask each corner with `0x7F` before interpolation, then OR the lower-left P00 corner's bit 7 into the result. Bit 7 is a carried flag and is not interpolated. The exact-cell path returns the raw byte.

The RPM conversion is target-based: U16 `FFFF85B2/FFFF85DA` is 12.5 rpm/count, while the row breakpoints are multiplied by four inside the helper. Thus each stored row value displays as 50 rpm, and the 7,000 rpm breakpoint is raw `140` (`0x8C`).

## 3. Proposed warm ignition re-grid

**Surfaces:** `0x09C2E` and `0x09DAE`, both 16×16 UBYTE, stock payloads byte-identical.  
**Y axis:** `0x0E4BC). **X axis:** `0x0E4AC), unchanged.

New Y breakpoints (raw / displayed rpm):

```text
raw: [8, 12, 16, 24, 32, 40, 52, 56, 64, 72, 80, 96, 104, 120, 128, 140]
rpm: [400, 600, 800, 1200, 1600, 2000, 2600, 2800, 3200, 3600, 4000, 4800, 5200, 6000, 6400, 7000]
```

**Cell operation:** remove the old 5,600 rpm row (raw breakpoint 112). The query at 5,600 rpm now falls halfway between the retained 5,200 and 6,000 rpm rows (Q16 fraction 32768). The reconstructed low-seven-bit row is:

```text
[62, 62, 64, 63, 63, 62, 61, 60, 58, 56, 55, 55, 55, 57, 56, 57]
```

The bit-7 flags are carried from the lower 5,200 rpm row, yielding reconstructed raw bytes:

```text
[62, 62, 64, 63, 63, 190, 189, 188, 186, 184, 183, 183, 183, 185, 184, 185]
```

The existing 6,000 and 6,400 rpm rows are preserved. The new 7,000 rpm row duplicates the old 6,400 rpm endpoint; this is a coordinate extension, not additional spark advance. The resulting matrix is used identically for both warm-map addresses to preserve the known byte-identical relationship and avoid introducing an unintended paired-map knock differential.

Proposed 16×16 matrix (raw UBYTE; each line is one RPM row, columns retain the existing X axis):

```text
00: 64, 64, 64, 63, 63, 60, 50, 50, 51, 52, 52, 52, 53, 53, 53, 53
01: 63, 63, 65, 64, 63, 61, 58, 54, 46, 47, 48, 49, 49, 50, 50, 50
02: 63, 62, 65, 65, 65, 190, 187, 183, 180, 179, 177, 178, 179, 179, 179, 182
03: 63, 63, 66, 68, 68, 195, 191, 188, 184, 184, 183, 182, 183, 184, 183, 183
04: 60, 60, 63, 69, 70, 198, 194, 191, 188, 186, 184, 184, 184, 185, 185, 185
05: 60, 59, 62, 69, 68, 196, 193, 192, 190, 188, 186, 184, 184, 184, 184, 184
06: 57, 57, 60, 68, 66, 194, 195, 193, 190, 187, 187, 184, 182, 182, 182, 184
07: 57, 57, 60, 66, 67, 196, 195, 194, 192, 189, 187, 185, 184, 184, 184, 187
08: 56, 56, 59, 65, 65, 194, 193, 192, 191, 190, 187, 186, 186, 187, 187, 190
09: 57, 57, 59, 63, 63, 191, 191, 190, 187, 186, 184, 183, 182, 181, 180, 182
10: 62, 61, 64, 63, 63, 190, 190, 189, 187, 187, 186, 186, 185, 187, 187, 188
11: 62, 62, 64, 63, 63, 191, 189, 188, 187, 186, 185, 184, 185, 185, 185, 186
12: 62, 62, 64, 63, 63, 190, 189, 188, 186, 184, 183, 182, 182, 183, 182, 182
13: 62, 62, 64, 63, 62, 190, 188, 187, 186, 185, 184, 184, 185, 187, 187, 188
14: 61, 61, 62, 62, 61, 189, 187, 187, 185, 185, 185, 187, 187, 188, 188, 189
15: 61, 61, 62, 62, 61, 189, 187, 187, 185, 185, 185, 187, 187, 188, 188, 189
```

A full helper-equivalent comparison over 143,616 query pairs (U16 row query 0..560, raw X query 0..255) gives maximum numeric difference **1 raw count**, RMS difference **0.10542 counts**, and zero bit-7 flag mismatches versus stock. Values are coordinate-equivalent to within one raw count over the tested domain, not a new spark calibration.

## 4. Proposed main fuel-compensation re-grid

**Surface:** `0x0A552`, 16×16 UBYTE.  
**Y axis:** `0x0E291). **X axis:** `0x0E339), unchanged.

New Y breakpoints:

```text
raw: [8, 16, 24, 32, 40, 48, 52, 56, 64, 72, 80, 88, 96, 112, 128, 140]
rpm: [400, 800, 1200, 1600, 2000, 2400, 2600, 2800, 3200, 3600, 4000, 4400, 4800, 5600, 6400, 7000]
```

**Cell operation:** remove the old 6,000 rpm row (raw breakpoint 120). It is reconstructed halfway between the retained 5,600 and 6,400 rpm rows (Q16 fraction 32768):

```text
[125, 125, 125, 126, 126, 126, 126, 126, 126, 127, 128, 129, 132, 132, 132, 132]
```

The 2,800 rpm row is retained exactly; this is important because that region has stronger high-X variation and was a materially worse row to remove. The new 7,000 rpm row duplicates the old 6,400 rpm endpoint. This creates an addressable 7,000 rpm knot without inventing extra enrichment.

Proposed matrix:

```text
00: 127, 127, 127, 126, 126, 126, 128, 129, 130, 130, 131, 133, 138, 138, 138, 138
01: 122, 122, 122, 124, 125, 126, 128, 129, 130, 131, 131, 131, 133, 133, 133, 133
02: 119, 119, 122, 125, 127, 130, 130, 130, 129, 128, 128, 129, 129, 135, 135, 135
03: 122, 122, 124, 127, 129, 129, 129, 128, 127, 127, 127, 128, 128, 132, 138, 138
04: 121, 121, 124, 127, 128, 128, 126, 126, 126, 126, 126, 126, 128, 132, 138, 138
05: 125, 125, 127, 127, 127, 127, 127, 127, 127, 127, 128, 128, 128, 129, 129, 129
06: 124, 124, 127, 127, 127, 127, 127, 127, 127, 127, 127, 127, 127, 124, 112, 112
07: 123, 123, 127, 128, 127, 126, 126, 126, 126, 126, 127, 127, 127, 125, 121, 121
08: 123, 123, 126, 126, 126, 126, 126, 127, 127, 127, 127, 127, 127, 128, 134, 134
09: 126, 126, 126, 126, 126, 126, 126, 126, 127, 127, 127, 127, 129, 133, 133, 133
10: 126, 126, 126, 126, 126, 126, 126, 128, 130, 129, 127, 128, 132, 135, 135, 135
11: 124, 124, 124, 124, 125, 125, 126, 128, 127, 126, 125, 128, 134, 134, 134, 134
12: 126, 126, 125, 125, 125, 124, 126, 124, 123, 123, 124, 128, 132, 132, 132, 132
13: 123, 123, 123, 124, 125, 125, 125, 125, 125, 126, 128, 129, 133, 133, 133, 133
14: 128, 128, 128, 128, 128, 128, 128, 128, 128, 129, 129, 130, 130, 130, 130, 130
15: 128, 128, 128, 128, 128, 128, 128, 128, 128, 129, 129, 130, 130, 130, 130, 130
```

A full helper-equivalent comparison over 143,616 query pairs gives maximum numeric difference **2 raw counts**, RMS difference **0.25078 counts**. With the existing raw×0.78125% display, the maximum difference is 1.5625 percentage points of the compensation factor; this is not an AFR/lambda error estimate. The map remains a broad multiplicative correction with multiple consumers, not a direct WOT target table.

## 5. Candidate acceptance boundaries

- These are factory-derived coordinate re-grids only. No cell has been tuned for modified hardware, 91 AKI, WOT fueling, MBT, or 7,000 rpm operation.
- The new 7,000 rpm endpoint row is copied from 6,400 rpm. Until dyno/logging evidence exists, this is a neutral endpoint-hold policy, not evidence that the engine is safe at 7,000 rpm.
- Keep `0x09C2E` and `0x09DAE` identical in this candidate; the target reads their differential elsewhere.
- Preserve the current X axes and all raw encodings. Do not convert warm ignition cells to degrees or fuel cells to AFR.
- Do not extend other axes blindly. Query domains that saturate at 6,375 rpm (e.g. `FFFF85A9`) cannot distinguish 6,375 from 7,000 rpm.
- The hard injector cut is a separate Stage-1 issue: stock normal branch enters at 6,550 and recovers at 6,250 rpm. This design neither raises nor redefines it.
- Stage-2 mirror manifest remains unfrozen. A one-shot Flash baseline still must be safe without relying on later correction. Live Stage-2 edits remain RAM-volatile and need the separately documented host profile save/restore workflow.

## 6. Evidence reused and precise unresolved boundary

Primary target evidence:
- `CONTROL/WO90228.md` — hard-cut / 0x102E6 / 0x0F0B2 / ETC threshold adjudication; reviewed SHA `1ca83c9540eeb64fdc07c24ba5e2d29391a28de3`.
- `CONTROL/WO65181.md` — F3D6/F3DE query and consumer paths; SHA `a3bb433490eb49a158c9196b3e8ff4c59ab14cf4`.
- `CONTROL/WO64832.md` — F3D6/F3DE target role and first endpoint; SHA `decad63485e35847d049c028d4d0691e0418a341`.
- `FINDINGS/records/FND-000002.md` — final target-side upper-opening schedule disposition; SHA `8376f54a4064cfbe2fe90461b786d4a651a46880`.
- `EVIDENCE/EL19A_ETC_QH0_SELECTOR_AND_OUTPUT_BOUNDARY_V1_2026-12-31.md` — separate QH0/TVO and output boundary; SHA `4159e991a07f58957875c554fe17e6b559a40c9d`.
- `EVIDENCE/EL19A_INFERRED_ETC_HARDWARE_JOIN_V1.md` — inferred hardware join vs exact software boundary; SHA `fd7b0b5baa9f09fbdd16996412843992abdfb6db`.
- Exact factory bytes were re-read from `VERSA f501.bin`, length 1,048,576, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, Git blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267`.
- Interpolation/bit-7 contract reused from `CONTROL/WO70085.md` and `FINDINGS/records/FND-000032.md`; no new generic interpolation implementation was authored.

**What remains open:** the actual off-chip ETC command / external controller endpoint and whether an independent high-side RPM supervisor reduces throttle opening. Static target software ends at internal QH0/TVO and event/monitor states. The next discriminating evidence would be an identified HCAN1 command/consumer or external throttle-controller specification, not more table-name matching or relabeling the existing schedule pair.

**Change boundary:** documentation and proposed data only. No ROM, V23/V24 XML, XDF, calibration file, patcher, ECU state, live descriptor manifest, or work-order lifecycle was modified. V23 remains canonical; V24 remains preview.

**Disposition:** report and candidate re-grid are ready for calibration-engineering review. They are not a tune and must not be flashed as such.

## 2027-01-01 clarification — `0x102E6` torque-arbitration reader resolved

The later APP-to-commanded-throttle trace closes the stock reader/consumer chain for `0x102E6`: `sub_6758C` evaluates it at `0x6766E` into `FFFF2B8C), and the value participates in `loc_67388/sub_67C96` torque arbitration. Its stock payload remains eight `0xFFFF` words, a no-cap/maximum sentinel. It is **not** the 7,000-rpm soft rev limiter. This corrects the earlier wording that its consumer was unresolved; the separate conclusion that it does not prove the high-side soft limiter remains unchanged.

The 7,000-rpm soft-throttle intervention remains unresolved. The `0x0F3D6/0x0F3DE` maps are low-range TVO upper-opening schedules, not that high-side limiter.

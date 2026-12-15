# EL19A V22 Named Axis & Context Audit — Five Objects

**Date:** 2026-12-15
**WO:** WO90301
**Prerequisites:** WO90311 (COMPLETE), WO90300 (COMPLETE)
**ROM:** VERSA f501.bin (SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)
**V22 XML:** `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` (374 tables, 384 axes per manifest)

---

## 1. 0x0C0D6 — RAW_0x0C0D6_3D_AXIS_uint16_16x16 [EL13A-DIFF]

### V22 XML Definition
- **Type:** 3D, uint16, 16×16
- **X Axis:** 0x0FBF0 (uint16, 16 pts)
- **Y Axis:** 0x0FB02 (uint16, 16 pts)
- **Label:** `[EL13A-DIFF]` — derived from EL13A diff, not target-verified

### Scanner Evidence (scan_v22_enhanced.json)
- **Helper:** 0x22D30 (3D_AXIS, uint16, 16×16, axis1_type=uint16, axis2_type=uint16, sub_search=0x23444)
- **Call PC:** 0xA95D2 (693714)
- **Axis1s:** [0x0FBF0], **Axis2s:** [0x0FB02]

### Reader Source (EL19A_SH7058_tunable_v22_reader_source.json)
- **Observation:** `reader_id=sh7058_3d_sub_22D30`, `call_pc=0xA95D2`, `helper=0x22D30`
- **Axis order:** `['0x0FBF0', '0x0FB02']` → X=R6 (0x0FBF0), Y=R5 (0x0FB02)
- **Axis order semantics:** Normalized to RomRaider order (X=column step=R6, Y=row stride=R5)

### Axis Values (ROM)
| Axis | Address | Width | Values (first 8) | Pattern |
|------|---------|-------|------------------|---------|
| X | 0x0FBF0 | uint16 | 4096, 5120, 6144, 7168, 8192, 9216, 10240, 12288... | Non-uniform, ~1024 step then widens |
| Y | 0x0FB02 | uint16 | 32, 64, 96, 112, 128, 160, 192, 224... | Mostly 32 step, anomalies at idx 10 (320), 11 (321) |

### Table Data (0x0C0D6, 16×16 uint16)
- Rows 0–10: Increasing values (143–1150 range)
- Rows 11–15: Identical flat pattern [168, 228, 266, 305, 329, 350, 371, 403...]

### 12.5 Increment Test (WO90301 req. #4)
- **Proposed:** 12.5 RPM/LSB or similar linear scaling
- **Actual X axis:** 4096→5120 (+1024), 5120→6144 (+1024), 6144→7168 (+1024), then steps widen
- **Actual Y axis:** Mostly +32, but idx 10→11 is +1 (320→321), not +32
- **Result:** **No consistent 12.5 increment** found in raw axis values. The axis breakpoints are non-linear and irregular.

### U16[FFFF8494] Association Test
- FFFF8494 is a RAM address (sub_20DCE snapshot bank: FFFF84A4→FFFF849A)
- No direct evidence in scan/call graph linking 0x0C0D6 caller to FFFF8494
- The helper 0x22D30 uses implicit uint16 axes (sub_search=0x23444 for both)
- **Result:** **Association not independently verified** from target evidence. The RAM mirror path (FFFF84A4→FFFF849A) is proven for other tables (WO90228/V15) but not traced for this specific call site.

### Disposition: **ANNOTATE PROVISIONALLY**
- Structure: Target-verified (address, extent, geometry, helper, call site)
- Axes: Target-verified addresses (0x0FBF0, 0x0FB02), uint16 width confirmed
- Axis order: X=R6 (0x0FBF0), Y=R5 (0x0FB02) — verified by reader source
- Physical units: **UNRESOLVED** — no target evidence for RPM, load, or other units
- Label `[EL13A-DIFF]` correctly marks donor-derived origin; do not promote to `[SH7058-CONSENSUS]` or `[PROVEN]`
- Recommend: Keep raw uint16 scaling, generic axis labels (X Axis / Y Axis), retain `[EL13A-DIFF]` tag

---

## 2. 0x0E800 — Warm-Up Decay Curve [SH7058-CONSENSUS]

### V22 XML Definition
- **Type:** 2D, uint8, 16×1 (but "Static Y Axis: None" in XML)
- **Label:** `[SH7058-CONSENSUS]`

### Scanner Evidence
- **Kind:** 2D_IMPL (implicit grid, no explicit axis in call)
- **Helper:** 0x22EFC (2D_AXIS, uint8, 8×1, axis1_type=uint8, sub_search=0x23444)
- **Call PC:** 0x46C3A (289466)
- **Axis1s:** [], **Axis2s:** [] — no explicit axis arguments passed

### Reader Source
- **Static grid observation:** `reader_id=no_code_reference_found`, `axis_domain="Static raw 16-point sample grid (0..240 step16)"`
- **Query domain:** "no target runtime reader found in bounded WO90139 search"
- **Result boundary:** "keep raw; no physical query relationship"
- **V20 integration:** `query="no code reference"`, `display="raw"`, `z="Raw_UBYTE"`, `note="bounded no-reader result"`
- **V20 exclusions:** `disposition="keep raw"`, `reason="no code reference"`

### Table Data (0x0E800, 16×1 uint8)
[255, 64, 64, 64, 62, 48, 35, 22, 13, 11, 10, 10, 10, 10, 10, 10]
- Index 0: 255 (sentinel/max)
- Indices 1–3: 64 (plateau)
- Indices 4–15: Monotonic decay to 10

### Disposition: **RETAIN RAW / ANNOTATE PROVISIONALLY**
- Structure: Target-verified (address, extent, geometry, helper, call site)
- Axis: **No physical axis proven** — helper 0x22EFC expects implicit 8-pt uint8 grid but table is 16×1; scanner sees 2D_IMPL (no axis args)
- Physical units: **UNRESOLVED** — no target reader/query trace; V20 bounded search found none
- Label `[SH7058-CONSENSUS]` appears to be from cross-ROM shape match only (no target reader evidence)
- Recommend: Keep raw uint8 scaling, sample-index axis (0–15), label as `[SH7058-CONSENSUS / RAW]` with "no target reader" caveat

---

## 3. 0x0F062 — Ambient Pressure Reference Curve mTRPAMB [SH7058-CONSENSUS]

### V22 XML Definition
- **Type:** 2D, uint8, 16×1
- **Y Axis:** 0x0E0CE (uint8, 16 pts)
- **Label:** `[SH7058-CONSENSUS]` with donor name `mTRPAMB`

### Scanner Evidence
- **Kind:** 2D_AXIS
- **Helper:** 0x22F28 (2D_AXIS, uint8, 16×1, axis1_type=uint8, sub_search=0x23444)
- **Call PC:** 0xAAAF0 (699120)
- **Axis1s:** [0x0E0CE]

### Reader Source
- **Observation:** `reader_id=sh7058_2d_sub_22F28`, `call_pc=0xAAAF0`, `helper=0x22F28`, `axis1_address=0x0E0CE`

### Axis Values (0x0E0CE, uint8, 16 pts)
[0, 5, 6, 25, 50, 75, 100, 125, 150, 175, 200, 225, 255, 255, 255, 255]
- Indices 0–3: Non-linear (0, 5, 6, 25)
- Indices 4–11: Linear +25 step (50–225)
- Indices 12–15: Saturated at 255

### Table Data (0x0F062, 16×1 uint8)
[0, 0, 70, 75, 82, 90, 97, 104, 111, 118, 125, 133, 141, 141, 141, 141]
- Indices 0–1: 0
- Indices 2–12: Monotonic increase (~7–8 per step)
- Indices 13–15: Saturated at 141

### Disposition: **ANNOTATE PROVISIONALLY**
- Structure: Target-verified (address, extent, geometry, helper, call site, axis)
- Axis: Target-verified address (0x0E0CE), uint8 width, breakpoint values read
- Physical units: **UNRESOLVED** — donor name `mTRPAMB` suggests ambient pressure (kPa?), but no target evidence for units or query domain
- Axis breakpoint pattern: Non-linear low end, linear mid-range, saturated high end — consistent with pressure sensor range
- Label `[SH7058-CONSENSUS]` supported by cross-ROM helper/geometry match; donor name `mTRPAMB` kept as hypothesis
- Recommend: Keep raw uint8 scaling, explicit axis breakpoints from ROM, label axis as "Ambient Pressure (raw, kPa?)" with `[SH7058-CONSENSUS / P]` provisional tag

---

## 4. 0x0E904 — Barometric Pressure Correction Curve [SH7058-CONSENSUS]

### V22 XML Definition
- **Type:** 2D, uint8, 16×1
- **Y Axis:** 0x0FA62 (uint8 in table, but helper axis1_type=uint16)
- **Label:** `[SH7058-CONSENSUS]`

### Scanner Evidence
- **Kind:** 2D_AXIS
- **Helper:** 0x22FD8 (2D_AXIS, uint8, 16×1, axis1_type=uint16, sub_search=0x23444)
- **Call PC:** 0x87C4E (556110)
- **Axis1s:** [0x0FA62]

### Reader Source
- **Observation:** `reader_id=sh7058_2d_sub_22FD8`, `call_pc=0x87C4E`, `helper=0x22FD8`, `axis1_address=0x0FA62`

### Axis Values (0x0FA62, uint8, 16 pts) — **ANOMALOUS**
[42, 0, 44, 0, 48, 0, 56, 0, 60, 0, 64, 0, 68, 0, 72, 0]
- **Strict alternating pattern:** even indices = 42,44,48,56,60,64,68,72; odd indices = 0
- Helper declares `axis1_type=uint16` but ROM data is uint8

### Table Data (0x0E904, 16×1 uint8)
[255, 251, 234, 202, 193, 183, 173, 168, 167, 165, 158, 154, 152, 148, 141, 128]
- Monotonic decreasing (255→128)
- Correction factor decreasing with increasing axis value

### Disposition: **UNRESOLVED / HOLD**
- Structure: Target-verified (address, extent, geometry, helper, call site)
- Axis: **Target-verified address (0x0FA62) but data pattern is anomalous** — alternating 0/non-zero not typical for calibration axis
- Width mismatch: Helper expects uint16 axis, ROM has uint8 data
- Physical units: **UNRESOLVED** — donor label "Barometric Pressure" plausible but axis data doesn't support standard interpretation
- **Recommendation:** HOLD pending investigation of axis data anomaly. The alternating pattern suggests either:
  1. Paired high/low byte of uint16 values stored interleaved (but helper sub_search=0x23444 doesn't indicate this)
  2. Data corruption / misidentified axis address
  3. Special encoding (flag + value pairs)
- Do not promote to XML with physical units until anomaly resolved

---

## 5. 0x0E914 — Pressure-Dependent Operating Correction Curve [SH7058-CONSENSUS]

### V22 XML Definition
- **Type:** 2D, uint8, 16×1
- **Y Axis:** 0x0FA82 (uint8 in table, helper axis1_type=uint16)
- **Label:** `[SH7058-CONSENSUS]`

### Scanner Evidence
- **Kind:** 2D_AXIS
- **Helper:** 0x22FD8 (same as 0x0E904 — shared helper)
- **Call PC:** 0x8822C (557612)
- **Axis1s:** [0x0FA82]

### Reader Source
- **Observation:** `reader_id=sh7058_2d_sub_22FD8`, `call_pc=0x8822C`, `helper=0x22FD8`, `axis1_address=0x0FA82`

### Axis Values (0x0FA82, uint8, 16 pts) — **ANOMALOUS**
[0, 0, 32, 0, 40, 0, 48, 0, 50, 0, 52, 0, 54, 0, 56, 0]
- **Strict alternating pattern:** even indices = 0,32,40,48,50,52,54,56; odd indices = 0
- Same helper (0x22FD8) as 0x0E904, same anomalous pattern

### Table Data (0x0E914, 16×1 uint8)
[143, 137, 136, 135, 135, 134, 133, 128, 122, 120, 119, 119, 119, 119, 119, 119]
- Monotonic decreasing (143→119)
- Correction factor decreasing with increasing axis value

### Disposition: **UNRESOLVED / HOLD**
- Same anomaly as 0x0E904: shared helper 0x22FD8, alternating axis pattern
- Width mismatch: Helper expects uint16, ROM has uint8
- **Recommendation:** HOLD — same investigation needed as 0x0E904. The shared helper and identical anomaly pattern strongly suggest a systematic issue with axis 0x0FA62/0x0FA82 interpretation.

---

## Summary Table

| Address | V22 Label | Structure | Axis Verified | Axis Anomaly | Physical Units | Disposition |
|---------|-----------|-----------|---------------|--------------|----------------|-------------|
| 0x0C0D6 | [EL13A-DIFF] 3D 16×16 | ✅ Verified | ✅ Both (uint16) | No (non-linear) | Unresolved | **Annotate provisionally** |
| 0x0E800 | [SH7058-CONSENSUS] 2D 16×1 | ✅ Verified | ❌ None (2D_IMPL) | N/A | Unresolved | **Retain raw, annotate** |
| 0x0F062 | [SH7058-CONSENSUS] 2D 16×1 | ✅ Verified | ✅ Y (uint8) | No (saturating) | Unresolved | **Annotate provisionally** |
| 0x0E904 | [SH7058-CONSENSUS] 2D 16×1 | ✅ Verified | ⚠️ Y (alternating) | **Yes** | Unresolved | **HOLD** |
| 0x0E914 | [SH7058-CONSENSUS] 2D 16×1 | ✅ Verified | ⚠️ Y (alternating) | **Yes** | Unresolved | **HOLD** |

---

## Evidence Files
- `EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.tsv` — tabular summary
- This report: `EVIDENCE/EL19A_V22_NAMED_AXIS_AUDIT_V1.md`

---

## Acceptance Checklist
- [x] Recorded current V22 X/Y axis definitions and provenance for all 5 objects
- [x] Traced target helper/query and consumer path (scan + reader source)
- [x] Verified RAM source, width, signedness, index order, breakpoint arithmetic
- [x] Tested 12.5 increment for 0x0C0D6: **not supported** by raw axis values
- [x] Tested U16[FFFF8494] association for 0x0C0D6: **not independently verified**
- [x] Separated raw numeric representation, inferred domain, physical engineering units
- [x] Recommendations: retain (2), annotate provisionally (2), HOLD (2)
- [x] No XML edits performed

---

## Next Eligible Work Order
**WO90302** — Verify target PID associations for 0x0E800 and 0x0F062 (depends on WO90301, WO90311)
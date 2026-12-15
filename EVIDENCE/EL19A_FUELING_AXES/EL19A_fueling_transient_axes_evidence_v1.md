# EL19A Fueling and Transient Map Axes — Target-Side Evidence Table

**WO:** WO90065  
**Date:** 2026-12-05  
**Worker:** aistudio-sh705x-worker3  
**Target ROM:** VERSA f501.bin (SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a)  
**LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst (SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549)

---

## Summary Table

| Map | Addr | Geometry | Reader | Axes (ROM/RAM) | Axis Breakpoints | Query 1 Source | Query 2 Source | First Consumer | Donor Hypothesis | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| A552 | 0x0A552 | 16×16 UBYTE | sub_22C78 | Y=0xE291 (x4), X=0xE339 (raw) | E291: 08,10,18,20,28,30,34,38,40,48,50,58,60,70,78,80...<br>E339: 10,20,30,40,50,60,70,80,90,A0,B0,C0,D0,D7,D9,DD... | @(0x46, r13) = FFFF8534+0x46 = FFFF857A (byte) | — | Caller 1: stack @(3,r15)<br>Caller 2: r2 → 0xA272 lookup | None (MEDIUM_ROM_ONLY) | **Raw axes; query producers unresolved** |
| AC62 | 0x0AC62 | 8×8 UBYTE | sub_22C00 | Y=FFFF83FA (F226), X=FFFFA074 (F22E) | RAM (runtime) | FFFF859C+8 (byte) | Caller stack | FFFF2150+0x920 (byte) | Juke mMTEX1 (temp, ℃) | **RAM axes; query producer FFFF859C+8 unresolved** |
| ACE2 | 0x0ACE2 | 8×8 UBYTE | sub_22C00 | Y=FFFF83FA (F226), X=FFFFA074 (F22E) | RAM (runtime) | FFFF859C+8 (byte) | Caller stack | FFFF2150+0x920 (byte) | Juke mMTEX1 (temp, ℃) | **RAM axes; query producer FFFF859C+8 unresolved** |
| ACA2 | 0x0ACA2 | 8×8 UBYTE | sub_22C00 | Y=FFFF83FA (F226), X=FFFFA074 (F22E) | RAM (runtime) | FFFF859C+8 (byte) | Caller stack | FFFF2150+0x921 (byte) | Juke mMTEX1 (temp, ℃) | **RAM axes; query producer FFFF859C+8 unresolved** |
| AD22 | 0x0AD22 | 8×8 UBYTE | sub_22C00 | Y=FFFF83FA (F226), X=FFFFA074 (F22E) | RAM (runtime) | FFFF859C+8 (byte) | Caller stack | FFFF2150+0x921 (byte) | Juke mMTEX1 (temp, ℃) | **RAM axes; query producer FFFF859C+8 unresolved** |
| AB72 | 0x0AB72 | 4×4 UBYTE | sub_22B7C | Y=0xF54E, X=0xF552 | F54E: 00,2C,46,50 (0,44,70,80)<br>F552: 00,17,28,2D (0,23,40,45) | FFFF859C+8 (byte) | Caller stack | FFFFAA7+0 (byte) | None (MEDIUM_ROM_ONLY) | **Raw axes; query producer FFFF859C+8 unresolved** |
| AB62 | 0x0AB62 | 4×4 UBYTE | sub_22B7C | Y=0xF54E, X=0xF552 | F54E: 00,2C,46,50 (0,44,70,80)<br>F552: 00,17,28,2D (0,23,40,45) | FFFF859C+8 (byte) | Caller stack | FFFF9FB+0 (byte) | None (MEDIUM_ROM_ONLY) | **Raw axes; query producer FFFF859C+8 unresolved** |

---

## Detailed Findings

### 1. A552 (0x0A552) — 16×16 UBYTE Map

**Callers:** 0x29184, 0x37CC4 (both via sub_22C78)

**Reader:** sub_22C78 → sub_2344C (Y-axis ×4), sub_233CC (X-axis raw) → loc_23254 (interpolation)

**Axes:**
- Y-axis (0xE291): 16 breakpoints with ×4 scaling applied by sub_2344C. Values: 0x08, 0x10, 0x18, 0x20, 0x28, 0x30, 0x34, 0x38, 0x40, 0x48, 0x50, 0x58, 0x60, 0x70, 0x78, 0x80 (decimal: 8,16,24,32,40,48,52,56,64,72,80,88,96,112,120,128)
- X-axis (0xE339): 16 breakpoints raw. Values: 0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x70, 0x80, 0x90, 0xA0, 0xB0, 0xC0, 0xD0, 0xD7, 0xD9, 0xDD (decimal: 16,32,48,64,80,96,112,128,144,160,176,192,208,215,217,221)

**Query Sources:**
- Caller 1 (0x29184): `mov.b @(0x46, r13), r0` where r13 = FFFF8534 → source = FFFF8534+0x46 = **FFFF857A** (byte)
- Caller 2 (0x37CC4): `mov.b @(0x46, r10), r0` → source = **(r10)+0x46** (r10 set earlier in function)

**First Consumers:**
- Caller 1: Result in r7, stored to stack @(3,r15), then carried forward
- Caller 2: Result in r2, passed to 0xA272 lookup (sub_22BC0), then stored to FFFF2F00+0x3EA

**Donor Crosswalk:** MEDIUM_ROM_ONLY matches only; no donor symbol; axis sources "exact source not resolved"

**Assessment:** Axes are raw ROM breakpoint vectors. The ×4 on Y-axis is a reader artifact (sub_2344C), not a physical conversion. Query producers at FFFF857A and (r10)+0x46 remain unresolved. No target arithmetic proves physical units. VVT hypothesis unproven.

---

### 2. Transient Maps (0xAC62, 0xACE2, 0xACA2, 0xAD22) — 8×8 UBYTE Family

**Callers:**
- 0x96300 → 0xAC62 (sub_22C00)
- 0x9632E → 0xACE2 (sub_22C00)
- 0xAC4CE → 0xACA2 (sub_22C00)
- 0xAC4FC → 0xAD22 (sub_22C00)

**Reader:** sub_22C00 → sub_233CC (both axes raw) → loc_231F8 (interpolation)

**Axes:**
- Y-axis: FFFF83FA (F226) — RAM address, populated at runtime
- X-axis: FFFFA074 (F22E) — RAM address, populated at runtime
- Both axes use sub_233CC with max index 7 (8 breakpoints each)

**Query Sources:**
- Query 1 (all four): `mov.b @(8, r7), r0` where r7 = FFFF859C → **FFFF859C+8** (byte)
- Query 2: Prepared separately on caller stack (different per caller)

**First Consumers:**
- AC62/ACE2: Result in r7 → stored to FFFF2150+0x920
- ACA2/AD22: Result in r6 → stored to FFFF2150+0x921

**Donor Crosswalk:** HIGH_CANDIDATE_DONOR_HYPOTHESIS for Juke mMTEX1 (MAP, 8×8, COEFFS 0 1 0 0 0 4, units ℃). Symbol: mMTEX1. Exact payload+geometry match at Juke 0x0BD3E.

**Assessment:** Axes are runtime RAM vectors (FFFF83FA, FFFFA074) — cannot assign physical units without producer trace. Query 1 source FFFF859C+8 producer unresolved. Donor hypothesis (temperature) is plausible but NOT target-proven. Map outputs stored to FFFF2150 region — downstream semantic role unresolved. **No target arithmetic proves ℃ conversion.**

---

### 3. AB62/AB72 (0xAB62, 0xAB72) — 4×4 UBYTE Paired Family

**Callers:**
- 0x6E6B8 → 0xAB72 (sub_22B7C)
- 0x6E6FE → 0xAB62 (sub_22B7C)

**Reader:** sub_22B7C → sub_233CC (both axes raw, max index 3) → loc_231F8 (interpolation + MAC arbitration)

**Axes (ROM-resident):**
- Y-axis (0xF54E): [0, 44, 70, 80] (4 breakpoints)
- X-axis (0xF552): [0, 23, 40, 45] (4 breakpoints)

**Query Sources:**
- Query 1 (both): `mov.b @(8, r7), r0` where r7 = FFFF859C → **FFFF859C+8** (byte)
- Query 2: Prepared in r5/r6 from earlier computation (caller-specific, involves FFFF859C word at +0x16, shift/divide logic)

**First Consumers:**
- AB72: Result in r6 → stored to FFFFAA7 (byte)
- AB62: Result in r5 → stored to FFFF9FB (byte)

**Donor Crosswalk:** MEDIUM_ROM_ONLY matches only; NO_DONOR_SYMBOL; axis sources "exact source not resolved"

**Assessment:** Axes are raw ROM breakpoint vectors with small integer values. FFFF859C+8 query producer unresolved. Second query involves runtime arithmetic (shift/divide) on FFFF859C+0x16 word. Output bytes stored to RAM — downstream role unresolved. **No target arithmetic proves physical units.**

---

## Cross-Cutting Observations

### FFFF859C+8 — Shared Query Byte
- Used by all transient maps (AC62, ACE2, ACA2, AD22) and AB62/AB72 as first query coordinate
- Producer NOT established in LST; references span multiple WOs (WO65248, WO70099, WO70107)
- WO65248 traces FFFF84A4 (PID $43 absolute load) but FFFF859C+8 is a distinct field
- Reader Trace v0.2 (WO70099/WO70107) can capture per-call values but static producer remains unknown

### Axis Physical Units
- **No map** has target-side arithmetic proving engineering-unit conversion (×0.1, ×0.01, offset, etc.)
- A552 Y-axis ×4 is reader-internal (sub_2344C), not a physical scaling
- Transient map axes are RAM-resident — donor ℃ hypothesis (mMTEX1) not target-verified
- AB62/AB72 axes are small raw integers (0-80, 0-45) — no conversion evidence

### Map Output Semantics
- All map outputs terminate in RAM staging cells (FFFF2150, FFFFAA7, FFFF9FB, FFFF2F00)
- No output traces to injector pulse, fuel schedule, AFR target, or physical actuator
- Consistent with WO65305 finding: fuel/AF candidates are "internal correction cascades"

---

## Recommendations

1. **Do not promote** any axis to physical units in RomRaider XML without target arithmetic proof.
2. **Label axes** with query source formula where known:
   - A552 Y: `query_byte = [FFFF857A]` (Caller 1) / `[(r10)+0x46]` (Caller 2); breakpoints = ROM 0xE291 ×4 (reader)
   - A552 X: `query_byte = [FFFF857A]` / `[(r10)+0x46]`; breakpoints = ROM 0xE339 (raw)
   - Transient Y/X: `query_byte = [FFFF859C+8]`; breakpoints = RAM FFFF83FA / FFFFA074 (runtime)
   - AB62/AB72 Y: `query_byte = [FFFF859C+8]`; breakpoints = ROM 0xF54E [0,44,70,80]
   - AB62/AB72 X: `query_byte = [FFFF859C+8]`; breakpoints = ROM 0xF552 [0,23,40,45]
3. **Defer donor ℃ hypothesis** (Juke mMTEX1) for transient maps — record as "donor hypothesis only, not target-proven"
4. **Priority for future work:** Resolve FFFF859C+8 producer (shared across 6 maps) and A552 query producers.

---

## Evidence References

| Source | WO/Artifact |
|---|---|
| A552 callers/axes | WO64905, WO65305, LST lines 42442-42452, 80304-80312 |
| Transient map callers/axes | WO70094, LST lines 324835-324870, 382553-382588 |
| AB62/AB72 callers/axes | WO64967, LST lines 223112-223122, 223160-223165 |
| Reader helpers | LST sub_22C78 (26128), sub_22C00 (26057), sub_22B7C (25981) |
| Axis breakpoints | LST 0xE291 (18335), 0xE339 (18347), 0xF54E/F552 (ROM data), FFFF83FA/FFFFA074 (RAM) |
| Donor crosswalk | WO70094: EVIDENCE/EL19A_DONOR_CROSSWALK/donor_symbol_candidate_crosswalk_v1.tsv |
| FFFF859C+8 context | WO65248, WO70099, WO70107 |

---

**End of Evidence Table**
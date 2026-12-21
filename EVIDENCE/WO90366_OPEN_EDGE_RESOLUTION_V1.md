# WO90366 — Open Consumer-Edge Resolution V1 (EL19A / VERSA f501.bin)

**Target ROM:** `VERSA f501.bin` (`8CMCKRN5`, SH705822N big-endian, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)  
**Source Disassembly:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`  
**Scope:** Bounded static instruction verification closing four previously open consumer/producer edges from `WO90366`, `WO90273`, and `WO90274`. No XML/ROM edits; physical units and donor-only semantics remain unpromoted unless target-proven.

---

## 1. Closed Producer Edge: `S16[FFFF119C + 2*ch]` & `U16[FFFF15C8 + 2*ch]` inside `sub_5425C` (WO90366 §3.1 / `0x88CE` / WO90273)

- **Previous Gap (`WO90366 §3.1`):** Inspection stopped at `0x5433C` (`U16[FFFF15C8 + 2*ch]`) and flagged `FFFF119C + 2*ch` (consumed by `sub_4A912` against `U8[0x88CE] << 7`) as having an unresolved producer.
- **Target Instruction Proof (`sub_5425C`, `GBR = 0xFFFF1054`, called from 4-channel loop `ch = 0..3` at `0x4AD10` with `r4 = ch`, `r7 = 2*ch`):**
  1. `0x542C2..0x5430A`: Computes channel word into `U16[FFFF1D66 + 2*ch]` (`FFFF1D12 + 0x54 + r7`) from `U16[FFFF1C78+0x22] * U8[FFFF1471]`, `sub_223FC`, and `U16[FFFF1024]` / `U16[FFFF8494]`, clamped `[0, 0xFFFF]`.
  2. `0x54326..0x5433C` (`loc_54334`): Reads `r6 = U16[FFFF1D66 + 2*ch]`. When `FFFF85FD.bit7` is set OR `FFFF8613+5.bit4` (`FFFF8618.bit4`) is clear, stores reference/baseline `U16[FFFF15C8 + 2*ch] = r6` (`FFFF1054 + 0x574 = FFFF15C8`).
  3. **`0x5433E..0x5436A` (`loc_5433E`, UNCONDITIONAL, 44 bytes after `0x5433C`):**
     - Loads `r4 = extu.w(U16[FFFF1D66 + 2*ch])` and `r5 = extu.w(U16[FFFF15C8 + 2*ch])`.
     - Computes `delta = r4 - r5` (`0x54350`), clamps signed 16-bit to `[-0x8000, +0x7FFF]` (`0x54352..0x5435E`).
     - At `0x54360..0x5436A`: computes `r6 = gbr + (0x52 << 2)` = `0xFFFF1054 + 0x0148` = **`0xFFFF119C`**, and executes `mov.w r5, @(r0, r6)` -> **writes `S16[FFFF119C + 2*ch]`**.
- **Downstream Consumers in `loc_4AD00` loop (`ch = 0..3`):**
  - `0x4AD16 -> sub_4A912` (`0x4A922..0x4A95C`): loads `S16[FFFF119C + 2*ch]` (`0xFFFF1000 + (0x67 << 2)` = `0xFFFF119C`), compares `>= (U8[0x88CE] << 7)` (`0x08 << 7 = 0x0400`), and conditionally sets channel bit in `U8[FFFF100E]`.
  - `0x4AD1A -> sub_4765C` (`0x4769C`): reads `S16[FFFF119C + 2*ch]` sign (`cmp/pz`).
  - `0x4AD32 -> sub_4B498` (`0x4B4F2`): reads `S16[FFFF119C + 2*ch]` for per-channel filtering into `FFFF11CC + 2*ch`.
- **Boundary Retained:** `sub_5425C` is proven to produce **both** `U16[FFFF15C8+2*ch]` and `S16[FFFF119C+2*ch]` (specifically the signed change relative to the gated `FFFF15C8+2*ch` snapshot); physical units (e.g., donor `mLASNIA` ms) and physical injector/cylinder-to-channel mapping remain unpromoted.

---

## 2. Closed Provisional Operands `0x8307` (`0xB3`) & `0x830B` (`0x2D`) — AFM / P0101 Chain

- **Storage Block:** `0x8304..0x830B` (`4D 0C FF B3 50 A0 02 2D`): `0x8307` = `@(3, 0x8304)` = `0xB3` (179), `0x830B` = `@(7, 0x8304)` = `0x2D` (45).
- **Exact Target Consumers (missed earlier due to struct base offset `0x8304 + 7`):**
  1. **`0x8307` (`sub_76736` P0101/AFM monitor, `0x768FC..0x7691E`):** Following lookup through `0x10AA4`/`0x10A84`, `0x0F712`, `0x10F8A`, `0x0E9FC`, `0x0F12E`, `0x0EE96`, multiplies scaled value `r6` by `U8[0x8307]` (`0xB3`), shifts (`>> 24` via `shlr8; swap.w; exts.b; xtrct`), and stores to `U8[FFFF1094]` (`@(0x40, gbr)` with `GBR = 0xFFFF1054`).
  2. **`0x830B` (`sub_36E02` AFM load/level monitor, `0x36E52..0x36E6A`, `GBR = 0xFFFF180C`):** Directly consumes filtered `0x0FEE0` output `U16[FFFF1810]` (`sub_36A26` + `0x87C6`):
     `r6 = (extu.w(U16[FFFF1810]) - extu.w(U16[FFFF1820])) * U8[@(7, 0x8304)]` (signed check at `0x36E6A`, shifted/accumulated into `U16[FFFF1818]` when not gated by `FFFF85F6.bit7` / `FFFF861A+2.bit5` / `FFFF38E5`). Note: `0x36ED8` and `0x370D8` both load base `dword_8304` into `r4`/`r3` (`0x830B` = offset `+7`).
- **Remaining Gap:** In Stage-16 disassembly, `FFFF1820` (`@(h'14, FFFF180C)`) has one explicit direct reader at `0x36E58` (`sub_36E02`); its writer was not isolated by literal `0xFFFF1820` or `FFFF180C+0x14` instructions (nearby `loc_292C4` writes `FFFF180C`, `FFFF180E`, `FFFF181C`, `FFFF181E`), so `0x8307`/`0x830B` remain raw provisional calibration operands outside V22/V23 promotion.

---

## 3. Ignition Producer-to-Timer Closure & Bit-7 Masking Boundary (`WO90274` / `0x09B2E`, `0x09C2E`, `0x09DAE`)

- **Complete Static Chain Proven in `VERSA f501.bin`:**
  1. **`sub_472DC` (`0x47550..0x4762A`):** Calls `sub_22CB8` against `0x09C2E`, `0x09DAE`, or `0x09B2E` (using `X=0x0E4AC`, `Y=0x0E4BC`, bit-7 carry from sampled `P00` corner), storing raw UBYTE outputs to `FFFF1324` (`FFFF1054 + 0x2D0`) and `FFFF1325` (`FFFF1054 + 0x2D1`).
  2. **`sub_4410E` (`0x4410E..0x4415C`):** Reads `FFFF1324` and `FFFF1325`, **explicitly masks bit 7 with `and #h'7F` at `0x4411C` and `0x44126`**, storing 7-bit values to `U8[FFFF108D]` and `U8[FFFF108F]`, `U8[FFFF108E] = max(0, FFFF108F - FFFF108D)` (gated by `ROM[0x8CD3].bit1`, read at `0x5BFE0`/`0x5C3B0`), and `U8[FFFF1D13] = max(0, FFFF108D - U8[FFFF85A5])`. Static grep of `FFFF1054 + 0x2D0/0x2D1` finds no direct instruction testing bit 7 (`0x80`) of `FFFF1324`/`FFFF1325`.
  3. **Producer of `U8[FFFF1992]` (`sub_46E42` = `calculate_state_dependent_correction_1992`):** Called immediately before `sub_470CC` inside `0x47276` (`0x47284 -> 0x46E42..0x470CA`, `0x47288 -> sub_470CC`). Reads prior `FFFF1992` (`@(2, FFFF1990)` at `0x46E6E`), integrates `FFFF1088` + `FFFFB374` (+ clamped `FFFF9B22` when `FFFF9BC0.bit2`), applies state-dependent correction offsets `0x82D5..0x82DC` and clamps, and **writes `U8[FFFF1992]` at `0x470B6` (`mov.b r0, @(2, r9)`)**. Note: `sub_4410E` writes `FFFF108D..108F` (`+0x39..+0x3B`), whereas `sub_46E42` reads `FFFF1088` (`+0x34`).
  4. **`sub_470CC` -> `sub_27720` -> `ATUII_TCNT11` & `0xFFFFF700`:**
     - `sub_470CC` (`0x470CC..0x4718A`) reads `U8[FFFF1992]` (`0x470F8`/`0x4710E`/`0x47136`), computes `U8[0x841D] - U8[FFFF1992]` (+ `U8[0x8E5B]` or `- U8[0x8435]`, clamped `[0, U8[0x86F1]]`), writes `U8[FFFF85CB]` (`0x4716C`/`0x4717C`), and calls `sub_27720(r4=U8[FFFF85CB])` at `0x47180`.
     - `sub_27720` (`0x27720..0x2794A`) calls `sub_25D36(r4, &FFFF126A, &FFFF126C)` (`0x25D36` multiplies `r4 * 0x199A >> 16`, storing quotient to `FFFF126A` and remainder to `FFFF126C`), converts `FFFF126C` via `U16[FFFF1C30]` to `U16[FFFF139C]` (`+0x348` at `0x277E6`), programs **`ATUII_TCNT11+2` (`0xFFFFF5C2` at `0x278DA`) / `ATUII_TCNT11+4` (`0xFFFFF5C4` at `0x27860`) / `ATUII_TCNT11+0xA` (`0xFFFFF5CA` at `0x27868`, `0x278E6` clearing bit 1)**, and updates `0xFFFFF700` (`0x278A4`, `0x27906`).
- **Boundaries Retained:** `x-64` physical spark-degree scaling and external coil-driver pin/cylinder assignments remain **unproven** (`x-64 IGNITION DEGREE SCALING FLAG` kept active for V23 `Raw_UBYTE` presentation).

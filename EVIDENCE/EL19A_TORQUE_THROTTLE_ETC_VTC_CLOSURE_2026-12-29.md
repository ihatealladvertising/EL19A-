# EL19A Gap-4 Static Closure: Closed-Loop Override, Torque/Throttle/ETC Pipeline, Peripheral Census, and Channel-7/0x0EEDE Boundaries

- **Date:** 2026-12-29
- **Mode:** `RECORD_ONLY` (documentation/evidence only; zero changes to `.bin`, `.xml`, `.xdf`, `.lst`, or calibration bytes)
- **Pinned Target:** Stock `VERSA f501.bin` (FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB, big-endian, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`
- **Explicit Exclusion:** `f501_MOD.bin` is excluded from operating-model analysis.

---

## 1. Closed-Loop Override & `U16[FFFF1820]` Audit Closures

### 1.1 `sub_55518` / `sub_55F20` -> `0x6400` Open-Loop Unity Override (Closes Gemini Audit §3.3)
- **Call Path (`0x55518..0x55F64`):** `sub_55518` sets `gbr = 0xFFFF8A34`, dispatches `sub_55F20` (`gbr = 0xFFFF8B50`) and `sub_553B8`, and copies `U8[FFFF8A44..FFFF8A45]` into `U8[FFFF8ADC..FFFF8ADD]`.
- **Override Predicate & Store (`0x55CE8`):** `sub_55518` tests `U8[FFFF8A34 + 0x3C].bit4` (`FFFF8A70.bit4`). When set (`1`), the per-channel loop evaluates `U8[FFFF8A44 + ch]` and its companion condition bits and stores `0x6400` (`25600`, unity `1.0000`) into `U16[FFFF8A34 + 2*ch]`, bounded against `U16[0x9184]` / `U16[0x9182]` and written out to `U16[FFFF33CC]` (Bank 1) and `U16[FFFF33CE]` (Bank 2).
- **Disposition:** `EXACT_TARGET`. The writer edge flagged open in `EL19A_GEMINI_2026-12-29_OPERATING_NOTES_AUDIT.md` §3.3 is proven.

### 1.2 `sub_36E02` & `U16[FFFF1820]` Refutation of "Actual TPS" Claim
- **Proven Producer (`0x20B92..0x20B9A`, `0x2201A`):** `sub_21FFC(dst=0xFFFF181C, src=0xFFFF180C, len=0x10)` snapshots the 16-byte air-flow filter block, copying current filtered `0x0FEE0` MAF value `U16[FFFF1810]` (`x[n]`) into `U16[FFFF1820]` (`x[n-1]`).
- **Consumer (`0x36E02`):** Computes a lead-lag / derivative MAF transient compensation (`x[n]` vs `x[n-1]`).
- **Disposition:** `EXACT_TARGET`. Refutes the prior donor/note interpretation that `U16[FFFF1820]` represents actual throttle position (`TPS`) compared against throttle target.

---

## 2. Exhaustive ROM-Wide Peripheral, Vector, & Memory-Mapped Interface Census (`PC < 0x100000`)

To close all speculation about how SH7058 drives the electronic throttle body (`ETC`) in EL19A, all `.data.w` (`0xF000..0xFEFF`), `.data.l` (`>= 0x00100000` and `0xFFFFC000..0xFFFFFFFF`), MMIO symbols, and the reset/interrupt vector table (`0x000000..0x000400`) were inspected:

| Peripheral / Range | Observed References in Stock `VERSA f501.bin` | Proven Role & ETC Boundary |
|---|---|---|
| **`MMT` / `PWM` / `MTU` / `DAC`** | **Zero references** across entire ROM | EL19A contains **no** SH7058 MMT/PWM/MTU throttle H-bridge driver registers (`PBDR_W` at `0x015498` lies inside calibration/descriptor data `0x15438..0x154D0`). |
| **External ASIC (`0x00100000+`)** | **Zero references** | No external memory-mapped throttle ASIC bus window accessed by CPU. |
| **`SCI2` (`0x05CC34..0x05D848`)** | Calls `sci_write_control_06_and_poll` (`0x06` WREN / `0x04`) with ROM table `0x13B10` | Clocked-synchronous **SPI EEPROM** driver (`0x02A850` / `0x02A90E`), not ETC actuator telemetry/command. |
| **`SCI3` (`0x0250EE..0x025206`) & `SCI4` (`0x025A08..0x025A98`)** | One-shot boot initialization only (`0x0ADF5A` `SCI0` hit is only `and r5, r0` mask `0xF000`) | No runtime ETC motor PWM/bridge task observed on `SCI3`/`SCI4`. |
| **`PFIOR_W + 6` (`0xFFFFF74E` `PFDR`)** | `0x080AB6..0x080B70` toggles `PFDR.bit12` during `0xAAAAAAAA`/`0x55555555` test | RAM/watchdog diagnostic check (calls `sub_71F74` DTC `0x63`/`0x68`), not an H-bridge PWM output. |
| **`PBIOR_W` (`0x25966`), `PLIOR_W` (`0x2598E`)** | Port-direction/data boot initialization | Init-only setup; not an analog/PWM ETC motor loop. |
| **`ATUII` (`0xFFFFF440..0xFFFFF6FF`)** | Ch0/1 (`F440` crank/cam capture), Ch2/3/5 (`F480`/`F4E0` spark/dwell), **Ch7 (`F580` `TCNT7A`, `F58A` `CYLR7B = U8[0x8FD7]*125 = 4125`, `F592` `BFR7B`)**, Ch8 (`F640` `DCNT8A` 4 injectors), Ch9 (`F680` `ECNT9A`), Ch11 (`F5C0` `TCNT11` ignition) | **`ATUII_BFR7B` (`0xFFFFF592`) is the only variable-duty PWM output channel** in EL19A (see §5). |
| **`ADC0` (`0xFFFFF800` at `0x25220`/`0x2525C`) & `HCAN1`** | `0x25220` scales raw ADC registers; `HCAN1` TX builders (`sub_AFE5A`, `sub_B512A`) | Any off-chip ETC setpoint/torque telemetry or fault shutdown relay handoff leaves SH7058 via **`HCAN1` / discrete supervisor/relay logic** or an external throttle sub-controller — SH7058 computes internal torque/TVO targets (`FFFF1642`/`FFFF150C`/`FFFF163C`/`FFFF1D70`) rather than driving an H-bridge PWM directly on-chip. |

---

## 3. Torque / Pedal / QH0 / Target TVO Pipeline (`0x02189C..0x0219F8`)

### 3.1 Critical Base-Register Struct Disambiguation (`0xFFFF1054` vs `0xFFFF2150`)
Both the `0xFFFF1054` (torque/air/TVO control) struct and `0xFFFF2150` (diagnostic/monitor) struct use identical low-hex field offsets (`0x4F8`, `0x5EE`, `0x5F0`, `0x5FA`, `0x5FE`, `0x728`, `0x72C`). Inspecting the base register (`r14`/`r11`/`r7`/`r5`) proves:
- `0x08E750`, `0x08F018`, `0x096A32`, `0x0971CE`, `0x040FA2`, `0x04CAB8`, `0x062738`, and `0x09DE1A` access **`0xFFFF2150`** (`0xFFFF2648+`), **NOT** the `0xFFFF1054` torque/throttle state block.

### 3.2 Stock Scheduler Execution Chain & Key-15 Surface Joins (`#5a`, `#5b`, `#6`, `#14`)

Executed deterministically by `sub_20DCE`'s 122-task table (`0x02187C..`):

1. **`loc_66C80` (`0x02189C`):** Scales `U8[0x8F56]` (`0` in stock) and `U8[0x8F59]` (`6` in stock) by `20` into `FFFF929C`/`FFFF929E` & `FFFF102E`; interpolates `0x10266` (`sub_22E7C` on `U16[FFFF1000] * 0x51`).
2. **`loc_6AEC8` (`0x0218AC`):** Reads `U16[FFFF1054+0x384]`, `U16[FFFF84D4+0x2E]`, `U16[FFFF1054+0x234]`, curve `0x10FEB` (`sub_22E7C`) -> **`U16[FFFF1054+0x5D0]` (`0xFFFF1624`)**; `sub_6B058` scales `0x1054+0x5D0` (`0x5D0`) -> **`U16[FFFF1054+0x5FA]` (`0xFFFF164E`)**.
3. **`loc_695FC` (`0x0218B0`):** Reads `U16[FFFF1054+0x384]` -> curves `0x10EEA`/`0x1100A`/`0x10F2A`/`0x1104A` (`sub_22FAC`) -> **`U16[FFFF1054+0x5BC]` (`0xFFFF1610`)**; also interpolates **Key-15 `#5a` (`0x0CD56`)** via `sub_22D68` (axes `0xE2C9`/`0xFEC0`) minus `0x8000` -> **`U16[FFFF1054+0x5E0]` (`0xFFFF1634`)**. Consumers of `FFFF1634`:
   - `0x06A882`: multiplies `FFFF1634` (`5E0`) into `U16[FFFF1054+0x518]` (`0xFFFF156C`),
   - `sub_6B0EC` (`0x06B118`): muxes `5E0` vs `5FA` -> **`U16[FFFF1054+0x5F6]` (`0xFFFF164A`)**,
   - `0x06B944`: consumes `5E0` in tail block `loc_6B918`.
4. **`loc_6C450` (`0x0218B4`) -> tail `loc_6B918`:**
   - `sub_6BB9C` blends `51C`/`51E` by `U16[FFFF1D12+0x50]` -> `U16[FFFF1054+0x516]` (`0xFFFF156A`, read by `0x06A9B4`, `0x06B048`, `0x06B3F0`, `0x06BBFA`).
   - `sub_6B160` evaluates **Key-15 `#5a` (`0x0CD56`) + Key-15 `#14` (`0x0D856`)**; `sub_6B236` evaluates **`0x0CD56`** alongside `U16[FFFF2150+0x2D2]` (`0xFFFF2422`, from `#5b` / `0x082828` monitor); `sub_6B53C` evaluates **`0x0CD56`** -> **`U16[FFFF1054+0x5F8]` (`0xFFFF164C`)**, `FFFF1D72`, **`U16[FFFF1054+0x5FE]` (`0xFFFF1652`)**, `FFFF1654` (`600`), and `FFFF1658` (`604`).
5. **`loc_696F0` (`0x0218C0`):** Interpolates `0x128FE`/`0x12D58` -> `FFFF1054+0x6CE`, scaled by `FFFF1860+0x10C` -> `U32[FFFF1054+0x6F8]`.
6. **`loc_6A1B0` (`0x0218C4`) — STOCK-DISABLED BRANCH PROVEN:**
   - Calls `sub_6A75C` (#6 `0x0D8D6` -> `FFFF1254` -> `FFFF2150+0xB34` `0xFFFF2C84`) and `sub_6A7B8` (#5b `0x11FC4` x `FFFF2C84` x `FFFF1640` (`5EC`) -> `U16[FFFF2150+0xB50]` `0xFFFF2CA0`) **only when `ROM[0x08B51].bit5 == 1` (`0x06A1BC`/`0x06A1D8`) AND `ROM[0x08CD3].bit7 == 0` (`0x06A1C6`/`0x06A1E4`) AND `FFFF864A.bit6 == 1` (`0x06A22E`)**.
   - **Stock `VERSA f501.bin` Values:** **`ROM[0x08B51] = 0x40`** (`bit5 = 0`) and **`ROM[0x08CD3] = 0x80`** (`bit7 = 1`). Both static gates disable `sub_6A75C` and `sub_6A7B8` at every tick; execution branches to `loc_6A200` (`U16[FFFF2150+0xB4C] = U16[FFFF1054+0x732]`), leaving `0xFFFF2CA0` at its init `0x8000` (`0x074B4C`/`0x08875C`).
7. **`loc_67388` (`0x0218D0`):** Arbitrates `FFFF1652` (`5FE`), `FFFF1658` (`604`), and `FFFF3470` against `FFFF2150` bounds -> **`U16[FFFF1054+0x5EE]` (`0xFFFF1642`)** and **`U16[FFFF1054+0x5F0]` (`0xFFFF1644`)**.
8. **`loc_660CC` (`0x0218D8`):**
   - `sub_664B2` loads coefficients (`0xB6FC+...`, `0x9A1D+0x24`) into `FFFF1054+0x210/0x212/0x22C/0x22E/0x230/0x314`.
   - `sub_6664A` converts `FFFF1642` (`5EE`) -> `U16[FFFF1054+0x4A6]` (`0xFFFF14FA`) -> `<<9` -> two-stage IIR accumulator `FFFF1510` (`4BC`) / `FFFF1538` (`4E4`); `sub_66B0E` shifts `>>13` -> **`U16[FFFF1054+0x4B8]` (`0xFFFF150C`)**.
   - `loc_66BB8` writes bounded **`U16[FFFF1D12+0x5E]` (`0xFFFF1D70`)** and **`U16[FFFF1054+0x5E8]` (`0xFFFF163C`)**.
   - **Verified Downstream Consumers of `loc_660CC` Outputs:**
     - `0x045F88..0x045FA2`: compares `|U16[FFFF14FA] - U16[FFFF150C]|` via `sub_22494` (> `0x200`?) to transition `U8[FFFF1054+0x104]` (`0x41*4`).
     - `0x06E0E2..0x06E15E`: compares `U16[FFFF1D70]` (`FFFF1D12+0x5E`) vs `U16[FFFF163C]` (`FFFF1054+0x5E8`), sets/clears `U8[FFFF34F1].bit7` (`34C1+0x30`), bounds against `FFFF2150+0xA54/+0xA44/+0xA46/+0xA40` (initialized to `0x7FFF`/`0x8000` in `0x29C78..0x29CC6`), and stores **`U16[FFFF2150+0xA32]` (`0xFFFF2B82`)**.
     - `0x0C0628..0x0C0648`: compares `U16[FFFF1642] >= U16[FFFF2150+0x30E]` and `U16[FFFF1640] >= U16[FFFF1D70]` (`FFFF1D12+0x5E`) -> sets/clears bit4 at `r8+0x7B`.
9. **`loc_6CCFE` (`0x0218E0`) — STOCK-DISABLED BRANCH PROVEN:**
   - Gates `sub_6CB06`, `sub_6CB56`, `sub_6CBC2` (`max(50, S16[FFFF154C]) * U16[FFFF1054+0x202] -> U16[FFFF1054+0x200]` `0xFFFF1254`), `sub_6CC22` (`0xFFFF1254` -> `FFFFA71C`), and `loc_6CC8C` (`0x0CD56` + `FFFFA71C` -> `FFFF1648` `5F4`) on `ROM[0x08B52].bit4 == 1` (`0x06CD00`).
   - **Stock `VERSA f501.bin` Value:** **`ROM[0x08B52] = 0x00`** (`bit4 = 0`), so `loc_6CCFE` returns immediately (`loc_6CD1C`) in stock `VERSA f501.bin`.
10. **`loc_67070` (`0x0218E8`):** Looks up `U16[FFFF1054+0x474]` (`0xFFFF14C8`) against `0x0F712`/`0x10F8A` (`sub_22FAC`) `>>2` -> writes **`U16[FFFF33E6+6]` (`0xFFFF33EC`)** (double-buffered by `sub_20DCE` at `0x021240`).
11. **`loc_695D2` (`0x0219F0`) — ACTIVE Consumer of Key-15 `#5b` (`0x11FC4`):**
    - `sub_692B8` reads `U16[FFFF1860+0x10C]` (axes `0x128AE`/`0x128BF` via `sub_23170`/`sub_21BE4`) and `U16[FFFF1054+0x5EC]` (`0xFFFF1640`), interpolates **Key-15 `#5b` (`0x11FC4`)** -> `U16[FFFF1054+0x72C]` (`0xFFFF1780`).
    - `sub_69496` arbitrates `FFFF1780` (`72C`) with `FFFF1054+0x3B0` (or `5BC`) -> `U16[FFFF1054+0x728]` (`0xFFFF177C`).
    - `loc_694CA` compares `FFFF177C` (`728`) against `0x12CBE+0x3E`, interpolates `0x12BDE`/`0x12B9E`/`0x12C7E` (`sub_2319C`), scales with `U8[0x113A3]` & `U16[FFFF1860+0x10C]` -> writes **`U16[FFFF1054+0x700]` (`0xFFFF1754`)**.
    - **Active Consumer (`0x082820..0x08289E`):** Computes `|U16[FFFF1054+0x474] - U16[FFFF1054+0x700]|` (`|FFFF14C8 - FFFF1754|`) -> stores **`U16[FFFF2150+0x2D2]` (`0xFFFF2422`)**! When `FFFF2422 <= 0x38` (gated by `FFFF92A4 == 1` and `FFFF3628[5].bit1 == 0`), clears monitor flag and avoids `sub_71F74(0x54)` (DTC slot `0x54` at `0x08289A`); additionally **`FFFF2422` (`2D2`) is read inside `sub_6B236` at `0x06B2C6`/`0x06B346`** on the active `#5a` throttle path!
12. **`loc_5C6A8` (`0x0219F8`) — ACTIVE Consumer of Key-15 `#6` (`0x0D8D6`):**
    - Calls `sub_5C250` (`0x5C288` interpolates **Key-15 `#6` (`0x0D8D6`)** -> `U16[FFFF1054+0x4F6]` `0xFFFF154A`) -> `sub_5C2A4` (writes `U16[FFFF1054+0x4F8]` `0xFFFF154C`) -> **`sub_5C040` (`0x05C054`) and `sub_5C398` (`0x05C426`)** actively consume `U16[FFFF1054+0x4F8]` (`0xFFFF154C`) on every pass even with `loc_6CCFE`/`loc_6A1B0` disabled in stock ROM.

---

## 4. Channel-7 `CYLR7B`/`BFR7B` (`loc_AE670` -> `0x02122A` Snapshot -> `ATUII_BFR7B`) & `0x0EEDE` Boundary

### 4.1 Resolution of `U8[FFFF1D74]` (`0xFFFF1D12+0x62`) -> `U8[FFFF1D0A]` (`0xFFFF1CA8+0x62`) -> `ATUII_BFR7B`
- **Proven Copy Direction (`0x021FFC..0x022040`):** `sub_21FFC` (`r11` in `sub_20DCE`) copies from `r2` (`src`) to `r1` (`dst`) (`mov.l @(0x38, r2), r3` -> `mov.l r0, @(0x3C, r1)`).
- **Scheduler Post-Loop Snapshot (`0x021222..0x021236`):** Immediately after running all 122 tasks (`0x02187C..`), `sub_20DCE` calls `sub_21FFC(dst=r1=0xFFFF1CA8, src=r2=0xFFFF1D12, len=r0=0x6A)`.
- **Chain Closure:**
  1. Scheduler entry `0x0219C4` runs `loc_AE670` -> `sub_AF17A` (`gbr = 0xFFFF1D12`) -> **`U8[FFFF1D12 + 0x62]` (`0xFFFF1D74`)**.
  2. `sub_20DCE` (`0x02122A..0x021234`) copies `0xFFFF1D12..0x1D7B` -> `0xFFFF1CA8..0x1D11`, transferring `U8[FFFF1D74]` into **`U8[FFFF1D0A]`** (`0x1CA8 + 0x62`).
  3. `loc_AF47A` / `sub_AF538` reads `U8[FFFF1D0A]` when `FFFF3620.bit3 == 0` and `FFFF85F4.bit6 == 0` and writes **`ATUII_BFR7B` (`0xFFFFF592`)** against period register **`ATUII_CYLR7B` (`0xFFFFF58A = U8[0x8FD7] * 125 = 33 * 125 = 4125`)**.
- **Stock Feature Gate Check (`0x0AF374`):** Tests `ROM[0x0860B].bit3` (`0x0AF3B0..0x0AF3B4`) and uses `ROM[0x08F2D] = 0x28` (`40` at `0x0AF390`); output pin mapping beyond `ATUII_BFR7B` remains board-pin-level (`INFERRED_HARDWARE_JOIN`).

### 4.2 `0x0EEDE` Downstream Boundary (`0x062500..0x062740`)
- Consumes `U16[FFFF2150+0x5DE]` and clipped/`>>7` `r13` via `sub_22EFC` (`0xE04A` axis), stores `<<8` into `U16[FFFF2150+0x798]`, clamps against `U16[gbr+0x1AE]` (`0xFFFF9002`, seeded via `U8[0x8984] << 10` -> `FFFF1036`), and updates `U16[gbr+0x1D2]` -> `U16[FFFF2150+0x728]` (`0xFFFF2878`) and `gbr+0x1DC`/`0x1DE`. Pure diagnostic/threshold clamp (`FFFF2150` struct); no PWM/VVT pin driver join exists.

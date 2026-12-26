# Synthesized Methodology: Extracting a Tuner-Ready RomRaider XML / XDF from a Nissan SH7058 Binary

**Scope:** Reusable end-to-end reverse-engineering workflow for 1 MiB Nissan/Infiniti Hitachi SH7058 (`SH7058` / `SH705822N`, big-endian SH-2) engine control ROMs—synthesized from structural whole-ROM cartography, the NissanECU wiki anchor/pin workflow (`Firmware_re`), SH-2 `r4/r5/r6` table-reader conventions, cross-ROM engine-family context (`MR18` / `MR20` / `M4R` / `CF48D` / `VQ40`), and the target-side arithmetic, OBD/Mode `$06`/DTC, and XML-validation breakthroughs used to close `EL19A` (`VERSA f501.bin`, FID `8CMCKRN5`) to 472 validated items (`288 Main / 184 Other`).

---

## Core Design Philosophy

A production-quality XML cannot be built by donor name matching alone, nor by brute-force disassembly from address `0x000000` without context. Reliable extraction combines **five mutually checking layers**:

1. **Whole-ROM Structural Cartography:** Partition the 1 MiB image into calibration, mirror, diagnostic, metadata, and code envelopes before naming tables.
2. **Contextual Engine & Architecture Filtering:** Separate universal Nissan Hitachi control blocks from powertrain-specific hardware (cylinder count, NA vs. turbo, intake-only servo VTC vs. dual-bank hydraulic VTC).
3. **Wiki Anchor / Pin Triangulation:** Use high-entropy anchor constants, signature table shapes, call-table alignment, and rail order from well-documented donor ROMs/A2Ls as **working hypotheses**—never blind proof.
4. **SH-2 Binary Proof (`r4/r5/r6` + Arithmetic + OBD/DTC/Hardware Backtracing):** Prove every promoted table's dimensions, axis bindings, signedness, scaling, and live consumer path directly inside the target listing.
5. **Curation & Automated Definition Hardening:** Separate tunable `Main` surfaces from `Other` constants/sentinels/diagnostics, keep unproven semantics honestly frozen, and gate every export on overlap, bounds, and XDF math checks.

---

## Stage 1: Whole-ROM Structural Cartography & Nissan SH7058 Architecture

Before tracing individual maps, establish the repeatable 1 MiB memory layout common to Nissan SH7058 ECUs (grounded in EL19A `R01–R31` and `Z01–Z22`):

### 1.1 Repeatable 1 MiB Region Map (`R01–R31` Archetype)

| Band (Typical EL19A Envelope) | Structural Role | Extraction Treatment |
|---|---|---|
| `0x000000–0x005C94` (`R01–R02`) | Primary reset/exception vectors, boot, peripheral & ATU/ADC/HCAN init | Inspect for startup flag copies and hardware clock/timer prescalers (`PSCR`, `TCR`); **not** calibration data. |
| `0x005C94–0x008200` (`R03–R10`) | Mostly `0xFF` erased gaps + small secondary ID/metadata record | Locate ROM ID/metadata anchors; skip erased bands. |
| `0x008200–0x009B00` (`R11`) | **Calibration preface, checksum, configuration switches & 1D scalar pool** | Note: checksum spans (e.g., `0x08200–0x20000`) exceed true calibration bounds. Extract scalars via GBR/literal refs; distinguish tunable constants from config flags. |
| `0x009B00–0x01135A` (`R12`) | **Primary calibration bank** (3D maps, 2D curves, axis vectors) | Densest Main-table target; maps and curves generally preserve family ordering along this rail. |
| `0x01135A–0x0119C4` (`R13`) & `0x012E38–0x013A98` (`R15–R17`) | **DTC payload pools, DTC code/status record array (`197 × 12B`), and pointer index** | Parse early to map DTC slots (`sub_71F74` indices) back to sensor/actuator monitors; **never** tag as tunable tables. |
| `0x0119C4–0x012E38` (`R14`) | **Secondary / mirror calibration bank** | Contains Main↔Mirror/Trustful twins (pedal progressivity, `QH0/TVO`, torque/correction surfaces). Do not assume mirror equality without verifying the call path and selector flag. |
| `0x013A98–0x016678` (`R18–R22`) | **FID/ECU metadata, Consult Mode `$22` CID directory, static RAM pointer tables** | Source of Consult Mode `$22` telemetry & ECU ID (`8CMCKRN5`); beware rare reused small byte tables inside metadata (e.g. `0x13C0F` 5-byte phase table). |
| `0x016678–0x017118` (`R23–R24`) | **OBD Mode `$06` descriptor block (`0x20` stride, 43 rows) & bulk init copy sources** | Mining goldmine for RAM result variables and scaling/units; descriptors themselves are diagnostic metadata (`Other`). |
| `0x020000–0x020404` (`R26–R27`) | Alternate `VBR` interrupt/exception vector table | Entry anchors for timer (`ATU31`), ADC/DMA, and CAN interrupts. |
| `0x020404–0x0C2CC8` (`R28–R29`) | **Main application code (`Z01–Z22`)** | Central scheduler (`Z02`), lookup helpers (`Z02`), timers/phase (`Z03`), Mode `$01`/`$06` & DTC readers (`Z05`/`Z22`), MAF/ETC (`Z06`/`Z14`), ignition (`Z08`), fuel/enrichment (`Z09–Z11`), diagnostics/misfire (`Z15–Z16`). |
| `0x0C2CC8–0x100000` (`R30–R31`) | Upper erased `0xFF` tail & ROM trailer | Confirm end-of-code boundary; verify no hidden calibration pointers land here. |

### 1.2 Contextual Nissan Calibration Architecture (Shared Core vs. Platform Divergence)

With an NA Nissan inline-4 (`MR18DE` / `MR20DE` / `M4R`) analyzed alongside broader Nissan context (`CF48D` 350Z A2L/XML, `VQ40` `19BE2A.xdf`, `Uprev`), expect two distinct classes of surfaces:

* **Universal Hitachi SH7058 Core Calibration Surfaces (High Transfer Expectation):**
  * **Airflow & Load:** `mQTBL` 64-point U16 MAF transfer (`ADC -> airflow`), `KCONST` base fuel multiplier, atmospheric/baro/IAT compensation curves, cylinder fresh-air rate (`4×4`), crank/fresh-air load blending.
  * **Base Fuel & Enrichment:** Target AFR / Equivalence Ratio (`16×16`), Base Fuel Compensation (`16×16`), `Ts` injector battery-voltage latency/deadtime, cranking & after-start enrichment, warm-up (`mTMKN` / high-ECT weight), `8×8` transient accel & decel tip-in/tip-out maps, fuel-cut / decel-cut / recovery RPM hysteresis, and vehicle speed limiter (fuel-cut + ETC limit).
  * **Torque, Pedal & ETC (`QH0` / `TVO`):** Redundant APP pedal progression (`2D` curves + Main/Trustful mirrors), `QH0` flow-to-throttle-area conversion (`16×16` + inverse solver), engine torque / operating correction surfaces, target idle RPM vs. coolant temp, dashpot/idle airflow targets.
  * **Ignition & Knock:** High-octane & regular/knock ignition timing surfaces (plus selector-switched variants), MBT flame speed (`4×4`), coolant/IAT timing trims, cranking timing, knock threshold/noise-correction surfaces.
  * **Limiters & Diagnostics:** Primary & alternate RPM limiters (fuel-cut, ignition-cut, ETC throttle-closure secondary rev limiter), VSS cut/resume thresholds, NTC sensor linearization curves (`mTTWN`), closed-loop O2/A/F trim limits, misfire diagnosis maps (`3 × 16×16` maps).

* **Architecture-Specific Divergences (Quarantine Before Importing):**
  * **VTC / Cam Phasing:** `CF48D` / `VQ40` use dual-bank hydraulic intake VTC (`Bank 1` & `Bank 2`, `50°+` phaser angles). An `MR18DE` inline-4 uses an intake-only cam architecture (single cam bank, with servo/electronic control behavior rather than dual-bank hydraulic phasers). **Rule:** Never overwrite single-cam ignition or control surfaces with CF48D dual-bank VTC tables, and do not copy "Bank 1 / Bank 2" labels blindly unless target code proves two distinct calibrated paths (e.g., selector-switched `0x0A342` / `0x0A382` P-gain tables).
  * **Transmission Variants (`MT` / `AT` / `CVT`):** Torque/QH0, rev-hang, idle-load, and speed-limiter tables often keep paired calibration arrays or flag-selected paths (`FFFF1D7D`, `FFFF860B`, `ROM[0x87CB]`) for MT vs. AT/CVT options populated across sibling ROMs.
  * **Stock-Flat Sentinels & Neutral Surfaces:** Nissan factory ROMs reserve unused or disabled corrections with explicit neutral sentinels:
    * `0xFFFE` (`65534`): disabled/maxed alternate RPM limiter (e.g., `0x095DC` / `0x095E4`).
    * `0xFFFF` (`65535`): disabled U16 upper cap/flag.
    * `0x8000` (`32768`): neutral zero-correction in `P_UWORD_SignedOffsetBinary` (`0x0B7D6`, `0x0D856`) or Q15 unity (`1.000`, e.g., `0x10246`).
    * `0x1000` (`4096`): Q12 unity (`1.000`, e.g., `0x0C2D6`, `0x10D7A`).
    * `0x80` (`128`): Q7 unity (`1.000` equiv ratio or multiplier).
    * All-`0x00` tables: keep in `Other` unless target trace proves active switching or conditional consumer impact (like `0x0E46C`/`0x0E47C`).

---

## Stage 2: The Wiki Anchor / Pin Method & Cross-ROM Triangulation

Adopted from the NissanECU `Firmware_re` workflow and expanded with multi-donor triangulation (`CF48D`, `VQ40`, `M4R`/`MR20` A2Ls, `Uprev` definitions):

### 2.1 Bootstrap Function Discovery via Interrupt Call Tables (`atu31imi3a`)
1. Locate the primary timer interrupt (`atu31imi3a`) and its periodic scheduler (`Z02`, e.g., `sub_20DCE` and callback table `0x2187C`).
2. Hitachi SH7058 schedulers execute deterministic **pointer call tables** (small `4`–`14` entry tables, medium `~60` entry tables, and the core `~100+` entry task table).
3. Define each call table as a 32-bit pointer array first so IDA/Ghidra/disassembly tools recover the complete application call tree rather than leaving orphan functions.

### 2.2 Seed with High-Entropy "Hard Anchors"
Do not hunt 1-byte scalars first. Pin unmistakable, high-entropy signatures in `R11–R14`:
* **64-point U16 Monotonic MAF Curve:** Look in `0x0Fxxx–0x10xxx` for a smooth, strictly ascending 64×U16 curve (`0x0FEE0` in EL19A).
* **NTC Thermistor Linearization (`mTTWN`):** Distinct steep-to-flat 16/32-point monotonic NTC curve (`0x0F406`).
* **Signature Scaling Constants:** Look in `R11` for `7350` (`0x1CB6` = `14.70` AFR at `x*0.002`, e.g., `0x09106`), `16384` (`0x4000` Q14 unity), `25600` (`0x6400` = `100.00%`), `32000`/`19200` (`125%` / `75%` fuel trim limits at `0x0917E–0x09184`).
* **Distinctive 2D/3D Geometries:**
  * `16×16` Target AFR `[128..158]` (`0x0AB22` — Q7 equivalence ratio where `128 = 1.000`).
  * Clustered `8×8` accel/decel transient pairs (`0x0AC62/0x0ACA2` and `0x0ACE2/0x0AD22`).
  * `4×4` fresh-air rate (`0x0A272`) & MBT flame speed (`0x0A0E2`) near `0x0Axxx`.
  * `16×16` U16 `QH0` / torque pair in `R12` + Trustful mirror in `R14` (`0x0CD56` ↔ `0x11FC4`).

### 2.3 Cross-ROM Call-Tree & Structural Rail Alignment
Once you hold a few confirmed anchor addresses in both target and donor (`CF48D` or `M4R`/`MR20` A2L):
1. **Call-Tree / Graph Alignment:** Jump to the target caller of an anchor, walk up to its scheduler call-table slot, and inspect the corresponding call-table neighborhood in the donor ROM (similar `BSR`/`JSR` fan-out, branch/switch shape, and byte/word access widths).
2. **Literal-Pool Triangulation:** Match functions sharing identical sequences of small immediate comparisons, lookup helper calls, and axis widths (`16×16`, `8×8`, `4×4`).
3. **Rail-Order Interpolation:** Nissan calibration tables are frequently emitted in preserved relative order along `0x008200–0x012E38`. Once two flanking anchors are pinned on the rail, enumerate every unmapped object between them via `.lst` XREFs.

### 2.4 False-Friend Quarantine Rules
Donor matches generate **candidates**, never proof. Real EL19A counter-examples that caught false transfers:
* **Looks Like Spark Retard, Actually Misfire Diagnosis:** `0x0B012`, `0x0B112`, `0x0B212` sit in the right region with `16×16` U8 geometry and matched CF48D's `0x09CF1/0x09DF1/0x09EF1`—which target timer-capture/rolling-event-history tracing confirmed are **Misfire Diagnosis Maps A/B/Basic**, not spark timing.
* **Looks Like WOT Fuel Comp, Actually P0101 Diagnostic:** `0x0EE96` / `0x0F12E` carried plausible fuel-comp donor names, but target XREFs (`0x7689A`/`0x768AC` inside `sub_76736`, Zone Z15) proved they execute inside the **P0101 MAF plausibility monitor**.
* **Looks Like CF48D MAF Table, Actually Target ETC Conditioning:** High-entropy U16 curve placement (`0x0FEE0`) must be verified through ADC channel & PID `$10` backtracing rather than copying donor offsets (`CF48D 0x0C862`).
* **Arbitration Pair vs. Fuel Cut:** `0x0AB62` / `0x0AB72` must not receive `CF48D` fuel-cut labels (`0x09841/0x09851`) when target callers show different consumer logic.

---

## Stage 3: SH-2 Reader Convention (`r4 = table`, `r5 / r6 = axes`) & Reference Resolution

Nissan's SuperH C compiler follows a rigid, high-signal ABI across Zone `Z02` (`0x022xxx`) lookup helpers. Reading these callsites directly recovers exact table dimensions, element widths, and axis bindings.

### 3.1 The `Z02` Standard Lookup Helper Family

| Helper Pattern (EL19A Examples) | Type / Dimensions | Standard Register Contract (`SH-2 ABI`) | How to Confirm Geometry & Transpose Risk |
|---|---|---|---|
| **3D `uint8` Lookup** (`sub_22B44`, `sub_22C38`) | `M × N` UBYTE map with two axis searches (`sub_233CC`) + 2D interp (`loc_231F8`) | `r4` = ROM map base<br>`r5` = Axis A vector (`Y` by default)<br>`r6` = Axis B vector (`X` by default)<br>`r7` = Query A (in delay slot or pre-call)<br>`@(0,sp)` = Query B on stack | Verify `sizex` and `sizey` in the **helper or pre-helper wrapper** via axis-length immediate (e.g., `mov #15, r4` -> `16` elements) and row-stride shifts (`shll2` = ×4 cols, `shll4` = ×16 cols). **Never assume `r5=Y, r6=X` blindly**: check which axis register scales the row stride inside the helper, because rare maps transpose `r5`/`r6`. |
| **3D `uint16` / Signed-Offset Lookup** (`sub_22CF8`) | `M × N` UWORD map | `r4` = U16 map base (e.g. `0x0B756`)<br>`r5` = Axis A (`0x0FCFC`)<br>`r6` = Axis B (`0x0FD3C`) | Row stride uses `×2` byte multiplier on top of column count (`16 × 2B = 32B`, shift `<<5`). Check post-call arithmetic (`add #-0x8000` / `sub`) to detect signed-offset binary (`0x8000` zero). |
| **1D/2D Fixed-Grid Curve** (`sub_22DF8`, `sub_22E10`, `sub_22E28`, `sub_22E98`) | 8 / 16 / 64 pt fixed-step U8/U16 curve (no ROM axis vector) | `r4` = ROM curve base<br>`r5` (or `r4/r5` depending on wrapper) = pre-scaled query | Derive static virtual axis directly from clamp & shift math in the helper: e.g., `sub_22E10` clamps `>= 0xF0` to `table[15]` (`0, 16, 32, ..., 240`); `sub_22DF8` uses `0..224` step `32` (`8` pts); `sub_22E98` steps `256` (`ADC<<4`) over `64` U16 entries (`0x0FEE0`). |
| **1D/2D Explicit-Axis Curve** (`sub_22EFC`, `sub_22F28`, `sub_22F54`, `sub_22F80`) | `N`-point U8/U16 curve with ROM axis | `r4` = ROM curve base<br>`r5` = ROM axis vector<br>`r6` = Query RAM/register | Confirm point count from axis search limit (`N-1`) and verify query register scaling (e.g., `extu.b`, `shll`, or `min(2*x, 255)` before the call!). |
| **Inverse 2D Table Scanner** (e.g., `sub_6C7F0..0x6C9A0` on `0x0CB56`) | Inverted `16×16` U16 surface (`QH0`/`TVO`) | Base in `r12` (`0x0CB56`), row stride `r13 = row << 5` (`32B`), binary/linear search over row/col against paired `0x0FCBC`/`0x0FCDC` axes | Whenever a `256B` or `512B` table has zero `sub_22xxx` XREFs, inspect direct callers—inverse lookups scan rows manually with `shll5` / `mov.w @(r0, Rm)` instead of calling `Z02` helpers. |

### 3.2 Five-Tier Reference-Resolution Ladder (Never Rely on Literal `grep` Alone)

1. **Direct 32-bit Literal Pool Pointers:** `.data.l` constants `< 0x100000` (ROM) or `0xFFFFxxxx` (RAM). Scan raw binary for `struct.pack('>I', addr)` as well as listing XREFs—this immediately rescues "hidden" active islands like `0x0CB56` (referenced at `0x6C88E` / `0x6C96A`).
2. **16-bit Sign-Extended RAM Loads (`h'8xxx`):** On SH-2, `mov.w @(disp, pc), Rn` sign-extends `0x8000–0xFFFF` into **`0xFFFF8000–0xFFFFFFFF`** (core ECU workspace RAM). Any `0x8xxx` literal in `.lst` used as a pointer is a RAM base, not ROM.
3. **Function-Local `GBR` Base Tracking:** Nissan code heavily addresses RAM and scalars via `ldc Rn, gbr` + `mov.{b,w,l} @(disp, gbr), r0`. Track active `GBR` per function (e.g. `0xFFFF1054`, `0xFFFF180C`, `0xFFFF1D99`, `0xFFFF2150`, `0xFFFF9860`, or ROM bases `0x821E`, `0x93DA`). Remember SH-2 displacement scaling: `disp * 1` for `.b`, `disp * 2` for `.w`, `disp * 4` for `.l` (so a `mov.w` encoded disp `0x0C` renders in IDA as `h'18` and adds `+0x18` bytes, **not** `0x30`).
4. **Indexed `Base + Reg` (`@(r0, Rn)`) & Periodic Snapshot Mirrors:**
   * A diagnostic routine reading `FFFF9860 + off` (`FFFF9866`, `FFFF9890`) may be reading a **periodic snapshot block** copied every tick by `sub_20DCE -> sub_2245C` from `FFFF9916` (`0xB7` bytes), or `FFFF8534 -> FFFF84D4` (`0x60` bytes). Trace backward to the **source** writer, not the snapshot copy.
   * Check startup bulk-copy tables (`R24`, e.g., `dword_16CD0`) and init flag copies (`ROM[0x87CB].bit7 -> FFFF1D7D.bit7`) that select between parallel calibration banks (`0x09C2E` vs `0x09DAE`).
5. **SH-2 ISA Pitfall Checklist:**
   * **Branch Delay Slots:** The instruction *after* `jsr`, `bsr`, `bra`, `rts` always executes before the jump completes—critical arguments (`r7`, loop length `r0`, or final `shar`/`shll`) regularly live in the delay slot.
   * **`TST` Bit Polarity:** `tst #imm, r0` sets **`T = 1` when `(r0 & imm) == 0`**. Thus `bt` branches when the bit is **CLEAR**, and `bf` branches when the bit is **SET**. Misreading this inverts fuel-cut and mode gates (proven in `sub_480A4` erratum).
   * **Immediate Sign Extension:** `mov #imm, Rn` sign-extends `0x80..0xFF` to `0xFFFFFF80..0xFFFFFFFF`; verify `extu.b` before unsigned table indexing.

---

## Stage 4: Final-Mile Insights — Proving Scalings, Closing Gaps & Isolating Remaining Surfaces

When the "easy" 80% of tables are mapped via donor alignment and `sub_22xxx` XREFs, closing the final 20% to a tuner-ready XML requires **five specific analytical pivots**:

### 4.1 OBD-II Mode `$01` PID Arithmetic Anchoring (Physical Unit Proof)
Do not guess engineering scales (`RPM/LSB`, `km/h/LSB`, `g/s`, `V`, `%`) from donor XMLs when the ECU itself formats them to SAE-standard OBD-II units in Zone `Z22` (`0x32xxx` / `0xB5xxx`):
1. Find the Mode `$01` PID dispatch table in `Z05`/`Z22` (`PID 0x05` ECT, `0x0C` RPM, `0x0D` VSS, `0x0F` IAT, `0x10` MAF, `0x42` Module Voltage, `0x06–0x09` Fuel Trims).
2. Read the exact multiply/shift math from RAM variable -> SAE output byte(s):
   * **RPM (`PID 0x0C` at `0x32258`):** `U16[FFFF85C4+0x16] * 50` -> SAE `0.25 RPM/bit` => proves internal U16 RPM resolution = **`12.5 RPM/LSB`** (locking `0x095D6/0x095DE` rev limiters and `0x0EDF0` Idle Target RPM `x*12.5`), while companion U8 byte `FFFF85A4` = **`50 RPM/LSB`** (locking `0x868D=40 -> 2000 RPM`, `0x868E=30 -> 1500 RPM` and 50-RPM axes).
   * **VSS (`PID 0x0D` at `0x32290`):** `U8[FFFF8534+0x5D] << 1` -> SAE `1 km/h/bit` => proves `U8` VSS = **`2 km/h/LSB`**. Searching consumers of the companion `U8[FFFF8531]` exposed the hidden **Primary Vehicle Speed Limiter Fuel-Cut / Resume** pair in `0x47FA8..0x48018` right before `sub_480A4` (`0x08F9F = 103 -> 206 km/h` cut, `0x08FB0 = 101 -> 202 km/h` resume, delay `0x08E7A`).
   * **MAF (`PID 0x10` at `0x32304`):** `U16[FFFF84A8] * U8[0x08438](92) / 25600` -> SAE `0.01 g/s/bit` => chained back through `0x370F0` low-pass filter (`0x096A0=0`) to `sub_22E98(0x0FEE0, ADC<<4)` proves **`0x0FEE0` = `x * 0.00359375 g/s` (`0..223.51 g/s`)** across **`0..4.922 V` (`0.078125 V/step`)**.
   * **Battery Voltage (`PID 0x42`) -> Injector Latency (`0x5008E..0x500CC`):** `PID 0x42` proves `U8[FFFF852A]` = **`0.08 V/LSB`**. In `sub_50088`, `D = max(0, 0x4B + ASR7((0xAF - U8[FFFF852A]) * 0x5C))` uses `0xAF = 175`, and `175 * 0.08 = 14.00 V`! Notice two critical catches from reading the disassembly carefully:
     1. `0x08E64` (`0x4B = 75`) and `0x08578` (`0x5C = 92`) are true **`uint8`** scalars, not mis-typed `uint16` words.
     2. Counting all instructions including the `RTS` delay slot at `0x2240A` revealed **`7` `shar` shifts (`ASR7` = `/ 128`)**, correcting an earlier 6-shift (`ASR6`) assumption.
   * **Percent Normalization (`PID 0x09` & Mode `$06` MID `81` TID `80`):** Proves `0x6400 = 25600 = 100.00%` (`x/256 %`), locking `±25%` trim clamps (`0x0917E–0x09184`: `32000 = 125%`, `19200 = 75%`).

### 4.2 Fixed-Point (`Q`-Point) & Signed-Offset-Binary Detection
Examine instructions immediately before/after a table lookup to assign mathematically exact `<scaling>` expressions:
* **Equivalence Ratio vs. Lambda/AFR:** `loc_4F5B2` shifts `shll7` -> Q14 before fuel math, proving `0x0AB22` Target AFR (`128..158`) is **`x/128`** equivalence ratio (`128 = 1.000` stoich). Meanwhile, scalars around `7350` (`0x09106`) and curves `[5000..30000]` (`0x102FC`, `sub_58F28` / `sub_3A07A`) prove **`x*0.002` (`x/500`)** direct AFR (`7350 * 0.002 = 14.70`).
* **`Q12`, `Q14`, `Q15`, `Q16` Multipliers:**
  * Unity `4096` (`0x1000`) + `>>12` = **Q12 (`x/4096`)** (`0x0C2D6`, `0x10D7A`).
  * Unity `16384` (`0x4000`) + `shlr8 + 3×shlr2` (`>>14`) = **Q14 (`x/16384`)** (`sub_543CC` two-piece linear fuel-shaping scalars `0x093DA–0x093E1`, `+0x4000` in `0x4DFDC` for `0x0950A`).
  * Unity `32768` (`0x8000`) + `>>15` = **Q15 (`x/32768`)** (`0x10246`, `0x12A8E`).
  * `shlr16` after `mulu.w` = **Q16 (`x/65536`)** (`0x10D6A`).
* **`P_UWORD_SignedOffsetBinary` (`x - 32768`):** Whenever U16 data centers on `0x8000` (`32768`) and the target reader subtracts `0x8000` (or shifts into `S16`), store as `uint16` with signed-offset scaling `(x-32768)*scale` (`0x0B756`, `0x0D856`, `0x0CD56`, `0x0C756`, `0x0C956`, `0x10954`).

### 4.3 Leveraging DTCs & Mode `$06` as a Two-Way Filter
1. **Isolate & Quarantine Non-Tunables:** Parse `R16–R17` (DTC table) and `R23` (`0x16750` Mode `$06` descriptors, 43 rows × `0x20` stride) so diagnostic descriptors, P0xxx thresholds, and status flags are cleanly separated from `Main` engine calibrations.
2. **Trace Upstream from Sensors/Actuators (`ADC0` & `ATUII`):**
   * `ADC0` (`sub_2AA64` selectors `0..0x0B` -> `ADDR0..ADDRB = FFFFF800..`) pins hardware sensor channels (e.g., `ch0 -> Vbat`, `ch4 -> MAF`, `ch5 -> MAP/BARO candidate`) without relying on DTC guesses.
   * `ATUII` compare registers (`DCNT8A–D` for fuel pulse duration via `sub_28794`, `GR5A/B` & `GR11A/B` for ignition scheduling via `sub_27720`) provide definitive **sink verification**: a fuel or ignition candidate is only operationally proven once its dataflow reaches `sub_5425C -> sub_4A784 -> DCNT8x` or `sub_472DC -> sub_27720`.
3. **Catch Dual-Consumer Diagnostic Monitors:** Even when a DTC shares an axis/helper with normal control (e.g. `sub_76736` P0101 monitor vs. `Z06` MAF path), follow the monitor output (`sub_71F74` DTC slot write vs. actuator sink) to keep diagnostic curves (`0x0EE96`, `0x0F12E`) quarantined from normal fuel maps.

### 4.4 Residual-Island Sweeps & Selector-Gate Resolution
Once major tables are mapped, run a **coverage gap sweep** across `R11–R14`:
1. List every contiguous non-zero, non-`0xFF` byte block `>= 16 B` (2D/3D) or `>= 1 B` (scalars) not yet covered by any XML root or address-backed axis.
2. Run raw 32-bit big-endian pointer search (`>I`) across the full binary + `.lst` GBR/indexed XREF check:
   * Unreferenced blocks adjacent to an active `16×16` map (e.g., `0x0BD56`, `0x0CF56`, `0x11DC4`) may be unused ROM reserves or twin variants—never guess them into `Main`.
   * Referenced blocks without `sub_22xxx` calls (e.g., `0x0CB56` at `0x6C88E/0x6C96A`) immediately reveal inverse/custom readers.
3. Audit `Other` items with strong M-name / A2L leads directly in `.lst`: promote surfaces with proven active callers and valid query/sink semantics (e.g., `0x10EAA/0x10ECA/0x12B5E` pedal ratio, `0x0D856` gated torque correction, `0x0C2D6/0x10D7A` Q12 baro comp, `0x10954` max torque, provisional `0x0ED44` & `0x0E46C/0x0E47C`), and leave unconsumed/unresolved candidates in `Other`.

### 4.5 Honest Provenance Boundaries (When to Freeze Instead of Guessing)
Never fabricate physical units or labels to make an XML "look prettier." If a target-side proof hits an unresolved branch:
* Keep the table **valid and editable** in raw or verified partial units, and document the open edge explicitly (e.g., EL19A ignition maps `0x09B2E`, `0x09C2E`, `0x09DAE` kept raw pending exact bit-7 knock-flag and MBT baseline resolution; provisional `[P]` markers on donor-guided labels whose target sink isn't fully closed).

---

## Stage 5: XML/XDF Curation, Export & Automated Integrity Gates

A complete XML is useless—or dangerous to flash—if its XML/XDF definitions contain overlapping spans, transposed axes, or expression crashes. Enforce these checks before declaring a release tuner-ready:

1. **Structural `Main` vs. `Other` Disposition:**
   * **`Main`:** Proven active operational maps/curves/scalars with verified geometry, storage width, and target-side consumer/role (tuning surfaces: Fuel, Airflow/MAF, Ignition, Torque/ETC/QH0, VTC, Limiters, Idle/Cooling).
   * **`Other`:** Unreferenced reserves, stock-flat `0xFFFE`/`0xFFFF`/`0x0000` constants without proven active toggle, raw diagnostic/DTC/Mode `$06` bounds, and provisional donor leads with unresolved target sinks.
2. **RomRaider `3D` Axis Orientation Trap (`sizex` vs. `sizey`):**
   * In RomRaider XML, the **`X Axis`** child must match root `sizex` (columns), and **`Y Axis`** must match root `sizey` (rows). When `r5` and `r6` are swapped or mis-labeled on a non-square map (e.g., `0x0A382`), `axis_length_mismatch` occurs—always match `len(X Axis) == sizex` and `len(Y Axis) == sizey`.
   * In TunerPro XDF `1.60` export: 2D curves map their RomRaider `Y Axis` to the XDF `x` axis with a 1-row `z` embed; 3D maps set `mmedrowcount = sizey` and `mmedcolcount = sizex`.
3. **TunerPro XDF Expression Divide-by-Zero Guard:**
   * Exporters that evaluate `min`/`max` bounds across the storage type's full raw range (`0..255` or `0..65535`) will crash on `0` with reciprocal formulas like `1881.6/x` (`AFR` from equivalence ratio). Either express equivalence-ratio maps cleanly as **`x/128`** (safe at `x=0`, stoich = `1.000`, `14.7 / (x/128)` documented in description) or guard zero denominators explicitly in expression evaluators.
4. **Mandatory Release Validation Gates (Zero-Tolerance):**
   * **Schema & Completeness:** `validate_romraider_xml(..., require_complete_axes=True)` passes with **`0` errors and `0` warnings**.
   * **Zero Duplicate Roots:** Every root `storageaddress` is unique.
   * **Zero Byte-Span Overlaps:** No two root definitions share overlapping ROM byte spans `[addr, addr + width * sizex * sizey)`.
   * **100% ROM Bounds Coverage:** Every root table and every address-backed axis stays strictly within `[0, len(rom_bytes))`.
   * **Deterministic XDF Parity:** Automated unit tests confirm 1:1 root address, geometry, endianness (`big` / `lsbfirst=0`), signedness (`mmedtypeflags="0x1"` only for `int8`/`int16`), category count, and manifest checksum parity.

---

## Stage-by-Stage Execution Checklist (Quick Reference)

| Stage | Primary Question | Tool / Signal to Check | Pass Gate to Advance |
|---|---|---|---|
| **1. Cartography** | Where are calibration banks, mirrors, DTCs, Mode `$06`, and schedulers? | `atu31imi3a` call tables, `0xFF` gaps, `R11–R29` boundaries | Whole 1 MiB partitioned; non-cal diagnostic tables isolated. |
| **2. Wiki Anchors** | Which donor tables align by shape, constants, and rail order? | `CF48D`/`M4R`/`VQ40`, `0x0FEE0`, `7350`, `0x0AB22`, `0x0F406` | Anchor map pinned; false friends (`0x0B012`, `0x0EE96`, VTC) quarantined. |
| **3. SH-2 Readers** | What are the exact dimensions, element widths, and axes? | `sub_22xxx` (`r4/r5/r6`), `GBR`, `mov.w` `0x8xxx`, inverse scanners, `TST` polarity | Width (`U8/S8/U16/S16`), `sizex/sizey`, and axis ROM addresses proven. |
| **4. Units & Gaps** | What are the physical units, and what active islands are still missing? | OBD Mode `$01` PIDs (`0x32xxx`), `Q`-shifts, `0x8000` offset, `ADC0`/`ATUII` sinks, `>I` residual sweep | Scaling proven mathematically from target code; hidden limiters/curves recovered. |
| **5. XML / XDF Gate** | Is the definition clean, non-overlapping, and safe for tuning software? | `validate_romraider_xml`, overlap check, XDF converter + bounds check, unit tests | `0` errors, `0` warnings, `0` overlaps, `bounds_ok=True`, tests green. |

# EL19A / WO90228 — Hard Rev Limiter, Ignition PID-0E/ATU Output, Fueling Core & ECT/IAT/Load End-to-End Target Proofs (V14)

- **Target ROM:** `VERSA f501.bin` (`EL19A` / `MR18DE` / `SH705822N`, FID `8CMCKRN5`, 1,048,576 bytes, big-endian)
- **Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- **Work Order:** `WO90228` (Checkpoint V14; `IN_PROGRESS` — closes terminal Hard Rev Limiter -> ATUII `DCNT8x` actuator skip, resolves Ignition PID-0E/`sub_27720` errata on `0x08435`/`0x08E5B`/`0x08A9B`, resolves AN27 ECT & PID-0F IAT & PID-04 Load denominator `0x1033C`, and documents `0x4ACF4 -> sub_5425C -> sub_4A784 / sub_543CC -> FFFF1276 -> sub_4A876 -> sub_28794`)
- **Date:** 2026-12-07

## 1. Hard Rev Limiter -> Hardware Injector Cut (`DCNT8A..D`) End-to-End Target Proof

Direct SH-2 disassembly on `VERSA f501.bin` closes the complete chain from calibration RPM breakpoints (`0x095D6` / `0x095DE`) to ATUII hardware injector firing suppression (`0xFFFFF640`), reconciling V8 (`U8[FFFF1C70]`) and V9 (`r11` channel mask in `sub_28794`):

1. **`sub_48024` (`0x48024..0x4809C`, `gbr = 0xFFFF1D7C`):**
   - Loads `r6 = 0x000095D6` (`0x4802C`) and tests `U8[0xFFFF1D7C].bit5` (`0x48030..0x48032`):
     - Normal path (`bit5 == 0`, `0x4803E..0x48042`): `r5 = U16[0x095D6]` (`0x020C = 524` -> **6,550.0 RPM** entry) and `r6 = U16[0x095DE]` (`0x01F4 = 500` -> **6,250.0 RPM** recovery).
     - Alternate path (`bit5 == 1`, `0x48036..0x4803C`): `r5 = U16[0x095DC]` (`0xFFFE`) and `r6 = U16[0x095E4]` (`0xFFFE`).
   - Compares engine speed `U16[0xFFFF85B2]` (`@(0x16, 0xFFFF859C)`, the `sub_20DCE` snapshot copy of CAN PID `0x0C` `U16[0xFFFF85DA]`, proven **`12.5 RPM/LSB`**) at `0x4804E..0x48060`. Note unused neighbor words inside the 16-byte struct `0x095D6..0x095E5` (`0x095D8`/`0x095DA`/`0x095E0`/`0x095E2 = 0x0170` = `4,600 RPM`) are not branched by `sub_48024`.
   - Uses delay counter `U8[0x08E1E]` (`0x00`) at `0x48068..0x48070` (`U8[0xFFFF1EB3]`), latches `U8[0xFFFF1DFD].bit6` (`0x48088`), and returns `1` (`0x48090..0x48098`).
2. **`sub_47B54` -> `sub_48876` -> `U8[0xFFFF1C70]`:**
   - `sub_47B54` (`0x47B8A`) ORs `sub_48024()` into `r14` and passes `r14` to `sub_48876` (`0x48876`), which returns **`0x0F`** (all 4 cylinders cut) when `r14 != 0`.
   - `sub_47B54` (`0x47C2C..0x47C5C`) ORs cut-request nibble sources (`sub_48876`, `sub_491BC`, `sub_497D8 = (sub_497BC + sub_496FA) & 0x0F`, etc.) and writes **`U8[0xFFFF1C70]`** (where bit `1` = cut cylinder `ch`).
3. **`sub_4A912` (`0x4A912..0x4A9C6`, `gbr = 0xFFFF1000`) -> `U8[0xFFFF100E]` Inversion:**
   - For each cylinder `ch = 0..3`, tests `(1 << ch) & U8[0xFFFF1C70]` (`0x4A924..0x4A932`), `U16[0xFFFF119C + 2*ch] < (U8[0x088CE] << 7)`, and `(1 << ch) & U8[0xFFFF13D5]` (`0x4A94E`).
   - If any cut condition is active, `0x4A9BA` **clears** bit `ch` in **`U8[0xFFFF100E]`**; otherwise bit `ch` is set in **`U8[0xFFFF100E]`** (`1` = fire, `0` = skip).
4. **`sub_4A876` -> `sub_28794` -> `ATUII_DCNT8A..D` (`0xFFFFF640`) Hardware Skip:**
   - `sub_4A876` (`0x4A876..0x4A8FE`) loads `r4 = U8[0xFFFF100E]` and calls `sub_28794(r4=U8[0xFFFF100E], r5=0xFFFF1276)` at `0x4A8B2`.
   - `sub_28794` tests `(1 << ch) & r11` at `0x287CA` (`tst r2, r11; bt 0x28884`) and skips programming the corresponding hardware `ATUII_DCNT8A..D` injector timer channel at `0xFFFFF640`.

## 2. Ignition Timing Advance / Output Path & V13 Erratum Fix (`0x08435`, `0x08E5B`, `0x08A9B`)

V13 inherited three consensus scalars placed under `Electronic Throttle Control//Main` (`0x08435`, `0x08E5B`, `0x08A9B`). Direct target disassembly of `sub_470CC` and `sub_27720` disproves ETC attribution and places them directly in the ignition timing / ATU coil output path alongside `0x0841D` and `0x086F1`:

- **`sub_470CC` (`0x470CC..0x471C0`, `gbr = 0xFFFF85C4`):** Computes **`U8[0xFFFF85CB]`** (read directly by CAN OBD PID `0x0E` at `0xB90FA` and K-line PID `0x0E` at `0x322BA` as Ignition Timing Advance `A/2 - 64` deg via `U8[0x0841D] - U8[0xFFFF85CB]`):
  - Branch A (`0x470F4..0x47100`): `U8[0x0841D]` (`0x70 = 112`) `- U8[0xFFFF1992]`.
  - Branch B (`0x47104..0x4712E`): `clamp(0..255, U8[0x0841D] - U8[0xFFFF1992] + U8[0x08E5B] (0x0A = 10))`.
  - Branch C (`0x47130..0x47164`, when `sub_803EC() == 0` / `FFFF1E64.bit0 == 1`): `min(U8[0x086F1] (0x58 = 88), max(0, U8[0x0841D] - U8[0xFFFF1992] - U8[0x08435] (0x16 = 22)))`. (`0x4AB06` is a second reader subtracting `U8[0x08435]` under `FFFF1E64.bit0 == 1` before clamping `4..176`.)
  - Writes `U8[0xFFFF85CB]` and passes the resulting timing byte to **`sub_27720(r4)`**.
- **`sub_27720` (`0x27720..0x27880`):** Calls `sub_25D36` (`0x27744`), tests **`U8[0x08A9B]` (`0xB4 = 180`)** at `0x27754` (and `0x27B24`, `0x28420`) to wrap/store `U8[0xFFFF126C]` and `U16[0xFFFF126A] = 1`, and writes the hardware coil timer at **`0xFFFFF5C0`** (`0x27856..0x27868`).

## 3. Temperature Sensors (`AN27` ECT / `0x0F406`) & OBD PID `0x04` Load Curve (`0x1033C`)

Direct tracing across `sub_28B0C` (`0x28B0C..0x28B80`), `0x75BF8..0x75CB2`, `0x38D5E..0x38D8A`, `sub_20DCE` (`0x21248`), and CAN/K-line OBD PID handlers resolves `AN27` vs PID `0x05`, IAT PID `0x0F`, `0x0F406`, and `0x1033C`:

- **Coolant Temperature (`AN27` -> `0x0F406` -> OBD PID `0x05`):**
  1. `0x28B20`: Calls `sub_253C0(ch=0x1B = 27, 0)` (**ADC2 `AN27`**), writes 10-bit count to `U16[0xFFFF17B4]` and `>>2` (`U8`) to **`U8[0xFFFF8588]`** (`@(0x54, 0xFFFF8534)`), then looks up `sub_22E28(0x0000F406, U8[0xFFFF8588])` into **`U8[0xFFFF8589]`** (`@(0x55, 0xFFFF8534)` -> snapshot **`U8[0xFFFF8529]`** via `0x20EF0`) and `U8[0xFFFF84C1]`.
  2. `0x75C8E..0x75CB2`: Reads `U8[0xFFFF8588]`, calls `sub_22E28(0x0000F406, ...)`, **subtracts `10`** (`(°C + 50) - 10 = °C + 40`), and writes **`U8[0xFFFF349E]`** (`0xFFFF3454 + 0x4A`).
  3. `0x21248..0x2124E` (`sub_20DCE`): Copies 92 (`0x5C`) bytes from `0xFFFF3454` to `0xFFFF33F8`, mapping `0xFFFF349E` (`+0x4A`) directly to **`U8[0xFFFF3442]`** (`0xFFFF33F8 + 0x4A = 0xFFFF33DC + 0x66`).
  4. `0xB8EEC..0xB8F0E` (CAN OBD PID `0x05`, ECT `A - 40` °C): Reads `mov.b @(0x66, gbr)` with `gbr = 0xFFFF33DC` (`0xB8BBC`) = **`U8[0xFFFF3442]`**. Thus `AN27` is proven as the target ECT sensor and `0x0F406` outputs `°C + 50` (`x - 50`).
- **Intake Air Temperature (`U16[0xFFFF17B0]` -> `0x0F406` -> OBD PID `0x0F`):**
  - `0x38D5E..0x38D8A`: Reads `U16[0xFFFF17B0]` (`@(0x18, 0xFFFF1798)`) `>> 2`, calls `sub_22E28(0x0000F406, ...)`, **subtracts `10`**, and writes **`U8[0xFFFF99A4]`** (`0xFFFF9916 + 0x8E`). Both CAN PID `0x0F` (`0xB9154..0xB917A`) and K-line PID `0x0F` (`0x322EC..0x322FC`) return `U8[0xFFFF99A4]` directly as IAT (`A - 40` °C).
- **Calculated Engine Load (`0x1033C` -> `U8[0xFFFF3478]` -> OBD PID `0x04`):**
  - `0x75BF8..0x75C8C`: Queries **`0x1033C`** (`16x1` `uint16`) via `sub_22E7C` on `U8[0xFFFF85A9] << 8` (engine-speed proxy `~25 RPM/LSB` shifted `<<8`), divides `U16[0xFFFF8494] << 8` (`sub_21BE4` where `U16[0xFFFF8494]` is the `sub_20E1E` synchronized copy of `U16[0xFFFF8496]`), and writes **`U8[0xFFFF3478]`** (`0xFFFF3454 + 0x24`).
  - `0x21248` copies `0xFFFF3478` to **`U8[0xFFFF341C]`** (`0xFFFF33DC + 0x40`), which CAN PID `0x04` (`0xB8ECA..0xB8EEA`) outputs directly as Calculated Engine Load (`A * 100 / 255`%).

## 4. Fueling Pulsewidth Core & Shaping Vector (`0x4ACF4 -> sub_5425C -> sub_4A784 / sub_543CC -> FFFF1276`)

- `0x4ACF4..0x4AD3A` iterates `ch = 0..3`: calls `sub_5425C(ch, mask)` (computing `(ASR7(U16[0xFFFF1C9A] * U8[0xFFFF1471]) * U16[0xFFFF8494 or 0xFFFF1024]) >> 15` into `U16[0xFFFF1D66 + 2*ch]`), then `sub_4A912` (`U8[0xFFFF100E]`), `sub_4A9C8` (`U8[0xFFFF1247]`), `sub_4A3C4`, `sub_4A784`, and `sub_4B498`, followed by `sub_4A876` -> `sub_28794`.
- `sub_4A784` (`0x4A784..0x4A874`) computes per-cylinder pulsewidth into `U16[0xFFFF126E + 2*ch]`, passes it through **`sub_543CC`** (`0x543CC..0x54450`, `gbr = 0x000093DA`), and writes **`U16[0xFFFF1276 + 2*ch]`** (which `sub_28794` programs into hardware `ATUII_DCNT8x`).
- **`0x093DA..0x093E1` (`[0x3614, 0x2B8E, 0x0F7A, 0x1D46]`):** Four contiguous `uint16` coefficients in `sub_543CC` evaluating two piecewise-linear `(w_m * x + 100 * w_b) >> 14` shaping branches around the `sub_4A784 -> U16[0xFFFF1276+2*ch]` injector pulsewidth path.

## 5. V9 Erratum Cleanup (`0x08B98`)

Per `WO90228` Checkpoint V9, `0x08B98/0x08B99` (`0x29/0x2C`) is a raw threshold pair added to `U8[0xFFFF84F0]` in `0x34BD4` without proven injector-cut units or causal control over `U8[0xFFFF1C70]`. V14 withdraws V13's `"Injector-Cut Routine Control Scalar [SH7058-TARGET]"` title and `Fuel Delivery//Fuel Cut//Control Thresholds` category, reclassifying `0x08B98` under `Unassigned//Scalars` with an explicit raw threshold description.

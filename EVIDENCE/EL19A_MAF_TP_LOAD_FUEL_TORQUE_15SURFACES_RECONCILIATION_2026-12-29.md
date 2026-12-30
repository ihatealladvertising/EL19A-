# EL19A — MAF / TP / Load / Fuel / Torque Pipeline & 15 Top-Priority Tuning Surfaces Reconciliation (2026-12-29)

**Disposition:** `RECORD_ONLY`. Direct SH-2 disassembly, literal-pool pointer census, and stock-vs-MOD comparison on `VERSA f501.bin` (1 MiB, FID `8CMCKRN5`, SH7058/SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) and `f501_MOD.bin`. No ROM, XML, XDF, or calibration payloads were modified.

**Primary disassembly basis:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (`EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`).

---

## 1. Closed Target-Side Pipeline Joins (Superseding Open Edges)

### 1.1 `loc_379B0` (`0x217F0`) → `0x0A552` → `U8[FFFF18DC]` & `0x0A272` → `U8[FFFF8567]`
Resolves the previously open producer and identity of `U8[FFFF18DC]` noted in `EL19A_FFFF84AC_094EE_OPERATING_MODEL_TRACE_2026-12-29.md`:

- **Callback & GBR:** `loc_379B0` is entry `0x217F0` in `off_21760`, using `gbr = FFFF1850`, `r9 = FFFF8534`, `r10 = FFFF8534`.
- **`U16[FFFF18D8]` complement (`0x37C58–0x37C6E`):** Reads `U16[FFFF8568]` (`@(0x34, r10)`), computes `max(0, 0x8000 - U16[FFFF8568])`, and writes `U16[FFFF18D8]` (`@(0x88, gbr)`).
- **Option-gated `0x0A552` lookup (`0x37C6A–0x37CDA`):**
  - Reads `ROM[0x08CD6]`. On stock `VERSA f501.bin`, `ROM[0x08CD6] = 0xE0` (bit 5 set).
  - `0x37C72–0x37C74`: `tst #0x20, r0; bf loc_37CC4` **unconditionally branches to `loc_37CC4`**.
  - `0x37CC4–0x37CD2`: calls `sub_22C78(0x0A552, Y=0x0E291[U16[FFFF85DA]], X=0x0E339[U8[FFFF857A]])`.
  - `0x37CDA`: stores the interpolated `0x0A552` UBYTE directly to **`U8[FFFF18DC]`** (`@(0x8C, FFFF1850)`).
- **Adjacent `0x0A272` lookup (`0x37CDC–0x37CF2`):** Reads `U8[FFFF84A4]` and `U16[FFFF854A]` (`@(0x16, r9)`), calls `sub_22BC0(0x0A272, Y=0x0E006, X=0x0E002)`, and stores **`U8[FFFF8567]`** (`@(0x33, FFFF8534)`).

### 1.2 Live MAF (`0x0FEE0`) → `KCONST` (`0x094EE`) → `Fuel Comp` (`0x0A552`) → `TP` (`FFFF84AC` / `FFFF8496`) → `Load` (`FFFF84A4` via `0x097F4`)
Confirms that the `off_21744` periodic callbacks (`0x2174C = sub_369D0` and `0x21750 = sub_37424`) form a continuous running calculation from ADC4 (`0x0FEE0`) into `U16[FFFF8496]` (`TP`) and `U8[FFFF84A4]` (`Load`):

1. **Conditioning (`sub_369D0`):**
   - `sub_36D80` reads `U16[FFFF848E]` (snapshot of `FFFF8484` ← `sub_2AA64(ch=4)` ADC0 `ADDR4 >> 6`), subtracts `U32[FFFF2EDC] * U16[0x9880]`, and writes `U16[FFFF184C]`.
   - `0x369E6–0x369F2`: shifts `U16[FFFF184C] << 4`, queries `0x0FEE0` (`64×1` UWORD) via `sub_22E98` → `U16[FFFF84A6]` (`@(2, FFFF84A4)`) → clamped `U16[FFFF1840]` (`sub_36A08`) → filtered (`ROM[0x87C6] = 26`) `U16[FFFF1810]` (`sub_36A26`) → `sub_36E02` (`U32[FFFF1814]`) → `sub_37074` (`U32[FFFF183C]`).
   - *Bootloader RAM separation:* References at `0x4BAE` (`FFFF1820`) and `0x4C6E` (`FFFF1810`) reside inside flash/bootloader code (`0x00004xxx`), not engine runtime.
2. **Base TP & `0x0A552` Multiplication (`sub_37424`, `gbr = FFFF180C`, `r8 = FFFF8494`):**
   - Main running path (`U8[FFFF9984] != 0` at `0x37456`, otherwise `0x10FEA(ECT)` fallback): computes `TP_raw = U32[FFFF183C] * U16[0x094EE](27891) * U8[0x8B83](130) / (RPM * U8[0x8A0A](2)) * (0x23CB / 65536)` via `sub_21BE4`.
   - `0x375AA–0x375CC`: multiplies by **`U8[FFFF18DC]` (`0x0A552`) / 128** (`>> 7`) and writes **`U16[FFFF84AC]`** (`@(0x18, FFFF8494)`).
3. **Final TP Blending, Transient Delta & `FFFF8496` Publication (`0x375CE–0x3792A`):**
   - `0x375CE–0x37692`: blends `U16[FFFF84AC] * U16[FFFF8568]` with `U16[FFFF18D8] * U16[FFFF181E]` (`>> 15`) → `U16[FFFF180E]` (`@(2, gbr)`).
   - `0x37760–0x3783E`: computes transient delta `S16[FFFF1822]` (`@(0x16, r8)`) from `U16[FFFF180E] - U16[FFFF181E]` scaled by `ROM[0x8711] = 0xA0`, blends `FFFF180E`/`FFFF181C` into `U16[FFFF180C]`, adds `S16[FFFF1822]`, clamps against `0xF2DA(U8[FFFF85A9]) << 8`, and writes **`U16[FFFF8496]`** (`@(2, FFFF8494)` at `0x378D0`), with lag filter output to `U16[FFFFB2DE]`.
4. **Engine Load (`0x3796C–0x3798E`):**
   - Computes `min(255, (r5 << 7) / U16[0x097F4])` (`30914`), storing **`U8[FFFF84A4]`**. Thus `U8[FFFF84A4] = 128` when `TP = U16[0x097F4]`.

### 1.3 `0x094EE` Second Reference (`0x56C9A–0x56D0C`) — Immediate Constant `0x9A1F`
- `0x56C9A`: loads `U16[0x094EE]` (`27891`) into `r6` and loads immediate **`0x00009A1F`** (`39455`) via `mov.l off_56E1C, r2` (**never dereferencing `@r2`**; `ROM[0x09A1E..0x09A1F] = 0x0000`).
- `0x56CA8–0x56CC8`: `r5 = (27891 * 0x9A1F) >> 15 = 33583`.
- `0x56CD6–0x56D0C`: computes `((U16[FFFF8494] * U16[FFFF85B2]) >> 10) * U8[0x8A0A](2) * 0x186A(6250) / r5` via `sub_21BE4` → **`U16[FFFF1D42]`** (`FFFF1D12+0x30`), which feeds `sub_22F54` on `0x10A54` and `0x10A64`.

### 1.4 `0x09700` First Reference (`0x293AA`) Joined to `sub_6B484` (`0x09746` / `0x0CD56`)
- In `sub_28C36` (`0x293AA`), `U16[0x09700]` (`8192 = 0x2000`) initializes **`U16[FFFF145A]`** (`FFFF1054+0x406`).
- `sub_6B484` reads and updates `U16[FFFF145A]` (`0x6B5FC`, `0x6B612`, `0x6B654`, `0x6B66C`) directly alongside `0x09746` (`0x6B630`) and `0x0CD56` (`0x6B6E0`).
- `sub_6D4BC` (`0x6D934`) independently compares `(0x10BA4[U8[FFFF84B6]] * U16[FFFF8510]) >> 5 / 25` against `U16[0x09700]` (`8192`) as an engagement threshold (distinct from the `0x09760` lower floor `1280`).

### 1.5 `0x09796` Complete 4-Reference Census (`U16 = 172 = 0x00AC`)
All four aligned 32-bit pointer sites in `VERSA f501.bin` (`0x479F8`, `0x4D48C`, `0x4FB94`, `0x5FFB8`):
1. `0x47840` (`sub_4765C`): lower floor `max(r, 172)` on `FFFF1540`/`FFFF1542` (`FFFF1054+0x4EC/+0x4EE`), where `FFFF1540` feeds `sub_478D4` → `U16[FFFF1598]` → **`0x0F050`** (`sub_47988`).
2. `0x4D3CA` (`sub_4D33C`): `(U16[0x09796] * 100) >> 14` offset applied to `U16[FFFF1D04]` → `FFFF1BB0[4]` → `sub_28794`.
3. `0x4FA5A`: `(U16[0x09796] * 100)` signed/shifted scaling in adjacent fuel/timer helper (`sub_4F9xx` → `FFFF1D12` struct).
4. `0x5FEC2`: `(U16[0x09796] << 14) / r5` (`sub_21BE4`, clamped `0xFFFF`) → **`U16[FFFF9060]`**, shifted `>> 2` and combined into **`U16[FFFF905E]`**.

### 1.6 `0x0EDF0` Idle-Speed Target Curve (`sub_3C590`)
- `0x3C770`: `sub_22E10(0x0EDF0, U8[FFFF84B8]` AN27 ECT `)` → **`U8[FFFF138C]`** (`FFFF1054+0x338`; `x * 12.5 RPM` = `1250 → 700 RPM` across ECT `x * 0.625 - 40 °C`).
- `0x3C784–0x3C79E`: multiplies `U8[FFFF138C]` by `U8[FFFF1387]` (`FFFF1054+0x333`) via `sub_223FC` (ASR7) → **`U8[FFFF1386]`** (`FFFF1054+0x332`).
- Confirmed downstream readers on base `FFFF1054`: `0x3CAD0` (`+0x332`), `0x3DBD8` (`+0x338`), `0x3F420` (`+0x338`), and `0x4C214` (`+0x338`). (*Note:* `0x5D7C4`/`0x5D7E4` also use displacement `0x332`, but off base `FFFF2F00` rather than `FFFF1054`.)

---

## 2. Official 15 Priority Tuning Surfaces — Master Reference

Comparison against `f501_MOD.bin`: **only `0x0AB22` differs** (32/64 cells reduced; 3 cross the `129/130` threshold). The other **14 slots are byte-identical** to stock in `f501_MOD.bin`.

| # | ROM Addr | Geometry & Stock Values | Ptr Count (`0x20000..0xFFFFF`) | Verified Target Consumers / Axes / RAM Sinks | Functional Role & Tuning Caveats |
|---:|---|---|---|---|---|
| 1 | `0x095D6` | `8×U16` (16B): `[524, 368, 368, 65534, 500, 368, 368, 65534]` | 1 (`0x481B0`) | `sub_48024` → `FFFF1C70` → `sub_4A912` → `FFFF100E` → `sub_28794` (`DCNT8A..D`) | Hard Rev Limiter (`524×12.5 = 6550 RPM` entry / `500×12.5 = 6250 RPM` resume when `FFFF1D7C.bit5==0`; `65534` when `bit5==1`; `368` entries unbranched). Keep resume < entry. |
| 2 | `0x09746` | `7×U16` (14B): `[10, 50, 65534, 0, 14500, 2000, 50]` | 1 (`0x6B630`) | `sub_6B484` around `2000 - U16[FFFF850C]` | `[P]` QH0 Operating-Torque PI Block (`mSLPGAIN=10`, `mSLPNOUT=50`, `mSLTTE0=14500`, `mSLVSP=2000`, `mSLVSP2=50`). Differs from EL13A CVT by 4B. |
| 3 | `0x0FEE0` | `64×1 U16` (128B): `[0, 257..62195]` | 1 (`0x36C14`) | `sub_369D0` (`sub_22E98` on `FFFF184C<<4`) → `FFFF84A6` → `FFFF1810` → `FFFF183C` → `sub_37424` | MAF Transfer Curve (`mQTBL`). Live active into `TP` (`FFFF84AC`/`FFFF8496`); V23 `0.00359375 g/s` scaling remains `[P]`. |
| 4 | `0x0AB22` | `8×8 U8` (64B): `128..158` (**32 reduced in MOD**) | 1 (`0x4E47C`) | `sub_4E24C` (`sub_22C38`, `Y=0x0E24D` RPM, `X=0x0E022` `U8[FFFF849A]`), `×0x0EBB0(128)>>7`, `130/129` hysteresis (`FFFF1E18.bit7`) → `FFFF1C9C` → `sub_4E144` → `FFFF1C9A` → `sub_5425C` / `sub_478D4` | Rich-Operation / Fuel-Correction Map. Cells `>=130` clamp `FFFF1302=128` at knots; edits shift the interpolated `129/130` transition contour rather than commanding a continuous AFR target. `ROM[0x8CC8]=0x81` keeps `0x0AB22` live. |
| 5 | `0x0CD56` | `16×16 U16` (512B): `32478..34434` | 7 | `sub_660F2`, `sub_69496`, `sub_6B160`, `sub_6B236` (`FFFF1D72`), `sub_6B484`, `sub_6CC22`, `sub_6FADC`; inverted via `sub_22F80`/`sub_23170` in `sub_690C6`/`sub_692B8` | Main Throttle / QH0↔Torque Map A (`0x8000`-centered `-290..+1666`; `X=0x0FEC0`, `Y=0x0E2C9`/`FFFF85AC`). Must stay monotonic & paired with `0x11FC4`. |
| 5b | `0x11FC4` | `16×16 U16` (512B): identical to `0x0CD56` | 6 | Trustful/mirror validation callers (`X=0x129EE`, `Y=0x128AE` via `FFFF196C`) | Mirror Throttle / QH0↔Torque Map B. Must mirror `0x0CD56` edits to avoid ETC/torque rationality faults. |
| 6 | `0x0D8D6` | `16×16 U16` (512B): `32182..34434` | 1 (`0x5C4C0`) | `sub_5C220` (`sub_22AFC` implicit `0..61440` grid, `X=(5*FFFF8494<<13)/U16[0x097F4]`, `Y=FFFF85AC<<5-4096`) → `FFFF154A` (`-0x8000`) → `sub_5C2A4` (`FFFF154C`) → `FFFFA71C` (`0x8000..0x9999`) → `sub_6CC8C` | `[KEY UPREV MAP] mTENGMAP` — Engine Torque Map. `0x0DAB6` is its tail row. Literal Nm units remain open. |
| 7 | `0x0A552` | `16×16 U8` (256B): `112..138` | 2 (`0x29248`, `0x37D8C`) | `sub_28C36` (init/fallback) + `loc_379B0` (`ROM[0x8CD6]=0xE0` bit 5 set → `U8[FFFF18DC]`) → `sub_37424` (`TP * U8[FFFF18DC] >> 7` → `FFFF84AC`) | Fuel Compensation Main (`Y=0x0E291` RPM, `X=0x0E339` `U8[FFFF857A]`). Live running multiplier centered at `128 = 1.00×`. |
| 8 | `0x097F4` | `U16`: `30914` (`0x78C2`) | 4 (`0x37AF0`, `0x5C4B4`, `0x68B6C`, `0x68CC4`) | `sub_37424` (`FFFF84A4 = FFFF8496<<7/30914`), `sub_5C220` (`0x0D8D6` X-axis), `sub_68ADC`/`sub_68AF4`, `sub_68C10` | Air Charge at 100% Load / Cylinder Filling Scaler. Globally rescales `FFFF84A4`, `0x0D8D6` X, `0x0A272`, and `sub_68AF4`/`sub_68C10`. |
| 9 | `0x094EE` | `U16`: `27891` (`0x6CF3`) | 2 (`0x37668`, `0x56E18`) | `sub_37424` (`FFFF183C*27891*130/RPM/2*0x23CB/65536 → FFFF84AC`), `0x56C9A` (`(27891*0x9A1F)>>15` divisor on `FFFF8494*FFFF85B2` → `FFFF1D42` → `0x10A54`/`0x10A64`) | `KCONST` — Base MAF-to-TP Fuel Constant. Paired with `0x0FEE0` and injector size. |
| 10 | `0x09700` | `U16`: `8192` (`0x2000`) | 2 (`0x294D4`, `0x6D934`) | `sub_28C36` (`FFFF145A` seed read in `sub_6B484`) + `sub_6D4BC` (`>8192` engagement threshold) | `[P]` Torque-Reserve Engagement Threshold & QH0 State Seed (`sub_6B484` + `sub_6D4BC`). |
| 11 | `0x09796` | `U16`: `172` (`0x00AC`) | 4 (`0x479F8`, `0x4D48C`, `0x4FB94`, `0x5FFB8`) | `sub_4765C` (floor on `FFFF1540`/`1542` → `0x0F050`), `sub_4D33C` (`*100>>14` on `FFFF1D04`), `0x4FA5A`, `0x5FEC2` (`(172<<14)/r5` → `FFFF9060`) | `[P]` Shared Fuel-Loop Floor / ADC0 Timer-Offset Parameter. Couples `sub_4765C`/`0x0F050` with `sub_4D33C`/`0x4FA5A`/`0x5FEC2`. |
| 12 | `0x0F050` | `4×U8` (4B): `[128, 128, 128, 128]` | 1 (`0x47B44`) | `sub_47988`: `((FFFF1598 + S16[FFFF1106+2i] - S16[FFFF11CC+2i]) * U8[0x0F050+i]) >> 7` → `sub_543CC` → `FFFF1D24+2i` | `[P]` Per-Channel Fuel-Loop Correction Weight Vector (`128` = `1.00×`; downstream physical actuator remains open). |
| 13 | `0x0EDF0` | `16×1 U8` (16B): `[100,100,99..56,60]` | 1 (`0x3C9C4`) | `sub_3C590` (`sub_22E10(AN27 ECT)` → `U8[FFFF138C]` → `sub_223FC` → `U8[FFFF1386]`; read at `0x3CAD0`, `0x3DBD8`, `0x3F420`, `0x4C214`) | Idle-Speed Target vs ECT (`x * 12.5 RPM`; ECT `x * 0.625 - 40 °C`). |
| 14 | `0x0D856` | `8×8 U16` (128B): all `32768` (`0x8000`) | 1 (`0x6B3C0`) | `sub_6B160`: `X=0x104AC[FFFF13D8]`, `Y=0x104BC[FFFF143A]`, active if `FFFF8B52.bit5==0`, clamped `<= 0xA000`, blended into `FFFF164C` | `[P]` Gated Torque / QH0 Correction Map (`mTEHOSMAP` candidate; `0x8000 = 1.00×` stock flat, max `1.25×`). |

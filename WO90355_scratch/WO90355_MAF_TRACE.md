# WO90355 — EL19A MAF acquisition and airflow/load path (bounded scratch reconnaissance)

**Status:** SCRATCH RECONNAISSANCE ONLY. No repository file, branch, commit, evidence index, ROM, LST, XML or calibration was modified.
**Worker role:** Sensor/input specialist, read-only.
**Date:** 2026-12-18.

## 0. Inputs actually used (hash-verified)

| Input | Path used | Size | Hash |
|---|---|---|---|
| Target ROM | `EL19A-/VERSA f501.bin` | 1,048,576 B | SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; MD5 `46991697c502052752a2cabcb84c9e27` |
| Pinned listing | `EL19A-/out/wo90063/el19a.lst` | 27,045,080 B | SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` |
| Existing read-only evidence | `EL19A-/EVIDENCE/*`, `EL19A-/INDEX/*`, `EL19A-/FINDINGS/*` | — | cited inline; not edited |

Both pinned hashes match the WO90355 target exactly. No substitute ROM or listing was used.

Address convention: EL19A is SH7058 big-endian, 1 MiB. For this ROM the file offset equals the ROM EA (verified by listing PCs and literal references). RAM addresses below are the `FFFFxxxx` addresses shown in the listing.

## 1. Main result

There are **two distinct candidate "MAF" families** in the pinned target. They must not be merged:

1. **Reported-MAF calculation path (PID 0x10 source, `FFFF84A8`).**
   Earliest defensible acquisition in this pass is **ADC selector 0x04 (ADDR4, peripheral word `FFFFF808`)**, staged by `sub_2AA64(4)` into `U16[FFFF17B6]`. That word is copied to `U16[FFFF848E]`, then used as the query base for the 32-point `0x0FEE0` lookup in `loc_369D0`. The lookup result is clamped into `U16[FFFF1840]`, low-pass filtered into `U16[FFFF1810]`, and separately clamped/scaled by `loc_3709C` into `U16[FFFF84A8]`. `FFFF84A8` is serialized as OBD Mode 01 PID 0x10 (MAF) with scale byte `ROM[0x8438]=0x5C` (92).
   This is a **verified software path from an on-chip ADC word to the ECU's reported MAF value**. It is **not** proof that ADC channel 4 is wired to a MAF sensor, nor proof of a g/s physical transfer. The path's final calculation is also used by the ETC/throttle target comparison (`sub_36E02`, which compares `FFFF1810` with `FFFF1820`).
2. **Monitor anchor path (P0101 slot 132, `sub_76736`).**
   `sub_76736` does **not** read `FFFF84A8` or `0x0FEE0`. It reads `U16[FFFF9888]`, `U16[FFFF84FA]` (snapshot of `FFFF855A`) and `U16[FFFF10BC]` (`FFFF1054+0x68`), computes a scaled product, and selects one of two 16-point lookups `0x10A84`/`0x10AA4` through `sub_22E7C`. It also calls `sub_22FAC` with values `0x0F712`, axis `0x10F8A` and constant query `0x0B5C`.

The strongest **shared normal-control bridge** is `sub_3723C`. It reads the **same** `U16[FFFF10BC]` input, calls the **same** `sub_22E7C` helper and uses the **same** `0x10A84`/`0x10AA4` tables as the P0101 monitor, but builds its query from `U16[FFFF1860]` and `U16[FFFF855A]`. Its output updates `FFFF857A` and `FFFF8548`. This is the precise monitor/normal-control convergence.

**Fuel and ignition link:** no proven edge was found from either candidate MAF RAM word (`FFFF84A8` or the monitor outputs) to a normal fuel-duration or ignition-timing consumer. The known fuel state path uses `FFFF8496`/`FFFF8494` (`sub_28C36`), and the known ignition path uses `FFFF85C4`/`FFFF1992`; neither is read from `FFFF84A8`. That is a bounded negative, not a system-wide claim.

## 2. Candidate path A — ADC to reported MAF (`FFFF84A8`)

### 2.1 Acquisition
- `sub_2AA64` is the existing SH7058 ADC mux reader. For selector `0x04` (branch 1, selector <= 0x0B) it selects ADC0 `ADCSR0`/`ADCR0`, writes channel index `0x04`, polls completion, and reads `U16[FFFFF800 + 0x04*2] = U16[FFFFF808]` (`ADDR4`). Evidence: pinned LST `0x2AB20..0x2AB26`; existing WO104 selector map for the same helper family.
- `loc_252A0` calls `sub_2AA64` with `r4=0x04` at `0x252A4` (`jsr @r5`), delay slot `0x252A6` (`mov #4,r4`). It right-shifts the returned word three times (`0x252AC..0x252B2`) and stores it to `U16[FFFF1798+0x1E] = U16[FFFF17B6]` at `0x252B4`.
- State: `INSTRUCTION_VERIFIED` for call/store; `DATAFLOW_VERIFIED` for mux-selector-to-RAM.

### 2.2 Staging and query derivation
- `loc_37E18` reads `U16[FFFF1798+0x1E] = FFFF17B6` at `0x37E2E` and stores it to `U16[FFFF8488+6] = FFFF848E` at `0x37E32`.
- `sub_36D80` at `0x36D94..0x36D98`, when `U8[FFFF35C6].bit7` is clear, copies `U16[FFFF848A+4] = FFFF848E` into `U16[FFFF182C+0x20] = FFFF184C`. When bit7 is set, an alternate branch (`0x36DA2..0x36DF6`) subtracts a scaled quotient from the same source; that branch's inputs (`U32[FFFF2EC0+0x1C]`, `U16[0x9880]`) and physical meaning remain UNRESOLVED.
- `loc_369D0` at `0x369DC..0x369E8` reads `FFFF184C`, extends it and shifts left four (`<<4`), forming the `0x0FEE0` query.

### 2.3 Conversion and filtering
- `loc_369D0` calls `sub_22E98` at `0x369EA` with `r4=0x0FEE0`, `r5 = U16[FFFF184C]<<4`. `sub_22E98` is a bounded-table interpolator (threshold `0x3F00`, existing helper contract).
- The returned word is stored into `U16[FFFF84A6]` at `0x369F2` (`mov.w r0,@(2,r6)`, `r6=FFFF84A4`; this is the branch-delay slot of `bsr sub_3717E` at `0x369F0`).
- `sub_36A08` reads `FFFF84A6`, clamps it to `0..0xFFFF`, and stores `U16[FFFF1840]` at `0x36A24` (`mov.w r0,@(0x14,r2)`, `r2=FFFF182C`).
- `sub_36A26` applies the first-order lag. If `U8[FFFF861A+2].bit0` is clear, `FFFF1810 = FFFF1840` directly (`0x36A72..0x36A76`). If set, it computes `(new*26 + old*230) >> 8` using `ROM[0x87C6]=0x1A` (26), then adjusts by ±1 when rounding leaves one endpoint unchanged while the input differs (`0x36A3A..0x36A76`); result stored at `FFFF1810`.
- State: `DATAFLOW_VERIFIED` at instruction level; physical unit is NOT established.

### 2.4 Airflow/load calculations and downstream consumers
- **Clamped lookup value path:** `loc_3709C` reads `U16[FFFF1840]` in the `bf/s` delay slot at `0x370B8`. With `ROM[0x8B60]=0x01` (verified target byte) it takes `loc_370F0`, adds `U16[FFFF1CA8+0x2C]=FFFF1CD4` at `0x370C0..0x370C4`, derives a scaled adjustment using `sub_220C0`/`sub_21BE4`, clamps, subtracts the ROM word at `0x96A0` (target value `0x0000`) with a zero floor (`0x37156..0x37162`), and stores the final word to `U16[FFFF84A4+4] = U16[FFFF84A8]` at `0x3716C` (`mov.w r0,@(4,r6)`). The same routine also stores `U16[FFFF1812]` at `0x37154`.
- **PID 0x10 serializer (CAN):** `sub_B89FE` at `0xB918E..0xB91AE` reads `U16[FFFF84A8]` (`mov.w @(4,r3),r0`, `r3=FFFF84A4`) and `ROM[0x8438]=0x5C`, multiplies (`mul.l`), and emits the high product bytes. K-line path does the same at `0x32304..0x32316`. With Mode 01 PID 0x10 encoding `(256*A+B)/100`, the reported value is `(U16[FFFF84A8]*92)>>8` in the encoded domain. This is diagnostic reporting, not a fuel calculation.
- **Filtered value consumer / ETC comparison:** `sub_36E02` reads `U16[FFFF1810]` at `0x36E52` and `U16[FFFF1820]` at `0x36E58`, computes their difference, scales by `U8[ROM[0x8304+7]]`, and writes its adjusted result to `U16[FFFF1838]` at `0x3701C` (plus `FFFF1814`/`FFFF1818` fields). The downstream use of `FFFF1838` was not closed in this bounded pass (UNRESOLVED). `sub_37074` separately computes `U32[FFFF183C]` from `U16[FFFF1830]`, `U32[FFFF1814]`, and `U16[FFFF1CD4]` at `0x37096`.
- **Load byte `FFFF84A4`:** `loc_37424` stores a derived byte to `U8[FFFF84A4]` at `0x3798E` after a `sub_21BE4` divide at `0x3797A`. Its exact input chain from `FFFF183C` and the ROM word `0x97F4` is only partly reconstructed here. Existing evidence (WO65248, WO90030) records `FFFF84A4` as the absolute-load byte read by the CAN PID 0x43 serializer at `0xB9AEE` and by the `0xA0F2` query path. The tie from the `0x0FEE0`/`FFFF1840` value into this load byte is NOT fully proven in this pass.

**Bounded disposition for path A:** verified acquisition-to-RAM and RAM-to-reported-MAF software chain; sensor identity (ADC channel 4 to a physical MAF sensor), engineering units, and a complete link from this chain into fuel or ignition are NOT established.

## 3. Monitor anchor — P0101 slot 132 (`sub_76736`)

- Caller chain: `sub_762C6` calls `sub_76736` at `0x7625E` (`bsr`), moves `r0` to `r7` at `0x76262`, saves `r7` into `r12` at `0x762D0`, tests it at `0x762F8`, and when nonzero calls `sub_71F74` at `0x76300` with `r4=0x84` (slot 132 = P0101; `INDEX/dtc_198_crosswalk.tsv` row 132, RAM slot `FFFFA200`).
- Body (GBR=`FFFF1054` set at `0x7674A/0x7674C`):
  - `0x76772..0x7677E`: loads `r6=FFFF9860`, reads `U16[FFFF9860+0x28]=FFFF9888`.
  - `0x76776..0x76780`: loads `r5=FFFF84D4`, reads `U16[FFFF84D4+0x26]=FFFF84FA` (periodic mirror of `FFFF855A`).
  - `0x76782`: reads `U16[FFFF1054+0x68]=FFFF10BC`.
  - `0x76786..0x7679A`: computes a scaled combination of these three words and clamps to `0xFFFF`.
  - `0x767A2..0x767C6`: compares against `0x3C00`; if below, query = `value<<2` and table `0x10AA4`; if at/above, query = `value-0x3C00` and table `0x10A84`.
  - `0x767C8`: calls `sub_22E7C` (2D/curve interpolation helper). High byte of result is stored to `FFFF1054+0x3B2=FFFF1406` at `0x767D6`.
  - `0x767D4..0x767DE`: calls `sub_22FAC` with `r4=0x0F712` (values), `r5=0x10F8A` (axis), `r6=0x0B5C` (constant literal at ROM `0x76860`). Result is stored to `FFFF1054+0x14=FFFF1068` at `0x767E6`.
  - `0x767E2..0x76844`: repeats the same product/threshold/lookup structure using the `sub_22FAC` result and stores the next high byte to `FFFF1054+0x3B3=FFFF1407`.
- No read of `FFFF84A8` or `0x0FEE0` occurs in the inspected monitor body. The P0101 return path is built from other flag/state conditions (WO65230/WO65227), so `sub_76736` is a navigation anchor for the `0x10A84`/`0x10AA4`/`0x10F8A`/`0xF712` data dependencies, not proof of the normal airflow value.

## 4. Monitor vs normal-control comparison

| Aspect | P0101 monitor `sub_76736` | Normal-control `sub_3723C` |
|---|---|---|
| Shared helper | `sub_22E7C` at `0x767C8`/`0x7682E` | `sub_22E7C` at `0x372A8` |
| Shared tables | `0x10A84`, `0x10AA4` with `0x3C00` split | `0x10A84`, `0x10AA4` with `0x3C00` split |
| Shared RAM input | `U16[FFFF1054+0x68]=FFFF10BC` | `U16[FFFF1054+0x68]=FFFF10BC` at `0x37272` |
| Other query terms | `U16[FFFF9888]`, `U16[FFFF84FA]` | `U16[FFFF1860]`, `U16[FFFF855A]` |
| Output | `FFFF1406`, `FFFF1407`; `FFFF1068` via `sub_22FAC` | `U8[FFFF857A]` and `U16[FFFF8548]` |
| Second table family | `0x0F712`/`0x10F8A` reverse call via `sub_22FAC` (query `0x0B5C`) | `0x10EEA`/`0x1100A` and `0x10F2A`/`0x1104A` via `sub_22FAC` in `loc_372CA` |

So the monitor and the normal task share one helper, two lookup tables and one RAM input word. They diverge in query construction, outputs and the second table family. Shared code does not prove shared physical semantics or units.

## 5. Downstream normal-control consumers (bounded)

1. **ETC/throttle-target comparison:** `sub_36E02` consumes filtered `FFFF1810` against `FFFF1820`; output fields `FFFF1838`, `FFFF1814`, `FFFF1818`. This is a normal-control consumer, but its actuator endpoint is not traced here and `FFFF1838`'s reader is unresolved.
2. **ETC/airflow-query task:** `loc_3719C -> sub_3723C` consumes `FFFF10BC`, `FFFF1860`, `FFFF855A`, uses `0x10A84`/`0x10AA4`, and updates `FFFF857A`/`FFFF8548`. This is the strongest shared consumer with the P0101 helper/table path. Its own downstream sink was not traced in this pass.
3. **Diagnostic serializers (reported values):** PID 0x10 from `FFFF84A8` (`0xB9194`, `0x32308`) and PID 0x43 from `FFFF84A4` (`0xB9AEE`). These are reporting outputs, not fuel/ignition commands.
4. **Fuel/ignition:** no proven edge from `FFFF84A8` or the P0101 outputs. The known fuel intermediate path (`FFFF8496`/`FFFF8494 -> sub_5425C -> FFFF1D66+2*ch`) and ignition timing path (`FFFF85C4+7`) remain separate in the pinned target. Exact missing link: no instruction was found that reads `FFFF84A8` into the fuel/ignition calculation family.

## 6. Negative and ambiguous leads (do not promote)

- `0x0FEE0` was earlier proposed as an ETC throttle-target curve (WO90275) and separately appears in the PID 0x10 MAF calculation (WO90233 V3). Both are true at software level: its output feeds `FFFF1840`/`FFFF1810`, which are used by `sub_36E02` and `loc_3709C`. It is **not** a proven physical MAF sensor transfer curve.
- `0x10F8A`/`0x0F712`: catalogue evidence names this the "bidirectional transfer pair"; FND-000014/REC-000016 classify its query provenance as computed/internal and the physical identity as unresolved. In `sub_76736` it is called with the fixed query `0x0B5C`, so it is not shown to read the MAF signal.
- `0x10A84`/`0x10AA4` were queried by `sub_76736` and `sub_3723C`; their bytes are non-constant curve data (`0x10A84: CC FF CF FF ...`, `0x10AA4: 04 FF 3F FF ...`), but no physical unit or sensor identity is established here.
- `0x0F406`/AN27 (`FFFF84B8`/`FFFF84BA`) is an NTC temperature path, not MAF.
- `ADC0/FFFF17BA -> FFFF858A -> FFFF1D04` is a timer-schedule offset path (WO90233 V1/V2), not MAF.
- `FFFF84A4` (byte) must not be confused with ROM byte `0x84A8` (WO90253) or with RAM word `FFFF84A8` (PID 0x10).
- P0101 prior false leads `0x92CA` and raw `0x0FA0` were not re-promoted here.
- No claim is made for sensor type (hot-wire/hot-film), voltage/frequency, transfer units (V, Hz, g/s, mg/stk), injector dead-time or ignition dwell.

## 7. Stop boundary and missing links

- Bounded stop after the strongest acquisition-to-RAM-to-reporting chain (`ADC selector 4 -> FFFF17B6 -> FFFF848E -> FFFF184C -> 0x0FEE0 -> FFFF84A6 -> FFFF1840 -> FFFF1810/FFFF84A8`) and the shared P0101/normal `sub_22E7C`/`0x10A84`/`0x10AA4`/`FFFF10BC` bridge.
- Missing link 1: physical sensor and board net for ADC selector 0x04 / ADDR4; no pin/wiring evidence in ROM.
- Missing link 2: complete `FFFF1838` consumer and the exact `FFFF183C -> FFFF84A4` load-byte equation (partly unresolved).
- Missing link 3: no proven edge from `FFFF84A8` or P0101 outputs to fuel-duration or ignition-timing code.
- No repository writes, branches, commits, PRs, ROM patches, XML changes or work-order status changes were made. Scratch files are outside the repository at `WO90355_scratch/`.

## 8. Scratch deliverables

- `WO90355_MAF_TRACE.md` (this file)
- `WO90355_MAF_EDGES.tsv`
- `WO90355_MAF_NODES.json`

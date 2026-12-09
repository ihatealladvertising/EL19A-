# WO90233 Fuel / MAF / Injector Dependency Checkpoint V3

**Date:** 2026-12-08  
**Work order:** `CONTROL/WO90233.md` — `IN_PROGRESS`  
**Target:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Current definition baseline:** V17; no XML edit in this checkpoint.

## 1. Scope

V3 continues from V1/V2. It does not repeat the four-cylinder branch separation, the `FFFF1D66 → +0x574` indexed state copy/feedback path, the separate `FFFF1D6E → +0x21A → +0x222 → sub_28794` timer-command path, or the ADC0-to-`FFFF1D04` structure-copy trace.

New work closes selected upstream edges and rechecks the distinct PID 0x10 output path against the pinned target bytes. Principal results:

1. The qualifying `sub_5425C` update branch writes `0x80` to `FFFF1471`; the other branches retain the prior byte. This feeds only the currently established `FFFF1D66/+0x574` state path, not the separate hardware timer buffer.
2. The `0x10E8A/0xFAA2` lookup pair is structurally resolved. All eight data UWORDs are zero, so the `sub_4E076` contribution to `FFFF1054+0x4F4` is zero.
3. The exact `FFFF1C9E` sum includes a fixed `0x4000` term omitted from the V1 prose.
4. `FFFF8506` is the snapshot mirror of `FFFF8566`, not an independently identified sensor sample.
5. `FFFF84A8` is the calculated source for OBD PID 0x10 MAF reporting. Its writer depends on `FFFF1840` and `FFFF1CD4`; this does not prove a raw MAF sensor transfer.

## 2. FFFF1471 update logic and K-factor boundary

`sub_5425C` establishes GBR=`FFFF1054`. The update decision is:

- `0x54272–0x54276`: read `U8[FFFF1D7D]`, mask bit `0x40`, and test it.
- When bit `0x40` is clear, the `BF/S` path reaches `loc_5428C` and skips the `FFFF1471` store; the prior byte is retained.
- When bit `0x40` is set and `U8[FFFF1F9A+0x8B]` is zero, the branch at `0x54288` selects immediate `0x80`, written to `FFFF1054+0x41D = FFFF1471` at `0x542A4`.
- Otherwise, if `U8[FFFF1F9A+0x8A]` is zero, the path reads ROM byte `0x8C95` at `0x5429E`. The pinned target byte is `0x80`, and it is written to `FFFF1471` at `0x542A4`. If that selector is nonzero, the store is skipped.

The observed update value is therefore `0x80`, not a discovered curve or independent numeric K table. The selector fields' physical meaning remains unresolved. `sub_5425C` multiplies `FFFF1C9A` by `FFFF1471`, passes it through `sub_223FC`, multiplies by a selected UWORD factor and stores at `FFFF1D66+2*ch`. V2 traced that state to `FFFF1054+0x574+2*ch`; no direct edge from that state to the hardware timer buffer was found.

The UWORD factor selection remains controlled by `U8[FFFF8613+2].bit0`: set selects `U16[FFFF8494]`; clear selects `U16[FFFF1024]`. `FFFF8494` is a periodic snapshot of the `0x0A552)-derived `FFFF8496` value, not an independent fixed K calibration.

**Disposition:** `FFFF1471` remains an internal state factor. Do not name it injector K, injector flow, fuel multiplier or AFR.

## 3. FFFF1C9A ancestry

### 3.1 FFFF1C9C and FFFF8506

`sub_4E0E4` selects its source by ROM byte `0x8CD6`:

- If bit 0 is set, it reads `U8[FFFF84D4+0x32] = U8[FFFF8506]`, shifts it left seven (×128), and clamps to `0x1000..0x6000`.
- The `0x60)-byte `sub_20DCE` snapshot copy at `0x20EF0` is `FFFF8534 → FFFF84D4`. Thus destination `FFFF8506` mirrors source `FFFF8566` at the same `+0x32) offset.
- Otherwise, ROM byte `0x87B3.bit1` selects either UWORD ROM `0x92F2` or UWORD `FFFFA378+0xF40`; the same clamp is applied.

The selected word is stored to `FFFF1C9C` by the delay-slot store at `0x4E142). The immediate snapshot alias is now known, but `FFFF8566`'s physical domain and the alternative sources' semantics remain unresolved. No MAF, battery-voltage, ECT or fuel-quantity label is assigned.

### 3.2 FFFF1C8C and FFFF12FA

`FFFF1C8C` is produced by `sub_4DAB0): it reads `U8[FFFF859C+0x0D] = U8[FFFF85A9]` at `0x4DB16` and queries ROM table `0x0EBE8` using UWORD axis `0x0E09A`, then combines the lookup with other terms and stores UWORD `FFFF1C8C` at `0x4DC1E`. The physical source/domain of `FFFF85A9` remains unresolved; do not substitute the distinct `FFFF849A` snapshot field. This is a target-proven producer chain with unknown units, not proof of a fuel or airflow variable.

`FFFF1054+0x2A6 = FFFF12FA` is written by `sub_4DDEC` from `FFFF1C9C` and ROM word `0x950A`. Its known consumers are state/record paths (`sub_504DE` and `sub_55518`, including aggregation to `FFFF33CC/FFFF33CE)); no injector-duration or fuel-mass endpoint is established.

### 3.3 Corrected FFFF1C9E expression

The exact target sequence in `sub_4E034` computes:

```text
FFFF1C9E = clamp_u16(
    0x4000
  + U32[FFFF1054+0x2BC]   // FFFF1310
  + U16[FFFF1C8C]
  + U16[FFFF1054+0x2A6]  // FFFF12FA
)
```

The fixed term is formed by `mov #0x40` followed by `shll8` at `0x4E03C–0x4E040`. The terms are added at `0x4E042–0x4E058), saturated to UWORD, and stored at `FFFF1C9E` at `0x4E070`. V1 omitted the fixed `0x4000` offset. The producer of `FFFF1310` remains unresolved; this is not a global no-writer conclusion.

### 3.4 FFFF1C9A result stage

`sub_4E144` reads `FFFF1C9E), adds `FFFF1054+0x4F4` with UWORD saturation, multiplies by `FFFF1C9C), applies fixed shifts and a conditional `0x83DC) factor, then evaluates remaining state/limit gates including `FFFF1C76`, `FFFF1C70`, `FFFF99F0`, `FFFF1D80` and ROM `0x8D3A`. It writes an intermediate at `FFFF1054+0x514` and final UWORD `FFFF1C9A` at `0x4E1F8`.

The `+0x4F4` contribution is resolved below as zero for the pinned target lookup. This narrows the calculation but does not give `FFFF1C9A` fuel-quantity, AFR or K units.

## 4. 0x10E8A / 0xFAA2: flat-zero UWORD lookup

At `0x4E0C4), `sub_4E076` supplies data base `0x10E8A`, axis base `0xFAA2), and a signed-like UWORD query derived from `U32[FFFF2118+8]`. `sub_22F54` calls `sub_2340C` to search the eight-entry UWORD axis in reverse from byte offset `0x0E) to `0x00), then interpolates adjacent UWORD data samples through `sub_231C8`.

Pinned target ROM bytes establish:

| Object | Extent | Type | Raw values |
|---|---|---|---|
| Axis `0xFAA2` | `0xFAA2–0xFAB1` | 8 × UWORD BE | `8000 8003 8007 800A 800E 8011 8015 8018` |
| Data `0x10E8A` | `0x10E8A–0x10E99` | 8 × UWORD BE | `0000 0000 0000 0000 0000 0000 0000 0000` |

All eight ordinates are zero. Any interpolation over this data vector returns zero; when `sub_4E076` gates bypass the lookup, `loc_4E0D6` also supplies zero. The `0x0EB8` cap does not change the result. The delayed store at `0x4E0E2` therefore writes zero to `FFFF1054+0x4F4` on each execution with the pinned ROM.

This is a structurally resolved flat-zero contribution, not an unresolved MAF/AFR candidate. The axis remains raw query-domain data; no physical units are inferred. The physical meaning of the query and selector inputs that populate `FFFF2118+8` remains unresolved.

## 5. PID 0x10 MAF output: calculation proven, sensor transfer not

The PID 0x10 serializer reads UWORD `FFFF84A8` and multiplies it by ROM byte `0x8438`. The pinned byte at `0x8438` is `0x5C` (92). The CAN path at `0xB9194–0xB91BC` emits product bits 8..23 as the two response bytes; the K-line path at `0x32308–0x32326` uses the same factor and response extraction. With Mode 01 PID 0x10 defined as `g/s = (256*A+B)/100`, the encoded value is:

```text
PID_word = (U16[FFFF84A8] * 0x5C) >> 8
MAF_g_per_s = PID_word / 100
```

This proves that `FFFF84A8` feeds the ECU's reported MAF PID value. It does **not** prove a direct ADC reading or a voltage-to-flow calibration.

The target writer is the `loc_3709C` tail reached from `loc_369D0`. ROM byte `0x8B60` is `0x01` in this target. In the `BF/S` sequence at `0x370B6), the delay-slot read of `FFFF1840` at `0x370B8` executes before the branch decision. With `0x8B60=1`, execution falls through, adds UWORD `FFFF1CA8+0x2C = FFFF1CD4` to `FFFF1840`, compares the result against `FFFF1822`, applies a UWORD clamp/adjustment, then subtracts the ROM UWORD at `0x96A0` with a zero floor before storing UWORD `FFFF84A8` at `0x3716C`. The earlier “inactive read” description for `FFFF1840` at `0x370B8` is corrected: it is a `BF/S` delay-slot read.

`FFFF1840` is the clamped copy of the `0x0FEE0` fixed-grid UWORD lookup: `loc_369D0` queries `0x0FEE0` using `U16[FFFF184C] << 4`, stores through `FFFF84A6`, and `sub_36A08` writes `FFFF1840`. Its query producer `sub_36D80` selects/copies `FFFF848E` or derives an updated query; the physical domain of `FFFF848E/FFFF184C` remains unresolved. The other writer input `FFFF1CD4` is UWORD field `FFFF1CA8+0x2C`; its producer/domain remains unresolved.

```text
U16[FFFF184C] << 4
       ↓
ROM 0x0FEE0 → FFFF84A6 → FFFF1840 ─┐
                                   ├─ loc_3709C → FFFF84A8
U16[FFFF1CA8+0x2C] = FFFF1CD4 ─────┘
       ↓
PID 0x10 serializer × ROM[0x8438]=0x5C → response A/B → g/s
```

The graph is a calculated diagnostic MAF output. It is not a proven sensor transfer: the upstream source and physical units of both inputs are open, and no target-proven edge from ADC0/`FFFF1D04` to this writer is established. The ADC0 timer-offset path remains separate.

## 6. Reconciled calibration and hardware dispositions

| Question | V3 disposition |
|---|---|
| Base injector command | `FFFF1D6E+2*ch → sub_4A784 → FFFF126E+2*ch → sub_543CC(0x093DA..0x093E1) → FFFF1276+2*ch → sub_28794 → ATUII DCNT8x` remains target-proven. Time/fuel units remain open. |
| Per-channel `FFFF1D66/+0x574` path | Separate internal state/feedback. No direct dependency into the `FFFF1276` timer buffer is established. |
| Injector K multiplier | Not established. `FFFF1471` updates to `0x80` in one branch and feeds the +0x574 path; `FFFF8494` is an A552-derived snapshot. |
| Battery-voltage dead-time | Not established. ADC0/`FFFF1D04` affects timer compare scheduling, but external input identity and units are unresolved. |
| Base fuel / target AFR / lambda | Not established. No table is connected to a physical fuel-quantity or target-lambda endpoint. `0x0A552` and transient maps remain provisional/internal. |
| MAF transfer | Not established as a sensor voltage/frequency-to-flow calibration. PID 0x10 output is traced to `FFFF84A8`, but its two input domains remain unresolved. `0x0FEE0` is a query-dependent contribution, not yet a physical MAF curve. |
| `0x10E8A/0xFAA2` | Structure resolved; all data ordinates zero; contribution to `FFFF1054+0x4F4` is zero. No MAF/AFR/fuel label. |

## 7. Exact remaining work

1. Trace producers of `FFFF1310`, `FFFF1CD4) and `FFFF1822`, and the physical query domain of `FFFF184C`.
2. Trace additional producers/consumers of the `FFFF84A8` PID output and check whether another branch reaches an actual sensor/ADC/frequency source.
3. Trace remaining inputs to `sub_4A784` backward from the actual `FFFF1276` timer buffer, keeping `FFFF1D66/+0x574` separate unless a direct edge is proven.
4. Continue sink-first discovery for MAF/air-mass and fuel quantity, while keeping the OBD PID 0x10 reporting calculation separate from proof of a physical MAF sensor transfer.
5. Preserve the ADC0/`FFFF1D04` sensor and unit boundary; do not call it battery voltage or MAF.

## 8. Scope and disposition

This is a bounded additive checkpoint, not a closure of WO90233 or a system-wide negative result. The timer-command path and known PID 0x10 reporting path are better connected, but the physical source domains and the core MAF/fuel/K/dead-time semantics remain open.

No XML, ROM, LST, A2L, tool source, Findings/index, or unrelated work-order file was modified. V17 remains the current definition baseline. **WO90233 remains `IN_PROGRESS`.**


## Correction V3.1 — FFFF1C8C query effective address

The first committed V3 draft misattributed the `0x0EBE8` query to `FFFF849A`. Rechecking the pinned instruction at `0x4DB16` shows the actual query is `U8[FFFF859C+0x0D] = FFFF85A9`; the UWORD axis remains `0x0E09A`. The report body above and V3 input matrix now reflect `FFFF85A9`. The earlier blob is retained in Git history; use the current V3.1 readback.

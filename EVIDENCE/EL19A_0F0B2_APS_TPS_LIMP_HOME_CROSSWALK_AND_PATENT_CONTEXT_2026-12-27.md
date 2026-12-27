# EL19A 0x0F0B2 — APS/TPS limp-home crosswalk and Nissan patent context

**Date:** 2026-12-27  
**Target:** VERSA f501.bin / FID `8CMCKRN5` / SH7058 / SH705822N  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** additive cross-source interpretation; target mechanics remain authoritative; no calibration or definition changes.

## Executive result

The cross-source evidence now makes a **software-limp-home / redundant APS-TPS fault-management context** the leading interpretation for the `0x0F0B2` `mTSENNRPM` candidate. This is more plausible than treating it as an ordinary high-side road-speed rev limiter, but it is not yet a target-proven function identity.

The strongest new correlation is structural and unusually specific:

- The V6 A2L declares `mTSENNRPM` (“Engine speed limiter table”) under function `KF7-450.50[10]`, whose function description is “Software limp home”.
- The same function group contains `mETCLHM`, `mfAPSSLH` and `mfTPSSLH` — ETC, APS and TPS single-trouble limp-home flags.
- `mfAPSSLH` uses mask `0x0080`; `mfTPSSLH` uses mask `0x0040`. The target's ROM byte `0x85F7` is `0xC0`, and its two bits gate the P2138- and P2135-associated diagnostic/qualification branches respectively.
- A second V6 A2L cross-reference, `mTPSLMT` (“TPS the second-fold trouble judgement TP deviation”), maps by exact U16 big-endian payload to target ROM `0x9828`; target code reads that word in a TPS-related deviation comparison that is inhibited when `ROM[0x85F7].bit6` is set.

These are cross-source architecture/function-group correlations, not a proof that V6, Juke and EL19A execute identical control strategies or share every signal identity.

## 1. A2L cross-reference

### V6 software-limp-home function group

The source `EVIDENCE/64811000p2_m.a2l` contains:

| V6 A2L object | Declared address | A2L description / definition | Function group |
|---|---:|---|---|
| `mTSENNRPM` | `0xD8B2` | “Engine speed limiter table”; 8-point UBYTE curve | `KF7-450.50[10]` — Software limp home |
| `mETCLHM` | `0x855D` | ETC sensor single-trouble limp-home treatment flag | `KF7-0.2[145]`, `KF7-450.50[10]`, integration |
| `mfAPSSLH` | `0x855D`, mask `0x80` | APS single-trouble limp-home execution flag | `KF7-0.2[145]`, `KF7-450.50[10]`, integration |
| `mfTPSSLH` | `0x855D`, mask `0x40` | TPS single-trouble limp-home execution flag | `KF7-0.2[145]`, `KF7-450.50[10]` |
| `mTPSLMT` | `0x9600` | TPS second-fold trouble judgement TP deviation | `KF7-450.50[10]` |

`mTSENNRPM` also has an eight-point fixed axis from 0 to 112 in the V6 A2L. Its donor symbol description is therefore directly associated with the same declared software-limp-home function group as the single-trouble APS/TPS flags. This is stronger context than merely finding a same-named symbol elsewhere.

### Juke/X12C bit-mask crosswalk to target byte 0x85F7

The Juke/X12C A2L declarations at donor byte `0x851D` likewise define:

- `mETCLHM`: whole UBYTE.
- `mfAPSSLH`: bit mask `0x0080`.
- `mfTPSSLH`: bit mask `0x0040`.

The scalar alignment/crosswalk record associates this donor byte with EL19A ROM `0x85F7`; both images contain `0xC0` at the corresponding byte. The aliases occupy one byte, not three separate calibration addresses.

The target code independently tests exactly these masks:
- `ROM[0x85F7].bit7` qualifies the P2138-associated `FFFF1E6F.bit6` path.
- `ROM[0x85F7].bit6` qualifies the P2135-associated `FFFF1E77.bit7` path.

This is a useful target/donor bit-mask agreement. The donor's description is retained as a functional clue, not as proof that either target RAM flag is literally the donor's “execution flag”.

### mTPSLMT cross-reference at 0x9828

The V6 A2L declares `mTPSLMT` at `0x9600`, UWORD, function group `KF7-450.50[10]`. The scalar alignment records its target counterpart at `0x9828`; the two target bytes are an exact big-endian match (`20 00`, raw U16 `0x2000`).

Target routine `sub_816FE` reads U16 ROM `0x9828` as a threshold in a TPS-related deviation/event comparison. That comparison is gated by, among other conditions:
- `FFFF99F0.bit6` set;
- `U8[FFFF84D4+0x56] >= 0x64`;
- `ROM[0x85F7].bit6` clear;
- `FFFF1E6E+9.bit7` clear.

Thus the target uses the same TPS-limp-home option bit as an inhibit for a separate TPS deviation monitor, while the corresponding A2L value belongs to the donor's software-limp-home function group. Do not transfer donor units or promote `mTPSLMT` into a performance-tuning item.

### M4R A2L family context

The existing M4R sensor/actuator dossier also found function-description vocabulary such as ETC control APS/TPS diagnosis, APO input mismatch diagnosis, TPS1 four-times input signal, motor-relay diagnosis and ETC actuator mechanical-failure diagnosis. This corroborates the general architecture family, but the M4R EMS3110 A2L is cross-architecture and does not map these target RAM bytes or supply target units.

## 2. Target-side diagnostic/qualification behavior

The existing pinned-target traces establish:

- `sub_670A4` produces P2138-associated `FFFF1E6F.bit6`. It reads `FFFF34E1`; the direct branch sets bit6 when bit1 and bit0 differ. An alternate branch consults DTC slot `0xAA` (P2138) and `FFFF3605.bit1`.
- `sub_67110` produces P2135-associated `FFFF1E77.bit7`. It reads `FFFF34E7`; the direct mismatch branch sets bit7 when bit6 and bit5 differ. Its alternate branch consults DTC slot `0xB0` (P2135) and additional status including `FFFF35CB+0x3A.bit1), `FFFF34E7` bits 6/5 and `FFFF3AD0`.
- The paired evaluator revalidates those flags against `ROM[0x85F7].bit7/bit6`, `FFFF362D.bit2` / `FFFF362E.bit1`, and `FFFF99F0.bit7`. Failure of the associated prerequisites clears that flag.
- The combined validator can reject the both-set state and clear both bits. The evidence permits a transient both-set interval within the callback, but does not show that `sub_49558` samples that interval.

The physical sensor/channel meaning of `FFFF34E1` bits 1/0 and `FFFF34E7` bits 6/5 is still not closed. It is plausible that these pairs describe two-channel plausibility or mismatch states, but do not yet rename them APS1/APS2 or TPS1/TPS2.

### Effect on the 0x0F0B2 cut-request interpretation

`sub_49558` tests the two status flags conjunctively. Unless **both** are set, its `0x0F0B2`-specific branch may set the local return contributor when `FFFF1E12.bit3` is clear (the below-threshold side). Both flags set suppresses only this table-specific contributor; other independent return contributors remain active.

The target lookup mechanics are still:
- VSS query axis: 0, 16, 32, 48, 64, 80, 96, 112 km/h.
- Cell conversion: 25 RPM per raw count.
- Comparator sets `FFFF1E12.bit3` at/above the threshold and clears it below.
- The table-specific request contribution is on the below-threshold side, subject to the paired flag gate.

This unusual polarity is unchanged. The V23 XML title `mTSENNRPM` remains provisional, and the target code still does not prove whether the schedule is a limp-home speed cap, a degraded-mode transition threshold, an engine-protection condition, or a differently purposed control request.

## 3. Nissan patent context

Two Nissan/Unisia Jecs patent families are useful architecture references:

1. **US6209518B1 — “Method and apparatus for fail safe control of an electronically controlled throttle valve of an internal combustion engine”** (priority 1998-08-05; published 2001-04-03). The patent describes two APS and two TPS channels, separate normal/mismatch/single-failure status flags (including APS1NG/APS2NG/APSXNG and TPS1NG/TPS2NG/TPSXNG), a default-position/minimum-output state for mismatch conditions, and a staged single-failure limp-home permission path. In described embodiments, the transition to single-failure limp-home is not permitted until a deceleration indication (idle switch or brake switch) is seen and throttle position is near its default position.
2. **US6276331B1 — “Method and apparatus for fail-safe controlling internal combustion engine with electronic controlled throttle system”** (priority 1998-08-05; published 2001-08-21). It describes limiting the absolute value and/or rate of increase of the selected remaining APS channel during a single sensor failure, to permit limited travel without excessive engine output; it also discusses fuel control based on accelerator position when a TPS channel fails.

These patents are Nissan/Unisia architecture context, not proof of this exact strategy in the 2008 Versa f501 calibration. Their most useful contribution is to suggest testable relationships: distinguish single-channel failure from inter-channel mismatch; distinguish a permission/qualification flag from a fault-present bit; and look for a staged default-position/deceleration transition before normal use of a remaining channel.

**Patent-number correction:** US6276333B1 is not the single-sensor limp-home patent discussed here. The relevant second patent number is US6276331B1.

## 4. Revised hypothesis and confidence

**Leading hypothesis:** `0x0F0B2 / mTSENNRPM` is associated with a Nissan software-limp-home or degraded APS/TPS operating strategy. Its speed-indexed RPM thresholds may participate in engine-speed restriction or mode transition under a qualified sensor-fault condition.

**Confidence:**
- HIGH — A2L source declarations, function grouping, masks, crosswalk byte values, target ROM bit tests and `mTPSLMT` target reader.
- HIGH — target `0x0F0B2` lookup, threshold arithmetic, below-side return contributor and conjunctive status-bit suppression.
- MEDIUM — the family-level association of `mTSENNRPM` with software limp-home; supported by the V6 A2L function group and Juke payload/name crosswalk.
- LOW / OPEN — exact EL19A control purpose, physical mapping of the individual channel bits, ordinary-driving values/timing of the RAM prerequisites, whether either patent's staged permission sequence is implemented, and why the low-side threshold state contributes to the injector-cut request aggregate.

Do not describe `0x0F0B2` as a proven ordinary high-side VSL or as a proven “single-sensor failure rev limiter”. The best current phrase is **“provisional VSS-indexed RPM threshold associated by Nissan donor evidence with software-limp-home strategy; target-side effect remains a gated below-threshold cut-request contribution.”**

## 5. Next discriminating target checks

Continue with narrow producer/caller traces, not another broad scan:

1. Resolve writers and state transitions of `FFFF34E1`, `FFFF34E7` and `FFFF34F7`; establish whether their bit pairs encode per-channel invalidity, mismatch, or another monitor state.
2. Resolve the ordinary operating-state producers of `FFFF362D.bit2`, `FFFF362E.bit1` and `FFFF99F0.bit7`; include callback schedule/freshness relative to `sub_49558`.
3. Inspect the exact target mode/default-throttle/idle/brake predicates for a staged single-failure permission transition. Treat US6209518B1 as a prediction generator only.
4. Once the prerequisites and callback order are known, revisit whether `sub_49558` can observe the both-set transient. Until then, do not assume that the suppressor is active during normal operation.

## 6. Calibration and repository disposition

- Current V23 XML/XDF remain unchanged. The existing provisional `mTSENNRPM` title at `0x0F0B2` is retained.
- `0x85F7` is a static ROM option byte and `0x9828` is a diagnostic threshold, not new performance calibration promotions for V23.
- Do not regenerate V23 XML/XDF, alter table cells, axes or scalings, or relax the V24 release-integration gate on the basis of this report.
- No ROM, LST, A2L, XML, XDF, calibration values, axes/scalings, scanner/tool source, or vehicle state were modified.

## Source register

**Repository evidence**
- `EVIDENCE/EL19A_0F0B2_NISSAN_MTSENNRPM_SYMBOL_CORRELATION_V1.md`
- `EVIDENCE/EL19A_FFFF1E6F_BIT6_FFFF1E77_BIT7_PRODUCER_TRACE_V1.md`
- `EVIDENCE/EL19A_SUB49558_RUNTIME_QUALIFICATION_AND_P2135_P2138_PAIR_V1.md`
- `EVIDENCE/EL19A_DTC_SENSOR_ACTUATOR_DEEP_TRACE_2026-12-25.md`
- `EVIDENCE/64811000p2_m.a2l` (V6 A2L)
- `EVIDENCE/RFCC_2XHK19BDF1.a2l` (Juke/X12C A2L)
- `EVIDENCE/EL19A_scalar_alignment_v2.tsv`
- `CONTROL/ARCHIVE/2026-12-13/WO65854.md` (donor/target shared-byte alignment; donor semantic promotion explicitly prohibited)
- `CONTROL/WO90234.md` and `EVIDENCE/EL19A_WO90234_TRUSTFUL_57C_EVENT_THRESHOLD_FOLLOWTHROUGH_V5.md` (target `0x9828` consumer)
- `FINDINGS/records/FND-000085.md` (target `0x0F0B2` mechanics)

**External patent sources**
- https://patents.google.com/patent/US6209518B1/en
- https://patents.google.com/patent/US6276331B1/en

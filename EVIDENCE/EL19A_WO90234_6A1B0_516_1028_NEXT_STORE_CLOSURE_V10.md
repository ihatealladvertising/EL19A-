# WO90234 — loc_6A1B0, +0x516 and +0x1028 Next-Store Follow-through V10

**Date:** 2026-12-08  
**Work order:** CONTROL/WO90234.md — IN_PROGRESS  
**Target ROM:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Pinned LST MD5:** 99635224d16ab7705445e27bf233e549  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Definition baseline:** V17 validated working XML. No definition file was changed.

## 1. Scope and governing boundary

This report continues the consumer-to-source/sink follow-through recorded in WO90234 V1/V2/V4/V9. It does not reopen completed first-reader or axis work. It follows:
- the post-processing calls made by loc_6A1B0 after sub_6A0D4;
- the C756/C956 +0x516 branch through +0x604 and the next state stores/readers;
- the Trustful 0x121C4/0x123C4 -> FFFF1028 branch, especially the previously under-followed FFFF1736 result from FFFF10CA.

All claims below are target-side RAM dataflow/state relationships. None proves physical spark, knock retard, cam phasing, torque, throttle, fuel, actuator or DTC meaning. Keep the map semantics and all engineering units raw/provisional.

## 2. loc_6A1B0 post-processing — next stores after sub_6A0D4

### 2.1 sub_6A0D4 output and its immediate consumer

sub_6A0D4 uses three separate UWORD inputs based at FFFF1054:
- +0x6E8;
- +0x72E;
- +0x732, which is the result staged by the 0x11FC4 reader at 0x6978E.

It multiplies +0x6E8 by +0x72E, calls sub_223FE, combines that result with +0x732 through the sub_21AC0 path, clamps the intermediate signed result, and stores it at FFFF1054+0x710 (PC 0x6A11E). It then evaluates the status/sentinel gates, including FFFF8613+5, FFFF99E7 bit 0, FFFF1D99+0x70 bit 5 and FFFF1D12+0x52. Depending on those gates, it either copies the current +0x710 candidate or blends it against +0x70E using the UWORD fraction/sentinel at FFFF1D12+0x52. The selected/blended UWORD is stored at FFFF1054+0x718 (PC 0x6A17A).

This is a multi-input, gated internal correction calculation, not a physical knock-retard or ignition-angle output.

### 2.2 +0x718 -> +0x71A

loc_6A1B0 conditionally calls sub_6A282 after the ROM/state gates. sub_6A282:
- reads FFFF1D12+0x52;
- if it equals 0xFFFF, selects FFFF1054+0x70E;
- otherwise selects FFFF1054+0x718;
- writes the selected UWORD to FFFF1054+0x71A (PC 0x6A2A2).

Therefore +0x718 is not terminal; +0x71A is a separate selected state stage. No physical unit or endpoint is established.

### 2.3 +0x6E8 / +0x72E -> +0x73A -> FFFF2150+0xB4C

The same loc_6A1B0 path calls sub_6A2A4. It:
- reads +0x72E and +0x6E8;
- requires both nonzero for the main calculation;
- reads ROM word 0x11722 and +0x71C;
- uses sub_21AC0 for the weighted arithmetic and clamps the result;
- stores the UWORD at FFFF1054+0x73A (PC 0x6A324).

sub_6A326 then selects between +0x732 and +0x73A under FFFF1D83+0x0A bit 2 and additional ROM/status gates, and stores the selected UWORD at FFFF2150+0xB4C (PC 0x6A35E). Its bypass branch can copy +0x732 directly to the same +0xB4C destination. loc_6A200 has a separate skip path that also copies +0x732 to +0xB4C.

These are separate state-selection routes converging on +0xB4C; they do not establish a physical actuator or timing command.

### 2.4 Separate supervisor follow-through

The caller continues through sub_6A376, sub_6A616, and related supervisor helpers. The 0x11FC4 +0x73C result is a separate lookup result and is not the +0x732 input to sub_6A0D4. Preserve the separate +0x732 and +0x73C contracts already recorded in V2/V4.

## 3. C756/C956 +0x516 branch — next stores after +0x604

### 3.1 +0x604 -> FFFF2150+0xA2C -> +0x5EE / +0x5F0

The +0x516/+0x526 correction path reaches sub_6B484, which updates FFFF1054+0x604 using the bounded +0x606 state. The next verified direct consumer at 0x6741C uses R7=FFFF1054 and reads UWORD +0x604. The selected value is bounded against other state, then:
- stored at FFFF2150+0xA2C (PC 0x67428);
- bounded against FFFF2150+0x30E and FFFF3454+0x1C;
- stored as signed UWORD at FFFF1054+0x5EE (PC 0x67448);
- separately bounded against FFFF2150+0xA2A and stored at FFFF1054+0x5F0 (PC 0x67460).

+0x5EE and +0x5F0 are distinct destinations and must not be merged.

### 3.2 +0x5EE downstream consumers

The fixed-offset listing sweep identifies these target-base uses of +0x5EE:
- sub_660F2 reads +0x5EE at 0x66180 as an input to sub_22494 / sub_21BE4 arithmetic and writes +0x4A6.
- sub_661B0 reads +0x5EE at 0x661C6. It writes U32 +0x4A8 as UWORD +0x4A6 multiplied by 128, and writes byte +0x4AC as 0x0F or 0xF0 according to the sign of +0x5EE.
- sub_66BB8 reads +0x5EE at 0x66BC6 or 0x66BDE under FFFF1D99+0x54 and FFFF1F9A+0xBA state gates. It selects between +0x5EE and +0x5E6, then writes FFFF1D12+0x5E and FFFF1054+0x5E8.
- sub_C0608 reads +0x5EE at 0xC0632 under FFFF1D99+0x40 bit 4, FFFF861A+5 bit 7/bit 1 and related gates. It compares +0x5EE with FFFF2150+0x30E and compares FFFF1054+0x5EC with FFFF1D12+0x5E, then updates GBR-relative status bits (including +0x7B / +0x8B).

Thus +0x5EE feeds both a derived numeric state path (+0x4A6 -> +0x4A8/+0x4AC) and separate status/qualification logic. Neither path proves a physical engine-control quantity.

### 3.3 +0x4A8 / +0x4AC next-stage processing

The caller at 0x660CC invokes sub_661B0 and then sub_6664A. sub_6664A reads +0x4A8 and +0x4AC under FFFF1D99+0x54 bit 7 gating. It combines +0x4A8 with additional +0x230/+0x22E/+0x317 state and signed byte coefficients, then writes further internal fields including:
- +0x4C0;
- +0x4C4;
- +0x4D4;
- +0x4B4;
- +0x4C8;
- status bytes +0x704/+0x705 and related fields.

The +0x4AC byte controls later branches/copies within this processing family. This confirms the +0x5EE result is not terminal, but the observed follow-through remains internal state processing.

### 3.4 +0x5F0 bounded negative

In the exact h'5F0 displacement search, the only access resolving to FFFF1054+0x5F0 is the store at 0x67460. The other code hits resolve against FFFF2150, not FFFF1054. No direct later read of target FFFF1054+0x5F0 was found in this fixed-displacement pass. This is a bounded direct-reference negative only; computed pointers, alternate base registers and runtime record iteration are not globally excluded.

## 4. Trustful FFFF1028 branch — FFFF1736 is not terminal

### 4.1 FFFF1028 -> FFFF10CA -> FFFF1736

The V4/V6 path remains:
- the 0x121C4/0x123C4 weighted result is staged at FFFF1028;
- sub_411FC derives FFFF1054+0x76 = FFFF10CA;
- sub_68074 reads +0x76 and stores a selected/capped UWORD at FFFF1054+0x6E2 = FFFF1736 (PC 0x680D2).

V10 corrects the prior stop boundary: FFFF1736 has two distinct direct target readers.

### 4.2 FFFF1736 reader 1 — sub_68146

Under its FFFF3615 and FFFF860B status gates, sub_68146 reads FFFF1054+0x6E2 at 0x681CC, calls sub_2319C with ROM vectors 0x12D58 / 0x128FE, and stages a derived UWORD at FFFF2150+0xB24 (PC 0x681E2). The same routine continues through bounded state calculations and writes FFFF2150+0xB40 and +0xB42 (PCs 0x682BC / 0x682C0). Its earlier gated branch separately reads FFFF1054+0x730 and contributes to its own resampling/selection calculation.

Exact-address searches for FFFF2B74 (the +0xB24 destination), FFFF2C90 (+0xB40), and FFFF2C92 (+0xB42) returned allocation records only. Do not claim global absence of indirect readers.

### 4.3 FFFF1736 reader 2 — sub_68CD0 -> +0x730

Under FFFF99F0 and FFFF1E6E status gates, sub_68CD0 reads FFFF1054+0x6E2 at 0x68D30. It combines that value with FFFF1054+0x474 and signed FFFF1054+0x10BC state; its alternate path uses FFFF2150+0xB42 and ROM vectors 0x128FE / 0x12D58. The selected result is stored at FFFF1054+0x730 (PC 0x68D62).

This is a distinct reader/calculation from sub_68146 and must remain separate.

### 4.4 +0x730 consumers and next stores

The exact h'730 search shows three direct reads with base FFFF1054 and one producer store:
- sub_680FC reads +0x730 at 0x68104, resamples through sub_2319C with ROM vectors 0x12D58 / 0x128FE, and stores UWORD +0x702 at 0x68118.
- sub_68146 reads +0x730 at 0x68168 under its separate FFFF3615 / FFFF860B gate and includes it in the branch's resampling/selection path.
- sub_68B78 reads +0x730 at 0x68B8E, calls sub_21BE4 with the query derived from U16 FFFF859C+0x10 and a ROM byte at 0x113A3, and stores U32 FFFF1054+0x720 at 0x68BB0.

The +0x702 result resolves to FFFF1756; exact-address search found only its allocation record. The +0x720 result is a U32, not a UWORD.

### 4.5 +0x720 -> +0x72A -> FFFF2150+0xB52

The same caller sequence then invokes:
- sub_68BB2, which reads U32 FFFF1054+0x720 at 0x68BC0, compares/limits it against ROM 0x12BDE / 0x12CBE and performs ROM interpolation through sub_2319C; it stores UWORD FFFF1054+0x72A at 0x68BDE or 0x68C00.
- sub_68C08, which reads UWORD +0x72A at 0x68C0E, multiplies it by ROM byte 0x97F4, and stores UWORD FFFF2150+0xB52 at 0x68C22.

Exact-address searches for FFFF177E (+0x72A) and FFFF2CA2 (+0xB52) returned allocation records only. This is a further internal state chain; no physical endpoint is established.

### 4.6 Separate +0x1028 output FFFF2742

The other direct FFFF1028 reader, sub_41194, writes a derived UWORD to FFFF2150+0x5F2 = FFFF2742. Exact-address search for FFFF2742 returned only its allocation record and annotated producer context; no direct code reader was found. Keep this as a bounded direct-reader negative, not a global no-consumer proof.

The other FFFF1028 branch through FFFF10CA -> FFFF10CC -> FFFF1630 / FFFF1632 remains as documented in V4/V6/V8. In particular, FFFF1630's +0x52C -> +0x5C4 -> +0x2E4 -> +0xA78/+0xA76 -> +0x57C chain and later event/status manager are already traced; do not repeat those completed steps. FFFF1632 remains separately unresolved at its direct-reader boundary.

## 5. Corrected graph summary

### C756/C956 correction branch

0x0C756 / 0x0C956 -> +0x51C / +0x51E -> +0x516 -> +0x524 / +0x526 -> +0x604 / +0x606 -> +0xA2C -> +0x5EE / +0x5F0

Then:
- +0x5EE -> +0x4A6 -> +0x4A8 / +0x4AC -> sub_6664A -> +0x4C0 / +0x4C4 / +0x4D4 / +0x4B4 / +0x4C8 and related status state;
- separate +0x5EE readers update FFFF1D12+0x5E / FFFF1054+0x5E8 and GBR-relative qualification bits;
- +0x5F0 remains at the bounded target-base writer-only boundary.

### Trustful FFFF1028 branch

0x121C4 / 0x123C4 -> FFFF1028 -> FFFF10CA -> FFFF1736

Then:
- +0x6E2 -> +0xB24 / +0xB40 / +0xB42 through sub_68146;
- separate +0x6E2 -> +0x730 through sub_68CD0;
- +0x730 -> +0x702, or +0x720 -> +0x72A -> FFFF2150+0xB52;
- separate FFFF10CA -> FFFF10CC -> FFFF1630 / FFFF1632;
- separate FFFF1028 -> FFFF2742, with no direct later reader found in the exact-address pass.

These are separate branches and result slots. Common upstream origin does not establish common physical meaning.

## 6. Coverage, confidence and remaining boundary

**HIGH confidence:** target RAM bases, instruction-level reads/writes, the +0x516 -> +0x604 -> +0x5EE/+0x5F0 sequence, the two +0x6E2 reader contexts, and the +0x730 -> +0x720 -> +0x72A -> +B52 sequence.

**Bounded negatives only:** FFFF1054+0x5F0, FFFF1756, FFFF2B74, FFFF2C90, FFFF2C92, FFFF177E, FFFF2CA2 and FFFF2742 have no later direct code read in the exact-address checks described above. Do not upgrade any of these to a global absence claim.

**UNRESOLVED:** physical meaning and units for every listed RAM state; indirect/computed-pointer or callback reads beyond the exact/direct displacement boundaries; downstream use of the new +B24/+B40/+B42/+702/+B52 outputs if a concrete reader is later found; FFFF1632's later consumer; and the wider physical sink closure of all fourteen surfaces.

**No-definition-change:** no XML, ROM, LST, A2L, workbook, catalogue, Findings/index or tooling file was changed. V17 remains the validated working XML baseline. No engineering units or physical categories were promoted.

**Lifecycle:** this closes bounded next-store segments only. WO90234 remains IN_PROGRESS.

# WO90330 — EL19A 0x0E934 cross-architecture semantic adjudication

**Disposition:** BOUNDED COMPLETE — RECORD_ONLY; no EL19A physical identity established.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N / SH7058 / big-endian.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Target listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Executive result

The target contract and the donor declarations do not establish an EL19A atmospheric-pressure, engine-air-load, or knock-control identity for `0x0E934`. Existing target evidence is stronger and more precise than the hypothesis text originally stated: the lookup receives the **full UWORD** at `FFFFA338`, not merely its high byte, and stores its result at `FFFF2718`. No post-write semantic consumer or physical actuator endpoint has been established.

The proposed M4R names in the WO hypothesis are not exact characteristic identifiers in the pinned M4R-712/M4R-746 A2Ls. Source-specific near-matches exist, but their roles and dimensions differ from the target object. The V6 `mTHPAMB` is a real pressure-correction candidate, but it is a V6 SH7058RFCC A2L declaration, not a V4Y713 declaration, and remains NOT ESTABLISHED as an EL19A counterpart.

## 1. EL19A target contract reused

Reused `FINDINGS/records/FND-000008.md`, `FINDINGS/reconciliations/REC-000008.md`, and `CONTROL/WO65127.md`. No target disassembly was repeated.

| Property | Verified target evidence |
|---|---|
| Object | `0x0E934–0x0E943`, 16×1 UBYTE |
| Axis | Explicit 16×1 UBYTE axis at `0x0E082`; raw byte domain, recorded as 0–255 with a non-decreasing/plateau region |
| Reader | `sub_22F28` → `sub_233CC` → `sub_231C8`; lookup call at `0x3A1AA` |
| Query | `UWORD[FFFFA338]` loaded at `0x3A06A`; delay-slot `mov r0,r6` at `0x3A074` passes the full word to `sub_3A178`; `extu.w` at `0x3A190` confirms UWORD handling |
| Result | Byte store at `0x3A1B4`: `FFFF2150 + 0x5C8 = FFFF2718` |
| First consumer | No post-write semantic consumer established in the bounded trace; downstream physical effect unresolved |

**Correction preserved:** older descriptions of a high-byte query and output at `FFFF86EF` are incorrect. `FFFF86EF` is not the E934 output. The prior V6 raw-versus-converted-axis range “contradiction” was withdrawn in REC-000008 and is not reused here.

## 2. M4R source-specific declarations

Pinned M4R A2Ls:

- M4R-712: `EVIDENCE/renault new/m4r/m4r_2/RD96C000_INV.A2L`; SHA-256 `46d3b72236c23df8b49da74d399d0c75e52abb7f9c4ae57e66d4073262dedb8c`.
- M4R-746: `EVIDENCE/renault new/m4r/RD9A0200_INV.A2L`; SHA-256 `bc75cb58146b52508ddad08726b5007975713df193877a338553af391ce3833d`.

The exact proposed name `Ctp_eal_l_ti_i_cor_lpg` was not found in either pinned file. M4R-712 does declare the near-name `Ctp_eal_l_ti_i_cor_lean_lpg` at `0xA00271B0`: a 20-point CURVE using `REC_A1CUR_20_u1_u2), with `Ctb_eal` as its axis reference and `Vxx_eal` as the engine-air-load measurement (M4R-712 A2L RAM address `0xD0002ED2)). The A2L description calls it a corrective factor depending on engine air load. This is not the target's 16-point curve/query contract; no target equivalence follows from the shared broad concept of engine load.

The exact proposed name `Ctp_eal_ol_knk_iga_cor_fac` was not found in either M4R file. The source-specific knock declarations differ:

- M4R-712 declares `Cmp_mat_n_ol_knk_iga_cor`, a MAP using `REC_A1MAP_20_u1_u2_u2`, with `Ctb_mat` and `Ctb_n` axes and output observable `Vxx_ol_knk_iga_cor`. It is a two-dimensional temperature/speed-domain map, not a 1D `EAL` curve.
- M4R-746 declares `Cmp_n_eal_ol_knk_iga_cor`, a MAP for preventive knock correction versus engine speed and air load, associated with function `CbIgnLim_Pknkcxx` and axes `Ctb_n` / `Ctb_eal`. This is a real M4R knock-control reference, but it is two-dimensional and is not the exact candidate name stated in the WO.

M4R-712 and M4R-746 are related versions and are not independent votes. The A2L declarations establish calibration and signal relationships, not runtime instruction-level consumption or final actuator writes. The previously published function/signal map is a curated subset; it should not be mistaken for an exhaustive index of every A2L characteristic.

## 3. V6 and V4Y713 identity reconciliation

The V6 A2L `EVIDENCE/64811000p2_m.a2l` (SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`) declares `mTHPAMB` as a 16-point UBYTE pressure-correction curve, axis `mLHPAMB` (UBYTE COM_AXIS, `COMP_0054`, 20 mV/count), in function `KF7-313C.1[36]`. This is a real V6 A2L declaration, but its link to EL19A remains **NOT ESTABLISHED** under FND-000008/REC-000008. The V6 donor's converted engineering axis must not be compared directly with EL19A's raw axis without an independently verified target conversion.

The proposed attribution of `mTHPAMB` to the V4Y713 A2L is not supported by source identity. The pinned V4Y713 source `upload/4y713/64601000_m3.a2l` (version `7V4Y9VE9`, SH7058FCC, blob `10c31082eb13e9582fd80f4a34f3ea39c6b49efb`) does not contain an exact `mTHPAMB` declaration in the source-string check. The available S19 images were identified by WO90323's donor reconciliation as version `7V4YHZEB2`, matching the V6 A2L rather than V4Y713 `7V4Y9VE9`; they are therefore not a verified calibration image for the V4Y713 A2L. No V4Y713 payload identity can be asserted from those images.

## 4. Candidate dispositions

| Candidate claim | Disposition | Reason |
|---|---|---|
| EL19A `0x0E934` = atmospheric-pressure correction | **WEAKENED / NOT ESTABLISHED** | V6 `mTHPAMB` has a pressure-related declared function, but target query/axis conversion and downstream role are not equivalent or proven; no EL19A physical endpoint |
| V4Y713 `mTHPAMB` exact counterpart | **REJECTED AS SOURCE ATTRIBUTION** | `mTHPAMB` is not an exact symbol in the pinned V4Y713 A2L; available S19 version matches V6, not V4Y713 |
| M4R-712 `Ctp_eal_l_ti_i_cor_lpg` | **REJECTED AS EXACT SYMBOL; WEAKENED AS FUNCTIONAL ANALOGUE** | Exact name absent; near-name 20-point air-load correction curve uses `Ctb_eal`/`Vxx_eal`, unlike target 16-point UBYTE curve indexed by full `UWORD[FFFFA338]` |
| M4R knock candidate `Ctp_eal_ol_knk_iga_cor_fac` | **REJECTED AS EXACT SYMBOL** | Exact name absent from both A2Ls |
| M4R-712 `Cmp_mat_n_ol_knk_iga_cor` | **WEAKENED / NOT EQUIVALENT** | Actual 2D MAP on manifold temperature × speed; not target 1D curve |
| M4R-746 `Cmp_n_eal_ol_knk_iga_cor` | **SUPPORTED AS A DONOR-ONLY KNOCK-CONTROL REFERENCE; NOT AN EL19A MATCH** | Actual preventive-knock correction map vs speed × air load; 2D map in `CbIgnLim_Pknkcxx`; target lookup's query, axis and output chain do not establish this role |

The Blue-sky hypothesis scores quoted in the original WO (`0.994794`, `0.991230`) could not be reproduced from a matching exploratory XML/sidecar in the current `main` tree during this bounded pass. They are therefore retained as provenance-unverified ranking metadata, not evidence of semantic equivalence.

## 5. Unresolved boundaries and what this does not prove

- Physical units and source of the full `FFFFA338` query are not resolved by this adjudication.
- No target-side post-write semantic consumer or actuator/sensor endpoint is established for `FFFF2718`.
- M4R A2L function associations do not prove actual runtime execution order, table selection, interpolation consumers, or coil/injector/actuator peripheral writes.
- M4R-712/M4R-746 declarations are correlated family variants, not independent confirmations.
- No EMS3110 instruction-level path was analyzed here; this work is strictly A2L declaration comparison.

## 6. Evidence disposition and changes

**RECORD_ONLY.** FND-000008 and REC-000008 remain authoritative. No finding/inventory/XML/ROM/LST/A2L/ULP/S19 changes; no donor-to-target name, scale, axis, or address transfer. No target-side semantic promotion is authorized.

### Source anchors
- `FINDINGS/records/FND-000008.md` and `FINDINGS/reconciliations/REC-000008.md`.
- `CONTROL/WO65127.md` — exact E934 query/destination correction.
- `CONTROL/WO65139.md` — V6 `mTHPAMB` A2L declaration and withdrawal of raw-versus-converted range contradiction.
- `EVIDENCE/EMS3110_M4R_FUNCTION_SIGNAL_MAP_V1.tsv` — M4R-746 preventive-knock map and M4R-712 signal/axis observations.
- `EVIDENCE/V4Y713_JUKE_M4R_FIVE_A2L_DONOR_RECONCILIATION_V1.md` — exact A2L/S19 source pairing.

# WO90233 Fuel / MAF / Injector Dependency Checkpoint V2

Date: 2026-12-08
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Current XML baseline: V17 (validated); no XML changes made

## 1. Purpose and correction over V1

V2 extends V1 with the downstream reader of the sub_5425C per-channel result, the exact four-channel index contract, the separate consumer path that actually supplies sub_4A784's injector-timer buffer, and a re-check of the FFFF1C9C writer boundary.

**Correction to V1's combined path wording:** the fact that sub_5425C and sub_4A784 are called in the same four-channel loop does not establish that FFFF1D66 is an input to sub_4A784. The writer/reader evidence instead establishes FFFF1D66 -> FFFF1054+0x574 state. sub_4A784 reads a separate array at FFFF1D12+0x5C+2*channel (FFFF1D6E for channel 0) before producing FFFF1276. No direct edge from FFFF1D66 or +0x574 to that timer buffer is established in this checkpoint.

## 2. U16[FFFF8494] and U16[FFFF1C9A] into sub_5425C

sub_5425C at 0x5425C reads U16[FFFF1C78+0x22] = FFFF1C9A and U8[FFFF1054+0x41D] = FFFF1471. The byte at +0x41D is refreshed conditionally from ROM byte 0x8C95 under FFFF1F9A and FFFF1D7C gate state (0x5427C–0x542A4); alternate branches can set 0x80 or retain the prior byte. It is not an established K calibration.

At 0x542A6–0x542C0, bit 0 of U8[FFFF8613+2] selects the UWORD factor: when set, U16[FFFF8494] is read; otherwise U16[FFFF1000+0x24] = FFFF1024 is used. FFFF1C9A is multiplied by FFFF1471, passed through sub_223FC, multiplied by the selected UWORD, fixed-point shifted and saturated. At 0x5430A the result is stored at FFFF1D12+0x54+2*channel = FFFF1D66+2*channel.

The four-channel parent at 0x4ACF4–0x4AD3A calls sub_5425C once for each channel 0..3. sub_220C0 with R0=1 returns a one-hot channel mask (1, 2, 4, 8); the parent separately passes the numeric channel index in R4. This distinction is important: sub_4B498 forms its own two-byte offset from R4, not from the one-hot mask.

## 3. Confirmed FFFF1D66 reader and +0x574 state path

sub_4B498 at 0x4B498 is called in the same parent channel loop after sub_4A784. Its entry moves R4 (the numeric channel index) to R6, zero-extends it into R14 at 0x4B4B4, then shifts R14 left once at 0x4B4B8. Therefore R14 = 2*channel.

At 0x4B558–0x4B55E it loads base FFFF1D12, adds 0x54, and reads U16[FFFF1D12+0x54+2*channel] — exactly the word written by sub_5425C. At 0x4B562–0x4B566 it loads base FFFF1054, adds 0x574, and stores that word at U16[FFFF1054+0x574+2*channel]. This is a confirmed direct indexed copy for all four channels.

sub_541A0 at 0x541A0 later iterates channels 0..3, forms each channel's two-byte offset, and conditionally processes +0x574. Under its flag path it reads U16[FFFF1054+0x574+2*channel], multiplies by U8[0x86AC], applies fixed-point conversion/rounding, and writes the adjusted UWORD back to the same +0x574 slot (0x541FE–0x5422E). Its alternate branch reads U16[FFFF1CA8+0x54+2*channel] and copies that source into +0x574 (0x54230–0x5423C). The route is an internal per-channel state/feedback branch; no terminal hardware compare consumer of +0x574 is proven here.

Bounded search note: the positive indexed reader above demonstrates why literal address-name searches are insufficient. The current direct +0x574 reader/mutator identified is sub_541A0; this is not a proof that no other indirect consumers exist.

## 4. Separate per-channel path into the injector timer buffer

sub_4A784 at 0x4A784 does not read FFFF1D12+0x54. It calculates its per-channel value from separate state, including bytes at FFFF1054+0x1F3 and +0x1F8, UWORD state around +0x148/+0x2FA/+0x22A, and U16[FFFF1D12+0x5C+2*channel]. The latter is FFFF1D6E for channel 0. At 0x4A836–0x4A856 it combines/clamps the value and writes U16[FFFF1054+0x21A+2*channel] (FFFF126E+2*channel).

sub_543CC at 0x543CC then shapes that value using the four UWORD coefficients at ROM 0x093DA–0x093E1 and writes U16[FFFF1054+0x222+2*channel] (FFFF1276+2*channel) at the sub_4A784 continuation (0x4A85A–0x4A866).

sub_4A876 passes R5 = FFFF1054+0x222 to sub_28794 at 0x4A8B2. sub_28794 consumes the four-word buffer and programs ATUII DCNT8x timer compare state. This confirms the timer-command branch from the +0x5C/+0x1F3/+0x1F8 and related channel inputs through +0x21A -> sub_543CC -> +0x222 -> sub_28794. It does not establish milliseconds, fuel mass or a MAF conversion.

**No direct dependency is established here from sub_5425C's FFFF1D66 output to sub_4A784's FFFF1D6E input or the FFFF1276 timer buffer.** The call order and common channel loop are execution context, not data-flow proof.

## 5. ADC0 -> FFFF1D04 remains a separate timer-offset input

Reuse the ADC producer trace already recorded in WO90228 V11 and WO90233 V1: SH7058 ADDR0 / U16[FFFFF800] -> U16[FFFF17BA] -> U8[FFFF858A] = U8(U16(ADDR0)>>7) -> snapshot U8[FFFF852A] -> callback staging at FFFF1D6E -> 0x6A-byte structure copy -> U16[FFFF1D04]. No WO90228 files were changed.

sub_28794 reads U16[FFFF1D04] in its gated timer-offset/compare branch. For the per-channel buffer caller, the ADC-derived value is compared against each supplied UWORD and subtracted with a floor at zero before fixed conversion and addition to the timer compare. A separate sub_4D33C caller scales FFFF1D04 using ROM UWORD 0x9796, writes four values at FFFF1990+0x220..+0x226, and calls sub_28794 with that buffer. This establishes timer scheduling influence, not an ADC pin's external sensor identity.

ADC0 is not demonstrated to be the MAF sensor, battery voltage or injector dead-time axis. Keep this source separate from both the FFFF1D66/+0x574 state branch and the FFFF1D6E/+0x222 timer-buffer branch.

## 6. FFFF1C9C -> FFFF1C9A producer chain rechecked

sub_4E0E4 starts at PC 0x4E0E4. It is distinct from the preceding sub_4E076 tail at 0x4E0D8–0x4E0E2, whose delayed store writes FFFF1054+0x4F4. Do not attribute that prior tail's store to sub_4E0E4.

sub_4E0E4 selects its source as follows:
- If ROM byte 0x8CD6 bit 0 is set, read U8[FFFF84D4+0x32] = FFFF8506, zero-extend and shift left seven (multiply by 128) at 0x4E114–0x4E124.
- Otherwise, inspect ROM byte 0x87B3 bit 1. The target uses `TST #2` followed by `BT` at 0x4E0F0–0x4E0F2: if bit 1 is **clear**, it branches to 0x4E0FA and reads U16[FFFFA378+0xF40]; if bit 1 is **set**, it falls through to 0x4E0F4–0x4E0F8 and reads U16[0x92F2]. This corrects the polarity reversed in the initial V2 wording.
- All branches are clamped to 0x1000..0x6000 at 0x4E126–0x4E13A.

At 0x4E13C–0x4E142 the routine sets base FFFF1C78 and offset 0x24, then returns with a delayed UWORD store at 0x4E142: U16[FFFF1C78+0x24] = U16[FFFF1C9C]. Thus FFFF1C9C does have a confirmed target writer. The physical identity/units of FFFF8506, ROM 0x92F2 and FFFFA378+0xF40 remain unresolved.

sub_4E034 forms a 32-bit candidate from U32[FFFF1054+0x2BC] + 0x4000 + U16[FFFF1C8C] + U16[FFFF1054+0x2A6]. It upper-caps the positive candidate at 0xFFFF and substitutes IVE CT1 (stored as UWORD 0xFFFF) when the candidate tests negative, then writes U16[FFFF1C9E] at 0x4E070. sub_4E076 uses the FFFF1C9C state and a gated query derived from U32[FFFF2118+8] to reach ROM pointers 0x10E8A and 0xFAA2 through sub_22F54, then stores its bounded result at FFFF1054+0x4F4. The producer and physical meaning of those input domains remain open.

loc_4E144 at 0x4E144 combines U16[FFFF1C9E] with U16[FFFF1054+0x4F4], saturates the sum, multiplies it by U16[FFFF1C9C], and applies the fixed shifts. A gated correction uses ROM byte 0x83DC; further gates/limits include FFFF1C76, FFFF1C70, FFFF99F0, FFFF1D80 and ROM UWORD 0x8D3A. It writes FFFF1054+0x514 and final U16[FFFF1C9A] at 0x4E1F8.

Other consumer branches of FFFF1C9A include sub_478D4 at 0x478DC (per-channel calculation into FFFF1054+0x544+2*channel), sub_706B6 at 0x706C4 (with U16[FFFF8494], further state written at +0x53C then processed by sub_70620), sub_4AE58 (with U16[FFFF1054+0x2F2], selected factor FFFF8494/FFFF1024 and output +0x2F0), and sub_5425C. FFFF1C9C is also read by sub_43D5C and in the bounded comparison path at sub_4DDEC@0x4DB62. These are distinct consumers; their internal outputs are not assigned physical units here.

## 7. U16[FFFF8494] is a refreshed shadow, not a proven calibration scalar

sub_20DCE shifts the previous U16[FFFF8494] to U16[FFFF8498], then copies U16[FFFF8496] into U16[FFFF8494]. FFFF8496 is produced by the A552 lookup path using runtime query inputs and ROM map/lookup data already documented in V1. Thus the sub_5425C path consumes a periodic snapshot of an A552-derived UWORD when the selector chooses that branch; it is not an independent constant or proven K-multiplier.

## 8. MAF candidate remains disconnected from ADC0 and timer offsets

OBD PID 0x10 response handling uses U16[FFFF84A8] and applies ROM byte 0x8438 (0x5C) in the serialized value. Its writer at 0x3716C is part of a separate derived path using FFFF182C, FFFF1CA8+0x2C (FFFF1CD4), helper/lookup results and ROM constant 0x96A0. The physical producer of FFFF1CD4 and the engineering domain of FFFF84A8 remain unresolved. No edge from ADC0 -> FFFF1D04 to this FFFF84A8 producer is established.

The 0x0F712/0x10F8A lookup candidates are reached on a separate path using U16[FFFF33EA], which is the copied PID 0x4C field in this target context. This is not proof of a MAF voltage-to-flow table. Preserve the table regions as raw/provisional until a target MAF input and downstream air-mass/fuel consumer are proved.

## 9. Outcome matrix

| Question | Current disposition |
|---|---|
| MAF voltage/frequency-to-flow or air-mass transfer | NOT ESTABLISHED. FFFF84A8 is used by PID 0x10 response but its physical source/domain remain open; ADC0/FFFF1D04 is timer-offset-related. |
| Base fuel quantity / target AFR / enrichment | NOT ESTABLISHED. The timer-command buffer is proven, but the FFFF1D66 state branch is separate and neither has a proven fuel-mass or AFR unit. |
| K multiplier | NOT ESTABLISHED. FFFF8494 is an A552-derived periodic shadow; FFFF1471 is a dynamic byte factor. Neither is proven as a K calibration. |
| Injector battery-voltage dead-time / latency | NOT ESTABLISHED. ADC0-derived FFFF1D04 affects timer compare scheduling, but external sensor identity and units are unknown. |

## 10. Coverage boundaries and next work

- Four-channel FFFF1D66 -> +0x574 copy and sub_541A0 feedback are positive traces; no terminal hardware consumer of +0x574 was established.
- The separate FFFF1D6E -> +0x21A -> +0x222 -> sub_28794 path is positively established as a timer command, but its time/fuel interpretation remains unproven.
- ADC0 -> FFFF1D04 -> sub_28794 is positively established as a gated timer offset; external analog net and units remain unresolved.
- FFFF1C9C's writer is now confirmed; FFFF8506 and alternate 0x92F2 / FFFFA378+0xF40 semantics remain unresolved. FFFF1C9E inputs remain open.
- FFFF84A8's producer dependencies and the relation to any physical MAF input remain open.
- No global absence claim is made. Do not close WO90233 on the basis of these bounded branches.

No XML, ROM, LST or A2L files were changed. Existing V1 evidence remains archived; this V2 is the more precise consumer/branch checkpoint and explicitly supersedes the V1 combined-flow shorthand described in Section 1. WO90233 remains IN_PROGRESS.
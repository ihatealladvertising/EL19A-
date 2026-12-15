# WO90233 Fuel / MAF / Injector Dependency Checkpoint V4

Date: 2026-12-08
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17; unchanged

## 1. Purpose and evidence posture

V4 follows the actual per-channel buffer builder backward from FFFF1276 and reconciles the upstream inputs against the pinned listing. It also resolves the copy relationship behind FFFF1CD4, which is consumed by the calculated PID 0x10 output path.

This is an additive, record-only checkpoint. It does not assign physical units to the timer values, does not establish a MAF sensor transfer, and does not promote injector K, dead-time, base fuel, AFR or lambda semantics. No XML, ROM, LST, A2L, tool or calibration disposition was changed.

## 2. Four-channel caller contract

The relevant loop is 0x4ACF4–0x4AD3A. It iterates the numeric channel index ch = 0..3 and separately obtains a one-hot channel mask.

The target instruction ordering is:

| PC | Call / delay-slot effect |
|---|---|
| 0x4AD00–0x4AD08 | sub_220C0 creates the one-hot mask; it is retained in R14 |
| 0x4AD0A / 0x4AD0C | sub_4B3AA receives the one-hot mask in R4 |
| 0x4AD10 / 0x4AD12 | sub_5425C receives numeric ch in R4 and mask in R5 |
| 0x4AD16 / 0x4AD18 | sub_4A912 receives numeric ch in R4 and mask in R5 |
| 0x4AD1A / 0x4AD1C | sub_4765C receives numeric ch in R4 and mask in R5 |
| 0x4AD1E / 0x4AD20 | sub_4A9C8 receives numeric ch in R4 |
| 0x4AD22 / 0x4AD24 | sub_4A3C4 receives numeric ch in R4 |
| 0x4AD28 / 0x4AD2A | sub_4A784 receives numeric ch in R4 and one-hot mask in R5 |
| 0x4AD32 / 0x4AD34 | sub_4B498 receives numeric ch in R4 and mask in R5 |
| 0x4AD3A | sub_4A876 passes the resulting FFFF1276 array to sub_28794 |

The common loop and call order are not themselves proof of dataflow. The input/output relationships below come from the individual routine instructions and effective addresses.

## 3. Exact inputs and operation of sub_4A784

At 0x4A790–0x4A792, sub_4A784 establishes GBR = FFFF1054. R4 is the numeric channel index; R5 is the one-hot mask and is copied to R14.

### 3.1 Channel enable and path gate

- At 0x4A79A, the routine reads UBYTE FFFF100E. If the current one-hot channel bit is not set, it takes the zero-input branch.
- At 0x4A7A4–0x4A7AA, it tests bit 4 of UBYTE FFFF8618. If clear, it also takes the zero-input branch.
- The zero-input branch writes zero to the current channel slot at FFFF1054+0x21A+2*ch, then still calls sub_543CC and stores its shaped result to FFFF1054+0x222+2*ch.
- The active arithmetic branch is reached only when the channel bit in FFFF100E is set and FFFF8618.bit4 is set.

### 3.2 Shared byte inputs and signed direction adjustment

The active path reads these fields from the FFFF1054 block:

- FFFF124C = FFFF1054+0x1F8, UBYTE, read at 0x4A7B2. The offset is formed as 0x7E << 2. No source writer for this byte is established in this checkpoint.
- FFFF1247 = FFFF1054+0x1F3, UBYTE, read at 0x4A7B8. The routine multiplies it by FFFF124C and sends the product through sub_223FE. Its producer is traced in §4.
- FFFF12F8 = FFFF1054+0x2A4, UBYTE, read at 0x4A7D8. FFFF1DD2.bit7 selects whether this byte is subtracted from or added to the preceding calculated value. The result is floored at zero. Its producer and sign-state update are traced in §5.

FFFF124C, FFFF1247 and FFFF12F8 are shared fields read by each channel invocation; they are not four-element arrays indexed by ch.

### 3.3 Channel-indexed signed word and scale word

- At 0x4A7FC–0x4A806, the routine forms FFFF1054+0x148 and reads the word at offset 2*ch. This is U16[FFFF119C+2*ch]. The SH-2 mov.w loads it sign-extended; it is multiplied by the adjusted intermediate. It is therefore a signed channel-indexed term in this calculation, not a proven base-pulsewidth value.
- At 0x4A81E–0x4A82E, the routine reads U16[FFFF1054+0x2FA] = U16[FFFF134E], multiplies it by the preceding result, shifts and caps the value.
- At 0x4A7EE–0x4A7FA, it reads UBYTE FFFF1054+0x22A = FFFF127E. If the current one-hot channel bit is selected by this byte, the routine adds 0x32 to the preceding term; otherwise it adds zero. sub_4A3C4, called immediately before sub_4A784, reads and modifies this channel-bit state.

The producer of U16[FFFF119C+2*ch] remains unresolved. The V12 WO90228 carry-forward note that attributes FFFF119C..FFFF11A2 to sub_5425C is not supported by the decoded body at 0x5425C–0x54388: that routine's relevant stores are FFFF1D12+0x54+2*ch (FFFF1D66+2*ch) and FFFF1054+0x574+2*ch. This is a bounded correction to the attribution, not a global negative for computed, alias or copy-based writers of FFFF119C.

### 3.4 Shared ADC-derived term and output

At 0x4A836–0x4A83A the code explicitly loads U16[FFFF1D12+0x5C] = U16[FFFF1D6E]. There is no channel-index addition in this address calculation. Therefore the same fixed FFFF1D6E word is added for each channel; it is not U16[FFFF1D6E+2*ch].

This corrects V2's shorthand that described the timer input as FFFF1D6E+2*channel. The ADC0-derived producer chain into FFFF1D6E, then its structure-copy mirror FFFF1D04, remains the separate WO90228 V11 path. Its board signal and physical units remain unknown.

After clamping, sub_4A784 writes U16[FFFF1054+0x21A+2*ch] = FFFF126E+2*ch at 0x4A856. It then calls sub_543CC at 0x4A85E; sub_543CC uses the four UWORD coefficients at ROM 0x093DA–0x093E1 and its return is stored at U16[FFFF1054+0x222+2*ch] = FFFF1276+2*ch at 0x4A866. sub_4A876 passes FFFF1276 to sub_28794, which programs the ATUII DCNT8x timer compare state.

The timer-command route is structurally confirmed. No milliseconds, fuel mass, air mass, target AFR, injector flow or K unit follows from this arithmetic alone.

## 4. Producer of FFFF1247: sub_4A9C8

sub_4A9C8 is called from the four-channel loop at 0x4AD1E, with the numeric channel index in R4.

The routine:
1. Reads UBYTE FFFF859C and uses it to index the ROM byte sequence beginning at 0x14E08; it reads the paired sequence entry at the same query plus one.
2. Forms a signed difference using the channel index in R4 and the returned byte.
3. Uses FFFF8613.bit0 to choose between the word-pair differences U16[FFFF8494] - U16[FFFF8498] or U16[FFFF1024] - U16[FFFF104E].
4. Compares that difference against U8[0x8E5E] << 8 and selects one of the ROM byte sequences based at 0xE868 or 0xE870, indexed by the signed difference.
5. Writes the selected UBYTE to FFFF1054+0x1F3 = FFFF1247 in the RTS delay slot at 0x4AA32.

This establishes the direct producer and dependencies of FFFF1247. The physical domain of FFFF859C and the semantics of the ROM byte sequences remain unresolved. No temperature, RPM, airflow or fuel label is assigned to this byte.

## 5. Producer and polarity state for FFFF12F8: sub_4B3AA

sub_4B3AA is called at 0x4AD0A before sub_4A784; the BSR delay slot passes the one-hot channel mask in R4.

The routine computes a candidate byte from mode/state gates. The relevant paths inspect FFFF1DF0, FFFF1DD2, channel/status masks in FFFF1054+0x1A1 and +0x1A0, FFFF1DD2.bit7, FFFF860B.bit3 and UBYTE FFFF84E4. Depending on those gates, the candidate is selected from ROM byte 0x88F8 or from a bounded lookup path using ROM data at 0xE21A / 0xEA8C. This is a target-side conditional lookup and status path; the input field identities and units are not physically named.

At 0x4B444–0x4B460 the candidate is compared to 0xC0. The routine stores the magnitude of the difference in FFFF1054+0x2A4 = FFFF12F8 at 0x4B466 and records the direction in FFFF1DD2.bit7:
- bit7 clear when the candidate is below 0xC0; sub_4A784 subtracts the magnitude;
- bit7 set when the candidate is at or above 0xC0; sub_4A784 adds the magnitude.

The software relationship is exact. The physical meaning of the candidate, reference 0xC0 and resulting offset remains unresolved.

## 6. FFFF1CD4 is a copied image of FFFF1D3E

The PID 0x10 calculated-output routine sub_3709C reads U16[FFFF1CA8+0x2C] = FFFF1CD4 on the target branch selected by ROM byte 0x8B60 = 0x01. The earlier branch-analysis correction remains in force: the BF/S delay-slot instruction at 0x370B8 reads FFFF1840 before branch resolution, and the taken path at 0x370F0 consumes that value.

The FFFF1CD4 field is populated by the 0x6A-byte structure copy at sub_20DCE / PC 0x21234:
- source base: FFFF1D12;
- destination base: FFFF1CA8;
- length: 0x6A bytes;
- source offset +0x2C: FFFF1D3E;
- destination offset +0x2C: FFFF1CD4.

Thus FFFF1CD4 is a snapshot copy of U16[FFFF1D3E], not an independently computed quantity. The upstream producer/meaning of FFFF1D3E remains open; the pinned RAM xref has indexed reads of that word but no direct write row.

The PID 0x10 path remains a diagnostic response calculation. The target does not establish that FFFF1D3E or FFFF1CD4 is a physical MAF sensor signal, nor that the PID reporting conversion is a sensor transfer function.

## 7. Remaining exact input boundaries

| Input | Confirmed role in this checkpoint | Remaining boundary |
|---|---|---|
| FFFF124C | Shared UBYTE multiplicand at sub_4A784@0x4A7B2 | Producer not established |
| FFFF119C+2*ch | Sign-extended, channel-indexed UWORD multiplier at sub_4A784@0x4A806 | Producer not established; V12 sub_5425C attribution unsupported by its decoded stores |
| FFFF134E | Shared UWORD multiplier at sub_4A784@0x4A820 | Reuse WO90228 V21: produced by the 0x0F072/0x0F082 callback branch; physical units unknown |
| FFFF127E | Shared channel-bit selector read at sub_4A784@0x4A7F2 | sub_4A3C4 modifies it; its broader state semantics remain unresolved |
| FFFF1D6E | Fixed/shared UWORD added at sub_4A784@0x4A83A | ADC0-derived timer-offset chain; external input and units unresolved |
| FFFF1D3E | Source word copied to FFFF1CD4 | Upstream writer and physical domain unresolved |
| FFFF1822 | Comparator/reference word in sub_3709C | Producer/selector and physical domain unresolved |
| FFFF1310 | U32 additive term in sub_4E034 | Producer and domain unresolved |
| FFFF184C / FFFF848E | Query to 0x0FEE0; rate-compensated producer already closed in WO65310 | Physical domain and units unresolved |

## 8. Calibration disposition and continuation

- Keep 0x093DA as the four-word shaping coefficient block; do not attach a timebase or milliseconds.
- Keep 0x0FEE0 and the PID 0x10 source path generic/provisional. A calculated PID 0x10 response is not evidence of a connected physical MAF sensor transfer.
- Keep FFFF1D66/+0x574 separate from FFFF119C/+0x148 and the FFFF126E/FFFF1276 timer path. Same-loop sequencing is not a data-dependency proof.
- Keep the ADC0 -> FFFF1D6E / FFFF1D04 path separate from PID 0x10 until a target input net and unit are established.
- Injector K, injector dead-time/battery compensation, base fuel quantity and target AFR/lambda remain NOT ESTABLISHED.
- V17 remains the current XML baseline. No XML change or semantic promotion is proposed by V4.

Next exact work:
1. Find a target-backed producer or stop boundary for FFFF124C and the four FFFF119C+2*ch values, including any computed or copy-based writes; do not reuse the unsupported V12 writer attribution.
2. Trace the producer of FFFF1D3E to establish whether the copied FFFF1CD4 input to PID 0x10 is a model input, state or other internal quantity.
3. Resolve FFFF1822 and FFFF1310 only through concrete writers/queries; do not infer semantics from the PID serializer or neighboring addresses.
4. Continue searching for a target-proven physical MAF input and a terminal air-mass/fuel-mass consumer. Preserve all current unresolved semantic boundaries.

V4 is an additive bounded checkpoint. WO90233 remains IN_PROGRESS; no global no-producer or no-MAF-sensor conclusion is claimed.

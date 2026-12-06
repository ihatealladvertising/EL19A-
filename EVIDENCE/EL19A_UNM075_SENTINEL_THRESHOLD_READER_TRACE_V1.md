# UNM_075 — changed byte is the high byte of a UWORD sentinel threshold

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Corrected width and value

UNM_075 is the changed byte at 0x092DC (target 0xFF, donor 0x00). The code reads a UWORD at 0x092DC. Target bytes 0x092DC–0x092DD are FF FF, so U16[0x092DC] = 0xFFFF. The adjacent low byte 0x092DD is unchanged; the donor word is therefore 0x00FF.

## Actual reader and callsites

The inventory's second reader attribution to sub_5AD0E is incorrect. off_5AD54 is a pointer literal containing 0x000092DC, loaded at 0x5ACA4. The actual ROM data read is 0x5ACA8 in sub_5AACA: mov.w @r2,r5 reads U16[0x092DC].

sub_5AACA is called from the parent routine at 0x5BF40 and again at 0x5BF60. sub_5AD0E is called separately at 0x5BF4C; it does not read ROM 0x092DC.

## Threshold behavior and first consumers

sub_5AACA sets GBR to FFFF1D12 and compares U16[FFFF1D18] against the ROM UWORD threshold. On the enabled threshold path, if the RAM value is at least the threshold, the routine subtracts the threshold; otherwise it produces zero. It stores the result back to U16[FFFF1D18] at 0x5ACC2. If the result is zero, it clears bit 4 in byte FFFF1DCA at 0x5ACC8.

With target threshold 0xFFFF, every possible UWORD input produces zero: inputs below 0xFFFF take the zero branch, and input 0xFFFF subtracts to zero. The target therefore disables the positive-remainder behavior that the donor threshold 0x00FF permits for inputs at or above 0x00FF. This conclusion applies to the enabled path; earlier gates can bypass the threshold read.

The downstream sub_5AD0E reads U16[FFFF1D18] and updates bit 3 of FFFF1DB6: zero clears the bit, nonzero sets it (store at 0x5AD22). It is a RAM-state consumer, not a second ROM reader.

The threshold path is gated by FFFF34D0.bit6, U8[8CCC].bit1, FFFF1D86.bit3 and FFFF1E1E.bit5. No physical unit or cadence is inferred.

## Disposition

Correct the inventory to one actual ROM reader at 0x5ACA8, with two caller sites at 0x5BF40 and 0x5BF60. Treat 0x092DC–0x092DD as a UWORD sentinel threshold (target FFFF, donor 00FF), not an independent UBYTE flag. Keep raw; no XML change.

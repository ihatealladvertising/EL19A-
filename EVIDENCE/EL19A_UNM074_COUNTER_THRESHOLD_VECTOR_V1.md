# UNM_074 — changed byte is part of a three-UWORD counter-threshold vector

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Corrected object width and full vector

UNM_074 marks byte 0x0928B (target 0x58, EL13A donor 0xBC). It is not read as an independent UBYTE. The code loads a base pointer to 0x0928A and reads a UWORD at 0xA8E10; the changed byte is the low byte of that word.

Target ROM bytes at 0x0928A–0x0928F are 02 58 00 00 00 00, giving the three-UWORD vector:
- U16[0x0928A] = 0x0258 (donor word 0x02BC; the changed byte is 0x0928B)
- U16[0x0928C] = 0x0000
- U16[0x0928E] = 0x0000

## Actual readers and caller

sub_A8DDC sets GBR to FFFF9F1C and reads the vector through base pointer 0x0928A:
- 0xA8E10 reads U16[0x0928A], including UNM_074 at its low byte.
- 0xA8E68 reads U16[0x0928E].
- 0xA8EA4 reads U16[0x0928C].

These are actual data-read PCs. The base-pointer loads at 0xA8E0A, 0xA8E62 and 0xA8E9E are not the data reads.

The direct caller is at 0xA92DA (BSR sub_A8DDC); it stores the returned byte at caller-GBR+0xC7 at 0xA92DC. The absolute caller GBR base is not assigned here.

## Counter/state behavior

The helper is gated by byte FFFF9F33 == 1. It maintains three saturating UDWORD counters at FFFF9F1C, FFFF9F24 and FFFF9F20, incrementing them in staged branches and comparing them against the three UWORD thresholds. The first threshold 0x0258 controls the first counter and sets state byte FFFF9F2F when reached. The other two target thresholds are zero and are consulted only after additional stage/flag gates; they are not unconditional immediate transitions.

The helper updates state bytes including FFFF9F2D, FFFF9F2E, FFFF9F2F, FFFF9F30, FFFF9F31, FFFF9F32 and FFFF9F39. The returned 0/1 status is stored by the caller at GBR+0xC7. No call cadence is established, so 0x0258 is a count threshold, not a time conversion.

## Disposition

The one-byte diff is a member of a three-UWORD counter-threshold vector, with a confirmed base-relative UWORD reader and a direct caller. Keep the changed byte raw; no physical units, cadence or XML label. The reader attribution in the inventory is corrected to the actual read PCs.

# UNM_078 — Q16 proportional envelope coefficient in sub_C1F78

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Value and actual reader

UNM_078 is UWORD_BE at 0x093EC–0x093ED:
- Target: 0x2000
- EL13A donor: 0x9999

The pointer literal off_C2300 at 0xC2300 contains 0x000093EC and is loaded at 0xC220C. It is not a second reader. The actual UWORD data read is 0xC2210 in sub_C1F78.

sub_C1F78 is called at 0xC1BCA when the caller's byte at FFFF3250 is positive. The function sets GBR to FFFF35C8.

## Fixed-point calculation and behavior

The source value is U16[FFFF33EC] (loaded at 0xC2208 from base FFFF33E4+8). The current state is U16[FFFF35E2] (read at 0xC220E through GBR+0x1A).

At 0xC2218–0xC221C the routine computes floor(source × coefficient / 65536), using the ROM UWORD at 0x93EC, then adds that result to source. The candidate value is therefore:

source + floor(source × coefficient / 65536)

The branch behavior is:
- If source is at least the current state, the routine writes source directly to U16[FFFF35E2] at 0xC2228.
- If source is below current, it computes the proportional envelope above source. If that envelope is below current, it writes the envelope to U16[FFFF35E2]; if the envelope is at or above current, it holds the existing current value.

Thus the coefficient controls a one-sided falling envelope: upward changes follow the source immediately, while downward changes approach the source but retain a proportional margin.

Target 0x2000 is 1/8 in Q16 (0.125). Donor 0x9999 is approximately 0.6 in Q16. The target therefore uses a much smaller proportional margin than the donor. This is directly supported by the multiply and right-shift-by-16 sequence; it is not a physical-unit conversion.

The first RAM sink is U16[FFFF35E2] at 0xC2228. A later status/result store reaches FFFF8540 at 0xC2318. No physical unit or invocation cadence is established.

## Disposition

One actual ROM read at 0xC2210; the 0xC2300 entry is a pointer literal. Classify as a Q16 proportional envelope coefficient, not an axis. Keep raw; no XML change.

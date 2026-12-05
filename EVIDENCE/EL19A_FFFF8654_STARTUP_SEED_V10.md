# EL19A FFFF8654 startup seed and alias writer — V10 checkpoint

Date: 2026-12-05
Target: VERSA f501.bin, FID 8CMCKRN5, SH7058
Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

V10 adds a proven indexed startup initializer for FFFF8654. It supersedes the V8 statement only insofar as V8's direct-literal search did not cover indexed writes. This is not a WO closure and does not change ROM, LST, XML or scanner code.

## 1. Startup initializer

Poweron_Reset begins at 0x0264C. Its startup sequence calls sub_2AA4 at 0x026BE. sub_2AA4 calls sub_275C at 0x02AC2, before calling sub_28EE and sub_2982 (the latter starts channel 0 via TSTR1=0x0B).

Within sub_275C, after several explicit RAM initialization ranges, the loop at 0x027DA–0x027F2 does the following:
- R7 receives FFFF8500 (0x027DC).
- R5 receives immediate -0x19, then extu.b makes it 0xE7 (0x027DA–0x027DE).
- R4 receives 0x264C (0x027E0), which is the Poweron_Reset entry address.
- R6 starts at zero (0x027E2).
- Each iteration computes R0 = old R6 << 2, increments R6, and writes the 32-bit R4 value to [R7+R0] in the branch delay slot at 0x027F2.
- The loop continues through old indices 0..0xE7 inclusive: 232 longword slots at FFFF8500 + 4*i, ending at FFFF889C.

FFFF8654 is exactly index 0x55 in this array:
`(0xFFFF8654 - 0xFFFF8500) / 4 = 0x55`.
Therefore the startup loop writes U32[FFFF8654] = 0x0000264C. The call order establishes that this initialization occurs before sub_2982 writes TSTR1=0x0B and starts channel 0.

This is a confirmed effective-address alias write, not an inference from the literal string FFFF8654.

## 2. Later snapshot use

sub_25804 at 0x025804 reads U32[FFFF8654] as its previous-sample value. On every non-early-return path, its RTS delay slot copies current U32[FFFF14E0] to U32[FFFF8654]. If FFFF1E64+1 bit0 is set, it returns before refreshing the cell.

Consequently, the initial contents are known: 0x0000264C. The first *eligible calculation's* comparison operand is not yet proven to be that seed, because another writer or an earlier eligible sub_25804 call may replace it first. The exact first call relative to the timer's first capture and interrupt enable remains to be reconstructed.

## 3. What the seed means — deliberately unresolved

0x264C is the Poweron_Reset entry address. The loop appears to populate a contiguous 232-entry default-handler-like array, but this checkpoint does not assign a definitive vector-table or callback-table interpretation to the full range. Nor does it explain why FFFF8654 is later reused as a previous-sample cell. Preserve the exact dual-use evidence; do not silently normalize it as a zero-initialized counter.

## 4. Remaining work

1. Search for other effective-address aliases or block operations that can overwrite FFFF8654 after sub_275C and before/after sub_25804.
2. Establish the first sub_25804 call, FFFF1E64.bit0 gate state, first ICR0A capture and first FFFF14E0 value.
3. Trace all four interrupt paths and nesting/masking to decide whether the seed can reach a calculation or is refreshed first.
4. Keep TSTR1/PSCR1 mode-wide writer census open; V9 records the five effective stores established so far.

## 5. Guardrails

No RPM, Hz, elapsed-time or physical sensor interpretation without independent clock/source/cadence proof. Keep query values raw. No XML, ROM, LST, A2L, scanner or production-definition changes. Preserve six successor-only map/dimension corrections and 0x0ADF2. WO90091 remains independent.

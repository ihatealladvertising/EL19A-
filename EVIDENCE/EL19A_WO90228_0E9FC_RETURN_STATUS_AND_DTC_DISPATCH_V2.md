# WO90228 — 0x0E9FC composite through return predicate and diagnostic/status dispatch (V2)

Date: 2026-12-09
Parent: CONTROL/WO90228.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Pinned annotated LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549

## Correction and scope

This V2 supersedes the return-status conclusion in EL19A_WO90228_0E9FC_QUERY_AND_CONSUMER_FOLLOWTHROUGH_V1.md. V1 correctly traced the query, lookup result, and composite, but incorrectly said the return slot had no write after initialization. The complete function contains a conditional second write at 0x76FC8. This V2 establishes the dataflow into that condition, the true return predicate, and the caller's status-dispatch behavior.

Already-proven query:
- R14=FFFF859C; 0x76878 reads U8[FFFF85A9].
- 0x7687A–0x76882 forms max(U8[FFFF85A9]-16,0).
- 0x7688A calls sub_22E10 with table 0x0E9FC; JSR delay slot 0x7688C zero-extends the query.
- 0x76894 stores the result at U8[FFFF12C0]; first direct read is 0x768C8.
- Existing V19 query-axis interpretation remains unchanged: FFFF85A9 is 25 RPM/count, with 16 counts (400 RPM) removed before the helper query. No XML change is made.

## 1. Lookup result to the two diagnostic comparison bytes

1. U8[FFFF12C0] (the 0x0E9FC return) is multiplied by the 0x0F12E result at FFFF14C4 and the 0x0EE96 result at FFFF13A2. Fixed-point extraction and UBYTE saturation produce U8[FFFF12EC] at 0x768EE.
2. 0x768F4–0x76908 multiplies that composite by the separate 0x10A84 quotient at FFFF1402, extracts a signed-byte result, and stores U8[FFFF12D5].
3. 0x7690C–0x7691E multiplies signed FFFF12D5 by ROM byte 0x8307, applies fixed-point extraction, and writes U8[FFFF1094] (GBR=FFFF1054, offset 0x40) at 0x7691E.
4. A second dependent calculation at 0x7695C–0x769F0 reads U8[FFFF12D5], combines it with the sub_22DE0 result and the 0x8F69.bit5 condition, clamps the byte, and writes U8[FFFF1093] (GBR=FFFF1054, offset 0x3F) at 0x769F0.

Thus the 0x0E9FC result is one factor in the composite whose downstream results are checked by later threshold predicates; it is not itself a diagnostic code.

## 2. Those bytes can set the two return-predicate flags

The local stack flags are initialized to zero:
- 0x76BD6: var_40 = 0.
- 0x76BD8: var_3C = 0.

var_40:
- An earlier threshold branch writes 1 to var_40 at 0x76C0A after comparing UWORD[FFFF8484] (the word at FFFF8480+4) with ROM UWORD 0x9884, following associated ROM/query gates.
- A second gate at 0x76C7E–0x76C8A is directly downstream of the 0x0E9FC composite. GBR was set to FFFF1054 at 0x7674A–0x7674C. The read at 0x76C7E is U8[FFFF1094]; 0x76C80 reads U8[FFFF849A]. The compare at 0x76C82 tests whether FFFF849A >= FFFF1094; when false, 0x76C88–0x76C8A stores 1 to var_40.

var_3C:
- One path writes 1 to var_3C at 0x76C46 after its preceding threshold comparisons.
- A later path at 0x76D24–0x76D2E reads U8[FFFF1093] at 0x76D24 and U8[FFFF849A] at 0x76D26. The compare at 0x76D28 tests the latter against the former; when it fails, 0x76D2C–0x76D2E writes 1 to var_3C.
- Other gates determine whether the function reaches these checks. These stack variables remain local predicate flags; no physical-unit or sensor identity is assigned to them.

## 3. Exact return-slot condition

The return slot is the longword at stack address @(0x5C+var_58,R15).

- Initial value zero: 0x7675C is the delay-slot store on the BF/S gate and writes R2=0.
- The only other write to this same slot in the full sub_76736 body is 0x76FC8, which writes R2=1.
- At 0x76FAA–0x76FB4 the function tests var_40 and var_3C. If both are zero, it bypasses the write and goes to loc_7717C.
- If either flag is nonzero, it reaches 0x76FBA–0x76FC8. The code reads UWORD FFFF3ABE+0x60 = FFFF3B1E. If FFFF3B1E is nonzero, the branch at 0x76FC4 skips the return-slot write. If FFFF3B1E is zero, 0x76FC6–0x76FC8 stores 1.

On this return path:

sub_76736_return = 1 iff (var_40 != 0 OR var_3C != 0) AND U16[FFFF3B1E] == 0.

Otherwise the return slot retains zero. No other write to this return slot was found in the complete routine body. Later state-record updates and early return gates do not clear a previously written 1.

## 4. Caller and diagnostic/status propagation

The V6 root record lists one 0x0E9FC lookup call, and the pinned listing shows one direct BSR sub_76736 caller in sub_761C8:

- 0x7625E: BSR sub_76736.
- 0x76260: copies its R0 return value into R13.
- 0x76262: copies that same R0 value into R7.
- 0x76264–0x76266 supplies the other routine results in R5 and R4.
- 0x76268 calls sub_762C6.

In sub_762C6:
- 0x762EC–0x762F6 tests R13; when nonzero, calls sub_71F74 with status code 0x87.
- 0x762F8–0x76302 tests R12 (the copied R7 value); when nonzero, calls sub_71F74 with status code 0x84.
- Because R13 and R7 are copies of the same sub_76736 return, a return value of 1 triggers both status-dispatch calls, 0x87 and 0x84. A zero return triggers neither of these two calls.
- The same dispatcher separately reports other sibling routine outputs under codes 0x86 and 0x85; those are not the 0x0E9FC return.

sub_71F74 is entered as the shared status/descriptor handler; it establishes GBR=FFFFA074 and processes the supplied code. This trace stops at that reporting boundary and does not forward-trace its general event/status machinery. No call in this path writes an ATU-II compare register, injector cut mask, ignition timer, throttle actuator, VTC register, or other identified physical control sink.

## 5. Disposition

Correction: V1's statement that the sub_76736 return slot was never written after initialization was incorrect. The correct condition is the explicit flag-and-FFFF3B1E predicate above.

The 0x0E9FC branch reaches a real diagnostic/status qualification path: its lookup result contributes to FFFF12EC, then FFFF12D5, then comparison bytes FFFF1094 and FFFF1093. Those bytes can set local threshold flags; with U16[FFFF3B1E]==0, the routine returns 1 and the caller propagates that result into status IDs 0x87 and 0x84.

This is not proof that 0x0E9FC is a rev-limiter, VSL control table, or direct actuator threshold. The physical meaning of the threshold inputs, the external service descriptions of status IDs 0x87 and 0x84, and any downstream vehicle behavior remain unassigned.

No XML/V19, ROM, LST, A2L, scanner/tooling, manifest, Findings, closed-WO, or WO90247 changes. Keep WO90228 IN_PROGRESS.

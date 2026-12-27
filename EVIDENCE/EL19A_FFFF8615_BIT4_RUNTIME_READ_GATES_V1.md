# EL19A — FFFF8615.bit4 runtime read gates (V1)

**Date:** 2026-12-27  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N  
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned annotated LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Source listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (27,045,080 bytes; Library file `file_00000000fc2c820eb592f21d9c27911c`)  
**Disposition:** additive static evidence; no ROM, XML, XDF, or calibration bytes changed.

## 1. Result

The annotated listing was present in the project Library and was inspected directly. The earlier statement that the listing was unavailable was incorrect.

WO65062's four effective references resolve to two distinct bits in the same byte:

- `FFFF8615.bit4` is tested at `0x48172–0x48176`, `0x48804–0x48808`, and `0x495E0–0x495F4`.
- `FFFF8615.bit7` is tested at `0x49926–0x4992A`.

All four sites are loads/tests/conditional branches. None writes FFFF8615.

## 2. Exact instruction behavior

### 0x48172 — bit4-set branch

- `0x48170`: load base `FFFF860B`.
- `0x48172`: read byte at offset `0x0A` = `FFFF8615`.
- `0x48174`: `tst #0x10,r0`.
- `0x48176`: `bt loc_481D0`.

Therefore, when the preceding comparison at `0x4816C` fails its `cmp/hs` test, a set bit4 diverts control to `loc_481D0`; a clear bit4 falls through to `loc_48178`. This is a branch qualifier, not a write.

### 0x48804 — bit4-clear branch

- `0x48800`: load base `FFFF8605`.
- `0x48802`: set offset `0x10`.
- `0x48804`: read byte at effective address `FFFF8615`.
- `0x48806`: `tst #0x10,r0`.
- `0x48808`: `bf loc_4885E`.

Here bit4 must be set to continue into the subsequent multi-condition path. That path eventually sets or clears bit7 of `FFFF34FD` (the byte at `FFFF34C1+0x5C`); it does not write FFFF8615.

### 0x495E0 — low-RPM local-return qualification

- `0x495DE`: load base `FFFF860B`.
- `0x495E0`: read `FFFF8615`.
- `0x495E2`: `tst #0x10,r0`.
- `0x495E4`: `bt loc_495F6`.

If bit4 is set, the routine skips the remaining low-RPM local-return qualification. If bit4 is clear, it continues:
- test `FFFF860B.bit3` at `0x495E6–0x495EA`;
- test `FFFF1DDD.bit1` at `0x495EC–0x495F0`;
- set the stack-local return at `0x495F2–0x495F4` only if both are clear.

Thus, in this specific sub_49558 path, `FFFF8615.bit4=1` inhibits the timer-derived low-RPM return vote. This confirms the bit's role as a gate for that vote, but not its ordinary runtime value.

### 0x49926 — bit7, not bit4

- `0x49924`: load base `FFFF860B`.
- `0x49926`: read `FFFF8615`.
- `0x49928`: `tst #0x80,r0`.
- `0x4992A`: `bt loc_4994C`.

This is a separate bit7 test. It must not be conflated with the bit4 reads above.

## 3. What remains unresolved

- Path-B startup zero-fill establishes an initial zero value for this RAM region; it does not establish the steady-state value of bit4.
- The four WO65062 references are read-only and do not identify a runtime producer.
- No ordinary-idle, normal-driving, or fault-state value can be assigned from these static reads alone.
- The opposite branch polarities at 0x48172, 0x48804, and 0x495E0 show that bit4 participates in multiple distinct control decisions; do not assign a broad physical label from the low-RPM consumer alone.

## 4. Next bounded trace

Trace the producer(s) of `FFFF8615.bit4` from its Path-B zero-fill, including direct byte/bit writes, block copies, and indirect pointer writes. Prioritize the actual writers rather than broadening the consumer audit. Once a writer is found, reconstruct its guards and callback/interrupt context to determine whether bit4 is normally set during idle or ordinary operation.

## 5. Evidence locations

Pinned annotated listing line ranges:
- `0x48172–0x48176`: lines 122943–122959.
- `0x48804–0x48808`: lines 124039–124055.
- `0x495E0–0x495F4`: lines 126370–126386.
- `0x49926–0x4992A`: lines 126923–126939.

WO65062 is the source of the original effective-address aliases; this record adds the exact bit masks and branch outcomes from the pinned listing.

# WO90150 — Target-side reciprocal lookup trace: 0x0DE6E / 0x0E2ED

**Date:** 2026-12-06  
**Target:** Nissan EL19A VERSA f501.bin / FID 8CMCKRN5 / SH7058, big-endian  
**ROM identity:** 1,048,576 bytes; SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Disposition:** BOUNDED COMPLETE — structural reciprocal lookup use confirmed; producer/query identity and the sub_5AACA result sink remain unresolved. Keep both objects raw/provisional. No XML change.

## 1. Target bytes and geometry

Both addresses resolve to in-bounds, contiguous 16-byte UBYTE vectors. This validates storage extent and raw geometry only; it does not assign physical axes, units, sensor identity or calibration purpose.

| Address | Extent (end exclusive) | Raw bytes | Count | Distinct values |
|---|---|---|---:|---:|
| 0x0DE6E | 0x0DE6E–0x0DE7D | 00 03 06 09 0C 0F 12 15 18 1B 1E 21 24 27 2A 2D | 16 | 16 |
| 0x0E2ED | 0x0E2ED–0x0E2FC | 00 01 05 0C 15 21 2F 40 53 6A 82 9E BC DC FF FF | 16 | 15 |

The first vector is an arithmetic sequence increasing by three. The second is a monotone nonlinear byte sequence ending in a repeated 0xFF. These are morphology descriptions, not semantic labels.

The verified sub_22F28 call contract supplies a data pointer in R4, an axis pointer in R5, and a caller-prepared byte query in R6. The pointer roles are call-specific:

- 0x0E2ED in R4 and 0x0DE6E in R5 at 0x5AB5A, 0x5ABFA, 0x5B240, 0x5C01E, 0x5C04E, 0x5C3F0, and 0x5C420.
- Roles reverse at 0x5B26A: R4=0x0DE6E, R5=0x0E2ED.

Therefore neither address has a permanent data-versus-axis identity across the entire call family. Keep the physical placements separate and raw.

## 2. Callsite census — resolver coverage corrected from six to eight

The pinned V3 resolver JSON contains 377 lookup-call rows and six rows for this WO's two addresses. Re-reading the target instructions and literal pools found **two additional sub_22F28 calls** in the already-covered caller routines: 0x5C04E and 0x5C420. Both are absent from the resolver export. The target call operands and their helper-pointer pools independently verify them.

| Call PC | Routine | JSR operand / helper register | R4 data pointer | R5 axis pointer | R6 at call | Resolver |
|---|---|---|---|---|---|---|
| 0x5AB5A | sub_5AACA | JSR @R12 (4C 0B) | 0x0E2ED | 0x0DE6E | 0x00 observed | Present |
| 0x5ABFA | sub_5AACA | JSR @R11 (4B 0B) | 0x0E2ED | 0x0DE6E | 0xFF observed | Present |
| 0x5B240 | sub_5B1F4 | JSR @R2 (42 0B) | 0x0E2ED | 0x0DE6E | 0x00 observed | Present |
| 0x5B26A | sub_5B1F4 | JSR @R2 (42 0B) | 0x0DE6E | 0x0E2ED | not established in resolver snapshot | Present |
| 0x5C01E | sub_5BFC8 | JSR @R12 (4C 0B) | 0x0E2ED | 0x0DE6E | 0xFF observed | Present |
| 0x5C04E | sub_5BFC8 | JSR @R12 (4C 0B) | 0x0E2ED | 0x0DE6E | unresolved | **Missing resolver row; independently verified** |
| 0x5C3F0 | sub_5C398 | JSR @R13 (4D 0B) | 0x0E2ED | 0x0DE6E | 0xFF observed | Present |
| 0x5C420 | sub_5C398 | JSR @R13 (4D 0B) | 0x0E2ED | 0x0DE6E | unresolved | **Missing resolver row; independently verified** |

### Independent verification of the two missing rows

**sub_5BFC8, call 0x5C04E:**

- Literal pool: 0x5C200=0x0000E2ED, 0x5C204=0x0000DE6E, 0x5C208=0x00022F28.
- 0x5C04C (0x64B3) moves R11 to R4; 0x5C04E (0x4C0B) calls through R12; delay-slot instruction 0x5C050 (0x65D3) moves R13 to R5.
- The preceding sub_22F28 invocation does not invalidate these pointer registers: the ROM-pinned helper-effect record HE-22F28 proves R8–R15 are preserved while R0–R7 are clobbered, and its regression test asserts preserved_registers=[8..15]. Therefore R11, R12 and R13 retain the literal-loaded helper/vector pointers for this second call.
- Thus the effective helper is sub_22F28, with R4=0x0E2ED and R5=0x0DE6E. R6 is not reconstructed at this second call and is left unresolved.

**sub_5C398, call 0x5C420:**

- Literal pool: 0x5C4E8=0x0000E2ED, 0x5C4EC=0x0000DE6E, 0x5C4F0=0x00022F28.
- 0x5C41E (0x64B3) moves R11 to R4; 0x5C420 (0x4D0B) calls through R13; delay-slot instruction 0x5C422 (0x65C3) moves R12 to R5.
- The preceding sub_22F28 invocation preserves the high registers: ROM-pinned helper-effect record HE-22F28 specifies clobbers R0–R7 and preserves R8–R15; the regression test asserts that contract. R11, R12 and R13 therefore retain the loaded vector/helper pointers for this second call.
- Thus the effective helper is sub_22F28, with R4=0x0E2ED and R5=0x0DE6E. R6 is not reconstructed at this second call and is left unresolved.

The other six call rows have exact resolver call PCs and target-path snapshots. The call opcodes and delay-slot words were also checked against the target ROM. This is a bounded census of the four routines in this WO, not a claim that every sub_22F28 call elsewhere in the ROM has been catalogued.

## 3. Caller state, gates and query provenance

### sub_5AACA — 0x5AB5A and 0x5ABFA

The resolver records pre-call reads of FFFF1D3B, FFFF1D4C and FFFF1DCA before 0x5AB5A; the path includes a tst #0x10 decision. Before 0x5ABFA, it records reads of FFFF1D91, FFFF1D86, FFFF8606, FFFF8600, FFFF8605 and FFFF85FF, followed by bit tests including masks 0x08, 0x01 and 0x40. The two helper calls are reachable in the current function CFG: V36 reports EXACT_CALL_SITE_STATE_REACHED, 67 blocks / 328 decoded instructions, zero unknown transitions and zero unsupported transitions for each resolver callsite.

The observed call-entry R6 snapshots are 0x00 and 0xFF, respectively. The V3 axis_query_register join has no exact map/callsite row, however; no upstream producer, query domain or physical meaning is proven. Resolver post-call RAM write lists are empty for both rows.

Do not confuse these lookups with other nearby code in this routine. The existing UNM_075 trace proves a separate UWORD read of ROM 0x092DC at 0x5ACA8, followed by state at FFFF1D18 and FFFF1DCA.bit4; it does not establish that the 0x5AB5A / 0x5ABFA lookup return values feed that threshold path. Likewise the previously documented 0x5AB20 path writes FFFF26A8 at 0x5AB36 and FFFF1D1E; that write precedes these lookup calls and is not attributed to their return values here.

**Boundary:** both callsites and their pre-call contexts are reachable, but exact query producer and first return-value consumer remain unresolved. No physical role is assigned to either vector from this routine.

### sub_5B1F4 — 0x5B240 and 0x5B26A

The resolver records reads of FFFF8606, FFFF8600, FFFF1D3B and FFFF1D4C; path transforms include 0x10 / 0x08 status tests and signed/unsigned conversions and comparisons. V36 reaches both callsites from the sub_5B1F4 entry with zero unknown and zero unsupported transitions (21 blocks / 108 decoded instructions).

The observed R6 snapshot at 0x5B240 is 0x00; the resolver has no proven exact query-register producer join. The second call at 0x5B26A reverses the two ROM pointers and does not carry an established R6 value in the resolver record.

The existing bounded target trace in WO64849 establishes the **combined function-level** reciprocal-lookup path: the FFFF1D3B − FFFF1D4C difference is range-handled, the two vectors are looked up through sub_22F28, and a bounded byte is stored at FFFF10CE at 0x5B28C. The function entry is gated by ROM 0x8CD3.bit4 and status bits in the FFFF85FF structure. This establishes the routine's output, not a distinct physical identity for either table or a semantic attribution to only one call's return value.

WO64871 reports no additional direct static-address consumer of FFFF10CE in its bounded scan. That does not exclude indirect aliases, copies or external consumers.

### sub_5BFC8 — 0x5C01E and 0x5C04E

The first path reads FFFF108E at 0x5BFE0, FFFF1D3B at 0x5BFEA, FFFF1D4C at 0x5BFEE, and FFFF1301 at 0x5BFF8. The arithmetic is:

FFFF1D3B − FFFF1D4C − FFFF108E − FFFF1301

The path clamps the result nonnegative, applies signed/range handling, then calls the reciprocal lookup pair at 0x5C01E and 0x5C04E. The observed first-call R6 snapshot is 0xFF; the exact query producer is not joined to an addressable source.

After the pair, the routine calls sub_21AC0 at 0x5C06C; the later bounded result is stored as UWORD FFFF1554 at 0x5C088, after a signed-word clamp. V36 reaches the first resolver callsite with zero unknown / unsupported CFG transitions (23 blocks / 143 instructions). It also records a helper memory-effect boundary at 0x5C06C: sub_21AC0 has partial-known conditional memory effects (the recorded conditional write is FFFF983C=0x0000044E when R0==0). This leaves the full helper-side memory effect integration unresolved, even though the routine's output store is documented.

WO65287 reports no downstream reader for FFFF1554 in its bounded search. No spark-angle unit, final spark value or physical ignition-driver endpoint is established.

### sub_5C398 — 0x5C3F0 and 0x5C420

This parallel path reads FFFF108E at 0x5C3B0, FFFF1D3B at 0x5C3BA, FFFF1D4C at 0x5C3BE, and FFFF1301 at 0x5C3C8. It calculates the same four-term difference, clamps it nonnegative, then uses unsigned-word handling and a byte-range clamp before the reciprocal lookup pair. The first-call R6 snapshot is 0xFF; the second call's R6 source/value is unresolved.

The pair is followed by sub_21AC0 at 0x5C43E; the bounded signed-word result is stored as UWORD FFFF154E at 0x5C458. V36 reaches the first resolver call with zero unknown / unsupported CFG transitions (23 blocks / 143 instructions) and records a partial-known helper memory-effect boundary at 0x5C43E, analogous to the sub_5BFC8 path. Downstream use of FFFF154E remains untraced by WO65287.

## 4. Cross-call joins and explicit limits

- Six of the eight callsites have exact rows in the pinned V3 resolver JSON; two additional target calls (0x5C04E, 0x5C420) were found through independent JSR / delay-slot / helper-pointer-literal verification.
- The resolver's axis/query-register records have no exact map-and-callsite query producer rows for these calls. The index/PID join has no matched OBD PID, DTC, ROM consult or DTC-slot association. The available RAM snapshot aliases (for example FFFF1D3B / FFFF1CD1, FFFF1D4C / FFFF1CE2, and the FFFF8600 / FFFF8606 aliases) are address relationships, not physical-unit proof.
- For the sub_5AACA pair, result stores / first consumers remain unjoined. The separate 0x092DC sentinel reader and 0x5AB20 writes are not misattributed to these lookup returns.
- For the other three routines, existing work orders establish bounded function-level outputs: FFFF10CE, FFFF1554, FFFF154E. They do not establish table-specific physical meaning, final ignition/spark command, or coil/actuator endpoints.
- V36 CFG diagnostics cover the six exported callsites, not the two newly recovered calls. The two additions are independently validated at the ROM instruction and pointer-literal level; no separate V36 per-call state record is claimed for them.
- The global helper geometry and register contract were already covered by WO64938 / FND-000022 and are reused, not repeated.

## 5. Disposition

**Structural:** high confidence for both 16-byte vector extents, eight helper callsites across the four named routines, pointer orientations at each call, and the three function-level output stores previously documented.

**Query provenance:** incomplete. Some first-call R6 values are available as static snapshots, but resolver producer joins remain empty and the second-call R6 values at 0x5C04E / 0x5C420 are not reconstructed. No RPM/load/temperature/voltage or physical query label is assigned.

**Functional / physical semantics:** unresolved. Retain 0x0DE6E and 0x0E2ED as separate raw UBYTE vector placements. Do not assign an ignition, knock, dwell, timing, sensor or other named calibration identity; do not transfer donor scaling.

**No XML, ROM, LST, scanner source, Findings or work-order pool changes were made**, except this WO's trace deliverables and closeout checkpoint.

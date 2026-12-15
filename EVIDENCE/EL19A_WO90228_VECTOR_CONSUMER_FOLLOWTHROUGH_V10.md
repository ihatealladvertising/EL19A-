# WO90228 V10 — Remaining vector consumers and FFFF84D7 callback boundary

**Date:** 2026-12-07  
**Target:** EL19A `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Primary static RAM xref:** `EVIDENCE/WO65118_ram_byte_bit_xref.tsv`, blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.  
**Effective-address dictionary:** `EVIDENCE/WO65117_effective_address_dictionary_unresolved.tsv`, blob `6e8a565468845c4f135b2a7e7a41fdb7f0acf051`.  
**GBR map:** `EVIDENCE/WO65116_function_gbr_map.tsv`, blob `907a27e201884b7df7477aeacc1beb604e8cdcf3`.

## 1. `0x10A84` — corrected callsite count and first downstream consumer

V7's second-call entry incorrectly described the second `0x10A84` lookup output as `FFFF1406` and left it as an unresolved no-reader. Re-reading the complete `sub_76736` body shows that the table is supplied at **two distinct callsites in this routine** and the two returned bytes are adjacent fields:

| Table/query path | Call PC | Output store | First downstream use |
|---|---:|---|---|
| First `0x10A84` branch in `sub_76736` | `0x767C8` (`sub_22E7C`) | `U8[FFFF1406]` at `0x767D6` | Read back at `0x76848` as the divisor/second operand for the paired quotient |
| Second `0x10A84` branch in `sub_76736` | `0x7682E` (`sub_22E7C`) | `U8[FFFF1407]` at `0x7683E` | Retained in `r6`, used as the numerator/first operand at `0x7684A–0x7684E` |

The second branch loads table pointer `0x10A84` at `0x76824`; the call uses the saved `sub_22E7C` function pointer at `0x7682E`. If the returned high byte is nonzero, the routine loads `FFFF1406` at `0x76848`, moves the `FFFF1407` result into `r0`, and calls `sub_21BE4` at `0x7684E`. The delay slot at `0x76850` forms the high part of the divide input. The quotient is then stored to `U8[FFFF1402]` (`FFFF1054+0x3AE)) at `0x76876`, after saturation.

**Disposition:** both `0x10A84` lookup values have a first consequential local consumer: a paired quotient/normalization calculation in `sub_76736`. This supersedes V7's second-call bounded no-reader statement. The function and physical meaning of the quotient, and any external reader of `FFFF1402`, remain unresolved. This is an internal correction/calculation chain; no limiter, injector-pulse, RPM, or actuator endpoint is established. The earlier independent caller at `0x372A8` remains as documented in V7: its output stages at `FFFF857A` and is reused as a raw query for the `0x0A342/0x0A382` pair.

## 2. `0x0F256` → `FFFF2AC0` — source domain improved; output consumer remains unresolved

At `0xA8AB0`, the caller reads `U8[FFFF84D4+0x5D] = U8[FFFF8531]`. It shifts the byte left twice (×4), saturates to UBYTE, then calls the 16-point UBYTE helper `sub_22E10` at `0xA8AC4` with table `0x0F256`. It stores the result through base `r11=FFFF2150`, offset `0x970`, at `0xA8ACE`; therefore the storage byte is `FFFF2AC0`. A companion status/variant byte is stored at `FFFF2ABC), with the value selected using `FFFF860B.bit7` and ROM byte `0x8D6F`.

WO65245/WO90062 establish the source cell `FFFF8531` as an OBD Mode 01 PID 0x0D vehicle-speed query with 2 km/h per count in the diagnostic representation. The `×4` query construction therefore makes the table's raw index step correspond to 8 km/h per entry on that diagnostic representation (subject to byte saturation and helper query clamp).

The pinned `WO65118` xref has no direct indexed read of `FFFF2AC0` or `FFFF2ABC`. No resolved effective-address dictionary entry establishes a computed/pointer read of either byte. The rest of the local routine uses other offsets in the `FFFF2150` record/staging structure; no local first consumer of the `+0x970` result is shown in the inspected path.

**Disposition:** query domain is now VSS-derived, but the first result consumer and external purpose remain unresolved. Keep `0x0F256` as a raw/provisional VSS-indexed lookup. Do not call it a vehicle-speed limiter curve or assign a cut/actuator effect from its input domain alone.

## 3. `0x0A272` → `FFFF8567` / snapshot `FFFF84D7` — bounded callback/computed-pointer negative

The result from `0x0A272` is stored to `FFFF8567` at `0x37CF2`. The 0x60-byte snapshot copy at `0x20EF0/0x20EF2` mirrors `FFFF8534..FFFF8593` into `FFFF84D4..FFFF8533`; offset `+0x33` therefore carries `FFFF8567` to `FFFF84D7`. The copy precedes the 122-entry callback loop using the pointer table at `0x2187C`, dispatched at `0x2120C–0x21218`.

The exact static xref census has no read of `FFFF84D7` and no read overlapping the `FFFF84D4..FFFF84D7` snapshot range. The effective-address dictionary's potentially relevant computed/base-unknown candidates were re-resolved:

| Candidate | Resolved effective address | Result |
|---|---|---|
| callback `0x6ADAE`, base `FFFF84D4` + `0x3E` | `FFFF8512` | Not D7 |
| computed read `0x985D8`, base `FFFF84D4` + `0x56` | `FFFF852A` | Not D7 |
| computed read `0xA3582`, base `FFFF84D4` + `0x5D` | `FFFF8531` | Not D7 |
| `sub_84CF4` read `0x84D7C`, `@(2,r14)` | `FFFF9A06`; `r14=FFFF9A04` loaded at `0x84D6C` | Not D7 |
| `sub_69C5C` GBR-relative candidates | `FFFF84FE`, `FFFF850C`; GBR set to `FFFF84D4` | Not D7 |
| `sub_6BAD8` GBR-relative candidates | `FFFF84FE`, `FFFF850C`; GBR set to `FFFF84D4` | Not D7 |
| `sub_839BC` GBR-relative candidates | `FFFF852A`, `FFFF84FE`, `FFFF850C`; GBR set to `FFFF84D4` | Not D7 |
| `sub_9652C` GBR-relative candidates | `FFFF8531`, `FFFF85A9`; GBR set to `FFFF84D4` | Not D7 |
| `sub_AC6F8` GBR-relative candidates | `FFFF8531`, `FFFF85A9`; GBR set to `FFFF84D4` | Not D7 |
| `sub_B84BA` computed write candidate | base `FFFF2F00` plus constant field offsets `0x371/0x3BA/0x3CC/0x3CB/0x3C7/0x3C8` | FFFF32xx record fields, not D7 |
| `sub_38494` computed read `0x384D4` | base `FFFF35CB+0x1B = FFFF35E6` | Not D7 |

The pointer-table dispatch count is 122 entries; the known callback/computed-index candidates and GBR-relative unknown-base rows above have been resolved away from `FFFF84D7`. No target read of the snapshot byte is presently demonstrated.

**Disposition:** bounded negative for all pinned direct/indexed xrefs and all identified computed/GBR candidates in the 122-callback analysis. This does not prove that no opaque runtime pointer or future-discovered callback can ever reference it. The writer and snapshot copy remain proven; the downstream consumer remains unobserved.

## 4. Updated sub-item status and work-order boundary

- `0x10A84`: **consumer found** — two `sub_76736` uses of `0x10A84` store to `FFFF1406/FFFF1407` and join in `sub_21BE4` quotient arithmetic; external physical endpoint unresolved.
- `0x0F256`: **bounded no-reader** for `FFFF2AC0/FFFF2ABC`; VSS-derived query domain now established; output function unresolved.
- `FFFF8567/FFFF84D7`: **bounded callback/computed-pointer negative**; all currently identified candidates resolved away; arbitrary opaque pointer use remains a static-analysis limitation.
- V9 injector-cut/rev-domain erratum remains controlling: `FFFF1C70` selects an alternate ATU-II compare path, not a literal per-channel skip; `0x47C5C` is a DTC-gated low-speed status producer, not a proven hard rev limiter.
- The complete 43-root data-vector first-consumer cohort remains open. No whole-cohort negative and no global absence of a hard rev limiter or vehicle-speed limiter is claimed.

**Disposition:** bounded residual-consumer checkpoint. Keep `WO90228` **IN_PROGRESS**. No ROM, XML, LST, A2L, tool source, Findings or other work-order lifecycle/status changed.

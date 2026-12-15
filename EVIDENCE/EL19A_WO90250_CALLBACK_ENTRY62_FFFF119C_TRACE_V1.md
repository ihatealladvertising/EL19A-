# WO90250 — Callback-vector entry 62 / FFFF119C channel-array trace V1

**Disposition:** CLOSED — BOUNDED COMPLETE / RECORD_ONLY. The registered callback at slot 62 is `loc_4A340`. Its complete bounded body returns without a nested call. All write destinations resolved in that body are outside `FFFF119C..FFFF11A3`; no write to any of the four signed UWORD channel slots is present. This excludes callback entry 62 only, not the remaining 121 entries or other writer mechanisms.

**Target ROM:** `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned annotated LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**Listing archive:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip`, blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`; the archive's sole listing member is `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst` (27,045,080 bytes). The extracted member corresponds to the pinned listing hash above.

## 1. Dispatcher and exact table slot

The `sub_20DCE` callback dispatcher uses table base `0x2187C`. Its dispatcher loop is a 122-iteration pointer walk: the counter is `0x7A`, each longword pointer is loaded from the current table entry and called indirectly, the pointer advances by four bytes, and the loop repeats until all entries are processed. This mechanism is independently documented by closed `CONTROL/WO65018.md` (blob `1f6523813f3c8f1247314860168c1eb7000720d9`).

The pinned target listing has:

`00021974  00 04 A3 40  DATA .data.l loc_4A340`

Slot arithmetic:

`(0x21974 - 0x2187C) / 4 = 62` (zero-based; entry 63 if numbered from one).

The table bytes decode big-endian as pointer `0x0004A340`, agreeing with the listing label. This identifies the concrete candidate selected for this work order.

## 2. Complete callback body and effective destinations

The callback body is `loc_4A340` at PC `0x4A340` through `rts` at `0x4A3B0`, with stack restoration in the delay slot at `0x4A3B2`. The body has no `jsr`, `bsr`, or indirect call instruction. It reads state/qualification bytes, forms a one-byte stack-local value, tests a second state byte, and conditionally updates a status/qualification location before returning.

Resolved register constants and accesses:

| Register / access | Effective address | Operation | Relevance |
|---|---:|---|---|
| R5 = `FFFF1E6E`, `@(4,R5)` | `FFFF1E72` | byte read at `0x4A348`; byte write at `0x4A3AE` | status/qualification update |
| R6 = `FFFF9BC4`, `@R6`, `@(1,R6)` | `FFFF9BC4`, `FFFF9BC5` | byte reads | branch predicates |
| R6 alternate = `FFFF9B40`, `@(0xC,R6)` | `FFFF9B4C` | byte read | branch predicate |
| R7 = `FFFF99E4`, `@(0xC,R7)`, `@(3,R7)` | `FFFF99F0`, `FFFF99E7` | byte reads | branch predicates |
| R2 = `FFFF860B` | `FFFF860B` | byte read | bit-5 state gate |
| R6 = `FFFF371E`, index `0xFA` | `FFFF3818` | byte write at `0x4A380`, read at `0x4A388` | one-byte state scratch |
| R15 | stack-local address | byte store/read at `0x4A370` / `0x4A38E` | local scratch only |

The only explicit non-stack data writes in this callback are:
- PC `0x4A380`: byte store to `FFFF371E + 0xFA = FFFF3818`.
- PC `0x4A3AE`: byte store to `FFFF1E6E + 4 = FFFF1E72`.

The pointer constants and instructions above are within the contiguous `loc_4A340` body. The next function label `sub_4A3C4` begins after the callback's `rts` and stack-restoration delay slot. It is not called by `loc_4A340` and is not included in this callback's reachable body.

## 3. Target channel-array disposition

The target array slots are signed UWORD words:

- `FFFF119C..FFFF119D`
- `FFFF119E..FFFF119F`
- `FFFF11A0..FFFF11A1`
- `FFFF11A2..FFFF11A3`

No effective write from the `loc_4A340` body resolves into any byte of those four words. Its only fixed-RAM write targets are `FFFF3818` and `FFFF1E72`; the other write is stack-relative. No channel-index loop or channel destination pointer is built in this body. There are no nested callees to extend this callback's write set.

This result is consistent with the broader WO90233 V13 boundary: the callback is one concrete candidate path worth excluding, but the global producer of `FFFF119C+2×channel` remains unresolved.

## 4. Exact bounds and no-overclaim

- Covered: the one registered pointer at table slot 62 and the complete `loc_4A340` function body.
- Not covered: any of the other 121 table entries, callback invocation cadence, pointer aliases outside this body, and any independent hand-written/computed-pointer writer path elsewhere in the program.
- No statement is made about physical meaning, injector latency, fuel mass, MAF, pulse width, or timer units.

## 5. Source and validation

- Target/listing identities are pinned above.
- Slot address/value and body instructions were read from the archived listing member, not inferred from symbol names alone.
- Dispatcher loop details were reconciled against `CONTROL/WO65018.md`.
- No ROM, LST, XML, A2L, global xref, tooling, Findings, or another work order was modified.
- Report and path matrix are the only new technical evidence outputs for this bounded assignment.

**Disposition:** `loc_4A340` entry 62 does not write the FFFF119C–FFFF11A3 channel array. WO90250 is CLOSED — bounded entry-62 trace complete. WO90233 remains IN_PROGRESS; no global producer-negative is claimed.

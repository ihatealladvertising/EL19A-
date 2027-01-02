# EL19A R6 sub_3458 indexed-callback target reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Corrected RAM xref:** `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`  
**Disposition:** RECORD_ONLY. No generated graph/register/index products were changed.

## Scope

This pass addresses only the two R6-indirect call instructions in `sub_3458`:

- `0x35C4`: record slot `+8`
- `0x35F8`: record slot `+12`

The dispatch record base is `0x4D84`, stride `0x18`, with seven valid indices `0..6`. The accepted SID lookup and the table contents are both in the pinned listing.

## Selector provenance and input domain

At `0x348C–0x349E`, the first byte of the selected receive buffer is read. If either high bit in mask `0xC0` is set, the routine substitutes `0xFF`. Otherwise it indexes the ROM byte table at `0x4E2C`. The result is compared with `0xFF` at `0x34A4–0x34AC`.

- `0xFF` takes the error/NRC route at `0x34B0–0x34B8`; it bypasses the record-dispatch path at `0x3574`.
- Accepted table values are exactly the seven record indices:
  - SID `0x10` → 0
  - SID `0x21` → 1
  - SID `0x27` → 2
  - SID `0x31` → 3
  - SID `0x34` → 4
  - SID `0x35` → 5
  - SID `0x3E` → 6
- Other SID-table entries are `0xFF` and do not reach either indirect call.

The selected index is stored at `FFFF821D` at `0x34AE`, then used to calculate `0x4D84 + 0x18*index`. This domain is local to `sub_3458`; it does not establish the selector domain for the separate `sub_36A6` sites.

## Site 1 — `0x35C4` (slot `+8`)

The routine loads the record's `+8` pointer at `0x35BC), tests R6 at `0x35BE), and branches to the common continuation `loc_35DE` when it is zero (`0x35C0)). The indirect call at `0x35C4` is therefore reached only for a nonzero slot.

For every accepted index 0..6, the `+8` dword is zero:

| Record index | Slot address | Value |
|---:|---:|---:|
| 0 | `0x4D8C` | `0x00000000` |
| 1 | `0x4DA4` | `0x00000000` |
| 2 | `0x4DBC` | `0x00000000` |
| 3 | `0x4DD4` | `0x00000000` |
| 4 | `0x4DEC` | `0x00000000` |
| 5 | `0x4E04` | `0x00000000` |
| 6 | `0x4E1C` | `0x00000000` |

**Disposition:** no valid SID/index path invokes the `JSR @R6` at `0x35C4`. Invalid SID values are rejected before this record lookup. This is a statically guarded no-target observation, not a resolved callee. It can be removed from the unresolved call register when the generated products are next reconciled.

## Site 2 — `0x35F8` (slot `+12`)

The common continuation at `0x35DE` advances R11 from record base to slot `+12`; `0x35F4` loads the slot pointer and `0x35F8` calls R6. For accepted indices 0..6, the table provides these seven possible static targets:

| Record index | SID | Slot address | Target |
|---:|---:|---:|---|
| 0 | `0x10` | `0x4D90` | `loc_3EC6` / `0x3EC6` |
| 1 | `0x21` | `0x4DA8` | `loc_22E8` / `0x22E8` |
| 2 | `0x27` | `0x4DC0` | `loc_22AC` / `0x22AC` |
| 3 | `0x31` | `0x4DD8` | `loc_1586` / `0x1586` |
| 4 | `0x34` | `0x4DF0` | `loc_1D64` / `0x1D64` |
| 5 | `0x35` | `0x4E08` | `loc_1620` / `0x1620` |
| 6 | `0x3E` | `0x4E20` | `loc_40FE` / `0x40FE` |

A separate record-status/mask gate at `0x3590–0x35A2` controls whether the handler path is selected. The table establishes the bounded target set; it does not prove that any one branch condition or runtime frame occurs.

The callback arguments are also statically visible: R9 is incremented before the call at `0x35E4), and the JSR delay slot at `0x35FA` copies R9 into R4. The callback therefore receives the selected buffer pointer plus one; R5 is the frame length minus one.

**Disposition:** seven possible static targets are established for the single instruction at `0x35F8`. They are alternatives for one machine callsite, not seven distinct call instructions or observed executions. Function-boundary status of the destination labels is not adjudicated here.

## Separate `sub_36A6` sites remain open

This pass does not close `0x3718), `0x384C`, or `0x3CCA).

For the two `sub_36A6` sites, the selectors are read from `FFFF8221` and `FFFF8225`, not from the locally validated SID map above. The corrected RAM xref records direct byte writes of `0xFF` to those bytes at `0x291A), `0x3656), `0x2922), and `0x3682). The corrected longword destinations at `0x2BF36), `0x2BF74), `0x2BF92), `0x33EC4), `0x2BF96), `0x2BFDE), and `0x33ECA` overlap the corresponding dwords and must be considered separately. These phase/progression values can place zero in the selector byte; they do not establish a general 0..6 index range.

Thus a known selector value of `0xFF` is out of the seven-record domain. At `0x3718), the local null check does not make the out-of-range load a safe table lookup; at `0x384C), there is no local null check before the call. The exact upstream selector provenance and any computed/indirect writers remain open. No inference is transferred from `sub_3458`'s SID table to those sites.

## Reconciliation boundary

The current published call graph remains Batch 13: 6,436 resolved edges and 121 unresolved observations (13 R6 + 108 non-R6). This record does not change those products or counts. The two `sub_3458` observations remain in the generated unresolved register pending a separate graph/summary/relationship reconciliation.

No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, hardware, or tooling was changed.

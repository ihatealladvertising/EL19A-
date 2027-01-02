# EL19A R6 sub_B49D0 bounded callback-table reconciliation V1

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** TARGET-BOUNDED / RECORD_ONLY. Generated graph, unresolved register and counters are not changed by this note.

## Result

This pass reconciles the two unresolved R6 sites in `sub_B49D0`:

- `0xB4B3C`: statically suppressed for every command-map output that can reach the descriptor table. The first callback pointer (`record +8`) is zero for all 23 reachable descriptor IDs, and the local null test branches around the JSR.
- `0xB4B70`: bounded to 23 possible code targets through the second callback pointer (`record +12`). The translation map emits IDs `0` and `2..23`; it never emits ID 1. Every reachable `+12` pointer is nonzero and each target address begins a CODE row in the pinned listing.

No runtime invocation or specific target selection is claimed.

## Caller parameter and RAM source selection

The pinned listing has two direct callers of `sub_B49D0`:

- `0xB4D86`, delay slot `0xB4D88: mov #1,r4` — R4=1.
- `0xB4DB8`, delay slot `0xB4DBA: mov #0,r4` — R4=0.

At `0xB49E4`, R12 is `extu.b(R4)`. At `0xB49F0`, R10 is loaded from the two-element ROM pointer array at `0x163A4 + 4*R12`:

| R12 | ROM pointer-array slot | Selected RAM command-byte source |
|---:|---:|---:|
| 0 | `0x163A4` | `FFFF3BA4` |
| 1 | `0x163A8` | `FFFF3DBC` |

The second caller parameter is therefore exactly bounded to 0/1 by the current direct caller set; this does not make either RAM command byte's value statically constant.

## Command-byte translation and index domain

The command byte is read from `[R10]` at `0xB4A04`. The code applies mask `0xC0`:

- When `(command & 0xC0) == 0`, the byte indexes the 64-byte table at `0x165F0`.
- When `(command & 0xC0) == 0x80`, the code indexes the second 64-byte table at `0x16630), using `command - 0x80`.
- When the masked value is `0x40` or `0xC0`, the code selects `0xFF` rather than indexing either 64-byte table.

The resulting byte is stored in `FFFF3DA5` at `0xB4A3A`. At `0xB4A30–0xB4A42`, `0xFF` is recognized as the reject sentinel and branches to the `sub_B512A` fallback path at `0xB4B4E), bypassing both R6 dispatch instructions. Only non-`0xFF` outputs proceed to descriptor indexing.

The complete 128-byte mapping table `0x165F0..0x1666F` emits the following unique non-sentinel IDs:

`0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23`.

Thus the descriptor index domain is `{0} ∪ [2,23]`; ID 1 is not emitted. This is a complete bound derived from the ROM map and the local `0xFF` gate, not an assumption based solely on the apparent record count.

## Descriptor table

The descriptor records begin at `0x163B0), have a `0x18`-byte stride, and occupy exactly `[0x163B0,0x165F0)` (24 records). `sub_B49D0` sets R9 to `0x163A4`; the `+0x0C` table offset gives the record base `0x163B0`.

For a translated ID `i`, the routine computes `24*i` and accesses:

- optional first callback: `U32[0x163B8 + 24*i]` (record `+8`);
- fallback callback: `U32[0x163BC + 24*i]` (record `+12`).

Every reachable ID's `+8` pointer is `0x00000000`. The `+12` pointers are:

| ID | `+8` first callback | `+12` fallback callback |
|---:|---:|---:|
| 0 | `0x00000000` | `0x000B5428` |
| 2 | `0x00000000` | `0x000B6AC8` |
| 3 | `0x00000000` | `0x000B5818` |
| 4 | `0x00000000` | `0x000B68F8` |
| 5 | `0x00000000` | `0x000B5928` |
| 6 | `0x00000000` | `0x000B66AC` |
| 7 | `0x00000000` | `0x000B6BC8` |
| 8 | `0x00000000` | `0x000B7AA6` |
| 9 | `0x00000000` | `0x000B6ED8` |
| 10 | `0x00000000` | `0x000B5DEC` |
| 11 | `0x00000000` | `0x000B7E24` |
| 12 | `0x00000000` | `0x000B7B88` |
| 13 | `0x00000000` | `0x000B75A4` |
| 14 | `0x00000000` | `0x000B5524` |
| 15 | `0x00000000` | `0x000B8A8C` |
| 16 | `0x00000000` | `0x000B9F98` |
| 17 | `0x00000000` | `0x000BAAB4` |
| 18 | `0x00000000` | `0x000BABB0` |
| 19 | `0x00000000` | `0x000BAE96` |
| 20 | `0x00000000` | `0x000BB36C` |
| 21 | `0x00000000` | `0x000BB4CC` |
| 22 | `0x00000000` | `0x000BB69C` |
| 23 | `0x00000000` | `0x000BC638` |

The nonzero `+12` pointers at all 23 reachable IDs were independently located as CODE rows at their exact destination addresses in the pinned listing. This establishes static address targets; it does not by itself promote every target to an independently adjudicated function extent or establish semantic identity.

## Callsite dispositions

### `0xB4B3C` — first callback

At `0xB4B34`, R6 receives `U32[0x163B8 + 24*ID]`. The `tst` at `0xB4B36` and `bt/s` at `0xB4B38` skip the call when R6 is zero. The delay slot at `0xB4B3A` stores the loaded pointer in the local stack slot.

Since every possible non-sentinel ID has a zero `+8` pointer, `0xB4B3C` is statically unreachable through the bounded mapping path. The `0xFF` sentinel takes the separate `sub_B512A` route before reaching this load. Disposition: **statically suppressed**, not a call to address zero.

### `0xB4B70` — fallback callback

With the `+8` pointer zero, control reaches `loc_B4B56`. It reads the translated ID from `FFFF3DA5`, advances R9 to the `+0x18) descriptor row, computes `24*ID`, and loads the `+12` pointer at `0xB4B6C`. The JSR at `0xB4B70` has no local null test, but all IDs that the translation map can emit have nonzero `+12` pointers.

The complete 23-target alternative set for this one machine callsite is:

`0xB5428, 0xB6AC8, 0xB5818, 0xB68F8, 0xB5928, 0xB66AC, 0xB6BC8, 0xB7AA6, 0xB6ED8, 0xB5DEC, 0xB7E24, 0xB7B88, 0xB75A4, 0xB5524, 0xB8A8C, 0xB9F98, 0xBAAB4, 0xBABB0, 0xBAE96, 0xBB36C, 0xBB4CC, 0xBB69C, 0xBC638`.

The delay slot at `0xB4B72` passes R10 in R4. The pointer values and bounded alternative set are target-proven; branch feasibility, runtime frequency, and semantic behavior of each target remain open.

## Reconciliation boundary

The latest generated call graph is **Batch 14**: 6,443 resolved edges; 119 unresolved observations (11 R6 + 108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships.

This note is evidence-only. It identifies `0xB4B3C` as statically suppressed and supplies the 23 possible destinations for `0xB4B70`, but it does not update the generated unresolved register, graph edges, summary, nodes or typed relationships. The two sites remain in the published Batch 14 unresolved ledger pending a synchronized follow-up reconciliation.

No ROM, calibration, XML/XDF/A2L, annotated listing, ECU state, hardware, or tool configuration was changed.

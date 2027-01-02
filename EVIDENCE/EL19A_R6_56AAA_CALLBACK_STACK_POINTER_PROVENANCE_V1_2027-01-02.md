# EL19A R6 callback stack-pointer provenance — 0x575F8 / 0x577BE / 0x577E4

**Date:** 2027-01-02  
**Workstream:** WO90394 / Master Function Atlas / R6 indirect-call reconciliation  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** TARGET-RESOLVED / RECORD_ONLY. Generated graph products and the unresolved register were not modified.

## Result

All three R6 indirect-call instructions reload the same stack-local function pointer at `[SP+0x20]` in the active callback frame rooted at the `0x56B38/0x56B3C` entry region. Both control-flow arms that initialize this slot store the literal ROM value `0x00021AC0`, identified by `off_573C0` as `sub_21AC0`.

- `0x575F8`: R6 = `U32[SP+0x20] = 0x21AC0`.
- `0x577BE`: R6 = `U32[SP+0x20] = 0x21AC0`.
- `0x577E4`: R6 = `U32[SP+0x20] = 0x21AC0`.

These are three distinct machine callsites with one fixed static target. No caller-supplied callback pointer or indexed target set is involved at these sites.

## Stack-frame and seed proof

The callback frame begins at `0x56B3C`:

- `0x56B3C–0x56B4E` saves R8–R14, PR, MACL and GBR.
- `0x56B54` allocates `0x78` bytes on R15.
- The stack slot at `SP+0x20` is therefore within this frame.

The selector at `0x571A6` splits into two paths which reconverge at `loc_571EC`:

**Path A — `0x571AA–0x571D6`:**
- `0x571B0`: `mov.l off_573C0,r13`; the literal at `0x573C0` is `0x00021AC0`.
- `0x571B6`: stores R13 to `[SP+0x20]`.
- `0x571BC` and `0x571CA` then directly call R13; their comments and literal provenance identify `sub_21AC0`.

**Path B — `loc_571D8–0x571EA`:**
- `0x571E4`: `mov.l off_573C0,r2`; the same literal is `0x00021AC0`.
- `0x571EA`: stores R2 to `[SP+0x20]`.
- This path also reaches `loc_571EC`.

The two branch arms therefore establish the same value, not two alternative callback identities.

## No intervening slot replacement

The pinned listing's explicit stack-relative `[SP+0x20]` references within the active frame show the two stores above (`0x571B6`, `0x571EA`) and subsequent reads. No intervening store replaces this slot before the three R6 callsites. The frame's later helper calls are balanced call/return sequences; the local frame remains active. The three callsites load from that same slot:

| Callsite | R6 load | Indirect call |
|---|---|---|
| `0x575F8` | `0x575F0: mov.l @(0x20,r15),r6` | `jsr @r6` |
| `0x577BE` | `0x577B6: mov.l @(0x20,r15),r6` | `jsr @r6` |
| `0x577E4` | `0x577DE: mov.l @(0x20,r15),r6` | `jsr @r6` |

Their delay slots still carry the site-specific MACL value into R1; this does not change the call target.

## Callsite-local conditions and arguments

The static branches are retained as path conditions only; this note does not claim runtime execution:

- `0x575F8` is reached only on the nonzero test at `0x575E6–0x575E8` and after the preceding byte-quantity comparison. It calls with R0=`0x0A`; the immediately preceding `mul.l R14,R2` is copied to R1 by the delay slot.
- `0x577BE` is reached on the nonzero `R12` path after `0x577A6–0x577B0`. R0 is the sign-extended R10 value; the delay slot copies the MACL result of `R9 * 0x1F4` into R1.
- `0x577E4` is reached when the sign-extended R14 value tested at `0x577D4–0x577D8` is nonzero. The delay slot copies the MACL result of `R8 * 0x1F4` into R1.

## Disposition and scope boundary

The exact R6 target for each of these three instructions is `sub_21AC0`. They can be removed from the unresolved R6 register when the generated call graph and its summary/node/relationship products are reconciled together.

This note does not close other indirect-call sites in the wider callback frame (for example, R2/R5/R10 call instructions) unless those sites are separately reconciled. It also does not decide the broader function-boundary naming of the `0x56AAA` / `0x56B38` region; the proven item here is the active stack slot's exact pointer provenance.

**Current published graph status remains Batch 13:** 6,436 resolved edges; 121 unresolved observations (13 R6 + 108 non-R6). These totals are unchanged by this RECORD_ONLY note. No ROM, calibration, A2L, XML/XDF, annotated listing, ECU state, hardware, or tooling was changed.

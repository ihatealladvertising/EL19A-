# EL19A FFFF2CAC / FFFF2CAE — paired peripheral-sample producer trace (V1)

**Disposition:** RECORD_ONLY — both immediate UWORD producer paths are now established; signal identities, physical units and runtime cadence remain unresolved.  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 big-endian.  
**Routine:** `loc_252E4`, ROM `0x252E4`–`0x253A0`.  
**Related traces:** FFFF9932 producer V1; FFFF9936 producer V1; FFFF2CAC producer V1; FFFF9858 / FFFF9878 query-source provenance V1.

## Target and listing identity

- ROM: 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: 27,045,080 bytes; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- The pinned target ROM was extracted from `EVIDENCE/mr18bin.zip`; both file hashes were independently recomputed.
- Listing-emitted bytes in `[0x252E4,0x253A0)`: **188 bytes checked, zero mismatched rows**.

## Paired stores

The routine calls `sub_2AA64` twice. Each selector is supplied in the JSR delay slot, and each helper result is explicitly zero-extended and divided by 64 before storage.

| Destination | Helper call / selector | Arithmetic | Store PC / opcode |
|---|---|---|---|
| `UWORD[FFFF2CAC]` | JSR `0x2537A`; delay slot `0x2537C`: `R4=0x07` | `U16(sub_2AA64(0x07)) >> 6` | `0x25388`, `25 21`, `mov.w r2,@r5` |
| `UWORD[FFFF2CAE]` | JSR `0x2538A`; delay slot `0x2538C`: `R4=0x16` | `U16(sub_2AA64(0x16)) >> 6` | `0x25398`, `81 51`, `mov.w r0,@(2,r5)` |

At both calls, `R5=FFFF2CAC`. The second store's effective address is therefore `FFFF2CAC+2 = FFFF2CAE`; it is a distinct UWORD field, not an alias of the first word.

### Instruction pins

- `0x2537A`: `4E 0B`, `jsr @r14 ; sub_2AA64`.
- `0x2537C`: `E4 07`, delay-slot selector `0x07`.
- `0x2537E`: `62 0D`, `extu.w r0,r2`.
- `0x25382`, `0x25384`, `0x25386`: `42 09` ×3, logical shift right by six.
- `0x25388`: `25 21`, UWORD store to `FFFF2CAC).
- `0x2538A`: `4E 0B`, second `jsr @r14 ; sub_2AA64`.
- `0x2538C`: `E4 16`, delay-slot selector `0x16`.
- `0x2538E`: `60 0D`, `extu.w r0,r0`.
- `0x25392`, `0x25394`, `0x25396`: `40 09` ×3, logical shift right by six.
- `0x25398`: `81 51`, UWORD store to `FFFF2CAC+2 = FFFF2CAE).

The helper returns an unsigned word in R0 (its return path includes `extu.w` at `0x2AB26`). The caller's explicit zero-extension and three logical two-bit shifts make both destination expressions unambiguous.

## Relevance to the query chain

The immediate producer equations in the two existing downstream traces are:

- `FFFF9932 = U16(S16[FFFF2CAC] - S16[FFFFB2E2])`.
- `FFFF9936 = U16((2 × U16[FFFF2CAE]) - S16[FFFFB2E4])).

Thus the previously open immediate producer of `FFFF2CAE` is now found. These two source words feed separate expressions and have different signedness treatment; do not collapse them into one sample or one physical signal.

The later `FFFF9858` calculation consumes the branch-adjusted `FFFF9932/FFFF9936` candidates under its state/status gates and applies the stateful `FFFF10FC` ceiling. The `FFFF992E → FFFF9878` snapshot then supplies the UWORD query used by multiple calibration readers, including the `0x10206/0x10226` and Trustful alternate curve family.

## Boundaries

- Selector IDs `0x07` and `0x16) are proven call arguments; no ADC channel name or sensor identity is inferred from the selector numbers.
- The exact peripheral/register mapping and physical meaning of either returned sample remain unresolved.
- This establishes the two stores in this routine only. It is not a whole-ROM writer census and does not prove uniqueness.
- Invocation cadence, dispatcher path and snapshot freshness are not established.
- No calibration XML, ROM, listing, donor A2L, calibration inventory or physical conversion was modified.

**Disposition:** the immediate producers of both `FFFF2CAC` and `FFFF2CAE` are established; physical semantics and scheduling remain raw/unresolved.

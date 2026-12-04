# EL19A FFFFB2E2 — sub_64E18 Bounded State-Update Trace (V1)

**Disposition:** RECORD_ONLY — two direct UWORD update alternatives in one multi-writer routine.
**Target:** UWORD RAM address `0xFFFFB2E2`.
**Routine:** `sub_64E18@0x00064E18`.
**Direct stores:** `0x00064EE2` and `0x00064F84`.
**Trace date:** 2026-12-04.

## Result

`sub_64E18` reads the retained UWORD state `S=U16[FFFFB2E2]` and uses candidate `P=U16[FFFF2F7E]` to select one of two update paths. The decrease path is selected when `P<S`; the increase path is selected when `P>=S`, but only after a shared set of validity/status checks. The routine also uses `U16[FFFF9934]`, `U16[FFFFB2E4]`, `U16[FFFF2F8A]`, ROM thresholds, and status bytes to decide whether the state may be changed.

Exact update equations at the two direct writer sites:

- **Decrease (`0x64EE2`):** when `P<S` and `U8[FFFF38EB]==0`, write `S' = max_u16(P, (S>=24 ? S-24 : 0xFFFF))`.
- **Increase (`0x64F84`):** when `P>=S`, the shared validity gates pass, and `U8[FFFF38EA]==0`, write `S' = min_u16(S+1, 0xFFFF)`.

Each successful update also writes the 16-bit complement `~S'` (low 16 bits) to UWORD `FFFFB320`. These paths are conditional update alternatives, not a single unconditional producer expression. Four other direct writer sites and the indirect serial path remain outside this trace.

## Initial candidate and validity gates

At entry, `GBR=0xFFFFB2E0`. The routine loads `A=U16[FFFF9934]` and `S=U16[FFFFB2E2]`, then compares `A>=S`.

- If `A>=S` **and** `U8[FFFF1E4A].bit2==0`, the routine seeds the candidate `P=U16[FFFF2F7E]` with the current state `S` at `0x64E40`.
- Otherwise it calls `sub_64FB6` at `0x64E42`. The producer/contents of `P` on that helper path remain outside the scope of this work order.

The routine then prepares status byte `FFFF35F2`. Its bit 0 is cleared only when all of these conditions are met: `FFFF99F1.bit7==1`, `FFFF99F1.bit6==0`, `U8[FFFF858A]>=0x64`, and `FFFF35E5.bit3==0`. If any fails, bit 0 is set. The value is written back to `FFFF35F2` at `0x64E80`.

Next, `A=U16[FFFF9934]` must satisfy the inclusive raw range `0x003C <= A <= 0x03C4`: the lower threshold is UWORD ROM `0x91C6=0x003C`; the upper threshold is UWORD ROM `0x91C2=0x03C4`. If either comparison fails, the routine takes the non-update/exit path.

After the range checks, the following status conditions must also hold to reach the P-versus-S update selector:

- `U8[FFFF35F2].bit0==0` (if set, branch to exit);
- `U8[FFFF35CD].bit2==1` (if clear, branch to exit).

The routine then loads `P=U16[FFFF2F7E]` and `S=U16[FFFFB2E2]`. If `P>=S`, it enters the increase path; otherwise it enters the decrease path.

## Decrease path — store at 0x64EE2

The decrease path is reached when `P<S`. It sets byte `FFFF38EA` to `0x14`, reads byte `FFFF38EB`, and performs no state update if that byte is nonzero. The update therefore requires `U8[FFFF38EB]==0`.

When enabled, it computes `S-24` in a signed 32-bit register. If the result is negative (`S<24`), the code substitutes `0xFFFFFFFF`; otherwise it retains `S-24`. It then compares that result as an unsigned word with `P` and chooses the greater value. The low word is stored to `FFFFB2E2` at `0x64EE2`.

Equivalent expression:

`S' = max_u16(P, (S >= 24 ? S - 24 : 0xFFFF))`

Immediately afterward, `NOT` forms the complement and the low word is stored to `FFFFB320` at `0x64EE6`. The path then writes byte `0x96` to `FFFF38EB` before returning.

## Increase path — store at 0x64F84

The increase path is entered when `P>=S`. It first writes byte `0x96` to `FFFF38EB`. It reads `U16[FFFFB2E4]` and constructs:

- `R5 = min_u16(U16[FFFFB2E4] + 2, 0xFFFF)`;
- `R4 = min_u16(S + 2, 0xFFFF)`.

The flag byte `U8[FFFF1E4A]` determines whether additional bounds are required:

- If `FFFF1E4A.bit3==0` **and** `FFFF1E4A.bit2==1`, the routine skips the two additional comparisons.
- Otherwise it requires both `U16[FFFF2F8A] <= R5` and `P > R4`; if either fails, it exits without changing `FFFFB2E2`.

At `0x64F70`, it reads `U8[FFFF38EA]`. A nonzero value exits without an update; therefore the final update gate is `U8[FFFF38EA]==0`.

When all required gates pass, it computes `S+1`, clamps values above `0xFFFF` to `0xFFFF`, and stores the UWORD at `0x64F84`:

`S' = min_u16(S + 1, 0xFFFF)`

The low 16 bits of `NOT S'` are stored to `FFFFB320` in the delay slot at `0x64F8A`.

## Addresses, companion state and thresholds

| Item | Address / PC | Verified role in this routine |
|---|---|---|
| Current state `S` | UWORD `FFFFB2E2`; reads `0x64E2A`, `0x64EB6` | State input and update target |
| Initial comparison input `A` | UWORD `FFFF9934`; reads `0x64E26`, `0x64E82` | Initial candidate comparison and range validation |
| Working candidate `P` | UWORD `FFFF2F7E`; read `0x64EB4`, `0x64ED4` | Floor / increase-decrease selector |
| Companion input | UWORD `FFFFB2E4`; read `0x64EB6`, `0x64F28` | Upper-neighbour value used in increase bounds |
| Additional bound | UWORD `FFFF2F8A`; read `0x64F5E` | Upper check on the increase path |
| Complement word | UWORD `FFFFB320`; writes `0x64EE6`, `0x64F8A` | Low-16 complement of each newly stored state |
| Lower `A` threshold | ROM UWORD `0x91C6=0x003C` | `A` must be at least this value |
| Upper `A` threshold | ROM UWORD `0x91C2=0x03C4` | `A` must not exceed this value |

No physical interpretation is assigned to these words or status bits.

## Invocation context

The annotated listing contains a direct `BSR sub_64E18` at `0x64CD6` inside `loc_64CC4`. The big-endian pointer-table word at ROM `0x217C8` is `0x00064CC4`, pointing to that routine entry. `loc_64CC4` calls `sub_64CEE`, then `sub_64E18`, then `sub_6502C`, followed by other routines. This establishes static call order within that entry, not runtime frequency, periodic scheduling, or timing relative to unrelated paths.

## Evidence pins and byte validation

- Target ROM: repository-root `VERSA f501.bin`, 1,048,576 bytes; MD5 `46991697c502052752a2cabcb84c9e27`; SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Independent ROM/LST comparison for `[0x64E18,0x64FB6)`: 414 listing-emitted bytes checked, zero mismatches.
- Independent ROM/LST comparison for direct caller instruction `[0x64CD6,0x64CD8)`: 2 bytes checked, zero mismatches. Raw bytes at the two target stores are `C1 01` at `0x64EE2` and `C1 01` at `0x64F84`; paired complement stores are `C1 20` at `0x64EE6` and `0x64F8A`.
- Raw target ROM UWORDs: `ROM[0x91C2]=0x03C4` (`03 C4`); `ROM[0x91C6]=0x003C` (`00 3C`).
- Corrected writer cross-reference: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`; direct writer rows at `0x64EE2` and `0x64F84` are consistent with the routine's GBR-relative stores.

## Open boundaries

- The exact producer semantics and runtime refresh of candidate `FFFF2F7E` through `sub_64FB6` are not expanded here.
- The producers and update timing of `FFFF2F8A`, `FFFFB2E4`, `FFFF9934`, and the status/flag bytes are not traced here.
- The two direct writer alternatives in `sub_65604` (`0x656C2`, `0x656DC`) remain unresolved.
- The serial/pointer-mediated `sub_5D2AC` path can write through a caller-provided pointer and remains unresolved.
- No global writer uniqueness, callback cadence, sensor identity, physical units, donor semantics or calibration meaning is claimed.

## Change controls

This is additive evidence only. No ROM, listing, calibration XML, calibration inventory, workbook, donor A2L, shared query crosswalk, or Findings file was changed.


## Post-close correction — source byte address (2026-12-04)

The status input byte is **FFFF99F1**, not FFFF99F0. The listing literal `word_64EF2` at ROM PC `0x64EF2` contains `99 F1`; the instruction at `0x64E46` loads that word into R2 and the instruction at `0x64E4C` reads the byte through R2. The status-bit tests at `0x64E52` and `0x64E58` therefore operate on `U8[FFFF99F1]`. The earlier report used the adjacent RAM address by mistake. This correction changes only the source-byte address; the previously corrected bit polarities, branch conditions, update equations, ROM thresholds and unresolved boundaries remain unchanged.

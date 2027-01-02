# EL19A sub_86D9C R5 fixed-helper callsite resolution — 2027-01-02

## Scope and target identity

This is a bounded static call-target adjudication for the 21 unresolved `JSR @R5` observations in the listing region `0x873B8–0x875BE`. It does not expand function boundaries, classify the containing routine's physical purpose, change calibration data, or claim live execution.

Target: Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
- ROM MD5: `46991697c502052752a2cabcb84c9e27`
- Pinned annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Target provenance

The listing establishes the helper address before the unresolved call cluster:

1. At `0x873A8`, `mov.l off_8755C,r5` resolves to literal `0x000224EC`.
2. The immediately following `JSR @R5` at `0x873AE` is annotated `sub_224EC`. Its delay slot at `0x873B0` stores R5 to the local stack slot `@(-h'FF1C+arg_FF58,r15)`.
3. At `0x873D4`, the same `off_8755C` literal is loaded into R5 again; the direct `JSR @R5` at `0x873D8` is also annotated `sub_224EC`. Its delay slot at `0x873DA` stores the same pointer into the same stack slot.
4. Each of the 21 sites below reloads R5 from that exact stack slot immediately before `JSR @R5`. The call delay slot sets R4 or otherwise continues the existing argument sequence; it does not replace R5.
5. A bounded pinned-listing search for the exact stack operand found the two stores at `0x873B0` and `0x873DA`, the 21 reloads paired with these 21 JSR sites, and one unrelated stack operand at `0x8C182` using a different offset. No other writer to this exact slot was found in the listing search.

The two literal-backed direct calls therefore anchor the saved pointer value to `0x224EC`; the reload/call pairs carry that same fixed helper address to all 21 sites. This is target-proven fixed-helper register provenance, not a dynamic callback or selector table.

## Resolved callsites

All 21 unresolved observations are reclassified from `UNRESOLVED_INDIRECT_CALL` to fixed-helper calls targeting `sub_224EC` at `0x000224EC`:

| Call PC | Register | Target | Provenance |
|---:|---|---|---|
| `0x873B8` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x873C2` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x873E6` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x873F4` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x87412` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x87422` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x87442` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x8744E` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x8746C` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x8747A` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x8748A` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x87498` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x874A6` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x874B4` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x874C2` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x874D0` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x874E0` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x87580` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x8759E` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x875AE` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |
| `0x875BE` | R5 | `sub_224EC` (`0x224EC`) | Reload from the saved fixed-helper stack slot |

## Atlas reconciliation

- Existing index ownership places these PCs within the current `sub_86D9C` candidate interval. That interval remains `INDEX_DERIVED_CANDIDATE_UNADJUDICATED`; this work does not promote or shorten it.
- Target address `0x224EC` already exists in the index as `FN_0224EC / sub_224EC`. Its existing function extent also remains index-derived; only the call-target address is adjudicated here.
- Add 21 resolved call-graph rows, remove these 21 rows from the unresolved register, retain the original callsite node IDs with resolved status, remove their 21 `CALLTARGET_UNKNOWN_*` placeholders, and replace their 21 unresolved graph edges with fixed-helper call edges.
- Function-call counters change by +21 outgoing calls for `sub_86D9C` (24 → 45) and +21 incoming calls for `sub_224EC` (601 → 622). No other counters or access rows change.

## Limits

This resolves only the 21 call targets listed above. It does not establish the physical purpose of `sub_86D9C`, infer the meaning of its R4 arguments, promote either index-derived function extent, infer hardware endpoints, or establish runtime reachability. No ROM, calibration, XML/XDF, disassembly, ECU state, or hardware is changed.

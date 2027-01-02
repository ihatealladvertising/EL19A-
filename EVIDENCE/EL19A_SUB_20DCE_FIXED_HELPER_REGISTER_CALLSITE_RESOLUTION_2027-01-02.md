# sub_20DCE fixed-helper register callsite resolution

**Date:** 2027-01-02  
**Work order:** WO90394 — additive, read-only static-call reconciliation  
**Target:** Nissan VERSA f501.bin / FID `8CMCKRN5` / SH7058–SH705822N  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Disposition:** `TARGET_PROVEN_FIXED_HELPER_REGISTER_CALLSITES`; no ROM, calibration, XML/XDF, generator, ECU or hardware change.

## Finding

Ten register-indirect JSR observations inside the locally boundary-adjudicated `sub_20DCE` are fixed helper calls. They are not unresolved runtime callbacks and do not add callback-table entries.

### Register provenance

- At `0x20E18`, `mov.l off_20E78,r11` loads the literal `0x0002245C`. This establishes R11 as the address of `sub_2245C`.
- At `0x20E32`, `mov.l off_20EA0,r9` loads the literal `0x00021F3C`. This establishes R9 as the address of `copy_longwords_by_size`.
- A bounded LST search over the enclosing `sub_20DCE` body finds these as the only direct loads of R11 and R9, respectively; the other occurrences in that body are the associated JSR instructions. The existing WO65031 indirect-transfer audit independently classifies the same ten sites as “earlier-loaded fixed helper register” calls, with R11 = `0x2245C` and R9 = `0x21F3C`.
- The helper entries are independently present in the Master Function Index as `FN_02245C` / `FN_021F3C`. Their helper names and argument contracts are retained; no physical, actuator or sensor meaning is inferred.

### Exact callsite mapping

| Call PC | Register | Resolved target | Evidence at callsite |
|---:|---|---|---|
| `0x21000` | R11 | `sub_2245C` (`0x2245C`) | Fixed R11 literal loaded at `0x20E18`; the copy length is set in the JSR delay slot. |
| `0x210D0` | R11 | `sub_2245C` (`0x2245C`) | Same unchanged R11 helper pointer; length is set in the delay slot. |
| `0x210E8` | R11 | `sub_2245C` (`0x2245C`) | Same unchanged R11 helper pointer; length is set in the delay slot. |
| `0x21234` | R11 | `sub_2245C` (`0x2245C`) | Sets R2 = `FFFF1D12`, R1 = `FFFF1CA8`, R0 = `0x6A`; performs the established post-callback byte snapshot copy. |
| `0x2123C` | R11 | `sub_2245C` (`0x2245C`) | Copies the 8-byte `FFFF33E6 → FFFF33DE` block. |
| `0x21244` | R11 | `sub_2245C` (`0x2245C`) | Copies the 8-byte `FFFF33E6 → FFFF33EE` block. |
| `0x2124C` | R9 | `copy_longwords_by_size` (`0x21F3C`) | Fixed R9 literal loaded at `0x20E32`; copies `FFFF3454 → FFFF33F8` with length `0x5C`. |
| `0x21254` | R9 | `copy_longwords_by_size` (`0x21F3C`) | Same unchanged R9 helper pointer; copies `FFFFB4A8 → FFFFB374` with corrected length `0x5C`. |
| `0x21270` | R11 | `sub_2245C` (`0x2245C`) | Copies the 11-byte block addressed through R2 after the preceding `FFFF1E5C` field-shuffle. |
| `0x21284` | R11 | `sub_2245C` (`0x2245C`) | Sets R2 = `FFFF3628`, R1 = `FFFF3616`, R0 = `0x12`; copies the 18-byte post-sweep state snapshot. |

The exact argument setup and transfer sizes remain source-PC facts; names such as “state”, “snapshot” or “helper” do not establish the physical meaning of the copied fields.

## Graph and unresolved-register disposition

The ten former unresolved observations at PCs:

`0x21000, 0x210D0, 0x210E8, 0x21234, 0x2123C, 0x21244, 0x2124C, 0x21254, 0x21270, 0x21284`

are to be reclassified as resolved register-indirect helper calls, with exact target edges to `FN_02245C` or `FN_021F3C`. Their `CALLTARGET_UNKNOWN_*` placeholders are no longer required. The original `CALLSITE_*` identifiers are retained and retyped as resolved callsite observations.

The call graph receives ten `jsr_reg_ann` rows. The unresolved register loses exactly these ten observations; all other unresolved calls remain untouched. The function call summary is recomputed from the updated call graph. No ROM/RAM access row or function extent is changed by this callsite-only reconciliation.

## Evidence identities

- `CONTROL/WO65031.md` — blob `24fabe89665fd51d39b1465727df025df762ac74` (independent residual indirect-transfer audit; identifies all ten sites as earlier-loaded fixed helper registers).
- `CONTROL/WO65103.md` — blob `13cb4c356591abdcd415f12bd4fa0277696402e1` (copy helper contracts, pinned-LST byte concordance and the `0x21254` length correction).
- `EVIDENCE/EL19A_SEQUENTIAL_CALLBACK_TABLE_AND_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_05_2027-01-02.md` — blob `e0e6d1f02b7842107251289ce71dbe2594159f97` (current local `sub_20DCE` function boundary).
- `EVIDENCE/EL19A_WO90233_FFFF1D3E_INDEXED_WRITER_AUDIT_V15.md` — blob `b7dedfd5ac5eea304886060b5a876d273f55bc4a` (post-callback `0x21234` source/destination/count setup).
- `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` — blob `e922a4ab2e30bc83d336df53ec919e812cd54779` (post-sweep snapshot ordering).

## Limits

This closes ten fixed-helper register callsites only. It does not close the other 215 unresolved observations in the whole-image register, infer physical meaning for copied RAM blocks, validate live execution, or complete the function census. WO90394 remains `IN_PROGRESS`.

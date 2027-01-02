# EL19A index-only candidate and ATU31 callback reconciliation — batch 06

**Date:** 2027-01-02  
**Work order:** [WO90394](../CONTROL/WO90394.md)  
**Target:** Nissan VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**ROM MD5:** `46991697c502052752a2cabcb84c9e27`  
**Pinned annotated listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549` (27,045,080 bytes).

This batch adjudicates the 20 remaining master-index candidates with no exact function-summary label match, closes the ATU31 sequential callback table at `0x21760`, and reconciles locally proven function extents, call ownership, and access-source ownership. It does not claim a whole-ROM function census or a complete CPU-vector map.

## 1. The 20 index-only candidates

The initial comparison contained 1,882 function-index rows and 1,993 summary rows. “Index-only” means no exact same-label row in the call summary; it does not mean the code is invalid. The disposition is:

| ROM entry | Existing label | Disposition |
|---:|---|---|
| `0x21A9C` | `alt_Poweron_Reset` | Retain as a reset/exception entry stub. It routes through the VBR hand-off; it is not treated as a conventional RTS function. Its final CPU-vector binding remains outside this local ruling. |
| `0x21F98` | `glb_21F98` | Reject as a function. It is a 16-word code-pointer table used by `copy_longwords_by_size` at `0x21F44–0x21F48`. |
| `0x22008` | `sub_22008` | Retain as a real callable helper. The call at `0x20F5A` is a register-indirect JSR whose register is loaded from a fixed literal at `0x20F58` resolving to `0x22008`. |
| `0x24C30` | `INT_WDT_ITI` | Retain as an interrupt handler: `RTE 0x24C52`, executed delay-slot NOP `0x24C54`. |
| `0x24F9C` | `alt_NMI` | Retain as an interrupt handler: `RTE 0x24FF2`, delay-slot NOP `0x24FF4`. |
| `0x28186` | `INT_ATU51_IMI5A` | Retain as an interrupt handler: `RTE 0x282C0`, delay-slot NOP `0x282C2`. |
| `0x282C4` | `INT_ATU51_IMI5B` | Retain as an interrupt handler: `RTE 0x283E4`, delay-slot NOP `0x283E6`. |
| `0x28524` | `INT_ATU11_IMI1AB` | Retain as an interrupt handler: `RTE 0x2853A`, delay-slot NOP `0x2853C`. |
| `0x28658` | `INT_ATU11_IMI1AC` | Retain as an interrupt handler: `RTE 0x28790`, delay-slot NOP `0x28792`. |
| `0x2A064` | `INT_ATU31_IMI3D` | Retain as an interrupt handler: `RTE 0x2A0FA`, delay-slot NOP `0x2A0FC`. |
| `0x2BB78` | `INT_SCI1_TXI1` | Retain as an interrupt handler: `RTE 0x2BBC8`, delay-slot NOP `0x2BBCA`. |
| `0x421AC` | `def_42112` | Reject as a function. This is the default arm of the switch dispatched from `0x42112`, inside `sub_41F60`. Extend the parent through its common return at `0x422B6` and delay slot `0x422B8`; parent extent becomes `[0x41F60,0x422BA)`. |
| `0xABADA` | `sub_ABADA` | Retain as a real six-byte helper: `not r0,r0`; `RTS 0xABADC`; delay-slot NOP `0xABADE`. The `BSRF` at `0xABACE` has a fixed displacement target of `0xABADA`. The previous interval through `0xABCE8` was too wide. |
| `0xAD094` | `INT_SCI0_RXI0` | Retain as an interrupt handler, shortened to `[0xAD094,0xAD11C)`: `RTE 0xAD118`, delay-slot NOP `0xAD11A`. Following literal words and standalone return stubs are outside this handler. |
| `0xAE2AC` | `INT_SCI2_TXI2` | Retain as an interrupt handler: `RTE 0xAE2F8`, delay-slot NOP `0xAE2FA`. |
| `0xAE2FC` | `INT_SCI2_TEI2` | Retain as an interrupt handler: `RTE 0xAE334`, delay-slot NOP `0xAE336`. |
| `0xAFB1A` | `INT_HCAN1_OVR1` | Retain as an interrupt handler, shortened to `[0xAFB1A,0xAFB7A)`: `RTE 0xAFB76`, delay-slot NOP `0xAFB78`. The following word at `0xAFB7A` is data; RTS stubs at `0xAFB7C` and `0xAFB80` are not this ISR's return. |
| `0xB00E0` | `callback_update_9A66_entries` | Reject as a function. It is a branch-target block inside the separately table-referenced entry `loc_B0060`. Promote `loc_B0060` as the callback function `[0xB0060,0xB010C)`, `RTS 0xB0108` plus R12 restore delay slot `0xB010A`. |
| `0xB010C` | `callback_clear_30_entry_flags` | Retain as a real callback entry: `[0xB010C,0xB01E2)`, `RTS 0xB01DE` plus R14 restore delay slot `0xB01E0`. |
| `0xB01F4` | `callback_process_records_dispatch_30` | Retain as a real callback entry, but expand from the old short candidate through its complete cleanup: `[0xB01F4,0xB05A8)`, `RTS 0xB05A4` plus R10 restore delay slot `0xB05A6`. The interior block label `call_sub_B0850` at `0xB0220` is not a separate function. |

Three of the 20 labels are rejected as function boundaries (`glb_21F98`, `def_42112`, `callback_update_9A66_entries`). The other 17 entries are retained as reset/exception stubs, callable helpers, interrupt-returning roots, or callback entries. A separate summary-matched candidate, `call_sub_B0850` at `0xB0220`, is also reclassified as an interior label when its parent callback extent is restored.

## 2. The 62-entry ATU31 callback table at `0x21760`

The pointer words occupy exactly `[0x21760,0x21858)`: 62 consecutive big-endian U32 entries, all unique. The owner is `sub_209A6`, entered from `INT_ATU31_IMI3A`. It loads table base `0x21760` at `0x20C56`, reads the current pointer at `0x20C5C`, executes `JSR @R2` at `0x20C5E`, increments the table pointer in the JSR delay slot at `0x20C60`, decrements its count at `0x20C62`, and loops through all 62 entries. This is a sequential status-gated callback sweep, not a selector choosing one target.

Key entries establish direct relationships to the previously disputed code:
- zero-based slot 3 / entry 4: `0x2176C → 0xB0060` (`loc_B0060`);
- slot 4 / entry 5: `0x21770 → 0xB010C` (`callback_clear_30_entry_flags`);
- slot 6 / entry 7: `0x21778 → 0xB01F4` (`callback_process_records_dispatch_30`);
- slot 37 / entry 38: `0x217F4 → 0x36814` (`loc_36814`), already reconciled in the ATU31 table-owner batch.

The 62 pointer words are distinct from the separate 122-entry `off_2187C` table owned by `sub_20DCE`. They must not be merged into a single table or counted as CPU interrupt-vector slots.

The broad WO65120 pointer scan had incorrectly classified the 61 table-word addresses other than the already reclassified `0x217F4` as `VECTOR_TO_ISR_HANDLER` edges. Those 61 edges are replaced by typed callback-table slot-target relationships; their map/source data is preserved as historical scan evidence. This local correction does not claim the remaining broad pointer-map rows are CPU vectors.

## 3. Source-PC ownership corrections

- `copy_longwords_by_size` owns both the short-copy jump-table fast path and the longer loop path: `[0x21F3C,0x21FFC)`. Its fast-path RTS is at `0x21F92` with restore in delay slot `0x21F94`; the slow-path RTS is at `0x21FF8` with restore in delay slot `0x21FFA`. The embedded 16-word table at `0x21F98` is data, not a function.
- `sub_41F60` now owns the full switch/default block through its common return at `0x422B6`.
- The `0xABCE0` RAM access is in the independent `loc_ABCDA` reset/return block, not in the tiny `sub_ABADA` helper.
- Two RAM accesses at `0xB0070` and `0xB0078` are reassigned from the previous overrun owner `sub_AFE5A` to new callback entry `loc_B0060`.
- Six RAM accesses in the `0xB0220–0xB05A8` body are owned by `callback_process_records_dispatch_30`, not by the interior `call_sub_B0850` block.

The source-PC reassignments preserve all 1,053 ROM and 22,577 RAM access records and all six RAM-shard row counts. No access is inferred from proximity; each moved record is keyed by its recorded instruction PC.

## 4. Call graph integration and limits

The table loop contributes 62 resolved alternatives at the single machine call PC `0x20C5E`; they represent the 62 sequential iterations, not 62 separate call instructions in the ROM image. The literal-backed JSR at `0x20F5A` is resolved to `sub_22008`. The ten fixed-helper calls already added in the latest main branch are preserved. Call summaries are recomputed from the graph.

Still unresolved:
- the seven other sub_20DCE register-indirect sites at `0x21234`, `0x2123C`, `0x21244`, `0x2124C`, `0x21254`, `0x21270`, and `0x21284`;
- reset/exception CPU-vector ownership beyond the local named-entry and RTE evidence;
- the unreviewed broad pointer-scan candidates outside the confirmed callback-table ranges;
- orphan/interior code and the full instruction-level function census;
- Z17 child-to-DTC/slot mapping.

The `0x3675C` function-shaped orphan and `0xAF5B0` RTS/NOP remain unpromoted. No donor-A2L semantics or physical sensor/actuator endpoints are inferred.

## 5. Change control

Static disassembly inspection and repository evidence/ledger updates only. No ROM, calibration, A2L, XML/XDF, ECU state, scanner, generator, tooling, workflow, vehicle or hardware changes.

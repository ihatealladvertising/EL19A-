# WO90232 — Callback slot-12 P1715 DTC sink and branch reconciliation V1

**Status:** Target-side bounded static path verified; supplemental evidence published under WO90232. No calibration XML, reader-source, table geometry, Z scaling, Population B denominator, or child WO90258 matrices changed.

## Scope and method

This is an additive sink-side observation discovered while expanding the parent consumer/sink graph. It is **not** an axis promotion, map-function assignment, physical sensor identification, or proof that the P1715 state is set during any particular engine run.

The pinned target is `VERSA f501.bin`, FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. The target instruction trace below was checked against `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (27,045,080 bytes, Library file ID `file_00000000fc2c820eb592f21d9c27911c`). DTC slot identity and the helper write-index rows were cross-checked against `INDEX/dtc_198_crosswalk.tsv` and `INDEX/dtc_198_and_writers.tsv`.

## Sink identity and callsites

The callback pointer at ROM `0x218A8` resolves to `loc_862F0` (callback slot 12 one-based / 11 zero-based; containing function `sub_862D4`). Two separate conditional paths call `sub_71F74`:

| Call PC | Delay-slot argument | DTC slot | DTC identity |
|---|---:|---:|---|
| `0x86572` | `R4=0x5A` at `0x86574` | 90 | P1715 (`0x1715`) |
| `0x86662` | `R4=0x5A` at `0x86664` | 90 | P1715 (`0x1715`) |

ROM record `0x13270` contains the 12-byte sequence `22 01 00 00 00 00 17 15 00 00 00 00`: the DTC code field is `0x1715`, and the record's word at offset +8 is zero. The DTC crosswalk identifies slot 90's three-byte RAM record base as `FFFFA182`. The writer-index `target_ram=FFFFA182` denotes the **slot base**, not the member byte written at both callsites. The member offsets are resolved from the actual helper instructions below.

## Shared and branch-specific entry gates

The complete gate inventory is in `EL19A_WO90232_P1715_CALLBACK_DTC_GATE_MATRIX_V1.tsv`. Both callsites are reachable only when the following common conditions pass:

1. ROM byte `[0x87C8].bit7` is clear. The target byte is `0x00`. The callback checks this on entry and again before the second callsite.
2. ROM byte `[0x12866].bit1` is clear. The target byte is `0x20`, so bit 1 is clear.
3. `U8[FFFF852A] >= 0x64` (decimal 100).
4. `U8[FFFF99F0].bit6=1` and `U8[FFFF99F0].bit7=0`; the same pointer is later used to test `FFFF99FF.bit7=0`.
5. `sub_228F0(0x59)` returns zero. The helper reads slot 89's byte +1 at `FFFFA180` and returns its bit 7; therefore this gate requires **P1720 slot 89, `FFFFA180.bit7=0`**. A set bit causes the branch to skip the P1715 call. This predicate is not an assertion that P1720 is active.
6. `U8[FFFF1E48].bit1=0`, `U8[FFFF99FF].bit7=0`, and `U16[FFFF20E2]=0`.

The first P1715 callsite at `0x86572` additionally applies an outside-band test. Let (x=U16[FFFF8502]), (u=U16[FFFF1288]), and (l=U16[FFFF128A]). The call is allowed when:

`x > u + 0x258` **or** `x < l - 0x258`.

The comparisons are strict at both boundaries. The two threshold words are populated earlier in the same callback at `0x86320–0x864E8`; their upstream source state is not yet fully closed. The local producer reads include `U16[FFFF1914]` (passed with numerator `0x19` to arithmetic helper `sub_21AC0`), `U16[FFFF8510]`, `U16[FFFF1054+0x530]`, `U16[FFFF1054+0x532]`, `U16[FFFF1054+0x384]`, RAM state at `FFFF1DD5` and `FFFF1FBA`, and constants in the ROM block beginning at `0x9290`. These are recorded as inputs, not assigned physical units.

The second callsite at `0x86662` has additional gates:

- `FFFF8600.bit7=1` and `FFFF861E.bit4=1`.
- `U16[FFFF1640] > U16[0x90C0]`; the pinned ROM word at `0x90C0` is `0x05DC` (1500).
- `abs(U16[FFFF1288] - U16[FFFF8502]) > U16[0x96DE]`; the pinned ROM word at `0x96DE` is `0x0258` (600).

Before this second set of checks, `U16[FFFF1288]` is refreshed at `0x865D6`: when `FFFF861E.bit4=1`, it is the saturated sum `min(((U16[FFFF8510] * U16[FFFF1440]) >> 10) + U16[0x9296], 0xFFFF)`. The pinned ROM word at `0x9296` is `0x0258` (600). When bit 4 is clear the callback writes `0xFFFF`, but that branch cannot pass the later bit-4 gate.

Both callsites are statically reachable conditional paths; this analysis does not prove their runtime conditions occur, that both are taken during one operating cycle, or that P1715 is currently asserted in a particular vehicle.

## Exact DTC record writes

For `R4=0x5A`, `sub_71F74` sets GBR to `FFFFA074` and the slot base is:

`FFFFA074 + 3 * 0x5A = FFFFA182`.

The following helper chain is selected by the actual target record and pointer words:

- `sub_71F74@0x71F8E` calls `sub_802BE`.
- The DTC record byte at `0x13278` (record offset +8, bit 6) is zero. The polarity of the `tst/movt/xor/cmp` sequence therefore takes the **bit-clear** branch at `0x71FC4`; it does **not** call `sub_722FE`.
- The slot-90 pointer-table entry at `dword_13780[90]` points to ROM `0x1154A`. The UWORD there is `0x0021`. This does not match the special P-code words or special slot indices in the dispatch. Its bit 6 is clear, selecting `sub_72884` at `0x72242`.
- Within `sub_72884`, descriptor word `0x0021` has bit 7 clear, so the conditional `sub_8081C` call is skipped. `sub_80884` is called; its delay slot stores the byte +2 value with bit 1 ORed in.

The confirmed slot-90 record effects from the traced path are:

| Address | Confirmed effect | Qualification |
|---|---|---|
| `FFFFA182` (slot base, byte +0) | Written as zero by `sub_72884` | Reached on the verified bit-clear/general dispatch path |
| `FFFFA183` (byte +1) | Bit 7 is set by `sub_802BE` | Bit 4 is additionally set only when bit 7 was clear before the call; otherwise its prior value is retained |
| `FFFFA184` (byte +2) | Bits 0, 1 and 5 are set; bit 6 is cleared | Set by the OR stores in `sub_72884`; bit 1 is written in the `sub_80884` call delay slot |

`sub_802BE` also sets the slot bookkeeping byte at `FFFFA378+0x385`. It sets `FFFFA378+0x370` only on the transition where byte +1 bit 7 was previously clear. The descriptor word `0x0021` has neither mask `0x0400` nor `0x2000`, so the corresponding conditional writes to `FFFFA378+0x386` and `+0x388` are not taken. `sub_72884` also sets bit 5 in `FFFF34C1+0x5B` and clears bit 6 in `FFFFB605+2`; further helper-side conditional state effects are outside this bounded record-byte summary.

This corrects two tempting but false shortcuts: `FFFFA182` is the slot base (not the byte +1 sink), and the P1715 record does not take `sub_722FE`. The exact member-byte writes are demonstrated by the nested SH-2 instructions, not inferred from the writer-index row's slot-base field.

## Coverage limits and integration boundary

- The callback static-population ledger reports 6,298 instruction PCs in this root's static/named-callee closure, 175 named targets, 161 callsite edges, and 14 unresolved indirect PCs: `0x72044, 0x7207A, 0x7218E, 0x721E4, 0xA750C, 0xA7516, 0xA7522, 0xA752C, 0xA7536, 0xA7588, 0xA7594, 0xA759E, 0xA75AA, 0xA75B4`. Unknown indirect transfers are omitted from that static closure. The two P1715 callsites are explicit, but the callback as a whole is not fully closed.
- The current trace is a bounded writer/consumer path, not a full provenance closure for every gate input. The producers of the precomputed `FFFF1288/FFFF128A` threshold state, the sensor/control origin of `FFFF852A`, and the producers of the `FFFF861E/FFFF99F0/FFFF1E48/FFFF20E2` status fields remain separate upstream work.
- The DTC crosswalk's 198 pointer entries at ROM `0x13780` are not proven one-to-one with the separate 197 12-byte DTC-like records. This report establishes the slot-90 P1715 path only.
- This side-sink report is **not yet merged into** the authoritative `WO90258` Population A sink inventory/dependency matrix. Its 4-root/80-input-row/24-ROM-source checkpoint and the Population B denominator of 158 remain unchanged here. The result is published under the ChatGPT-owned WO90232 parent for later bidirectional reconciliation; no WO90258 files were modified.
- No calibration table, axis, Z-scaling, XML, reader-source JSON, map role, or target ROM byte was changed. WO90232 remains `IN_PROGRESS`; no completeness claim is made.

## Primary evidence anchors

- Target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`: callback entry `0x218A8`, callback body `0x862F0–0x86682`, callsites `0x86572/0x86662`, helpers `sub_71F74` (`0x71F74`), `sub_802BE` (`0x802BE`), `sub_72884` (`0x72884`), `sub_228F0` (`0x228F0`), and `sub_722FE` (`0x722FE`; explicitly not selected for P1715).
- DTC record bytes at `0x13270`; slot-90 pointer word at `0x1154A); static ROM constants/config at `0x87C8`, `0x12866`, `0x9296`, `0x90C0`, `0x96DE`.
- `INDEX/dtc_198_crosswalk.tsv`: P1715/slot 90/base `FFFFA182` and pointer `0x1154A`.
- `INDEX/dtc_198_and_writers.tsv`: callsite rows `0x86572` and `0x86662`, both slot 90 / P1715; its `target_ram` column is slot base, reconciled here to member-byte addresses.
- `EVIDENCE/EL19A_WO90265_STRUCTURAL_UNBLOCK_V1.md`: callback slot-12 CFG denominator and original P1715 callsite discovery. This report adds the exact instruction-level gates and record-write resolution.


## Additive upstream correction — FFFF1914 payload and event sentinel routes (2026-12-29)

`U16[FFFF1914]` is now traced as event-record payload/state, not a proven sensor input. First-phase payload setters are event `0x4A80` / `sub_B0F3E` (source `FFFF2F00+0x19D`) and event `0x2EC0` / `sub_B199A` (source `FFFF2EE4+0x1C7`). Second-phase handlers conditionally write the `0xFFFF` sentinel for event `0x4A80` / `sub_B38B2`, event `0x2E80` / `sub_B3A0E`, and event `0x2EC0` / `sub_B3A74`. The prior event-0x4A60 shorthand must not be used for the target-compatible `sub_B38B2` route.

See `EVIDENCE/EL19A_FFFF1914_1FBA_34A8_SOURCE_RECONCILIATION_V1.md` for the complete address and gate trace. The P1715 arithmetic remains as previously documented; no physical unit is assigned to FFFF1914 or the computed threshold inputs.
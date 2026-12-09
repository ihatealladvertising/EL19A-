# WO90258 Population A — sink-first discovery checkpoint V3

**Status:** PARTIAL / IN_PROGRESS. Population B (158-axis census) completed separately; Population A sink envelope still incomplete. No whole-ECU completeness claim.

## Target and source pins

- Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned annotated LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.
- LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

Discovery remains LST-first: sinks were located by scanning the pinned listing for peripheral/diagnostic-buffer store idioms, not from V19 XML axes, variant diffs or donor matches.

## Tranche V3 additions

### PA-SINK-0004 — Mode 01 PID diagnostic dispatch (sub_B89FE)

- `sub_B89FE` (0xB89FE–0xB9E70) is a sequential PID dispatch: `r9` = requested PID, 43 `cmp/eq #PID` blocks, each writing the PID byte plus 1–2 computed data bytes to the caller diagnostic buffer (index `U16@[r15+0x10]`, pointer `@[r15+0x1C]`). PA-SINK-0003 (PID 0x44) is one block of this same dispatch; 0004 covers the remaining 42 PIDs as one sink class.
- Staging blocks (PIDs 0x14/0x15/0x16/0x18/0x19/0x1A) do not write the buffer directly; they stage a snapshot byte and `FFFF1C6C` pointer onto the stack frame (`@(7,r15)`, `@r15`) for downstream freeze-frame/active-test handlers. Recorded as bounded inputs, handler continuation unresolved.
- 28 input/dependency rows added (`A4-IN-001..028`): per-PID primary RAM snapshot/state reads (FFFF85DA, FFFF84A8, FFFF9916 block, FFFF35AE/35CB/3628 status bytes, FFFF1CA8, FFFF847C, FFFF8534/85C4 banks, FFFFFA34C/B36C counter blocks, FFFF2150+0x6E2), ROM scalars/streams, literal-pool divisors (0xE5B idiom, 0x141, 0x503, 0x2710, 0x18000) and `sub_21AC0`/`sub_21BE4` scaling helpers.
- 13 ROM/literal sources added (`PA-ROM-0012..0024`), including the supported-PID bitmap stream at ROM 0xDFD0 read by post-increment in PIDs 0x20/0x40, and PID 0x10 scale byte ROM 0x8438 (cross-checks WO90257 PID-10 audit at 0xB918E).
- GBR-relative loads in several PID blocks (`@(0x44,gbr)`, `@(0x1E,gbr)`, `@(0x20,gbr)`, `@(0x28,gbr)`, `@(6,gbr)`, `@(0x5C,gbr)`) remain frame-unresolved: `sub_B89FE` entry does not establish GBR, so the diagnostic caller's frame must be traced before those EAs can be named. Recorded explicitly per row, not guessed.

## Updated Population A totals (partial inventories, not percentages)

- Sink roots: 4 (0001 ATU-II per-channel compare, 0002 ATU-II channel-11 compare, 0003 PID 0x44, 0004 Mode 01 PID dispatch class = 42 further PIDs).
- Input/dependency rows: 73 (45 V2 + 28 V3).
- Reachable ROM/literal sources: 24 (11 V2 + 13 V3).

## Preliminary A/B join (current envelope only)

`EVIDENCE/EL19A_WO90258_POPULATION_A_B_RECONCILIATION_V1.tsv` (182 rows) joins the 24 Population-A ROM sources and all 158 Population-B axes on exact axis/table-start address identity:

- A sources matched to B: 1 (`0x093DA` shaping-parameter vector, also a B `NO_READER_FOUND` axis read by `sub_543CC`).
- A sources absent from the 158-axis B population: 23 — expected for scalar/threshold/literal ROM objects, which are not V19 breakpoint vectors; they remain Population-A sources by target reachability.
- B axes with no discovered A consumer yet: 158/158 within the current 4-sink envelope. This is an envelope-coverage statement, not a claim that B axes are unconsumed in the ECU: most B map/curve consumers feed software state sinks that are not yet in the A envelope.

Join limitation: exact-address join only; a scalar source falling inside a B map payload extent is not matched. Extent-aware joining is deferred until A sink coverage widens.

## Remaining gaps and next action

1. Continue sink discovery: remaining ATU-II GR/TIER write sites beyond channels covered by 0001/0002, SCI/serial output paths, port output writes, ADC-trigger/sampling sinks, interrupt/callback command state, and DTC/freeze-frame storage sinks.
2. Resolve the `sub_B89FE` caller GBR frame to name the `@(disp,gbr)` PID inputs; trace staging-block downstream handlers (PIDs 0x14–0x1A).
3. Trace producers for the newly enumerated unresolved RAM inputs (FFFF9916 block, FFFF35AE/35CB/3628 status, FFFF1C6C, FFFF1054+0x356, counter blocks FFFFFA34C/FFFFB36C) only where they feed consequential sinks already in envelope — do not dispatch address-specific WOs before the join exposes a concrete dependency.
4. Re-run the A/B join after each sink tranche; keep Population B complete and unchanged (read-only denominator).

No XML, ROM, LST, reader-source JSON, manifest or scanner files were changed. WO90258 and parent WO90232 remain IN_PROGRESS.

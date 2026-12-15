# WO90233 Fuel / MAF / Injector Dependency Checkpoint V10

Date: 2026-12-09
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Stage-16 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17, read-only and unchanged

## 1. Scope and result

V10 bounds the known reusable RAM block-copy helpers that remained possible transport mechanisms for the four signed words `FFFF119C/119E/11A0/11A2`.

All explicit calls to the shared copy helpers `sub_21FFC`, `copy_longwords_by_size` (`0x21F3C`) and `sub_22008` in the pinned Stage-16 listing are within `sub_20DCE`. Their source/destination pointers and byte lengths are explicit at their callsites. None copies into `FFFF1054` or overlaps `FFFF119C..FFFF11A3`.

This closes the known shared-copy-helper candidate class for this listing. It does **not** exclude hand-written copy loops, computed pointer stores, dynamically dispatched callbacks or other indirect transports. The FFFF119C producer remains unresolved.

## 2. Helper callsite and effective-range inventory

The target ABI for these helpers is `R0=byte length`, `R1=destination`, `R2=source`.

| Call PC | Helper | Destination (R1) | Source (R2) | Length (R0) | Result |
|---|---|---|---|---:|---|
| 0x20AAA | sub_21FFC | FFFF2D0C | FFFF2CEC | 0x20 | No overlap |
| 0x20B98 | sub_21FFC | FFFF181C | FFFF180C | 0x10 | No overlap |
| 0x20EF0 | copy_longwords_by_size / 0x21F3C | FFFF84D4 | FFFF8534 | 0x60 | No overlap |
| 0x20F08 | sub_21FFC | FFFF859C | FFFF85C4 | 0x28 | No overlap |
| 0x20F5A | sub_22008 | FFFF2134 | FFFF2118 | 0x1C | No overlap |
| 0x20F70 | sub_21FFC | FFFFA324 | FFFFA34C | 0x28 | No overlap |

The `sub_21FFC` calls use the dispatcher at `0x21FFC`, which selects a fixed-count longword-copy stub. The `copy_longwords_by_size` and `sub_22008` helpers likewise dispatch to unrolled longword-copy stubs. Their call arguments are all visible in the direct-call context above.

For `0x20EF0`, the copy is the previously known OBD/Consult mirror `FFFF8534 → FFFF84D4`, length `0x60`. For `0x20F08`, the mirror is `FFFF85C4 → FFFF859C`, length `0x28`. These do not target the timer structure. The other copies are distinct RAM structures.

## 3. Scope completeness and limitation

A pinned-listing search for the helper labels and direct call references found:
- Four direct callsites to `sub_21FFC`.
- One direct callsite to `copy_longwords_by_size` / `0x21F3C`.
- One direct callsite to `sub_22008`.

No `movca` instruction mnemonic is present in the Stage-16 listing. This does not imply every possible data transport is modelled: the historic WO65118 xref expressly omits computed pointers, pointer tables, block-copy and `movca.l` transport, and a helper invoked through an unlabelled callback or function pointer could evade a simple direct-call search. No whole-program copy-absence claim is made.

## 4. Combined FFFF119C state

Still producer-open after the bounded candidate work:
- Corrected direct/fixed-GBR writer scan: zero write records with effective addresses in `FFFF119C..FFFF11A2`.
- FFFF1054-base static indexed-store review: near-field writers were resolved to `FFFF1190`, `FFFF1193`, `FFFF1196`, `FFFF1197`, `FFFF119A`; no target slot write identified.
- Fixed GBR-relative candidate writers at offsets `0x148..0x14E` and `0x198..0x1A2` resolve to bases `FFFF2D2C`, `FFFF8E54`, `FFFF2150`, and `FFFF2D0C`, not the target.
- The known shared copy helpers also do not transport data into the target array.
- Consumers remain `sub_4A784@0x4A806`, `sub_4A912@0x4A942`, and `sub_4B498@0x4B4F2`.

## 5. FFFF124C / physical MAF and injector boundary

V8's direct-writer result remains unchanged: `sub_4A4C8` stores U8 FFFF124C at `0x4A566`, after forming the pointer `R13=FFFF1054` and offset `0x1F8`. The byte is derived from lookups using `FFFF84B8`, `FFFF84ED`, `FFFF85A9`, and ROM tables `0xE898`, `0xE860`, `0xE880`.

The physical identity and units of those query paths are unresolved. No physical MAF transfer, airflow-to-fuel endpoint, injector K, dead-time, base-fuel, AFR/lambda or timer timebase/unit conclusion is established by V10.

## 6. Pinned baseline and changed paths

- Stage-16 LST and ROM hashes as above.
- Shared copy helper callsites inspected directly in the pinned LST.
- V17 XML read-back blob: `e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba`; unchanged.
- Matrix V10 retains 52 data rows, each with 10 columns.
- This checkpoint changes only the V10 report, V10 matrix and WO90233 append. No XML, ROM, LST, A2L, Findings/index, tool or unrelated work order was modified.

**Disposition:** The explicitly identified shared RAM copy helpers do not explain FFFF119C initialization. Computed-pointer, callback and hand-written copy mechanisms remain open. WO90233 remains IN_PROGRESS; physical MAF and injector-unit questions remain unresolved.

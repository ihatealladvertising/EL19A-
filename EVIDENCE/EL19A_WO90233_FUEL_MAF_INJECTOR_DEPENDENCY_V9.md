# WO90233 Fuel / MAF / Injector Dependency Checkpoint V9

Date: 2026-12-09
Work order: CONTROL/WO90233.md — IN_PROGRESS
Target: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
Annotated listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
XML baseline: V17 — unchanged
Prior checkpoint: WO90233 V8

## 1. Purpose and disposition

V9 follows the remaining FFFF119C+2×channel producer search by resolving every fixed GBR-relative candidate found at the relevant offsets in the pinned Stage-16 listing, then rechecking the effective-address corrected index.

- No fixed GBR-relative candidate resolves to `FFFF119C..FFFF11A2`.
- No corrected fixed-address write or bounded statically resolved `FFFF1054` indexed-store candidate currently resolves to one of the four U16 slots.
- The producer remains open: this is not a whole-program negative because unresolved base/register stores, callback transport, pointer-based stores and block-copy operations remain incompletely modelled.
- FFFF124C remains writer-confirmed through `sub_4A4C8@0x4A566` as documented in V8. Its physical query/source domain remains unresolved.

## 2. Fixed GBR-relative candidate sweep

The Stage-16 LST was searched for word/longword stores using fixed GBR displacements around the target offsets. The effective addresses below were checked against `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, not inferred from displacement alone.

| PC | Instruction displacement | Resolved GBR base | Effective address | Disposition |
|---|---:|---:|---:|---|
| 0x39D1C | +0x14E | FFFF2D2C | FFFF2E7A | False candidate |
| 0x39D3A | +0x14E | FFFF2D2C | FFFF2E7A | False candidate |
| 0x39DAA | +0x14C | FFFF2D2C | FFFF2E78 | False candidate |
| 0x5FDDC | +0x148 | FFFF8E54 | FFFF8F9C | False candidate |
| 0x60724 | +0x14C | FFFF8E54 | FFFF8FA0 | False candidate |
| 0x6079A | +0x14E | FFFF8E54 | FFFF8FA2 | False candidate |
| 0x621BE | +0x14A | FFFF8E54 | FFFF8F9E | False candidate |
| 0x628B4 | +0x1A2 | FFFF8E54 | FFFF8FF6 | False candidate |
| 0x628EE | +0x19C | FFFF8E54 | FFFF8FF0 | False candidate |
| 0x62910 | +0x19A | FFFF8E54 | FFFF8FEE | False candidate |
| 0x62922 | +0x19E | FFFF8E54 | FFFF8FF2 | False candidate |
| 0x62996 | +0x198 | FFFF8E54 | FFFF8FEC | False candidate |
| 0x629A2 | +0x1A0 | FFFF8E54 | FFFF8FF4 | False candidate |
| 0xA28E4 | +0x14E | FFFF2150 | FFFF229E | False candidate |
| 0xA292E | +0x14E | FFFF2150 | FFFF229E | False candidate |
| 0xBD390 | +0x19C (long) | FFFF2D0C | FFFF2EA8 | False candidate |
| 0xBD3DA | +0x1A0 (long) | FFFF2D0C | FFFF2EAC | False candidate |
| 0xBD404 | +0x1A0 (long) | FFFF2D0C | FFFF2EAC | False candidate |
| 0xBD43C | +0x198 (long) | FFFF2D0C | FFFF2EA4 | False candidate |
| 0xBD44E | +0x198 (long) | FFFF2D0C | FFFF2EA4 | False candidate |
| 0xBD460 | +0x198 (long) | FFFF2D0C | FFFF2EA4 | False candidate |
| 0xBD492 | +0x198 (long) | FFFF2D0C | FFFF2EA4 | False candidate |
| 0xBD4A6 | +0x198 (long) | FFFF2D0C | FFFF2EA4 | False candidate |

Relevant reads are also distinct:
- `0x43C14` reads from GBR base `FFFF1990` + `0x14A` = `FFFF1ADA`.
- `0x64198` reads from GBR base `FFFF8E54` + `0x14E` = `FFFF8FA2`.
- `0xA28AC/0xA28F2/0xA2910` are reads in the same `FFFF2150` base structure.

No listed fixed displacement resolves to the four signed U16 channel slots.

## 3. Corrected index and static indexed-store boundary

The corrected effective-address index has no write record whose actual start EA is in the inclusive interval `FFFF119C..FFFF11A2`.

The unresolved WO65118 access xref identifies 278 U16 indexed-store candidate instructions with an associated `FFFF1054` base. A bounded instruction-side affine pass over the pinned listing found writes to neighbouring fields, including:
- `0x44C54` -> U8 `FFFF1196`
- `0x4548E` and `0x45A90` -> U8 `FFFF1193`
- `0x51E80` -> U16 `FFFF1190`
- `0x5A096` -> U8 `FFFF1197`
- `0x61F7A` -> U16 `FFFF119A`

It did not find a statically resolved store to `FFFF119C/119E/11A0/11A2`. The pass is a bounded linear symbolic review; it does not prove full path-sensitive register state and cannot close indirect writes.

**Method limitation retained:** WO65118 v1.5.0 explicitly does not model computed pointers, pointer tables, block-copy and `movca.l` transport. Unresolved stores are not evidence of absence. No global no-producer claim is made.

## 4. Current FFFF119C state

Three known target consumers remain:
- `sub_4A784@0x4A784` reads the channel-selected signed U16 at `0x4A806` and uses it in injector timer-builder arithmetic.
- `sub_4A912` reads the channel-selected value at `0x4A942` for the channel fire/skip comparison.
- `sub_4B498` reads it at `0x4B4F2`; that routine writes its calculated result to `FFFF11CC+2*channel` at `0x4B554`, not back to the source.

The earlier V12 `sub_5425C` attribution remains disproven. It writes `FFFF1D66+2*channel` and `FFFF15C8+2*channel`, not the `FFFF119C` array.

## 5. FFFF124C and physical interpretation

The direct writer `sub_4A4C8` remains confirmed by V8:
- `R13=FFFF1054` established at `0x4A528).
- `R0=0x7E<<2=0x1F8` at `0x4A562..0x4A564).
- `mov.b R2,@(R0,R13)` at `0x4A566` writes `FFFF124C`.

The byte is derived from table lookups involving U8 `FFFF84B8`, U8 `FFFF84ED`, U8 `FFFF85A9` and ROM tables `0xE898`, `0xE860`, `0xE880`. Source-domain identity and physical units remain open.

Neither the FFFF124C producer nor the FFFF119C consumers establish a physical MAF sensor, airflow transfer, fuel-mass endpoint, injector K, dead-time, base fuel or target AFR/lambda. Injector timer timebase and duration units also remain unresolved.

## 6. Pinned inputs and limits

- Stage-16 listing: SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Corrected xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`.
- Unresolved xref: `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`, method limits retained.
- V17 XML blob: `e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba`, read-only.
- Matrix V9 retains 52 data rows and 10 columns.

**Disposition:** fixed-GBR and bounded statically resolved indexed-store candidates do not identify a writer for `FFFF119C+2*channel`. Its producer remains OPEN because computed-pointer and transfer paths are not excluded. FFFF124C's direct writer remains confirmed. WO90233 remains IN_PROGRESS; physical MAF and injector-unit questions remain open.

# EL19A 0x0E6F6 candidate rejection and 0x0E6F8 reader trace (V1)

**Date:** 2026-12-24  
**Disposition:** RECORD_ONLY — bounded target-side correction; no calibration XML change  
**Target ROM:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Pinned annotated listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Result

The helper-scan candidate at `0x0E6F6` is **not supported as an independent 16-point UWORD table start**. Its recorded helper call at `0x434FE` is a callsite-address conflict: the target code computes a selector-relative pointer into the `0x0DAB6` bank before invoking `sub_22E7C`. The target ROM bytes at `0x0E6F6` are `05 05`, the final two bytes of the 12-byte prefix of the listing-labelled data region `dword_E6EC`; they are not the beginning of the 32-byte payload attributed by the scanner.

A separate, valid lookup starts at `0x0E6F8`. Its literal pointer, helper call, query derivation, status gates and first RAM result store are all visible in the pinned listing. This establishes the reader mechanics for `0x0E6F8`, not the physical meaning of the curve.

## 1. Why the `0x0E6F6` scanner attribution is rejected

The target helper census row in `EVIDENCE/SH7058_CROSS_ROM_SCANS_V1/tsv/VERSA f501_bfe037e8.tables.tsv` associates:

- candidate start `0x0E6F6`;
- call PC `0x434FE`;
- helper `sub_22E7C`;
- shape `16 × 1`, UWORD, 32 bytes.

The target-side CFG reconciliation assigns that same call PC to `0x0DAB6`, not `0x0E6F6`. At `sub_434C4`, the pointer passed to `sub_22E7C` is constructed as:

```text
row_ptr = 0x0DAD6 - 0x20 + (U8[FFFF85C4] × 0x20)
        = 0x0DAB6 + (U8[FFFF85C4] × 0x20)
```

The relevant caller also guards the zero-selector path before calling `sub_434C4`; this does not change the address calculation or the CFG conflict. The existing regression test `test_same_call_pc_with_different_cfg_address_is_conflict` explicitly supplies candidate `0xE6F6` and CFG address `0xDAB6`, and expects `CALLSITE_ADDRESS_CONFLICT` with `target_proof == False`.

Therefore `0x434FE` cannot be cited as a reader of `0x0E6F6`.

## 2. Physical bytes and enclosing data label

The pinned target ROM bytes are:

| Address range | Bytes | Observation |
|---|---|---|
| `0x0E6EC–0x0E6EF` | `00 00 00 05` | First four bytes of listing-labelled `dword_E6EC` |
| `0x0E6F0–0x0E6F7` | `05 05 05 05 05 05 05 05` | Eight-byte constant run |
| `0x0E6F6–0x0E6F7` | `05 05` | Interior of that constant run; not a separate 32-byte payload |
| `0x0E6F8–0x0E6FF` | `2B 2C 37 42 4D 57 62 6D` | Eight-byte UBYTE lookup payload |
| `0x0E700–0x0E707` | `01 3B 60 7C 96 A4 B4 C4` | Separate eight-byte UBYTE lookup payload |
| `0x0E708–0x0E70F` | `FF FF FF FF B2 8F 7F 4F` | Separate eight-byte UBYTE lookup payload |

The annotated listing labels the surrounding data as `dword_E6EC` at `0x0E6EC`, followed by `dword_E730` at `0x0E730`. That label establishes the listing's data boundary, not the semantic type of every byte in the region. Do **not** promote `0x0E6EC` or the constant run at `0x0E6F0` to a calibration definition solely from this observation.

A full scan of the pinned ROM for big-endian absolute 32-bit pointer literals found no `0x0000E6F6` literal. It did find the three neighbouring child pointers documented below. This is a bounded negative for literal absolute pointers, not a claim that every possible computed-address path has been exhaustively excluded.

## 3. The independently proven `0x0E6F8` reader

In `sub_484F0`:

1. PC `0x484F4–0x484F6` establishes GBR = `FFFF34C1`.
2. PC `0x484F8–0x484FC` checks bit 0 of `U8[FFFF351D]`; if set, the routine exits.
3. PC `0x484FE–0x48504` checks bit 7 of `U8[0x8CD3]`; if clear, the routine exits.
4. PC `0x48506–0x48516` reads `U16[FFFF8494]), zero-extends it and shifts right seven bits.
5. PC `0x48518–0x4851C` caps that query at `0xFF`.
6. PC `0x4851E` loads `R4 = 0x0E6F8` from literal pool entry `off_486B8`; PC `0x48520` loads helper `sub_22DF8`; PC `0x48522` calls it.
7. PC `0x48526–0x48530` stores the returned byte at `FFFF1054 + 0x154 = FFFF11A8`.

The helper uses its implicit eight-point grid `0, 32, 64, 96, 128, 160, 192, 224`. The ROM payload at `0x0E6F8` is:

```text
2B 2C 37 42 4D 57 62 6D
43 44 55 66 77 87 98 109  (decimal)
```

Within this routine the returned byte is also used in the subsequent status/threshold comparisons at `0x48546–0x4855A). Those local tests do not establish a physical calibration meaning.

## 4. Neighbouring curves are separate child lookups

The same annotated listing shows two further literal pointers into `dword_E6EC`:

- `off_45524` at `0x45524` contains `0x0000E700`; the code loads it at `0x452CE` and calls `sub_22DF8` at `0x452DA`.
- `off_4552C` at `0x4552C` contains `0x0000E708`; the code loads it at `0x452E2` and calls `sub_22DF8` at `0x452EE).

These independently confirm that `0x0E700` and `0x0E708` are separate eight-byte lookup placements within the same broader data region. They do not create a table beginning at `0x0E6F6`.

## 5. V23 disposition

The current curated V23 XML contains separate entries at `0x0E6F8`, `0x0E700` and `0x0E708`; it contains no table entry at `0x0E6F6`. Keep those existing definitions and their existing confidence labels unchanged. In particular, the M4R-derived label on `0x0E6F8` remains a hypothesis, not target-proven physical semantics.

For the previously reported exact-table-start residual pair `0x0E6F6` / `0x10C32`, the dispositions are now closed independently: `0x0E6F6` is **REJECTED_AS_INDEPENDENT_ROOT / SCANNER_CALLSITE_CONFLICT**; `0x10C32` is a **READER_ALIAS / OVERLAPPING_ZERO_WINDOW**, not an independent root, under `REC-000048`. Preserve only the existing non-tunable `0x10C28` XML object; do not add a second editable object for `0x10C32`.

No ROM, XML, A2L, XDF, scanner source, work-order lifecycle record or calibration value was changed. No new work order is created by this record.

## Evidence references

- `EVIDENCE/EL19A_CONTEXT_RECONCILIATION_V1.md` — original V22 exception and callsite-conflict description.
- `EVIDENCE/EL19A_WO90278_SELECTOR_WRITER_AND_DAD6_BANK_RECONCILIATION_V2.md` and later selector-gate correction — computed `0x0DAB6` bank pointer and caller gating.
- `tests/test_el19a_context_reconciliation.py` — regression test for the `0xE6F6` / `0xDAB6` callsite conflict.
- `CONTROL/ARCHIVE/2026-12-13/WO64935.md` — target reader/extent evidence for the `0x0E6F8` curve.
- `EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv` — `0x0E6F8` query provenance.

# WO90271 — Service-source writer residual and FFFF3348 state audit V1

**Disposition:** RECORD_ONLY. This audit extends the pinned-listing trace with a cross-check of the global resolved and unresolved RAM-access indexes. It corrects one stale effective-address candidate, distinguishes statically resolved accesses from unresolved indexed writers, and narrows the FFFF3348 constant-index access set. It does **not** claim a complete upstream writer census.

## Pinned evidence

- Target: `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, FID `8CMCKRN5`, SH705822N.
- Target LST: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `EVIDENCE/WO65117_effective_address_dictionary.tsv`: blob `8e6045463ab6cb976d184fee3efbbe62b2217093`.
- `EVIDENCE/WO65117_effective_address_dictionary_unresolved.tsv`: blob `6e8a565468845c4f135b2a7e7a41fdb7f0acf051`.
- `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv`: blob `9561c1abb75e213815a2efaab115e1ecf945930b`.
- `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`: blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.

## 1. Corrected resolved-access audit for the source pairs

The four target offsets relative to the work-area base `FFFF2F00` are:

| Field | Effective address(es) | Offset(s) |
|---|---|---|
| Pair A | `FFFF2FE3–FFFF2FE4` | `0x0E3–0x0E4` |
| Pair B | `FFFF3029–FFFF302A` | `0x129–0x12A` |
| Pair C | `FFFF30BB–FFFF30BC` | `0x1BB–0x1BC` |

The resolved EADICT contains 129 rows with `base_value=FFFF2F00`, including 67 write rows. Its apparent pair-B overlap at `sub_64D3A` PCs `0x64D7C` and `0x64DA6` is stale: the old dictionary records a word displacement as effective address `FFFF3028` (offset `0x128`), whose two-byte span would seem to include `FFFF3029`. The opcode-validated WO65803 correction explicitly identifies the actual effective address as `FFFF2F94` at both PCs (`raw opcode C54A/C14A`, corrected double-scale removal). These are accesses to `FFFF2F94`, not to pair B.

After using the corrected WO65803 address fields, the resolved direct-address index has **zero** accesses overlapping any of the six service-pair bytes or `FFFF3348`. The two stale EADICT rows above are retained as an explicit correction, not counted as writer evidence.

## 2. Constant-offset lookalikes that are not target pair writers

The literal offsets recur elsewhere in the firmware, but the register bases do not identify the service work area:

- **Offset `0xE3`:** PC `0x29698` writes GBR+E3 in a routine that sets GBR to `FFFF3614` at `0x29512`, so its destination is `FFFF36F7`. PC `0x8AF8E` reads GBR+E3 and PC `0x8B2F6` writes GBR+E3 in the function that sets GBR to `FFFF34C1` at `0x8AD8E–0x8AD90`; those addresses are `FFFF35A4`, not `FFFF2FE3`.
- **Offsets `0x129/0x12A`:** examples at `0x2E01E/0x2E02C`, `0x3167A/0x31696`, and `0x33544/0x33550` index from `FFFFB4A8`. They do not index from `FFFF2F00`.
- **Offset `0x1BB`:** `sub_B1CA4` reads from `FFFF2F00+0x1BB` and `+0x1BC` at `0xB1CC4/0xB1CC8`, which is the already established source-pair read. Other visible 0x1BB uses have other bases (including `FFFF1054`, `FFFF371E`, and `FFFFA378`); they are not writes to `FFFF30BB/30BC`.

The checked literal cases therefore do not identify an upstream writer for any of the three service pairs.

## 3. Residual indexed-writer boundary

The absence of a resolved direct EA is not a complete writer exclusion. The repository's unresolved indexes preserve computed-index and pointer-based candidates:

| Index snapshot | Candidate subset | Count | Interpretation |
|---|---|---:|---|
| WO65117 effective-address unresolved | rows carrying base `FFFF2F00` | 505 | unresolved effective-address records |
| Same EADICT subset | indexed `mov.b/w/l` store candidates | 252 | unresolved writer candidates; effective address is not encoded |
| WO65118 RAM-xref unresolved | indexed store sites annotated with base `FFFF2F00` | 397 | unresolved writer sites across 101 functions |

These are different source-index populations and must not be added together or treated as independent observations. They preserve the unresolved cases rather than silently treating missing EAs as no access. The five `sub_B0850` stores resolved in the preceding report are known not to overlap the three pairs, but they do not exhaust these residual sets.

A targeted local review of several B-family indexed writers found other offsets rather than the target pairs: `sub_B09BA` writes offsets `0x254/0x252/0x253/0x24C/0x24D/0x24E`; `sub_B12FC` writes `0x3CE`; `sub_B13BC` writes `0x2FE/0x2F4`; `sub_B1450` writes `0x352/0x412`; `sub_B1558` writes `0x3FC/0x406/0x3FA/0x2EC`; `sub_B16B0` writes `0x322–0x325`; `sub_B1C42` writes `0x402`; `sub_B1CF6` writes `0x3CD`; and `sub_B1D1A` writes `0x458`. These bounded local negatives are not a substitute for resolving all 252/397 unresolved indexed candidates, and no general writer exclusion is claimed.

## 4. FFFF3348 previous-sample state and initialization boundary

The only explicit `0x448` index load paired with base `FFFF2F00` found in the checked listing is the `sub_35F38` sequence:
- `0x35F66` loads index `0x448`; `0x35F6C` reads `FFFF3348`.
- `0x35F86` reloads `0x448`; `0x35F8A` reads `FFFF3348`.
- `0x35FC6` reloads `0x448`; `0x35FC8` writes `FFFF3348`.

The two other literal `0x448` references in the listing (`0x4A15C`, `0x4A26E`) use base `FFFF1054` and are unrelated. This supports the prior interpretation of `FFFF3348` as sub_35F38's previous-sample/state byte, compared with current `U8[FFFF8591]` and then refreshed from that value.

However, the global indexes omit some pointer-table, computed-pointer and block-copy/initialization effects. No explicit reset/initialization writer for `FFFF3348` has been proven, and no complete writer census is claimed. The first-read startup value, other dynamic writers, and copy/clear behavior remain unresolved.

## Disposition

- **TARGET_PROVEN:** stale `FFFF3028` EADICT overlap corrected to `FFFF2F94`; base-specific classification of the checked `0xE3`, `0x129/12A`, `0x1BB` literal lookalikes; only explicit `FFFF2F00+0x448` sequence found is the three `sub_35F38` operations.
- **NEGATIVE (bounded):** no corrected resolved direct-address hit for the three source pairs; the reviewed B-family constant-offset stores listed above do not target those pairs.
- **UNRESOLVED:** all remaining indexed writer candidates (252 EADICT / 397 WO65118 subsets, not additive), upstream producers of the three service pairs, any dynamic/copy writer to `FFFF3348`, and `FFFF3348` initialization.
- **Physical semantics:** no VSS/odometer sensor, speed unit, distance scale, or sample cadence is asserted.

RECORD_ONLY. No ROM, LST, A2L, XML, calibration baseline, scanner/tooling, Findings, family index, or child work order changed.

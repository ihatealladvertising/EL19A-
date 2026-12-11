# EL19A / EL13A / EM43A Binary Comparison Audit - V1

**Disposition:** RECORD_ONLY; three-ROM identity and diff counts independently recomputed from repository ROM bytes. No calibration/XML changes.  
**Target:** `VERSA f501.bin` (EL19A MT), 1,048,576 bytes.  
**Sibling:** `23710-EL13A-08-C11-MR18DE-CVT.bin` (EL13A CVT), 1,048,576 bytes.  
**Family reference:** `EVIDENCE/EM43A.bin` (EM43A stock), 1,048,576 bytes; byte-identical to `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin`.  
**Additional comparison:** `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` (Osiris-tuned image), 1,048,576 bytes.

## 1. Verified file identities

| File | Git blob | SHA-256 |
|---|---|---|
| EL19A MT | `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| EL13A CVT | `279766b72a73dfdc6623f50de7da584aede6ff7c` | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` |
| EM43A stock | `557697f122cc4171d6bf428286fb64208f600f17` | `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| EM43A Osiris tuned | `75051a0fa45645724556e20c3447e4fca1b65720` | `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |

## 2. EL19A MT vs EL13A CVT

- Different bytes: **3,708**; identical bytes: **1,044,868** (99.646% identical).
- Every different byte lies within `0x08000-0x17FFF`.
- Differing bytes by broad region: `00000-07FFF = 0`; `08000-17FFF = 3,708`; `18000-BFFFF = 0`; `C0000-FFFFF = 0`.
- Strict contiguous differing-byte runs: **952**.
- Clustering adjacent runs across gaps of at most **3 unchanged bytes** yields **201 clusters**. This exact grouping rule reproduces the reported total of 201; it is not the same as strict contiguous ranges.

### V21 XML extent reconciliation

A structural parse of current `CALIBRATIONS/EL19A_SH7058_tunable_v21.xml` found 734 table nodes, 295 nodes with a declared address and positive storage extent, and 102 top-level nodes with declared extents. Counting only actually changed bytes:
- **1,797** differing bytes intersect at least one of the 295 declared XML extents.
- **1,911** differing bytes fall outside all those extents.
- **1,746** differing bytes intersect a top-level XML extent.

Under the same “merge runs separated by <=3 unchanged bytes” grouping rule, 58 of the 201 clusters intersect at least one declared XML extent; 143 do not. This does **not** reproduce the historical 88/113 “V21 payload overlap/outside” split in `EVIDENCE/EL19A_OUTSIDE_WORKPATH_AUDIT_AND_TST_ERRATA_2026-12-11.md`. That older split remains an unresolved methodology discrepancy; it is not silently adopted here. Some payloads may be represented differently or omitted in XML, so “outside declared extents” is not equivalent to “not calibration data”.

### Selected V21 payload differences verified by address

- `0x0E678` family: changed runs `0x0E67C-0x0E687` and `0x0E689-0x0E697` (the byte at `0x0E688` is equal). Gap-3 clustering produces one span `0x0E67C-0x0E697`.
- `0x0F1CA-0x0F1F9`: six separate 8-byte vectors at `0x0F1CA`, `0x0F1D2`, `0x0F1DA`, `0x0F1E2`, `0x0F1EA`, `0x0F1F2` differ in their payload bytes.
- `0x0B012`, `0x0B112`, and `0x0B212`: all three 16x16 map payloads contain differences.
- `0x0C0D6`: the 16x16 UWORD raw payload contains differences.
- Weighted/correction surfaces at `0x0D456`, `0x0D656` and mirrors `0x121C4`, `0x123C4` also contain differences.
- The user-flagged ETC/pedal root starts `0x10226`, `0x10CE2`, `0x12A6E`, and `0x12D38` are **not themselves exact change starts**. Nearby actual changed runs are `0x10209-0x1021D`, `0x10229-0x1023D`, `0x10CC5-0x10CD9`, `0x10CE5-0x10CF9`, `0x12A51-0x12A65`, `0x12A71-0x12A85`, `0x12D1B-0x12D2F`, and `0x12D3B-0x12D4F`. Do not claim exact-byte differences at the nominal root addresses without an extent mapping.

## 3. EM43A comparison

| Pair | Different bytes | Identical bytes | Strict contiguous runs |
|---|---:|---:|---:|
| EL19A vs EL13A | 3,708 | 1,044,868 | 952 |
| EL19A vs EM43A stock | 702,886 | 345,690 | 15,879 |
| EL19A vs EM43A Osiris tuned | 704,796 | 343,780 | 15,902 |
| EL13A vs EM43A stock | 702,830 | 345,746 | 15,919 |
| EM43A stock vs Osiris tuned | 12,341 | 1,036,235 | 166 |

For EL19A vs EM43A stock, 641,967 different bytes are in `0x18000-BFFFF`; for EL19A vs EM43A tuned, 641,962 are in that region. The EM43A reference is therefore **not a byte-near substitute** for the EL19A/EL13A calibration pair. It remains valuable as a related SH-2/MR18 family reference and for comparing Osiris patch architecture.

The EM43A stock-to-tuned difference reproduces the existing Osiris audit's **12,341 bytes / 166 contiguous ranges**. The EM43A stock file is byte-identical to the repository's “EM43A Back To Stock” Osiris ROM; its tuned Osiris file is the paired modified image. In this pair, the VBR/patch window and code comparison are useful as a separate resident-patch investigation, not as evidence of EL19A calibration equivalence.

## 4. Interpretation and stop boundary

- EL19A vs EL13A is a strong same-code / different-calibration comparison: identical code/vector regions outside the calibration window support using it to prioritize transmission-variant candidates.
- The binary diff alone does not prove that a differing table is MT-specific; confirm its reader, selector/gates, axes, and use path in target code.
- EM43A should be kept in a separate cross-family column. It can corroborate structural concepts, but the large code-region divergence prevents using address/payload equality as a direct semantic donor.
- The gap-3 “201 cluster” total is reproducible; the historical V21 88/113 split is still not reconciled.

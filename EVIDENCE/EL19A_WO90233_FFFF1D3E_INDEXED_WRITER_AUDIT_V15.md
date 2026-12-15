# WO90233 V15 — FFFF1D3E indexed-writer and snapshot-lineage audit

**Date:** 2026-12-09  
**Disposition:** RECORD_ONLY negative writer audit; WO90233 remains IN_PROGRESS.  
**Target:** VERSA f501.bin, FID 8CMCKRN5, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst, SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

## Executive result

The live UWORD at FFFF1D3E still has **no identified source writer** in the examined static, base-relative, indexed, or direct-pointer access sets. The corrected RAM xref contains five effective-address references to FFFF1D3E, all reads, and no write to either byte FFFF1D3E or FFFF1D3F.

The previously missed GBR=FFFF1D12 roots are real. There are 19 root sites across 18 functions. Resolving the indexed and symbolic GBR references that the older xref left uncertain does not produce a write to +0x2C or +0x2D. This corrects the older WO90251 statement that no FFFF1D12 GBR root existed, but it does **not** change the source-writer disposition.

A separate snapshot path is now explicit: sub_20DCE copies the 0x6A-byte block at FFFF1D12 to FFFF1CA8. Thus source offset +0x2C, including UWORD FFFF1D3E, is copied to FFFF1CD4. Reads of that snapshot are downstream consumers, not writers to the live source. The callback dispatcher in sub_20DCE runs before the copy; callback-mediated production of FFFF1D3E remains open and is not globally excluded by this audit.

## 1. Live FFFF1D3E reads and first observed use

The corrected xref EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv (blob SHA 2e7771338842e6700874ca00bfafea5fe8f1ceee) contains 22,331 data rows. Exact effective-address filtering gives:

| Address | Reads | Writes | Result |
|---|---:|---:|---|
| FFFF1D3E | 5 | 0 | Five UWORD reads |
| FFFF1D3F | 0 | 0 | No separately resolved byte access |

The five reads are:

- sub_388B4: PCs 0x38B40, 0x38B62, 0x38B8E. Each loads UWORD [FFFF1D12+0x2C]. The value enters offset/range arithmetic; the alternate path uses sub_220C0 and sub_22260 before updating the routine's state.
- sub_5FA70: PC 0x64476. The loaded UWORD is immediately stored at FFFF8E18 at 0x6447A.
- sub_A8736: PC 0xA87E0. The loaded UWORD is added to the word at FFFF849C and passed through sub_220C0; the result contributes to state written in the FFFF1054 region.

These are use-side facts only. None identifies the value's physical domain or engineering units.

## 2. Snapshot copy and consumers

sub_20DCE establishes R11 = sub_2245C at 0x20E18. After its 122-entry callback loop, it sets up the copy arguments:

- R0 = 0x6A (byte count)
- R1 = FFFF1CA8 (destination)
- R2 = FFFF1D12 (source)
- 0x21234: jsr @R11

sub_2245C is a byte-copy routine: it advances the source pointer in R2 and writes the copied bytes through R1 until the requested byte count is reached. This proves the block mapping:

- FFFF1D12 + 0x2C = FFFF1D3E (source)
- FFFF1CA8 + 0x2C = FFFF1CD4 (snapshot destination)

The snapshot is therefore a copy of the live word, not its producer.

In sub_37074, UWORD [FFFF1CA8+0x2C] is read at 0x37088, 0x370C0 and 0x370F8. A further equivalent read occurs at 0x37138: R11 was loaded with FFFF1CA8 at 0x370F0, and the intervening sub_220C0 and sub_21BE4 bodies do not overwrite R11. The 0x37088 path adds the snapshot word into the FFFF1814/FFFF1830 calculation and stores the resulting value at FFFF183C. The other path uses the same snapshot word in the arithmetic/bounds sequence that updates the FFFF1812 state word and FFFF84A8.

**Xref caveat:** the corrected xref records the first three FFFF1CD4 reads but omits the listing-visible 0x37138 read. The Stage16 disassembly is authoritative for that additional site. The copy loop itself is helper-mediated and is not represented as a simple resolved effective-address store in the RAM xref.

## 3. FFFF1D12 base and GBR census

The corrected xref contains 246 rows whose proven base is FFFF1D12: 174 reads and 72 writes. The function GBR map INDEX/function_gbr_map.tsv (blob SHA ce801acfed678c4330b8464c69192adf069ca542) identifies 19 GBR-load roots across 18 functions:

- sub_422BA: 0x422C0 and 0x4250C
- sub_44E74: 0x44E7A
- sub_45114: 0x45118
- sub_454AE: 0x454B6
- sub_4A9C8: 0x4AA86
- sub_599AE: 0x59CCC
- sub_5AACA: 0x5AADE
- sub_5AD0E: 0x5AD12
- sub_5B1F4: 0x5B1FE
- sub_5BA8A: 0x5BA98
- sub_6758C: 0x67596
- sub_6A268: 0x6A26C
- sub_6A8C0: 0x6A8C6
- sub_6B01C: 0x6B020
- sub_6BB64: 0x6BB68
- sub_9C194: 0x9C1AA
- sub_9EF84: 0x9EF88
- sub_AF17A: 0xAF184

The 37 previously unresolved indexed references in EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv (blob SHA 9561c1abb75e213815a2efaab115e1ecf945930b) break down to 36 indexed writes and one indexed read. All 36 writes have been resolved against the Stage16 listing:

| Function | Write PCs | Resolved FFFF1D12-relative byte offset(s) |
|---|---|---|
| sub_422BA | 0x422F8, 0x422FC | 0xFB, 0xFA |
| sub_454AE | 0x454DA, 0x454DE, 0x45582, 0x455AE | 0xD4, 0xD3 |
| sub_5AACA | 0x5ACC8 | 0xB8 |
| sub_5BA8A | 0x5BB10, 0x5BB12, 0x5BB32, 0x5BB34, 0x5BB4E, 0x5BB90 | 0xA3 |
| sub_9C194 | 22 sites from 0x9C204 through 0x9CD14 | 0x97, 0x98, 0x99, 0x9D, 0xB5 |
| sub_9EF84 | 0x9EFA0 | 0xBA |

The resulting write destinations are FFFF1E0C/1E0D, FFFF1DE5/1DE6, FFFF1DCA, FFFF1DB5, FFFF1DA9/1DAA/1DAB/1DAF/1DC7, and FFFF1DCC. None intersects FFFF1D3E or FFFF1D3F.

There are 19 additional symbolic GBR-displacement entries flagged gbr_not_provable in the unresolved xref. They comprise one read of FFFF1D60 in sub_4A9C8 and 18 references in the FFFF1D12-rooted sub_599AE path. The seven writes in that path target FFFF1DD5, FFFF1DC4 and UWORD FFFF1D36; the remaining entries are reads. None writes FFFF1D3E or FFFF1D3F.

### Key corrected example: sub_422BA

At 0x422BE–0x422C0, sub_422BA loads FFFF1D12 into GBR. The two unresolved indexed read-modify-write instructions are not at +0x2C:

- 0x422F8 resolves R0 = 0xFB, destination FFFF1E0D.
- 0x422FC resolves R0 = 0xFA, destination FFFF1E0C.

Its other resolved writes in the FFFF1D12 structure land at +0x36 (FFFF1D48), +0x78 (FFFF1D8A), and +0xFA/+0xFB (FFFF1E0C/1E0D). The newly found GBR root therefore repairs the old census but supplies no writer for FFFF1D3E.

A separate indirect store in sub_5FA70 at 0x63C84 uses R2 = FFFF1D12 and writes to that exact base address. It is not an offset +0x2C write.

## 4. Residual uncertainty and disposition

One unresolved indexed reference remains in this base family: 0x96BEE in sub_969C2, a UWORD read through R3 with R0 not statically resolved. It may be an additional reader if the runtime index equals 0x2C, but it is a read and cannot be a source writer.

This pass establishes a bounded negative result across:
- the five direct FFFF1D3E reads and exact-address write check;
- 246 proven FFFF1D12-based references, including 72 resolved writes;
- all 36 indexed GBR writes plus the one indexed read previously left unresolved;
- the 19 symbolic GBR-displacement entries;
- the identified helper-mediated FFFF1D12-to-FFFF1CA8 snapshot copy and its visible consumers.

It does **not** prove that no writer exists anywhere in the program. In particular, callback bodies in the 122-entry sub_20DCE dispatch and other computed-pointer transports have not been exhaustively shown to exclude FFFF1D3E. The callback loop occurs before the snapshot copy, so a callback-mediated producer could affect the source before it is copied. No concrete callback or computed-pointer destination to FFFF1D3E has yet been demonstrated.

**Final disposition:** source writer for UWORD FFFF1D3E remains NOT FOUND / OPEN. FFFF1CD4 is confirmed as its snapshot alias and has at least four listing-visible word-read sites in sub_37074. No physical MAF, airflow, AFR, K-factor, injector latency, or other calibration designation is justified by this lineage. No XML or calibration-definition change is authorized by this report.

**Next bounded lead:** continue only from a concrete callback-table entry or computed-pointer destination that can be shown to reach FFFF1D3E/FFFF1D3F; keep this source search independent of the ADC0 timer path. Do not repeat the resolved FFFF1D12 indexed-store census.

# Osiris rank-13 page transform — MR18 known-padding crosswalk (2026-11-30)

## Result

The rank-13 affine word pattern was reconstructed independently from the corrected Osiris ROMData slice and tested over all 256 4 KiB-aligned pages in both 1 MiB containers.

- Reference page: stock relative offset 0x0C2000; rank 13/32; 1,023/1,023 adjacent transitions and 1,024/1,024 words exact.
- Full-file scan: 14 stock and 12 tuned exact-fit pages.
- A compact per-file counter-phase schedule reproduces the same page-hit set as unrestricted phase search.
- 23 of 26 hit offsets are uniformly 0xFF in all three full-size MR18 comparison ROMs (EL13A, 8W83B and f501).
- The corrected cross-ROM index contains 113 unique exact-payload calibration objects; none occupies an Osiris affine-hit page.

This is a strong positional association with known donor padding. It is not proof that the Osiris plaintext is 0xFF and does not decrypt the ROMData payload.

## Correct container bounds

Observed section record layout:

tag || three little-endian u32 fields || four opaque bytes || payload

For ROMData the tag begins at 0x60, the three u32 fields occupy 0x68–0x73, the opaque word occupies 0x74–0x77 and the 1 MiB payload begins at 0x78. The record length is 0x100018 and the following Keys record begins at 0x100078. All analyses below use payload-relative offsets from 0x78.

| Input | Size | SHA-256 |
|---|---:|---|
| EM43A Back To Stock.OsirisROM | 1,048,838 | 08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9 |
| EM43A.OsirisROM | 1,049,801 | 651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5 |
| EL13A | 1,048,576 | 50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a |
| 8W83B | 1,048,576 | b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606 |
| f501 | 1,048,576 | bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a |
| EE310 | 524,288 | 680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f |

EE310 is a half-size lineage donor and is excluded from the same-offset 4 KiB known-padding comparison. Correct payload SHA-256: stock ef5892bb89ed553044868ebada2a6e93684c1b3b64b1798b467bbe788585aec8; tuned ad99907c2445a686853b9eea39d43fdfd27d805e2bf97a327e2dfa8f0c359575.

## Reconstructed affine basis and page-phase schedule

Using stock payload page 0x0C2000 with C0=1949 and counter delta 5:

- rank: 13/32;
- adjacent transitions exact: 1,023/1,023;
- complete words exact: 1,024/1,024;
- reference page constant: 0x5478D60A.

Basis rows:

    808AD4E0
    DA64AF81
    6FB85943
    DF70B286
    6590634D
    CB20C69A
    4D308B75
    9A6116EA
    A08A68AC
    9A65D719
    EFBAA873
    040456A7
    1819F7D2

The tested page relation is:

    w[i] = K_page XOR M((C0_page + 5*i) mod 8192)

M has rank 13, not 32. K_page is fitted separately per page; the relation is page-local and not an invertible 32-bit cipher.

The unrestricted scan revealed a compact phase schedule, where p is page_offset/0x1000:

- Stock: C0(p) = (0x0F9D + 0x0400*p) mod 0x1000.
- Tuned: C0(p) = (0x0539 + 0x0400*p) mod 0x1000.

Applying each schedule to all 256 pages reproduces exactly the same 14 stock and 12 tuned hit triples (page, C0, K) as unrestricted phase search.

## K_page schedule test

For each container independently, K_page was tested against a GF(2)-affine model with an intercept and the 8 bits of page_index. Only 2/32 output-bit planes (stock) and 3/32 (tuned) were individually consistent; neither file has an exact full-width affine K_page(page_index) model.

Repeating the bit-plane consistency check using the 4-bit 64 KiB block index yielded 0/32 stock and 1/32 tuned. Adding C0 does not provide independent input because the recovered phase schedule is itself a deterministic function of page_index. K_page therefore remains unexplained within these simple models.

## Donor known-padding comparison

The three full-size MR18 donors share 69 identical 4 KiB pages filled entirely with 0xFF at the same relative offsets:

- 0x07000;
- 0x18000–0x1F000 inclusive;
- 0xC3000–0xFE000 inclusive.

Every such page has SHA-256 f47a8ec3e9aff2318d896942282ad4fe37d6391c82914f54a5da8a37de1300c6.

| Container | Exact affine pages | Same-offset common all-0xFF pages |
|---|---:|---:|
| Stock | 14 | 11 |
| Tuned | 12 | 12 |
| Total | 26 | 23 |

The three exceptions are stock pages 0x15000, 0xBF000 and 0xC2000. They are not uniformly 0xFF in the three donor ROMs. The full per-page constants, phases, fit counts and donor page SHA-256 values are in OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.tsv.

This positional correspondence is descriptive, not a calibrated statistical significance result. The hit locations are structured and the stock/tuned containers are related. In particular, a matching donor page does not prove the corresponding Osiris plaintext is 0xFF.

## Calibration-content negative test

The corrected WO70019 payload reconciliation contains 113 unique exact-payload calibration objects shared across EL19A and the MR18 donor set. Their target addresses span 0x9C2E–0x1109A and occupy nine 4 KiB pages: 0x09000 through 0x11000. None is an affine-hit page in either Osiris container.

The current basis and phase schedule therefore do not bridge into the known calibration payload set.

## Reproduction

The accompanying stdlib-only script osiris_rank13_known_plaintext_probe.py validates Osiris record bounds, extracts the 0x78-based payload, derives the rank-13 basis from the stock reference page, scans every 4 KiB-aligned page in both containers, checks the compact phase schedule, and exports TSV and JSON results.

Example invocation:

    python osiris_rank13_known_plaintext_probe.py --stock "EM43A Back To Stock.OsirisROM" --tuned "EM43A.OsirisROM" --el13a "23710-EL13A-08-C11-MR18DE-CVT.bin" --8w83b "23710-8W83B-08-C11-MR18DE-AT.bin" --f501 "VERSA f501.bin" --out-tsv OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.tsv --out-json OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.json

## Next discriminator

Test whether K_page can be predicted from per-container header/trailer values, page residue or other explicit metadata, using held-out pages. The three non-padding control pages must be included in validation; fitting only the 23 padding-aligned pages is insufficient. Do not call the model decryption unless it predicts held-out pages and recovers independently recognizable plaintext.

No EL19A calibration XML, Findings, workbook, source ROM, parser, or active worker FIFO was changed by this experiment.


## Repository publication and readback

Published together to repository main in commit 7219927a652cc78d6c5fec1ee3b0e671c052abe1:

| Artifact | Remote Git blob |
|---|---|
| osiris_rank13_known_plaintext_probe.py | f9c38a62eed5433f8f897f471ed1e9fc1d54834c |
| OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.tsv | 73b00b03d3d083c7ffe1e72e352f4acc2e6d5cea |
| OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.json | 9dd83ea134993495fc9e1e0f635b9751c6644b15 |
| This report | e61e492afda43bbf851725329ad90efb4e5bf224 (pre-readback publication blob) |

Remote readback checks:
- 26 TSV page rows and 26 JSON hit records.
- The page/phase/K hit keys agree exactly between TSV and JSON.
- All 26 hit records contain 1,024 exact words and 1,023 exact adjacent transitions.
- The two outputs agree on 23 common-all-0xFF hits.
- JSON donor common-padding inventory contains 69 offsets.
- The probe source readback contains the corrected 16-byte pre-payload record header calculation.

The local read-only probe was syntax-checked and run against the SHA-pinned input files before publication. This evidence-only commit does not alter the production workbench, ROMs, calibration definition, Findings, workbook or active worker FIFO.

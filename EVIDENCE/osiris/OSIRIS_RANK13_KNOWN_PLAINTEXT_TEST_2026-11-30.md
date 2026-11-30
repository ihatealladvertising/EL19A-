# Osiris rank-13 page pattern — corrected 0x74 boundary and K-page test (2026-11-30)

> **Correction / authority.** This report supersedes the earlier version published with the 0x78 payload assumption. The prior parser and report incorrectly treated the four bytes at 0x74–0x77 as a fourth header word. They are the trailing bytes of the ROMData record. The correct payload begins at 0x74, and every payload hash and counter-phase value below uses that boundary. The source ROM containers and MR18 donor ROMs were not modified.

## Result

The corrected extraction reproduces the same page-local rank-13 pattern, with counter phases corrected for the one-word alignment:

- Reference page: stock payload-relative offset 0x0C2000; basis rank **13/32**; **1,023/1,023** adjacent transitions exact and **1,024/1,024** words exact.
- Full 1 MiB scans: **14 stock** and **12 tuned** exact 4 KiB page fits (26 total).
- The compact counter-phase schedules reproduce the unrestricted hit sets exactly.
- **23/26** hit offsets are all-0xFF at the same payload-relative offset in all three full-size MR18 donor ROMs; this is a positional crosswalk, not proof of Osiris plaintext.
- The page-specific constant K_page remains unresolved. Tested section metadata, hash/CRC candidates, and simple page/block-index models do not predict it.
- The 113-object exact-payload calibration crosswalk still has no objects on any rank-13 hit page.

No Osiris plaintext has been recovered and no general decryption routine has been established.

## Correct section framing

The actual record layout is:

    tag || 3 × little-endian u32 || payload || trailing record bytes

The three u32 fields are payload length, total record length, and flags. The total record length is measured from the tag and includes both the payload and trailing bytes.

| Record | Record start | Declared payload length | Total record length | Payload start | Payload end (exclusive) | Trailer |
|---|---:|---:|---:|---:|---:|---|
| ROMData | 0x60 | 0x100000 | 0x100018 | 0x74 | 0x100074 | 0x100074–0x100077 |
| Keys | 0x100078 | 0x0C | 0x24 | 0x10008C | 0x100098 | 0x100098–0x10009B |

For ROMData, bytes 0x68–0x73 contain the three fields (0x100000, 0x100018, flags 1). The 1 MiB payload is exactly [0x74, 0x100074), followed by the four-byte trailer. The next tag, Keys, begins at 0x100078.

For Keys, the three fields occupy 0x100080–0x10008B, the 12-byte payload is [0x10008C, 0x100098), and the four-byte trailer follows. This independent record confirms the same framing. In particular, the 12-byte Keys value is payload, not a four-byte header word plus eight bytes of payload.

| Record bytes | Stock | Tuned |
|---|---|---|
| ROMData trailer | cf32b820 | 0dde2779 |
| Keys payload (12 bytes) | 63dd0691820c13b5a928bd18 | 86e44a51b59cab022b64f36d |
| Keys trailer | 3c0c011a | b17c6866 |

Correct ROMData payload SHA-256:

- Stock: 86fb284f2781c533143db8349a6db57062c5cdc139de26a467fc13266cb867dc
- Tuned: 9bdff33392153ed923853f65c00ba8272e2692931c475cf13ed24a79096ac77d

The input-container hashes remain stock 08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9 and tuned 651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5.

Other parsed section boundaries and trailers are retained in the JSON crosswalk. The stock container continues with Verify, TuneDesc, and TuneVer; the tuned container continues with CELData2.

## Reconstructed rank-13 page relation

Using the corrected stock payload at relative offset 0x0C2000, the reference counter is C0=1944 and Δ=5. The 13 output basis rows are:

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

For each 32-bit big-endian word index i within a hit page, the observed relation is:

    w[i] = K_page XOR M((C0_page + 5*i) mod 8192)

M maps 13 counter bits to 32 output bits and has rank 13. K_page is a separate 32-bit constant fitted for each page. It is not determined by the basis alone, so this is not an invertible 32-bit cipher model.

Reference result: K=0x5478D60A; all 1,024 reference words and 1,023 adjacent transitions match exactly.

### Correct counter-phase schedules

For page index p = page_offset / 0x1000:

- Stock: C0(p) = (0x0F98 + 0x0400*p) mod 0x1000.
- Tuned: C0(p) = (0x0534 + 0x0400*p) mod 0x1000.

Each intercept was inferred once per container. Applying the schedule to all 256 pages reproduces exactly the same 14 stock and 12 tuned hit records found by unrestricted phase search. The earlier 0x78 extraction reported intercepts five larger (0x0F9D and 0x0539); those values are superseded. Page offsets and page constants remain the same, but payload hashes and counter phases are corrected.

## MR18 donor padding crosswalk

The three full-size donor ROMs are 23710-EL13A-08-C11-MR18DE-CVT.bin, 23710-8W83B-08-C11-MR18DE-AT.bin, and VERSA f501.bin. They share **69** exact all-0xFF 4 KiB pages at the same ROM-relative offsets: 0x07000, 0x18000–0x1F000, and 0xC3000–0xFE000 inclusive. The common page SHA-256 is f47a8ec3e9aff2318d896942282ad4fe37d6391c82914f54a5da8a37de1300c6.

| Container | Exact rank-13 pages | Hit pages also all-0xFF in all three donors |
|---|---:|---:|
| Stock | 14 | 11 |
| Tuned | 12 | 12 |
| **Total** | **26** | **23** |

The three non-overlap stock pages are 0x15000, 0xBF000, and 0xC2000. The 23/26 correspondence persists when the correctly aligned payload is compared with donor page boundaries. It is evidence of positional association only; it does not establish that the EM43A plaintext bytes are 0xFF.

## K-page model and metadata tests

The actual 12-byte Keys payloads, the ROMData and Keys trailers, the ROMData tag/header, file-header prefix and timestamp/count fields, available Verify / CELData2 payloads, page index, byte offset, counter start, and container label were checked against the observed page constants using a bounded family of direct CRC32, MD5, SHA-1, SHA-256, BLAKE2s and HMAC-SHA256 candidates. No exact candidate matched a K_page. CRC32 of the raw ROMData payload also differs from its record trailer in both files.

| Test | Stock | Tuned |
|---|---:|---:|
| Hit pages | 14 | 12 |
| K_page output bit planes consistent with one affine GF(2) model over the 8 page-index bits plus intercept | 2/32 | 3/32 |
| Consistent output bit planes for a 4-bit 64 KiB block-index model plus intercept | 0/32 | 1/32 |
| GF(2) rank of K_page XOR first K_page differences | 7 | 6 |
| Pairwise K_page differences inside the 13-dimensional output span of M | 0/91 | 0/66 |

Neither a full-width affine K_page(page_index) nor a full-width affine 64 KiB block-index model fits all observed hits. Adding C0_page provides no independent feature because the observed phase schedule is itself a deterministic page-index function.

A first-nine-hit training attempt for the eight-bit page-index affine predictor was not identifiable: its individual output-bit equations were inconsistent and the training feature matrix had rank only 5–6 of 9. Consequently there was no uniquely determined 32-bit model to score on held-out pages; **no held-out prediction is claimed**. The K-page model test JSON preserves this distinction.

The 113 exact-payload calibration objects in CONTROL/WO70019_PAYLOAD_RECONCILIATION_CORRECTED_2026-11-30.tsv occupy EL19A pages 0x09000 through 0x11000 (nine 4 KiB pages). None intersects the 26 rank-13 page offsets. The current rank-13 model therefore does not bridge to those known calibration payloads.

## Reproduction and evidence files

- osiris_rank13_known_plaintext_probe.py — stdlib-only, read-only probe; correct record framing, 0x74 payload extraction, rank-13 reference solve, 256-page scan, counter-phase schedule verification, and donor crosswalk.
- OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.tsv — 26 page/container hit rows with corrected counter phases, constants and donor states.
- OSIRIS_RANK13_MR18_PAGE_CROSSWALK_2026-11-30.json — input hashes, section boundaries/trailers, basis, page hits and donor crosswalk.
- OSIRIS_RANK13_KPAGE_MODEL_TEST_2026-11-30.json — K-page model fit, identifiability and metadata-candidate test results.
- osiris_k_page_model_probe.py — standalone read-only metadata/K-page probe.

The rank-13 fit is reproducible. The K_page schedule, decryption transform, and any EM43A calibration plaintext remain unresolved.

No EL19A calibration XML, Findings, workbook, source ROM, or active worker FIFO was changed.
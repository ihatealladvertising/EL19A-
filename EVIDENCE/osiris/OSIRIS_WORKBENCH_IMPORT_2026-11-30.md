# Authoritative record-boundary correction — 2026-11-30

**Status:** The correction below supersedes all conflicting statements in the historical import note that follows. The earlier integration treated the four bytes at 0x74–0x77 as an extra header word. That interpretation was wrong: those bytes are the trailing four bytes of the ROMData section record.

## Verified framing

The section format is:

    tag || 3 × little-endian u32 || payload || trailing record bytes

The three u32 values declare payload length, total record length, and flags. Applying this to the actual stock and tuned containers:

- ROMData starts at file offset 0x60. Its three fields are at 0x68–0x73: payload length 0x100000, total record length 0x100018, flags 1. Its payload is [0x74, 0x100074); its four-byte trailer is at 0x100074–0x100077.
- Keys starts at 0x100078. Its fields are at 0x100080–0x10008B; its 12-byte payload is [0x10008C, 0x100098), followed by a four-byte trailer at 0x100098–0x10009B.
- ROMData trailer bytes are stock cf32b820 and tuned 0dde2779. Keys payloads are stock 63dd0691820c13b5a928bd18 and tuned 86e44a51b59cab022b64f36d. Keys trailers are stock 3c0c011a and tuned b17c6866.

The actual ROMData payload SHA-256 values are stock 86fb284f2781c533143db8349a6db57062c5cdc139de26a467fc13266cb867dc and tuned 9bdff33392153ed923853f65c00ba8272e2692931c475cf13ed24a79096ac77d. The previous 0x78-based payload hashes are invalid.

## Corrective changes

- The canonical parser now starts each payload at tag length + 12 bytes, uses the declared total record length to locate the record end, and reports any trailing bytes separately.
- The regression fixture now writes payload immediately after the three u32 fields and appends trailer bytes after the payload. Assertions verify the 0x74-aligned ROMData start and trailer position.
- The rank-13 probe, page TSV/JSON, and report have been corrected in place. The true reference phase is 1944; stock/tuned phase schedules are 0xF98 and 0x534, five lower than the superseded 0x78-based values. The 26 page hits, page constants, and 23/26 donor all-FF positional overlaps reproduce under the correct extraction.
- The K_page candidate tests are preserved in EVIDENCE/osiris/OSIRIS_RANK13_KPAGE_MODEL_TEST_2026-11-30.json. No complete page-index or block-index predictor passed, and a held-out predictor was not identifiable.
- The current rank-13 interpretation and all corrected hashes/phases are in EVIDENCE/osiris/OSIRIS_RANK13_KNOWN_PLAINTEXT_TEST_2026-11-30.md.

The earlier 0x78 parser/report/crosswalk assertions below are retained only as historical provenance and must not be used as current evidence. No source ROM, EL19A calibration XML, Findings, workbook, or active worker FIFO was modified by this correction.

---

## Historical initial import report (superseded where conflicting)

### Osiris workbench import and initial corrective verification — historical

## Scope and disposition

This record integrates the newest Osiris research package into the existing SH705x workbench and records corrections discovered while reconciling it with the tracked source ROMs and donor index.

The workbench already had the read-only Osiris integration: `tools/osiris_rom_inspector.py` is imported by `tools/nissan_sh705x_workbench.py`, which exposes `inspect-osiris`. The new archive therefore did not require a parallel inspector or duplicate ROM storage. This batch corrected the shared parser, added a regression test, preserved a corrected donor crosswalk derivative, and captured the new research.

No EL19A calibration XML, Findings records, workbook, active worker FIFO, or source ROM bytes were changed.

## Source archive inventory

- New Osiris archive: `osiris scripts(1).zip`, 2,412,725 bytes, SHA-256 `55ce64f344802e58bc7255053ff1f9393ea947bc71befc9e39bfa1a66b8e12b2`.
- Prior Osiris archive: 45 entries. The new archive retains all 45 byte-identically and adds `osiris7.txt` and `osiris8.txt` (47 entries total).
- New source note hashes:
  - `osiris7.txt`: SHA-256 `1614264a0fad29592355696ff62732dae6a1bdae0c770f6edc59353c0855ecb7`.
  - `osiris8.txt`: SHA-256 `9216badb22f33c16367618696fd5437a6ab8688108e039c5e15fa38b091e60a4`.
- New MR18 archive: `mr18bin(1).zip`, 3,964,411 bytes, SHA-256 `cc5cbbd3d5d962b94b2d00fd04f533d787c2b72559e36f63066feec649095011`. It is byte-identical in contents to the prior `mr18bin.zip`.

The two EM43A Osiris containers and all four flat ROMs in the MR18 archive are already tracked in `EVIDENCE/`; their source identities match the existing workbench inventory. They were not duplicated:

| Input | SHA-256 |
|---|---|
| `EM43A Back To Stock.OsirisROM` | `08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9` |
| `EM43A.OsirisROM` | `651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5` |
| `23710-EE310-07-C11-MR18DE-MT.bin` | `680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f` |
| `23710-EL13A-08-C11-MR18DE-CVT.bin` | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` |
| `23710-8W83B-08-C11-MR18DE-AT.bin` | `b515a81f80bb32993b3ccf7376792f612fc19fec2421ac462a3eceb89ef23606` |
| `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |

## Osiris record layout correction

Inspection of both actual containers shows that each record is:

`tag || three little-endian u32 fields || four opaque bytes || payload`

The four opaque bytes are inside the declared record length and precede the payload. Accordingly:

- The payload begins at `record_offset + tag_length + 16`, not `+12`.
- The declared record length is `tag_length + 16 + payload_length` for the observed records.
- The 4-byte word at file offsets `0x74–0x77` is record-header metadata, not ROMData payload.

For both containers the `ROMData ` record begins at `0x60`, declares payload length `0x100000` and total record length `0x100018`. Its actual payload is `[0x78, 0x100078)`. The next record, `Keys`, begins at `0x100078`. Thus the prior `[0x74:0x100074]` extraction is four bytes early and shifts every payload comparison.

Observed stock trailer records:
- `Keys`: record `0x100078`, payload `0x100090`, 12 bytes.
- `Verify  `: record `0x10009C`, payload `0x1000B4`, 8 bytes.
- `TuneDesc`: record `0x1000BC`, payload `0x1000D4`, 19 bytes. This is an 8-byte tag at the record boundary; the apparent string `AITuneDesc` at `0x1000BA` is not a standalone tag.
- `TuneVer `: record `0x1000E7`, payload `0x1000FF`, 7 bytes.

Observed tuned trailer:
- `Keys`: record `0x100078`, payload `0x100090`, 12 bytes.
- `CELData2`: record `0x10009C`, payload `0x1000B4`, 1,045 bytes.

The parser now starts payloads 16 bytes after the tag, stores the four opaque bytes as `opaque_word_hex`, and keeps the record end anchored to `record_offset + total_record_len`. The existing 10-byte `AITuneDesc` compatibility branch remains, but it only applies when those 10 bytes occur at the current record boundary.

Regression coverage now constructs records with the 4-byte opaque field and verifies payload offsets, metadata preservation, and the 8-byte `TuneDesc` tag after a `Verify` payload ending in `AI`.

## Affine counter-pattern result, rechecked against the correct slice

The rank-13 pattern survives after correcting the payload boundary. The same 13 basis vectors still describe selected 4 KiB pages in both containers; the boundary correction changes the reported counter phase by +5 for the examples below while leaving the page-specific constant unchanged.

[
w_i = K oplus M((C_0 + 5i) mod 2^{13})
]

The reconstructed GF(2) transform has rank 13/32. It is not invertible over 32 bits and is not a general decryption algorithm.

| Container | Page (payload-relative) | Corrected counter start | Page constant |
|---|---:|---:|---|
| Stock | `0x0C2000` | 1949 | `5478D60A` |
| Stock | `0x0C5000` | 925 | `341F0942` |
| Tuned | `0x0C3000` | 313 | `D9E5C4F5` |

Recomputed fit counts:
- Upper quarter `0x0C0000–0x100000`: 11 of 64 pages for stock and 11 of 64 for tuned.
- Full 1 MiB payload: 14 of 256 pages for stock and 12 of 256 for tuned.
- The reference stock page `0x0C2000` matches all 1,024 32-bit words and all 1,023 adjacent transitions.

This supports a repeatable page-local algebraic fingerprint. It does not establish the original plaintext, a global cipher model, or recovery of calibration tables.

## MR18 donor payload fingerprint reconciliation

The 2,697-row source matrix `CONTROL/WO70019_PAYLOAD_RECONCILIATION.tsv` contains 479 rows whose target and donor SHA-256 values are equal but whose class/flag says `same_geometry_differing_payload` / `exact_byte_match=no`.

The original matrix and WO70019 report are retained unchanged. An additive corrected derivative was created at:

`CONTROL/WO70019_PAYLOAD_RECONCILIATION_CORRECTED_2026-11-30.tsv`

Only rows with equal target and donor payload SHA-256 values were reclassified to `exact_match` and `exact_byte_match=yes`. Remote readback confirms 2,697 data rows with:
- 1,029 exact payload matches;
- 0 same-geometry/differing-payload rows;
- 1,668 no-match rows;
- 0 remaining equal-hash rows marked as non-matches.

A direct aggregation of the corrected source relationships yields a 113-signature core present in EL19A and all three MR18 donors. Each of the 113 signatures has at least one exact-byte match with the same geometry and element type in each donor. Two signatures also have additional exact-byte occurrences with a different geometry/type in donor copies; those extra occurrences do not remove their same-geometry matches. Forty-eight of the 113 also occur in the EM62B SH7055 control image.

| Donor | Exact-payload rows | Unique exact-payload signatures |
|---|---:|---:|
| EE310 | 188 | 120 |
| EL13A | 257 | 185 |
| 8W83B | 250 | 179 |
| EM62B control | 117 | 53 |

This 113-signature constellation is a useful address-independent target set if a candidate plaintext becomes available. It has not been matched directly against the Osiris ciphertext and must not be represented as recovered Osiris plaintext.

## Validation and publication

- Parser correction commit: `660f9a87563a87b2fdd288a715d07ceb92b0572d`; final parser blob: `76d8518008f3bde38048ed338e8efe57cf0b1b33`.
- Regression fixture commit: `2bafeb11b8848d8362131375e1b9d6a9ff103a52`; corrected fixture follow-up commit: `bfe1d7968847880dc64af241ac8132dc3163408a`; final test blob: `b946cb29ffcd7344d0578f341ba75b25a9da9322`.
- Corrected crosswalk commit: `a6bead91a7ceb31ab868be947cd87d992b4e41e6`; readback blob: `1158ee13e075b09785a96d0817628afd1abbdd72`.
- Report initially published in `4f3b4226805e287aa422fceffcf78b6b29e8bdbb`; this validation addendum records the final acceptance state.
- GitHub Actions workflow `SH705x Scanner & Workbench Regression Tests`, run `46512786221` (#120), commit `bfe1d7968847880dc64af241ac8132dc3163408a`: **SUCCESS**. Compile and pinned Stage-16 helper-window steps passed; synthetic regression suite: 315 tests, 2 skipped, no failures.
- Remote readback was performed for the parser, regression test, corrected TSV and this report. The integration gate remained `LOCKED` until the passing run and final readbacks.

## Changed repository artifacts

- `tools/osiris_rom_inspector.py` — payload-boundary fix and opaque-header preservation.
- `tools/test_nissan_sh705x_workbench.py` — four-byte record-header and trailer-boundary regression fixture.
- `CONTROL/WO70019_PAYLOAD_RECONCILIATION_CORRECTED_2026-11-30.tsv` — additive corrected cross-ROM matrix; original retained.
- This report — import provenance, parser correction, affine recheck and donor-signature correction.

The prior `CONTROL/WO70019.md`, the original reconciliation TSV, and older Osiris notes remain historical source records; their earlier assertions are superseded only where explicitly corrected above.

## Next bounded investigation

Use the corrected `0x78)-based payload slices to test whether the rank-13 mapping can predict pages whose candidate plaintext is independently constrained by the MR18 donor images. First classify constant/padding extents in the donors; then test only the corresponding page/phase hypotheses. Do not infer that a donor's `0xFF) padding establishes EM43A plaintext, and do not search the ciphertext directly for plaintext SHA-256 signatures. A calibration-content test should follow only if a candidate plaintext transform is independently validated.

**Current semantic boundary:** Osiris container framing is corrected; the selected-page rank-13 pattern is reproduced; the general decryption transform and any EM43A calibration plaintext remain unresolved.

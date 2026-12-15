# UpRev Osiris Keys and section-trailer derivation — 2026-11-30

## Result

No independent UpRev key-schedule source or section-generation routine was recovered. The supplied Osiris bundle contains the two .OsirisROM files, Python inspectors/probes and research notes, but no UpRev Flasher/Editor/Cipher executable, DLL, MSI or generation source. UpRev's public support page lists current V3 ECU Flasher / V3 ECU Editor and a legacy V1 ROM Editor installer; executable bytes were not available for static inspection in this run.

The 12-byte Keys payload is exactly three 32-bit words. UpRev's Osiris User Guide separately describes ECU security keys used to unlock an ECU for a standard dump: Cipher's hidden Find Keys utility reports two of three values, and the documented workflow fills the third ROM-key field with zero. That is an ECU access workflow, not documentation for generating the .OsirisROM Keys TLV or decoding ROMData. Both samples contain three nonzero words, so there is no direct literal match to the documented two-values-plus-zero arrangement. The connection remains a hypothesis, not an identification.

The four bytes after each section payload are separate section trailers. The bounded direct CRC/digest/HMAC tests below found no matches. This rejects only the tested candidates, not a custom checksum, keyed MAC or undocumented writer.

## Pinned records

Both files use the record layout: tag + three little-endian u32 fields + payload + 4-byte trailer. ROMData begins at file offset 0x74 (1 MiB), ends at 0x100074, and has its trailer at 0x100074..0x100077. The following Keys record begins at 0x100078; its payload is 0x10008C..0x100097, followed by a separate trailer at 0x100098..0x10009B.

| Input | Container SHA-256 | Correct ROMData payload SHA-256 |
|---|---|---|
| Stock | 08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9 | 86fb284f2781c533143db8349a6db57062c5cdc139de26a467fc13266cb867dc |
| Tuned | 651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5 | 9bdff33392153ed923853f65c00ba8272e2692931c475cf13ed24a79096ac77d |

### Section inventory

| File | Section | Payload offset | Payload bytes | Trailer |
|---|---|---:|---:|---|
| Stock | ROMData | 0x74 | 1,048,576 | cf32b820 |
| Stock | Keys | 0x10008C | 12 | 3c0c011a |
| Stock | Verify | 0x1000B0 | 8 | 70154149 |
| Stock | TuneDesc | 0x1000D0 | 19 | fd3f5b30 |
| Stock | TuneVer | 0x1000FB | 7 | 7a157a9b |
| Tuned | ROMData | 0x74 | 1,048,576 | 0dde2779 |
| Tuned | Keys | 0x10008C | 12 | b17c6866 |
| Tuned | CELData2 | 0x1000B0 | 1,045 | e7213d19 |

Verify is present only in stock; CELData2 is present only in tuned. The tuned CELData2 payload contains an embedded #mdc marker at file offset 0x1000C2, but the supplied files and notes do not contain the record-writing logic.

### Keys payload

| File | 12-byte payload | Big-endian words | Little-endian words |
|---|---|---|---|
| Stock | 63dd0691820c13b5a928bd18 | 63DD0691, 820C13B5, A928BD18 | 9106DD63, B5130C82, 18BD28A9 |
| Tuned | 86e44a51b59cab022b64f36d | 86E44A51, B59CAB02, 2B64F36D | 514AE486, 02AB9CB5, 6DF3642B |

All six decoded words are nonzero. Tuned-versus-stock word-wise XOR is E5394CC0 3790B8B7 824C4E75; word-wise subtraction modulo 2^32 is 230743C0 3390974D 823C3655.

The bounded digest-identity probe tried MD5, SHA-1, SHA-256, SHA-512, BLAKE2s and BLAKE2b digest slices (4/8/12/16 bytes, first/last) over the ROMData payload, whole file, prefix through ROMData, ROMData record prefix, Keys payload and Keys record prefix. Neither 12-byte Keys value matched a tested digest slice or its reverse. This is not an exhaustive KDF or key-schedule search.

## Trailer tests

For each section trailer, the probe tested the payload alone, tag + three-u32 header + payload, and full file prefix through the section payload. Candidate functions were:

- IEEE CRC-32, CRC-32C/Castagnoli, CRC-32/MPEG-2;
- Adler-32, FNV-1a-32, Fletcher-32 (big- and little-endian words);
- MD5, SHA-1, SHA-256, SHA-512, BLAKE2s and BLAKE2b 4-byte digest prefixes/suffixes in both byte orders;
- HMAC-SHA256 using the 12-byte Keys payload and each of its three words in both endian forms;
- IEEE CRC-32 with seeds derived from each Keys word, the XOR of the words and their sum.

No tested candidate matched any section trailer. IEEE CRC-32 of the correct stock/tuned ROMData payload is 4A446AED / 43071D6A, not the corresponding trailer cf32b820 / 0dde2779. The 4-byte values should remain labelled opaque section trailers; calling them CRCs/checksums/MACs without the generating function would overstate the evidence.

## Vendor-source inspection

The UpRev Osiris User Guide says the security keys are supplied to Osiris to unlock an ECU for a standard dump. Find Keys displays two values; the guide instructs the user to enter zeros for the third. UpRev's public support page lists V3 TunerSuite and legacy V1 ROM Editor installers. Neither the supplied repository/archive nor this run's retrievable files contained their executable payloads, so no static inspection of Cipher, KeyFinder, the editor or flasher was completed.

Sources:
- UpRev Support / downloads: https://www.uprev.com/support/
- UpRev Osiris User Guide, section 12 / printed page 21: https://www.my4dsc.com/downloads/PDF/UpRev-Osiris-User-Guide.pdf#page=21
- UpRev Osiris ROM Dump Quick Guide, section 4: https://www.treadstoneperformance.com/product_images/treadstoneperformance/prod_imgs/installation/ul/install-76.pdf#page=8

## T/S differential cross-reference

The separate OSIRIS_TS_DONOR_DIFFERENTIAL_2026-11-30.md report records the corrected 0x74 extraction over [0x09000, 0x12000). It found no fixed donor-byte transition: recurring T XOR S masks occur with distinct S/T words and different donor values. On page 0x0A000, all 1,024 aligned (T-S) mod 2^32 values are unique, and none of the same-offset T XOR S words matches the tested donor XOR/subtraction streams. Donor consensus remains positional cross-ROM evidence, not verified Osiris plaintext.

## Conclusion / next source

- The three-word Keys payload is structurally interesting, but is not proven to be the three ECU security fields or a ROMData cipher seed.
- No direct digest, standard CRC, common checksum or tested HMAC links the Keys payload or record trailers to the section bytes.
- The stock Verify and tuned CELData2 records are not a matched pair; their creation logic remains unknown.
- The highest-value independent source is the official V3 TunerSuite installer and/or legacy V1 ROM Editor installer, including Cipher/KeyFinder components. Inspect their resources, strings, managed assemblies and native DLLs for Keys/Verify/CELData2 writer paths and trailer generation. The installer bytes are required before claiming static analysis.

No source ROM, EL19A calibration XML, Findings, workbook or active worker FIFO was modified.
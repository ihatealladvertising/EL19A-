# JD60–JD87 matched ASCD cross-cohort comparison (WO90314)

**Date:** 2026-12-15  
**Scope:** Read-only, matched full-image comparison of the eight ASCD-present JD60D–JD67D images against the eight ASCD-absent JD80D–JD87D images.  
**Target:** J10 MR20DE, non-Russian, FID 4CMCB1PDM1, SH705520N / LOADER40.  
**No ROM, A2L, XML, calibration, scanner, or semantic-definition changes were made.**

## 1. Matched application design

The Nissan application cross-reference and expanded cohort manifest establish the following pairs:

| ASCD present | ASCD absent | Transmission | Drivetrain | VDC |
|---|---|---|---|---|
| JD60D | JD80D | MT | 2WD | Yes |
| JD61D | JD81D | MT | 2WD | No |
| JD62D | JD82D | CVT | 2WD | Yes |
| JD63D | JD83D | CVT | 2WD | No |
| JD64D | JD84D | MT | 4WD | Yes |
| JD65D | JD85D | MT | 4WD | No |
| JD66D | JD86D | CVT | 4WD | Yes |
| JD67D | JD87D | CVT | 4WD | No |

The comparison therefore holds transmission, drivetrain, and VDC constant within every pair. The ASCD application label is the intended changed factor.

## 2. Inputs and decode validation

- Retrieved all 16 exact files from `upload/E1JD60D.dat`–`upload/E1JD67D.dat` and `upload/E1JD80D.dat`–`upload/E1JD87D.dat` on the live main branch.
- Decoded with the repository's `tools/sh705x_rom_loader.py` Nissan Consult `%6` algorithm, including the 16-bit Feistel word transform.
- Every image contained 16,562 `%6` frames: 178 SBL frames and 16,384 application frames.
- All frame sum-8 checks passed.
- Each decoded application image covered exactly 524,288 bytes (`0x00000..0x7FFFF`).
- Decoded-image SHA-256 pins are recorded in `EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv`, with cohort decode records in WO90290 and WO90313.

## 3. Matched-pair result

**Each of the eight matched pairs differs at exactly 11 byte positions across the complete 524,288-byte decoded image.** All eight pairs have the same nine contiguous difference runs:

| Offset(s) | Bytes | Classification |
|---|---:|---|
| `0x06D6B` | 1 | ASCD-associated configuration candidate |
| `0x072E4–0x072E5` | 2 | Previously identified checksum region |
| `0x072E7` | 1 | Previously identified checksum region |
| `0x072EC–0x072ED` | 2 | Previously identified checksum region |
| `0x072EF` | 1 | Previously identified checksum region |
| `0x098A5` | 1 | Embedded image-identifier digit |
| `0x09AAC` | 1 | ASCD-associated data/configuration candidate |
| `0x09AB4` | 1 | ASCD-associated data/configuration candidate |
| `0x0BDCC` | 1 | ASCD-associated data/configuration candidate |
| **Total** | **11** | |

The six changed bytes in `0x072E4–0x072EF` lie in the checksum-word region already identified by WO90290/WO90313. The changed byte at `0x098A5` is the embedded image identifier digit: ASCII `'6'` in JD60–JD67 and `'8'` in JD80–JD87. These seven positions are not treated as ASCD strategy changes.

## 4. The four ASCD-associated positions

| Offset | JD60–JD67 (ASCD) | JD80–JD87 (no ASCD) | Observation |
|---|---|---|---|
| `0x06D6B` | `09, 09, 49, 49, 09, 09, 49, 49` | `08, 08, 48, 48, 08, 08, 48, 48` | Exactly bit 0 changes in every matched pair. Bit 6 separately covaries with the CVT cohort. |
| `0x09AAC` | `60` in all eight | `00` in all eight | Exact ASCD-cohort covariance. |
| `0x09AB4` | `7C` in all eight | `70` in all eight | Exact ASCD-cohort covariance. |
| `0x0BDCC` | `FA` in all eight | `00` in all eight | Exact ASCD-cohort covariance. |

### Strongest configuration candidate: `0x06D6B.bit0`

At `0x06D6B`, the ASCD-present and ASCD-absent values differ only in bit 0 in every matched pair:

- MT: `0x09 → 0x08`
- CVT: `0x49 → 0x48`

This is a highly specific ASCD-associated bit-level discriminator. The independent CVT covariance in bit 6 is retained in both cohorts. However, the byte-level result alone does **not** prove that bit 0 is the firmware's named `FASCD` flag or establish its runtime use. Keep the label provisional until a writer/reader or independent symbol-level mapping is established.

The other three positions (`0x09AAC`, `0x09AB4`, `0x0BDCC`) have exact cohort-wide ASCD covariance, but their storage roles and consumers are not yet identified.

## 5. Executable-code and table-map interpretation

The four ASCD-associated positions are all within the previously bounded application-variant region `[0x0680C, 0x0C22E)`. No matched-pair differences occur outside that region. The earlier JD60–JD67 and JD80–JD87 analyses established that each cohort is internally identical outside this bounded region, including the common executable-code regions.

Therefore, this comparison found **no ASCD-specific executable-code patch** in the 16-image family. The observed ASCD delta is limited to four ASCD-associated data/configuration bytes plus checksum and image-identifier consequences.

The existing JD60–JD67 table crosswalk has no candidate-table extent covering `0x06D6B`, `0x09AAC`, `0x09AB4`, or `0x0BDCC`. These locations are not yet mapped to a recognized table object. Do not assign physical names, units, axes, or cruise-control strategy semantics based only on covariance.

## 6. Conclusion

The matched comparison isolates a very small ASCD-associated binary delta:

- 8/8 pairs independently reproduce exactly 11 differing byte positions.
- 7 positions are attributable to the existing checksum region and embedded image identifier.
- 4 positions remain ASCD-associated data/configuration candidates.
- `0x06D6B.bit0` is the strongest configuration-flag candidate because it toggles consistently while preserving the separate CVT-associated bit.
- No executable-code changes were observed.

This supports a configuration/data-selected ASCD implementation in this J10 MR20DE family, rather than a separate ASCD-specific executable build. That is a structural inference, not yet a proven runtime strategy description.

## 7. Next discriminator

Create a narrowly bounded follow-up to resolve the four candidate locations:

1. Inspect the exact SH705520N disassembly/data references for `0x06D6B`, `0x09AAC`, `0x09AB4`, and `0x0BDCC`.
2. Determine whether `0x06D6B` is read as a bitfield and identify all readers/writers; specifically test whether bit 0 gates ASCD-specific code paths.
3. Determine whether the three remaining bytes are table payloads, structured configuration, constants, or checksum-adjacent metadata.
4. Cross-check the candidate bit against a matching Nissan A2L symbol only if the address/structure can be anchored to this exact SH705520N application. Donor A2L names alone are not target proof.
5. Preserve the four addresses as provisional evidence until a static data-flow or independent symbol anchor resolves their roles.

## Sources

- `CONTROL/WO90290.md` — JD60–JD67 ASCD cohort decode and structural comparison.
- `CONTROL/WO90313.md` — JD80–JD87 non-ASCD cohort decode and structural comparison.
- `EVIDENCE/JD60_JD67_VARIANT_BYTE_DIFF_V1.md` and `.tsv` — ASCD cohort factor decomposition and checksum/identifier anchors.
- `EVIDENCE/JD80_JD87_VARIANT_BYTE_DIFF_V1.md` and `.tsv` — non-ASCD cohort factor decomposition.
- `EVIDENCE/J10_MR20DE_EXPANDED_COHORT_V1.tsv` — application labels, source hashes, decoded hashes, CPU/FID/loader and provenance.
- `tools/sh705x_rom_loader.py` — authoritative Nissan Consult `%6` decoder.

# EL19A Nissan Servo PI-Family Label Promotion V1 — 2026-12-29

**Disposition:** Seven additive provisional donor-family labels integrated into the canonical V23 XML. Target bytes and raw presentation are unchanged.
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SH705822N / 1 MiB.
**ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
**Donor:** EVIDENCE/64811000p2_m.a2l; function R208.6.SERVO_1_2_2.

## Decision rule

Apply the donor A2L's PI / servo identity as the default working hypothesis. A missing target reader, an additional observed use, a threshold-comparison use, or an alignment oddity is not by itself disqualifying. Suppress a donor label only when target evidence directly contradicts the proposed identity. Where target evidence is incomplete or overlapping, retain the label as [P] and state the caveat.

The target-specific conversion is not established for these seven candidates. All entries therefore retain raw scaling; no donor COMPU_METHOD conversion, target data byte, ROM cell, extent, or axis was changed.

## Added definitions

| EL19A address | Donor symbol | Stock raw value | Donor A2L type / conversion | Current caveat |
|---|---|---:|---|---|
| 0x0906E | mINTMAXRV | 58163 / 0xE333 (signed -7373) | REC_SWORD_C / COMP_0428_S; 0.00190735 km/h/s | sub_969C2 also stages this as high half of SLONG FFFF2744 (vACCREF_R#5 donor measurement). Overlapping use is not an exclusion. |
| 0x09070 | mINTMINLV | 65454 / 0xFFAE (signed -82) | REC_SWORD_C / COMP_0428_S; 0.00190735 km/h/s | sub_969C2 also stages this as low half of SLONG FFFF2744 (vACCREF_R#5 donor measurement). Overlapping use is not an exclusion. |
| 0x09074 | mINTMINRV | 14828 / 0x39EC | REC_SWORD_C / COMP_0428_S; 0.00190735 km/h/s | sub_969C2 also stages this as low half of SLONG FFFF2748 (vACCREF_R#6); adjacent 0x09072 supplies the other word. Overlapping use is not an exclusion. |
| 0x094AC | mINTEGLV | 215 / 0x00D7 | REC_UWORD_C / COMP_0427_S; 0.0298023 1/s² | sub_661D6 reads it through base 0x094A0 in a threshold-comparison path; full gain-use equation remains open. |
| 0x094AE | mINTEGRV | 160 / 0x00A0 | REC_UWORD_C / COMP_0427_S; 0.0298023 1/s² | sub_661D6 reads it through base 0x094A0 in a threshold-comparison path; full gain-use equation remains open. |
| 0x09657 | mPROPGLV | 15221 / 0x3B75 | REC_UWORD_C / COMP_0442_S; 0.00190735 1/s² | Bounded target-reader search has not yet identified the reader; address is odd-aligned. Neither fact is direct counter-evidence. |
| 0x09659 | mPROPGRV | 20085 / 0x4E75 | REC_UWORD_C / COMP_0442_S; 0.00190735 1/s² | Bounded target-reader search has not yet identified the reader; address is odd-aligned. Neither fact is direct counter-evidence. |

## Target byte verification

All seven UWORD_BE payloads were read from both repository ROMs, VERSA f501.bin and f501_MOD.bin. Both images contain identical bytes at all seven candidates. The exact raw values are recorded in the table above. The adjacent 0x09072 word is retained as an unlabelled member of the four-word block; it is not one of the seven donor characteristics promoted here.

## XML integration

- Added exactly seven scalar 1D definitions to CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml.
- Titles begin with "Nissan —" and donor symbols are shown explicitly.
- LV entries are grouped under vehicle-speed servo PI parameters; RV entries under cruise-control servo PI parameters.
- Signed donor limit characteristics use Raw_SWORD presentation; unsigned donor gain characteristics use Raw_UWORD presentation.
- All seven remain [P]. Donor scaling factors are recorded in descriptions only; the display scalings remain raw.
- XML tag-stack validation passed; every one of the seven storage addresses occurs exactly once.
- The XDF was not regenerated. Its current checked-in export is already stale relative to the later V23 XML updates; XDF regeneration and full release validation remain part of the separate V24 integration pass.

## Boundaries

This promotion is a working family label, not proof that every donor calibration equation or physical endpoint is identical in EL19A. The known longword-staging and threshold-comparison uses remain visible in the entry descriptions and are not hidden. The separate 0x0906C candidate was not part of this seven-entry update.

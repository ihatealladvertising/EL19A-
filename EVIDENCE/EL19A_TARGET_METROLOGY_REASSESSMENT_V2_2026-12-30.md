# EL19A target metrology reassessment — V2

**Date:** 2026-12-30  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058–SH705822N  
**Basis:** target-side reader arithmetic plus source-pinned master xref pool built with A2L parser v1.3.0.  
**Disposition:** evidence/register update only; no calibration XML/XDF or ROM changes.

## 1. Key correction: 0x0EBE8 actually queries FFFF85A9

The previous WO90031 / WO90029 / WO90030 / WO90032 interpretation that the second lookup retained R6=FFFF849A was wrong. It overlooked the JSR delay slot.

The caller chronology at sub_4DAB0 is:

1. At 0x4DAD4, U8[FFFF849A] is read into R0; 0x4DAD6 zero-extends it into R6. This is the first lookup's query for table 0x0EBD8 / axis 0x0E092 at 0x4DB0C.
2. At 0x4DB16, U8[FFFF85A9] is loaded into R0. The following setup loads axis 0x0E09A.
3. The JSR to sub_22EFC for table 0x0EBE8 is at 0x4DB1A.
4. 0x4DB1C is the JSR delay slot. It transfers/zero-extends R0 into R6 before the helper starts. Therefore sub_22EFC receives U8[FFFF85A9] as its query.
5. The helper consumes R6 as its UBYTE search input at 0x22F02. 0x4DB1E is after return and copies the lookup result from R0 into R2.

Therefore: 0x0EBD8 → U8[FFFF849A]; 0x0EBE8 → U8[FFFF85A9]. The FFFF84A4→FFFF849A snapshot writer remains valid for 0x0EBD8 and other consumers, but is not the 0x0EBE8 query producer.

### 0x0EBE8 query-domain interpretation

WO90232 Action C and WO65181 resolve the query producer:

    U16[FFFF8596] = gated reciprocal result based on 48,000,000 / U32[FFFF85E4]
    U8[FFFF85A9] = min(U16[FFFF8596] >> 7, 255)

FFFF85E4 is derived from an input-capture sample difference with branch-dependent handling. The timer channel, capture clock/tick, pin, and physical event-to-revolution conversion remain unresolved. The 48,000,000 numerator alone does not establish a timer tick rate or RPM.

The V6/Juke/4Y713 donor A2Ls all provide a 25 rpm/count mLKUBN axis conversion. Given the corrected target input is the same capture-reciprocal-derived FFFF85A9 byte, this is now a **plausible numeric RPM candidate**, not a rejected transfer. It is still not target-proven RPM because the target timebase and capture-event relationship remain open. The exact raw vector [0,32,64,96,128,160,192,224] matching the donor TCO/Celsius vector remains a structural false friend; do not use Celsius or a TCO label.

## 2. Cold-enrichment Z-factor arithmetic

FND-000088 records the target's active cold branch. With C, L and R denoting the outputs of 0x0EBC8, 0x0EBD8 and 0x0EBE8:

    ColdTerm = ((((C × L) >> 6) × R) >> 6) × U8[FFFF84ED]

The exact target order has two explicit Q6 reductions: the first follows C×L; the second follows multiplication by R. This is stronger than donor name/geometry matching alone.

### Comparison with corrected A2L Z conversions

| Surface | Donor Z conversion (internal/raw → physical) | Target arithmetic relationship | Disposition |
|---|---|---|---|
| 0x0EBC8 / C / mTKUBAS | 1/128 (COMP_0044) | No separate >>7 stage is visible in this product. The first >>6 follows C×L, so the target expression alone cannot assign a 1/128 conversion to C. | Keep Raw_UBYTE; donor 1/128 remains unverified. |
| 0x0EBD8 / L / mTKUBIC2 | 1/64 (COMP_0066) | A 1/64 factor on L is a natural fit for the first >>6 when C is treated as an integer ordinate. | Keep Raw_UBYTE; medium-confidence factorization hypothesis only. |
| 0x0EBE8 / R / mTKUBN2 | 1/64 (COMP_0066) | A 1/64 factor on R is directly consistent with the second >>6 after multiplication by R. | Keep Raw_UBYTE; medium-confidence factorization hypothesis only. |

The L/R pair is a coherent donor-to-target fixed-point hypothesis: the two donor 1/64 conversions align with the two target >>6 stages. It is not yet enough to change RomRaider/TunerPro Z scaling because the first reduction follows a product of two terms, the exact factor allocation is not mathematically unique, the final FFFF84ED multiplier has no established scale, and the downstream physical normalization remains unresolved. In particular, the donor 1/128 on C is not demonstrated by this target expression.

**Current XML/XDF disposition stays unchanged:** all three Z arrays remain Raw_UBYTE. Do not bulk import donor Z conversions.

## 3. Remaining scalar/unit candidates

These corrected A2L conversions are useful candidate units, but source conversion conformance is not target semantic proof. The donor methods are source-local; method identifiers are not globally meaningful across A2Ls. The 4Y713 mINTEGLV uses COMP_0122_S and mPROPGLV uses COMP_0150_S, not the V6 identifiers.

| EL19A candidate | Target raw value | Target-side observation | Donor raw→physical candidate | Hypothetical donor-equivalent value | Current disposition |
|---|---:|---|---|---:|---|
| 0x094AC / mINTEGLV | 215 (0x00D7) | sub_661D6 reads through base 0x094A0 in a threshold-comparison path; complete gain-use equation not closed. | V6 COMP_0427_S and 4Y713 COMP_0122_S; 1/s², x*0.0298023. | ≈6.4075 1/s² | Raw_UWORD. Candidate only; no target gain or timebase proof. |
| 0x094AE / mINTEGRV | 160 (0x00A0) | Same target block/path noted in the provisional scalar dossier; exact semantic role not established. | V6/4Y sibling conversion ≈0.0298023 1/s²/count. | ≈4.7684 1/s² | Raw_UWORD. Candidate only. |
| 0x09657 / mPROPGLV | 15221 (0x3B75) | No bounded target reader found; odd alignment is not counter-evidence. | V6 COMP_0442_S and 4Y COMP_0150_S; 1/s², x*0.00190735. | ≈29.0318 1/s² | Raw_UWORD. No target use or unit promotion. |
| 0x09659 / mPROPGRV | 20085 (0x4E75) | No bounded target reader found; odd alignment is not counter-evidence. | V6/4Y sibling conversion ≈0.00190735 1/s²/count. | ≈38.3091 1/s² | Raw_UWORD. No target use or unit promotion. |
| 0x09828 / mTPSLMT | 8192 (0x2000) | Exact U16_BE payload match; sub_816FE uses it as a TPS-related deviation/event threshold, inhibited by ROM[0x85F7].bit6. | COMP_0144; unit ms; x*0.000488281, described as 1/2048 ms. | ≈3.999997952 ms | Raw_UWORD. Strong analogue, but target comparator/timebase not proven; not a performance-tuning control. |

The 0x094AC/0x094AE target path is a threshold-comparison use; it does not by itself prove that EL19A applies the V6/4Y speed-limiter integral-gain equation. The 0x09657/0x09659 values remain less connected: a bounded reader was not identified. The donor raw values at corresponding V6 addresses differ materially from the target raw values; that does not disprove the donor labels, but it prevents claiming exact raw calibration equivalence.

### Related signed limit candidates

V6 A2L labels 0x0906C/0x0906E/0x09070/0x09074 analogues as mINTMAX/MIN and supplies a 0.00190735 km/h/s/count conversion. These are not proven EL19A integral bounds. Existing target evidence shows overlapping staging: sub_969C2 stages 0x0906E and 0x09070 into SLONG FFFF2744; 0x09074 supplies the low half of SLONG FFFF2748 alongside adjacent 0x09072. The old alignment register also found no broad direct-reader coverage. Retain signed/raw representation and do not promote the donor min/max semantics or km/h/s units.

### Injector timing constants

0x08578=92 and 0x08E64=75 feed the additive U16 correction stored at FFFF1D6E. The exact input is U8[FFFF852A], an AN0/ADDR0-derived voltage image; OBD PID 0x42 establishes 0.08 V/count. Thus the pivot 0xAF=175 is 14.00 V, and the target expression is D=max(0,75+ASR7((175−x)×92)). The input voltage domain is now established. The output remains an internal duration/timer correction: downstream DCNT is clocked at EXTAL/32, but the board EXTAL frequency and electrical injector-on-time conversion remain unresolved. Keep ms/us and pin-level dead-time units unassigned.

## 4. Source pins and method scope

Primary donor A2Ls indexed in master xref pool v1.3:

- V6: EVIDENCE/64811000p2_m.a2l; Git blob 017f82c337667ead4780eb24316eae5420d88d54; content SHA-256 6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88.
- Juke: EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/RFCC_2XHK19BDF1.a2l; Git blob b99e142f781c9e6d7982a439609172a069a9a2d8; content SHA-256 0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d.
- 4Y713: upload/4y713/64601000_m3.a2l; Git blob 10c31082eb13e9582fd80f4a34f3ea39c6b49efb; content SHA-256 47adaa711dc1404bb868243f3367f78f82b2fc48e13e43d316294cdcabc3118b.

V6 and 4Y713 independently support the mINTEGLV/mPROPGLV unit/factor hypotheses through their attached source-local methods. Juke provides useful independent support for the mTKUBAS/mTKUBIC2/mTKUBN2 family declarations and the mLKUBN x25 axis. Do not correlate a COMPU_METHOD by name alone across sources; follow the symbol's attached method within that exact source content.

## 5. Decisions and remaining work

- Corrected source-of-query evidence for 0x0EBE8 and appended delay-slot errata to WO90031/WO90029/WO90030/WO90032 and both 0x0E09A provenance/erratum reports.
- Added REFERENCE_POOL/target_metrology_register_v2.tsv and REFERENCE_POOL/cold_enrichment_fixed_point_audit_v1.tsv. The older V1 register and V1 donor-conversion audit remain immutable historical snapshots.
- Updated the donor RAT_FUNC audit to revise the former blanket rejection of mLKUBN x25: it is now a numeric candidate aligned with the actual FFFF85A9 reciprocal query, but cannot be promoted to physical RPM until the capture timebase closes.
- No V23/V24 XML/XDF scaling, titles, axes, data cells, ROM bytes or tuning values were changed.

The best remaining discriminators are the input-capture timer clock/channel/event relationship for FFFF85A9, the physical/fixed-point role of FFFF84ED, and a target-reader/application trace for the 0x094AC/0x094AE and 0x09657/0x09659 scalar candidates. This remains a metrology reconciliation, not a new whole-ECU scanner pass.

## Injector correction input-voltage clarification — 2026-12-30

The prior wording that left the physical scale of U8[FFFF852A] unresolved was too broad. The target path establishes AN0/ADDR0 → FFFF17BA → FFFF858A → the FFFF8534→FFFF84D4 snapshot → U8[FFFF852A]. OBD Mode 01 PID 0x42 uses the same voltage byte and establishes 0.08 V/count. The correction pivot 0xAF (175 counts) is therefore 14.00 V.

The exact target expression is:

    D = max(0, 75 + ASR7((175 - U8[FFFF852A]) * 92))

The ASR7 correction is already established by the 2026-12-24 follow-up in the linked fuel-latency trace: six SHAR operations in sub_223FC plus the SHAR in the RTS delay slot at 0x2240A. The original §6 ASR6 statement is a stale earlier version and is superseded.

The known voltage conversion applies only to the **input**. U16[FFFF1D6E] remains an internal additive correction consumed by sub_4A784 and mirrored into a separate timer-offset path. The downstream DCNT clock is EXTAL/32, but board EXTAL frequency and equality between timer compare duration and electrical injector-on time are not established. Therefore this supports a voltage-dependent timer correction, not a calibrated dead-time curve in milliseconds or microseconds.


## 0x0EBE8 RPM-axis promotion — 2026-12-30

The earlier V2 statement that donor mLKUBN x25 RPM was merely a candidate, and that the target physical RPM conversion remained open, is superseded by the separate target PID-0C crosswalk in WO90232 Action C / V18 evidence.

Target evidence establishes:
- OBD PID 0x0C at 0xB905E..0xB906C evaluates U16[FFFF85DA] at 0.25 RPM per response bit.
- The same source path establishes U16[FFFF85DA] = U16[FFFF8596] >> 6 = 12.5 RPM/LSB.
- Therefore U16[FFFF8596] = 0.1953125 RPM/LSB.
- The 0x0E09A query is U8[FFFF85A9] = min(U16[FFFF8596] >> 7,255) = **25 RPM/count**.

The 0x0E09A axis points [0,32,64,96,128,160,192,224] therefore display as [0,800,1600,2400,3200,4000,4800,5600] RPM. The capped query byte reaches 6375 RPM. The donor mLKUBN/COMP_0000 x25 RPM method corroborates but is not the primary proof. WO65181's caution that the 48,000,000 reciprocal alone does not establish a timer/RPM scale remains correct; the PID-0C correlation of the same U16 source supplies the independent physical calibration.

The reconciled V24 preview XML now uses the existing Axis_RPM_x25 scaling on 0x0E09A. Its Z values remain Raw_UBYTE; donor COMP_0066 x/64 remains an unproven Z factor and is not promoted. The V24 workflow regenerates the matching XDF and manifest. No ROM or calibration cell payload changed.


## V24 axis integration and validation closeout (2026-12-30)

The target-proven 25 RPM/count scale has been integrated into the noncanonical V24 reconciled preview for 0x0EBE8 only: axis 0x0E09A now uses the existing Axis_RPM_x25 scaling (RPM, x*25). Its raw breakpoint vector becomes 0–5600 RPM in 800-RPM steps. The curve values remain Raw_UBYTE; no Z conversion was changed.

The same XML review exposed two pre-existing inline scaling inconsistencies on mTENBRTH candidate axes 0x0F932 and 0x1297E: their declaration was Raw_UWORD while the inline scale still named the unproven donor 0.1 km/h method. Those axes remain Raw_UWORD and the description retains 0.1 km/h/count as a donor-only hypothesis. No validator rule was weakened.

The V24 workflow run is [52835817077](https://github.com/ihatealladvertising/EL19A-/actions/runs/52835817077). It validates the 572-root ledger/bounds, RomRaider XML, regenerates XDF deterministically and updates the manifest. Its workflow result must be checked before considering this axis integration complete. The GUI load confirmation from the earlier V24 revision does not automatically transfer to this updated revision; a new user GUI load remains unconfirmed.

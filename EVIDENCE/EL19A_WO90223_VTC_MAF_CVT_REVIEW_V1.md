# WO90223 — VTC, MAF and CVT applicability review

**Disposition: BOUNDED COMPLETE — no further VTC/MAF promotion and no CVT-specific XML pruning are supported by the reviewed target evidence.**

- **Review date:** 2026-12-06
- **Target:** EL19A / MR18DE / SH7058 / SH705822N / FID 8CMCKRN5
- **Target ROM SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a
- **V8 XML reviewed:** CALIBRATIONS/EL19A_SH7058_tunable_v8.xml
- **Exact V8 XML Git blob:** 0c528b8ed3f3702217e5c9f52193b9e64a1f7209
- **V8 inventory:** 323 calibration roots, 350 child axes, 673 inline scaling declarations; 304 raw / 19 non-raw roots; 80 provisional/consensus roots (70 raw / 10 non-raw)
- **Review boundary:** read-only review of target candidates, published target-reader evidence, same-architecture MR18DE variant comparison, V6/Juke SH7058 leads, and existing donor fixture evidence. No ROM, LST, scanner, A2L, workbook, or protected queue/control file was changed.

## 1. Decision summary

| Workstream | Result | V8 action |
|---|---|---|
| VTC / cam timing | No EL19A object has a convergent cam-angle/timing identity, target query-domain contract and compatible donor conversion. One target-read vector at 0x0EEDE remains a raw VTC-context lead; donor names conflict. | No semantic label or unit promotion. Preserve 0x0EEDE as Raw_UBYTE with its existing raw axis. |
| MAF / ISC | No new EL19A MAF transfer, MAF factor, idle-voltage limit, ISC opening-area or RPM-compensation object has a verified target extent plus compatible reader/axis path. | No MAF/ISC promotion. Preserve disputed DB20/DC10 and A342/A382 interpretations as bounded prior evidence. |
| CVT applicability | The target has configuration/selector structures and paired correction maps, but no verified CVT-exclusive selector/consumer path establishing an object as CVT-only or unused in the EL19A MT target. | No CVT-specific deletion or relabeling. Retain all uncertain V8 objects and existing raw/constant dispositions. |

The negative decisions are not global absence claims. They apply to the reviewed evidence set and stop at the explicit unresolved boundaries below.

## 2. VTC candidate matrix

### 2.1 Target-read lead at 0x0EEDE

- **Target layout:** 8 × 1 UBYTE vector at 0x0EEDE–0x0EEE5; target bytes 06 10 1B 26 30 3C 50 50; payload SHA-256 7d9819d93c17bcc367f910b62e448c7e717546cf8684476b27a57898642e55e3.
- **Target reader:** caller at PC 0x62692 in sub_5FA70 passes table base 0x0EEDE and query/axis base 0x0E04A to sub_22EFC at call PC 0x626A2. The lookup result is staged at FFFF2150+0x798 and FFFF9026, then compared with FFFF91AE before the branch path.
- **Boundary:** the query vector at 0x0E04A is identified structurally, but its runtime producer, engineering domain and units are unresolved. The first meaningful downstream consumer of the staged result is not established by WO90153. The target reader proves a live lookup, not a cam-angle table.
- **Donor disagreement:** the Stage-3/A2L crosswalk carries V6 lead mTPDNSLIM but Juke lead mTVTCKTN, plus RAM-name leads wvTVTOIL, wvLNRPM and vVTCNE. There is no A2L consensus classification. The EL19A 8-byte payload hash does not match the Juke mTVTCKTN payload hash 7e071fd9b023ed8f18458a73613a0834f6220bd5cc50357ba3493c6040a9ea8c.
- **Disposition:** keep the existing RAW_0x0EEDE_2D_AXIS_uint8_8x1 object, Raw_UBYTE cell scaling and Raw axis at 0x0E04A. Do not attach mTVTCKTN, mTPDNSLIM, cam angle, RPM, degrees or any other physical conversion.

### 2.2 Tiida/Juke VTC donor fixture — not an EL19A match

WO70027’s mTVTCKTN/mTVTCKTNE and mVTCTOIL/mVTCTOILE records belong to the separate C12W Tiida 3DD9A / Juke 9APCTDEM06 SH705828N fixture. Its table map records 8 × 1 UBYTE donor entries at 0x12AFA and 0x12B02, with axes at 0x12C76 and 0x12C7E and donor call sites 0xD5C2A / 0xD8BCC. WO70027 explicitly treats the A2L metadata as structural and transfers no donor semantics to EL19A.

The current EL19A V8 has no roots at 0x12AFA, 0x12B02 or 0x12C76. Its object at 0x12C7E is instead a 32-point UWORD raw vector paired with 0x12B9E under WO90213/WO90216 evidence. That width/count and reader pairing are incompatible with the fixture’s 8-point UBYTE axis declaration. This is a concrete non-match, not a basis for relabeling 0x12C7E as mVTCTOILE.

### 2.3 Other VTC-looking brackets rejected or retained raw

- **0x1037C:** current V8 classifies this 4-point UWORD object as a constant/non-tunable surface. Its Stage-3 mTVTCNK bracket does not match the donor’s UBYTE VTC-knock-retard declaration in storage or geometry.
- **0x10D12:** target reader evidence identifies a 4-point UWORD high-branch operating-gain lookup, queried through sub_22E44 at 0x6AA4A and staged to FFFF1484 for sub_6A8C0/sub_6A96C. The VTCNK donor bracket does not establish VTC function; retain the existing raw/provisional object and its branch-gain description.
- **0x1074C / 0x1075C:** both remain constant/non-tunable raw UWORD vectors. A Stage-3 mTVTBASE name bracket alone does not establish a target VTC read or cam-angle axis.
- **0x0F952:** remains a constant/non-tunable 8-point UWORD object; no target VTC query path or VTC-specific axis is established.
- **0x10AC4:** remains a constant/non-tunable 16-point UWORD object. The mTVSTHH donor name is a vehicle-speed-sensor diagnostic injection-quantity upper limit, not a cam-timing table; its donor storage type also differs from the EL19A object.
- **M4R-only matches:** no EMS3110 shape-only candidate was used. The cross-architecture M4R semantic-transfer quarantine remains absolute.

## 3. MAF / ISC applicability

WO64906 remains the controlling bounded MAF/ISC review. No new independent EL19A extent, axis pair, reader call site or consumer evidence emerged in this WO90223 review.

- **DB20:** retain DISPUTED / NOT VALIDATED. The recorded DB20–DBFF range is 0xE0 bytes, insufficient for the proposed 16 × 16 UWORD payload (0x200 bytes). The already-established sub_22C00 contract is 8 × 8 UBYTE, incompatible with the proposed structure.
- **DC10:** retain DISPUTED / NOT VALIDATED. No independent compatible target structure, axis and reader chain resolves it as an AFR or MAF-family object.
- **A342 / A382:** retain their existing 8 × 8 UBYTE fresh-air acceleration/deceleration candidate status. They are not confirmed steady-state MAF transfer functions, MAF factors or ISC opening-area maps.
- **CF065 same-address offsets:** the checked donor reference offsets are erased in EL19A. This is bounded negative same-address evidence only; it does not rule out relocated equivalents.
- **ISC:** no EL19A ISC opening-area limit or RPM-compensation object with a confirmed target reader was identified in the bounded candidate review.

No DB20/DC10 or sub_22C00 scan was repeated. No throttle-flow-potential object was reclassified as MAF; the already-promoted mTTGADNV/mTTQH0ST family remains a separate ETC/throttle-flow consensus family.

## 4. CVT applicability and pruning register

| Target object / family | Positive target evidence | CVT-specific conclusion | Disposition |
|---|---|---|---|
| 0x0B6A2 / 0x0B6FC UWORD 5 × 9 matrices; 0x099F0 / 0x09A1D UBYTE 5 × 9 gates | FND-000039 traces sub_664B2 and sub_6664A. FFFF861D.bit0 selects one matrix/gate pair; FFFF1054+0x1E7 selects a 0..8 column. Target columns repeat identical values within each row. | This proves branch/configuration-indexed structures, not gear labels, CVT D-range selection or CVT-only use. The target-side physical row/domain labels remain unresolved. | Retain raw/configuration evidence; no CVT label and no prune. |
| 0x09392–0x0939F seven-UWORD parameter block | FND-000039 traces selection among five words from FFFF84C9/FFFF84CA and two separate increment/decrement operands. | Not an axis-backed map; no transmission or CVT semantics proven. | Retain as raw parameter/configuration data; no prune. |
| 0x09A66–0x09ADD descriptor bank | FND-000039 / REC-000040 prove a 30 × 4-byte descriptor/configuration bank, read by bounded record scanners and token/qualifier tests. | Descriptor differences between EL19A and EL13A do not make this a CVT calibration table or prove any V8 root is CVT-only. | Exclude from tuneable calibration interpretation; retain as configuration evidence, not deletion evidence. |
| 0x0D456 / 0x0D656 and 0x121C4 / 0x123C4 | WO65347 proves all four entries are called sequentially by one unconditional 123-pointer sweep; each pair is independently weighted and blended. | No exclusive runtime transmission selector exists at the only traced dispatcher. “Normal/Trustful” is byte-provenance terminology, not a transmission mode. | Keep separate raw correction surfaces; do not prune either bank. |
| 0x0C756 / 0x119C4 and 0x0C956 / 0x11BC4 | REC-000044 corrects the former mistaken shorthand pairing. Both pairs are separate payload/axis placements with target readers; units remain unresolved. | No evidence that one pair is a CVT-only calibration or unused in the target. | Preserve both corrected pairings; no prune. |
| 0x0CD56 / 0x11FC4 | Target reader/query and signed-centred self-re-entry are recorded in WO90042 / WO65293. | No transmission-exclusive selector or CVT-only endpoint established. | Preserve separate placements, raw units; no prune. |
| 0x10146 | Target helper returns only FFFF/E000 from the indexed result; existing report classifies the surface as system/non-tunable constant. | Constant behavior is not evidence of CVT-specific inapplicability. | Keep non-tunable disposition; no transmission-based deletion. |
| 0x0AFF2 | Existing V8 classification is constant/non-tunable; same-address difference from EL13A is not tied to a verified CVT-exclusive consumer. | No CVT-only ownership established. | Keep constant/non-tunable; no prune. |

The source-pinned EL19A/EL13A/8W83B/EE310 variant reconciliation reports different scanner populations and payload relationships, but explicitly does not infer transmission-control semantics from those relationships. It does not identify a target branch which positively selects a calibration only for CVT or proves it unreachable in MT. Therefore **zero V8 roots are approved for CVT-specific deletion**.

## 5. V8 XML / manifest disposition

No candidate passed the evidence threshold for a new VTC/MAF functional name, unit conversion, category promotion or CVT-specific removal. The correct V8 integration is therefore a reviewed no-op:

- V8 XML remains byte-for-byte unchanged at blob 0c528b8ed3f3702217e5c9f52193b9e64a1f7209.
- 323 calibration roots, 350 child axes and 673 inline scaling declarations remain unchanged.
- Existing useful consensus presentations and raw/provisional objects remain intact.
- No Tier-A WO status/owner/report was modified.
- WO90222 remains independently IN_PROGRESS and was not edited or duplicated.
- WO90220 remains IN_PROGRESS; this report supplies its WO90223 handoff.

This bounded no-op is deliberate. It avoids manufacturing a calibration interpretation or pruning a target object on an unsupported variant hypothesis.

## 6. Evidence sources and stop boundary

Primary repository evidence read and reused:

- CONTROL/WO64906.md — bounded MAF/ISC candidate reconciliation; DB20/DC10 and sub_22C00 no-repeat boundary.
- FINDINGS/records/FND-000039.md and FINDINGS/records/REC-000040.md — 5 × 9 structures, seven-word parameter block and 30 × 4 descriptor bank.
- CONTROL/WO65347.md — normal/Trustful dispatch sweep and weighted blend, no exclusive selector.
- CONTROL/WO90042.md, FINDINGS/records/REC-000044.md, CONTROL/WO65293.md — corrected twin pairings, axes/readers and units boundary.
- CONTROL/WO90153.md and EVIDENCE/EL19A_WO90153_TRACE_V1.md — target read of 0x0EEDE and unresolved query/consumer.
- CONTROL/WO65312.md and CONTROL/WO65315.md — VTC knock-retard and VSS diagnostic symbol context.
- CONTROL/WO70027.md and EVIDENCE/WO70027_TABLE_MAP.tsv, EVIDENCE/WO70027_AXIS_MAP.tsv, EVIDENCE/WO70027_PAYLOAD_COMPARE.tsv — distinct Tiida/Juke structural fixture; no EL19A semantic transfer.
- EVIDENCE/EL19A_MT_AT_CVT_VARIANT_RECONCILIATION_V2.md — source-pinned four-way variant reconciliation and explicit no-semantic-inference boundary.
- CALIBRATIONS/EL19A_SH7058_tunable_v8.xml — reviewed exact V8 object dispositions.

Stop boundary: no broad ROM scan, donor-name transfer, new VTC/MAF unit assignment, transmission-mode selector trace beyond published target results, or Tier-A micro-trace duplication is claimed. The next meaningful VTC step requires a new target-side query producer/physical-domain chain and first consumer for 0x0EEDE, or a distinct EL19A cam-angle surface with direct callsite evidence.


## Post-publication validation readback — 2026-12-06

Publication commit: 3af012089bbc128370e6ba8c3ff2553d04b85729.

- **EL19A Tunable V8 Validation:** run 47701156235 — SUCCESS. Exact V8 XML blob 0c528b8ed3f3702217e5c9f52193b9e64a1f7209; target ROM identity SHA-256 bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a; audit 323 tables / 350 axes / errors=0 / swapped=0 / valid=True; exporter tests 22 PASS; work-order registry validation PASS.
- **Work-Order Metadata Validation:** run 47701156283 — SUCCESS.
- **Work-Order Inbound Reference Audit:** run 47701156273 — SUCCESS.

All three runs were triggered by, and completed successfully for, publication commit 3af012089bbc128370e6ba8c3ff2553d04b85729. The XML itself remained byte-for-byte unchanged; these results validate the reviewed XML blob and the closed WO90223 metadata/report on that commit.

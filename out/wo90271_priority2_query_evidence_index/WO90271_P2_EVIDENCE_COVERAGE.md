# WO90271 Priority 2 — 99-axis cross-image query evidence index

**Disposition:** READ_ONLY / RECORD_ONLY. Scratch output only. No ROM, XML, LST, A2L, calibration, scanner, Findings or work-order file was changed, committed or pushed. No physical unit, sensor, actuator or engine function is assigned.

## 1. Method

1. Rebuild the child-axis population from the V22 XML with the documented rule: a `table` element that is a direct child of a top-level table, has `type` containing `Axis`, has `scaling` containing `Raw`, has a stored extent of at least 8 bytes and has a `storageaddress`. Deduplicate by address and keep every parent root.
2. Cross-check the rebuilt list against the prior scratch audit, but only when its recorded input hashes match the current files.
3. Search every image for every axis payload, keeping all offsets, not the first one. Cap the listed offsets at 64 per axis and image and keep the exact total.
4. Join each matching offset to that image's checked-in scanner table and call export.
5. Attach EL19A target-side reader, callsite and query-source records from the pinned evidence files. No EL19A RAM address is copied into an MR20 image.
6. Form a query group only when the register, the width and the recorded transform agree. Otherwise leave the axis ungrouped.

## 2. Input identities

| Input | SHA-256 | Bytes |
|---|---|---:|
| `CALIBRATIONS/EL19A_SH7058_tunable_v22.xml` | `82a279cafe45fe5313ae3c14b7bdf275e36f34debb62a1d1d36de4b241f9b553` | 373537 |
| `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json` | `3ec573104ee793c0a622af29ed9df29d0ee9ba6d1a183bb1f5747e9bb08fd0a9` | 117536 |
| `VERSA f501.bin` | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | 1048576 |
| `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` | 1048576 |
| `EVIDENCE/side project/dat.zip` | `b7e9804fe1663486fde61167c6803014c8fbb0116ffe78f05fc65b5115a23c9e` | 4285394 |
| `EVIDENCE/Nissan_Qashqai_2006_2.0i_140_hp_Hitachi_BEDxxx_MECxxx_OBD_NR.zip` | `26199e277156bbc7a4834d32c3125db6f0748a974e71e760c7c8d78341b6bace` | 643447 |
| `out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT.tsv` | `3c032f020b8b814743d02e9ddb1cb7d1810e8c7c615d222e60e8446450b6e765` | 53400 |
| `out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT_SUMMARY.json` | `eadb8e3d501d1020d8f77e7076d04e8b5761917feb50a06375456d72bffd0245` | 5191 |
| `out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_AUDIT_MATCH_OFFSETS.tsv` | `3f8a831d955585075d37db6244003a1c614289ea33d7aaefce748041e8eddd74` | 679843 |
| `out/wo90271_twin_matrix_2x2/WO90271_TWIN_MATRIX_2X2_AXES.tsv` | `82ceee5b83b0fc4f784161163aa883b4cdd82c45b7ccd719984a38a9eb08edf9` | 75524 |
| `out/wo90271_twin_matrix_2x2/WO90271_TWIN_MATRIX_2X2_EQUALITY_TRUTH_TABLE.tsv` | `b12a98b248017e0804b1389348988324a8c61fbbebaa8ecd913fe1b413edc1c7` | 41527 |
| `EVIDENCE/EL19A_MR18_MR20_TWIN_MATRIX_V22_RAW_AXIS_MR20_V1.tsv` | `3e9ea56a457c2935765006e03ef3c88b5ebea147790276e5543226c8206b2490` | 25592 |
| `EVIDENCE/EL19A_WO90232_AXIS_DOMAIN_MATRIX_V1.tsv` | `1b4247054b994419fc33ff3fc0750aaf6699464a2fb6556a9008693077611aa1` | 16601 |
| `EVIDENCE/EL19A_WO90232_LOOKUP_CALLSITE_MATRIX_V1.tsv` | `bd69b0d820f2c5f8206b9aded64e1e7922c66831b4d85ffd9ea72e675e3943c6` | 9754 |
| `EVIDENCE/EL19A_WO90232_FFFF857A_QUERY_MATRIX_V3.tsv` | `63db21ed7eda7e6f18acb57dad4735be817f19b87f3194919795a824807611e7` | 742 |
| `EVIDENCE/EL19A_WO90258_V19_AXIS_CALLSITE_CENSUS_V1.tsv` | `932fa37cab54b7c6abf41d7d664a4e6055d1b828a7d80a653a10771ddc226d52` | 57682 |
| `EVIDENCE/EL19A_WO90258_V19_QUERY_REGISTER_GROUPS_V1.tsv` | `be9c925e8af28c2c86d518d225e8e1a333fa3e88aa7f4192b92f6c0d4b62b3f9` | 1648 |
| `EVIDENCE/EL19A_WO90258_V21_SWEEP_QUERY_REGISTER_RESOLUTION_V1.tsv` | `149fda13149d144bfc9e916b94794533aee5642f8fcd91ed9b4b802dfebaf481` | 4197 |
| `EVIDENCE/READER_TRACE_BATCH/per_call_static_flow.tsv` | `fab1f08764de30a02c74449dfbcb0334218b0a9e4598c3392249dd1d6f66f3ae` | 119897 |
| `EVIDENCE/READER_TRACE_BATCH/index_joins.tsv` | `9c20ab212a2d00252605b32c5af1c365d5df8014f91726810ba105a60bb4c4c2` | 108308 |
| `EVIDENCE/READER_TRACE_BATCH/denominator_reconciliation.tsv` | `ca925a06847924c0f42ee1e0a649de8f3a71214568bda012c9f76fed30309a69` | 72859 |
| `EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180703-184814.bin.zip` | `391fafb2b5a0a82e550519c8684695d1f550258c4b4e755f8f9dbae713ad93cd` | 642620 |
| `EVIDENCE/rr roms/14ME6B_2XHK19BDF1-20180802-181458.bin.zip` | `0470cf5ac1f6e718ca34a9d17ab7d8d198967051dba4347cac11a7daf3c69488` | 642620 |

Decoded image identities are in the manifest and in `WO90271_P2_SUMMARY.json`. Images stay separate; the two 14ME6B revisions are never merged even though they share one FID.

| Image | Role | Decoded SHA-256 | FID | CPU | Coverage |
|---|---|---|---|---|---|
| EL19A | PRIMARY_TARGET | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | 8CMCKRN5 | SH705822N | 0x00000-0xFFF88 |
| QASHQAI | PRIMARY_SIX | `6c8073482993f55cb9821b94be08b95cd8d2a53243db79c018ced6b61f8448d2` | 1TRKH1HN6 | SH705828N | 0x00000-0xFFF88 |
| BB13D | PRIMARY_SIX | `bdddc14bc93bd411279b8dc3372a16acd7d2645786b56c6245d9bedc8a1f1c16` | 2TRKHB4N6 | SH705828N | 0x08200-0x100000 |
| 9AH3E | PRIMARY_SIX | `c10df3d208a163d063b963937adf296f10647cd3754042abe91aa59800296aa7` | 2TRKHB4N6 | SH705828N | 0x08200-0x100000 |
| 4ME6B | PRIMARY_SIX | `866c401ff8a1029cc625e5ab2b69a3ca17fc1b35b548d5083ae2f80b2dac09fa` | 2XHK1Q4DP | SH705828N | 0x08200-0x100000 |
| 9SA1A | PRIMARY_SIX | `e17fe4648635a38ae637c02994b0bd83eeaeafceb500df9d6f7d1ef23ac138d7` | 5X11MUNN0 | SH705828N | 0x08200-0x100000 |
| 3HN8A | PRIMARY_SIX | `4bdc3fbdc2d1ec01c7e796bf07992279449e6fc8426c716d26526cd129eace57` | 4XH5EYFT3 | SH705828N | 0x08200-0x100000 |
| 14ME6B_20180703 | SUPPLEMENTAL_COMPARATOR | `059508601a8c259535446df0e3cc6a0e76676576099ff72e898bab91d5e26354` | 2XHK1Q4DP | SH705828N | 0x00000-0xFFF88 |
| 14ME6B_20180802 | SUPPLEMENTAL_COMPARATOR | `707fe48d52e1cceef2163b6c2050a4f21bfaa9b3bbe33411b663371ec00478a4` | 2XHK1Q4DP | SH705828N | 0x00000-0xFFF88 |
| EL13A | MR18_COMPARATOR | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` | 8CMCKRN5 | SH705822N | 0x00000-0xFFF88 |

## 3. Axis population and reconciliation

* Unique child axes: **99**
* Eligible roots that own at least one axis: **108**
* Axes with more than one parent root: **14**
* Axes that match at least one of the six primary images: **84**
* Axes that match all six primary images: **45**
* Axes that match all ten images: **45**
* Axes with no match in any of the six primary MR20 images: **15**

Prior-audit input hashes match: **True**. Prior audit axis rows: 99. Axis-list mismatches: 0.

The historical V22 table has 114 rows. That is not one population: 99 child axes plus 15 top-level table payloads whose own scaling is raw. The two sets stay apart. `0x0AFF2` is the fifteenth payload and is not an axis, so it stays outside the 108-root axis set.

EL13A differing roots, kept separate from the axis counts. The list has 14 rows, and every one of them owns an eligible axis. The separate `0x0AFF2` payload control owns no axis and is not part of this list:

| Root | Type | Bytes | Axes owned by the root |
|---|---|---:|---|
| `0x0B012` | 3D | 256 | 0x0E0E2 |
| `0x0B112` | 3D | 256 | 0x0E0E2 |
| `0x0B212` | 3D | 256 | 0x0E0E2 |
| `0x0B756` | 3D | 128 | 0x0FD3C |
| `0x0C0D6` | 3D | 512 | 0x0FB02,0x0FBF0 |
| `0x0D456` | 3D | 512 | 0x1133A |
| `0x0F0C2` | 2D | 8 | 0x0E3B3 |
| `0x0F276` | 2D | 8 | 0x0E2C1 |
| `0x0F326` | 2D | 8 | 0x0E2C1 |
| `0x10286` | 2D | 32 | 0x1072C |
| `0x10BC8` | 2D | 16 | 0x10BD8 |
| `0x121C4` | 3D | 512 | 0x12E18 |
| `0x0D656` | 3D | 512 | 0x1133A |
| `0x123C4` | 3D | 512 | 0x12E18 |

Axes that differ at the same address against EL13A: **0x1072C, 0x10BD8, 0x1133A, 0x12E18**.

## 4. Per-image payload coverage

| Image | Axes matched / 99 | Same-address matches | All offsets kept | Degenerate payloads |
|---|---:|---:|---:|---:|
| EL19A | 99 | 99 | 59931 | 0 |
| QASHQAI | 67 | 0 | 61226 | 7 |
| BB13D | 67 | 3 | 74487 | 4 |
| 9AH3E | 69 | 1 | 51172 | 6 |
| 4ME6B | 71 | 1 | 90615 | 6 |
| 9SA1A | 60 | 0 | 49212 | 7 |
| 3HN8A | 63 | 0 | 81215 | 7 |
| 14ME6B_20180703 | 71 | 1 | 90813 | 6 |
| 14ME6B_20180802 | 71 | 1 | 90813 | 6 |
| EL13A | 95 | 95 | 59037 | 0 |

Instance classes over all axis and image rows: ADDRESS_PRESERVED 201, DEGENERATE_REPEATED_PATTERN 49, MULTIPLE_RELOCATED 238, NO_MATCH 257, UNIQUE_RELOCATED 245.

Repeated degenerate payload axes: 0x0DF21, 0x0DF2D, 0x0DF39, 0x0DFB0, 0x0E27D, 0x0E285, 0x0EEAE. A degenerate payload is a constant or very short repeat. Its offsets are not evidence of a shared object.

A byte match is a structural instance candidate. It does not prove a shared reader, a logical RAM variable or a physical meaning.

## 5. Reader and callsite coverage

* Callsite rows: **128**
* Axes with any callsite row: **87**
* Proven target readsites: **111** rows on **87** axes
* Scanner candidates: **17** rows
* Images with no scanner export, so no callsite join: BB13D, 9AH3E, 4ME6B, 9SA1A, 3HN8A, 14ME6B_20180703, 14ME6B_20180802

`PROVEN_TARGET_READSITE` is used only where an EL19A reader record names the exact call PC and the axis address. Every MR20 row is `SCANNER_CANDIDATE`: the scanner names a table and a call PC, but no target-side flow proves that call reads this axis. The caller label comes from the scanner's nearest-boundary heuristic, not from a proven function entry.

## 6. Query-source coverage

* Axes with at least one EL19A query or reader record: **92 of 99**
* Query-evidence rows: **420**
* Axes with no query evidence: 0x0DF2D, 0x0F7D2, 0x0FDF0, 0x1005E, 0x104BC, 0x1293E, 0x129DE

Evidence status distribution over the query-evidence rows: SH7058_CONSENSUS 45, STRUCTURAL_CANDIDATE 179, TARGET_PROVEN 24, UNRESOLVED 7.

Status meanings: `TARGET_PROVEN` is an exact EL19A reader call PC with a recorded query register and transform. `SH7058_CONSENSUS` is SH7058-native evidence that does not by itself fix the source for that axis. `STRUCTURAL_CANDIDATE` is payload, scanner or layout evidence only. `CONFLICT` is a credible disagreement. `UNRESOLVED` is no evidence.

## 7. Candidate query groups

Groups formed: **5**, covering **14** axes. Ungrouped axes: **85**. Status counts: STRUCTURAL_CANDIDATE 5.

| Group | Register | Width | Status | Axes |
|---|---|---|---|---|
| QG_01 | `0xFFFF8494` | U16 | STRUCTURAL_CANDIDATE | 0x0E0E2, 0x0F22E, 0x0F4CA, 0x0F50A |
| QG_02 | `0xFFFF84EA` | U16 | STRUCTURAL_CANDIDATE | 0x0F932, 0x1297E |
| QG_03 | `0xFFFF84FE` | U16 | STRUCTURAL_CANDIDATE | 0x0FCDC, 0x1133A, 0x129AE, 0x12E18 |
| QG_04 | `0xFFFF854A` | U16 | STRUCTURAL_CANDIDATE | 0x105DC, 0x12B7E |
| QG_05 | `0xFFFF857A` | U8 | STRUCTURAL_CANDIDATE | 0x0DFFA, 0x0E339 |

No group reaches `TARGET_PROVEN`, because the recorded transform text differs between members in every group. Equal register and width are not enough. The approximately 15-group figure in the work order is not reproduced and is not treated as a target.

## 8. Known conflicts and corrections

### CONFLICT_TRANSIENT_0F226_0F22E

* Axes or registers: 0x0F22E
* Issue: WO90232 V2 correction says the four transient-map callers pass runtime RAM axis pointers, FFFF83FA for the Y/R5 label 0x0F226 and FFFFA074 for the X/R6 label 0x0F22E. The V22 XML also declares ROM-resident raw arrays at 0x0F226 and 0x0F22E, and the 0x0F22E payload matches bytes in 2 of 6 MR20 images at another offset.
* Resolution kept: Both facts hold and are kept separate: the ROM bytes at 0x0F22E exist and match the declared payload, but no target-side evidence proves those ROM bytes are the array the four callers read. The axis stays STRUCTURAL_CANDIDATE for consumption; the runtime FFFF83FA / FFFFA074 axes are recorded as separate runtime query vectors, not as this axis.
* Status: CONFLICT
* Source: EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md lines 81-95, 171-226

### CONFLICT_KNOCK_0E0E2

* Axes or registers: 0x0E0E2
* Issue: 0x0E0E2 is the shared X axis of three Knock Slice maps and has no primary-image payload match, while the same declaration family at 0x0E0BE carries a caller-specific query source.
* Resolution kept: Kept as a shared 3-root axis with NO_PRIMARY_MATCH. The Knock Slice query sources stay caller-specific; the FFFF8494 transformation is not generalised to other callers.
* Status: CONFLICT
* Source: CONTROL/WO90232.md; EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md

### CONFLICT_SHARED_RAM_ALIASING

* Axes or registers: FFFF8494, FFFF84BA, FFFF84B8, FFFF85A4, FFFF85DA, FFFF857A, FFFF84EA, FFFF13D8
* Issue: The same RAM words appear in several caller-specific traces. Equal register numbers do not prove one logical query state, because callers differ in width, shift, clamp and gate.
* Resolution kept: Only the exact caller-specific record is attached to each axis. No global alias or common physical domain is assumed. Query groups require an identical register, width and transform.
* Status: UNRESOLVED
* Source: EVIDENCE/EL19A_WO90258_V19_QUERY_REGISTER_GROUPS_V1.tsv; WO90232 evidence set

### CONFLICT_EL13A_AXIS_DIFF

* Axes or registers: 0x1072C, 0x10BD8, 0x1133A, 0x12E18
* Issue: Four axes differ at the same address against the EL13A MR18 comparator while still matching the declared EL19A payload.
* Resolution kept: Recorded as differing axes; EL13A is a comparison row only and does not replace EL19A as the query baseline.
* Status: CONFLICT
* Source: out/wo90271_raw_axis_audit/WO90271_RAW_AXIS_CENSUS_AUDIT.md section 6

The WO90232 V2 correction is applied: `0x0F226` and `0x0F22E` are not treated as the ROM axes the four transient-map callers read. The ROM bytes at those addresses exist and match the declared payload, but the callers pass `FFFF83FA` and `FFFFA074`. Both facts are recorded and neither is dropped.

## 9. Limits

* The six DAT images are application transfers. Their `0x00000-0x081FF` prefix is an FF placeholder, so a match there is not firmware evidence.
* Match offsets are image-relative. The Qashqai image is 2 MiB and the others are 1 MiB, so offsets are not comparable across images.
* Only EL19A and the Qashqai/EL13A cohort have scanner exports. The five DAT-derived MR20 images have no callsite join, so their reader coverage is zero by construction, not by evidence of absence.
* Query evidence stops at the EL19A target. Writers, alternate writers and physical domains stay `UNRESOLVED` unless a selected source records them.
* No sign, unit, scaling or physical meaning is promoted from a payload match or a scanner join.

## 10. Next best trace targets

1. Trace the four groups with `TARGET_PROVEN` witnesses first: check whether the differing transform text is the same arithmetic written differently. `QG_02`, `QG_03` and `QG_04` have exact EL19A call PCs on both sides.
2. Resolve the 7 axes with no query evidence: 0x0DF2D, 0x0F7D2, 0x0FDF0, 0x1005E, 0x104BC, 0x1293E, 0x129DE.
3. Add scanner exports for BB13D and 9AH3E so their relocated instances have callsite candidates.
4. For `0x0F22E`, trace the readers of the `FFFF83FA` and `FFFFA074` runtime vectors before any ROM axis claim.

## 11. Reproduction

```
python wo90271_p2_query_evidence_index.py --repo-root <repo> --out-dir <scratch>
```

Two consecutive runs write byte-identical files. The script uses no clock, no network and no random values, and sorts every row.

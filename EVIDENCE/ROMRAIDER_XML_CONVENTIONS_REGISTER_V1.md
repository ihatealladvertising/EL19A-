# RomRaider XML Conventions Register — Evidence Snapshot v1

**Status:** RECORDED — descriptive evidence, not a normative project standard  
**Recorded:** 2026-12-05  
**Repository snapshot:** `main` at `58b296b3a57e1cb139757faf5b55f3e70cd790ec`  
**Purpose:** Preserve observable conventions in the repository's existing XML examples for future definition design and tooling decisions.

## 1. Scope and interpretation

This register records observed XML structures and presentation patterns. It is not a complete XML schema audit, a RomRaider compatibility certification, or approval to copy donor semantics into EL19A. Structure and syntax may be reusable; table identity, units, conversions, axes, masks and control meaning still require target-specific evidence.

The inspected tree contained 21 XML paths under `EVIDENCE/`. Several are duplicate copies under `EVIDENCE/rr roms/`; they are not independent examples and must be deduplicated by blob/content identity before prevalence is calculated.

## 2. Source families observed

| File/family | Observed contents | Interpretation and limits |
|---|---|---|
| `6J107_RomRaider.xml` | Mature Nissan definition; 317 `<table>` elements and 105 `<scaling>` declarations | Strong example of explicit table/axis structure, categories, masks and reusable scaling names |
| `6J109_RomRaider.xml` (also `6J109_RomRaider-1.xml`) | Same observed structure/counts as 6J107; alias path is duplicate | Related-family consistency example; duplicate path is not an independent convention vote |
| `9J00B.xml` | 61 tables and 24 named scaling declarations | Alternative Nissan XML style with explicit scaling storage metadata and axis element counts |
| `CF48D.xml` | 265 named table entries, root `<rom base="A2L">` | A2L-derived named-object inventory; sparse storage-address representation, not equivalent to a complete mature map definition |
| `CF49A.xml` | 190 named table entries, root `<rom base="A2L">` | A2L-derived naming and function-description example |
| `6Y324.xml` | Minimal inherited one-table definition, root `<rom base="6Y303">` | Inheritance example only; too small for broad convention inference |
| `EL19A_scalars_A2L_aligned_v2_fragment.xml` | 900 table entries and 900 scaling entries; A2L symbol-prefixed names and tiered categories | Generated/derived EL19A scalar representation; useful symbol/description and scaling association example |
| `EL19A_ETC_Dashpot_Limiters_fragment-2.xml` | 11 table entries and 5 scaling entries; standalone `<tables>` fragment | Target-specific draft; its comment says intended for merging and not load-tested in RomRaider |
| `WO65324_2026-11-27_preview_xml.xml` | 615 table entries and four raw storage scalings | Generated discovery preview; raw/provisional objects and separate-axis representation |
| `WO65324_2026-11-27_delta114_preview_xml.xml` | 238 table entries and four raw storage scalings | Smaller delta preview; same raw scaling vocabulary |
| `EL19A_XML_PREVIEW/EL19A_1D_preview.xml` | Small 1D preview | Preview-only evidence, not a mature ROM definition |

The two 6J109 paths and duplicate copies under `EVIDENCE/rr roms/` must not inflate family counts. CF49A also has a duplicate path.

## 3. Recurring structural conventions

### 3.1 Explicit object type and geometry

The mature 6J examples use table `type` values such as `3D`, `X Axis` and `Y Axis`. Map objects carry explicit `storageaddress`, `storagetype`, `sizex`, `sizey`, `endian`, category and, where required, mask attributes. Associated axes are separate table entries with their own addresses and names.

The 9J00B example uses `3D`, `2D`, `X Axis`, `Y Axis` and `Static Y Axis`, with attributes such as `address`, `elements`, `level`, `flipy` and named `scaling` references. This is a distinct dialect/style within the repository.

The EL19A preview files also represent maps and axes as separate objects, with explicit storage addresses/types and map dimensions. This is a useful precedent for retaining axes independently rather than flattening them into map metadata.

### 3.2 Scaling is separate from stored data

Observed scaling approaches include:

- **6J named bases:** examples include `Degrees Adjustment (x-64)`, `Axis Percentage (x*0.78125)`, `Axis RPM (x*50)` and display/permission scalings. Tables reference named scaling bases.
- **9J reusable definitions:** examples include `1byteDec`, `1byteHex`, `2byteDec` and `2byteHex`, with units, `toexpr`, `frexpr`, format, min/max/increment, `storagetype` and endian.
- **EL19A A2L-aligned scalars:** generated names such as `COMP_0018_uint8` and `COMP_0364_uint8` associate objects with conversion definitions.
- **EL19A raw previews:** `Raw_UBYTE`, `Raw_SBYTE`, `Raw_UWORD` and `Raw_SWORD` use identity conversions and explicitly declare storage type/endian.
- **EL19A dashpot fragment:** named conversions include `QDSPT_LitersPerMin`, `TVO_Degrees`, `Percent_Raw128` and `Temp_C_Offset50`, with forward/inverse expressions plus increments and storage metadata.

These are multiple project-era approaches, not one repository-wide canonical scaling syntax. Preserve the distinction between raw storage, display conversion and semantic interpretation. A donor expression is a lead, not target proof.

### 3.3 Naming and categories

Observed naming styles include:

- Human-readable functional names in 6J, e.g. `High Octane Ignition Timing Map (16x16)`.
- Hierarchical functional categories in 6J, e.g. `Ignition Timing//Main`, `Ignition Timing//Knock Control`, and nested Fuel Delivery categories.
- Shorter functional categories in 9J00B, e.g. `Timing`, `Fuel`, `Limits`, `Intake`, `Idle` and `ECUPeriphery`.
- A2L symbol + description in EL19A A2L-aligned XML, e.g. `mPILMTAT - Retard limit ignition timing`.
- Evidence/structure-oriented names in generated previews, e.g. `RAW_0x09B2E_3D_AXIS_uint8_16x16` and `AXIS_0x0E4BC`.
- Tier-oriented A2L categories such as `SPEC//A2L Scalars//Tier A//...`.

The examples support retaining original A2L symbols alongside readable descriptions where available, while using explicit address/geometry/storage labels for unresolved discoveries. Categories should communicate function only to the degree supported. Provisional status should remain visible rather than being hidden by an overconfident title.

## 4. Masks, overlays and shared storage

The 6J ignition examples demonstrate separate logical views of the same physical storage using masks `7F` and `80` (map data and a knock-window/flag view). This proves the format can express bitfield/overlay representations; it does not establish that any particular EL19A address should be split or masked. Require independent target-side bit-use evidence before doing so.

Separate XML objects may also share or repeat axis definitions. Axis sharing and object identity should be recorded explicitly; do not silently merge separate placements solely because their bytes or values match.

## 5. Repository-wide consistency assessment

**There is meaningful consistency within some definition families, but no single repository-wide XML convention.**

- Mature 6J definitions are the strongest internally consistent reference for complete RomRaider map structure, named scales, axis objects, categories and masks.
- 9J00B is a second, materially different syntax/style.
- CF48D/CF49A are sparse A2L-derived symbol/address inventories rather than complete equivalents of mature RomRaider definitions.
- EL19A generated previews and fragments use evolving conventions tailored to raw discovery, A2L scalar extraction or subsystem-specific drafts.
- Duplicate archive/path copies must be deduplicated before counting agreement or prevalence.
- A common XML root tag alone does not imply common schema semantics or importer behavior.

## 6. Candidate conventions to consider for future EL19A work

These are recommendations for consideration, not automatically binding rules:

1. Give every map/curve an explicit object type, storage address, storage type/width, endian and geometry.
2. Represent X/Y axes as explicit objects when the definition format and source evidence support them; record their address, count, storage, orientation, sharing and conversion separately.
3. Use named reusable scaling declarations with explicit forward/inverse expressions and storage metadata; keep identity/raw scaling where conversion is unknown.
4. Prefer original A2L symbol + concise description when a symbol is actually linked to the target object. Otherwise use stable address + geometry + storage naming.
5. Use a consistent functional category hierarchy for the EL19A production definition, but do not promote uncertain function names merely to make categories look complete.
6. Use masks/overlays only when target-side bit semantics are established.
7. Keep source provenance, confidence and unresolved semantic boundaries in evidence/findings/inventory records rather than relying on the XML title alone.
8. Preserve the distinction between mature loadable definitions, sparse A2L-derived inventories, generated previews and unvalidated fragments.

## 7. Explicit non-conclusions

This snapshot does not establish:
- which donor scaling or unit expression is correct for any EL19A table;
- that all XML dialects in the repository are accepted by the same RomRaider version;
- that every fragment or preview loads as a complete ROM definition;
- that identical byte payloads imply identical logical calibration functions;
- or that a naming/category pattern is universal merely because it appears in one family.

## 8. Follow-on archive comparison

Three repository archives appear to be the intended next comparison set:

- `EVIDENCE/NissanDefinitions-master.zip` (blob `ce0ac07bc56a4cf8ed8699b38ca03d5e6377a25a`, 196,965 bytes)
- `EVIDENCE/NissanDefs-master.zip` (blob `f4b006b0b6169a4caf92257e47f2ebc6e9a1c20b`, 36,737 bytes)
- `EVIDENCE/NissanDefs-master(1).zip` (blob `4b2340cdc4070ef7e7532e673c8d0f431e5dce87`, 90,292 bytes)

Their archive contents have **not yet been inspected or compared**. See `CONTROL/ARCHIVE/2026-12-06/closed-work-orders/WO90086.md`. The three archive names are recorded as the intended set; verify this interpretation before treating it as definitive if the user meant a different group.



### 8.1 Archive-container inventory — metadata-only checkpoint (2026-12-05)

All three ZIP central directories were read from the pinned GitHub blobs. This is a verified container/member inventory; XML member payloads have not yet been decompressed and parsed.

| Archive | Total members | XML members | Non-XML members | XML uncompressed bytes |
|---|---:|---:|---:|---:|
| `NissanDefinitions-master.zip` | 211 | 190 | 21 | 704,412 |
| `NissanDefs-master.zip` | 43 | 36 | 7 | 95,596 |
| `NissanDefs-master(1).zip` | 91 | 83 | 8 | 223,099 |
| **Total occurrences** | **345** | **309** | **36** | **1,023,107** |

Across the three archives there are 218 case-sensitive XML basenames, or 202 when basename case is folded. Case-folding is useful for candidate matching only: case differences are preserved because archive paths and XML identifiers may be case-sensitive. These are basename counts, not unique content counts.

Pairwise overlap by exact case-sensitive basename, checked using central-directory CRC32 and uncompressed size:

| Pair | Shared exact-case basenames | Same CRC32 + size | Different CRC32 and/or size |
|---|---:|---:|---:|
| Definitions vs Defs | 21 | 0 | 21 |
| Definitions vs Defs (1) | 56 | 0 | 56 |
| Defs vs Defs (1) | 34 | 2 | 32 |

The two same-name, same-CRC32/size entries between the latter pair are `5Y701.xml` and `CD800.xml`. This is a strong duplicate-content indicator, but a final exact-byte SHA-256 comparison should still be made after extraction. No exact same-name payload match was found between the larger `NissanDefinitions-master.zip` archive and either smaller archive.

**Preliminary implication:** these are not simply three interchangeable copies of one package. They have substantial overlapping filename populations but many same-name XML files differ in size/CRC, consistent with materially different revisions or export styles. The larger archive is organized into vehicle subdirectories and contains shared `A2L.xml` and `ScalingData.xml` resources; the two smaller archives are mostly flat collections and include `xmlheader`, `xmlfooter`, and `table_templates` support files. Full semantic/schema comparison remains pending.

**Method boundary:** CRC32/size and central-directory member metadata are not cryptographic content hashes and do not establish XML semantics. All 309 XML member occurrences are ZIP method 8 (DEFLATE) in the inspected archives; the current remote inspection pass can enumerate metadata but does not decompress the members. The next step requires a local extraction/parser environment.

## 9. Source paths

- `EVIDENCE/6J107_RomRaider.xml`
- `EVIDENCE/6J109_RomRaider.xml`
- `EVIDENCE/9J00B.xml`
- `EVIDENCE/6Y324.xml`
- `EVIDENCE/CF48D.xml`
- `EVIDENCE/CF49A.xml`
- `EVIDENCE/EL19A_scalars_A2L_aligned_v2_fragment.xml`
- `EVIDENCE/EL19A_ETC_Dashpot_Limiters_fragment-2.xml`
- `EVIDENCE/WO65324_2026-11-27_preview_xml.xml`
- `EVIDENCE/WO65324_2026-11-27_delta114_preview_xml.xml`
- `EVIDENCE/NissanDefinitions-master.zip`
- `EVIDENCE/NissanDefs-master.zip`
- `EVIDENCE/NissanDefs-master(1).zip`


## 10. Expanded survey scope — all non-EL19A ROM definitions (2026-12-05)

The next phase is intentionally broader than the three Nissan ZIPs listed above. The objective is to document the range of XML definition approaches actually used across the repository's available ROMs, while excluding EL19A production definitions, historical EL19A definitions, EL19A fragments and generated EL19A previews from the survey corpus and all convention-prevalence denominators.

The repository already contains a wider evidence base than the initial standalone-file review:

- WO70048 records a recursive inventory attempt covering 13 loose XML files, 146 ZIP archives, 624 XML/table_templates archive members and 25,672 extracted table entries. Its report claims 637 inventory rows and 622 duplicate-content entries, but its loose-file rows contain the error 'hashlib' has no attribute 'crc32' and zeroed metadata. Those loose-file rows and aggregate counts are therefore not accepted as validated results until independently re-run.
- The 2026-12-02 source-independence audit indexes 316 XML document records: 164 primary near-duplicate, 73 independent A2L, 71 inherited XML, 4 unknown and 4 copied A2L. These are document-lineage classes, not XML syntax/dialect classes. Tag totals overlap and must not be summed. Same-name variants and inherited documents are not independent convention votes.
- The three principal Nissan ZIPs contain 309 XML member occurrences (190, 36 and 83 respectively). This is only a subset of the wider archive corpus. Pairwise filename/CRC metadata comparisons are preliminary and do not substitute for member SHA-256 or XML parsing.

The comprehensive read-only survey is tracked in CONTROL/WO90087.md. It will build a valid source manifest, separate document lineage from structural dialects, compare actual XML roots/attributes/table/axis/scaling/naming/category/mask/inheritance approaches across ROMs, and record practical trade-offs. It will not modify any EL19A or donor definition. This section records scope and known evidence limitations only; it does not claim that the survey has been completed.
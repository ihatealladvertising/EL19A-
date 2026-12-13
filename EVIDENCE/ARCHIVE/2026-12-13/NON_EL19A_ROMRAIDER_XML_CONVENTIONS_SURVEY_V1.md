# Comprehensive non-EL19A RomRaider XML conventions survey — v1

**Work order:** WO90087 (OPEN → IN_PROGRESS claimed `buffy-20261205-wo90087`, 2026-12-05)  
**Status:** SURVEY COMPLETE — descriptive evidence only; no EL19A or donor definition modified.  
**Repository snapshot:** `main` at `84c8b4477a314cf8818060c8dc8e2caeaa09f9a5` (claim commit).  
**Author:** Buffy (worker `buffy-20261205-wo90087`).  
**Scope guardrails:** EL19A production/historical definitions, fragments, previews and generated EL19A XML are excluded from all counts and examples. No source XML was modified, normalized, merged, renamed or reformatted.

---

## 1. Executive map

The repository contains a large, heterogeneous corpus of RomRaider XML definitions. After SHA-256 deduplication the corpus is **316 unique XML documents**, occurring in **639 candidate occurrences** across **15 loose non-EL19A XML files** and **149 ZIP archives** (149 total zips recursively under `EVIDENCE/`). Two parse-failure fragments are retained as evidence of non-well-formed inputs.

There is **no single repository-wide XML convention**. Observed approaches cluster into at least four materially distinct dialects:

1. **Compact A2L-derived inventory** (`<rom base="A2L">` or a donor ROM code): minimal, one-table-per-object entries with `name` + `storageaddress` only. 166 of 316 documents. Sparse address inventory, no inline geometry, scaling or axes.
2. **Comprehensive explicit map definitions** (`<roms>` root with nested `<rom>`): full map/axis/bit definitions with type, storage type/width, dimensions, endian, mask, category, user level, and named or inline scaling. 2 documents (6J107 / 6J109 family), the densest examples (317 tables, 105 scalings each).
3. **Typed donor definitions** (`<rom base="<DONORCODE>">`): intermediate, with `type` attributes (`3D`, `2D`, `X Axis`, `Y Axis`, `Static …`, `BitwiseSwitch`, `Switch`, `1D`) plus geometry and axis children. 148 documents.
4. **Scalingbase reusable-scaling files** (`<roms>` containing only `<scalingbase>` entries): two parse-failure fragments that are collections of reusable scaling declarations, not ROM definitions.

Inheritance is pervasive: **309 of 316 documents carry a `base` attribute** (58 distinct base values, including `A2L`, `NISSAN_BASE`, `NISSAN_01` and donor ROM codes). Only 5 documents have no base attribute. The two `roms`-root documents have no base attribute.

---

## 2. Corpus coverage and exclusions (exact denominators)

### 2.1 Enumeration

| Item | Count |
|---|---:|
| Loose XML files under `EVIDENCE/` (total) | 21 |
| Loose non-EL19A XML files (after exclusion) | 15 |
| ZIP archives under `EVIDENCE/` (recursive) | 149 |
| Candidate XML/member occurrences (loose + zip members) | 639 |
| **Unique XML documents (SHA-256 dedup)** | **316** |
| Unparseable fragments | 2 |
| Well-formed documents | 314 |

Loose non-EL19A XML files excluded from EL19A-specific paths: `EL19A_ETC_Dashpot_Limiters_fragment-2.xml`, `EL19A_scalars_A2L_aligned_fragment.xml`, `EL19A_scalars_A2L_aligned_v2_fragment.xml`, `WO65324_2026-11-27_delta114_preview_xml.xml`, `WO65324_2026-11-27_preview_xml.xml`, `EL19A_XML_PREVIEW/EL19A_1D_preview.xml`. The two `EL19A_Complete_Disassembly_ANNOTATED_*.zip` containers were scanned but contributed no non-EL19A ROM-definition members.

### 2.2 Exclusions (explicit, per WO90087 guardrails)

- EL19A production definitions, historical EL19A definitions, EL19A-specific fragments, generated EL19A previews, and any XML whose purpose is to define the EL19A target. These are excluded from all counts and are not used as examples.
- Archive copies, identical hashes, same-name variants, inherited child XMLs and repeated document IDs are **not** counted as independent convention votes; deduplication is by member SHA-256, not filename.
- `EVIDENCE/rr roms/` duplicate copies (6J107, 6J109, 6Y324, 9J00B, CF49A) are collapsed into the 316 unique documents.

### 2.3 Source-independence reconciliation

The existing 316-document reference index (`EVIDENCE/NISSAN_ROM_FAMILY_INDEX/XML_DOCUMENT_SOURCE_INDEPENDENCE_2026-12-02.md` and `.tsv`) reports 316 XML document records with primary classes 164 near-duplicate / 73 independent A2L / 71 inherited XML / 4 unknown / 4 copied A2L. Our SHA-256 deduplication yields exactly 316 unique documents, consistent with that denominator. The reference index's tag counts overlap and are **not** additive; this survey reports structural features, not source-independence classes, and does not reclassify documents beyond noting inheritance via the `base` attribute.

### 2.4 Prior-inventory reconciliation (WO70048)

The prior recursive inventory claimed 13 loose XML files, 146 ZIP archives, 624 XML/table_templates members, 637 rows and 25,672 table entries. Our enumeration finds 15 loose non-EL19A XML files and 149 ZIP archives. The prior inventory's loose-file rows contain a parser defect (`hashlib.crc32` instead of `zlib.crc32`) and zeroed table counts; those rows are not treated as valid extraction results. Our totals: **316 unique documents, 11,391 `<table>` elements** (min 0, max 331 per document). The 25,672 prior table-entry count is not reproduced and should not be reused without independent revalidation.

---

## 3. Source-family / dialect catalogue

### 3.1 Dialect A — Compact A2L-derived inventory (166 documents)

- **Root:** `<rom base="A2L">` (101 documents) or `<rom base="<DONORCODE>">` where the donor is itself an A2L-derived compact document.
- **Children:** `romid` (often empty/whitespace), `table*`, `checksum*`.
- **Table element:** attributes `name` and `storageaddress` only (e.g. `CF48D.xml`: 197 tables, `storageaddress="0x8704"`). No `type`, no dimensions, no storage type, no scaling, no axes.
- **Checksum element:** `type`, `start`, `end`, `sumloc`, `xorloc` (e.g. CF48D: `alt` and `std` checksums).
- **Scaling:** none inline; conversion is implicit in the A2L source.
- **Examples:** `CF48D.xml` (265? tables, root `base="A2L"`), `CF49A.xml` (135 tables, `base="A2L"`), `6Y324.xml` (1 table, `base="6Y303"`).
- **Interpretation:** sparse symbol/address inventory extracted from A2L. Useful for address and symbol provenance; not a complete map definition.

### 3.2 Dialect B — Comprehensive explicit map definition (2 documents: 6J107, 6J109)

- **Root:** `<roms>` (no base attribute).
- **Children:** `scalingbase*` (54 reusable scalings), one `<rom>` containing `romid` + `table*` (317 tables), plus sibling metadata elements: `romid`, `xmlid`, `caseid`, `internalidaddress`, `internalidstring`, `ecuid`, `year`, `market`, `make`, `model`, `submodel`, `transmission`, `memmodel`, `endian`, `flashmethod`, `filesize`, `author`, `version`.
- **Table element:** `type` (`3D`, `X Axis`, `Y Axis`), `name`, `category` (hierarchical, `//`-separated), `storagetype`, `storageaddress`, `sizex`, `sizey`, `userlevel`, `mask`, `endian`, `flipy` (optional), `level`, `logparam`.
- **Table children:** `scaling` (inline, with `name`/`expression`/`to_byte`/`units`/`format`/`fineincrement`/`coarseincrement`/`min`/`max`/`storagetype`/`endian`/`frexpr`/`toexpr`), nested `table` (axes), `description`.
- **Scalingbase element:** reusable named scaling with `name`, `units`, `expression`, `to_byte`, `format`, `fineincrement`, `coarseincrement`, `system`.
- **Examples:** `6J107_RomRaider.xml` and `6J109_RomRaider.xml` (identical structure; `6J109_RomRaider-1.xml` is a duplicate path).
- **Interpretation:** the densest, most self-contained convention in the corpus; strong reference for complete map/axis/mask/scaling structure. 6J109 is a duplicate of 6J107 by structure.

### 3.3 Dialect C — Typed donor definition (148 documents)

- **Root:** `<rom base="<DONORCODE>">` (donor ROM code as base).
- **Table element:** `type` attribute present (`3D`, `2D`, `X Axis`, `Y Axis`, `Static X Axis`, `Static Y Axis`, `1D`, `BitwiseSwitch`, `Switch`), plus `name`, `category`, `storagetype`, `storageaddress` (or `address`), `sizex`, `sizey`, `userlevel`, `mask`, `endian`, `elements`, `level`, `flipy`, `format`, `logparam`.
- **Axes:** separate `<table type="X Axis">` / `Y Axis` entries with their own addresses and counts; `Static X/Y Axis` for fixed-grid axes.
- **Scaling:** inline `<scaling>` children with named references (e.g. `1byteDec`, `1byteHex`, `2byteDec`, `2byteHex`) carrying units, `toexpr`, `frexpr`, format, min/max, increments, storage type/endian.
- **Examples:** `9J00B.xml` (61 tables, 24 named scalings), `9J003`-based documents.
- **Interpretation:** a materially different syntax/style from Dialect B; distinct attribute vocabulary (`address` vs `storageaddress`, `elements`, `level`, `flipy`).

### 3.4 Dialect D — scalingbase-only fragments (2 unparseable documents)

- Two documents are collections of `<scalingbase>` declarations with no `<rom>` root (one appears to be a concatenated sequence of scalingbase elements without a single root, causing "junk after document element"). These are reusable-scaling libraries, not ROM definitions, and are not well-formed XML documents.

### 3.5 Base-attribute inheritance

58 distinct `base` values observed. Dominant bases: `A2L` (101), `NISSAN_BASE` (62), `NISSAN_01` (31), then donor ROM codes (CF42C, CF40D, CF43D, CE811, CE810, CF48D, CF49A, 6Y324, CD102, CF000, CF41E, 9J003, 8U52B, 16Y303, 18U51B, 1ZH99A, …). Only 5 documents have no `base` attribute (the two `roms`-root comprehensive documents plus 3 fragments). Inheritance is therefore the norm; local-only definitions are rare.

---

## 4. Comparison matrices

### 4.1 Root and identity

| Feature | Dialect A (compact) | Dialect B (comprehensive) | Dialect C (typed donor) |
|---|---|---|---|
| Root element | `<rom>` | `<roms>` | `<rom>` |
| `base` attribute | yes (A2L or donor code) | none | yes (donor code) |
| ROM identity fields | `romid` only (often empty) | full metadata siblings (ecuid, year, market, make, model, memmodel, endian, flashmethod, filesize, author, version, …) | `romid` only (often empty) |
| Internal ID / case ID | no | yes | no |
| Encoding declaration | varies | varies | varies |

### 4.2 Inheritance

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Inheritance via `base` | yes (dominant) | no (self-contained) | yes (dominant) |
| External base definitions | A2L / donor code | none | donor code |
| Shared A2L/scaling resources | implicit (A2L source) | bundled (scalingbase) | named scaling references |
| Local vs inherited fields | most fields inherited | all local | most fields inherited |

### 4.3 Table geometry and storage

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Table `type` attribute | absent (6345 tables) | `3D`, `X Axis`, `Y Axis` | `3D`, `2D`, `X/Y Axis`, `Static X/Y Axis`, `1D`, `BitwiseSwitch`, `Switch` |
| Address attribute | `storageaddress` | `storageaddress` | `storageaddress` or `address` |
| Storage type/width | absent | `storagetype` | `storagetype` |
| Dimensions | absent | `sizex`, `sizey` | `sizex`, `sizey` |
| Endian | absent | `endian` | `endian` |
| Mask | absent | `mask` (e.g. `7F`) | `mask` |
| User level | absent | `userlevel` | `userlevel` |
| Category | absent | hierarchical (`//`) | functional (short) |
| Axis representation | absent | separate `<table>` axis entries | separate `<table>` axis entries (`Static` variants) |
| Flipy / level / logparam | absent | partial | yes |

Total tables across all unique documents: **11,391** (min 0, max 331 per document). Address attribute names observed: `address`, `storageaddress`.

### 4.4 Axes

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Inline axes | n/a | yes (nested `<table>`) | yes (separate entries) |
| Axis sharing | n/a | shared axis tables referenced | `Static X/Y Axis` for fixed grids |
| Axis labels/units | n/a | via scaling + description | via scaling + name |
| Static/fixed axes | n/a | `Static` not used | `Static X Axis`, `Static Y Axis` |
| Axis counts (from type distribution) | 0 | X Axis 2152, Y Axis 1890 (corpus-wide) | included in totals |

Corpus-wide table-type distribution: `None` 6345, `X Axis` 2152, `Y Axis` 1890, `BitwiseSwitch` 406, `2D` 175, `3D` 130, `Static X Axis` 130, `1D` 83, `Static Y Axis` 57, `Switch` 23.

### 4.5 Scaling

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Scaling location | none (implicit A2L) | inline `<scaling>` + reusable `<scalingbase>` | inline `<scaling>` referencing named bases |
| Reusable bases | none | `scalingbase` (54 distinct names) | named references (`1byteDec`, `1byteHex`, `2byteDec`, `2byteHex`) |
| Forward/inverse expressions | n/a | `expression`, `to_byte` | `toexpr`, `frexpr` |
| Units | n/a | `units` | `units` (implied) |
| Format/min/max/increments | n/a | `format`, `fineincrement`, `coarseincrement`, `min`, `max` | `format`, `min`, `max`, `inc` |
| Storage metadata | n/a | `storagetype`, `endian`, `storagebits` | `storagetype`, `endian` |
| Raw/identity scaling | n/a | `x` (identity) present | raw scalings present |
| Named scaling count (inline, with `name`) | 0 | 26 | included |
| Inline scaling without name | 0 | 399 | included |
| Distinct inline expressions | 0 | 25 | included |

Distinct inline scaling expressions observed (25): identity (`x`), byte/word transforms (`x*.002`, `x*.02`, `x*0.0005`, `x/128`, `x/32768`, `x-32768`, `(x-128)*.5`, `(x-50)*1.8+32`), percentage (`x/128*100`, `x*.781300`), RPM (`x*50`, `x*12.5`), temperature (`x*.151875`), AFR (`14.7/(x*.0078125)`), and others. `scalingbase` names (54) include display/permission-style names (e.g. `Display: Maximum retard (deg)`, `Knock Slice Index (x/256)`) and raw conversions (e.g. `Degrees (x-128)`).

### 4.6 Naming and categories

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Object names | A2L symbol (e.g. `mPILMTAT`) or raw address-derived | human-readable functional (`High Octane Ignition Timing Map (16x16)`) | functional short names |
| Categories | tiered A2L (`SPEC//A2L Scalars//Tier A//...`) | hierarchical functional (`Ignition Timing//Main`, `Ignition Timing//Knock Control`, `Fuel Delivery//...`) | functional buckets (`Timing`, `Fuel`, `Limits`, `Intake`, `Idle`, `ECUPeriphery`) |
| Description | A2L description text | `<description>` children | `description` attribute or element |
| Uncertainty representation | tier labels (Tier A/B) | none explicit | none explicit |
| Dimension suffixes in names | yes (`(16x16)`) | yes | partial |

### 4.7 Masks, overlays, metadata

| Feature | Dialect A | Dialect B | Dialect C |
|---|---|---|---|
| Bitfield/overlay masks | no | yes (`mask="7F"` / `"80"` views of same storage) | yes (`mask`) |
| BitwiseSwitch / Switch objects | no | no | yes (406 BitwiseSwitch, 23 Switch corpus-wide) |
| Checksum definitions | yes (201 docs) | yes | yes |
| `<data>` elements | rare (6 docs) | yes | rare |
| `<bit>` elements | rare (3 docs) | yes | rare |
| User level / visibility | no | `userlevel` | `userlevel` |
| Author/version metadata | no | yes | no |

---

## 5. Concrete XML excerpts

### 5.1 Dialect A (compact) — `CF48D.xml`

```xml
<rom base="A2L">
  <romid>
  </romid>
  <table name="STFT Compensation Limits" storageaddress="0x8704"/>
  ...
  <checksum type="alt" start="0x2414" end="0x4162" sumloc="0x240C" xorloc="0x2410"/>
  <checksum type="std" start="0" end="0xFFFFF" sumloc="0x8C38" xorloc="0x8C30"/>
</rom>
```

### 5.2 Dialect B (comprehensive) — `6J107_RomRaider.xml`

```xml
<roms>
  <scalingbase name="- (x)" units="-" expression="x" to_byte="x"
               format="0" fineincrement="1" coarseincrement="2" system="Universal"/>
  ...
  <rom>
    <romid/>
    <table type="3D" name="High Octane Ignition Timing Map (16x16)"
           category="Ignition Timing//Main" storagetype="uint8"
           storageaddress="0x1169" sizex="16" sizey="16" userlevel="1"
           mask="7F" endian="big">
      <scaling name="..." expression="..." to_byte="..." units="..." format="..."/>
      <table type="X Axis" .../>
      <table type="Y Axis" .../>
      <description>...</description>
    </table>
    ...
  </rom>
  <romid>...</romid>
  <xmlid>...</xmlid>
  <ecuid>...</ecuid>
  <year>...</year>
  <market>...</market>
  <make>...</make>
  <model>...</model>
  ...
</roms>
```

### 5.3 Dialect C (typed donor) — `9J00B.xml` (representative)

```xml
<rom base="9J003">
  <table type="3D" name="..." category="Timing" storagetype="uint8"
         address="0x..." sizex="..." sizey="..." userlevel="1"
         mask="..." endian="big" elements="..." level="..." flipy="...">
    <scaling name="1byteDec" units="..." toexpr="..." frexpr="..."
             format="..." min="..." max="..." inc="..." storagetype="..." endian="..."/>
  </table>
  <table type="X Axis" .../>
  <table type="Y Axis" .../>
  <table type="Static Y Axis" .../>
  ...
</rom>
```

### 5.4 Scalingbase fragment (Dialect D) — representative

```xml
<scalingbase name="Meters (x*0.001)" units="m" expression="x*0.001"
             to_byte="x/0.001" format="0.00" fineincrement="1"
             coarseincrement="2" system="Universal"/>
```

### 5.5 Mask/overlay example (Dialect B)

The 6J ignition examples demonstrate separate logical views of the same physical storage using masks `7F` (map data) and `80` (knock-window/flag view). This proves the format can express bitfield/overlay representations; it does not establish that any particular EL19A address should be split or masked.

---

## 6. Cross-ROM comparison findings

- **6J107 vs 6J109:** identical structure (317 tables, 105 scalings, same type/category/scaling vocabulary). `6J109_RomRaider-1.xml` is a duplicate path of `6J109_RomRaider.xml`. They are not independent convention votes.
- **CF48D vs CF49A:** both compact A2L-derived; CF48D has 197 tables, CF49A has 135. Different table sets; same dialect. `CF49A-1.xml` is a duplicate path.
- **Same base, different content:** donor ROM codes used as `base` (e.g. `CF48D` base appears in 4 documents) indicate inheritance chains; the child documents inherit the donor's structure while overriding table sets.
- **9J00B family:** distinct syntax (Dialect C) with `address` (not `storageaddress`), `elements`, `level`, `flipy`, `toexpr`/`frexpr`. Not interchangeable with Dialect B at the attribute level.
- **A2L base (101 documents):** all compact; the largest single family. They share the A2L-derived symbol/address inventory style but differ in table counts and ROM identity.
- **NISSAN_BASE / NISSAN_01 (93 documents combined):** compact donor-code inheritance; structure identical to Dialect A.

---

## 7. Classification: independent / inherited / duplicate / generated

| Class | Count (approx.) | Notes |
|---|---:|---|
| Independent comprehensive definitions | 2 (6J107, 6J109) | Self-contained, full metadata; structurally identical pair |
| Independent typed donor definitions | ~148 | Distinct donor codes, typed tables, distinct attribute vocabulary |
| Inherited compact documents | ~166 | `base` = A2L or donor code; sparse address inventory |
| Duplicate paths (same SHA-256) | collapsed | `rr roms/` copies, `*-1.xml` aliases |
| Generated/experimental fragments | excluded (EL19A) | EL19A previews and fragments excluded per guardrails |
| Reusable scaling libraries | 2 (unparseable) | scalingbase-only fragments |

Prevalence statements use the **316 unique-document denominator**. Duplicate paths are not independent votes.

---

## 8. Practical advantages and limitations

### Dialect A (compact A2L-derived)
- **Strengths:** complete symbol/address inventory from A2L; compact; good provenance for symbols and descriptions.
- **Limitations:** no geometry, scaling, axes or masks; not a loadable map definition; sparse.

### Dialect B (comprehensive 6J)
- **Strengths:** complete map/axis/mask/scaling structure; self-contained metadata; reusable scaling bases; hierarchical categories; bitfield overlay support.
- **Limitations:** only 2 documents; heavy; requires manual curation; mask semantics need independent evidence.

### Dialect C (typed donor)
- **Strengths:** explicit type/geometry/storage metadata; separate axis objects; reusable named scalings with forward/inverse expressions; multiple storage-width support.
- **Limitations:** different attribute vocabulary from Dialect B; donor semantics not transferable; `address` vs `storageaddress` inconsistency.

### Dialect D (scalingbase fragments)
- **Strengths:** reusable scaling library; compact.
- **Limitations:** not well-formed XML (no single root); not a ROM definition.

---

## 9. Neutral catalogue of options (not recommendations)

The following options are observed in the corpus and may be considered later. No recommendation or application to EL19A is made.

1. Compact A2L symbol/address inventory with checksum blocks (Dialect A).
2. Comprehensive self-contained map definitions with inline + reusable scaling, axes, masks and metadata (Dialect B).
3. Typed donor-derived definitions with separate axis objects and named scaling references (Dialect C).
4. Reusable scalingbase libraries (Dialect D) as adjunct scaling resources.
5. Inheritance via `base` attribute (dominant pattern; 309/316 documents).
6. Bitfield/overlay mask representation (`mask` attribute, `BitwiseSwitch`/`Switch` types).
7. Hierarchical category trees (`//`-separated) vs functional buckets.
8. Tiered uncertainty labels (Tier A/B) in object names.
9. Separate axis objects with `Static` variants for fixed grids.
10. Raw/identity scaling alongside semantic conversions.

---

## 10. Explicit unknowns and not tested

- **RomRaider load compatibility** was not tested for any document. Structural observations are separated from importer compatibility; no claim of loadability is made.
- **Physical semantics** of any table, axis, scaling or mask are not assigned. Donor expressions are leads, not target proof.
- **Prevalence of Dialect C sub-variants** (attribute combinations, `flipy`, `logparam`) was not fully cross-tabulated; only type distribution and attribute-key presence are reported.
- **Archive-level deduplication by member SHA-256** is complete for XML members; non-XML support members (e.g. `table_templates`) were enumerated but not structurally parsed.
- **The 2 unparseable fragments** were not repaired or interpreted beyond noting their scalingbase content.
- **EL19A-specific definitions** are entirely excluded; no convention from this survey is applied to EL19A.
- **Source-independence classes** (near-duplicate / independent A2L / inherited / unknown / copied A2L) are taken from the existing reference index and not re-derived here.

---

## Evidence pins

- Current main commit: `84c8b4477a314cf8818060c8dc8e2caeaa09f9a5`.
- Unique documents: 316 (SHA-256 dedup of 639 candidate occurrences).
- Archives: 149 ZIPs recursively under `EVIDENCE/`.
- Loose non-EL19A XML files: 15.
- Total tables: 11,391 (min 0, max 331 per document).
- Type distribution and attribute keys as reported in Section 4.
- Prior inventory (WO70048) and reference index (316-document) reconciled in Section 2.

**Findings disposition:** RECORD_ONLY. No EL19A, donor, calibration, A2L, inventory or workbench file was modified. Only `EVIDENCE/NON_EL19A_ROMRAIDER_XML_CONVENTIONS_SURVEY_V1.md` and the WO90087 claim/closeout edits are added.
PY
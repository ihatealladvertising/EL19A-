# XML Document Source Independence — 2026-12-02

**Generated:** 2026-12-02  
**Scope:** `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/nissan_xml_table_payload_crosswalk.tsv.gz` + `workbench/rr_roms_reference_index.json`  
**Purpose:** Document/source provenance audit for cross-ROM calibration matching; establishes which A2L/XML documents are genuinely independent vs inherited, copied, near-duplicate, or unresolved.  
**Findings disposition:** RECORD_ONLY — evidence-independence accounting, not a new target calibration interpretation.  
**Stop condition:** document/source provenance only; no calibration concept assignment, no A2L name/unit/scale transfer to target ROMs, no new broad XML scans.

---

## 1. Inputs pinned

| Input | Pin |
|---|---|
| Crosswalk (authoritative, gzip) | `nissan_xml_table_payload_crosswalk.tsv.gz` — git blob sha1 `4f8ce5dff14bc3a26ba54a455798bce1d193ff0f`; sha256 `071161397ee70478dbfa8f0e89b0153f54c2a9371abadab7fc88f897c346cdbf`; 25,512,965 bytes |
| Crosswalk (stale, uncompressed) | `nissan_xml_table_payload_crosswalk.tsv` — 7,926 rows (stale/truncated vs 431,940 in .gz; .gz is authoritative) |
| Reference index | `workbench/rr_roms_reference_index.json` — 316 XML document records (schema sh705x-ref-index-v1, parser 1.2.0, datamodel v1.0.0) |
| Source map S11 | `CONTROL/CROSS_ROM_CALIBRATION_SOURCE_MAP.tsv` — claims 319 XML docs, 431,940 crosswalk rows |

**Drift noted:** S11 claims 319 XML docs; the reference index holds 316 document records (3-doc delta, uninvestigated — within audit scope, not rebuilt). The uncompressed `.tsv` is stale (7,926 rows vs 431,940 in `.gz`); `.gz` is authoritative.

---

## 2. Crosswalk row counts (matches S11 exactly)

| Classification | Row count |
|---|---|
| EXACT_PAYLOAD_AND_GEOMETRY_MATCH | 239,924 |
| EXACT_PAYLOAD_GEOMETRY_OR_REPRESENTATION_CONFLICT | 161,115 |
| SAME_ADDRESS_ONLY_WEAK | 22,718 |
| NO_EXACT_SCAN_PAYLOAD_MATCH | 4,417 |
| UNSUPPORTED_OR_INCOMPLETE_XML_TABLE | 790 |
| UNLINKED_XML_IDENTITY | 2,976 |
| **Total** | **431,940** |

431,940 is a **crosswalk-row count, not a unique-placement count**. 155 distinct xml_docs carry all 431,940 rows; 161 of the 316 indexed docs have zero crosswalk rows (no extracted payloads — unsupported/incomplete or no tables).

---

## 3. Document-level independence classification

Model vocabulary (from `CONTROL/SH705X_CALIBRATION_INTELLIGENCE_MODEL.md`): `independent`, `near_duplicate`, `inherited_xml`, `copied_a2l`, `unknown`. A document may carry multiple tags; primary class assigned by precedence `copied_a2l > near_duplicate > inherited_xml > independent > unknown`.

| Primary class | Doc count | Meaning |
|---|---|---|
| near_duplicate | 164 | Same document name as another doc, different source SHA-256 (version variants; not byte-identical) |
| independent | 73 | `inherited_from == ['A2L']` only — self-contained A2L source, no donor chain |
| inherited_xml | 71 | `inherited_from` references a donor (NISSAN_BASE, NISSAN_01, or a named ROM donor) — table structure derived from another ROM |
| unknown | 4 | No `inherited_from` recorded; provenance not established |
| copied_a2l | 4 | Byte-identical source SHA-256 shared with another doc_id (exact copies) |

Tags observed on any document (a doc may carry several):

| Tag | Doc count |
|---|---|
| inherited_xml | 206 |
| near_duplicate | 165 |
| independent | 102 |
| unknown | 8 |
| copied_a2l | 4 |

### 3.1 Byte-identical document copies (copied_a2l)

| Source SHA-256 (prefix) | Document IDs |
|---|---|
| `b6d853f0a9a1…` | `xml:6J109_RomRaider-1.xml#b6d853f0a9a1`, `xml:6J109_RomRaider.xml#b6d853f0a9a1` |
| `eff5780d6071…` | `xml:CF49A-1.xml#eff5780d6071`, `xml:CF49A.xml#eff5780d6071` |

These are exact byte-level duplicates under different doc_ids — they count as **one source**, not two independent votes.

### 3.2 Same-name, different-hash near-duplicates

62 document-name groups contain 2–3 entries with distinct source SHA-256 values (e.g. `5y702.xml` appears in both `NissanDefs-master.zip` and `NissanDefs-master(1).zip` with different hashes; `CF49A.xml` spans `NissanDefinitions-master.zip` and `rr roms/CF49A.xml`). These are version variants / near-duplicates, not independent sources.

### 3.3 Inheritance lineage (inherited_from)

`inherited_from` raw values across 316 docs show explicit donor chains:

- `A2L` alone: 102 docs (self-contained A2L)
- `NISSAN_BASE`: 60 docs; `NISSAN_01`: 31 docs (donor ROM inheritance)
- Named-donor chains (e.g. `CD515;A2L`, `CF48D;A2L`, `CF42C;A2L`, `CF49A;A2L`, `ZB070;A2L`, `ZG59B;A2L`): ~45 docs
- Multi-donor chains (e.g. `CD008;CE406;A2L`, `CF42A;CF49A;A2L`, `5Y713;5Y724;A2L`): several docs
- Empty/unrecorded: 8 docs

Docs inheriting from a named donor other than `A2L` derive table structure from that donor ROM — they are **not independent evidence** for that donor's calibration.

---

## 4. Decoded-ROM linkage

- 56 unique `linked_decoded_rom_sha256` values across all docs.
- 98 docs carry a `linked_decoded_rom_sha256`; they cluster into ~37 decoded ROM identities, with multiple docs per ROM (e.g. ROM `d8f4f169…` linked by 6 docs, `80ad3c7b…` by 5, `4a05815b…` by 5).
- Same doc name can link to different decoded ROMs across its versions (e.g. `5y702.xml` → 2 distinct decoded ROMs; `CF49A.xml` → 2 distinct decoded ROMs), confirming shared FID/payload ≠ identical decoded identity.

---

## 5. MR18 cohort (EL19A / EL13A / 8W83B / EE310) — independence conclusion

**Result: NO independent A2L/XML evidence exists for the MR18 cohort in this crosswalk.**

| Query | Result |
|---|---|
| Docs matching `el19a` in any field | 0 |
| Docs matching `el13a` in any field | 0 |
| Docs matching `8w83b` in any field | 0 |
| Docs matching `ee310` in any field | 0 |
| Docs linked to EL19A decoded ROM `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` | 0 |
| Docs with `linked_decoded_rom_sha256` set | 98 (none is EL19A's `bfe037e8…`) |

The EL19A target ROM (`bfe037e8…`, verified from two Library copies of VERSA `f501.bin`, both SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`) is **not linked from any XML document**. No MR18 cohort doc exists in the crosswalk, and no inheritance chain points to EL19A's decoded ROM.

**Conclusion:** The MR18 donor cohort cannot be counted as independent A2L/XML evidence. It shares no inherited donor source either — there is simply no XML/A2L documentation for EL19A/EL13A/8W83B/EE310 in this index. Any cross-ROM match involving EL19A must rely on decoded-ROM structural evidence (scanner exports, reader traces, address register), not on XML document provenance. Exact FID identity and decoded-ROM identity remain distinct; no XML doc establishes either for EL19A.

---

## 6. Documents countable as independent in later recognition validation

Per the independence vocabulary, documents that may be counted as independent:

- **73 `independent` docs** (`inherited_from == ['A2L']` only, no donor chain) — strongest independent A2L sources.
- **4 `copied_a2l` doc-pairs collapse to 2 sources** — count once each, not per doc_id.
- **164 `near_duplicate` docs** — version variants of the same name; count the name once, or treat variants as non-independent replicates.
- **71 `inherited_xml` docs** — NOT independent; table structure derives from a donor ROM (NISSAN_BASE / NISSAN_01 / named donor).
- **4 `unknown` docs** — provenance unrecorded; do not count as independent.

**Operational rule:** shared FID or shared payload is not mistaken for independent source provenance. Byte-identical copies and same-name variants remain visible in raw counts (not collapsed) but are de-duplicated at the source level for independence voting.

---

## 7. Deliverables

| Output | Path | SHA-256 | Size |
|---|---|---|---|
| Report (this document) | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/XML_DOCUMENT_SOURCE_INDEPENDENCE_2026-12-02.md` | — | — |
| Document-lineage TSV | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/xml_document_source_independence_2026-12-02.tsv` | `98301a4e4875c471a43239bd5f7c83568994ac9c62b94d02e7b8e80e5db8ff38` | 112,478 bytes |
| Document-lineage JSON | `EVIDENCE/NISSAN_ROM_FAMILY_INDEX/xml_document_source_independence_2026-12-02.json` | `16851895bb1a3a2f7e29c6052778b274129cb63d8002d6c744771a5b19686bc2` | 419,521 bytes |

The TSV/JSON contain one row/record per indexed XML document (316 docs), including docs with zero crosswalk rows, with fields: doc_id, doc_name, independence_class, independence_tags, source_path, archive_member, source_sha256, rom_base, inherited_from, crosswalk_rows, per-classification row counts, payload_count, address_count, linked_decoded_roms, linked_fids, linked_rom_ids, ecuid, xmlid. All classifications traceable to exact document/source rows and hashes; duplicate/inherited rows remain visible and are not collapsed from raw counts.

---

## 8. WO70123 status

Marked **CLOSED — BOUNDED COMPLETE**. No canonical crosswalk, reference index, A2L/XML, target definition, or semantic label was modified. Outputs are read-back ready for publication.

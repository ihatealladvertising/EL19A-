# Shared EL19A RAM query producer crosswalk v1

**Purpose:** compact, additive index joining recurring reader-query RAM cells to their best currently published target-side producer or transfer evidence. This file is a recovery checkpoint for the axis/query producer investigation.

- Target ROM SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Annotated listing SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`
- Machine-readable register: \`EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.tsv\`
- Source manifest: \`EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.json\`
- The original \`map_reader_query_register_v1.tsv\` is unchanged. Historical producer-status strings in that earlier register are not silently rewritten by this crosswalk.

## Current producer status

| RAM cell | Producer / transfer result | Physical-domain disposition |
|---|---|---|
| \`FFFF85DA\` | Timer-rate-derived from \`FFFF8596\`; exact \`>>3\` store at \`0x3477A\` | OBD PID 0x0C same-cell mapping is recorded, but table-query RPM conversion is not established |
| \`FFFF85B2\` | 40-byte snapshot copy from \`FFFF85DA\` at \`0x20F08\` | Timer-derived mirror; raw for table use |
| \`FFFF849A\` | Ten-byte snapshot from \`FFFF84A4\` at \`0x20E36\`; source-byte writer at \`0x3798E\` | PID $43 Absolute-Load-associated derived byte; engineering units unresolved |
| \`FFFF8494\` | Shadow copy from A552-derived \`FFFF8496\` at \`0x20E34\` | Physical domain unresolved |
| \`FFFF84B8\` | ADC2 AN27 NTC curve/filter/rescale chain, then mirror copy | Temperature-derived; exact vehicle sensor identity remains unassigned |
| \`FFFF85A4\` | No producer in the reviewed direct/transport neighborhoods; apparent \`0x3605C\` writer is actually \`FFFF856C\` | Physical meaning unresolved; producer gap is scope-limited |
| \`FFFF85AC\` | Copied from \`FFFF85D4\`; \`FFFF85D4 = FFFF8596 >> 4\` | Timer-derived; physical units unresolved |
| \`FFFF345E\` | Direct UWORD writer at \`0x7002C\`; active pinned-ROM expression is \`max(U16[FFFF84E0], U16[FFFF98D8])\` | Physical domain unresolved |

## FFFF345E active-path correction

The pinned ROM byte \`ROM[0x8405] = 0x0C\`. The SH-2 \`TST #2,R0\` at \`0x6FFE4\` sets T when bit 1 is clear; therefore the \`BT\` at \`0x6FFE6\` is taken into \`0x70000\`. The active block reads:

- UWORD \`FFFF84E0\` at \`0x70014\`
- UWORD \`FFFF98D8\` at \`0x7001C\`

The compare/conditional-copy sequence selects the unsigned maximum and the store at \`0x7002C\` writes it to \`FFFF345E\`:

\`\`\`text
U16[FFFF345E] = max(U16[FFFF84E0], U16[FFFF98D8])
\`\`\`

The first value is copied to \`FFFF84E0\` from \`FFFF8540\` by the 96-byte transfer at \`0x20EF0\`. A direct zero initialization of \`FFFF8540\` is recorded at \`0xC2318\` (\`mov #0,r0\` followed by the UWORD store). The corrected xref has two direct reads of \`FFFF98D8\` and no corrected direct writer row; computed or bulk transport remains to be investigated. See \`EL19A_FFFF345E_QUERY_SOURCE_PROVENANCE_V3.md\`.

## Important distinctions

- \`FFFF85DA\` has an OBD PID 0x0C same-cell diagnostic association in WO65239. WO64841 separately establishes a timer-rate-derived table query and explicitly says no target-side RPM conversion factor is proven. Do not label every table using it as RPM-indexed.
- \`FFFF84B8\` is derived through the AN27 NTC processing chain. Its arithmetic supports a temperature-derived coordinate; the direct same-cell OBD PID 0x05 ECT identity is rejected because that PID maps different source cells. Do not equate it automatically with a particular vehicle sensor.
- \`FFFF85A4\` is not written by the often-cited \`0x3605C\` site. That word displacement reaches \`FFFF856C\`; the FFFF85A4 producer remains unknown only in the reviewed scope.
- \`FFFF345E\` now has a confirmed active-path value expression. The next producer target is \`FFFF98D8\`; the upstream input/transport path for that field remains open.

The TSV records each cell's width, consumers, query use, producer/copy lineage, context, conversion status, source anchors and exact next boundary. No XML naming, physical units, or calibration semantics are promoted by this crosswalk.

## Next recoverable work

1. Trace the producer/transport path for UWORD \`FFFF98D8\`, reusing the corrected WO65803 effective-address xref and the pinned V16 listing. There are two corrected direct reads (\`0x7001C\`, \`0x70354\`) and no corrected direct writer row; do not treat the old 0x915D4/0x91600 historical addresses as writes to FFFF98D8 because their corrected destination is FFFF9800.
2. Keep \`FFFF84E0\`/ \`FFFF8540\` as a separate copied/default path; investigate other update paths only when a concrete discriminator appears.
3. Retain all physical domains as unresolved until target-side producer arithmetic supports a conversion.

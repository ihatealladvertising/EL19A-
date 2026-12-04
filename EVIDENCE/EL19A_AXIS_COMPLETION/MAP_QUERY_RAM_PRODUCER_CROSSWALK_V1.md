# Shared EL19A RAM query producer crosswalk v1

**Purpose:** a compact, additive index joining eight recurring reader-query RAM cells to the best currently published target-side producer or transfer evidence. This is intended as a recovery checkpoint for the axis/query producer investigation.

- Target ROM SHA-256: \`bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a\`
- Annotated listing SHA-256: \`148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549\`
- Main data: \`EVIDENCE/EL19A_AXIS_COMPLETION/map_query_ram_producer_crosswalk_v1.tsv\`
- Input reader register: \`map_reader_query_register_v1.tsv\` (unchanged; its earlier producer status text may be superseded by later WOs)

## Current producer status

| RAM cell | Producer/transfer result | Physical-domain disposition |
|---|---|---|
| \`FFFF85DA\` | Timer-rate-derived from \`FFFF8596\`; exact \`>>3\` store at \`0x3477A\` | OBD PID 0x0C same-cell mapping is recorded, but table-query RPM conversion is not established |
| \`FFFF85B2\` | 40-byte snapshot copy from \`FFFF85DA\` at \`0x20F08\` | Timer-derived mirror; raw for table use |
| \`FFFF849A\` | Ten-byte snapshot from \`FFFF84A4\` at \`0x20E36\`; source byte writer at \`0x3798E\` | PID $43 Absolute-Load-associated derived byte; units unresolved |
| \`FFFF8494\` | Shadow copy from A552-derived \`FFFF8496\` at \`0x20E34\` | Physical domain unresolved |
| \`FFFF84B8\` | ADC2 AN27 NTC curve/filter/rescale chain, then mirror copy | Temperature-derived; exact sensor identity remains unassigned |
| \`FFFF85A4\` | No producer in the reviewed direct/transport neighborhoods; apparent \`0x3605C\` writer is actually \`FFFF856C\` | Physical meaning unresolved |
| \`FFFF85AC\` | Copied from \`FFFF85D4\`; \`FFFF85D4 = FFFF8596 >> 4\` | Timer-derived, physical units unresolved |
| \`FFFF345E\` | Direct UWORD writer at \`0x7002C\`; incoming value chain only partly traced | Physical domain unresolved |

## Important distinctions

- \`FFFF85DA\` has an OBD PID 0x0C same-cell diagnostic association in WO65239. WO64841 separately establishes that the table query is produced by a timer-rate quotient and says that no target-side RPM conversion factor is established for its lookup use. Preserve both facts; do not simply rename every table using it as RPM-indexed.
- \`FFFF84B8\` is derived through the AN27 NTC processing chain. Its target-side arithmetic supports a temperature-derived coordinate; the same-cell OBD PID 0x05 ECT identity is rejected because that PID's mapped source cells differ. Do not equate the signal automatically with a specific vehicle sensor.
- \`FFFF85A4\` is not written by the often-cited \`0x3605C\` site. That word displacement reaches \`FFFF856C\`; it is a different member. The producer remains unknown in the investigated neighborhoods, not globally disproven.
- \`FFFF345E\` now has a confirmed direct writer. The proposed path from \`FFFF84E0\` to that writer and the \`FFFF8540\` producer remain open.

The TSV includes each cell's width, consumers, query use, producer/copy lineage, context, conversion status, source anchors and exact next boundary. It deliberately does not change the original map-reader register, XML, or any calibration semantics.

## Next recoverable work

1. Continue \`FFFF345E\`: prove or reject R0 continuity from \`0x70014\` to \`0x7002C\`; separately resolve R0 at \`0xC2318\` if the relevant function slice becomes available.
2. Only after that, select the next unresolved variable by cross-map reuse and the shortest evidence path. \`FFFF85A4\` remains an explicit producer gap; \`FFFF84B8\` should be treated as temperature-derived rather than as an untraced variable.

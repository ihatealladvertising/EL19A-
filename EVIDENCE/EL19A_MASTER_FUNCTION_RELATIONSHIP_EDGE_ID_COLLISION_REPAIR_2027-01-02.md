# EL19A master relationship graph edge-ID collision repair — 2027-01-02

## Scope

This note records an identifier-only repair discovered during the 2027-01-02 master-graph integrity check. The existing relationship rows were semantically distinct but two pairs reused identifiers already assigned to earlier rows.

## Collisions and repairs

| Duplicate ID | Retained original row | Re-keyed row | New ID |
|---|---|---|---|
| `R1` | `FN_0003A0 → REG_R02` function-to-region membership | `FN_0B0060 → REG_R29` locally adjudicated callback-entry membership | `R1904` |
| `Z1` | `FN_02040C → ZONE_Z01` function-to-zone membership | `FN_0B0060 → ZONE_Z20` locally adjudicated callback-entry membership | `Z1773` |

Only the `edge_id` field changes on the two `FN_0B0060` rows. Source and destination nodes, relationship types, directions, source PCs, address spans, details, evidence sources, evidence hashes and evidence statuses remain byte-for-byte unchanged.

## Validation

- Relationship row count remains 10,696.
- The two duplicate IDs are eliminated; all 10,696 relationship IDs are unique.
- No node is added or removed by this identifier repair.
- This repair changes no function boundary, call target, ROM/RAM access row, callback membership, calibration or ROM content.

This correction makes relationship identifiers unique; it does not change the underlying two membership findings.

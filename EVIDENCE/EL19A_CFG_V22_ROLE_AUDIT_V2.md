# EL19A CFG Role and Actual-V22 Reconciliation Audit V2

**Date:** 2026-12-15  
**Inputs:** `EVIDENCE/EL19A_CFG_1074_CONTEXT_SWEEP_V2_ACTUAL_V22.tsv`, `EVIDENCE/EL19A_CFG_V22_ACTUAL_ADDRESS_RECONCILIATION_V1.tsv`  
**Generator:** `tools/v22_cfg_role_audit.py`

## Observation and role arithmetic

| Measure | Count |
|---|---:|
| Raw CFG observation rows | 589 |
| Unique table addresses | 291 |
| Unique axis1 addresses | 116 |
| Unique axis2 addresses | 31 |
| Unique axis1 ∪ axis2 addresses | 146 |
| Unique table ∪ axis1 ∪ axis2 addresses | 425 |
| Unique axis-only addresses (axis union minus table set) | 134 |
| Addresses observed in multiple roles | 13 |

The 13 multi-role addresses comprise 11 `axis1+table`, 1 `axis2+table`, and 1 `axis1+axis2`. The role union arithmetic is `291 + 146 - 12 = 425`, where 12 addresses occur in both the table set and axis union. The axis-only population is `146 - 12 = 134`.

The reconciliation's top-level/axis-only partition is disjoint: 291 + 134 = 425.

## Actual V22 membership arithmetic

The 425 unique CFG addresses classify as:
- `ROOT_MATCH`: 289
- `AXIS_MATCH`: 134
- `ROOT_ABSENT`: 1 (`0x0DAB6`)
- `HOLD`: 1 (`0x0D8D6`)

These disjoint classifications sum to 425. V22 root/axis membership itself has overlaps: 292 addresses match a V22 root, 148 match a V22 axis, and 17 match both. Therefore the represented union is `292 + 148 - 17 = 423`; the remaining 2 are the HOLD and ROOT_ABSENT rows.

This distinction matters: `ROOT_MATCH` / `AXIS_MATCH` is a disjoint reconciliation label, while the raw V22 root and axis membership flags can both be true for one address. Do not sum the raw root and axis populations without subtracting their intersection.

## Limits

This is an arithmetic and role-preservation audit of the existing CFG observation and reconciliation files. It does not independently prove table semantics, tunability, physical units, or helper memory extents. The 0x0D8D6 HOLD and 0x0DAB6 ROOT_ABSENT statuses remain unchanged.

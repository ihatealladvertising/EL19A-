# EL19A Z02 snapshot/state-preparation drill-down

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / bounded snapshot and mirror analysis  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z02 `0x021A9C–0x025D36`.

## 1. Result

Z02’s snapshot-related role is best understood as consumer-side state preparation around a periodic mirror architecture. The source bank and mirror copy are target-proven, but individual Z02 field ownership, freshness at each callsite, and physical signal meaning remain field-specific.

```text
source/runtime state
    → periodic snapshot copy
    → mirrored consumer bank
    → Z02 state preparation / predicate / lookup query
    → downstream zone consumer
```

The mirror relationship must not be described as a same-instant sensor sample unless the scheduling order for the specific field is proven.

## 2. Snapshot-bank mechanics

The established periodic copy uses `sub_20DCE` and copies the 96-byte source bank beginning at `FFFF8534` into the mirror bank beginning at `FFFF84D4`:

```text
FFFF8534..FFFF8593
    → FFFF84D4..FFFF8533
```

The copy preserves member offsets. Examples already established in the project include source-side members becoming mirrored query fields at corresponding offsets, such as the `+0x56` source/mirror relationship used by the injector-latency path.

The copy’s cadence and exact relative ordering against every Z02 operation remain object-specific. A Z02 read of the mirror bank is therefore a read of the latest completed snapshot available at that point, not automatically a live hardware value.

## 3. Z02 responsibilities

Within Z02, snapshot-related work should be divided into three roles:

### B1 — mirrored-field consumption

Z02 reads mirrored values as inputs to interrupt-side calculations, predicates, and helper calls. Each field requires its own record containing source offset, mirror offset, read PC, transform, and first consumer.

### B2 — state preparation

Z02 may copy, scale, compare, or stage mirror values into local/shared RAM. These writes are software-state preparation and should not be relabeled as sensor producers without a reverse trace to the source bank or hardware capture.

### B3 — freshness and gating

Predicates may determine whether a mirrored value is accepted, retained, or used for a branch. The correct interpretation is state lifecycle until the branch’s downstream role is proven.

## 4. Current high-confidence edges

| Edge | Established relationship | Status |
|---|---|---|
| S-01 | `FFFF8534` source bank → `FFFF84D4` mirror bank through periodic `sub_20DCE` copy | HIGH |
| S-02 | Mirror-bank fields retain source offsets | HIGH |
| S-03 | Z02 participates in interrupt-side/shared-state preparation after dispatch/snapshot infrastructure | MEDIUM_HIGH |
| S-04 | Z02’s `sub_2AA64` cluster is a separate ADC acquisition edge, not automatically a snapshot-bank read | HIGH |
| S-05 | Snapshot freshness and multiple-writer precedence are field-specific | HIGH |

## 5. Important non-conflations

- Source bank and mirror bank are not independent physical signals.
- A mirror read is not proof of a live ADC sample at the read PC.
- A Z02 predicate consuming a snapshot value is not automatically a DTC gate.
- A Z02 lookup query sourced from a mirror field is not automatically an engineering-unit axis.
- `sub_2AA64` acquisition calls must remain separate from `sub_20DCE` snapshot copies unless a direct producer/consumer join is proven.

## 6. Next extraction matrix

The next Z02-B extraction should enumerate every Z02 reference to the snapshot-bank ranges and record:

```text
read_or_write_pc
source_or_mirror_address
source_offset
mirror_offset
width
transform
writer_or_copy_event
freshness_order
first_consequential_consumer
endpoint_class
```

Rows with no proven source writer should remain `MIRROR_READ / SOURCE_PRODUCER_OPEN`. Rows with multiple writers should retain all writers and an explicit precedence/freshness gap.

## 7. Completion criteria

Z02-B will be considered deeply mapped when:

1. every snapshot-bank reference in Z02 is assigned to a field row;
2. source/mirror offset relationships are explicit;
3. snapshot ordering is recorded for each high-value field;
4. local state writes and first consumers are traced;
5. fields are classified as control input, monitor state, diagnostic state, or unresolved.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

# EL19A Z04-A ATU31 timer/event cartography

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / focused interrupt-island mapping  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone island:** Z04-A, anchored at `INT_ATU31_IMI3D @ 0x2A064`.

## 1. Result

Z04-A is well mapped at the immediate interrupt-mechanics level, but not yet at the event-meaning or downstream-dataflow level.

```text
ATU31 interrupt entry
    → ATUII_TSR3_W status/acknowledge handling
    → FFFF2F00 status updates
    → delta/state writes
    → extrema maintenance
    → return/interrupt completion
```

The island should remain a timer/event service overlay inside Z04. It should not yet be assigned to a physical sensor, actuator, capture channel, or engineering-unit quantity.

## 2. Immediate mechanics

The mapped interrupt begins at `0x2A064` and accesses `ATUII_TSR3_W`. Its observed writes are:

| Destination | Current role |
|---|---|
| `FFFF2F00` status bytes | interrupt/event state update |
| `FFFF3370+0x36` | delta/capture-like state candidate |
| `FFFF2150+0x216` | shared status/state candidate |
| `FFFFB2E0+0x5E` / `+0x60` | extrema or min/max-like state candidate |

The hardware status access and immediate RAM writes are target-backed. The semantic names in the table are deliberately software-role descriptions, not physical interpretations.

## 3. Event-path model

The strongest currently defensible model is:

```text
ATUII_TSR3_W
    → determine/acknowledge event condition
    → update Z04-local request/status state in FFFF2F00
    → record a delta or captured value at FFFF3370+0x36
    → update shared state at FFFF2150+0x216
    → update extrema at FFFFB2E0+0x5E/+0x60
```

This model does not establish whether the captured quantity is a timer period, edge interval, speed-derived value, diagnostic measurement, or another event coordinate.

## 4. Adjacent-handler boundary

The current evidence identifies `INT_ATU31_IMI3D` as a local interrupt island, but does not yet close the complete ATU31 family around it. Adjacent ATU31 vector entries and handlers should be compared before assigning a physical channel or subsystem owner.

The correct boundary rule is:

- include handlers that share the same ATU31 status/register family and demonstrably exchange state with this island;
- keep merely adjacent ROM routines separate until their vector ownership or dataflow is proven;
- do not infer a single physical event from the handler name or register number alone.

## 5. Downstream-reader status

The following later-reader questions remain open:

- readers of `FFFF3370+0x36`;
- readers of `FFFF2150+0x216`;
- readers of `FFFFB2E0+0x5E/+0x60`;
- consumers of the updated `FFFF2F00` status bytes;
- any path from these fields into control, monitoring, diagnostics, or event history.

Until those readers are closed, Z04-A is classified as **HIGH-confidence interrupt mechanics / LOW-confidence event semantics**.

## 6. Completion criteria

Z04-A can be promoted to “well mapped” when the following are available:

1. complete ATU31 adjacent-handler census;
2. status-bit branch table for `ATUII_TSR3_W`;
3. writer and later-reader records for all four destination groups;
4. first consequential consumer for the delta/extrema state;
5. evidence-based classification as control, monitor, diagnostic, or history path.

## 7. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

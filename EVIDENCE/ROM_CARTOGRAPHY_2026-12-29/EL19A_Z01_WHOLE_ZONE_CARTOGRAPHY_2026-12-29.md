# EL19A whole-zone cartography — Z01

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z01 `0x020404–0x021A9C`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z01 is the primary interrupt/task-dispatch implementation. Its working architecture is:

```text
Z01
├─ Z01-A  main periodic callback dispatcher
├─ Z01-B  callback-table iteration and reachability
├─ Z01-C  separate ATU31 task group
└─ Z01-D  dispatch exit/synchronization state
```

Z01 is scheduler infrastructure. Callback membership proves scheduled reachability, not subsystem ownership. The 122-entry callback loop and the separate 62-entry ATU31 task group must remain distinct.

## 2. Cluster A — main periodic callback dispatcher

The primary callback machinery invokes the 122-entry list rooted around `0x2187C`, with `sub_20DCE` as the established periodic/snapshot coordinator. The callback loop is a scheduling mechanism whose destinations span multiple functional zones.

The correct mapping unit is each callback entry and its destination function, not the destination zone alone. A callback reaching Z06, Z10, Z18, or another zone does not make that zone part of Z01.

## 3. Cluster B — callback-table iteration and reachability

The callback table provides a powerful cross-zone reachability graph. For each entry, the deep register should record:

- table index and pointer/entry address;
- destination function or address;
- pre/post state effects;
- whether the callback runs before or after the snapshot copy;
- any callback-local write that affects a later snapshot;
- downstream zone and pathway class.

The existing snapshot-order evidence establishes that the periodic routine’s callback sweep and the `FFFF8534 → FFFF84D4` mirror copy have a meaningful ordering relationship. That ordering must be retained in all callback pathway records.

## 4. Cluster C — separate ATU31 task group

Z01 also contains a distinct 62-entry ATU31 task group. It should not be merged with the main 122-entry callback list simply because both are scheduler-like structures. The task group’s entry domain, handler selection, and timer/event semantics require their own register.

## 5. Cluster D — exit and synchronization state

The dispatch implementation includes return, state, and synchronization mechanics around callback execution. These are scheduler lifecycle fields unless a later consumer proves a control, monitor, or diagnostic function.

## 6. Cross-zone relationships

Z01 provides scheduled reachability into at least the following architectural areas:

- Z02 interrupt-side state and snapshot preparation;
- Z03 timer/event scheduling;
- Z06 airflow/throttle conditioning;
- Z07 idle/knock/timer bridges;
- Z08 ignition;
- Z10/Z11 fuel correction and shaping;
- Z18 periodic callback/output state;
- other monitor and service routines.

These are reachability edges, not ownership claims. Each callback must be joined to its own dataflow before a subsystem label is assigned.

## 7. Zone-level conclusions

- Z01 is the scheduler/task-dispatch zone.
- The 122-entry periodic callback list is distinct from the 62-entry ATU31 task group.
- Snapshot ordering is a first-class Z01 property.
- Callback reachability should be represented as a graph across zones.
- Z01’s scheduler mechanics do not establish the physical semantics of callback destinations.

## 8. Highest-value Z01 drill-down

The next focused pass should map the callback/snapshot ordering feature:

1. enumerate the 122 callback entries and destination functions;
2. mark each destination zone and pathway class;
3. place the snapshot copy relative to callback execution;
4. identify callbacks that write source-bank values before or after the copy;
5. keep the 62-entry ATU31 task group in a separate table;
6. classify residual scheduler bytes and exit-state fields.

## 9. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

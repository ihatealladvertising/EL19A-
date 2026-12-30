# EL19A whole-zone cartography — Z03

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z03 `0x025D36–0x02A000`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z03 is a timer and event-scheduling zone with three working clusters:

```text
Z03
├─ Z03-A  timer capture/compare and event latching
├─ Z03-B  event scheduling and state coordination
└─ Z03-C  shared four-channel DCNT8A–D scheduler
```

Z03 is infrastructure, not a single physical sensor or actuator algorithm. Timer-register mechanics are the strongest evidence. Physical event identity, channel ownership, and count-to-time semantics remain field-specific.

## 2. Cluster A — timer capture/compare and event latching

Z03 contains timer capture/compare work that reads timer status/capture state, acknowledges event conditions, and latches values into RAM for later calculations. These values must be tracked as capture/event state until a downstream reader establishes whether they represent speed, position, pulse width, interval, or another quantity.

The correct mapping unit is the individual hardware register and its write/read chain, not the timer channel name alone.

## 3. Cluster B — event scheduling and state coordination

The zone coordinates scheduled events and maintains state needed by downstream service routines. Scheduling reachability does not prove that a scheduled callback belongs to the physical subsystem that consumes its result.

For each scheduler edge, the deep register should record:

- event source or timer flag;
- gate/acknowledge condition;
- scheduled destination or helper;
- RAM state updated;
- next reader or callback;
- whether the path is control, monitor, diagnostic, or unresolved.

## 4. Cluster C — shared four-channel scheduler

Z03 contains the shared four-channel `DCNT8A–D` scheduling infrastructure. This is distinct from the Z09/Z11 fuel path, where channelized fuel state is eventually handed into ATU-II timer service. A shared scheduler call or register family is not proof that every caller is an injector-control path.

The current architectural relation is:

```text
Z03 shared timer/scheduler infrastructure
    → reusable channel/event service
    → callers in fuel, airflow, idle, or other zones
```

The scheduler’s reusable nature is a key cartographic property. Caller-specific semantics must remain attached to the caller zone.

## 5. Cross-zone relationships

Z03 is expected to connect to:

- Z02 interrupt-side state and snapshot preparation;
- Z04 ATU31/SCI1 service infrastructure;
- Z06 airflow/throttle conditioning;
- Z07 idle/knock/timer bridges;
- Z09–Z11 fuel-duration and channel timer handoff;
- other callback or periodic service paths.

Each connection needs a direct callsite or hardware-state edge before it is promoted. Zone adjacency is not sufficient.

## 6. Current confidence

| Aspect | Status |
|---|---|
| Z03 boundary | High / preserved |
| Timer/event-scheduling headline | Medium-high |
| Shared DCNT8A–D scheduler classification | Medium-high |
| Individual capture/compare register contracts | Partial |
| Channel-to-physical-output mapping | Unresolved |
| Count-to-time conversion | Unresolved / caller-specific |
| Complete function census | Not yet closed |

## 7. Highest-value Z03 drill-down

The next focused pass should map the shared four-channel scheduler first:

1. enumerate DCNT8A–D register writes and reads;
2. identify each caller and input state;
3. separate timer configuration from event payload;
4. record the first downstream consumer per channel;
5. join only proven edges to Z09–Z11 fuel channelization;
6. preserve all non-fuel callers as separate pathways.

After that, trace timer capture/compare fields into their first consequential readers and classify them as control, measurement, monitor, or unresolved.

## 8. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

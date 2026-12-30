# EL19A whole-zone cartography — Z02

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone architectural overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z02 `0x021A9C–0x025D36`, end-exclusive  
**Boundary:** preserved.

## 1. Zone result

Z02 is the interrupt-side coordination and shared-state zone immediately following Z01 dispatch. Its working architecture is:

```text
Z02
├─ Z02-A  interrupt-side entry and callback/snapshot coordination
├─ Z02-B  snapshot and RAM-state preparation
├─ Z02-C  shared arithmetic / lookup helper callers
├─ Z02-D  status predicates and gating
└─ Z02-E  cross-zone acquisition and service edges
```

The zone is not a single sensor or control algorithm. It prepares and evaluates shared state consumed by downstream functional zones, while also hosting interrupt-side coordination and helper calls.

## 2. Cluster A — interrupt-side entry and coordination

Z02 receives interrupt-side execution from the Z01 scheduler/dispatch architecture. Its role is coordination: entering interrupt-side work, evaluating state gates, and invoking shared routines. The exact callback membership should remain distinct from zone ownership; a callback reaching a Z02 routine does not imply that every destination belongs to one subsystem.

## 3. Cluster B — snapshot and RAM-state preparation

Z02 participates in snapshot-related state handling and prepares RAM values used by later calculations. The project’s snapshot model distinguishes source banks from mirrored consumer banks, especially the `FFFF8534 → FFFF84D4` and related `sub_20DCE` copies. Z02-side readers must therefore be recorded with freshness/order, not treated as live sensor reads automatically.

The key cartographic rule for this cluster is:

```text
source writer or hardware capture
    → snapshot/mirror copy
    → Z02 state preparation
    → downstream query or predicate
```

Snapshot cadence and precedence among multiple writers remain object-specific.

## 4. Cluster C — shared arithmetic and lookup callers

Z02 contains callers into reusable arithmetic and lookup helpers. These calls should be mapped by the actual query registers and return destinations, not by donor names or nearby calibration objects. A lookup call in Z02 proves a state transformation only when its caller-side query, result handoff, and first consumer are recorded.

This cluster is infrastructural: the helper itself may be shared across Z02, Z04, Z06, Z08, Z10, or later zones. Z02’s ownership is the caller-side state preparation and branch logic.

## 5. Cluster D — status predicates and gates

Z02 contains status/predicate logic that determines whether downstream work is eligible or how state is classified. These predicates must remain separate from DTC writers and from normal control maps unless a downstream dataflow proves convergence.

For each predicate, the deep register should capture:

- input RAM fields and static ROM masks;
- bit tests and threshold comparisons;
- branch destinations;
- writes to status/state;
- later reader or endpoint;
- whether the result is control eligibility, monitor state, diagnostic state, or unresolved.

## 6. Cluster E — cross-zone edges

Z02 has two particularly important cross-zone relationships:

1. It calls the shared ADC acquisition helper `sub_2AA64` in the `0x252A4–0x253A6` cluster. This is an acquisition-infrastructure edge, not proof of a Z02-specific physical sensor.
2. It consumes or prepares snapshot/state values that feed downstream lookup and control paths. The source bank, mirror, and freshness must be kept explicit for every such edge.

## 7. Zone-level conclusions

- Z02 is an interrupt-side coordination and shared-state preparation zone.
- Snapshot freshness is a first-class cartographic property here.
- Lookup-helper calls should be classified by caller-side query and result sink.
- Status predicates should not be relabeled as DTC or sensor logic without a complete branch/consumer path.
- The Z02 `sub_2AA64` call cluster is a bridge into the shared ADC infrastructure mapped in Z04.

## 8. Highest-value Z02 drill-down

The next focused pass should map the snapshot/state-preparation cluster first:

1. enumerate Z02 writes and reads touching the `FFFF84D4/FFFF8534` mirror relationship;
2. attach each lookup call to its query RAM and return destination;
3. record predicate inputs, branch targets, and status writes;
4. trace the Z02 `sub_2AA64` callsites into immediate caller-side destinations;
5. classify residual Z02 functions and bytes explicitly.

## 9. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

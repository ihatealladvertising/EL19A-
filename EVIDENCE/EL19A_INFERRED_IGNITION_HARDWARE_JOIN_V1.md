# EL19A Inferred Ignition Hardware Join V1

## Purpose

This record extends the proven software timing path into the most constrained hardware interpretation available without waveform or ECU bench evidence. It is an inference record, not a physical validation record.

## Proven target path

`0x09B2E/0x09C2E/0x09DAE → FFFF1324 → FFFF1D13 → FFFF14BC/FFFF14BD → FFFF1CE2 → FFFF1088 → FFFF1992 → FFFF85CB → sub_27720 → ATU-II Timer11 scheduling`

The ordinary command relationship is:

`FFFF85CB = 112 - S8[FFFF1992]`

and PID 0x0E decodes the command as:

`BTDC = clamp(112 - U8[FFFF85CB], -64, +63)`

Therefore the software polarity is exact for the ordinary branch: increasing `FFFF1992` advances the decoded timing command by one degree per count, subject to limits and overrides.

## Inferred hardware join

| Join | Status | Basis | Residual uncertainty |
|---|---|---|---|
| `sub_27720` schedules a crank-synchronous ignition event | `INFERRED_HARDWARE_JOIN` | ATU-II Timer11 path, timing-command semantics, engine-control context | exact reference tooth and event edge |
| Timer11 compare event controls ignition timing rather than a diagnostic-only value | `INFERRED_HARDWARE_JOIN` | downstream scheduler placement and PID/timing command coherence | possible intermediate scheduler indirection |
| event is converted to absolute BTDC using a CKP tooth/time reference | `INFERRED_HARDWARE_JOIN` | `sub_25D36` tooth/time conversion and ATU-II scheduling evidence | exact tooth index, missing phase constant, and event polarity |
| Port-L timer route is the final electrical ignition route | `INFERRED_HARDWARE_JOIN` | startup `PLIOR=0x37EF`, output-direction configuration, Timer11 peripheral family | function-select state and external pin assignment |
| four-cylinder channel assignment follows ECU firing-order convention | `INFERRED_HARDWARE_JOIN` | multi-channel ignition architecture and engine firing-order constraint | exact Timer11 channel-to-cylinder permutation |

## Ranked phase hypotheses

1. **Primary:** Timer11 schedules a compare event relative to the next crank reference tooth, with the ATU-II conversion applying the signed timing command to obtain the firing event.
2. **Secondary:** the scheduler uses a fixed tooth offset and applies a compensation for reference-to-TDC phase; the fixed offset is present in code or peripheral initialization but has not yet been isolated.
3. **Residual alternative:** Timer11 controls an intermediate ignition scheduling event while a later dispatch or output stage applies the final coil edge. This remains possible because the final compare-register identity and output mux are unresolved.

## Calibration consequence

For the normal branch, a positive change to the final state `FFFF1992` is inferred to advance spark timing. The magnitude is exact in the PID-0E command coordinate but only `INFERRED_ENGINEERING_UNIT` in physical crank degrees until the scheduler reference and phase offset are resolved. Map edits must therefore be evaluated through all active limits and state gates; a direct cell-to-degree claim is not valid.

## What can be inferred next from ROM alone

- Identify all writes in and after `sub_27720` to the Timer11 compare/control family.
- Recover the fixed tooth/phase constants used by `sub_25D36` and the scheduler.
- Resolve Port-L function-select writes and indirect output dispatch.
- Compare channel ordering against the four-cylinder firing-order and coil-driver layout implied by the startup code.
- Build a bounded spark-angle equation with alternative phase hypotheses if one constant remains ambiguous.

## Disposition

The ignition chain is now **inferred end-to-end to a crank-synchronous Timer11/APC event**. Additional static evidence establishes the Timer11B selector/mirror path, one-hot PULS mask mapping, the validated nonzero transition ring `1 → 4 → 8 → 2 → 1`, Port-D APC alternate-function selection, and Timer5-to-Timer11 compare scheduling at `TCNT11 + 2`. This strengthens the output-channel join substantially.

The mask sequence maps to ECU output channels `PULS0 → PULS2 → PULS3 → PULS1 → PULS0`; it does **not** prove cylinder order, connector wiring, exact SOE/ROE edge attribution, or absolute plug firing phase. Those remain inference targets rather than physical-test blockers.

## Spark versus dwell separation

The repository's peripheral census distinguishes the normal timing path from a separate dwell/coil-control path. The normal path reaches `ATUII_TCNT11` at `FFFFF5C0`, while the related ignition scheduling path also touches `ATUII_TCNT1A` at `FFFFF440` and `PDIOR` at `FFFFF740`. A separate `sub_500EC…0x50210` path tests `ATUII_TCNT1A + 0x22.bit2`, supporting the interpretation that Timer1A/Port-D state participates in coil dwell or ignition-output control rather than being identical to the final spark-angle command.

This produces the following bounded model:

`Timer11/APC compare → spark-event scheduling`

`Timer1A + Port-D/driver state → dwell or coil-charge control`

The exact edge assignment remains unresolved: the available evidence does not prove whether Timer11 schedules the spark edge and Timer1A schedules dwell start, or whether one path schedules an intermediate coil-control event. The two paths must not be collapsed into one “spark advance timer.”

## PULS-to-cylinder inference

The one-hot mask sequence and four-channel architecture constrain the output order but do not uniquely determine cylinder wiring. The correct inference record is a permutation set, not a single assignment:

- ECU channel order: `PULS0, PULS1, PULS2, PULS3`.
- Validated scheduler transition ring: `PULS0 → PULS2 → PULS3 → PULS1 → PULS0`.
- Candidate cylinder assignment: any permutation consistent with the engine firing order and the event chronology.
- Current preferred hypothesis: the mask ring is a scheduler/channel sequence, while cylinder identity is applied by the coil-driver harness or a separate channel permutation not exposed by the reviewed ROM path.

No cylinder label should be attached to a PULS channel until that permutation is recovered from an explicit ROM mapping, cross-ROM invariant, or hardware-layout constraint.

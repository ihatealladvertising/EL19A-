# EL19A Z04 deep cartography

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / deep zone refinement  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z04 `0x02A000–0x031DAA`, end-exclusive  
**Boundary:** preserved.

## 1. Zone architecture

Z04 is a mixed service and acquisition envelope with five architectural clusters:

```text
Z04
├─ A  ATU31 timer/event capture and status island
├─ B  ADC acquisition primitive and selector dispatch
├─ C  SCI1 interrupt transport state machine
├─ D  request/service dispatch and payload assembly
└─ E  diagnostic/status handoff into Z05
```

The zone is functionally coherent as infrastructure, but not as one device-control algorithm. ADC acquisition is reusable outside Z04; SCI1 transport and request dispatch share service-state resources but have distinct entry paths; the timer island is a local interrupt fragment.

## 2. Cluster A — ATU31 timer/event island

`INT_ATU31_IMI3D` begins at `0x2A064`. The bounded mechanics are:

```text
ATUII_TSR3_W status
    → acknowledge/clear handling
    → FFFF2F00 status bytes
    → FFFF3370+0x36 and FFFF2150+0x216 state
    → FFFFB2E0+0x5E/+0x60 extrema maintenance
```

This establishes an event/timer service island. The later reader of the delta/extrema fields, the physical event source, and the engineering units remain unresolved. No timer channel or actuator identity is assigned.

## 3. Cluster B — ADC acquisition primitive

`sub_2AA64` is a reusable hardware acquisition helper. Its bounded behavior is:

1. consume a byte-sized selector in `r4`;
2. derive a selector-dependent ADC register path;
3. manipulate ADC control/status;
4. start conversion;
5. poll a completion/status bit;
6. clear the relevant control/status state;
7. return a zero-extended UWORD sample in `r0`.

The explicit `ADCR2_B` path, including the `0x80` poll bit, proves the acquisition role. It does not generalize that hardware path to every selector branch.

Known cross-zone callsites:

| Caller zone | Callsite cluster |
|---|---|
| Z02 | `0x252A4–0x253A6` |
| Z06 | `0x39D2C`, `0x39D3E`, `0x39DC6`, `0x39E0C` |
| Z10 | `0x525A2`, `0x525B4` |
| Z11 | `0x536BC`, `0x536D8` |

The correct cartographic owner is therefore “shared ADC acquisition infrastructure located in Z04,” not “Z04 sensor processing.” Physical channel, sensor, unit, and post-acquisition scaling are caller-specific and remain separate work.

## 4. Cluster C — SCI1 transport state machine

The alternate vector table identifies:

- RXI1 / shared ERI1 at `0x2B82C`;
- TXI1 at `0x2BB78`;
- TEI1 at `0x2BBCC`.

The RX/error entry calls `sub_2B88A` and consults `FFFF8220`, `FFFF8212`, and `FFFF82E0`. The TX entry services transmit queue/state. The TEI entry handles transmit completion and may call `sub_2C1E8`.

The transport state machine is target-proven at the interrupt/register/state level. The external peer, framing protocol, payload schema, and relationship to any named ECU network remain unproven.

## 5. Cluster D — request/service dispatch

### D1 — first-field dispatcher

`sub_2C220` reads `U8[FFFF8003]`. Its `0x34` branch routes directly to `sub_2C574`. The destination routine assembles/copies request material using `sub_2BD74`, `sub_2BDA6`, and `sub_2BDEA`, then selects completion/error handling.

### D2 — secondary-field dispatcher

`sub_2C2C0` sets `GBR=FFFF8440` and reads `U8[FFFF8003+3]`. Its `0x34` handling checks the additional request byte at `FFFF8004`; when the relevant `0x83` condition is met, it routes to `sub_30B2C`.

The two paths must remain separate. A shared numeric `0x34` branch value does not prove shared protocol semantics, because the selector fields, gates, and destinations differ.

## 6. Cluster E — diagnostic/status handoff

`sub_31B88` initializes request/status bytes in the `FFFF2F00` buffer and selects a handler using `U8[FFFF8469]`. Selector 1 calls `sub_31DAA` at `0x31BCA`. `sub_31DAA` begins exactly at the Z05 boundary `0x031DAA`.

This is a concrete Z04 → Z05 edge:

```text
FFFF8469 selector
    → sub_31B88 handler selection
    → selector 1: sub_31DAA
    → Z05 diagnostic/status-reader area
```

The selector’s full domain and the higher-level meaning of each handler remain open. No DTC slot is assigned from this edge alone.

## 7. Internal ownership and cross-zone edges

| Resource or service | Z04 role | External relationship |
|---|---|---|
| ADC helper `sub_2AA64` | reusable acquisition primitive | called by Z02, Z06, Z10, Z11 |
| SCI1 state | interrupt transport | request/response service state; peer unknown |
| `FFFF8003` request bytes | dispatch selectors | consumed by two distinct dispatcher layers |
| `FFFF2F00` buffer | request/status staging | initialized in Z04 and handed toward Z05 logic |
| `FFFF8469` | handler selector | selects `sub_31DAA` for one bounded case |
| ATU31 status | timer/event service | later consumer and physical source unresolved |

## 8. Residual accounting

The five clusters account for the known architectural population of Z04, but not every byte or every subroutine has a closed semantic contract. The residual category includes:

- unclassified helper routines between the named interrupt, transport, and dispatch anchors;
- selector branches whose destinations are known but whose request meaning is not;
- ADC selector branches without a proven hardware-register identity;
- timer-state consumers after the initial interrupt writes;
- padding, literal pools, and data islands not independently assigned in this pass.

These are retained as explicit residuals rather than interpolated into neighboring clusters.

## 9. Deep-pass conclusion

Z04 is now understood at the architectural level as an infrastructure zone with distinct acquisition, transport, dispatch, timer, and diagnostic-handoff roles. It is not appropriate to label the whole zone “ADC,” “SCI1,” or “diagnostics” alone.

The highest-value remaining Z04 work is selector and state closure, not another broad scan:

1. build the complete `sub_2AA64` selector-to-ADC-register matrix;
2. follow SCI1 RX payload state to its first semantic consumer;
3. close both dispatch paths to response/error sinks;
4. enumerate the `FFFF8469` handler domain;
5. follow ATU31 delta/extrema readers.

## 10. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

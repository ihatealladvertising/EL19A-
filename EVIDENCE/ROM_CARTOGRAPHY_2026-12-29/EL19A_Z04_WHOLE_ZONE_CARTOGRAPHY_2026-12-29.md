# EL19A whole-zone cartography — Z04

**Date:** 2026-12-29  
**Disposition:** RECORD_ONLY / whole-zone functional overlay  
**Target:** `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Zone:** Z04, `0x02A000–0x031DAA` (end-exclusive), 32,170 bytes  
**Boundary:** preserved.

## 1. Zone result

Z04 is a mixed service envelope rather than a single homogeneous subsystem. Its internal architecture is best represented by five clusters:

```text
Z04
├─ Z04-A  ATU31 timer/event island
├─ Z04-B  shared ADC acquisition helper
├─ Z04-C  SCI1 RX/TX/TEI transport
├─ Z04-D  request/service dispatch
└─ Z04-E  diagnostic/status handoff into Z05
```

The existing headline—ADC acquisition support plus serial/diagnostic request-side services—is supported. The timer island and shared ADC helper must remain distinct from the SCI1 and diagnostic paths.

## 2. Cluster map

### Z04-A — ATU31 timer/event island

`INT_ATU31_IMI3D` begins at `0x2A064`. It acknowledges `ATUII_TSR3_W`, updates status/flag bytes in `FFFF2F00`, records delta-like state at `FFFF3370+0x36` and `FFFF2150+0x216`, and maintains extrema at `FFFFB2E0+0x5E/+0x60`.

This establishes timer-status/event handling inside Z04. It does not identify a physical timer channel, event source, or unit.

### Z04-B — shared ADC acquisition infrastructure

`sub_2AA64` consumes a byte selector, derives an ADC hardware-register path, starts conversion, polls completion/status, clears control/status bits, and returns a zero-extended UWORD sample. The explicit `ADCR2_B` path is target evidence for the acquisition role, but must not be generalized to every selector branch.

Known callsites cross multiple zones:

```text
Z02: 0x252A4–0x253A6
Z06: 0x39D2C, 0x39D3E, 0x39DC6, 0x39E0C
Z10: 0x525A2, 0x525B4
Z11: 0x536BC, 0x536D8
```

Z04 owns the reusable acquisition primitive, not the physical identity of every sampled signal.

### Z04-C — SCI1 transport

The alternate vector table points to `INT_SCI1_RXI1` / shared ERI1 at `0x2B82C`, `INT_SCI1_TXI1` at `0x2BB78`, and `INT_SCI1_TEI1` at `0x2BBCC`.

The RX/error path calls `sub_2B88A` and consults shared state at `FFFF8220`, `FFFF8212`, and `FFFF82E0`. TX services transmit queue/state, while TEI handles completion and may call `sub_2C1E8`.

SCI1 transport mechanics are high-confidence. External peer, protocol, and payload meanings remain open.

### Z04-D — request/service dispatch

Two dispatch levels must remain separate:

1. `sub_2C220` reads `U8[FFFF8003]`; its `0x34` branch routes directly to `sub_2C574`, which assembles/copies a request payload through `sub_2BD74`, `sub_2BDA6`, and `sub_2BDEA`.
2. `sub_2C2C0` sets `GBR=FFFF8440` and reads `U8[FFFF8003+3]`; its gated `0x34` / `0x83` handling routes to `sub_30B2C`.

The shared numeric service byte does not prove shared semantics. These are distinct dispatch fields and destinations.

### Z04-E — cross-zone diagnostic/status handoff

`sub_31B88` initializes request/status bytes in the `FFFF2F00` buffer and selects a handler using `U8[FFFF8469]`. Selector 1 calls `sub_31DAA` at `0x31BCA`; `sub_31DAA` is the first routine at the Z05 boundary `0x031DAA`.

This proves a request-side Z04 → diagnostic Z05 handoff. It does not identify a specific DTC slot or final diagnostic response semantics.

## 3. Zone-level conclusions

- Z04 is structurally mixed but internally coherent as a service envelope.
- `sub_2AA64` is reusable acquisition infrastructure with cross-zone callers.
- SCI1 interrupt transport is independent from the request dispatchers.
- The two `0x34` branches are not one protocol path until their fields and destinations converge by evidence.
- The Z04/Z05 boundary is supported by a concrete selector-1 call.
- The timer island should remain an overlay, not a reason to redraw Z04.

## 4. Next Z04 discriminators

1. Build a selector-to-ADC-register matrix for every `sub_2AA64` callsite.
2. Trace SCI1 RX payload state from `sub_2B88A` into the first request consumer.
3. Follow both dispatch paths to their first common or distinct response sink.
4. Close the `FFFF8469` selector domain at `sub_31B88` without assigning DTC semantics from selector values alone.
5. Identify later readers of the ATU31 delta/extrema fields and classify the event path.

## 5. Non-changes

No ROM bytes, listing, calibration XML/XDF, axes/scalings, zone boundaries, or work-order lifecycle was changed.

# EL19A Z04 three-minute reconnaissance survey — V20

Date: 2026-12-27  
Disposition: RECORD_ONLY / exploratory overview of one randomly selected functional zone. This is not a complete function census, semantic relabeling pass, or zone-boundary revision.

**Target:** Nissan VERSA `f501.bin`, 1 MiB, FID `8CMCKRN5`, SH7058 / SH705822N.  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Selected zone and overall read

Randomly selected zone: **Z04, ROM `0x02A000–0x031DAA`** (end-exclusive), 32,170 bytes; existing V2 zone register assigns it 29,362 code bytes, 2,808 data bytes, and 102 subroutine labels.

The current zone description—ADC acquisition support plus serial/diagnostic request-side services—is directionally correct. The quick pass confirms reusable ADC acquisition and a distinct SCI1 request/transport cluster. It also exposes a small ATU31 timer interrupt fragment near the zone start, making Z04 visibly mixed. This is a local observation only; no zone boundaries are changed.

## 2. Strongest observations

### A. Shared ADC acquisition helper: `sub_2AA64`

Entry is at `0x2AA64`. The function consumes a byte-sized selector in `r4`, derives a hardware-register path from that selector, manipulates ADC control/status registers, starts a conversion, polls a status bit, clears control/status bits, and returns a zero-extended UWORD sample in `r0`.

One explicit path loads the register symbol `ADCR2_B` (literal address `0xF859`) and polls bit `0x80` in the associated status/control byte. This supports identifying the routine as an ADC acquisition helper. The selector has multiple branches, so the ADCR2_B path must not be generalized to every call.

Direct callsites are spread across other zones:
- Z02: `0x252A4–0x253A6` cluster;
- Z06: `0x39D2C`, `0x39D3E`, `0x39DC6`, `0x39E0C`;
- Z10: `0x525A2`, `0x525B4`;
- Z11: `0x536BC`, `0x536D8`.

The callers further scale or stage the returned samples into their own state. This is shared low-level acquisition infrastructure rather than a sensor-specific Z04 routine.

**Confidence:** HIGH for the hardware acquisition/conversion role; OPEN for physical channel-to-sensor identities, engineering units and exact signal names.

### B. SCI1 interrupt transport cluster

The alternate vector table points to:
- `INT_SCI1_RXI1` / shared ERI1 entry at `0x2B82C`;
- `INT_SCI1_TXI1` at `0x2BB78`;
- `INT_SCI1_TEI1` at `0x2BBCC`.

The RX/error path calls `sub_2B88A`, consults shared state at `FFFF8220`, `FFFF8212` and `FFFF82E0`, and conditionally invokes further handlers before returning with `rte`. The TX path services the SCI1 transmit state/queue, while TEI handles transmit completion and may call `sub_2C1E8`.

This supports a distinct SCI1 serial transport/service path in Z04. It does not establish an external protocol, peer ECU or payload semantics.

**Confidence:** HIGH for SCI1 interrupt role; OPEN for the external protocol and peer identity.

### C. Two dispatch layers: do not conflate the two `0x34` branches

The listing contains two separate dispatchers with different selector bytes and different destinations:

1. `sub_2C220` reads the first service byte at `U8[FFFF8003]`. Its `0x34` branch at `0x2C242–0x2C246` branches directly to `sub_2C574`. That routine copies/assembles a request payload using `sub_2BD74`, `sub_2BDA6` and `sub_2BDEA`, then selects a completion/error path. This is the dispatcher path associated with the previously documented command-`0x34` destination-controlled copy candidate.

2. `sub_2C2C0` sets `GBR=FFFF8440` and reads a different byte, `U8[FFFF8003+3]`. Its own `0x34` handling checks the request's additional byte at `FFFF8004`; when the relevant `0x83` condition is met, it routes to `sub_30B2C` at `0x2C546–0x2C548`. It is not the direct call path to `sub_2C574`.

These are distinct dispatch levels/fields. Their numerical service-code overlap is not grounds for merging their semantics.

**Confidence:** HIGH for the byte offsets, branch conditions and direct call destinations; OPEN for the public protocol meaning of either request.

### D. Z04-to-Z05 diagnostic/status handoff

`sub_31B88` begins at `0x31B88`, still within Z04. It initializes request/status bytes in the `FFFF2F00` buffer, then selects a handler using `U8[FFFF8469]`. Selector 1 calls `sub_31DAA` at `0x31BCA`; `sub_31DAA` is exactly the first routine at Z05's start address `0x031DAA`.

Other selector values branch to distinct handlers in the same general diagnostic area. This is a concrete cross-zone caller/callee edge and supports the existing Z04/Z05 functional split: request-side dispatch followed by status/DTC-reading work.

It does not, by itself, establish a particular DTC code or final diagnostic state transition.

**Confidence:** HIGH for the selector-1 call and zone-boundary cross-reference; OPEN for the selector's higher-level diagnostic meaning.

### E. Small ATU31 timer fragment

`INT_ATU31_IMI3D` begins at `0x2A064`, just inside Z04. It reads and acknowledges `ATUII_TSR3_W`, updates status/flag bytes in `FFFF2F00`, records a delta at `FFFF3370+0x36` and `FFFF2150+0x216`, and maintains extrema at `FFFFB2E0+0x5E/+0x60`.

This is a timer/event-service island within the ADC/serial/request envelope. It should be retained as a mixed-zone caveat, not used to redraw the existing zone boundary or assign a physical timer channel/output.

**Confidence:** HIGH for the timer-status register access and RAM stores; OPEN for the captured physical event and unit.

## 3. Scan disposition

- Z04's current headline is supported, but it is not a homogeneous subsystem: ADC acquisition, SCI1 transport, request dispatch, diagnostic handoff and a small timer service coexist in the envelope.
- The most reusable dependency discovered is `sub_2AA64`, called from Z02, Z06, Z10 and Z11. Its physical sensor/channel mapping remains unassigned.
- The two `0x34` dispatch routes are distinct: `sub_2C220 → sub_2C574` versus the gated `sub_2C2C0 → sub_30B2C` route.
- No new calibration-table identity, physical sensor name, actuator output, DTC-slot update semantics or zone-boundary change is claimed.

**Disposition:** RECORD_ONLY. No ROM, LST, calibration values, XML/XDF, A2L, axes/scalings, tooling, zone boundaries or work-order lifecycle changed.

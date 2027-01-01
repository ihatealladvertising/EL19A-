# EL19A VVT targeted trace — ICI0B/ICI0C/ICI0D polling and pin-mux audit

**Status:** evidence-only; no ROM/XML/XDF/calibration changes. WO90375 remains open.  
**Target:** VERSA f501, FID 8CMCKRN5, SH7058.  
**Disassembly basis:** pinned annotated LST `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Executive finding

The target configures the Port A ATU-II capture mux for **PA0/TI0A only**. The configuration values are:

- `PAIOR = 0x7E7E`: PA0 direction bit is clear (input); PA1, PA2, and PA3 direction bits are set (outputs).
- `PACRL = 0x4401`: PA0MD (bit 0) is set to select TI0A capture; PA1MD (bit 2), PA2MD (bit 4), and PA3MD (bit 6) are clear, selecting GPIO rather than TI0B/TI0C/TI0D.
- `TIER0 = 0x0001`: only ICE0A (bit 0) is enabled; ICE0B, ICE0C, and ICE0D bits are clear.

The direct ATU-II channel-0 register-base access inventory also contains ICR0A reads, but no identified ICR0B or ICR0C reads and no direct use of the ICR0D capture register. Taken together, the target has no configured Port A TI0B/TI0C/TI0D capture input and no corresponding enabled ICI0B/ICI0C/ICI0D interrupt.

This is strong negative evidence against a distinct PHASE capture using ATU-II channel 0 B/C/D on the Port A pin group in this image. It does **not** exclude another timer/peripheral, a different physical pin, polling through a computed/indirect address not resolved by the symbol xrefs, or board-level circuitry not represented in the firmware listing.

## 1. Port A register setup

The SH7058 hardware manual identifies Port A pins PA0–PA3 as the ATU-II TI0A, TI0B, TI0C, and TI0D input-capture pin alternatives. The PACRL fields PA0MD/PA1MD/PA2MD/PA3MD select those capture functions when set; clear selects general I/O. PAIOR direction bits clear to input and set to output.

References:
- Renesas SH7058 hardware manual, Table 1.3 (Port A pin-function alternatives): https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual
- Same manual, PAIOR register description (Port A direction bits): https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual
- Same manual, PACRL register description (PA3MD through PA0MD): https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual

### 1.1 Early GPIO initialization — `sub_258C`

At `0x258C–0x25A0`, `sub_258C` performs:
- write `0x7E7E` to PAIOR at `0x2598`;
- write zero to PACRH at `0x259C`;
- write zero to PACRL at `0x25A0`.

This is a GPIO baseline. It already leaves PA0 as input and PA1–PA3 as outputs, with no TI0A/B/C/D mux selections. `sub_258C` is called by `sub_2AA4` at `0x2AB8`; `sub_2AA4` is called from the reset/initialization path at `0x26BE`.

### 1.2 Active Port A ATU-II setup — `sub_258A4`

At `0x258A4–0x258C2`, `sub_258A4` performs:
- write `0x7E7E` to PAIOR at `0x258B4`;
- write `0x5000` to PACRH at `0x258B6`;
- write `0x4401` to PACRL at `0x258C2`.

Decode of `PACRL=0x4401`:
- PA0MD / bit 0 = 1 → PA0/TI0A capture function selected.
- PA1MD / bit 2 = 0 → PA1 remains GPIO, not TI0B.
- PA2MD / bit 4 = 0 → PA2 remains GPIO, not TI0C.
- PA3MD / bit 6 = 0 → PA3 remains GPIO, not TI0D.

Decode of `PAIOR=0x7E7E` low nibble:
- PA0 direction bit 0 = 0 → input, consistent with TI0A capture.
- PA1 direction bit 1 = 1 → output.
- PA2 direction bit 2 = 1 → output.
- PA3 direction bit 3 = 1 → output.

The higher PACRL bits set in `0x4401` are not the PA1–PA3 TI0B/C/D fields; they select other Port A alternate functions. The PA1–PA3 capture mode bits remain clear.

Callers identified for `sub_258A4` are `0x2470E` (from `sub_246EC`), `0x24F4C`, and `0x31126`. The initialization path at `0x246EC` calls `sub_243AE` and then `sub_258A4` at `0x2470E`. This is not merely an unused default initializer: the TI0A mux selection is reapplied by active timer/port setup.

### 1.3 Later direction-register references

The only other direct PAIOR symbol references are `0x3B766` and `0x3B8B4`. Those functions read/modify/write PAIOR+6, which is PADR (Port A data), not PAIOR itself. They clear output-data bit 5 and do not change PA1–PA3 direction bits or PACRL mode fields. No additional PACRH/PACRL setup writer was identified in the LST.

## 2. ATU-II capture/interrupt setup

The channel-0 register base is `FFFFF420`. The relevant offsets are:

| Offset | Address | Register |
|---:|---:|---|
| `+0x00` | `FFFFF420` | ICR0D |
| `+0x02` | `FFFFF422` | ICR0D low word |
| `+0x0C` | `FFFFF42C` | TSR0 |
| `+0x0E` | `FFFFF42E` | TIER0 |
| `+0x10` | `FFFFF430` | TCNT0 high word |
| `+0x12` | `FFFFF432` | TCNT0 low word |
| `+0x14` | `FFFFF434` | ICR0A high word |
| `+0x16` | `FFFFF436` | ICR0A low word |
| `+0x18` | `FFFFF438` | ICR0B high word |
| `+0x1A` | `FFFFF43A` | ICR0B low word |
| `+0x1C` | `FFFFF43C` | ICR0C high word |
| `+0x1E` | `FFFFF43E` | ICR0C low word |

### 2.1 TIER0 programmed for A only

`sub_243AE` begins at `0x243AE`. It initializes TCNT0 and the interval/reload/output-control registers, clears TSR0, and writes the immediate value 1 to TIER0 at `0x243D4–0x243D6`.

The Renesas ATU0 TIER0 definition assigns ICE0A to bit 0, ICE0B to bit 1, ICE0C to bit 2, and ICE0D to bit 3. Thus the value `0x0001` enables ICI0A only. The adjacent enable bits remain clear. Reference: Renesas Vehicle Operating System SH-2 operating-system manual, ATU0 interrupt-control register definition: https://www.renesas.com/en/document/mat/vehicle-operating-system-sh-2-operating-system-manual

### 2.2 Direct register access inventory / polling check

The LST has 28 code references to the `ATUII_ICR0DH_W` base symbol, plus the data declaration. The identified code references are:

`0x02046, 0x052F8, 0x209DA, 0x209F2, 0x20DF8, 0x243B2, 0x24B50, 0x24DD0, 0x2501C, 0x25D84, 0x268AE, 0x27F42, 0x27FB4, 0x281D4, 0x28310, 0x2A134, 0x2C76A, 0x2FD06, 0x31374, 0x3980A, 0x7BFEE, 0x9A942, 0xACF4A, 0xAD446, 0xC2634, 0xC29DA, 0xC2A4E, 0xC2AC8`.

Within those base references, accesses resolve to:
- TCNT0 at base+`0x10` for elapsed-time/counting paths;
- TSR0 at base+`0x0C` for status handling/clearing;
- TIER0 at base+`0x0E` for the single initialization write of `0x0001`;
- ICR0A at base+`0x14` at `0x25D9C` and `0x268B2`.

No identified direct code reference dereferences ICR0B at base+`0x18`, ICR0C at base+`0x1C`, or ICR0D at base+`0x00`. The direct-symbol scans of the ICR0B/ICR0C labels found only their memory-map declarations, not code uses. No separate polling read of ICR0B or ICR0C was identified.

This inventory is a static symbol/reference audit, not a formal proof against every possible computed pointer or bytewise alias. It is reinforced by the port-mux and TIER0 configuration, which do not select or enable the B/C/D channel paths.

## 3. Interrupt-vector comparison

The vector entries are consistent with the setup:
- `ATU02_ICI0A` at `0x20154` → active handler `0x25D5A`.
- `ATU02_ICI0B` at `0x2015C` → reset trampoline `0x21A9C`.
- `ATU03_ICI0C` at `0x20164` → reset trampoline `0x21A9C`.
- `ATU03_ICI0D` at `0x2016C` → reset trampoline `0x21A9C`.

The vectors are corroborating evidence only; the stronger evidence is that the runtime configuration routes only PA0/TI0A, leaves PA1–PA3 as outputs with capture muxes off, and programs TIER0 with ICE0A alone.

## 4. Conclusion and limits for the PHASE search

For this ROM build, ATU-II channel 0 B/C/D is not configured as a parallel Port A capture path: mux, direction, interrupt-enable, direct-register-reference, and vector evidence all converge on ICI0A only. A distinct cam PHASE input is therefore **not supported** by a TI0B/TI0C/TI0D interpretation of the target firmware.

This still does not prove that the physical PHASE signal is absent from the ECM or unused by all firmware. Remaining possibilities outside this channel-0 Port A audit include another peripheral/timer, a different MCU pin, polling via an indirect address that escapes the direct symbol references, or hardware/board routing that is not represented in this listing. The ECU board-to-harness mapping for the factory PHASE terminal remains untraced.

No ROM, XML, XDF, or calibration data was changed. `CONTROL/WO90375.md` was not edited; WO90375 remains open.

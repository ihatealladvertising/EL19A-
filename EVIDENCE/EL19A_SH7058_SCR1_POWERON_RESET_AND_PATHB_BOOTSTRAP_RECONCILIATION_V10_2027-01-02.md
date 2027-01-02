# SH7058 SCR1 reset semantics and Path-B bootstrap reconciliation — V10 (2027-01-02)

## Executive result

This V10 addendum resolves an important part of the V9 uncertainty using the **Renesas SH-2E SH7058 F-ZTAT Hardware Manual, Rev.3.00 (September 2004)**, the same SH7058 family/revision cited by the f501 target.

Section 15.2.6 (printed page 472) states that SCR is initialized to `H'00` by power-on reset and in hardware standby, but is **not initialized by manual reset or in software standby**. The register layout identifies bit 6 as RIE (Receive Interrupt Enable), and explicitly says RIE=0 disables both RXI and ERI requests; RIE=1 enables them. The address map places SCR1 at `FFFFF00A`.

**Consequence:** on a clean power-on reset, SCR1.RIE begins at zero. The direct-code audit found only one ordinary SCR1 RIE setter, `sub_2C164@0x2C168`; its outer-State-1 caller requires `FFFF82E0.bit5` already set, and its other direct caller is phase-2-dependent. The fixed E0.bit5 setter is downstream of progression 2, which requires E0.bit6; the identified E0.bit6 setter is in the SCI1 ERI/RXI handler. Thus the audited fixed-ROM path has a **power-on bootstrap dependency loop**.

This is stronger than V9's 'initial SFR state unknown' for a genuine power-on reset, but it is not a universal deadlock claim. On manual reset and software standby, SCR is retained rather than reset by the stated SH7058 rule; a previously set RIE bit could therefore survive. The reset mode actually used by a given startup instance is not established from the pinned ROM listing alone.

## 1. Exact SH7058 hardware-manual evidence

Source: Renesas, *SH-2E SH7058 F-ZTAT Hardware Manual*, Rev.3.00, September 2004, document `REJ09B0046-0300H`.

- Section 15.2.6, printed page 472, gives the SCR bit layout: bit 7 TIE, bit 6 RIE, bit 5 TE, bit 4 RE, bit 3 MPIE, bit 2 TEIE, bits 1:0 CKE1:CKE0.
- The same page gives the initial value as `00000000` for all eight bits.
- It states SCR is initialized to `H'00` by a power-on reset and in hardware standby mode; it is not initialized by a manual reset and in software standby mode.
- Section 15.2.6 defines RIE: zero disables RXI and ERI requests; one enables RXI and ERI requests.
- The register address map lists `SCR1` at `FFFFF00A` (with `RIE` in bit 6).

Official Renesas product documentation page: `https://www.renesas.com/en/products/sh7058?page=1&tab=documentation&type%5B0%5D=Manuals+%26+Guides&type%5B1%5D=Manual+-+Software`.

Official SH7058 Rev.3 PDF: `https://www.renesas.com/en/document/mah/sh-2e-sh7058-f-ztat-tm-hardware-manual?language=ja&r=1054746`.

Do not substitute the SH7058S/SH7059 comparison column in the later combined manual. This finding uses the left-hand `SH7058 (Rev.3, REJ09B0046-0300H)` column and the original SH7058 Rev.3 manual.

## 2. Clean power-on reset dependency chain

### 2.1 RIE state at reset

For a real SH7058 power-on reset, SCR1 is initialized to zero. Therefore:

`SCR1.RIE = 0` → SCI1 RXI and ERI interrupt requests disabled.

The f501 selected-boot software clears Path-B RAM state through `sub_24C70`; the separate hardware-reset rule above clears SCR1. These are distinct initialization sources. `sub_24C70` is not itself the source of the SCR1 reset value.

### 2.2 Only identified fixed RIE setter

The bounded direct SCR1 write audit finds `sub_2C164@0x2C168` as the only ordinary fixed immediate-mask setter of RIE bit 6 (`OR #0x70`, stored at `0x2C16C`). Other reviewed SCR1 operations do not set bit 6:

- `sub_2BEAC@0x2BECE`: `OR #0x50`, TE/RE only.
- `sub_2C1E8@0x2C1F0`: `OR #0x50`, TE/RE only.
- `sub_2C74E@0x2C7A0`: `OR #0x50`, TE/RE only.
- `sub_45DC@0x45F8`: `OR #0x10`, RE only.
- `sci_transmit_buffer@0x496C`: `OR #0x20`, TE only.
- `message_update_state@0x2C158`: `OR #0x84`, does not set RIE.
- `0x319C6` and `0x31CF6`: `OR #0x04`, do not set RIE.
- `sub_2C18A` masks with `0xCF`, preserving RIE while clearing TE/RE; it does not set RIE.
- `sub_2C204` masks with `0xAF`, clearing RIE/RE; it is a clear path.

`sub_2C164` has two direct callers in the audited call census:

1. `sub_2B4A4@0x2B670`, on outer State 1. But outer State 0 reaches State 1 only when `FFFF82E0.bit5` is already set (see V9).
2. `sub_33E90@0x33ECC`. Its sole direct caller is `sub_3188C@0x318B6`, reached from `loc_2B380` only when `U32[FFFF8220]==2`. The pinned full-width phase writer census records stores of 0, 1 and 3 in `sub_2BEAC`, plus the zero reset in `sub_33E90`; it has no fixed store of phase value 2.

Neither direct caller is established as a clean-POR RIE bootstrap.

### 2.3 Dependency through E0.bit5 / E0.bit6

- Outer State 0 tests E0.bit5 at `0x2B6E2..0x2B6E4`. With the selected zero state, bit5 is clear and the `BT` branch exits the State-1 setup. Only bit5 set enters `sub_2C18A` and stores outer state 1.
- The known fixed E0.bit5 setters are in `sub_2BEAC` progression-2 counter branches (`0x2BF70` and `0x2BF8C`). Progression 2 is reached only after progression 1 consumes E0.bit6.
- The known fixed E0.bit6 setter `sub_2B88A@0x2B8B8` is inside `INT_SCI1_RXI1`. It requires the SCI1 error/status and PCDR conditions already recorded in V3.
- On power-on reset, SCR1.RIE is zero, so the SCI1 RXI/ERI request cannot invoke the ISR through the normal RIE-enabled path unless a prior/alternate setter runs.

Together with the `sub_2C164` caller gates, this is the fixed-ROM power-on activation loop:

`RIE needed for ISR` → `ISR sets E0.bit6` → `progression 1→2` → `sub_2BEAC sets E0.bit5` → `outer State0→1` → `sub_2C164 sets RIE`.

The loop describes the reviewed fixed-code paths only. It does not rule out an independent source of RIE, E0.bit5, E0.bit6, phase 2, or a direct call to the relevant routines.

## 3. Manual reset and software-standby distinction

The SH7058 Rev.3 manual explicitly says SCR is **not initialized** by a manual reset or in software standby mode. Therefore a manual-reset/software-standby restart may preserve a previously set SCR1.RIE value, unlike power-on reset/hardware standby.

This distinction matters:

- **Clean POR / hardware standby:** SCR1.RIE is forced to zero by hardware; the fixed-ROM bootstrap loop applies unless an alternate writer/context changes it after reset.
- **Manual reset / software standby:** SCR1.RIE may be retained; the SCI1 interrupt path may therefore already be enabled at software entry. The actual retained value and the type of reset used are not proven by the ROM/listing.

Do not infer the actual vehicle reset source solely from the ROM's `Poweron_Reset` label or from the TRAPA #0x3E boot route. A label is not evidence that every selected startup was preceded by a hardware power-on reset.

## 4. Parser E0.bit2 setter retained, but clean-POR invocation not proven

The direct E0.bit2 setter remains valid:

- In `sub_2B9A4`, when internal `U32[FFFF8218]==3`, `0x2BB1A..0x2BB1C` reads E0 and ORs mask `0x04`; `MOV.B R0,@R7` at `0x2BB20` stores the updated byte to `FFFF82E0` in the delay slot of `BF/S`.
- The parser can produce internal state 3 under its receive-segment conditions, then on a subsequent invocation sets E0.bit2 and advances to internal state 4.
- The normal direct parser caller is `INT_SCI1_RXI1@0x2B86C`. The handler's phase/8212/E3 gates do not themselves enable the SCI interrupt request.

Thus the machine instruction is a confirmed writer, but the clean-POR route required to execute that writer is not demonstrated from the fixed-ROM startup chain.

## 5. Updated disposition

- **Confirmed:** SH7058 Rev.3 SCR1/RIE hardware reset value is zero on power-on reset and hardware standby; manual reset/software standby do not initialize SCR.
- **Confirmed:** only direct fixed SCR1 RIE setter in the audited code is `sub_2C164@0x2C168`; its two direct callers depend on State 1 or phase 2.
- **Confirmed:** fixed E0.bit5 and E0.bit6 producers form the dependency chain described above.
- **Confirmed:** `sub_2B9A4@0x2BB20` sets E0.bit2 once its internal parser state 3 is reached.
- **Not established:** a normal fixed-ROM RIE bootstrap from clean POR; actual reset source; retained SCR1 value after manual reset/software standby; unlocated indirect/external/loader/boot code writer; real SCI1 interrupt or parser execution.

**Disposition: RECORD_ONLY.** V9's unknown-initial-SCR caveat is resolved for SH7058 power-on reset: RIE starts at zero. The fixed-ROM clean-POR route remains blocked by a dependency loop in the reviewed paths, while manual-reset/software-standby retention and non-fixed sources remain open. This is not a global deadlock proof. Full flash chain remains NO-GO. Static analysis only; no ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation.

## Source anchors

- Renesas SH7058 Rev.3 hardware manual, section 15.2.6, printed page 472 (SCR bit layout, initial value, and reset modes); section 15.2.7 for adjacent SSR detail.
- Renesas SH7058 address map: `SCR1=FFFFF00A`; official manual PDF page 1053/1054 address-map region.
- `sub_2B4A4` outer-State0 E0.bit5 gate: `0x2B6E0..0x2B6E8`.
- `sub_2C164` RIE setter and callers: `0x2C168/0x2C16C`, callers `0x2B670` and `0x33ECC`.
- `sub_2BEAC` progression and bit5 set sites: `0x2BEBE..0x2BFDE`, `0x2BF70`, `0x2BF8C`.
- `sub_2B88A` E0.bit6 setter: `0x2B8B8`.
- `sub_2B9A4` E0.bit2 setter: `0x2BB20`.
- Prior software-side reconciliation: `EL19A_SCI1_RIE_AND_E0_BIT5_BOOTSTRAP_DEPENDENCY_RECONCILIATION_V9_2027-01-02.md`.

## 2027-01-02 — V11 correction: progression-0 OR #0x50 defeats the alleged POR RIE loop

The SH7058 hardware-manual reset fact in V10 remains correct: SCR is zeroed by power-on reset/hardware standby and retained across manual reset/software standby. The V10 bootstrap conclusion is superseded by `EVIDENCE/EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md`.

The earlier SCR mask interpretation was wrong: on SH7058, `0x50` sets RIE bit6 and RE bit4. `sub_2BEAC@0x2BECE` executes `OR #0x50` when its progression word is zero and PCDR_W.bit1 is set; it stores SCR1 at `0x2BED2` and commits progression 1. `loc_2B380` calls `sub_2BEAC` at `0x2B39E` before the outer-state decision. Thus a fixed-ROM RIE setter exists before outer State 1 and breaks the asserted clean-POR activation loop, subject to the progression-0 and PCDR gates.

POR initial value and manual/software standby retention distinctions remain; no actual timer callback, PCDR sample, RIE transition, or SCI1 frame is observed. Full flash chain remains NO-GO; RECORD_ONLY.
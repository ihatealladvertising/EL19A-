# EL19A flash-service vector and VBR dependency map — 2026-12-27

## Scope and method

Record-only follow-up to the flash-related structure/dependency investigation. Uses the pinned annotated SH7058 target listing and previously established service/loader traces. This records static firmware behavior and write/dispatch capabilities; it does not claim an observed programming session or actual ECU flash operation.

Target: Nissan VERSA f501.bin, FID 8CMCKRN5, SH7058 / SH705822N.

## Findings

### 1. TRAPA #0x3E has two destinations depending on VBR

The SH-2E TRAPA vector address is VBR + (immediate × 4). Thus TRAPA #0x3E resolves to:

- With the ROM vector base (VBR = 0): vector slot 0x000000F8, whose ROM vector entry points to 0x26F8. That code resets the stack to FFFF7FFC, performs initialization, and re-enters the main service loop. This is a restart/re-entry route, not the special RAM handler.
- With VBR = FFFF8504: vector slot FFFF85FC. This is the RAM-vector slot selected by the special service path. Its installed four-byte value and handler body remain unknown.

The service-0x71 path at loc_154E checks FFFF8230 == 0x40 and U8[FFFF83D3] == 2, loads VBR from FFFF8504, and executes TRAPA #0x3E.

### 2. Flash routine 0x4B34 switches to ROM vectors temporarily

The routine at ROM 0x4B34 saves the current VBR, loads the ROM vector base (IVECT1), performs its flash-control sequence, and restores the saved VBR before returning. It accesses the SH7058 flash-control register block based at FFFFE800 and calls RAM entrypoints FFFF1820 and FFFF1810.

This is consistent with a flash operation that temporarily requires ROM vectors even when entered from a service context using a RAM vector table. It does not establish that the unknown handler at FFFF85FC calls 0x4B34.

### 3. RAM overlays are mode-dependent

FFFF85FC is both the TRAPA #0x3E vector slot under VBR=FFFF8504 and a byte-level runtime data location: ordinary code copies U8[FFFF85FB] to FFFF85FC and performs nearby byte copies in the FFFF85F1–FFFF860F area. That ordinary copy is not a demonstrated vector installation.

Likewise FFFF1810/FFFF1820 are called as RAM code entrypoints by 0x4B34, but other normal-runtime code reads those same addresses as UWORD data (including accesses to FFFF1840). Treat FFFF1800–FFFF184F as a shared/mode-dependent RAM overlay, not permanently dedicated code storage.

### 4. Loader and command paths provide capabilities, not proof of execution

- Registered service 0x74 dispatches through loc_1D64 to sub_1C5C when FFFF8230 == 0x40. The parser accepts a descriptor-selected destination only within FFFF8500–FFFFBCFF, validates the request marker/checksum and copies the payload with readback comparison. A four-byte copy to FFFF85FC is therefore within the permitted destination window.
- Permission polarity correction: sub_1C5C tests FFFF83AD.bit3 and follows the copy path when the bit is CLEAR; bit set takes the rejection path. Startup initializes the containing longword to 0xFFFFFFFF, so the permission bit begins set. Do not describe this gate as active-high permission.
- Command 0x34 in sub_1082 builds a 32-bit destination from request bytes +5..+8, takes length from +9, and copies payload from +10 with readback comparison. No destination-range guard was identified in that branch. It has capability to write FFFF83D3 or stage RAM bytes, but no actual request targeting either destination is known.
- The normal ROM setter for FFFF83D3 writes only 0 or 1 from byte_827D. It does not explain the service gate's required value 2. Command 0x34 is a possible capability-level route to value 2, not an observed transaction.

### 5. SCI dispatch remains gated

The SCI receive assembler stages messages in FFFF7000. sub_F66 validates message state/checksum and calls sub_1082 only through its state-machine gate (state 5 at the relevant dispatch point). Therefore command 0x34 is not an unconditional raw-byte memory-write primitive; it is reachable through the validated message-processing path.

## Dependency model

```mermaid
flowchart TD
  RX["SCI receive / message assembly"] --> VALID["sub_F66 state + checksum gate"]
  VALID --> M34["Command 0x34 general destination write"]
  M34 -. "capability only" .-> STATUS["FFFF83D3 = 2"]
  M34 -. "capability only" .-> RAM["RAM staging areas"]
  VALID --> M74["Service 0x74 bounded RAM loader"]
  M74 -. "if permission bit clear" .-> V["FFFF85FC vector slot"]
  STATUS --> G["Service 0x71 gate: state 0x40 + value 2"]
  G --> TR["VBR = FFFF8504; TRAPA #0x3E"]
  V --> TR
  TR --> HANDLER["RAM handler body unknown"]
  HANDLER -. "possible, unproven" .-> FLASH["ROM routine 0x4B34"]
  FLASH --> ROMV["Temporarily select ROM VBR"]
  FLASH --> ENTRY["RAM entries FFFF1820 / FFFF1810"]
  ENTRY --> FC["Flash controller FFFFE800"]
```

Dashed edges are capabilities or hypotheses, not observed session execution.

## Confidence and unresolved questions

**High confidence, static target behavior:** the two VBR-dependent TRAPA destinations; service-0x71 state/value gate; service-0x74 destination window and copy/readback mechanics; corrected active-low permission polarity; 0x4B34 VBR save/ROM-select/restore sequence; dual-use RAM locations.

**Not established:** actual four bytes installed at FFFF85FC; handler body or call graph; whether it reaches 0x4B34; actual command-0x34 or service-0x74 packet/transaction; real-session value-2 provenance for FFFF83D3; whether any flash erase/program operation was executed.

## Next discriminator

Continue with a bounded trace of dynamic handler installation and indirect dispatch: establish the source-buffer/descriptor layout for a four-byte write to FFFF85FC, then test only plausible callback or RAM-entry handoffs to 0x4B34. Keep capability, static code behavior and actual ECU usage distinct.

## Project integrity

RECORD_ONLY. No ROM bytes, LST, A2L, XML/XDF, calibration values, axes/scalings, tools, zone boundaries or work-order lifecycle changed. WO90358 remains IN_PROGRESS; V24 integration/release checks remain required.

# WO90382 post-close addendum — Path-B generic RAM-copy candidate

**Date:** 2026-12-31  
**Related work orders:** WO90382 (CLOSED, bounded low-address trace); WO90391 (OPEN, Path-B follow-up).  
**Disposition:** Scope refinement; no direct flash handoff established. RECORD_ONLY.

## Finding

The 2026-12-31 WO90391 trace establishes a separate Path-B SCI1 state-5 command-`0x34` handler:
`sub_2C220 → sub_2C574 → sub_2BD74/sub_2BDA6/sub_2BDEA`.

The handler reads a packet-supplied big-endian destination pointer from `FFFF8005..FFFF8008` (the call to `sub_2BD74` receives R4=0 from delay slot `E4 00`), a byte count from `FFFF8009`, and payload from `FFFF800A). It copies bytes to the supplied destination and verifies by readback. The local helper guards source-index wrap (maximum non-wrapping count 250) but contains no destination-region check.

This is a **generic packet-directed RAM-copy/staging candidate**. If a qualifying session supplies destinations in `FFFF1800..FFFF1848` or `FFFF85FC`, the local copy sequence would issue byte stores there. No accepted packet, valid micro-ROM payload, complete handler-pointer installation, or successful target-specific store has been observed. The state-5 copy path does not call `0x4B34`, configure FTDAR, or execute the flash erase/program sequence.

## Scope refinement to WO90382's closed negative

WO90382's original bounded search covered the low-address reset/application block and the direct invocation/micro-ROM provisioning path around `0x4B34`. Its negative remains valid for that scope: no direct application caller to `0x4B34`, no proven dynamic handler invocation, and no validated micro-ROM provider/installation sequence were found.

Do not broaden that bounded negative into “no generic RAM copy path exists anywhere in Path B.” The Path-B command-`0x34` copy helper is a new candidate outside the original low-address caller census. WO90391 remains responsible for resolving its global authorization, target-specific address use, and any subsequent handoff.

## Safety boundary

- Do not claim unrestricted memory write: the command is conditional on receive/session state, and global authorization remains unresolved.
- Do not claim that the copy helper successfully writes flash; it performs ordinary byte stores and contains no FTDAR/flash-controller operation.
- Do not claim valid code at `FFFF1810/FFFF1820` or a valid TRAPA handler at `FFFF85FC`.
- No live ECU transaction or hardware operation was performed. No ROM, calibration, XML/XDF, LST, tooling, or ECU state was changed.

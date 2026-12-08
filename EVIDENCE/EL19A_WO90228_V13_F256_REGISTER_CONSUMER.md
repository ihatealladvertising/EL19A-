# WO90228 V13 — 0x0F256 register consumer and service-caller boundary

**Disposition:** RECORD_ONLY / RECONCILE. V13 distinguishes the stored shadow byte at `FFFF2AC0` from the table return value still live in a register. The lookup result has a real local arithmetic/state consumer, but neither its stored shadow nor its derived state fields have a statically resolved downstream reader in the pinned RAM xref. No vehicle-speed limiter, fuel-cut or terminal actuator role is established.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, 1 MiB.  
**Target MD5:** `46991697c502052752a2cabcb84c9e27`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**RAM xref:** `EVIDENCE/WO65118_ram_byte_bit_xref.tsv`, blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.

## 1. Query and stored result

In `sub_A8736`:
- PC `0xA8AB0` reads `U8[FFFF84D4+0x5D] = U8[FFFF8531]`.
- The byte is multiplied by four at `0xA8AB2–0xA8AB6), saturates to UBYTE, and is passed to the fixed-grid UBYTE helper `sub_22E10) with ROM table `0x0F256` at `0xA8AC4`.
- The returned UBYTE is moved to `r4` at `0xA8AC8` and stored at `FFFF2150+0x970 = FFFF2AC0` at `0xA8ACE`.
- A companion byte is stored at `FFFF2150+0x96C = FFFF2ABC). It is neutral `0x00` or ROM byte `0x8D6F`, selected by `FFFF860B.bit7`.

The PID-0D representation is 2 km/h per `FFFF8531) count; because the query is multiplied by four, the helper's raw index step corresponds to 8 km/h. That establishes a VSS-derived query domain, not a vehicle-speed limiter function.

The pinned RAM xref has no exact read row for `FFFF2AC0` or `FFFF2ABC`. The **stored field** remains a bounded no-reader.

## 2. Live-register consumer in the same routine

The result in `r4` remains live after the store. Under the branch where `U8[FFFF1C70]` is zero (`0xA8AE4–0xA8AE8`):
- It is zero-extended and multiplied by `U8[FFFF1054+0x392] = U8[FFFF13E6]` (`0xA8AEC–0xA8B02)).
- A separate ROM/status-derived byte in `r5` is shifted and subtracted; `sub_223FC` then applies its fixed-point arithmetic shift at `0xA8B06).
- The nonnegative bounded result is stored at `FFFF1054+0x7DC = FFFF1830` (`0xA8B28)).
- That byte is added to the existing UWORD `FFFF1054+0x8DC = FFFF1930), saturated to UWORD, and stored back at `0xA8B3C).
- The routine then reads `U8[FFFF1054+0x974] = U8[FFFF19C8]`. If this gate is nonzero, it combines the accumulated word with that byte via `sub_21AC0` and writes a bounded byte to `FFFF1054+0x162 = FFFF11B6` at `0xA8B60`; otherwise the byte is set to `0xFF`.

If `FFFF1C70) is nonzero, the alternate branch selects a neutral/sentinel result for this local arithmetic. This control relation is another state gate, not proof that `FFFF1C70) commands an injector pulse skip.

The lookup output therefore has a **real register-level arithmetic consumer** and changes three internal state locations: `FFFF1830`, `FFFF1930`, and conditionally `FFFF11B6`. It is inaccurate to say the lookup return itself has no consumer. However, the exact RAM xref has no direct read rows for these three destination fields; the next reader / terminal effect remains unresolved.

## 3. Parent service context

The sole external caller listed for `sub_A8736` is the large service routine rooted at `sub_70620`. Its callsite is `0x708CA`:
- The service first tests `U8[FFFF8A8A].bit5` at `0x708AA–0x708B0`.
- When that bit is set, it calls `sub_A8736` at `0x708CA).
- Otherwise it checks `U8[FFFF12844+0x36].bit0`; if that bit is clear it calls alternative service `sub_A8252`, and if set it skips both before continuing with `sub_9ACAA` and subsequent service routines.

The parent service executes a broad sequence of independent routines and state updates. This context establishes a gated service/control invocation; it does not identify the `0x0F256` path as part of the injector timer service, a road-speed limiter or an external actuator.

## 4. Bounded result / remaining work

| Object / field | Current disposition |
|---|---|
| `0x0F256` query | VSS-derived, `FFFF8531 × 4`, 8 km/h per raw index step |
| `FFFF2AC0` stored lookup byte | No exact direct reader in pinned RAM xref |
| `FFFF2ABC` companion byte | No exact direct reader in pinned RAM xref |
| live lookup return | Consumed locally in `sub_A8736` arithmetic |
| `FFFF1830`, `FFFF1930`, `FFFF11B6` | Derived state outputs; no exact direct readers in pinned RAM xref |
| limiter / cut endpoint | Not established |

WO90228 remains **IN_PROGRESS**. This V13 checkpoint closes the local live-register consumer gap but does not close the stored-shadow pointer/callback boundary, the derived-state downstream readers, the 43-root vector cohort, the high-RPM hard-limit threshold, or a terminal VSL/fuel-cut endpoint.

No V13 XML changes, no other WO lifecycle/status changes, and no WO70130 changes are included in this checkpoint.

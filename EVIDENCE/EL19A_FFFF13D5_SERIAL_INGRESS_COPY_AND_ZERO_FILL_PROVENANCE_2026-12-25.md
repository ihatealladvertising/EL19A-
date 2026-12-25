# EL19A FFFF13D5 — serial ingress, command-copy writer and conditional zero-fill provenance

**Date:** 2026-12-25  
**Disposition:** ADDITIVE RECORD_ONLY evidence update; static mutator paths identified, runtime execution unobserved.  
**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`.  
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Existing consumer contract — retained

`sub_4A912` reads `U8[FFFF13D5]` through `FFFF1054+0x381` (PCs `0x4A94C–0x4A954`). The routine tests the byte against the per-channel mask in R7. A matching bit vetoes that channel from the `FFFF100E` fire mask; the other already-established threshold and `FFFF1C70` cut-request conditions remain separate.

This establishes a per-channel veto use at the consumer. It does **not** identify what the bits represent physically, who normally sets them, or whether a particular bit is an injector, diagnostic, synchronization or other inhibit cause.

## 2. Bounded ordinary-writer exclusions

The additional static-writer pass narrows the original unresolved-producer statement:

- The 724-row `FFFF1054`-based indexed-STORE candidate pool was resolved by effective destination. No indexed store span covers offset `+0x381` (`FFFF13D5`).
- Five byte stores at offset `+0x380` (PCs `0x26244`, `0x26E7E`, `0x285DC`, `0x4D19A`, `0x4D2BE`) write `FFFF13D4`, not `FFFF13D5`. Nearby stores at `+0x382/+0x383` begin after the target; the checked word stores at `+0x37C` and `+0x384` do not overlap it.
- The corrected direct fixed-address RAM byte/bit xref has no direct fixed-address writer to `FFFF13D5`; the known direct consumer remains `sub_4A912`.
- The separate callback parser `sub_1C5C` accepts destination addresses only in `FFFF8500–FFFFBD00`; that route cannot target `FFFF13D5`.
- The startup snapshot copy in `sub_2245C` at PC `0x20F16` copies `0x2A` bytes from `FFFF1000` to `FFFF102A`, ending at `FFFF1054`; it does not enter the `FFFF1054`-based object region.

These are bounded exclusions for the examined fixed and indexed forms. They are not a claim that all possible runtime, pointer-mediated or externally supplied writes have been excluded.

## 3. Command 0x34 — destination-controlled copy can write FFFF13D5

The target has a second command-dispatch route in addition to the normal callback parser:

- `sub_2C220` reads command byte `U8[FFFF8003]`; value `0x34` branches to `sub_2C574` at `0x2C242–0x2C246`.
- The polling/dispatch route in `sub_2C74E` also tests `U8[FFFF8003] == 0x34` and calls `sub_2C574` at `0x2C90A–0x2C910`.
- `sub_2C574` calls `sub_2BD74`. Its call delay slot sets R4 to zero, so the destination is assembled directly from the four command-buffer bytes `FFFF8005..FFFF8008`.
- `sub_2BD74` forms a big-endian 32-bit destination pointer: byte `8005` is the most significant byte and byte `8008` the least significant byte.
- `sub_2C574` reads the length from `U8[FFFF8009]`, then calls `sub_2BDA6`.
- `sub_2BDA6` copies the payload beginning at `FFFF800A` to the supplied destination pointer. The examined copy routine contains no destination-range check.

Therefore, the static code path can write `FFFF13D5` when the command buffer contains destination bytes `FF FF 13 D5`, the length byte is at least one, and the first payload byte is present at `FFFF800A`. This proves a destination-controlled write capability in the command path. It does **not** prove a command packet with those fields was received, accepted or executed on a vehicle.

## 4. SCI1 receive ingress — command-buffer bytes are serial-fed

The command buffer is not merely a static RAM structure:

- SCI1 ERI1/RXI1 vectors at `0x20334/0x20338` point to `INT_SCI1_RXI1` at `0x2B82C`.
- The interrupt path validates receiver status through `sub_2B88A` and uses protocol/state gates, including `U32[FFFF8220]`, `U8[FFFF8212]` and `U8[FFFF82E3]`, before the receive routine `sub_2B9A4` is reached.
- `sub_2B9A4` reads SCI1 RDR1 and, in its initial selector state (`U32[FFFF8218] == 0`), stores a received byte at `FFFF8000 + U8[FFFF8109]` (store at `0x2BA02`). It advances the candidate index through `sub_2B8FC` and writes the returned index back to `FFFF8109`.
- Other selector states have distinct store bases: `FFFF8003 + index` at `0x2BA84`, or `FFFF8005 + index` at `0x2BAF6`. The exact reachability and normal use of these specialized states are not established here.
- Startup zero-fill through `sub_275C` covers `FFFF8000..FFFF825E`, including the receive index `FFFF8109` and protocol state words `FFFF8218/FFFF8220`.

Thus SCI1 receive data can populate the command buffer used by command dispatch. The framing/state checks and index progression are conditional; this note does not claim every received byte advances linearly through `8005..8009`, nor that a valid command-0x34 frame was captured.

## 5. Conditional broad RAM zero-fill — second way to change FFFF13D5

A separate command path can clear the target byte:

- In `sub_2C220`, command byte `U8[FFFF8003] == 0x80` and secondary byte `U8[FFFF8004] == 0x08` select `loc_2C634` (branch at `0x2C29A`).
- `loc_2C634` tests bit 5 (`0x20`) of `U8[FFFF860D]` at `0x2C640–0x2C642`.
- If bit 5 is clear, the path calls `sub_2C6DA` with R4=`0x80`; it does not execute the broad zero-fill loops.
- If bit 5 is set, two dword-zero loops execute:
  - start pointer `FFFF1000`, continuing while the start pointer is below `FFFF3B86`;
  - start pointer `FFFF8478`, continuing while the start pointer is below `FFFFB614`.
- `FFFF13D5` lies in the first range. Its containing aligned dword is `FFFF13D4..FFFF13D7`, so that loop writes zero to `FFFF13D5` when this branch executes.

This is a conditional memory initialization/clear effect, not a semantic indication that `FFFF13D5` is an ignition/fuel calibration or a dedicated injector-cut cause.

## 6. Current disposition

| Question | Disposition |
|---|---|
| Consumer use | Confirmed: per-channel bit veto in `sub_4A912` |
| Ordinary `FFFF1054` indexed writer | None in the resolved 724-candidate pool |
| Direct fixed-address byte/bit writer | None in the corrected bounded xref |
| Command-path mutator | Confirmed static capability: command 0x34, supplied destination and payload |
| Serial ingress to command buffer | Confirmed conditionally through SCI1 RXI1 and `sub_2B9A4` |
| Conditional zero-fill mutator | Confirmed when command 0x80/0x08 and `FFFF860D.bit5` is set |
| Actual received frame targeting `FFFF13D5` | NOT OBSERVED |
| Runtime execution of either mutator | NOT OBSERVED |
| Physical meaning / specific veto cause | UNRESOLVED |

**Conclusion:** replace the earlier blanket phrase “writer unresolved” with the more precise bounded disposition: two static mechanisms capable of changing the byte have been identified — the destination-controlled command-copy path and the conditional RAM zero-fill path. Neither is evidence of an ordinary fueling/calibration producer, and no live packet or execution was observed. Keep `FFFF13D5` as raw runtime/protocol veto state; do not relabel it as a confirmed injector-cut cause or promote it to calibration XML.

**Lifecycle and change boundary:** additive evidence only. WO90258 remains IN_PROGRESS; no sink/population denominator changes. No ROM, LST, A2L, XDF, calibration XML, ROM values, scanner or tool source changed.

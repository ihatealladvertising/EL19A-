# EL19A Path-B FFFF82E0.bit6 State-4 re-entry and bootstrap audit V2 — SUPERSEDED

> **SUPERSEDED BY V3 — DO NOT USE THIS FILE FOR STATE-4 BRANCH POLARITY OR FIRST-SEED CONCLUSIONS.** The instruction-level reconciliation in [V3](EL19A_PATH_B_FFFF82E0_BIT6_FIRST_SEED_SCI1_ERROR_LATCH_V3_2027-01-01.md) corrects the V2 phase-zero State-5 branch, E1.bit4 polarity, and missed SCI1 ISR RMW at `0x2B8B8` that sets `FFFF82E0.bit6`. Retained startup zero-fill and bounded helper-census observations are useful only where repeated and reconciled in V3. The V2 text below is retained for audit history, not as a controlling conclusion.

**Date:** 2027-01-01  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058-SH705822N / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f64fd6a  
**Listing:** EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst  
**Listing SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**Corrected RAM xref:** EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
**Disposition:** RECORD_ONLY. No ROM/calibration or tooling changes.

## 1. Superseding conclusion

This V2 corrects two interpretations in the V1 packet-copy reachability audit.

1. **There is a conditional State-4 re-entry into the State-5 dispatcher.** The earlier statement that the sole `sub_2C220` call ordinarily sees only the original selector-`0x81` setup buffer was incomplete. When outer state `U32[FFFF821C]` is 4, `sub_2B4A4` has a separate checksum/status path that can promote it to state 3 without rechecking selector `0x81`. If the phase word `U32[FFFF8220]` is nonzero and the additional state gates pass, the same invocation selects State 5 and calls `sub_2C220`. The RXI1 parser does not gate on outer state `FFFF821C`, so a new receive frame can be staged while outer state is 4.
2. **Phase zero does not select State 5.** The phase-zero State-4 promotion reaches state 3, but the following state-selection block takes the separate State-6/other-status route. The State-5 dispatcher call at `0x2B6F8` is selected on the nonzero-phase branch. Therefore the earlier suggestion that a phase-zero `0x80/0x19` frame could bootstrap `FFFF82E0.bit6` through State 5 was incorrect.

The packet-directed `0x80/0x19` route remains a **conditional downstream re-arm capability**, not a proven first-seed source. State-4 admission requires `FFFF82E1.bit4` set; the only identified code setter of that bit is in `sub_2BEAC`'s progression-2 branch, which can only be entered after the `FFFF82E0.bit6` gate was already passed. A nonzero phase at the later State-4 re-entry also depends on the previous phase progression. No first activation is explained.

## 2. State-4 admission and re-entry

`sub_2B4A4` reads outer state `U32[FFFF821C]`. For state 4:

- State comparison at `0x2B568`; response routine `sub_2CFB8` is called at `0x2B572`.
- `FFFF82E0.bit5` must be clear (`0x2B578–0x2B57C`).
- `FFFF82E1.bit6` must be clear (`0x2B582–0x2B586`).
- `FFFF82E1.bit4` must be set (`0x2B58A–0x2B58E`).
- `FFFF82E1.bit7` must be clear. If it is set, the routine clears it at `0x2B598–0x2B59C`, sets `FFFF82E0.bit4`, and takes the status/error path rather than normal promotion.
- `FFFF82E3.bit6` must be clear. If set, it is cleared at `0x2B610–0x2B614` and the state-8 path is selected.
- For the state-4 (even) path, `sub_2BD18` checksum validation is called at `0x2B61C`; a valid result continues.
- At `0x2B624–0x2B628`, phase `U32[FFFF8220]` is tested. Zero takes `loc_2B662` and writes outer state 3 at `0x2B676`. Nonzero proceeds through the additional `FFFF8105` / `FFFF8001` checks; it can also reach `loc_2B662` and state 3. If `FFFF8105 == 3`, the `FFFF8001` byte must equal `0x10` or `0xFE`; otherwise the state-3 path is selected directly.
- At `0x2B678–0x2B6B8`, the new state is routed. When phase `U32[FFFF8220]` is nonzero, the `BF/S` at `0x2B684` takes the `R6=5` route, and `R6==5` calls `sub_2C220` (State 5) at `0x2B6F6–0x2B6FA`. When phase is zero, this branch is not taken; the function checks `FFFF8440`, `FFFF82E0+6`, and `U32[FFFF8224]` and selects State 6 / state 8 handling instead. The State-6 routine is `sub_2C2C0`, not `sub_2C220`, and it does not call the packet-copy primitive.

This corrects the earlier polarity/dispatch misread: phase-zero state promotion is real, but phase-zero State-5 dispatch is not.

## 3. How a fresh 0x80/0x19 frame can reach State 5

The RXI1 parser entry checks phase 2, `FFFF8212`, and `FFFF82E3.bit3/bit0`; it does not test outer state `FFFF821C`. The parser's outer selector `0x80` takes the two-byte header path at `0x2BA8E–0x2BA98` before the phase-1/phase-3 tests used for selector `0x34`. Therefore a receive frame can be staged while the outer protocol state is 4, subject to the normal RXI1 gates.

The State-5 dispatcher `sub_2C220` handles outer selector `0x80` at `0x2C22A–0x2C27A`; subcommand `0x19` routes to `loc_2CE04` at `0x2C286–0x2C28A`. That route accepts a 1-, 2-, or 4-byte length, reconstructs the destination from the packet, and calls `sub_2BDA6` at `0x2CE36`. The helper writes the payload to the packet-derived destination without a local destination whitelist. A packet reaching this path can therefore target `FFFF82E0` with a byte whose bit6 is set.

This is a conditional path, not an observed transaction. It also requires the State-4 admission gates above and the nonzero-phase State-5 selection. Selector `0x34` remains distinct: its parser header is only accepted in phase 1 or 3, so it cannot be the initial phase-zero writer either.

## 4. E1.bit4 makes the packet path downstream of a previous bit6 success

The State-4 admission condition `FFFF82E1.bit4 == 1` is critical.

- The only identified code setter for E1.bit4 in the reviewed target paths is `sub_2BEAC` at `0x2BFCA`. It loads GBR=`FFFF8220`, sets R0=`0xC1`, and executes `OR.B #0x10,@(R0,GBR)`; the effective byte is `FFFF82E1`.
- This instruction is in the `U32[FFFF8224] == 2` branch. That progression value is reached from the `==1` path only after `FFFF82E0.bit6` tests set at `0x2BEDA–0x2BEDE`; the successful branch clears bit6 at `0x2BEEA` and writes progression value 2 through the shared full-width store at `0x2BFDE`.
- In progression 2, when the `PCIOR_W+4.bit1` path is clear and the `FFFF82E5` counter exceeds `0x34`, `sub_2BEAC` sets E1.bit4 at `0x2BFCA` and returns the progression word to zero through `0x2BFDE`. The bit4 setter is thus downstream of a previous successful E0.bit6 gate; it is not an independent first-seed setter.
- The code also has other nearby indexed setters, but they address different bits/bytes: `sub_2B414` sets E1.bit7/bit6/bit5 at `0x2B434`, `0x2B442`, and `0x2B46C`; `sub_2C74E` sets E0.bit4 at `0x2C79C` and `0x2C7FE`; `sub_2C004` sets E0.bit4 at `0x2C036`; `sub_2CFB8` sets E3.bit4 at `0x2CFAE`. These are not E1.bit4 setters.

The V1 direct-store census and corrected xref remain valid. The xref has 28 byte-width accesses touching E0, including 11 explicit byte stores; none sets E0.bit6. The indexed RMW review also found no fixed-address E0.bit6 setter. The packet-directed `sub_2BDA6` remains a possible writer only when its State-5 caller is reachable.

## 5. FFFF8224 progression-word writer reconciliation

The corrected xref's writes overlapping `FFFF8224..FFFF8227` confirm only three full-width writers:
- `0x2BF96` in `sub_2BEAC` writes progression 5.
- `0x2BFDE` in `sub_2BEAC` writes 1, 2, or 0 according to its predecessor branch. The 1-to-2 transition is the bit6-gated path; the progression-2 completion route can reset it to 0.
- `0x33ECA` in `sub_33E90` resets the longword to 0.

Byte-level stores at `0x352E`, `0x3556`, `0x3660–0x367E`, `0x37D6`, `0x3D80`, `0x3D9A`, and `0x3E12/0x3E44/0x3E4A` update the upper-byte flag overlay at `FFFF8224`; stores at `0x2922` and `0x3682` touch `FFFF8225`. They do not reach the low-order progression byte at `FFFF8227`. The corrected global xref contains no independent byte/word write to `FFFF8226` or `FFFF8227`; progression values are set by the three full-width stores listed above.

## 6. Status

**Closed statically**
- State-4 has a genuine conditional re-entry path to State 5 when the phase word is nonzero and the explicit status/checksum/header gates pass.
- Phase-zero State-4 promotion does not invoke State 5; it selects State 6 or another status route.
- The `0x80/0x19` branch is a packet-directed arbitrary-destination copy capability, and the RX parser can buffer outer selector `0x80` while outer state is 4.
- E1.bit4 admission is downstream of an earlier successful E0.bit6 progression gate.
- No independent full-width `FFFF8224` progression-2 writer exists in the corrected xref.

**Still open**
- The first target-side producer/activation of `FFFF82E0.bit6`.
- Whether a real packet satisfies all State-4 gates, nonzero-phase State-5 selection, header/checksum requirements, and dispatches `0x80/0x19`.
- Any dynamic write to E0.bit6, successful Path-B session, micro-ROM staging, valid `FFFF85FC` handler installation, or dynamic flash invocation at `0x4B34`.

**Next discriminator:** continue searching only for a first-seed E0.bit6 source outside the now-understood downstream packet-copy path—non-serial state setup, computed/indirect RAM copy, or another independently reachable protocol context. Preserve the completed direct-store and progression-word censuses; do not repeat them. No live ECU/hardware action was performed.


## 7. Bounded generic copy/fill helper census

A follow-on read of the complete pinned LST checked the other named shared copy/fill helpers, to avoid treating `sub_2BDA6` as the only relevant primitive without checking its neighbors.

- **`memory_copy_bytes` — four direct callsites:** `0x087C` copies into a stack scratch frame; `0x4170` copies eight bytes from the local `FFFF8248` work buffer into a HCAN1 mailbox; `0x42EA` and `0x433E` copy receive-mailbox bytes into stack-local frames. None uses `FFFF82E0` or a packet-derived arbitrary destination.
- **`sub_528` — five direct callsites:** three in the digest routine fill stack scratch storage; `0x2CEA` fills the tail of the fixed `FFFF8248` work buffer after its leading byte is written; `0x32B2` fills a computed subrange of that same `FFFF8248`-based message/work buffer. These do not reach `FFFF82E0`.
- **`sub_1C5C` — one direct caller:** `0x1D7C`. Its packet-derived destination is range-checked to `[FFFF8500, FFFFBD00)`; this separately validated copy range does not include `FFFF82E0`.
- **`sub_2BDA6` — two direct callsites:** the already documented State-5 selector-`0x34` and selector-`0x80/0x19` paths. It remains the only helper in this bounded shared-helper census that accepts an unrestricted packet-derived destination. Both call paths are phase/state downstream; selector `0x34` needs phase 1/3, while selector `0x80/0x19` needs State-5 dispatch from the nonzero-phase State-4 re-entry and the E1.bit4 admission flag.

**Bounded result:** no additional ordinary copy/fill helper was found that independently seeds `FFFF82E0.bit6` before the Path-B phase prerequisite. This is not a proof that every computed pointer, callback, unknown indirect call, or alternate execution context is impossible; those remain separate search boundaries. It does close the named shared-helper set above. Preserve the earlier E0 direct-store and FFFF8224 progression-word censuses; do not rerun them.


## 8. Power-on initialization of the bit6 prerequisite

The first-seed question is not explained by retained SRAM contents on the ordinary reset path:

- `Poweron_Reset` begins at `0x264C` and calls `sub_2AA4` at `0x26BE` after its reset checks.
- `sub_2AA4` calls `sub_281E`, `sub_2832`, `sub_283E`, `sub_2898`, `sub_258C`, and `sub_2562`, then calls `sub_275C` at `0x2AC2`.
- In `sub_275C`, PC `0x27A4` loads the start address `FFFF8260`; PC `0x27A6` loads end sentinel `FFFF83CD`; PC `0x27AC` sets fill value R5=0; loop `0x27AE–0x27B4` writes zero longwords and advances by four.
- `FFFF82E0` is 0x80 bytes into that zero-fill interval. The longword store at `0x27AE` therefore initializes `FFFF82E0..FFFF82E3` to zero, including `FFFF82E0.bit6`, and also clears the adjacent `FFFF82E1.bit4` State-4 admission flag.

This establishes a zero starting value for the two relevant bytes on the normal Poweron_Reset path. It does not exclude a distinct boot mode that bypasses this path, or a later software/DMA/alternate-context write. The first-seed source must therefore be post-initialization for the normal reset flow; it is not supplied by the initial RAM contents.

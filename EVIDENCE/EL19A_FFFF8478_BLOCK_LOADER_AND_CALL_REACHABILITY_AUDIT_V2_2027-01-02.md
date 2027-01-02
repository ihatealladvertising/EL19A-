# FFFF8478 block loader, callback reachability, and bounds-check audit — V2 (2027-01-02)

## Scope and controlling corrections

This is a corrective follow-on to `EL19A_SCI1_RAM_CALLBACK_8478_CODE_DATA_OVERLAY_AUDIT_V1_2027-01-02.md`. It reconciles the two ROM call sites to `FFFF8478`, the `0x36` block decoder, the actual service-state gates, and the target-address arithmetic. Stock ROM: 1 MiB, MD5 `46991697c502052752a2cabcb84c9e27`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Main result:** the ROM has a real, command/state-gated `0x36` decoder that writes 32-byte decoded blocks to `FFFF8478 + index*32`. The current destination guard does not calculate the same address as the subsequent store. At least index `396` is accepted by that guard even though its 32-byte write extends four bytes past the declared decode-buffer end `FFFFB614`. The separate call at `0x31196` is statically unreachable from its only two direct callers. The other call at `0x2C8C6` lies after a setup path has zero-filled the target region and does not establish execution of the staged blocks.

**No flash-helper edge is established.** No evidence here proves that a valid image reaches an executable state at `FFFF8478`, that the bytes are invoked, or that they call ROM helper `0x4B34`. Full flash-chain disposition remains NO-GO.

## 1. Descriptor correction: 0x13B1C is not 0x13B20

The ROM literals around `0x13B00` are:

| ROM address | Value | Use established in this pass |
|---|---|---|
| `0x13B00` | `FFFF8478` | 0x36 decode-buffer base and fixed RAM call target |
| `0x13B04` | `FFFF9840` | Separate range endpoint in other descriptor use |
| `0x13B08` | `FFFF1000` | Second RAM range base |
| `0x13B0C` | `FFFF2118` | Endpoint paired with FFFF1000 in setup path |
| `0x13B10` | `FFFFA074` | Separate RAM-region base |
| `0x13B14` | `FFFFA323` | Separate endpoint |
| `0x13B18` | `FFFFA324` | DMA destination base in another path |
| `0x13B1C` | `FFFFB614` | Exclusive end used by `sub_2C634` clear and by `sub_30D04` upper-bound comparison |
| `0x13B20` | `FFFFB61C` | Distinct following descriptor value; not the `0x30D04` comparison operand |

V1's descriptor table incorrectly assigned `FFFFB61C` to `0x13B1C`. The correct value at `0x13B1C` is `FFFFB614`; `FFFFB61C` is at `0x13B20`. Any statement that the `0x36` decode interval ends at `FFFFB61C` is superseded here. For the `0x36` path examined below, the declared interval is `[FFFF8478, FFFFB614)` (length `0x319C`).

## 2. The actual 0x36 decode path and its gates

The block decoder is reached from `sub_2C2C0`, not from the separate state-5 `sub_2C220` selector branch.

- `sub_2C220` compares command byte `FFFF8003` with `0x36` at `0x2C252` and branches to `loc_2CC1C`. That route is not the `sub_30D04` block decoder.
- `sub_2C2C0` reads inner service state `U32[FFFF8440]`. When the value is at least 2, it retains that value in `R6` and enters the later command/state dispatch.
- At `0x2C4F8..0x2C516`, the decoder arm requires command `R4 == 0x36`, `R6 == 3`, and both `U8[FFFF8444].bit7` and `.bit6` set. The branch at `0x2C518` loads `sub_30D04` and calls it at `0x2C51A`.
- State 4 is handled separately: `0x37` calls `sub_30DAC` at `0x2C52A`; `0xBF` calls `sub_30E6C` at `0x2C48E`. Do not classify the `0x36` decoder as an outer state-5 `sub_2C220` handler.

Thus the correct static classification is: **a state-3 / flags-7-and-6-gated block decoder in `sub_2C2C0`**. This is a static dispatch condition, not evidence that a frame was accepted or that a live transaction occurred.

## 3. Decoder write shape and target arithmetic

`sub_30D04` (`0x30D04`) parses the 16-bit block index from `FFFF8005..FFFF8006`. Its ordering field is the word at `FFFF8454`. If the requested index is not the existing field value, the routine requires it to equal the existing value plus one; the matching-current-index branch is handled separately. The reset routine `sub_2C00E` writes zero to `FFFF8454` at `0x2C086`, and `sub_30D04` updates it to the accepted index at `0x30D60`. `sub_30DAC` has a separate store to the same field at `0x30E38` from the two bytes in the `0x37` message. These are the directly identified field writes in the reviewed path; the field's exact higher-level protocol meaning is not assigned here.

`sub_30D04` then performs the following target calculation:

1. It loads `R7 = U32[0x13B00] = FFFF8478` at `0x30D42`.
2. It computes the byte offset `index*32` in `R2` at `0x30D3E..0x30D46`.
3. For its range test, it copies `R7` to `R6` and executes `shll2 R6` at `0x30D4A`, so the value used is `(FFFF8478 << 2) mod 2^32 = FFFE11E0`, not `FFFF8478`.
4. It adds that scaled value to `index*32`, adds `0x1F`, and compares the result unsigned against `U32[0x13B1C] = FFFFB614` at `0x30D4C..0x30D54`.
5. If the test passes, it computes the actual destination as `index*32` in `R4` at `0x30D56..0x30D5E`, then adds the unscaled `R7` in the BSR delay slot at `0x30D64`. `sub_313D4` receives `R4 = FFFF8478 + index*32` and writes eight decoded longwords (32 bytes).

The range test therefore checks `(FFFF8478*4 + index*32 + 31) mod 2^32 <= FFFFB614`, while the decoder writes to `FFFF8478 + index*32`. These are not the same destination expression. `sub_313D4` has no independent destination-range check; it uses the passed pointer and emits the eight-word block.

### Concrete boundary examples

| Index | Actual 32-byte destination | Guard value | Guard result |
|---:|---|---|---|
| `395` | `FFFFB5D8..FFFFB5F7` | `FFFE435F` | Pass |
| `396` | `FFFFB5F8..FFFFB617` | `FFFE437F` | Pass — last four bytes exceed end `FFFFB614` |
| `397` | `FFFFB618..FFFFB637` | `FFFE439F` | Pass — entire block starts beyond declared interval |
| `988` | `FFFFFFF8..FFFFFFFF`, then address wrap | `FFFE8D7F` | Pass |
| `989` | `00000018..00000037` | `FFFE8D9F` | Pass — destination has wrapped into low address space |
| `3360` | `00012878..00012897` | `FFFFB5FF` | Pass |
| `3361` | `00012898..000128B7` | `FFFFB61F` | Reject by this guard |

With the cursor reset to zero by the traced `sub_2C00E` path and then advanced through sequential indices, index `396` is the first concrete block that crosses the declared `[FFFF8478, FFFFB614)` boundary. Further sequential indices `397` through `3360` also pass the shown comparison even as the computed destination leaves the declared region and eventually wraps to low addresses. This is a **static arithmetic/bounds-check defect** in the decoded-block path. It does not prove that the state/flag/session gates are attained at runtime, that the corresponding frames are accepted, or that any particular out-of-range store occurred.

The existing sequential-index rule is not an independent extent limit: it enforces equality with the stored cursor or the next index, but the `0x30D04` path contains no separate constant maximum-index check before the store. The field's additional writes and the outer protocol sequence remain relevant context; they do not repair the mismatched address arithmetic shown above.

## 4. The two FFFF8478 call sites do not establish execution of these blocks

### `0x31196` is statically unreachable in stock ROM

The `0x31196` instruction is an indirect call to the same fixed RAM address `FFFF8478`, but the entire body containing that call is unreachable from its only two direct `sub_31070` callers:

- `0x30BFA` is reached only after `sub_30B2C` stores `U32[FFFF8440] = 3` at `0x30BF6`.
- `0x30CCE` is reached only when `U32[FFFF8440] < 3` (`0x30CC6..0x30CCE`).
- `sub_31070` compares `U32[FFFF8440]` to 5 at `0x31134..0x31138`; if it is not 5, it branches to `loc_311B4` and bypasses the later context setup and `jsr @r4` at `0x31196`.

The authoritative instruction-level adjudication is already in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §6.12.2. The `0x31196` call remains a static dead-code observation, not a viable invocation path from those callers.

### `0x2C8C6` follows a clear of the decode-buffer interval

`sub_2C74E` is called from `sub_2C634` at `0x2C6CC`. In `sub_2C634`, `U8[FFFF860D].bit5` clear takes the full setup path; that path loads `FFFF8478` from `0x13B00` and `FFFFB614` from `0x13B1C`, then zero-fills the full `[FFFF8478, FFFFB614)` interval at `0x2C684..0x2C698`. The bit-5-set path takes the short `sub_2C6DA` response and returns without calling `sub_2C74E`.

The full path calls `sub_5CF44`, configures SCI1, and then calls `sub_2C74E`. In `sub_2C74E`, the later fill at `0x2C878..0x2C8B8` is over the separate message-buffer interval beginning at `FFFF8000` and ending after the store at `FFFF8470..FFFF8473`; it does not repopulate `FFFF8478`. The function then writes a ROM-derived marker byte to `FFFF8000` and executes `jsr @r4` at `0x2C8C6`, with `R4 = U32[0x13B00] = FFFF8478`.

The prior SCI2 boundary audit establishes that `sub_5CF44` performs SCI2 transmit/control work and does not establish a copy into `FFFF8478`. No intervening ROM store that restores the cleared block image was identified in this path. Accordingly, `0x2C8C6` is a real conditional indirect transfer to the RAM address, but the setup sequence provides no valid image for it; it has just cleared the decode-buffer interval. Do not interpret this call as evidence that the previously staged `0x36` blocks are invoked.

## 5. Updated disposition

- `0x2C8C6`: call target fixed as `FFFF8478`; reached after the full setup clear when bit5 is clear; valid RAM code contents are not established by the path.
- `0x31196`: call target fixed as `FFFF8478`; statically unreachable from the only two direct callers of `sub_31070`.
- `0x36` decoder: static state-3 / `FFFF8444.bit7` and `.bit6` dispatch into `sub_30D04`; it writes 32 bytes at `FFFF8478 + index*32`.
- `sub_30D04` bounds check: proven mismatch between the scaled-base comparison and the actual destination; index 396 already crosses the declared end by four bytes while passing the comparison.
- Flash helper: no proven call from either FFFF8478 site to `0x4B34`, no valid RAM image at the point of either call, and no established execution of the flash primitive.

**Disposition: NO-GO for the full flash chain; RECORD_ONLY for this static finding.** All observations are from the pinned stock binary and listing. No ECU, bus, J2534, pin, RAM/SFR, boot-mode, erase, write, or programming operation was performed.

## Source anchors

- Descriptor values: `0x13B00..0x13B20`.
- Actual command/state dispatch: `0x2C2C0..0x2C2C0` and `0x2C47E..0x2C55C`.
- 0x36 block handler and arithmetic: `0x30D04..0x30D96`; decoder: `0x313D4..0x3146A`.
- FFFF8454 reset/current-index writes: `0x2C086`, `0x30D60`, `0x30E38`.
- Dead call adjudication: `0x30BFA`, `0x30CCE`, `0x31134..0x31196`; see security map §6.12.2.
- Clear then call route: `0x2C642..0x2C6CC`, `0x2C878..0x2C8C8`.
- Prior related reports: `EL19A_SCI1_RAM_CALLBACK_8478_CODE_DATA_OVERLAY_AUDIT_V1_2027-01-02.md`, `EL19A_PATH_B_COUNT_GUARD_AND_FOUR_FLASH_RAM_ENTRYPOINTS_V1_2027-01-02.md`, `EL19A_SCI2_SUB5CF44_AND_FFFF8478_BOUNDARY_V22.md`, and `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §6.12.2–6.12.3.
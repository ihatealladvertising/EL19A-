# FFFF8444 flag initialization, inner-state-3 coupling, and outer-state-6 block dispatch — V4 (2027-01-02)

## Scope and controlling correction

This V4 addendum rechecks the complete caller/state path into `sub_2C2C0` and the `0x36` decoder. It supersedes the 2027-01-01 `CONTROL/WO90391.md` paragraphs that claim `sub_2C164/loc_2C00E` initializes `FFFF8444=0x80` or `sub_31070` reasserts that value. Both claims are contradicted by the pinned instructions. It also qualifies V3's fixed-writer description of the `0x30C86` bit-6 setter: the alternate branch is entered only after bit 7 is already set.

Target: stock `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; pinned annotated listing SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

**Result:** the structural outer-state-6 route into `sub_2C2C0` is real, and `sub_2C2C0` can dispatch `0x36` when inner state `U32[FFFF8440]==3` and `FFFF8444 & 0xC0 == 0xC0`. However, the ordinary fixed-code writer that sets inner state 3 (`0x30BF6`) immediately calls `sub_31070`, which zeros both flag bytes. The state-1 setup routine also zeros both flag bytes; it does not set bit 7. The fixed code therefore does not establish a state-3 + bit7 + bit6 combination through the ordinary path. At least one additional RAM writer/packet-directed write or another unmodeled runtime writer is required to make those conditions coincide.

## 1. `sub_2C00E` initializes FFFF8444/45 to zero

`sub_2C164` branches to `loc_2C00E`. Within `loc_2C00E`:

- `0x2C02C`: bytes `E2 00`, `mov #IVECT1,r2`. The instruction immediate is `0`; in this listing, `IVECT1` is the immediate-zero alias used for RAM/register clearing.
- No instruction between `0x2C02C` and `0x2C076` changes R2.
- `0x2C06E` loads `R6=FFFF8444`.
- `0x2C076`: `mov.b r2,@r6` writes zero to `FFFF8444`.
- `0x2C078` copies R2 (still zero) to R0; `0x2C07A` writes zero to `FFFF8445`.

Thus the state-1/reset path is a **clear** of `FFFF8444/45`, not an initialization of `FFFF8444` to `0x80`. The prior WO90391 description of `sub_2C00E` as the source of bit 7 was wrong.

## 2. `sub_31070` also clears both bytes; it does not reassert bit 7

`sub_31070` converges on the common block beginning at `0x31108` for both `0x34/0x83` and non-`0x83` inputs:

- `0x3110E`: bytes `EB 00`, `mov #IVECT1,r11`, so R11 is zero.
- `0x31112`: calls `sub_5CF44`. Its prologue saves R11 at `0x5CF44`; its epilogue restores R11 at `0x5D0D2`.
- `0x31126`: calls `sub_258A4`; the bounded body of `sub_258A4` does not write R11.
- `0x3112A`: loads `R6=FFFF8444`.
- `0x3112C`: copies R11 (still zero) to R0.
- `0x31130`: writes R0 to `FFFF8445`.
- `0x31132`: writes R11 to `FFFF8444`.

These stores execute after the common `sub_31070` setup path regardless of whether its earlier `0x34/0x83` comparison skips the bulk zero-fill. The flag stores themselves are unconditional on that shared path. Therefore `sub_31070` resets both bytes to zero; it does not restore `FFFF8444=0x80`. This agrees with the write-site table in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §3.1.

## 3. Fixed flag setters and the inner-state-3 writer do not leave the required combination

The direct writer inventory in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §3.1 reduces the two relevant high bits to:

| Flag | Fixed setter | Entry/state condition | Effect on persistence |
|---|---|---|---|
| `FFFF8444.bit7` | `OR #0x80` at `0x30B88` | `sub_30B2C` main path, inner `U32[FFFF8440]==2` | On the branch that promotes inner state to 3, the routine calls `sub_31070`, which clears bit7. On the failure/early-return branches, the inner state remains 2. |
| `FFFF8444.bit6` | `OR #0x40` at `0x30C86` | `sub_30B2C` alternate path | The entry to the alternate path already requires bit7 set. When inner state is 3 or higher, the later `<3` test skips `sub_31070`, so the bit6 set can persist; it does not provide bit7 from a clear state. |

### 3.1 Bit-7 path at `0x30B88`

`sub_30B2C` reads `FFFF8444` at `0x30B2E` and tests bit7 at `0x30B30`. If bit7 is clear, it takes `loc_30B58`; that path checks inner state. Only when inner state equals 2 does it reach `0x30B88` and OR bit7.

After the OR, the routine checks the ROM word comparison at `0x30B8C..0x30B92` and `U8[FFFF1D12+0x36]` at `0x30B94..0x30B9C`. If either check fails, it takes `loc_30BAC` and returns through the response path without writing inner state 3. If the checks pass and the response continuation succeeds, `0x30BF6` writes inner state 3 and `0x30BFA` immediately calls `sub_31070`; the call clears `FFFF8444/45` at `0x31130/0x31132` before returning. Thus the fixed `0x30B88` writer leaves bit7 either with inner state still 2 (early return) or with inner state 3 and the flag cleared (successful path).

### 3.2 Bit-6 path at `0x30C86`

The alternate entry `loc_30C08` is reached from `sub_30B2C` only after the entry test finds bit7 already set. If bit6 is clear, the routine additionally requires the second command byte `FFFF8004==0x83`; otherwise it returns NRC `0x12`. Therefore `0x30C86` can set bit6 from zero, but only while bit7 is already one. It is not a first-setter for the overall `0xC0` mask.

After setting bit6 at `0x30C86`, the routine performs the ROM/RAM word comparison at `0x30C8A..0x30C90` and subsequent flag checks. At `0x30CC6..0x30CCE`, it calls `sub_31070` only when inner `U32[FFFF8440] < 3`. If inner state is already 3, it skips that call and can retain the bit6 set while preserving bit7. This is a conditional retention path, but it presupposes bit7 at entry and inner state 3.

### 3.3 Only fixed writer of inner state 3

The complete `U32[FFFF8440]` writer map in `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §2.1 lists `0x30BF6` as the only writer of value 3. That store is immediately followed by the `sub_31070` call at `0x30BFA`; the call clears both high flag bits. The other writers set values 0, 1, 2, 4, or 5, not 3.

Consequently, the statically identified fixed-code path does not leave `U32[FFFF8440]==3` with both `FFFF8444.bit7` and `.bit6` set. A later `0x30C86` can add bit6 only if bit7 has already been restored/preserved by another source. No fixed-code producer found in this pass supplies the missing state-3 + bit7 combination.

## 4. Exact outer-state route into `sub_2C2C0`

The outer state uses `U32[FFFF821C]`, distinct from inner `U32[FFFF8440]`:

1. In `sub_2B4A4`, the State-4 arm reaches `loc_2B65A` only after its separate E0/E1/E3 status and checksum gates.
2. `0x2B65E` tests `FFFF8444 & 0xC0`. If zero, `BT loc_2B678` is taken and this branch does not promote outer state. If nonzero, the routine reaches `loc_2B662`; the delay-slot `MOV #3,R0` at `0x2B664` feeds the store `U32[FFFF821C]=3` at `0x2B676`.
3. If phase `U32[FFFF8220]==0`, `0x2B686` selects outer State 5 (`R6=5`, store at `0x2B6B8`); the ensuing dispatcher is `sub_2C220` at `0x2B6F8`. Its `0x36` branch is `loc_2CC1C`, not `sub_30D04`.
4. If phase is nonzero, the continuation tests `FFFF8444 & 0xC0` again at `0x2B68A..0x2B690`. When nonzero, it selects `R6=6` at `0x2B6B4` and stores outer State 6 at `0x2B6B8`.
5. The same `sub_2B4A4` invocation then reaches the State-6 arm and calls `sub_2C2C0` at `0x2B718`; its delay slot at `0x2B71A` stores outer State 4.
6. Inside `sub_2C2C0`, the handler for `0x36` reaches `sub_30D04` only when inner `U32[FFFF8440]==3` and both `FFFF8444.bit7` and `.bit6` are set (`0x2C4F8..0x2C51A`).

This closes the outer-state branch mechanics: **outer State 6 is the route into `sub_2C2C0`; outer State 5 is not.** The two state variables and their gates must not be conflated.

## 5. What this means for block-loader reachability

- The outer State-6 route into `sub_2C2C0` is statically present, conditional on the `FFFF8444 & 0xC0` tests and the State-4 status/phase gates.
- A `0x36` message on that route reaches `sub_30D04` only if inner state is 3 and both high bits are set.
- The ordinary state-1/reset path clears the two flag bytes. The fixed inner-state-3 setter calls a routine that clears them again. The bit-6 setter requires bit7 already present.
- A packet-directed `sub_2BDA6` copy can supply an arbitrary destination and has no local destination whitelist; it could in principle write the flag bytes and/or inner state. That capability is static, conditional, and not evidence of a received/accepted frame or live write.
- Other indirect/external/retained-RAM sources are not globally excluded, but no fixed-code-only sequence was established that leaves `U32[FFFF8440]==3` with both flag bits set.

Therefore the block loader is **conditionally dispatchable in the ROM structure**, but its required inner-state/flag coincidence is not supplied by the ordinary fixed writers audited here. The earlier description of a normal state-1 `0x80` initialization and periodic `0x80` reassertion is withdrawn.

## 6. Retained findings and disposition

The V2 arithmetic result remains unchanged: `sub_30D04` checks a base shifted left by two while the decoder writes to `FFFF8478 + index*32`; with cursor 395, index 396 passes the check but writes `FFFFB5F8..FFFFB617`, four bytes beyond the declared end `FFFFB614`. V3's cursor correction also remains: `FFFF844E` is the sequential block cursor; `FFFF8454` is the expected/checksum word.

`0x31196` remains statically unreachable from the only two direct `sub_31070` callers. `0x2C8C6` remains a separate fixed RAM call reached after `sub_2C634` zero-fills `[FFFF8478, FFFFB614)`; no valid staged image is restored before it. No callback-to-`0x4B34` edge is proven.

**Disposition: RECORD_ONLY. Full flash chain remains NO-GO.** No live packet, RAM write, valid executable block image, `0x4B34` invocation, or flash operation is established. Static only; no ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation.

## Source anchors

- `sub_2C00E`: `0x2C02C`, `0x2C06E..0x2C07A`.
- `sub_31070`: `0x3110E`, `0x31112`, `0x31126`, `0x3112A..0x31132`; `sub_5CF44` saves/restores R11 at `0x5CF44`/`0x5D0D2`; `sub_258A4` does not write R11.
- `sub_30B2C` flag entry and bit7 setter: `0x30B2C..0x30B58`, `0x30B80..0x30BFA`.
- `sub_30B2C` alternate bit6 path: `0x30C08..0x30CCE`.
- Inner-state writers: `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §2.1.
- Outer State-4/5/6 transitions: `0x2B65A..0x2B71A`.
- State-6 / inner-state command dispatch: `sub_2C2C0`, `0x2C47E..0x2C51A`.
- Flag read/write census: `EL19A_SECURITY_STATIC_EVIDENCE_MAP.md` §3.1–3.2.
- Prior block arithmetic and cursor reports: `EL19A_FFFF8478_BLOCK_LOADER_AND_CALL_REACHABILITY_AUDIT_V2_2027-01-02.md` and `EL19A_FFFF8478_BLOCK_CURSOR_AND_FLAG_GATE_RECONCILIATION_V3_2027-01-02.md`.
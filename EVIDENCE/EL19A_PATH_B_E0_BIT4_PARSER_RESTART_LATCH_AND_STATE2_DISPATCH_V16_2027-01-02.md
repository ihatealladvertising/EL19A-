# Path-B E0.bit4 parser-reset request, E0.bit2 message-ready latch, and State-2 dispatch — V16 (2027-01-02)

## Scope and disposition

This bounded pass follows the V15 E0.bit4-reader question through the exact byte offsets, direct setters/consumer, RXI parser state path, and outer State-2 dispatcher.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

Disposition: **RECORD_ONLY**. No ROM, calibration, XML/XDF/A2L, tooling, ECU state, or hardware was changed. No live interrupt, receive, parser, or outer-state transition is claimed.

## 1. Byte identity and the direct E0.bit4 reader

The Path-B status bytes are adjacent but distinct:

- E0 = `FFFF82E0`
- E1 = `FFFF82E1`
- E2 = `FFFF82E2`
- E3 = `FFFF82E3`

The direct E0-byte bit-4 test identified in the bounded `FFFF82E0` reference/mask audit is in `sub_2B9A4`:
- `0x2B9AE` loads R7=`FFFF82E0`.
- `0x2B9B2` reads E0 into R2.
- `0x2B9D0` tests `#0x10` against the E0 value.

Do not conflate it with two nearby bit-4 tests:
- `0x2BA3E` reads `@(2,R7)` with R7=`FFFF82E0`: **E2.bit4**, not E0.bit4.
- `0x2C152` reads `@(2,GBR)` with GBR=`FFFF82E0`: also **E2.bit4**.

A superficially similar indexed setter at `0x2BFCA` is not an E0.bit4 writer: GBR is `FFFF8220`, the index is `0xC1`, and the effective target is `FFFF82E1` (E1.bit4).

## 2. One-shot parser-reset behavior

`sub_2B9A4` is called from the shared SCI1 ERI1/RXI1 path at `0x2B86C`, after the ISR's gates:
- phase `U32[FFFF8220]` is not 2;
- the byte at `FFFF8212` is not 6;
- E3.bit3 is clear and E3.bit0 is set.

Its E0 branch sequence is:

1. `TST #0x80,R0` at `0x2B9C6` tests E0.bit7; `BT loc_2B9CE` at `0x2B9C8` is taken when bit7 is clear. When E0.bit7 is set, execution instead stores internal parser state 4 to `U32[FFFF8218]` at `0x2B9DC`.
2. On the E0.bit7-clear path, `TST #0x10,R0` at `0x2B9D0` tests E0.bit4; `BT loc_2B9DE` at `0x2B9D2` is taken when bit4 is clear.
3. If E0.bit7 is clear **and** E0.bit4 is set, the branch is not taken. The code:
   - clears E0.bit4 with `AND #0xEF` and stores E0 at `0x2B9D6`;
   - writes zero to parser cursor/index byte `FFFF8109` at `0x2B9DA`;
   - stores zero to parser internal longword `U32[FFFF8218]` at `0x2B9DC`.
4. `0x2B9DE` reloads `U32[FFFF8218]`. The zeroed path falls through to the normal parser receive path rather than the nonzero internal-state branch at `loc_2BA68`.

Thus E0.bit4 behaves as a **one-shot receive-parser reinitialization request**: on the E0.bit7-clear path, the RXI parser consumes it, clears the flag, resets `FFFF8109`, and zeroes `FFFF8218`. When E0.bit7 is set, the parser instead selects its internal state-4 path and does not consume E0.bit4 at this branch.

E0.bit7 is produced by `sub_2B88A`: it tests SCI1 SSR1 with mask `0x38`; a nonzero masked status sets E0.bit7 at `0x2B89C–0x2B89E`, while the no-error branch clears E0.bit7 at `0x2B8E4–0x2B8E6`. This supports describing E0.bit7 as the software mirror of the relevant SCI1 error-status group. The live physical cause of any individual status event remains unobserved.

## 3. All identified E0.bit4 setters

The bounded direct-writer audit identifies four E0.bit4 setters:

| ROM address | Owner / condition | Effective action |
|---|---|---|
| `0x2B5A0` | `sub_2B4A4` outer-State-4 recovery path after `sub_2CFB8`; requires E0.bit5 clear, E1.bit6 clear, E1.bit4 clear, and E1.bit7 set | Clears E1.bit7, sets E0.bit4, then calls `sub_2C0EA` |
| `0x2B64C` | Outer-State-4 checksum-failure recovery after `sub_2BD18` returns zero at `0x2B620` and `BT loc_2B646` is taken | Sets E0.bit4, then calls `sub_2C0EA` |
| `0x2C036` | `sub_2C164 → loc_2C00E`, the later outer-State-1 setup | GBR=`FFFF82D4`, index `0x0C`; effective target `FFFF82E0`; sets E0.bit4 |
| `0x2C1FE–0x2C202` | `INT_SCI1_TEI1 → sub_2C1E8`, only when phase `U32[FFFF8220]` is nonzero at `0x2BBEA–0x2BBF0` | Sets SCR1 RIE+RE with `OR #0x50`, sets E0.bit4, then calls `sub_2C0EA` |

The `0x2B64C` checksum-failure setter is part of the **outer-State-4** subpath, not the outer-State-2 admission branch.

`sub_2C0EA` clears E0.bit2 and E0.bit3 with `AND.B #0xF3` at `0x2C0F2`; it does not clear E0.bit4. The reset request therefore remains pending for the parser consumer.

The indexed operation at `0x2BFCA` is expressly excluded from this set: its computed destination is `FFFF82E1`, not E0. The two E2.bit4 tests in §1 are likewise separate flags.

## 4. E0.bit2 is the message-ready latch used by outer State 2

The receive parser has a distinct completion indication:

- In the internal parser-state-3 arm, `0x2BB0E` compares the internal state with 3.
- That arm reads the current SCI1 receive byte at `0x2BB16`, loads E0 at `0x2BB1A`, and ORs `0x04` at `0x2BB1C`; the delay-slot store at `0x2BB20` commits **E0.bit2 SET**.

This is separate from E0.bit4. E0.bit2 is the parser/message-ready indication consumed by the outer State-2 dispatcher.

The outer State-2 route in `sub_2B4A4` requires, in order:

1. `U32[FFFF821C] == 2` at `0x2B4AE–0x2B4B2`.
2. The mask `0xA0` in E1 (byte `FFFF82E1`) must be clear; if either masked bit is set, the branch exits through `loc_2B562`.
3. E0.bit2 must be set. `TST #4` at `0x2B4C0` followed by `BF loc_2B4C8` enters the phase/dispatch path for bit2 SET; bit2 CLEAR exits.
4. Phase `U32[FFFF8220]` must be 0, 1, or 3. Phase 0 takes the initial branch; phases 1 and 3 take the alternate branch; other values exit.
5. Both phase families invoke `sub_2BD18`, whose routine sums the segmented receive-buffer bytes using the lengths in `FFFF8105..FFFF8107` and compares the result against the checksum byte at `FFFF8104`. Its return is 1 for equality and 0 for mismatch (`CMP/EQ` at `0x2BD6E`, `MOVT R0` in the RTS delay slot at `0x2BD72`).
6. The phase-0 arm accepts header selectors `0x10`, `0x11`, or `0x01), and requires E2=`0xFD` plus E3=`0x81` before storing outer State 3.
7. The phase-1/3 arm accepts selector `0x10`, or `0xFE` with E1.bit6 set, and requires E3=`0x81` before the State-3 handoff. Failed selector/header checks return to outer State 0 and clear E0.bit5 on the `loc_2B552` path.

E0.bit4 is not tested by this outer State-2 admission sequence. It is consumed by the RX parser reset logic in §2. Some recovery paths call `sub_2C0EA`, which clears the message-ready E0.bit2 / E0.bit3 flags without affecting E0.bit4.

## 5. Functional interpretation and confidence boundary

The target-side behavior supports these working descriptions:

- **E0.bit4:** one-shot SCI1 receive-parser reinitialization request. It is armed by outer-State-1 setup, by the nonzero-phase TEI re-arm path, and by two outer-State-4 recovery branches; the parser consumes it on its E0.bit7-clear path by resetting `FFFF8109` and `FFFF8218`.
- **E0.bit7:** software reflection of the relevant SCI1 SSR1 error group (`SSR1 & 0x38`) used to steer the parser into its alternate internal state.
- **E0.bit2:** parser/message-ready latch set by the internal state-3 receive-parser arm and required by the outer State-2 dispatch.

These are behavioral descriptions, not recovered Nissan symbol names. E0.bit4 should not be labelled as the parser ingress-enable gate; that would collapse two distinct controls.

## 6. Source anchors

Pinned listing windows:
- `0x2B4A4–0x2B678`: outer State-2 and State-4 branches, E0.bit4 recovery setters, and State-3 / reset outcomes.
- `0x2B88A–0x2B8E8`: SSR1 `0x38` / E0.bit7 set-clear logic.
- `0x2B9A4–0x2BB20`: RXI parser's E0.bit7/E0.bit4 restart gate, cursor reset, internal state, and E0.bit2 completion setter.
- `0x2BBCC–0x2BC6A`: SCI1 TEI handler and nonzero-phase call to `sub_2C1E8`.
- `0x2BD18–0x2BD72`: segmented receive-buffer checksum routine and return polarity.
- `0x2C00E–0x2C0E8`: State-1 setup and E0.bit4 initializer.
- `0x2C0EA–0x2C108`: E0.bit2/bit3 clear helper.
- `0x2C1E8–0x2C202`: TEI RIE+RE and E0.bit4 re-arm helper.
- `0x2BFCA`: indexed E1.bit4 write, explicitly not E0.bit4.

Instruction polarity follows Renesas, *SH-1/SH-2/SH-DSP Software Manual*, Rev. 5.00, REJ09B0171-0500O: TST sets T when the AND result is zero; BT branches for T=1 and BF for T=0. The official manual reference is recorded in V14 and WO90391.

## 7. Next discriminator

The E0.bit4 role and E0.bit2 State-2 admission gate are now closed at the bounded direct-code level. The next useful static pass is the exact State-3 consumer chain after the outer-state store at `0x2B502` / `0x2B662`: identify which State-3 path consumes the validated header/buffer and whether it reaches the known copy/service-selector paths. Preserve the separate phase-0 and phase-1/3 routes.

**Final disposition: RECORD_ONLY.** No received frame, checksum pass/fail, TEI event, parser reset, or outer-state transition is observed. Full flash chain remains **NO-GO**.

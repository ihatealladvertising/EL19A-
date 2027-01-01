> **Superseded:** this V1 contains interim conclusions that were corrected after the startup RAM-init and State-5 transition were traced. Use [V2](EL19A_FFFF8566_WRITER_REACHABILITY_AND_SCI1_INGRESS_GATES_V2_2026-12-31.md) as the controlling report. In particular, the State-6 fill does not clear parser-state RAM, and ordinary selector-0x34 reachability has not been established.

# FFFF8566 Writer Reachability and SCI1 Ingress Gate Reconciliation V1

**Date:** 2026-12-31  
**Target:** stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Scope:** read-only static analysis of the pinned target listing and RAM byte/bit xref. No ROM, calibration, XML, XDF, or A2L content changed.

## 1. Executive result

The three conditional writers of `FFFF8566` remain valid, but their reachability is now better bounded:

1. State-6 command `0x80/0x08` is a broad communication/parser reinitialization. Its gate `FFFF860D.bit5` is actively updated by an ordinary `sub_20DCE` scheduler callback. The callback sets bit5 for selected state classes 2, 3, and 4, and clears it for the other selected classes. The full zero-fill is entered when bit5 is clear.
2. The full zero-fill resets the SCI1 parser state region, including `FFFF8212`, `FFFF821C`, `FFFF8220`, and `FFFF82E3`. Those locations are therefore zeroed before the routine configures SCI1 receive.
3. **Correct RXI1 polarity:** the parser is called only when `U32[FFFF8220] != 2`, `U8[FFFF8212] != 6`, and **both** `FFFF82E3.bit3` and `FFFF82E3.bit0` are clear. Earlier notes that described those E3 bits as needing to be set were wrong.
4. E3.bit3 setters in `sub_2B792`, `sub_2DE1C`, and State-6 `0xA0` handling set an inhibit/skip bit. They do not enable RX parsing. `sub_2B88A` has qualified bit0-clear paths; no ordinary direct bit0 setter was identified in the audited direct-reference paths.
5. The parser reset leaves E3 bits 3/0 and the other RXI1 gates at permissive zero values. Thus the State-5 `0x34` packet-copy route is structurally reachable in the firmware state machine. No accepted frame, actual `FFFF8566` destination, or live execution has been observed.

Do not assign physical engineering meaning or units to `FFFF8566`. These findings establish code paths and gates, not a sensor/knock interpretation.

## 2. State-6 `0x80/0x08`: gate polarity and runtime producer

The State-6 dispatcher `sub_2C2C0` reaches `loc_2C634` for `U8[FFFF8003] == 0x80` and `U8[FFFF8004] == 0x08`.

At `0x2C640–0x2C644`, the code reads `U8[FFFF860D]`, executes `TST #0x20`, then `BT loc_2C652`. Under SH-2 TST/BT semantics, the branch to the full setup block is taken when the masked result is zero: **bit5 clear enters the full block; bit5 set takes the short response path.**

`update_state_2F14_and_status_bits` is in the `sub_20DCE` callback table at ROM cell `0x21884`. The table starts at `0x2187C`, making this callback slot 3 (one-based). It reads the selected state in `U32[FFFF2F14]` and other status inputs, snapshots `U8[FFFF860D]`, then:
- For selected state classes R4 = 2, 3, or 4, ORs `0x20` and writes `FFFF860D` at PC `0x248B2`.
- For other selected classes, ANDs with `0xDF` and writes `FFFF860D` at PC `0x248A6`.

Other fixed-base writers in `sub_B119A` and `sub_B12A6` affect other bits and do not replace this callback's bit5 set/clear behavior.

**Disposition:** bit5 is an ordinary scheduler-maintained state bit, not an unproduced or permanently-clear flag. The full reset branch depends on the computed state class. The actual external invocation of `0x80/0x08` remains unobserved.

## 3. Full setup zero-fill and parser reset

The full branch uses start literal `off_13B00` = `FFFF8478`, end-exclusive literal `off_13B1C` = `FFFFB614`, and R6=0. The store loop at `0x2C690–0x2C698` performs U32 zero stores at four-byte increments over **`[FFFF8478, FFFFB614)`**.

The interval includes:
- `FFFF8212` — RXI1 skip-state byte;
- `FFFF821C` — outer parser/state-machine word;
- `FFFF8220` — RXI1 phase/state word;
- `FFFF82E3` — RXI1 bit3/bit0 gates;
- `FFFF860D` — the state byte whose bit5 was tested before entry.

The longword covering `FFFF82E3` zeros it. The fill also clears the parser state words and `FFFF8212`, and resets `FFFF860D` after its bit5 value selected the branch.

After the fill, `loc_2C652` configures peripheral state and `sub_2C74E` performs SCI1 receive setup. The temporary SCI1 `RE/RIE` enable occurs at `0x2C7A2` and is cleared at `0x2C81C`. This sequence is consistent with communication/parser reinitialization; it does not prove a subsequent external frame is received or accepted.

The separate fill interval `[FFFF1000, FFFF3B86)` remains distinct and does not cover `FFFF8566`.

## 4. SCI1 RXI1 gate: corrected polarity

`INT_SCI1_RXI1` at `0x2B82C` first calls `sub_2B88A`, then applies:

| Field | Instruction test | Parser proceeds when |
|---|---|---|
| `U32[FFFF8220]` | compare equal to 2 at `0x2B844–0x2B850` | value is not 2 |
| `U8[FFFF8212]` | compare equal to 6 at `0x2B856–0x2B85A` | value is not 6 |
| `FFFF82E3.bit3` | `TST #8` / `BF/S` at `0x2B860–0x2B862` | bit is clear |
| `FFFF82E3.bit0` | `TST #1` / `BF` at `0x2B868–0x2B86A` | bit is clear |

If all conditions pass, the ISR calls `sub_2B9A4` at `0x2B86C`. The listing contains one direct callsite for `sub_2B9A4`, in this RXI1 ISR.

TST sets T when the masked bit is zero; BF/BF-S branches away when T is zero (bit set). The parser therefore requires **E3 bits 3 and 0 clear**, not set.

## 5. E3 bit writers: inhibit paths, not enable paths

### Bit3

`sub_2B792` reads E3 at `0x2B79E`. With R4=0, its `AND #0xF7` store at `0x2B7B0` clears bit3. With nonzero R4, its alternate branch can OR `0x08` and store E3 at `0x2B7EA` when bit3 is not already set. That sets the ISR skip bit and inhibits parsing while bit3 remains set.

Relevant callers include:
- `sub_2D104` in the State-6 `0xA0` path. At `0x2D2A0–0x2D2A8`, its call is conditional on `FFFF34B2.bit5` being clear and passes R4=`0xA0`.
- `sub_2DE1C`, reached from the State-6 `0x09` handler, with conditional E3 bit3 setters/clearers at `0x2E3A8`, `0x2E470`, and `0x2E4C2`.

These are control/service-state paths that can assert the inhibit bit.

### Bit0 and other writes

`sub_2B88A` is called at RXI1 entry. In qualified SCI-status/port-direction branches it clears E3.bit0 with indexed `AND.B #0xFE` at `0x2B8B4` and `0x2B8D6`. No direct ordinary software 0-to-1 setter for bit0 was found in the audited fixed/direct references. This does not make the parser unreachable because the State-6 zero-fill initializes E3 to zero, the permissive value.

Other direct writes: `sub_2B4A4` at `0x2B614` clears E3.bit6 and preserves bits0/3; `sub_2C004` applies masks `0x7F`, `0xBF`, `0xDF`, `0xEF`, `0xF7` (no set of bit0/bit3); `sub_30688` sets bit6. The earlier work-order statement that no bit3 setter existed is superseded: setters exist, but set the ISR skip/inhibit bit.

## 6. Other parser state fields and State-5 dispatch

- `FFFF8212` is an independent byte gate, not part of `FFFF821C`. RXI1 skips parsing when it equals 6. Multiple handlers write it; the State-6 `0x85` branch in `sub_2D104` can assign 6 under its lookup threshold. Do not promote a single semantic label.
- `FFFF821C` is the outer state word used by `sub_2B4A4`; it participates in selecting parser dispatch state 5 or 6 and is not the RXI1 byte gate.
- `FFFF8220` is a separate U32 phase/state field. RXI1 diverts when it equals 2. In `sub_2B4A4`, the state-3 path with `FFFF8220 == 0` can select State 5; `sub_2BEAC` and other state routines also update it.
- In State 5, `sub_2B4A4` calls `sub_2C220` at `0x2B6F6`; the command-`0x34` handler reaches `sub_2C574` and packet-directed `sub_2BDA6`. The separate State-6 dispatcher reaches `sub_2C2C0` at `0x2B716`.

These are protocol/control state fields, not established cryptographic authorization or a destination whitelist.

## 7. Relation to the three FFFF8566 writers

1. State-6 `0x80/0x08`: broad conditional zero-fill covering `FFFF8566`; now characterized as a runtime-state-gated communication/parser reinitialization.
2. State-5 `0x34`: packet-supplied destination pointer at `FFFF8005..FFFF8008`, count at `FFFF8009`, payload at `FFFF800A`; no local destination range check in the copy helper.
3. Registered service `0x74`: CRC/descriptor-based copy bounded to `[FFFF8500, FFFFBD00)`, which includes `FFFF8566`.

The parser reset makes the State-5 route structurally reachable. It does not establish an accepted external frame targeting `FFFF8566`, or that a packet writer is exercised on a particular vehicle.

## 8. Limits and disposition

Still unobserved: an actual external `0x80/0x08`, `0x34`, or `0x74` transaction; an accepted command-0x34 destination equal to `FFFF8566`; live execution of the fill or pointer-directed copy; any continuous normal engine-control producer for `FFFF8566`; or physical units/meaning.

**Disposition:** keep `FFFF8566` raw; retain all three conditional writer paths; correct RXI1 polarity and treat E3.bit3 as an inhibit/skip bit. `WO90391` remains OPEN/P1.

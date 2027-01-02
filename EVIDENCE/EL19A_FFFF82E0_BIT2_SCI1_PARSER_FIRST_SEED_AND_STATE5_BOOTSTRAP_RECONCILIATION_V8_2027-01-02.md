# FFFF82E0.bit2 SCI1 parser first-seed and State-5 bootstrap reconciliation — V8 (2027-01-02)

## Executive correction

This V8 report supersedes the V6 conclusion that the selected-boot Path-B flow has a fixed-ROM bootstrap barrier because no fixed-code writer can set `FFFF82E0.bit2`. That conclusion missed a direct byte-store sequence inside `sub_2B9A4`, the SCI1 receive parser.

**Confirmed static setter:** `0x2BB20` writes the byte at `FFFF82E0` after ORing bit `0x04`. The write is the delay-slot instruction of `BF/S loc_2BB38` at `0x2BB1E`, so it executes on either branch outcome once the parser has entered its state-3 arm. The state-3 arm is selected when `U32[FFFF8218] == 3`.

The parser itself can set that internal state to 3: when the parser's computed remainder byte `U8[FFFF8107]` is zero, `0x2BADA..0x2BB0C` branches to `loc_2BB0A`; its delay slot loads `R0=3`, and `0x2BB3A` stores that value to `U32[FFFF8218]`. On a subsequent parser invocation, state 3 reaches `0x2BB20` and sets E0.bit2.

This gives a fixed-ROM first-seed path before outer State 5. It removes the V6 fixed-code bootstrap-barrier conclusion. It remains static only: no SCI1 byte stream, receive interrupt, parser-state transition, accepted diagnostic message, or live E0.bit2 store was observed.

Target ROM: stock `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Selected-boot initial state and ordinary SCI1 enable

Selected f501 boot follows `Poweron_Reset -> VBR=0x20004 -> TRAPA #0x3E -> INT_TRAPA62`. `INT_TRAPA62` calls `sub_24C70` at `0x25062` before the recurring scheduler starts. `sub_24C70` zero-fills `[FFFF8000, FFFF8474)` in longword increments.

This initializes, among other Path-B fields:

- `U32[FFFF821C]` outer dispatch state = 0;
- `U32[FFFF8220]` phase = 0;
- `U32[FFFF8218]` SCI1 parser segment-state word = 0;
- `U8[FFFF8212]` parser gate = 0;
- `FFFF82E0..FFFF82E3` = 0, including E0.bit2 and E3.bit3/bit0.

The normal outer-state setup is then structurally available:

1. In `sub_2B4A4`, the state-0 path at `0x2B6DA..0x2B6EE` tests `FFFF82E0.bit5`. With the selected-boot zero value, it calls `sub_2C18A` at `0x2B6E8` and stores outer state 1 at `0x2B70E`.
2. On the following state-1 pass, `0x2B66E..0x2B670` calls `sub_2C164`; its `OR #0x70` at `0x2C168` is stored to SCI1 SCR1 at `0x2C16C`. This enables the SCI1 RIE/TE/RE bits.
3. `sub_2C164` then branches to `loc_2C00E`. The setup clears the parser inhibit bits and resets the Path-B service flags; it stores zero to `FFFF8444/45` rather than setting a security flag. `sub_2B4A4` stores outer state 2 at `0x2B676`.

Therefore, after the state-1 setup, the SCI1 receive/error vector can reach the parser without first entering outer State 5, subject to the ISR gates below. The hardware receive event and an actual incoming byte stream are not observed.

## 2. SCI1 RXI1 parser-entry gates

The active SCI1 ERI1 and RXI1 vector slots both point to `INT_SCI1_RXI1` at `0x2B82C`. The handler first calls `sub_2B88A` at `0x2B83E`; that is the separate FER/PCDR-conditioned E0.bit6 setter documented in the existing V3 first-seed report.

After that helper, the parser gate is:

- `U32[FFFF8220] != 2` (`0x2B842..0x2B850`);
- `U8[FFFF8212] != 6` (`0x2B854..0x2B85A`);
- `FFFF82E3.bit3 == 0` (`TST #8` at `0x2B860`, `BF/S` at `0x2B862` exits when the bit is set);
- `FFFF82E3.bit0 == 0` (`TST #1` at `0x2B868`, `BF` at `0x2B86A` exits when the bit is set).

When these conditions pass, `INT_SCI1_RXI1` calls `sub_2B9A4` at `0x2B86C`. The selected-boot initializer starts phase 0, `FFFF8212=0`, and both E3 bits clear; state-1 setup preserves the permissive E3-bit condition. Thus the fixed parser-entry gates are compatible with the selected startup sequence. Runtime SCI status and interrupt ordering remain unobserved.

## 3. Parser-internal state 0 → state 3

`sub_2B9A4` sets GBR to `FFFF8104`, loads `R7=FFFF82E0`, and examines the parser state at `U32[FFFF8218]` through the `dword_8218` access at `0x2B9DE`. With the selected-boot value zero, it enters the initial state-0 receive-processing branch.

The parser uses these relevant fields:

| Field | Observed role in this parser path |
|---|---|
| `U32[FFFF8218]` | Internal receive-segment state; dispatched as values 0–4 in `sub_2B9A4` |
| `U8[FFFF8109]` | Current receive-buffer index / parser cursor |
| `U8[FFFF8105]` | Header/segment-length state used in the parser comparisons |
| `U8[FFFF8106]` | Chosen header width (`R6` in the parser branch) |
| `U8[FFFF8108]` | Header-derived low-six-bit count/value |
| `U8[FFFF8107]` | Byte-width remainder `U8[FFFF8108] - R6` |

The header-width selection is visible at `0x2BA8E..0x2BACC`. In phase 0, the ordinary one-byte-header route selects `R6=1` at `0x2BABE..0x2BAC0`; special cases can select a different width. The code stores the arithmetic result in `U8[FFFF8107]` at `0x2BACC`.

When the receive/parser state path reaches `0x2BADA`, it tests `U8[FFFF8107]` at `0x2BADC`. If the byte is zero, `BT loc_2BB0A` is taken; its branch delay slot at `0x2BB0C` executes `MOV #3,R0`. The branch reaches `0x2BB3A`, which stores that value to `U32[FFFF8218]`. Thus the parser itself can establish internal segment state 3 from its computed zero-remainder condition.

This is the required predecessor for the E0.bit2 setter. It is not an external software-supplied RAM state and does not require the outer State-5 packet-copy helper.

## 4. Parser-internal state 3 sets FFFF82E0.bit2

On a subsequent `sub_2B9A4` invocation:

1. `0x2B9DE` loads `U32[FFFF8218]`; a nonzero value branches to the state dispatcher at `0x2BA68`.
2. The comparisons at `0x2BA6A` and `0x2BAE4` route value 3 to `loc_2BB0E`.
3. `0x2BB0E` confirms `R0==3` and falls through to `0x2BB12`.
4. `0x2BB1A` reads the byte at `FFFF82E0`; `0x2BB1C` ORs immediate `0x04` into it.
5. `0x2BB1E` is `BF/S loc_2BB38`; its delay-slot instruction at `0x2BB20` is `MOV.B R0,@R7`, with `R7=FFFF82E0`. The delay slot executes irrespective of whether the conditional branch is taken, so the byte write sets E0.bit2 on this parser state-3 path.
6. The common continuation sets `R0=4` at `0x2BB38` and stores `U32[FFFF8218]=4` at `0x2BB3A`. This consumes the parser state-3 condition and advances the parser to its next state.

**Effective write:** `U8[FFFF82E0] := U8[FFFF82E0] | 0x04`. This is the previously missing fixed-ROM first-setter for E0.bit2. It is separate from the `sub_2B88A` E0.bit6 setter at `0x2B8B8` and from the packet-directed `sub_2BDA6` copy primitive.

## 5. Consequence for outer-State-2 → State-3 admission

The outer state machine in `sub_2B4A4` checks E0.bit2 at `0x2B4BE..0x2B4C2`: `TST #4` followed by `BF loc_2B4C8` means a clear bit takes the branch around the longer promotion path, while a set bit enters the phase/checksum/header tests.

Once the parser has set E0.bit2, the existing phase-zero route can proceed through:

- phase `U32[FFFF8220]==0`;
- segmented checksum pass via `sub_2BD18`;
- `FFFF8001` in `{0x10,0x11,0x01}`;
- `FFFF8002==0xFD`;
- `FFFF8003==0x81`;

and store outer state 3 at `0x2B504`. The State-3 continuation can then select outer State 5 in phase zero, subject to the separate gates at `0x2B68A..0x2B6B4`. This is the normal fixed-ROM progression route previously considered blocked by the missing E0.bit2 seed.

This does **not** establish that a real byte stream satisfies the parser remainder condition, checksum, header, and later state checks. It establishes that the fixed ROM contains a coherent pre-State-5 mechanism to set the prerequisite.

## 6. Corrections to V6 and V7

- **V6 bootstrap-barrier conclusion is superseded.** Its selected-boot initialization, outer-state gate, and State-5 packet-copy caller analysis remain useful, but its statement that no fixed-code first setter exists is false because `sub_2B9A4@0x2BB20` sets E0.bit2.
- **V7 indexed-RMW result remains narrowly correct.** The unresolved xref rows with GBR base `FFFF82E0` do not contain an indexed RMW that sets bit2; `sub_2C0EA@0x2C0F2` clears bits2/3. V7 did not cover this separate direct-byte store (`MOV.B R0,@R7`) and must not be read as a complete first-seed census.
- The two `sub_2BDA6` call sites and their State-5 ancestry remain as V5 documented. They are later arbitrary-destination copy capabilities, not the necessary first source of E0.bit2.
- The V2 `sub_30D04` bounds-check arithmetic defect and V3 `FFFF844E` block-cursor correction are unaffected.
- The `0x31196` call remains statically unreachable from the only two direct callers of `sub_31070`; `0x2C8C6` remains a separate RAM call after the full setup clear. Neither establishes a path to flash helper `0x4B34`.

## 7. Limits and disposition

**Resolved statically:** selected boot initializes the parser state; outer-state setup enables SCI1 receive/error interrupts; the RXI1 parser can run under the zeroed phase/E3 gates; parser state 3 is set when `U8[FFFF8107]==0`; and parser state 3 sets `FFFF82E0.bit2` at `0x2BB20` before advancing to state 4.

**Still unobserved:** actual SCI1 receive/error interrupt, byte stream, parser state progression, zero-remainder event, E0.bit2 transition, passing checksum/header/state-3 continuation, packet acceptance, any valid RAM callback image, vector installation, dynamic invocation of `0x4B34`, or flash operation.

**Disposition: RECORD_ONLY.** The fixed-ROM bootstrap barrier asserted in V6 is withdrawn; Path-B first-entry progression is now statically coherent through the SCI1 parser. Full flash chain remains NO-GO because session acceptance, executable RAM contents, flash-helper entry and the required RAM code dependencies remain unproven. No ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation was performed.

## Source anchors

- Selected Path-B boot clear: `INT_TRAPA62@0x25062`; `sub_24C70@0x24D2C..0x24D40`.
- Outer state 0 → 1: `sub_2B4A4@0x2B6DA..0x2B70E`; outer state 1 → 2: `0x2B66A..0x2B676`.
- SCI1 receive enable: `sub_2C164@0x2C164..0x2C16C`; `loc_2C00E@0x2C00E..0x2C086`.
- RXI1 parser gate: `INT_SCI1_RXI1@0x2B82C..0x2B886`; parser call `0x2B86C`.
- Parser state 0 and transition: `sub_2B9A4@0x2B9A4..0x2BACC`; zero-remainder branch `0x2BADA..0x2BB0C`.
- Parser state 3 and E0.bit2 store: `0x2BB0E..0x2BB3A`; `OR #4` at `0x2BB1C`, delay-slot store at `0x2BB20`.
- Outer-State-2 E0.bit2 gate and normal header/checksum transition: `sub_2B4A4@0x2B4BE..0x2B504`.
- Earlier V6/V7 reports: `EL19A_PATHB_OUTER_STATE5_BOOTSTRAP_GATE_AND_PACKET_COPY_CYCLE_V6_2027-01-02.md` and `EL19A_FFFF82E0_BIT2_INDEXED_RMW_AND_FIRST_SEED_AUDIT_V7_2027-01-02.md`.
# SCI1 RIE early bootstrap through sub_2BEAC progression 0 — V11 (2027-01-02)

## Executive correction

This V11 report supersedes the RIE-mask and power-on-bootstrap conclusions in V9 and V10. The SH7058 Rev.3 SCR bit layout was correctly identified in those reports, but the effect of mask `0x50` was calculated incorrectly.

On SH7058, SCR bits are: bit 6 RIE (`0x40`), bit 5 TE (`0x20`), bit 4 RE (`0x10`). Therefore:

- `OR #0x50` sets **RIE + RE**, not TE + RE.
- `OR #0x70` sets **RIE + TE + RE**.

`sub_2BEAC` contains an early `OR #0x50` on its progression-0 path. This executes before the routine returns to the outer-state dispatcher and does not depend on E0.bit5, E0.bit6, or outer State 1. It is reached through `loc_2B380`, which is callback index 41 in the ATU31 62-entry group. The progression-0 branch requires `U32[FFFF8224]==0` and `PCDR_W.bit1` set; when that gate passes, it sets SCR1.RIE and RE, then stores progression 1.

This removes the fixed-ROM RIE bootstrap loop asserted in V9/V10. The clean power-on reset fact from the Renesas manual remains correct: SCR starts at zero. The newly identified scheduler path can later set RIE, subject to its timer/callback and PCDR input gates. No actual tenth interrupt, PCDR sample, SCR1 write, or SCI1 receive interrupt has been observed.

Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Pinned listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Hardware bit definition and the mask correction

The Renesas SH7058 Rev.3 Hardware Manual, §15.2.6 (printed page 472), defines SCR bit 6 as RIE, bit 5 as TE, and bit 4 as RE. It also states SCR initializes to `H'00` on power-on reset / hardware standby, but is not initialized by manual reset / software standby. RIE=0 disables RXI and ERI requests; RIE=1 enables them. SCR1 is at `FFFFF00A`.

Thus the byte masks used by the target have these effects:

| Mask | Bits set | Functional effect |
|---:|---|---|
| `0x50` | bit 6 + bit 4 | RIE + RE; enables RXI/ERI requests and receiver |
| `0x70` | bit 6 + bit 5 + bit 4 | RIE + TE + RE; enables RXI/ERI requests, transmitter and receiver |
| `0x10` | bit 4 | RE only |
| `0x20` | bit 5 | TE only |
| `0x84` | bit 7 + bit 2 | TIE + TEIE; does not set RIE |

V9/V10's rows assigning `OR #0x50` to TE/RE only are wrong. This also means the statement that `sub_2C164@0x2C168` was the only fixed RIE setter is wrong.

## 2. Progression-0 RIE setter in sub_2BEAC

`sub_2BEAC` establishes `GBR=FFFF8220` at `0x2BEB0` and reads `U32[FFFF8224]` at `0x2BEB4`.

When the progression word is zero:

1. `0x2BEB6` executes `TST R0,R0`; the `BF/S loc_2BED4` at `0x2BEB8` branches away only when the progression word is nonzero. Zero therefore enters the progression-0 path.
2. `0x2BEBC` loads the `PCIOR_W` base `FFFFF73A`.
3. `0x2BEBE` reads `U16[FFFFF73E]` (`PCIOR_W+4`, the target's PCDR_W register).
4. `0x2BEC2` executes `TST #2,R0`; `BF loc_2BECA` at `0x2BEC4` enters the SCR write path when PCDR_W.bit1 is **set**. If bit1 is clear, the branch is not taken and the routine returns through `loc_2BFE0` without enabling RIE.
5. `0x2BECA` loads the SCR1 base `FFFFF008` into R6; `0x2BECC` reads SCR1 at `FFFFF00A`.
6. `0x2BECE` executes `OR #0x50,R0`, setting RIE and RE.
7. `0x2BED0` branches to `loc_2BFDA`; its delay slot `0x2BED2` stores the updated byte to SCR1 (`FFFFF00A`).
8. `0x2BFDA..0x2BFDE` commits `U32[FFFF8224]=1`.

This is an explicit fixed-ROM RIE setter in the first progression state. It precedes the E0.bit6 and E0.bit5 gates used by later progression states.

## 3. Timer/callback ancestry: loc_2B380

`loc_2B380` is the 42nd pointer slot in one-based terminology / index 41 in the 62-entry `off_21760` callback table; the ROM pointer at `0x21804` is `0x0002B380`.

The ATU31 first-slot audit establishes:

- Selected boot initializes the ATU31 callback counters from ROM block `0x16CD0` into `[FFFFB61C, FFFFBA64)` through `sub_24EA8`.
- The `+0x0E` counter starts at zero and reaches threshold `0x000A` on the tenth actual `INT_ATU31_IMI3A` handler execution; that sets `FFFF8641.bit4` and bit0 and resets the counter.
- Once the pending callback groups are drained in their fixed order, the bit4 group walks the 62-entry table and reaches entry index 41 at ROM `0x21804`, `loc_2B380`.
- This gives the earliest static eligibility for the `loc_2B380` callback on the tenth actual ATU31 handler entry, assuming no intervening reset/write of the counter/status.

At `loc_2B380`:

- `0x2B39A` masks and sets the SR interrupt level to 7.
- `0x2B39E` calls `sub_2BEAC`.
- `0x2B3A2` then calls `sub_2B414`.
- Only after those calls does it read `U32[FFFF8220]` at `0x2B3E0` and choose `sub_3188C` for phase 2 or `sub_2B4A4` for other phases.

Thus the progression-0 RIE setter is upstream of the outer-state dispatcher in this scheduler callback. It is not dependent on `sub_2C164`, outer State 1, or a State-5 packet-copy call.

## 4. Follow-on progression after RIE is enabled

The later `sub_2BEAC` progression states remain as previously traced:

- **Progression 1:** when `U32[FFFF8224]==1`, the helper checks `FFFF82E0.bit6` at `0x2BEDA..0x2BEDE`. If set, it clears bit6 at `0x2BEE8..0x2BEEA`, performs setup/status work, clears the counter byte `FFFF82E5`, and commits progression 2 at `0x2BFDE`.
- **E0.bit6 producer:** `sub_2B88A@0x2B8B8` in `INT_SCI1_RXI1` ORs `0x40` into `FFFF82E0`, under the already recorded SSR1 error/FER and PCDR_W.bit1-clear conditions. RIE from progression 0 makes the SCI1 ERI/RXI request path eligible; it does not guarantee the FER/PCDR conditions.
- **Progression 2:** with `U32[FFFF8224]==2`, `sub_2BEAC` evaluates `FFFF82E5` counter bands and PCDR_W. On the `7..8` band, `0x2BF70` ORs `0x20` into E0; on the `0x30..0x34` band, `0x2BF8C` does the same and sets phase/progression fields. These are the previously identified fixed E0.bit5 writers.
- **Outer State 0 → 1:** `sub_2B4A4` at `0x2B6E2..0x2B6E4` enters the `sub_2C18A`/State-1 path only when E0.bit5 is set. The scheduler progression can therefore establish this prerequisite after the earlier RIE/RE enable and E0.bit6 progression.

The port conditions are opposite at the two relevant samples: progression 0 requires PCDR_W.bit1 **set** to enable RIE/RE; the E0.bit6 ISR setter requires PCDR_W.bit1 **clear**. The report does not assume the external input changes between samples; the transition and timing remain unobserved.

## 5. Other SCR1 writes with corrected mask semantics

The bounded direct SCR1 operation population includes:

| ROM PC / routine | Operation | Correct effect |
|---|---|---|
| `0x2BECE` / `sub_2BEAC` | `OR #0x50` | RIE + RE; earliest progression-0 setter discussed above |
| `0x2C168` / `sub_2C164` | `OR #0x70` | RIE + TE + RE |
| `0x2C1F0` / `sub_2C1E8` | `OR #0x50` | RIE + RE |
| `0x2C7A0` / `sub_2C74E` | `OR #0x50` | RIE + RE; temporary receive window in the later State-5 poller |
| `0x45F8` / `sub_2BEAC` companion SCI helper `sub_45DC` | `OR #0x10` | RE only |
| `0x496C` / `sci_transmit_buffer` | `OR #0x20` | TE only |
| `0x2C158` / `message_update_state` | `OR #0x84` | TIE + TEIE; not RIE |
| `0x319C6`, `0x31CF6` | `OR #0x04` | Not RIE |
| `0x2C194..0x2C196` / `sub_2C18A` | `AND #0xCF` | Clears TE/RE, preserves RIE |
| `sub_2C204` | `AND #0xAF` | Clears RIE/RE |

V9/V10's prior classification of the three `OR #0x50` operations as TE+RE must not be reused. The `sub_2BEAC` writer also means the direct-RIE-setter uniqueness claim from V9/V10 is withdrawn.

## 6. Reset-mode implications and remaining limits

The Renesas SH7058 Rev.3 manual's reset statement remains accurate:

- Power-on reset / hardware standby initializes SCR to zero, so the progression-0 RIE setter is relevant for a clean POR.
- Manual reset / software standby do not initialize SCR, so a previously set RIE bit may persist.

On a clean POR, the newly identified `sub_2BEAC` path breaks the alleged fixed-ROM RIE dependency loop. The remaining progression prerequisites still matter: tenth-ATU31-entry eligibility, PCDR_W.bit1 set on progression 0, a later qualifying SCI1 ERI/RXI condition to set E0.bit6, and subsequent counter/port bands to set E0.bit5. No actual event/port sequence is observed.

`sub_2B9A4@0x2BB20` remains a valid direct E0.bit2 setter when parser-internal state 3 is reached. This V11 report does not claim the SCI1 parser or a particular command frame was dynamically observed.

**Disposition: RECORD_ONLY.** The V9/V10 clean-POR fixed-ROM bootstrap loop is withdrawn because `sub_2BEAC@0x2BECE/0x2BED2` sets SCR1.RIE+RE in progression 0. Actual timer eligibility, PCDR sample, E0.bit6 / E0.bit5 transitions, parser invocation and accepted message remain unobserved. Full flash chain remains NO-GO. No ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation.

## Source anchors

- SH7058 Rev.3 SCR bit layout and reset value: Renesas Hardware Manual §15.2.6, printed p.472; SCR1 address `FFFFF00A` in address map.
- Progression-0 read/test/SCR store: `sub_2BEAC@0x2BEB4..0x2BED2`.
- Progression 1 E0.bit6 consume: `0x2BEDA..0x2BEEA`.
- Progression-2 E0.bit5 setters: `0x2BF70`, `0x2BF8C`.
- Scheduler wrapper order: `loc_2B380@0x2B380..0x2B3F4`, `sub_2BEAC` call at `0x2B39E`.
- Slot-41 / tenth-ATU31-entry gate: `EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md`, slot pointer at ROM `0x21804`.
- Phase producer/polling context: `EL19A_PATH_B_FFFF8220_PHASE_PRODUCER_RECONCILIATION_V1_2026-12-31.md`.
- E0.bit6 ISR producer: `EL19A_PATH_B_FFFF82E0_BIT6_FIRST_SEED_SCI1_ERROR_LATCH_V3_2027-01-01.md`.
- Corrections superseded: V9 `EL19A_SCI1_RIE_AND_E0_BIT5_BOOTSTRAP_DEPENDENCY_RECONCILIATION_V9_2027-01-02.md`; V10 `EL19A_SH7058_SCR1_POWERON_RESET_AND_PATHB_BOOTSTRAP_RECONCILIATION_V10_2027-01-02.md`.
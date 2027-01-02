# SCI1 RIE, E0.bit5, and parser first-seed activation dependency — V9 (2027-01-02)

## Executive disposition

This V9 report corrects the clean-boot reachability claim in V8 while retaining the direct instruction finding that `sub_2B9A4` can set `FFFF82E0.bit2` at `0x2BB20`.

**Direct setter remains confirmed; clean-boot parser activation is not established.** The parser can set E0.bit2 only if `INT_SCI1_RXI1` runs and `sub_2B9A4` advances to its internal state 3. On the selected boot, `sub_2B4A4` does not enter outer State 1 while E0.bit5 is clear. The only fixed path found that can set E0.bit5 is a later `sub_2BEAC` progression-2 branch, but progression 2 is gated by E0.bit6. The known fixed E0.bit6 setter is inside the SCI1 ERI/RXI handler, whose RIE request enable is set by `sub_2C164`.

The direct software RIE setter `sub_2C164` has two direct callers: (1) outer State 1 at `0x2B670`, which itself requires E0.bit5 to have already enabled the outer-State-0 transition; and (2) `sub_33E90` at `0x33ECC`, reached from `sub_3188C` only on an existing phase-2 branch. The pinned full-width phase writer census identifies no fixed store of phase value 2; `sub_33E90` itself resets phase to zero.

Within the reviewed selected-boot / fixed-ROM paths this is an activation dependency loop, not a proven clean-start path. It is not a global deadlock claim: the initial SFR state of SCR1, alternate boot/loader behavior, retained state outside the known clear, and unresolved indirect/computed/external writes remain unproven.

Target stock ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`. Pinned listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. Correct outer-State-0 gate polarity

In `sub_2B4A4`, the outer-State-0 path executes:

- `0x2B6E0`: reads `U8[FFFF82E0]`.
- `0x2B6E2`: `TST #0x20,R0`.
- `0x2B6E4`: `BT loc_2B72A`.

SH-2 `TST` sets T when the masked bits are zero; `BT` branches when T is set. Therefore:

- E0.bit5 **clear** → branch to `loc_2B72A`; no `sub_2C18A` call and no outer-State-1 store.
- E0.bit5 **set** → fall through to `sub_2C18A` at `0x2B6E8`, then the delay-slot path at `0x2B6EE` / store `0x2B70E` sets `U32[FFFF821C]=1`.

The selected boot `sub_24C70` zero-fill covers E0..E3, so the initial E0.bit5 value is zero after that clear. V8's sentence that clear bit5 takes the State-1 setup path was reversed and is withdrawn.

## 2. E0.bit5 first-setter path is later in the progression machine

`loc_2B380` calls `sub_2BEAC` at `0x2B39E` before it tests phase `U32[FFFF8220]` at `0x2B3E0` and then chooses `sub_3188C` (phase 2) or `sub_2B4A4` (other phases). `sub_2BEAC` uses `GBR=FFFF8220` and separate progression `U32[FFFF8224]`.

### 2.1 Progression 0 → 1

When `U32[FFFF8224]==0`, `sub_2BEAC` reads `PCDR_W` at `FFFFF73E` and tests bit 1 at `0x2BEC2`. If that bit is set, it enters `loc_2BECA` and ORs `0x50` into `SCR1` at `0x2BECE..0x2BED2`, then commits progression 1 at `0x2BFDE`.

`0x50` affects SCR1 TE/RE bits 5 and 4; it does not set RIE bit 6. This path can turn on transmit/receive mode without proving the receive/error interrupt request has been enabled.

### 2.2 Progression 1 → 2

When `U32[FFFF8224]==1`, `sub_2BEAC` tests `FFFF82E0.bit6` at `0x2BEDA..0x2BEDE`. If bit6 is set, it clears bit6 at `0x2BEE8..0x2BEEA`, writes setup/status bytes, and stores progression 2 at `0x2BFDE`.

The fixed E0.bit6 setter remains `sub_2B88A@0x2B8B8` inside `INT_SCI1_RXI1`, under the already recorded SSR1 error/FER and PCDR bit conditions. The vector requires the SCI1 receive/error interrupt request to be enabled.

### 2.3 Progression 2 → E0.bit5

With progression 2, `sub_2BEAC` checks `U8[FFFF82E5]` and the PC1/RxD1 input condition. The successful counter bands include:

- counter `7..8`: `OR.B #0x20,@(R0,GBR)` at `0x2BF70`, with GBR `FFFF8220` and R0 `0xC0`; effective address `FFFF82E0`, so this sets E0.bit5.
- counter `0x30..0x34`: `OR.B #0x20,@(R0,GBR)` at `0x2BF8C`, same effective destination; it also sets phase 1 and progression 5.

The `2..3` branch is not available for the phase-1 store on stock f501 because ROM `0x8405=0x0C` has bit2 set; that path takes the alternate SCI setup at `0x2BF38`. The `7..8` and `0x30..0x34` branches remain conditional on progression 2 and the port/counter gates.

Therefore the known fixed E0.bit5 setter is downstream of progression 2, which itself waits for E0.bit6.

## 3. SCI1 RIE setter census and its direct callers

The SCI1 SCR1 base is `FFFFF008`; SCR1 is at `FFFFF00A`. Relevant direct-control writes in the pinned listing are:

| ROM PC | Operation on SCR1 | Bits affected |
|---|---|---|
| `0x2C168` / store `0x2C16C` | `OR #0x70` in `sub_2C164` | Sets RIE (bit 6), TE (bit 5), RE (bit 4) |
| `0x2BECE` / store `0x2BED2` | `OR #0x50` in `sub_2BEAC` | Sets TE/RE; not RIE |
| `0x2C1F0` / store `0x2C1F2` | `OR #0x50` in `sub_2C1E8` | Sets TE/RE; not RIE |
| `0x2C158` / store `0x2C15A` | `OR #0x84` in `message_update_state` | Does not set RIE bit 6 |
| `0x2C7A0` / store `0x2C7A2` | `OR #0x50` in `sub_2C74E` | Sets TE/RE for the State-5 poller; not RIE |
| `0x45F8` / store `0x45FA` | `OR #0x10` in `sub_45DC` | Sets RE only; not RIE |
| `0x496C` / store `0x496E` | `OR #0x20` in `sci_transmit_buffer` | Sets TE only; not RIE |
| `0x319C6` / store `0x319CA` | `OR #0x04` | Does not set RIE bit 6 |
| `0x31CF6` / store `0x31CFA` | `OR #0x04` | Does not set RIE bit 6 |

`sub_2C18A` at `0x2C194..0x2C196` masks SCR1 with `0xCF` (clears TE/RE, preserves RIE); it does not set RIE. `sub_2C204` masks SCR1 with `0xAF`, which clears RIE and RE; it is a clear path, not an enable.

Among the reviewed fixed immediate-mask operations on SCR1, `sub_2C164` is the only identified setter of RIE bit 6.

### 3.1 `sub_2C164` callers

1. **Outer-State-1 caller:** `sub_2B4A4` calls `sub_2C164` at `0x2B670` only when outer state is already 1. The preceding State-0 → State-1 transition requires E0.bit5 set, so this does not bootstrap the first E0.bit5 set.
2. **Phase-2 caller:** `sub_33E90` calls `sub_2C164` at `0x33ECC`. Its only direct caller is `sub_3188C` at `0x318B6`; `sub_3188C` is called by `loc_2B380` only when `U32[FFFF8220]==2` (`0x2B3DE..0x2B3E8`). The fixed full-width phase writer census has stores of 0, 1, and 3 in `sub_2BEAC`, plus the zero reset at `0x33EC4`; no fixed store of phase value 2 is identified. Thus this second RIE route is conditional on an already-existing phase-2 context, whose first source is not established.

`sub_33E90` also zeros `U32[FFFF8220]` and `U32[FFFF8224]` before calling `sub_2C164`; it is a phase-reset/reinitialization path rather than a demonstrated cold-start RIE source.

## 4. Parser E0.bit2 setter remains correct, but reachability is gated

The direct setter in `sub_2B9A4` remains proven:

- Parser state-3 arm at `0x2BB0E..0x2BB20` reads E0, ORs `0x04` at `0x2BB1C`, and writes the byte at `FFFF82E0` in the delay slot `0x2BB20` of `BF/S`.
- Parser state 3 can be reached from the parser's segment logic: a zero remainder at `0x2BADA..0x2BB0C`, or completion of its state-2 counted segment at `0x2BAE4..0x2BB0C`; the state value 3 is committed to `U32[FFFF8218]` at `0x2BB3A`.
- On a subsequent parser invocation, the state-3 branch sets E0.bit2 and advances the parser state to 4.

But `sub_2B9A4` is called by `INT_SCI1_RXI1` at `0x2B86C`, whose RXI/ERI request needs RIE enabled. The normal selected-boot zero-fill leaves E0.bit5 clear, and the State-0 → State-1 gate exits while that bit remains clear. Therefore the parser setter must not be described as a demonstrated clean-boot path.

The parser ISR gates (phase != 2, `FFFF8212 != 6`, E3.bit3/bit0 clear) are compatible with the selected zeroed RAM state if the ISR is invoked; they do not themselves enable the SCI interrupt.

## 5. Resulting selected-boot dependency

The currently identified fixed-ROM chain is:

1. Selected boot initializes E0.bit5, E0.bit6, parser state, phase, progression, and outer state to zero.
2. Outer state 0 enters State 1 only if E0.bit5 is already set (`0x2B6E2..0x2B6E8`).
3. The known fixed E0.bit5 setter in `sub_2BEAC` needs progression 2.
4. Progression 2 requires E0.bit6 set; the known fixed E0.bit6 setter is in the SCI1 ERI/RXI handler.
5. The direct fixed RIE setter needed for that receive/error interrupt is `sub_2C164`; its State-1 caller depends on E0.bit5 and its other caller depends on an existing phase-2 route.

This is a **conditional activation loop in the audited fixed-ROM paths**, not a global deadlock proof. The selected boot does not clear SCR1 through the `sub_24C70` RAM fill, and the reset-state value of the SCR1 RIE bit is not established by the pinned listing. An initially-set RIE bit, alternate boot/loader configuration, retained SFR/RAM context, or unlocated indirect/computed writer could alter the outcome. No actual interrupt or input state is observed.

## 6. Supersession and remaining work

- V8's direct E0.bit2 setter (`0x2BB20`) remains correct.
- V8's statement that the selected boot then enables SCI1 through outer State 1 is withdrawn; the `TST/BT` polarity at `0x2B6E2..0x2B6E4` requires E0.bit5 set, not clear.
- V6's broader no-fixed-setter bootstrap barrier remains superseded by the V8 direct parser setter, but V8 must now be read with this V9 clean-boot reachability limitation.
- V7's indexed-RMW result remains a narrow and accurate census of the unresolved `GBR=FFFF82E0` RMW rows; it did not include the direct parser byte store at `0x2BB20`.
- The next useful discriminator is the actual reset/alternate-source status of SCR1.RIE and the first source of E0.bit6 / E0.bit5; do not repeat the direct bit2 store or indexed-RMW census.

**Disposition: RECORD_ONLY.** The direct E0.bit2 setter exists; fixed-ROM clean-boot reachability into it remains unresolved because the first SCI1 RIE enable is not established. Full flash chain remains NO-GO. No ECU, bus, J2534, pin/RAM/SFR, boot-mode, erase, write, or programming operation.

## Source anchors

- Outer State-0 gate: `0x2B6DA..0x2B70E`.
- Progression / E0.bit5 writer: `sub_2BEAC@0x2BEAC..0x2BFFA`; progression0/1 at `0x2BEBE..0x2BED2` / `0x2BEDA..0x2BFDE`; bit5 ORs at `0x2BF30`, `0x2BF5A`, `0x2BF70`, `0x2BF8C`.
- E0.bit6 setter: `INT_SCI1_RXI1` / `sub_2B88A@0x2B88A..0x2B8E8`; `0x2B8B8`.
- SCR1 RIE writer: `sub_2C164@0x2C164..0x2C16C`; callers `0x2B670`, `0x33ECC`.
- Phase-2 caller: `sub_3188C@0x3188C..0x31900`; caller `0x2B3E8`; phase full-width writes `0x2BF36`, `0x2BF74`, `0x2BF92`, reset `0x33EC4`.
- Parser E0.bit2 setter: `sub_2B9A4@0x2B9A4..0x2BB3A`, store `0x2BB20`.
- Phase producer report: `EL19A_PATH_B_FFFF8220_PHASE_PRODUCER_RECONCILIATION_V1_2026-12-31.md`.
- V8 parser report (direct setter retained; clean-boot claim corrected here): `EL19A_FFFF82E0_BIT2_SCI1_PARSER_FIRST_SEED_AND_STATE5_BOOTSTRAP_RECONCILIATION_V8_2027-01-02.md`.
- V4 flag writer/reset correction: `EL19A_FFFF8444_FLAG_INIT_AND_OUTER6_BLOCK_DISPATCH_RECONCILIATION_V4_2027-01-02.md`.

## 2027-01-02 — V11 correction: OR #0x50 sets RIE+RE; fixed POR bootstrap route found

The SCR mask interpretation and bootstrap conclusion in this V9 report are superseded by `EVIDENCE/EL19A_SCI1_RIE_EARLY_BOOTSTRAP_VIA_SUB2BEAC_PROGRESS0_V11_2027-01-02.md`.

On SH7058, RIE is bit6 (`0x40`), TE bit5 (`0x20`), RE bit4 (`0x10`); therefore `OR #0x50` sets RIE+RE. `sub_2BEAC` executes this mask in progression 0 at `0x2BECE`, storing SCR1 in the delay slot at `0x2BED2`. Its direct caller `loc_2B380` calls `sub_2BEAC` at `0x2B39E` before phase selection or `sub_2B4A4`. The progression-0 path is gated by `U32[FFFF8224]==0` and PCDR_W.bit1 set; it commits progression 1. This is an earlier RIE setter than the State-1 `sub_2C164` caller and withdraws the V9 fixed-ROM bootstrap-loop conclusion.

V9 remains useful for its corrected outer-State-0 E0.bit5 polarity and the remaining progression / E0.bit6 / E0.bit5 dependencies. No live interrupt or pin sample is claimed. RECORD_ONLY; full flash chain NO-GO.

## 2027-01-02 V14 corrective addendum — additional E0.bit5 writer and stock ROM low-band gate

This supplement corrects the progression-2 summary above without changing the V11 RIE or V13 interrupt sequencing results.

- The stock low E5=`2..3` branch is an alternate SCI setup, not the phase1/E0.bit5 branch: `ROM[0x8405]=0x0C`, bit2 set, causes `BF loc_2BF38` to branch. The E3.bit0 setter at `0x2BF48` is reached; E0.bit5 is not set there.
- The E5=`2..3` inline phase1/E0.bit5 branch requires ROM bit2 clear.
- The E5=`4..6` branch sets E0.bit5 at `0x2BF5A` and phase 0 at `0x2BF74`. It is an additional fixed E0.bit5 setter and can satisfy the outer-State-0 gate.
- E5=`7..8` sets E0.bit5/phase3; E5=`0x30..0x34` sets E0.bit5/phase1 and progression5. Progression2 and PCDR_W.bit1 SET remain required.

See V14 `EL19A_PATH_B_PROGRESS2_E5_BRANCHES_E0_BIT5_AND_STOCK_PHASE_AVAILABILITY_V14_2027-01-02.md`. No runtime branch, counter, phase or state transition is observed. RECORD_ONLY.

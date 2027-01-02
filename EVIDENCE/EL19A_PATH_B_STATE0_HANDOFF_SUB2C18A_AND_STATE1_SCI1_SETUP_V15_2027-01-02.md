# Path-B outer State-0 handoff, sub_2C18A, and State-1 SCI1 setup — V15 (2027-01-02)

## Scope and disposition

This is a bounded static continuation of V14's same-callback Path-B finding. It reconciles the exact outer State-0 admission, the effects of `sub_2C18A`, and the following State-1 dispatch through `sub_2C164`.

Target: stock `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

Pinned listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

Disposition: **RECORD_ONLY**. No ROM, calibration, XML/XDF/A2L, tooling, ECU state, or hardware was changed. No actual callback, serial interrupt, parser event, or state transition is claimed.

## 1. Exact outer State-0 admission

`sub_2B4A4` establishes GBR=`FFFF8000` and loads the longword at `FFFF821C` as the outer state.

For outer state zero, the state-dispatch path reaches `loc_2B6DA` with the state value in R6 equal to zero. It then:

- Tests R6 at `0x2B6DA`; the zero case falls through to the State-0 enable check.
- Loads byte `FFFF82E0` through the `FFFF82DC` base plus offset 4 at `0x2B6DE–0x2B6E0`.
- Executes `TST #0x20` at `0x2B6E2`, followed by `BT loc_2B72A` at `0x2B6E4`. With SH-2 TST semantics, E0.bit5 CLEAR sets T and takes BT to the return path; E0.bit5 SET leaves T clear, so the branch is not taken and the code calls `sub_2C18A` at `0x2B6E8`.

After `sub_2C18A` returns, `0x2B6EC` branches to `loc_2B70C` with `MOV #1,R0` in the delay slot at `0x2B6EE`. The delay slot at `0x2B70E` stores R0 to `GBR+0x21C`, i.e. `FFFF821C=1`. Thus the caller, not `sub_2C18A`, commits outer State 1.

This is the final State-0 gate, not a claim that E0.bit5 alone guarantees the complete Path-B sequence. It remains downstream of the V14 progression-2/E5 branch, the wrapper's phase dispatch, callback eligibility, and other surrounding conditions.

## 2. Exact effects of sub_2C18A

The helper loads `word_2C212=0xF008`, sign-extended as the SCI1 register base `FFFFF008` (`SCI_SMR1_B`). Therefore:
- `FFFFF008` is SCI1 SMR1.
- `FFFFF009` is SCI1 BRR1.
- `FFFFF00A` is SCI1 SCR1.

It first reads SCR1 and applies `AND #0xCF` at `0x2C194`, storing at `0x2C196`. Later it reads SCR1 again, applies `AND #0xFC` at `0x2C1BA`, and stores from the RTS delay slot at `0x2C1BE`. The combined mask is `0xCC`:

- Clears SCR1 bit5 (TE), bit4 (RE), and clock-select bits1:0.
- Preserves SCR1 bit6 (RIE), but does **not** set it.
- Preserves the other bits not covered by those masks.

The helper reads the phase longword `FFFF8220` and selects the SCI1 framing/rate bytes:

| `U32[FFFF8220]` | SMR1 written | BRR1 written |
|---:|---:|---:|
| 0 | `0x20` | `0x0F` |
| 3 | `0x00` (`IVECT1`) | `0x40` |
| Nonzero, not 3 | `0x00` (`IVECT1`) | `0x3B` |

The branch distinction is explicit: phase zero takes the first branch; nonzero phase enters the second path; the `CMP/ EQ #3` and `BF/S` select `0x40` only for phase 3 and `0x3B` for other nonzero phases.

**Interpretation:** `sub_2C18A` chooses SCI1 mode/baud parameters and turns TE/RE off while preserving the prior RIE state. It does not itself re-enable the receiver, set RIE, or write any byte of the `FFFF82E0` status structure. It does not set E0.bit2 or E0.bit4.

## 3. The subsequent State-1 dispatch is a separate receiver/parser setup

On a subsequent eligible call to `sub_2B4A4`, when `U32[FFFF821C]==1`, the state comparison at `0x2B66A` selects `sub_2C164` at `0x2B670`. The caller then loads state value 2 at `0x2B674` and stores it to `FFFF821C` at `0x2B676`.

`sub_2C164` at `0x2C164` reads SCR1, ORs `0x70` at `0x2C168`, and stores it in the delay slot at `0x2C16C`. This sets RIE, TE, and RE together. It then branches to `loc_2C00E`, which performs the broader State-1 setup before returning.

The relevant `loc_2C00E` effects include:
- With GBR=`FFFF82D4`, `AND.B #0xDC` at `0x2C022` targets byte `FFFF82E0`. This clears E0.bit5 (the prior State-0 enable), E0.bit1, and E0.bit0.
- `OR.B #0x10` at `0x2C036` targets the same E0 byte and sets E0.bit4.
- The called `sub_2C0EA` at `0x2C0EA` applies `AND.B #0xF3` to E0 at `0x2C0F2`, clearing E0.bit3 and E0.bit2. It reads `FFFF8220` only to select a timing value written to `FFFF82E8`.
- The surrounding initializer also resets other parser/work-state bytes and tables, but no write to `FFFF8220` or `FFFF8224` appears in this bounded chain.

Consequently the static state progression is two-stage:

1. **State 0 → State 1:** E0.bit5 passes the gate; `sub_2C18A` selects SMR1/BRR1 and clears TE/RE; the caller stores outer state 1.
2. **State 1 → State 2:** a later dispatch calls `sub_2C164`; SCR1 receives RIE+TE+RE, E0.bit5 is cleared, E0.bit4 is set, E0.bit2/bit3 are cleared, and the caller stores outer state 2.

This second stage is where the receiver is re-enabled and E0.bit4 is initialized. It must not be attributed to `sub_2C18A`. E0.bit4's exact parser consumer is not established here. The known E0.bit2 parser setter remains `sub_2B9A4@0x2BB20`, conditional on its parser state reaching 3; this State-1 initializer clears bit2 rather than setting it.

## 4. Independent SCI1 TEI re-arm path

The separate `INT_SCI1_TEI1` handler reads `U32[FFFF8220]` at `0x2BBEA). If phase is nonzero, it calls `sub_2C1E8` at `0x2BBF0`. That helper ORs `0x50` into SCR1 (RIE+RE) and sets E0.bit4 at `0x2C1FE–0x2C202`, then branches to `sub_2C0EA`.

This is a distinct interrupt path, not an operation performed by `sub_2C18A` and not proof that a TEI event occurs. It is consistent with E0.bit4 being a separate receive/phase-state control, but the consumer must be traced before assigning it a parser-specific name.

There is also a separate wrapper at `sub_2C004` (`0x2C006`) that calls `sub_2C18A` and then branches to `loc_2C1C0`; therefore `sub_2C18A` is not exclusive to the outer State-0 path.

## 5. Phase/progression preservation and boundary

Within the bounded State-0/State-1 setup chain:
- `sub_2C18A` reads `FFFF8220`; it does not write the phase longword.
- `sub_2C164` / `loc_2C00E` / `sub_2C0EA` also read phase for a timer selection but do not write `FFFF8220`.
- No write to the progression longword `FFFF8224` is identified in these routines.
- Outer state `FFFF821C` is intentionally advanced by the `sub_2B4A4` caller from 0→1 and on the later State-1 pass from 1→2.

Thus the phase/progression values produced upstream by `sub_2BEAC` remain available to the next dispatch across these setup helpers. This is a bounded direct-chain result, not a ROM-wide proof against all computed, indirect, or asynchronous writers.

## 6. Source anchors

Pinned listing windows:
- `0x2B4A4–0x2B730`: `sub_2B4A4` state dispatch, E0.bit5 gate, and State-1/State-2 caller stores.
- `0x2C164–0x2C16C`: State-1 SCR1 `OR #0x70` call into `loc_2C00E`.
- `0x2C00E–0x2C0E8`: broader setup, E0.bit4 set, and return.
- `0x2C0EA–0x2C10A`: E0.bit2/3 clear and read-only phase-based timer selection.
- `0x2C18A–0x2C1BE`: phase-selected SMR1/BRR1 and SCR1 masks.
- `0x2BBCC–0x2BC10`: independent SCI1 TEI path and phase-nonzero call to `sub_2C1E8`.
- `0x2C1E8–0x2C202`: separate RIE+RE/E0.bit4 setter.
- `0x2C004–0x2C00C`: second known `sub_2C18A` wrapper.

Instruction interpretation uses Renesas, *SH-1/SH-2/SH-DSP Software Manual*, Rev. 5.00, REJ09B0171-0500O, TST/conditional-branch T-bit semantics (same reference listed in V14).

## 7. Next discriminator

Trace the consumers and gate sequence for E0.bit4 after State-1 initialization, alongside the known E0.bit2 parser-state-3 setter and the State-2 dispatch. The question is whether E0.bit4 is an ingress/receive qualification flag, a parser admission flag, or a separate TEI/phase status bit. Do not promote that label until its readers and effective branch polarity are closed.

**Final disposition: RECORD_ONLY.** No live serial receive, TEI/RXI/ERI event, parser transition, or outer-state transition is observed. Full flash chain remains **NO-GO**.

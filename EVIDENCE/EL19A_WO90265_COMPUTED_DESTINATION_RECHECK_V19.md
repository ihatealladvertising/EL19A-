# WO90265 V19 — computed-destination, callback-101 stack-alias and terminal-leaf recheck

**Disposition:** additive, bounded static evidence. WO90265 remains `IN_PROGRESS`. No calibration XML, ROM/LST/A2L, tools, Findings, WO90258, Population B cohort, or earlier baseline was changed.

## 1. Sub_A6E1C: complete callee-body store inventory

Pinned source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

The callee at `0xA6E1C` sets GBR to `FFFFA074`, allocates an 8-byte local frame, and branches by R4:
- `R4=FFFFFFFF`: sentinel early return; no external store.
- `R4=A1/A2`: first fixed-state branch, with 15 distinct store PCs.
- `R4=A3/A4`: second fixed-state branch, with 11 distinct store PCs.
- Other R4 values: generic record path with a record base `FFFFA074 + 3*R4`, and three byte-write PCs at `0xA6E6C`, `0xA6E82`, and `0xA6EA2`.

The complete body inventory is **29 unique store PCs**: **26 fixed GBR-relative stores** plus **3 parameterized record stores**. The 26 fixed sites are address-resolved in the store ledger. All 29 instruction bytes were checked against the pinned listing. No stack spills at `0xA6E64`, `0xA6EF6` or `0xA703E` are miscounted as external RAM writes; they are local-frame operations.

The three generic sites use:
- `0xA6E6C`: `FFFFA074 + 3*R4 + 2`, delay slot of `JSR sub_227E4`; the write occurs before its return value is tested.
- `0xA6E82`: `FFFFA074 + 3*R4 + 1`, conditional on the preceding `sub_227E4` predicate path.
- `0xA6EA2`: `FFFFA074 + 3*R4 + 2`, a conditional tail-path delay-slot write.

These are static branch-path findings, not proof that a runtime guard is satisfied.

## 2. Callsite argument propagation

The listing contains **27 explicit call instructions** naming `sub_A6E1C`; V4 callback-target recovery adds the indirect slot-101 call at `0x87EB6`, for **28 unique call PCs**. Each call's R4 is evaluated after the SH-2 JSR delay-slot instruction has executed.

Across those 28 call PCs there are **30 R4 path alternatives**:
- 8 sentinel alternatives with `R4=FFFFFFFF` (including one branch alternative at `0x878E6` and one at `0x87EB6`).
- 5 special-state alternatives: three `R4=A3` calls and two `R4=A1` calls.
- 17 generic-record alternatives, covering 15 distinct R4 values.

The two path-split callsites are explicit in the TSV:
- `0x878E6`: the taken `BF/S` path retains `FFFFFFFF`; the fall-through path loads `R4=0x75`.
- `0x87EB6`: the `BF/S` path loads `FFFFFFFF`; the other path loads and zero-extends `R4=0xB8`.

For the generic alternatives the callsite ledger carries the evaluated record base and +1/+2 field addresses. This resolves the generic effective destinations for all listed callsite arguments without treating R4 as a runtime-unknown pointer.

## 3. Callback slot 101: stack-relative stores to absolute RAM

The 122 callback table occupies `0x2187C` through `0x21A63` (122 four-byte entries). The audited dispatch path is:
`alt_Poweron_Reset (0x21A9C) → INT_TRAPA62 (0x25004) → sub_20DCE (0x20DCE) → callback loop (0x21212)`.

In this path:
- `0x21A9C` loads the literal `FFFF7FFC`; `0x21AA8` moves it to R15.
- `INT_TRAPA62` pushes seven registers (28 bytes), leaving R15=`FFFF7FE0`.
- `sub_20DCE` pushes nine registers (36 bytes) and allocates four more bytes, placing the callback-loop entry SP at `FFFF7FB8`.
- The loop's `JSR @R2` at `0x21212` does not adjust R15; each callback root in this audited invocation is entered with that SP.

For callback slot **101**, target `0x70788`:
- The root prologue moves R15 from `FFFF7FB8` to `FFFF7FA8`.
- `sub_86B98` pushes four registers and allocates 16 bytes, reaching `FFFF7F88`.
- `sub_86D9C` pushes ten values (40 bytes) and adds `-0xBC`, reaching body R15=`FFFF7EA4`.

At that stable body SP, the frame evidence resolves:
- `0x87B90` writes `R13<<1` to `[SP+0xAC]`; R13 is loaded as zero on this invocation, so absolute slot `FFFF7F50` holds zero.
- `0x87B98` writes `FFFF2150` to `[SP+0xB0]`, absolute `FFFF7F54`.
- `0x87C3E` writes `0x5D4` to `[SP+0x60]`, absolute `FFFF7F04`.
- `0x87E42`, a `BT/S` delay slot, writes `0x000A6E1C` to `[SP+0x80]`, absolute `FFFF7F24`. `0x87EB4` reloads this word immediately before the indirect JSR at `0x87EB6`.

This proves the previously stack-indexed callback-101 destinations:
- `0x87C68` → byte `FFFF2715`: R13=0 gives the index term zero; R5 is `FFFF2150 + (0x5D4 - 0x0F)`.
- `0x87E30` → byte `FFFFB5EC`: base `FFFFB5E6 + 6`.
- `0x87E34` → byte `FFFF34C6`: GBR `FFFF3454 + 0x72`.
- `0x87E5C` → UWORD `FFFFA702`: `FFFFA378 + 0x38A + 0`.
- `0x87E70` → UWORD `FFFFAF5A`: `FFFFA378 + 0xBE2 + 0`.
- `0x87E92` → UWORD `FFFFAF5E`: `FFFFA378 + 0xBE6 + 0`. This is the delay slot of `BF/S 0x87E90` and executes on either branch outcome once the path reaches the instruction.

The indirect target at `0x87EB6` is therefore `sub_A6E1C`, and its non-sentinel generic invocation has `R4=0xB8`. The three generic writes resolve to:
- `0xA6E6C` → byte `FFFFA29E`;
- `0xA6E82` → byte `FFFFA29D` (conditional);
- `0xA6EA2` → byte `FFFFA29E` (conditional).

This is a proven **static absolute-alias result for the callback-101 invocation path**, not a blanket assertion for every stack-relative instruction in all callback descendants or for every firmware entry context. The root-table call path has a fixed entry SP; individual nested frames and local index values still require path-specific derivation.

## 4. V4 indirect target terminal leaves

The V4 regenerated callback CFG reports 122 roots, 338,635 per-root instruction visits, 198,040 unique reachable instruction PCs, 7,093 indirect-transfer encounters and 3,299 unique indirect-transfer PCs. Target identities are resolved for **7,093/7,093** encounters. The older 173-unique-PC / 515-encounter manual gap is historical; V4 includes those identities and the additional four bounded switch tables. These are static candidate edges, not runtime path/guard proof.

The terminal-leaf review records six callers to `0x224A0` and one caller to `0x497D8`:
- The six `0x224A0` transfers enter at the second halfword of the LST literal `off_2249E`. The bytes from `0x224A0` through `0x224B0` can be followed as a register-only SH-2 sequence; there is no RAM-store opcode in that bounded sequence. This remains a code/data overlap, not a conventional function boundary.
- `0x497D8` is labelled `aKC` and `.sdata` in the listing, not `CODE`. Its target identity is resolved, but the listing does not justify treating the bytes as an executable function. Its effect disposition remains **unresolved**. No store-free or no-writer claim is made for that target.

## 5. Population A/B recheck (unchanged source artifacts)

The latest WO90258 join remains **195 rows = 37 Population-A source extents + 158 Population-B axes**:
- Population A: 34 `A_REACHABLE_SOURCE_ABSENT_FROM_B`, 2 `A_REACHABLE_INDEXED_SOURCE_ABSENT_FROM_B`, 1 exact A-to-B match.
- Population B: 1 `B_AXIS_WITH_A_CONSUMER`, 157 `B_AXIS_NO_A_CONSUMER_YET`.

The one exact match remains `0x0FA62..0x0FA81` against the Population-B axis beginning at `0x0FA62` (parent table `0x0E904`, reader `0x87C4E`, sink PA-SINK-0006). This V19 store-body and stack-alias work adds no ROM-axis source extent and no new A/B match. The 157 B rows are residuals in the current partial Population-A sink envelope only; they are **not** proof of global non-use.

WO90258 and its source/join files are intentionally untouched. Population B remains fixed at 158.

## 6. Closure boundary and next discriminator

Resolved in this tranche:
- Full 29-PC `sub_A6E1C` store-body census.
- All 28 listed call PCs and 30 R4 path alternatives into that callee.
- Callback-101's six previously computed/stack-indexed store destinations, its three B8 record destinations, and the frame slots that establish those values.
- All V4 indirect transfer target identities; six `0x224A0` byte sequences are bounded as register-only; `0x497D8` remains an explicit DATA/.sdata effect exception.

Still open:
- Global register-derived/computed-destination completeness across the whole 122-root reachable closure; this pass closes one complete callee and one deeply traced callback invocation, not every possible computed store in all descendants.
- Absolute stack aliases outside the audited callback-101 path and outside the established table-dispatch entry context, including any remaining stack-relative writer candidates.
- Runtime branch feasibility and hardware/interrupt entry conditions.
- Population-A sink expansion beyond the current 14 partial roots / 169 dependencies / 37 source extents, then the next fixed-158-axis rejoin.
- The `0x497D8` DATA/.sdata target's executable/data boundary.

No XML/calibration baseline, ROM, LST, A2L, tools, Findings, WO90258 artifact, Population B denominator, or other work order was changed. WO90265 remains `IN_PROGRESS`.

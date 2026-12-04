# EL19A Scalar Consumer Trace — 0x14ED4 and 0x14EF4 (V1)

**Status:** FIRST TARGET CONSUMER ROLES RECOVERED — wider ECU subsystem semantics remain open.  
**Date:** 2026-12-04  
**Disposition:** RECORD_ONLY; no donor symbol/unit transfer.

## Pinned target

- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Annotated listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## 1. 0x14ED4 — conditional fallback word in a two-word output pair

Target candidate `SC-2680` is a UWORD at ROM `0x14ED4`, raw decimal 25,600 (`0x6400`). In `sub_562D4`:

- The routine loads a stack-passed byte argument into R1 at `0x0562F4` (from `@(0x40,r15)` after the prologue/locals) and later compares it with `0xFF` at `0x056432`.
- On the equal path, it loads the address `0x14ED4` at `0x056436`, reads the UWORD at `0x056438`, and stages it at the GBR-relative local word `FFFF8B04` at `0x05643A`.
- The branch at `0x05643C` has a delay-slot load at `0x05643E` of the adjacent UWORD at `0x14ED6`. This is a two-word fallback pair, not an isolated scalar.
- The pair is loaded from `FFFF8B04/FFFF8B06` at `0x056496/0x05649E` and written through the caller-supplied output pointer at `0x0564A0/0x0564A2`. The caller is `sub_55518` at callsite `0x055820`. Its GBR is `FFFF8A34`; at `0x055802–0x055810` it computes `GBR+0x72 = FFFF8AA6` and places that pointer in the stack argument slot consumed by the callee's incoming `0x4C(r15)` load. Thus the two output words land at `FFFF8AA6` and `FFFF8AA8`. Later in the same caller, `0x055C8A` reads the first word from `GBR+0x72` and stages it at stack offset `0x50`; `0x055C92` reads the second word from `GBR+0x74` and stages it at stack offset `0x52`.

The caller then runs a two-entry loop (`r7=0..1`, bound `r11=2`) at `0x055D00–0x055DC8`. One branch path, selected by the per-entry status checks at `0x055D00–0x055D4A` (including `GBR+0xB4 == 0` and the indexed byte at `SP+0x54+r7` being nonzero), loads `UWORD[SP+0x50 + 2*r7]` at `0x055D78` into R6. It then writes that selected word into the caller's GBR working pair at `GBR + 2*r7` at `0x055DB2`. This is the first direct use of the fallback pair after staging: a branch-controlled, two-element alternative input pair. Other branch paths choose alternate arrays/buffers. The exact physical domain and eventual use of the GBR pair remain unresolved.

The non-sentinel path derives the corresponding words from runtime inputs and working values before writing the same output pair. Therefore `0x14ED4` is used as the first member of a conditional fallback/output pair when the corresponding argument byte is `0xFF`. The caller-level meaning of that sentinel and the physical domain of the output pair remain unresolved.

Donor coincidence remains only numeric: M4R-746 and M4R-712 both contain `Cxx_max_n_tco_toil_dft` with donor conversion `x*4`, and M4R-712 also contains `Cxx_max_n_gear_dft`. This does not identify the target's unit or meaning. The earlier report's arithmetic `25,600 × 4 = 6,400` was wrong; no such physical calculation is carried forward here.

## 2. 0x14EF4 — upper clamp bound in a paired, two-channel calculation

Target candidate `SC-2684` is a UWORD at ROM `0x14EF4`, raw decimal 25,000 (`0x61A8`). It is read in the handler body at `loc_56B3C`, reached by a ROM pointer-table entry at `0x2195C` containing `0x00056B38`; `loc_56B38` branches to `loc_56B3C`. This is **not** the initializer `sub_56AAA`.

- At `0x057BE2`, R12 is loaded with the address `0x14EF4`; at `0x057BEA`, the UWORD is loaded into R6.
- The first computed signed intermediate is in R13. At `0x057C02`, the routine compares R13 against R6. When R13 exceeds the `0x14EF4` value, the value held in R6 is selected as the upper clamp result.
- Otherwise, the routine loads the word at `0x14EF8` (`0x057C0E–0x057C12`) and applies the corresponding lower clamp. Thus `0x14EF4` and `0x14EF8` form an upper/lower bound pair for this first computed channel.
- The second channel uses the adjacent upper word `0x14EF6` at `0x057C20` and the adjacent lower word `0x14EFA` at `0x057C2A–0x057C2E`. The same signed upper/lower clamp pattern is applied to R14.
- The two selected clamp results are stored at GBR offsets `+0x66` and `+0x68` (absolute `FFFF8BCA` and `FFFF8BCC`) at `0x057C1E` and `0x057C3E`. The handler immediately uses each selected value as a divisor in a two-channel ratio calculation:
- For channel 1, if `UWORD[GBR+0x66]` is nonzero, the handler loads a stack-supplied UWORD from `SP+0x70`, multiplies it by `0x6400` (`0x64 << 8`) and calls `sub_21AC0` at `0x057C56` with `R0=clamp1` and `R1=MACL` (the product). `sub_21AC0` performs signed division of R1 by R0 and returns the quotient in R0. If the selected clamp is zero, the caller instead selects `0xFFFF`. The quotient/sentinel is staged at GBR+0x6E (`FFFF8BD2`) at `0x057C66`.
- Channel 2 follows the same sequence using `UWORD[GBR+0x68]`, the stack UWORD at `SP+0x74`, and the same multiplier `0x6400`; the quotient/sentinel is stored at GBR+0x70 (`FFFF8BD4`) at `0x057CA8`.
- Each quotient is first capped with `min(quotient, UWORD[0x917E])`, producing GBR+0x72/+0x74 (`FFFF8BD6/FFFF8BD8`) at `0x057CBA/0x057CCA`. The subsequent output stage applies `max(staged_value, UWORD[0x9180])` to each channel and writes the resulting UWORD pair to `FFFF2118` and `FFFF211A` at `0x057CDC/0x057CDE` and `0x057CEC`.

Separately, later calculations in the same handler populate the larger `FFFF8B64` state record, including UWORD fields at `FFFF8B70` and `FFFF8B72` (`0x057E20/0x057E24`). Those are not copies of the clamp limits or the quotient outputs; keep their four byte-level readers distinct from the `FFFF2118/FFFF211A` pair.

The true call-graph distinction matters: `sub_2A024` calls `sub_57E62` at `0x02A034` to clear the `FFFF8B64` record, then calls `sub_56AAA` at `0x02A03A`. `sub_56AAA` switches GBR to `FFFF8A38`, initializes its own `0x8A38` state fields and returns at `0x056B24` (GBR restored in the delay slot at `0x056B26`). Separately, the pointer-table word at ROM `0x2195C` is `0x00056B38`; execution at `loc_56B38` branches to the calculation handler beginning at `loc_56B3C`, which sets GBR to `FFFF8B64` at `0x056B50`. The dispatching consumer of the pointer-table entry is not yet identified.

This establishes `0x14EF4` as the first channel's upper limit in a paired, two-channel clamp operation within that handler. It is not used as an index or direct lookup query in this path. The runtime calculation's physical domain and any relationship between its two clamp selections and the later state outputs remain unresolved.

Donor values at the same raw number collide with `Cxx_l_v_lamb_thd` (mV, `x*1`) in both donor A2Ls and with `Cxx_h_thd_tra_acel_ok` (m/s²) in M4R-746. Their conflicting donor domains are a good illustration of why numeric equality alone cannot label the EL19A scalar.

## Combined assessment

| Target address | Direct target role now established | Still unresolved |
|---|---|---|
| `0x14ED4` | First UWORD of a sentinel-selected output pair written by `sub_562D4` to `FFFF8AA6/FFFF8AA8`; first caller reads at `0x055C8A/0x055C92` copy both words to local stack slots | Sentinel meaning and later uses in `sub_55518`, physical units/domain |
| `0x14EF4` | Upper clamp limit for the first of two signed intermediates in the `loc_56B3C` handler; paired with lower `0x14EF8` and second-channel bounds `0x14EF6/0x14EFA` | Handler dispatch/caller, physical domain, relation to subsequent `FFFF8B70/72` outputs |

## Next bounded action

Next, trace the branch-selected GBR working pair at offsets +0/+2 after `0x055DB2`, and resolve the dispatching caller for pointer-table entry `0x2195C`. Keep the byte-level readers of `FFFF8B70..FFFF8B73` separate: `sub_40F18` reads the high byte at `FFFF8B70` (PC `0x041086`) and uses it scaled by four in arithmetic contributing to a value stored at `FFFF1000+0x14` (PC `0x041102`); the code around `0x0C14EE` reads low byte `FFFF8B71`, subtracts `0x10` and passes it to generic helper `sub_22A8C`; the code at `0x04C84A` reads low byte `FFFF8B73`, shifts it by two and compares it to `UWORD[FFFF1D44]`; `sub_4CEB8` at `0x04CED2` reads high byte `FFFF8B72` and compares it to `UWORD[FFFF2BD6]`, affecting its branch. These are proven byte uses, not proof of a physical domain. Do not promote the M4R RPM, mV or acceleration labels.


## 2026-12-04 call-graph and output-consumer correction

The first draft incorrectly described the `0x14EF4` reader as part of `sub_56AAA`. The corrected target call graph is:
- `sub_2A024` calls `sub_57E62` (reset of `FFFF8B64` state) then `sub_56AAA` (initializes a different `FFFF8A38` block and returns).
- ROM pointer-table entry `0x2195C` contains `0x00056B38`; that stub branches into a separate handler body at `loc_56B3C`, which sets GBR to `FFFF8B64`. That handler contains the `0x14EF4` read and clamp logic. The entry dispatcher is `sub_20DCE`, called by `INT_TRAPA62` at `0x0250A8`. At `0x02120C`, it sets a count of `0x7A` (122) and the pointer-table base `0x2187C`; its loop at `0x021210–0x021218` loads and calls each longword entry, incrementing the pointer by four. Entry `0x2195C` is `(0x2195C-0x2187C)/4 = 56`, the zero-based 57th callback. The pointer `0x00056B38` is called at iteration 56 and branches into `loc_56B3C`. Thus the call chain is `INT_TRAPA62 -> sub_20DCE -> callback table[56] -> loc_56B38 -> loc_56B3C`.

The first independent byte-level consumers of the later handler state are now identified:
- `FFFF8B70` high byte: `sub_40F18`, PC `0x041086`; shifted left two and combined with other terms before a bounded word is stored at `FFFF1000+0x14` (PC `0x041102`).
- `FFFF8B71` low byte: PC `0x0C14EE`; decremented by `0x10` and passed as a signed argument to generic routine `sub_22A8C`.
- `FFFF8B73` low byte: PC `0x04C84A`; shifted left two and compared with a state word at `FFFF1D44`.
- `FFFF8B72` high byte: `sub_4CEB8`, PC `0x04CED2`; compared with a state word at `FFFF2BD6`, steering a branch.

These accesses are byte-specific (the target is big-endian), and several readers use only one byte of the produced UWORD. They do not by themselves establish a physical unit or calibration domain.


### 0x14ED4 caller/output buffer join

The call at `0x055820` is from `sub_55518`. The caller's GBR is `FFFF8A34`; it constructs the output pointer `GBR+0x72 = FFFF8AA6` and passes that stack pointer slot to `sub_562D4`. The callee's output stores at `0x0564A0/0x0564A2` therefore write the fallback pair to `FFFF8AA6/FFFF8AA8`. The same caller first reads the words back at `0x055C8A/0x055C92`, staging them at local stack offsets `0x50/0x52`. The next unresolved edge is the use of those local staged words within the rest of `sub_55518`; no physical domain is assigned.


### 0x14ED4 pair — indexed caller use

Within `sub_55518`, the two output words at `FFFF8AA6/FFFF8AA8` are copied to local stack slots `SP+0x50` and `SP+0x52` (PCs `0x055C8A/0x055C92`). A two-entry loop at `0x055D00–0x055DC8` selects among several alternative word pairs using per-entry status bytes. In the path gated by `GBR+0xB4 == 0` and nonzero `U8[SP+0x54+r7]`, the handler loads `UWORD[SP+0x50 + 2*r7]` at `0x055D78` and writes it to `UWORD[GBR + 2*r7]` at `0x055DB2`. Thus the `0x14ED4/0x14ED6` fallback pair is not merely returned; it can populate a two-element GBR working pair under that branch. The alternative branches source other stack or GBR arrays, so this does not establish an unconditional assignment or physical meaning.


### 0x14ED4 pair — first consumers in the GBR working block

The two-entry selection is followed immediately by a target-side clamp sequence in the same `sub_55518` caller:
- `0x055DD8` reads `UWORD[GBR+0]`; `0x055DDA` reads `UWORD[0x9184]`. The compare/branch at `0x055DE0–0x055DE4` selects the lower of those two values and stores it at `GBR+0x64` (`0x055DE6`).
- `0x055DE8` reads `UWORD[GBR+2]` and applies the same upper-cap operation against `UWORD[0x9184]`, storing at `GBR+0x66` (`0x055E08`).
- `0x055E0C–0x055E20` then applies a floor operation using `UWORD[0x9182]` to the first capped value and stores the result at `GBR+0x68`.
- `0x055E22–0x055E2C` applies the same floor operation to the second capped value and stores it at `GBR+0x6A`.
- At `0x055E32–0x055E3C`, the final first value (`GBR+0x68`) is compared with original `GBR+0`; the inverted equality result is stored as a change flag at `GBR+0x97`. At `0x055E3E–0x055E4C`, the second final value (`GBR+0x6A`) is compared with original `GBR+2`; its change flag is stored at `GBR+0x98`.

This pins the immediate role further: the fallback pair can feed a two-channel working pair, each member is capped by the word at `0x9184`, then floored by the word at `0x9182`, and per-member changed flags are produced. The physical meaning/units of either bound, and the downstream meaning of the final pair at `GBR+0x68/+0x6A`, remain unknown. The ROM constant values are not inferred from their addresses.


### 0x14EF4 handler dispatch — resolved

`INT_TRAPA62` calls `sub_20DCE` at `0x0250A8`. `sub_20DCE` starts its callback sweep at `0x02120C`: R13 is set to `0x7A` (122), R14 to pointer-table base `0x2187C`, and the loop at `0x021210–0x021218` loads a longword function pointer, invokes it with `jsr @r2`, increments the table pointer by four in the delay slot, decrements the count and repeats. Entry `0x2195C` is zero-based callback index `(0x2195C-0x2187C)/4 = 56` (the 57th callback). Its longword `0x00056B38` is invoked, and that stub branches to `loc_56B3C`, the handler reading `0x14EF4`. The actual execution chain is therefore `INT_TRAPA62 -> sub_20DCE -> table[56] -> loc_56B38 -> loc_56B3C`.

This proves the handler's scheduler context, but does not identify the physical source/domain of the computed values or the operational meaning of the two-channel clamp.


### 0x14EF4 clamp-to-ratio-to-output trace

The selected upper/lower clamp results are at `FFFF8BCA` and `FFFF8BCC` (`GBR+0x66/+0x68`). Each is then used as a divisor in a signed ratio:
- Channel 1: `R1 = UWORD[SP+0x70] * 0x6400` via `MUL.L`; `R0 = UWORD[FFFF8BCA]`; call `sub_21AC0` at `0x057C56`. The helper performs signed `R1/R0` division and returns the quotient in R0. A zero divisor bypasses the helper and selects `0xFFFF`. Result staged at `FFFF8BD2` (`GBR+0x6E`).
- Channel 2: `R1 = UWORD[SP+0x74] * 0x6400`; `R0 = UWORD[FFFF8BCC]`; call at `0x057C76`; zero divisor selects `0xFFFF`. Result staged at `FFFF8BD4` (`GBR+0x70`).
- The two results are individually capped by UWORD limits `[0x917E]` and `[0x9180]`, producing `FFFF8BD6/FFFF8BD8` (`GBR+0x72/+0x74`), then written as a UWORD pair at `FFFF2118/FFFF211A` in PCs `0x057CDC/0x057CDE` and `0x057CEC`.

This establishes that `0x14EF4` participates in a two-channel divisor-clamp/ratio path whose capped outputs enter the `FFFF2118` pair. Neither the physical units of the numerator/denominator nor the semantics of the output record are established here.


### FFFF2118 output-block handoff

The `FFFF2118/FFFF211A` UWORD pair is at the head of a 28-byte state block. At `0x020F54–0x020F5A`, a caller sets `R2=FFFF2118` (source), `R1=FFFF2134` (destination), and the JSR delay slot supplies `R0=0x1C` bytes; it calls `sub_22008`. The helper is a table-dispatched unrolled longword block-copy routine, so it copies `FFFF2118..FFFF2133` to `FFFF2134..FFFF214F`, including the two ratio outputs in the first four bytes. This is a snapshot/copy handoff, not a semantic transformation. Further interpretation of the pair in the receiving block is not yet established.


### FFFF2134/FFFF2136 state comparison within the 0x14EF4 handler

Before calculating the new ratio outputs, `loc_56B3C` compares the two UWORDs in the separate `FFFF2134` block against the bound pair at `0x917E/0x9180`:
- Channel 1: `0x057AFE` reads `UWORD[FFFF2134]` and compares it with `UWORD[0x917E]`; on the alternate branch, `0x057B1A` compares the same state word with `UWORD[0x9180]`. The outcomes are combined with the sign/state value at `GBR+0x2C` and the flag at `GBR+0xB4`; status byte `GBR+0xB0` is written at `0x057B2C`.
- Channel 2: `0x057B44` reads `UWORD[FFFF2136]` and compares it with `UWORD[0x917E]`; the alternate branch at `0x057B60` compares it with `UWORD[0x9180]`. These outcomes are combined with `GBR+0xB8` and the sign/state value in R10; status byte `GBR+0xB1` is written at `0x057B76`.

A separate call at `0x020F5A` copies the 28-byte block `FFFF2118..FFFF2133` to `FFFF2134..FFFF214F`; thus the generated pair at `FFFF2118/FFFF211A` and the pair read at `FFFF2134/FFFF2136` are corresponding fields in two block buffers. This supports a persistent state/snapshot comparison interpretation at the dataflow level. The exact ordering between that copy operation and the `INT_TRAPA62` callback sweep is not established here, so the source buffer may reflect a previous completed update or another scheduler phase; do not claim a cycle order.


## 2026-12-04 — final bounded consumer and scheduler-order reconciliation

### SC-2680 (0x14ED4) — output pair and persistent-field boundary

The conditional output pair is selected into the two-element working pair at GBR+0/+2 in the caller loop (0x055D00–0x055DC8). The loop reads UWORD[SP+0x50+2*R7] at 0x055D78 and conditionally stores it at GBR+2*R7 at 0x055DB2; the pair is bounded independently:
- 0x055DD8–0x055DE6: first member upper-capped by UWORD[0x9184], stored at GBR+0x64;
- 0x055DE8–0x055E08: second member receives the same upper cap, stored at GBR+0x66;
- 0x055E0C–0x055E20: first member is floored by UWORD[0x9182], final stored at GBR+0x68;
- 0x055E22–0x055E2C: second member is floored by UWORD[0x9182], final stored at GBR+0x6A.

With GBR=FFFF8A34, the final pair is FFFF8A9C/FFFF8A9E. The routine compares each final word against the corresponding input/current word at FFFF8A34/FFFF8A36 and writes flags:
- 0x055E3C → FFFF8ACB = 1 iff first final word differs from the original first word;
- 0x055E4C → FFFF8ACC = 1 iff second final word differs from the original second word.

The separate initializer sub_56AAA sets GBR=FFFF8A38, then loads R6 with absolute FFFF8A34 at 0x056AB6 and writes the default word 0x6400 to FFFF8A34 and FFFF8A36 at 0x056AC6/0x056AC8. The first default equals raw 0x14ED4 (0x6400); this is a cross-routine default-value correspondence, not proof of physical units.

**Static consumer boundary:** in the pinned listing, the only routine proven to set GBR=FFFF8A34 is sub_55518; it writes the final pair and change flags and uses those fields internally for its own comparisons. The other code occurrences of offsets GBR+0x68/0x6A/0x97/0x98 execute under different GBR bases. No independent consumer of absolute FFFF8A9C/FFFF8A9E/FFFF8ACB/FFFF8ACC is established by the direct/static xref pass. The caller resumes with GBR restored to FFFF33CC and does not directly read those final fields in its continuation. Keep their physical domain unresolved; do not infer it from the donor-side rpm collisions.

### SC-2684 (0x14EF4) — prior-snapshot ordering and status-byte consumers

The previous/receiving block ordering is now exact. In sub_20DCE, called from INT_TRAPA62:
1. At 0x020F54–0x020F58, R2 is set to source FFFF2118, R1 to destination FFFF2134, and R6 to sub_22008.
2. The call occurs at 0x020F5A; the delay slot at 0x020F5C sets byte count 0x1C.
3. sub_22008 dispatches an unrolled longword copy, transferring 28 bytes from FFFF2118..FFFF2133 to FFFF2134..FFFF214F.
4. Only after the remaining update steps does sub_20DCE start the 122-entry callback loop at 0x02120E using pointer table base 0x2187C. Entry index 56 is ROM slot 0x2195C = 0x00056B38, which branches to loc_56B3C.

Therefore, for this callback pass, the handler reads FFFF2134/FFFF2136 as the **pre-sweep snapshot** of the previous FFFF2118/FFFF211A output pair. The old “scheduler ordering unknown” note is superseded by this direct instruction order.

Status outputs:
- Channel-1 status is stored at 0x057B2C to GBR+0xB0 = FFFF8C14. The same handler reads it at 0x057B78 and tests >= 1 at 0x057B7C; this determines whether the subsequent GBR+0x24 value is zero or taken from GBR+0x2C before downstream output formation.
- Channel-2 status is stored at 0x057B76 to GBR+0xB1 = FFFF8C15. No load from GBR+0xB1 is present in this FFFF8B64 handler. Other literal GBR+0xB1 load sites in the image run with other GBR bases and are not evidence of a read from FFFF8C15. The reset helper sub_57E62 also does not initialize offsets +0xB0/+0xB1.

**Terminal boundary:** FFFF8C14 has a proven same-handler consumer; the first independent consumer of FFFF8C15 is not identified. The ratio output pair has a proven prior-cycle snapshot comparison and status-generation path, but its ultimate physical unit/domain is still not established. No donor unit is transferred.

### WO90035 closeout decision

The bounded task is complete: both scalars have target-side runtime roles, caller/output staging, clamp/limit relationships, first meaningful readers where present, and explicit static unresolved endpoints where no independent reader was proven. The remaining unknowns are physical ECU domain and downstream consumer(s) beyond the pinned direct-reference boundary; they are recorded rather than guessed. No XML/calibration semantics changed.

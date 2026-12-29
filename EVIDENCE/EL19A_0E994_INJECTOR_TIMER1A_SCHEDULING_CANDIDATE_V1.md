# EL19A 0x0E994 — RPM-indexed control-limit candidate (corrected)

**Target:** VERSA `f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, big-endian, 1 MiB  
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** PROVISIONAL LABEL — RPM-indexed control-limit/correction input. Retain raw UBYTE cells.

> **Correction:** The earlier “Injector Timer-1A Scheduling Interval Curve” interpretation in this record was incorrect and is withdrawn. The cited `0x4D02C` code is a diagnostic/status routine, not the injector Timer-1A service task. No target evidence in this trace connects `0x0E994` to Timer-1A, the injector Timer-8 compare bank, injector pulse duration, or ignition dwell.

## Proposed definition label

**[P] RPM-Indexed Control Limit / Correction Curve (0x0E994)**

- Storage: 8 × UBYTE, byte elements.
- Raw target bytes: `AA AA B4 BE BE BE C8 C8` = `[170, 170, 180, 190, 190, 190, 200, 200]`.
- Query: `U8[FFFF85A9]`, target-defined as engine speed at 25 RPM/count.
- Lookup helper: `sub_22DF8`; its fixed 8-point query grid is raw `0, 32, 64, 96, 128, 160, 192, 224`, equivalent to 0–5600 RPM in 800-RPM steps.
- Keep raw UBYTE Z values. Do not import donor scaling or assign milliseconds, crank degrees, injector pulsewidth, duty cycle or dwell units.

## Target reader and selector

At PC `0x4FEAE`, the selected branch loads `R4=0x0E994` through `off_4FF30`, then branches to `loc_4FED2`. The caller supplies `R5=U8[FFFF859C+0x0D]=U8[FFFF85A9]`; `0x4FED8` calls `sub_22DF8`.

The `0x0E994` branch is conditional:
- `U8[FFFF34C1+0x57].bit7` must be clear;
- the GBR-relative status byte at `+0x51` must have bit 5 set and bit 6 clear.

Other selector states choose a different source: `0x0E98C` or the byte at `0x87DC`. The alternative `0x0E98C` vector is eight copies of `0x8C`; this supports a distinct conditional branch rather than treating `0x0E994` as an unconditional RPM schedule.

## Result destination and downstream use

After lookup, the result is clamped to a maximum of `0xE0`, shifted left once, and stored as a UWORD at `FFFF1054+0x554 = FFFF15A8` (store at PC `0x4FEF2`).

The separate routine beginning at `loc_4AA7C` reads `U16[FFFF15A8]` at PC `0x4AAE6`. It combines that limit with:
- an engine-speed-derived term, selected from `U16[FFFF84F8]` or `U16[FFFF85B2]` according to `FFFF99F0.bit6`;
- the minimum of four words at `FFFF1D24, FFFF1D26, FFFF1D28, FFFF1D2A`;
- the additional bound at `FFFF1D60`.

The result is clamped, compared against twice the derived value, and passed through `sub_21AC0` and `sub_21D18`. The routine writes derived bytes to `FFFF1D15` and `FFFF1D3A` (GBR=`FFFF1D12`, offsets `+3` and `+0x28`).

This proves the curve is an RPM-indexed input to a conditional bounded-control calculation. It does not yet identify the higher-level feature or prove that the output controls injection, spark, throttle, a physical timer, or a particular actuator.

## Donor-map and release boundaries

- The M4R dwell family (`ip_td`, `ip_td_fac`, `ip_td_fac_max/min`, `ip_td_st_fac`, `ip_td_temp_fac`, `ip_td_mpl`) has not been matched to this target object.
- The VQ40/SH7058 XDF's injector dead-time and minimum-pulsewidth entries are separate donor objects; they do not establish this curve's function.
- The current checked-in V23 XML/XDF snapshot has no `0x0E994` entry. This evidence update does not rewrite that older snapshot.

## Next bounded discriminator

Trace the writers/readers and branch role of the five bound words `FFFF1D24..FFFF1D2A` and `FFFF1D60`, then enumerate downstream readers of `FFFF1D15` and `FFFF1D3A`. That is the shortest remaining route to identifying the control feature. Do not repeat the completed injector fuel calculation or infer a Timer-1A relationship from timer register names elsewhere in the ROM.

## Decision

**Keep the provisional label and move on from the Timer-1A hypothesis.** Confidence is high for the RPM query, selector, result destination and bounded downstream calculation; moderate for the descriptive “control limit/correction” role; low/unassigned for the higher-level feature and physical units.


## Additive follow-through — bound input at FFFF1D60

The downstream bound used by `loc_4AA7C` is not an isolated scalar. The global RAM xref identifies two writer paths to `U16[FFFF1D60]`:

- `sub_4F6DE`, store at PC `0x4FBAA`;
- `sub_4FBC2`, store at PC `0x4FCA2`.

These routines also populate the neighbouring `FFFF1D58/1D5A/1D5C/1D5E` words. In `sub_4FBC2`, the sequence uses four separate 16-point UBYTE lookups at ROM `0x0F33E`, `0x0F34E`, `0x0F35E`, and `0x0F36E`, all queried from `U8[FFFF84B8]` via `sub_22E10`; each lookup is combined with a shared UWORD at `FFFF1054+0x2FA` and fixed-point arithmetic before the state stores. The sibling `sub_4F6DE` also writes the same five-word group by a separate path, including an RPM-query lookup at `0x0E4CC`.

This makes the `0x0E994`-derived bound part of a wider multi-input, state-dependent calculation. It does not prove an injector or ignition output. The nearest unresolved discriminator remains the four-word min-array read at `FFFF1D24..FFFF1D2A` (its dynamic writer path is not represented in the current global xref) and the eventual readers of output bytes `FFFF1D15` / `FFFF1D3A`.


## Additive follow-through — four-word minimum array and result bytes

### Four-word input array: `FFFF1D24..FFFF1D2A`

At the consumer in `loc_4AA7C`, GBR is explicitly set to `FFFF1D12` (PCs `0x4AA84–0x4AA86`). The code then forms a pointer from that GBR base, adds `0x12`, and loops exactly four times:

- `R4 = GBR + 0x12 = FFFF1D24` at the loop setup.
- Four UWORD loads at `0x4AAB6`, pointer step `+2) between loads.
- The running minimum is retained in R14.
- A fifth UWORD bound, `FFFF1D60`, is compared against that minimum immediately afterward (PCs `0x4AAC6–0x4AACE`).

This confirms four consecutive runtime UWORD bounds followed by a separate fifth bound. It does **not** prove that the four entries are cylinder-specific, injector-specific, or ROM calibration cells.

### Producer disposition

The pinned Stage-16 listing and the WO65118 global RAM xref do not expose a direct fixed-address writer for `FFFF1D24/26/28/2A`. The addresses appear as BSS/reserved bytes in the listing, with no dedicated symbol or direct static xref rows. The consumer uses a computed pointer, so a writer may still be reached through an indexed store, pointer table, block copy, or other transport that WO65118 explicitly does not model. Do not classify these four slots as dead, constant, or non-tunable. Their producer remains unresolved.

The known writers of `FFFF1D60` remain distinct: `sub_4F6DE` at `0x4FBAA` and `sub_4FBC2` at `0x4FCA2`. These write the neighbouring five-word group `FFFF1D58..FFFF1D60`; they are not demonstrated writers of the four-word minimum array.

### Meaning of the two result bytes

The same routine writes two outputs under GBR=`FFFF1D12`:

- `FFFF1D15` at PC `0x4AB50` receives the second signed-division helper result after it is clamped to 4..176 and arithmetically shifted right twice. This establishes a bounded derived byte, not its physical unit.
- `FFFF1D3A` at PC `0x4AB5E` receives the first division-helper result saved on the stack. If `bit 3` of `FFFF3628+0x0A` is clear, the routine substitutes the literal value 3 before the store.

The helpers `sub_21AC0` and `sub_21D18` implement signed division using the SH-2 `div1` sequence. The divisor passed to each call is `0xB4`; the sequence and range checks establish arithmetic normalization/limiting, but no physical conversion or feature identity.

### Consumer check and false-positive exclusion

No additional in-ROM reader of `FFFF1D15` or `FFFF1D3A` is established by the static xref/listing pass. The apparent `GBR+0x28` read at PC `0x23CF4` is unrelated: its enclosing `sub_23B50` sets GBR to `FFFFB5E6`, making that effective address `FFFFB60E`, not `FFFF1D3A`. Likewise, `sub_45DC` sets GBR to `FFFF7218`; its `GBR+0x28` read is not a consumer of `FFFF1D3A`.

The branch thunk `loc_4AB6C` is an entry in the function-pointer table at ROM `0x21980`. This establishes table-dispatch membership, but not a particular timer, ISR, or injector task identity.

### Bounded conclusion

The four-word array is a runtime minimum-bound input to a conditional RPM-indexed calculation. Its producer and physical/function identity are still open. `FFFF1D15` and `FFFF1D3A` are derived state outputs; their downstream consumers are not established by the reviewed static references. Keep `0x0E994` as a provisional RPM-indexed control-limit/correction curve, with raw UBYTE values and no Timer-1A, injector pulsewidth, or dwell attribution.


## Additive follow-through — adjudication of every unresolved FFFF1D12 indexed access

I checked all 37 rows in `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` that explicitly carry `base=ffff1d12`. None resolves to an access within the four-word array offsets `+0x12..+0x18`.

### Indexed byte mutations resolved by their local index construction

| Function / PCs | Resolved index(es) | Effective destination(s) | Operation |
|---|---:|---|---|
| `sub_422BA`: `0x422F8, 0x422FC` | `0xFF, 0xFE` | `FFFF1E11, FFFF1E10` | AND masks |
| `sub_454AE`: `0x454DA, 0x454DE, 0x45582, 0x455AE` | `0xD4, 0xD3` | `FFFF1DE6, FFFF1DE5` | AND/OR flag bits |
| `sub_5AACA`: `0x5ACC8` | `0xB8` | `FFFF1DCA` | AND flag bit |
| `sub_5BA8A`: `0x5BB10, 0x5BB12, 0x5BB32, 0x5BB34, 0x5BB4E, 0x5BB90` | `0xA3` | `FFFF1DB5` | AND/OR flag bits |
| `sub_9C194`: 22 indexed writes | `0x97, 0x98, 0x99, 0x9D, 0xB5` | `FFFF1DA9, FFFF1DAA, FFFF1DAB, FFFF1DAF, FFFF1DC7` | AND/OR flag bits |
| `sub_9EF84`: `0x9EFA0` | `0xBA` | `FFFF1DCC` | OR flag bit |

For `sub_9C194`, the index sequence is built explicitly from the initial UBYTE `0xB5` (decremented to `0x9D), then `0x97), `0x98), `0xB5), and `0x99`; other branches use the literal offsets listed above. These are state/status flag bytes in the high part of the structure, not the UWORD bound slots.

### Indexed UWORD read candidate resolved

The remaining unresolved `FFFF1D12)-based word access is `sub_969C2` at PC `0x96BEE`. Its local code sets `R3=FFFF1D12` and the unconditional branch delay slot sets `R0=0x30`; therefore the effective read is:

`UWORD[FFFF1D12 + 0x30] = UWORD[FFFF1D42]`

It is not a read of `FFFF1D24..FFFF1D2A`.

### Bounded disposition after the 37-row review

All explicitly based unresolved indexed accesses in WO65118 that could have hidden a writer through `GBR=FFFF1D12` have now been resolved to other addresses. Together with the corrected static xref, this leaves **no identified direct, GBR-indexed, or register-indexed writer** to the four-word minimum array in the examined access inventories.

This is a materially stronger negative than the earlier “unknown producer” statement, but it is still bounded: WO65118 documents that computed-pointer roots, pointer-table transports, block-copy and `movca.l` paths are not modeled. Those mechanisms remain the only unclosed writer classes in this pass. Keep the four UWORD slots live/unknown rather than calling them dead or constant.

## Additive follow-through — computed-index producer found for FFFF1D24..FFFF1D2A

The earlier bounded negative for direct/GBR/register-indexed xref rows is superseded by this positive resolution of the computed-index path. The WO65118 unresolved inventory had the relevant instructions, but could not assign their effective address without carrying the routine's register state.

### Four-slot caller loop

At 0x47B18–0x47B28, the wrapper code establishes:
- R14 = 0 and R13 = 4 (0x47B1A, 0x47B1C);
- R4 = R14 at 0x47B1E;
- increments the loop counter at 0x47B20;
- calls sub_47988 at 0x47B22;
- compares the incremented counter against 4 at 0x47B26 and repeats while less than 4.

Therefore, the call supplies channel indices 0, 1, 2, 3 exactly once each in this loop. This is a four-channel software loop; the index order alone does not establish physical cylinder numbering or firing order.

### Effective address and both value paths

sub_47988 establishes GBR = FFFF1C6C at 0x47990–0x47992. Its input R4 is zero-extended into R7 (0x47996) and copied to R14, then shifted left once (0x47998–0x4799A), so the byte offset is 2 × channel_index.

The routine creates a one-bit channel selector (R2 = 1 << index) and tests it against U8[FFFF1C70] (0x4799C–0x479B2). It then has two paths into the same UWORD destination:

1. **Selector bit clear — direct candidate path.** At 0x479B6, load U16[FFFF1D6E] using the established GBR base. The routine adds 0xB8 to GBR, moves the doubled index into R0, then stores R6 at 0x479C2:
   U16[FFFF1C6C + 0xB8 + 2×index] = U16[FFFF1D6E].

2. **Selector bit set — adjusted candidate path.** The branch at 0x479B2 enters the calculation at loc_47A0C. It combines per-index RAM inputs with the existing word at FFFF1D6E, calls sub_223FC and then sub_543CC, and stores the returned UWORD at 0x47A68 using the same effective address:
   U16[FFFF1C6C + 0xB8 + 2×index] = adjusted_result.

Both paths converge at the common tail 0x47A6A–0x47A76, which stores the saved R6 value to FFFF1C6C + 0xB0 + 2×index (the companion slots FFFF1D1C/1D1E/1D20/1D22). The saved value is branch-specific: the direct path carries U16[FFFF1D6E], while the adjusted path carries the capped intermediate produced at loc_47A0C–0x47A52. It is therefore incorrect to describe the companion bank as a simple copy of FFFF1D6E in every mode.

Since FFFF1C6C + 0xB8 = FFFF1D24, the four array destinations are:

| Channel loop index | Effective UWORD destination | Source path |
|---:|---|---|
| 0 | FFFF1D24 | FFFF1D6E or adjusted result |
| 1 | FFFF1D26 | FFFF1D6E or adjusted result |
| 2 | FFFF1D28 | FFFF1D6E or adjusted result |
| 3 | FFFF1D2A | FFFF1D6E or adjusted result |

### Nearby indexed stores excluded from the four-slot array

The other indexed word stores in this local routine window do not alias the four-slot range:
- 0x47A68 is the second branch's writer to the same FFFF1D24 + 2×index slot (not a separate array).
- 0x47A76 writes the companion bank at FFFF1D1C + 2×index.
- 0x47AD4 uses R14 = FFFF1054 and offset 0x542, not the target array.
- 0x47B0A uses R14 = FFFF1054 and offset 0x54C, not the target array.
- 0x47B14 uses R13 = FFFF1D12 and offset 0x44, landing at FFFF1D56, not the target array.

### Updated disposition

**Producer: RESOLVED — HIGH confidence.** The pinned listing establishes the four-iteration caller, the zero-based channel index, the doubled UWORD stride, the GBR base, and both mutually exclusive stores into all four expected addresses. The corrected xref's 0x479C2 row is the direct-path writer; the previously missed 0x47A68 indexed store is the alternate-path writer.

**Functional label: provisional.** These are four-channel runtime bound/correction words consumed as a minimum by loc_4AA7C. The target uses FFFF1C70 to select direct versus adjusted per-channel computation, and a separate path establishes that this status byte participates in ATU-II compare-state arithmetic. That is useful architectural context, but it does not prove that these four words are per-cylinder injector limits, timer compare values, or any other specific physical quantity. Do not attach a timer, injector, spark or dwell unit.

The remaining question is now the meaning and ultimate effect of the per-channel adjusted bound, not whether the four slots have a producer. No XML, XDF, ROM, or calibration bytes were changed.
### Companion-bank value correction / adjusted-path inputs

The companion-bank note above is deliberately branch-specific. On the selector-set path, loc_47A0C forms an intermediate from U16[FFFF1598] (read as FFFF1054+0x544), U16[FFFF1106 + 2×index], and U16[FFFF11CC + 2×index]. The arithmetic first forms the signed difference:

`delta = U16[FFFF1598] + U16[FFFF1106 + 2×index] − U16[FFFF11CC + 2×index]`.

For non-positive delta, R6 is set to zero. For a positive delta, the routine multiplies it by U8[0xF050 + index], passes the product through sub_223FC, applies a UWORD cap, then passes that result as the R4 input to sub_543CC. The returned R0 is the adjusted value stored in the selected FFFF1D24..FFFF1D2A slot; the pre-transform R6 intermediate is what reaches the companion FFFF1D1C..FFFF1D22 slot. The precise sub_223FC argument contract for this callsite and the semantic identity/units of these input words remain open.

`FFFF11CC + 2×index` is also independently known as an output written by sub_4B498 in the fuel-related per-channel processing path. This establishes a cross-reference from that per-channel result into the adjusted-bound calculation; it does not by itself prove that the four bound words are injector pulsewidths or that sub_4B498's output has a particular physical unit.

### Normalized adjusted-candidate arithmetic

The helper contracts now permit a more explicit equation for the selector-set path. For nonnegative product operands, sub_223FC applies a total arithmetic shift of 7 bits (one leading shift plus the six-shift sub_223FE body; see the existing WO64829 helper trace). Thus, for channel i:

`delta_i = U16[FFFF1598] + U16[FFFF1106 + 2*i] - U16[FFFF11CC + 2*i]`.

`scaled_i = min(0xFFFF, floor(delta_i * U8[0xF050 + i] / 128))` when delta_i is positive; `scaled_i = 0` when delta_i is exactly zero; `scaled_i = 0xFFFF` when delta_i is negative.

The value passed to sub_543CC is scaled_i. Its established ROM-parameterized transform uses A=0x3614, B=0x0F7A, C=0x2B8E, D=0x1D46 (ROM UWORDs at 0x93DA/0x93DE/0x93DC/0x93E0) and returns:

`max(scaled_i, min(0xFFFF,floor((scaled_i*A + B*100)/2^14)), min(0xFFFF,floor((scaled_i*C + D*100)/2^14)))`.

This makes the selector-set path a **signed per-channel difference followed by a positive-only scaling path and a floor/raise transform**. Negative differences become a `0xFFFF` candidate, consistent with a non-limiting sentinel in the subsequent minimum operation; the exact intended sentinel semantics remain provisional. The common consumer still takes the minimum across the four transformed channel candidates and the separate FFFF1D60 bound. The source semantics/units of FFFF1598, FFFF1106+2*i and U8[F050+i] are still not assigned.

**Cross-system input link:** U16[FFFF11CC+2*i] is written by sub_4B498, which reads a channel-selected U16 from the fuel-loop state and performs separate multiply/round/clamp arithmetic. This now proves that one input to the adjusted-bound calculation is derived from the per-channel fuel-processing path. It does not identify the adjusted-bound output as injector pulsewidth: loc_4AA7C consumes the min-selected result for its separate qualification calculation, and the later physical sink of FFFF1D15/FFFF1D3A remains unproven.
### FFFF11CC provenance strengthened — per-channel accumulator

The local writer body at sub_4B498 (0x4B498–0x4B582) resolves the role of one adjusted-path input more precisely:
- GBR is established as FFFF1054; R4 is the numeric channel index and is doubled into R14 (2×channel).
- It reads U8[FFFF1247] (base +0x1F3), U8[FFFF124C] (+0x1F8), U16[FFFF134E] (+0x2FA), and U8[FFFF85EB]. The signed difference FFFF1247 − FFFF85EB is multiplied by FFFF124C and passed through sub_223FE (the six-bit signed shift path).
- That result is combined with U16[FFFF119C + 2×channel] at 0x4B4F2, further scaled through sub_2240C and sub_22448 with U16[FFFF134E], then added to the prior U16[FFFF11CC + 2×channel] read at 0x4B524.
- The sum is bounded to signed 16-bit range (−32768..32767) and written back to FFFF11CC + 2×channel at 0x4B554.

Thus FFFF11CC+2×channel is a **per-channel signed accumulator / filtered state** updated from the fuel-loop channel quantity and other factors. It feeds the selector-set adjusted-bound calculation as a subtractive term. Its engineering meaning and unit remain unresolved. The adjacent transfer at 0x4B55E–0x4B566 is separate: it copies FFFF1D66+2×channel to FFFF15C8+2×channel.

**Historical status at this checkpoint:** the reads of FFFF1106+2×channel and FFFF1598 had been found, but their writers were still open. The next section supersedes that producer-open status. FFFF1106 and FFFF11CC are distinct four-word banks.
### Remaining adjusted-path input — FFFF1106+2×channel writer unresolved

The adjusted branch's second channel-specific input is now confirmed at the instruction/effective-address level, but its producer is not yet identified.

- At 0x47A0C, R4 is loaded with FFFF1054 and the signed immediate -0x4E is zero-extended to 0xB2. At 0x47A20, R2 becomes FFFF1054+0xB2 = FFFF1106. At 0x47A22, `mov.w @(r0,r2),r5` reads U16[FFFF1106+2×channel], with R0=R14=2×channel.
- This is distinct from the immediately following U16[FFFF11CC+2×channel] read at 0x47A26 (base FFFF1054+0x178), and from the shared U16[FFFF1598] reference at 0x47A16 (base FFFF1054+0x544).
- The apparent direct GBR+0xB2 store at 0x567A6 is rejected: the function map gives sub_5667C GBR=FFFF8A88 at 0x5668E, so that instruction writes FFFF8B3A, not FFFF1106.
- The currently reviewed indexed-store candidate groups do not supply a writer: the timer/ATU ISR stores adjudicated in the prior pass target offsets such as 0x216, 0x23C, 0x348 and 0x46A; sub_28C36's inspected indexed stores target its separate 0x480–0x48A block; sub_388B4 targets 0x64A–0x65C; sub_51E48 and sub_5B772 target other state fields (including 0x182, 0x2CC/0x366/0x37C and 0x3EA–0x496). These are candidate-cluster exclusions, not a whole-program negative.
- No matching writer was found by literal-reference search for FFFF1106, and the current unresolved-index inventories do not independently recover this computed +0xB2 address as a store.

**Historical disposition (superseded below): LIVE READ / PRODUCER OPEN.** At this point the four-channel loop was confirmed to read one UWORD per channel from FFFF1106..FFFF110C, but its writer had not yet been identified. The following instruction-level trace closes that gap.
### Exact-displacement audit — all literal GBR+0xB2 candidates rejected

A second pass searched the pinned annotated listing for every code reference using a literal GBR displacement of 0xB2 / 0x00B2, rather than only searching for a literal `mov #0xB2` offset construction. The only literal GBR+0xB2 stores encountered are not writers to FFFF1106:

- **0x567A6** (`sub_5667C`): GBR=FFFF8A88 from 0x5668E, so the byte store targets FFFF8B3A.
- **0x2959E** (`sub_28C36`): the function's GBR map contains only FFFF1E54 and FFFF3614 phases; neither can resolve the store to FFFF1106. The function does not establish GBR=FFFF1054.
- **0x6ECA0** (`sub_6EBF8`) is a read, not a writer. At this PC GBR is still FFFFA074 (established at 0x6EBFE); the later switch to FFFF2150 occurs at 0x6F198. Its effective address is FFFFA126, not FFFF1106.

Therefore there is no identified literal GBR+0xB2 writer to the FFFF1054 block. This strengthens the bounded negative for fixed-displacement writes, but it does not close the computed-index, register-derived-pointer, copy/fill, DMA or callback transport cases. The exact producer for U16[FFFF1106+2×channel] remains OPEN.

## Additive follow-through — sub_4765C is the four-channel FFFF1106 producer

The prior producer-open disposition for FFFF1106+2×channel is superseded. A direct register/GBR trace through the existing per-channel caller sequence identifies the writer at PC 0x4772A inside sub_4765C. This is a computed GBR-plus-offset destination followed by a runtime channel index, which explains why the earlier literal-displacement and conservative xref passes did not identify it as FFFF1106.

### Caller placement and channel contract

The four-channel loop at 0x4ACF4–0x4AD3A passes the numeric channel index (0..3) and a one-hot mask to sub_4765C at 0x4AD1A/0x4AD1C. The same loop then proceeds through sub_4A9C8, sub_4A3C4 and sub_4A784. sub_4765C is therefore a per-channel calculation in the established normal fuel / injector scheduling pass, not an unrelated background writer.

### Inputs, selection, signed arithmetic and gates

sub_4765C establishes GBR=FFFF1054 at 0x47664–0x47666. It converts the numeric channel index R4 to a doubled UWORD-array offset in R14 at 0x4767E–0x47682.

1. **Two channel gates.** It obtains the one-hot bit for the channel via sub_220C0 (0x47670–0x47674), then tests that bit against UBYTE FFFF100E at 0x4767A–0x47684 and against UBYTE FFFF1C70 at 0x47688–0x4768E. If either gate fails, the routine takes the inactive path and stores 0xFFFF to that channel's FFFF1106 slot (see below).

2. **Signed per-channel delta.** When both gates pass, it reads S16[FFFF119C+2×channel] at 0x4769C. Effective address: R2=FFFF1054+(0x52<<2)=FFFF119C and R0=R14=2×channel. The SH-2 `mov.w` load sign-extends the value into R4.

3. **Sign-selected coefficient.** The sign of that delta selects one of two UBYTE coefficients:
   - delta >= 0: UBYTE[FFFF1054+0x1FE] = UBYTE[FFFF1252], read at 0x476A6;
   - delta < 0: UBYTE[FFFF1054+0x1FC] = UBYTE[FFFF1250], read at 0x476AC.
   The selected coefficient is stored to UBYTE[FFFF1054+0x1FA] = FFFF124E at 0x476B4.

4. **Direction-dependent offset.** The routine reads FFFF1DD2.bit7 through the FFFF1D99-relative byte at 0x476B8–0x476BA, and reads UBYTE FFFF12F8 at 0x476C0. With bit7 clear it subtracts FFFF12F8 from the selected coefficient (0x476C6, delay slot); with bit7 set it adds FFFF12F8 (0x476C8–0x476CA). The resulting coefficient is clamped to zero if negative at 0x476CC–0x476D0.

5. **Two signed fixed-point products.** The nonnegative coefficient is multiplied by the signed FFFF119C delta at 0x476D4. The first product is divided by 2^10 using sub_2240C at 0x476E8; the caller adds 0x3FF before the helper for negative products (0x476E2–0x476EA), so this stage truncates toward zero. The result is multiplied by U16[FFFF1054+0x2FA] = U16[FFFF134E] at 0x476EE. The second product is divided by 2^13 using sub_22448 at 0x476FC; the caller adds 0x1FFF before the helper for negative products (0x476F6–0x476FE), again giving truncation toward zero. sub_2240C and sub_22448 are pure register transforms at these callsites; neither writes persistent RAM.

6. **Signed clamp.** The second result is clamped to [-32768,+32767] at 0x47704–0x47712.

The active-path result is therefore:

`d_i = S16[FFFF119C + 2i]`

`c_i = (d_i >= 0) ? U8[FFFF1252] : U8[FFFF1250]`

`f_i = max(0, c_i + (FFFF1DD2.bit7 ? U8[FFFF12F8] : -U8[FFFF12F8]))`

`q_i = trunc0(d_i × f_i / 1024)`

`v_i = sat_s16(trunc0(q_i × U16[FFFF134E] / 8192))`

where `trunc0` means truncation toward zero and `sat_s16` clamps to signed 16-bit range. The fixed-point helper sequences and caller-side negative biases implement those two truncation stages.

### Exact destination and inactive sentinel

At 0x47714–0x4771C the routine constructs destination base FFFF1054+0xB2 = FFFF1106 from GBR. R14 still carries 2×channel. At 0x4772A, `mov.w r6,@(r0,r2)` writes the result:

`S16[FFFF1106 + 2×channel] = v_i`

The alternate inactive path at 0x4771E–0x47726 constructs the same destination base and places R6=0xFFFF before reaching the common store at 0x4772A. Because the consumer reads this bank with a sign-extending `mov.w`, that inactive value is S16(-1), not an unsigned 65535 engineering value.

This closes all four slots:
| Channel | Effective store | Active value | Inactive value |
|---:|---|---|---|
| 0 | FFFF1106 | computed signed correction | -1 sentinel |
| 1 | FFFF1108 | computed signed correction | -1 sentinel |
| 2 | FFFF110A | computed signed correction | -1 sentinel |
| 3 | FFFF110C | computed signed correction | -1 sentinel |

### Signed consumer join in sub_47988

The selector-set adjusted branch in sub_47988 reads these values at 0x47A22. The instruction is `mov.w @(r0,r2),r5`, with no subsequent `extu.w`; therefore the value is consumed sign-extended as S16. The next channel word, FFFF11CC+2×channel, is also loaded by `mov.w` at 0x47A26 and consumed sign-extended. The reference UWORD FFFF1598 is separately zero-extended at 0x47A1C.

The exact signed difference is therefore:

`delta_i = U16[FFFF1598] + S16[FFFF1106 + 2i] - S16[FFFF11CC + 2i]`

The branch at 0x47A2C–0x47A2E separates positive from zero/negative values. Positive deltas are multiplied by UBYTE[ROM 0xF050+i], passed through sub_223FC and capped to UWORD before sub_543CC. Exactly zero passes zero to sub_543CC. A negative delta takes the 0x47A4E branch, substitutes R6=0xFFFF at 0x47A52, and zero-extends that word into R4 at 0x47A56 before sub_543CC. Thus the negative case feeds a maximum-UWORD sentinel into sub_543CC; it does **not** feed zero. The returned UWORD is written to the corresponding FFFF1D24+2i bound slot at 0x47A68.

Given that loc_4AA7C later selects the minimum across the four FFFF1D24..FFFF1D2A words, a 0xFFFF candidate behaves as a non-limiting/high sentinel in that minimum. This is a strong arithmetic interpretation of the sentinel's effect, but its formal feature meaning remains unlabelled.

### Updated disposition

- **FFFF1106+2×channel producer: RESOLVED — HIGH confidence.** Exact GBR base, constant 0xB2, doubled channel index, two gating branches, calculation and common UWORD store at 0x4772A are instruction-verified.
- **Functional description: provisional / medium confidence.** Best-supported description is a *per-channel signed, fuel-loop-derived scaled-delta correction term*. It depends on the signed channel delta FFFF119C, sign-selected coefficients FFFF1250/FFFF1252, direction state FFFF1DD2.bit7, offset FFFF12F8 and shared scale FFFF134E. It is subsequently combined with shared reference FFFF1598 and signed accumulator FFFF11CC before shaping the FFFF1D24 candidate.
- **Not established:** physical units, cylinder-to-channel mapping, whether any quantity is milliseconds, injector pulsewidth, airflow/fuel mass, spark or dwell. The actual four-channel hardware timer command path remains the separate FFFF1276 -> sub_28794 -> ATUII DCNT8x chain.
- No XML, XDF, ROM calibration bytes or pinned listing were modified. The earlier literal GBR+0xB2 audit remains valid as a bounded statement: no instruction writes using a literal GBR displacement of +0xB2; the confirmed writer forms the destination by adding 0xB2 to the GBR value and then applying the runtime 2×channel index.


### Callback-context and downstream-reader boundary for FFFF1D15 / FFFF1D3A

The first qualification outputs are not yet tied to an actuator or timer endpoint. A targeted recheck of their consumer boundary adds one execution-context fact but does not close the physical sink:

- The corrected fixed-EA xref `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` contains no access rows for FFFF1D15 or FFFF1D3A. The unresolved xref `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` likewise contains no exact target-address rows.
- Within `sub_4A9C8`, the modeled exact references include the FFFF1D60 read at 0x4AAC6 and the writes to FFFF1D15 / FFFF1D3A at 0x4AB50 / 0x4AB5E. No additional direct read of either output is established in that function's modeled access set.
- `loc_4AB6C` is callback-table slot 65 in `EVIDENCE/EL19A_WO90265_CALLBACK_122_POPULATION_V1.tsv` (table entry at ROM 0x21980). Its entry-rooted static closure is 409 instruction PCs, with two resolved direct helper calls (`sub_21AC0`, `sub_21D18`) and zero unresolved indirect call sites. The evidence explicitly says data-store pointer values are not yet fully propagated and does not prove runtime branch guards.
- This confirms that the 0x4AB6C code entry participates in the periodic callback table, but it does not establish that FFFF1D15 or FFFF1D3A is subsequently consumed by that callback, nor does it identify a particular timer ISR, injector service, throttle command, VTC output, or vehicle-speed-limit actuator.

**Bounded disposition:** no direct/static reader of FFFF1D15 or FFFF1D3A has been found in the corrected xref / unresolved-access inventories reviewed here. Computed-pointer reads, external aliases, copied state and runtime callback data-pointer transports remain unexcluded. Treat the two bytes as internal qualification/state outputs with downstream physical effect **OPEN**. This result neither revives a Timer-1A attribution for 0x0E994 nor changes the established Timer-8 command path at FFFF1276 -> sub_28794.


## Additive follow-through — ROM coefficient vector 0xF050 (2026-12-29)

### Structural crosswalk and target object

The referenced-slot crosswalk maps the EM43A source slot labelled uprev_scalar_blk_4b at 0xECF0 to EL19A 0xF050. The EL19A payload is four bytes, 80 80 80 80 (four UBYTE values of 128). The exact four-byte payload occurs at 18 candidate addresses; 0xF050 was selected by surrounding context and has one target mov.l reference. This is a structural candidate match, not a transfer of donor semantics.

### Reader and selector

The four-iteration caller invokes sub_47988 once for each zero-based software channel index i = 0..3. sub_47988 reads UBYTE[0xF050+i] only on the selector-set adjusted path selected by FFFF1C70. On the selector-clear path it writes the shared U16[FFFF1D6E] value directly to that channel's FFFF1D24+2i bound slot; the 0xF050 vector is not used on that branch.

On the adjusted path, the signed per-channel difference is:

`delta_i = U16[FFFF1598] + S16[FFFF1106 + 2*i] - S16[FFFF11CC + 2*i]`.

The latest helper trace establishes a total right shift of seven bits in sub_223FC. The coefficient therefore scales a positive delta as follows:

- If delta_i > 0: `scaled_i = min(0xFFFF, floor(delta_i * UBYTE[0xF050+i] / 128))`.
- If delta_i = 0: `scaled_i = 0`.
- If delta_i < 0: `scaled_i = 0xFFFF` (maximum-UWORD sentinel).

This supersedes the earlier preliminary wording in this file that grouped all non-positive deltas into the zero path. The negative case is instruction-verified as a 0xFFFF sentinel passed into sub_543CC, not zero.

With the target bytes all equal to 0x80 (128), each vector entry is unity for the positive-delta scaling step. This does not make the complete path an identity operation: the result still passes through sub_543CC's ROM-parameterized floor/raise transform using UWORDs at 0x93DA, 0x93DE, 0x93DC and 0x93E0, before being stored at FFFF1D24+2i.

### Downstream role and boundary

The four adjusted UWORD candidates at FFFF1D24, FFFF1D26, FFFF1D28 and FFFF1D2A are later reduced to a minimum together with the separate FFFF1D60 bound in loc_4AA7C. That bounded result enters a conditional RPM-indexed qualification calculation which writes internal state outputs at FFFF1D15 and FFFF1D3A. No downstream physical reader or actuator sink for those output bytes is established by the reviewed static references.

FFFF11CC+2*i is written by sub_4B498 in the per-channel fuel-processing path. This proves a fuel-processing lineage for one input to the adjusted-bound calculation; it does not prove that the bound outputs are injector pulsewidth, fuel quantity, timer counts, ignition dwell, throttle command, VTC command, or vehicle-speed limit.

### Disposition

Best-supported provisional label: [P] Per-Channel Fuel-Loop Correction Weight Vector (0x0F050). Confidence is high for four-byte shape, channel indexing, selector condition, Q7 unity scaling and arithmetic flow; medium for the higher-level fuel-loop-derived bound/qualification description; low/unassigned for the physical feature and units.

Do not revive the withdrawn Timer-1A hypothesis. The target evidence still does not connect 0xF050 to injector pulse duration, Timer-1A scheduling, Timer-8 compare values, or ignition dwell. No XML, XDF, ROM calibration bytes, or pinned listing were modified.
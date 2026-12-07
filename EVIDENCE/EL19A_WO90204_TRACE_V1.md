# WO90204 — EL19A target trace: 0x10BC8 eight-point lookup

**Disposition:** BOUNDED COMPLETE — 0x10BC8 is a live target-read curve with endpoint-clamped interpolation, not an effective-zero surface. Physical role and units remain unresolved.

## Identity and method

- Target: Nissan EL19A / Versa `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB.
- ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f9d5f9d64fd6a`.
- Annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Supporting RAM xref: `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` (blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`); query identity cross-check: `CONTROL/WO65239.md`.
- The pinned target bytes were read directly. Resolver rows were coordinates only; exact pointer setup, effective reads, calls, delay slots and consumers were checked in the target listing. No ROM, LST, XML, scanner source or other worker-owned WO was edited.

## Target payload and geometry

| Object | Extent | Geometry | Big-endian UWORD values |
|---|---|---|---|
| Data, `0x10BC8` | `0x10BC8–0x10BD7` | 8×1 | `8153 8168 81C6 822E 82B6 8360 842B 8516` |
| Query axis, `0x10BD8` | `0x10BD8–0x10BE7` | 8×1 | `0064 012C 0258 0320 03E8 04B0 0578 0640` |

The axis is strictly increasing: 100, 300, 600, 800, 1000, 1200, 1400, 1600. The prior reported zero-padded data and `[100,300,0,0,0,0,0,0]` axis do not match the pinned ROM. All data words exceed `0x8000`.

## Shared helper

Both callers use `sub_22F54` with data pointer `r4), axis pointer `r5), and UWORD query `r6`.

- `sub_22F54` (`0x22F54–0x22F74`) calls `sub_2340C`; JSR delay slot `0x22F60` sets maximum axis byte offset `0x0E`, i.e. eight UWORD entries. It selects adjacent data points and tail-calls `sub_231C8`.
- `sub_2340C` (`0x2340C–0x23446`) searches backward from axis index 7. Exact matches return fraction zero; interior queries calculate a 16-bit position between adjacent breakpoints via `sub_23700`. Below/above-range queries clamp to first/last point with fraction zero; delay slot `0x23446` clears the fraction on endpoint return.
- `sub_231C8` (`0x231C8–0x231F4`) interpolates using the high word of the product, with no rounding increment. The data payload is ascending.
- The effective operation is an eight-point unsigned UWORD interpolation with endpoint clamping. At the upper endpoint an adjacent-word fetch crosses into the next adjacent axis span, but fraction zero prevents that word from affecting the returned last data value. The helper does not return constant zero.

The bytes establish raw query coordinates and output values, not physical units or a physical function.

## Caller 1 — `sub_6BFE4`, helper call `0x6C05A`

1. `0x6C048` sets `r9=FFFF8534`; `0x6C04E` loads offset `0x2A); `0x6C050` loads data pointer `r4=0x10BC8`.
2. `0x6C052` reads `U16[FFFF8534+0x2A]=U16[FFFF855E]` into `r7`.
3. `0x6C054` loads helper `sub_22F54); `0x6C056–0x6C058` create axis pointer `r5=0x10BD8`.
4. `0x6C05A` calls the helper; delay slot `0x6C05C` zero-extends the query into `r6`.
5. `r13=-0x8000` is set at `0x6C020–0x6C024). The result is sign-extended at `0x6C062` and biased at `0x6C066); `0x6C068` stores the low word `lookup_result-0x8000` at `FFFF1054+0x402=FFFF1456`.

**Query producer:** `loc_69C0A` reads UWORD `FFFF196A` at `0x69C16), multiplies by target ROM UWORD `U16[0x9534]=0x4937), extracts the high product word at `0x69C20–0x69C22), and writes `FFFF855E` at `0x69C24`. The preceding `loc_69C2A` calls `sub_69B24`. Target `U8[0x8CD3]=0x80` makes the `TST #0x80` at `0x69B36` clear T, so `BT 0x69B38` is not taken and the calculation writing `FFFF8570` at `0x69B3A–0x69B6E` executes. A later test of `U8[FFFF1E4D].bit7` at `0x69B74–0x69B84` controls copying `FFFF8570` into `FFFF196A`: bit clear copies; bit set skips and retains the previous value. The immediate query derivation is proven; state freshness and physical meaning remain unresolved.

`CONTROL/WO65239.md` independently identifies `FFFF855E` as the same runtime cell exposed by Consult CID `0x121A` (medium-confidence identity). That does not establish the curve's physical unit.

**Sink boundary:** the bounded supplied RAM xref contains no direct reader row for `FFFF1456`; indirect/pointer-derived use is not excluded.

## Caller 2 — `sub_BF814`, helper call `0xC07CA`

**Query derivation:** `0xC074E` reads `U32[FFFF3454+0x58]=U32[FFFF34AC]`. `0xC079A–0xC079C` extract and sign-extend the original high word; a negative value becomes zero at `0xC079E–0xC07A2`. The shifts/add and four arithmetic shifts at `0xC07A4–0xC07B4` compute:
`Q=floor(9*max(0,s16(high16(U32[FFFF34AC])))/16)`.
The nonnegative query is at most 18431 and is passed as UWORD.

**Branch:** `r14` is loaded from `U8[FFFF357C]` at `0xBF842`. When bit 1 is clear, `r6=0) and `BF 0xC0798` falls through to the helper. When bit 1 is set, `r6=2) and `BF 0xC0798` branches to `loc_C0850`, bypasses the lookup and writes fixed `0xFC18` to `FFFF2476` at `0xC0854–0xC0856`. This is a bounded no-read alternative, not global table inactivity. Target `U8[0x8CBE]=0x00` takes the earlier branch into this portion of the caller; the bit-1 decision remains runtime-state dependent.

**Lookup and sink:**
1. `0xC07C4` loads data pointer `0x10BC8); `0xC07C6` loads axis pointer `0x10BD8); `0xC07C8` loads `sub_22F54`.
2. `0xC07CA` calls the helper; delay slot `0xC07CC` zero-extends the query.
3. `0xC07D0–0xC07D4` zero-extend the result and add `-0x8000`. The lower clamp at `0xC07D6–0xC07DA` is inactive for these bytes; output range is `0x0153–0x0516` (339–1302).
4. `0xC07DC–0xC07E2` store UWORD at `FFFF2150+0x928=FFFF2478`.
5. First meaningful same-caller consumer: `0xC0816` reads `FFFF2478). `0xC081E–0xC0824` compares it with `FFFF2384` and selects the lesser value; following arithmetic bounds and stores a state result at `FFFF2476` (`0xC0826–0xC083E`). This is an internal state calculation, not a proven physical actuator or speed/engine limit.

`FFFF34AC` has multiple reads and writes in `sub_BF814` and related paths. The callsite transform is proven, but full producer-state history, semantic identity and physical units remain unresolved.

## Branch-bounded downstream check

`sub_C1408` has a later candidate read of `FFFF2478` at `0xC144A`. On this target `U8[0x8CD3]=0x80` makes the `BT` at `0xC141C` not taken; the branch at `0xC141E` exits before that read. This is branch-specific non-execution, not a global no-reader conclusion.

## Coverage and disposition

- Confirmed pointer/call sequences: `0x6C050–0x6C05A` (data pointer, generated axis pointer, helper call) and `0xC07C4–0xC07CA` (both explicit pointers and helper call). Direct `0x10BC8` pointer literals are at `0x6C1EC` and `0xC095C`; computed-pointer reads are not excluded.
- Both callers use the same helper and pair but distinct query domains, sinks and path conditions.
- Adjusted results store at `FFFF1456` and `FFFF2478`; `FFFF2478` is read in the same caller at `0xC0816`.
- Disposition: **RECONCILE** FND-000044 / REC-000047. The prior effective-zero conclusion is contradicted by the target bytes and helper path.
- Keep raw/provisional: physical role and units unresolved; no M4R semantics transferred.
- V7 XML was not edited because this WO prohibits XML changes. Its `EFFECTIVE-ZERO` / `NON-MONOTONIC` labels and old payloads remain stale, requiring a separate authorized XML correction.

## Changed paths

`CONTROL/WO90204.md`; `EVIDENCE/EL19A_WO90204_TRACE_V1.md`; `EVIDENCE/EL19A_WO90204_TRACE_V1.tsv`; `FINDINGS/records/FND-000044.md`; `FINDINGS/reconciliations/REC-000047.md`; `FINDINGS/INDEX.md`; `EVIDENCE/EL19A_REMAINING_ACTIVE_SURFACES_V1.md`.

No XML, ROM, LST, scanner source, assignment manifest, WO90205 or other worker-owned file was changed.

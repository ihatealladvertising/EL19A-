# WO90233 Fuel / MAF / Injector Dependency Checkpoint V12

Date: 2026-12-09  
Work order: CONTROL/WO90233.md — IN_PROGRESS  
Target ROM: VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
Stage-16 listing SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
Corrected EA xref: WO65803, blob 2e7771338842e6700874ca00bfafea5fe8f1ceee  
Unresolved store inventory: WO65118, blob 9561c1abb75e213815a2efaab115e1ecf945930b  
XML baseline: \`CALIBRATIONS/EL19A_SH7058_tunable_v17.xml\`, read-only and unchanged

## 1. Disposition

V12 corrects and extends the V11 query-source graph for the confirmed \`sub_4A4C8\` writer of \`U8[FFFF124C]\`, and adds a bounded census of the separate byte-copy helper used for potential \`FFFF119C+2×channel\` initialization.

- \`FFFF84B8\` has no direct-address CPU store record in the corrected EA index, but it is not source-unresolved: it is a seven-byte structure-copy image of \`FFFF84BF\`, an AN27/NTC-curve-derived byte.
- \`FFFF85A9\` is a copied image of \`FFFF85D1\`. The corrected static index has no write row for \`FFFF85D1\`, but the pinned listing contains a real CPU write in the RTS delay slot at \`0x346F8\`. The static xref omission is not evidence of an external-only source.
- \`FFFF84ED\` remains a copied image of \`FFFF854D\`, with two confirmed writer paths already recorded in V11.
- The source of \`FFFF119C+2×channel\` remains unresolved. The additional \`sub_2245C\` direct-call census does not identify a destination overlapping that four-word region.
- Physical MAF identity, air/fuel-mass conversion, injector K/dead-time, base fuel, AFR/lambda and injector timer units remain NOT ESTABLISHED.

## 2. Corrected source leg — FFFF84B8 from the AN27/NTC branch

The V11 statement that \`FFFF84B8\` had no producer was too broad when read beyond the direct-address index. The corrected interpretation is:

1. The AN27 path uses ADC channel \`0x1B\`; its raw acquisition is staged at \`FFFF1798+0x1C\`, shifted into \`FFFF8588\`, and evaluated through the 32-point NTC curve at ROM \`0x0F406\`.
2. The filtered/slewed curve result reaches \`U8[FFFF84C1]\` in the \`loc_353EC\` path.
3. \`sub_35570\` reads \`FFFF84C1\`, applies lower/upper range handling and a \`sub_21AC0\` rescale, then writes \`U8[FFFF84BF]\` at \`0x355AC\`.
4. The seven-byte copy at \`0x20ECC\` invokes \`sub_2245C\` with destination \`FFFF84B4\`, source \`FFFF84BB\` and length 7. Offset +4 maps \`FFFF84BF → FFFF84B8\`.

This is a target-proven software chain from ADC channel 0x1B through ROM curve \`0x0F406\` to the query byte used by \`sub_4A4C8\`. It does **not** establish whether the vehicle-side sensor is coolant or intake air, nor any physical MAF identity or engineering unit. Reuse WO65056 and FND-000006; do not reopen the completed ADC/NTC acquisition work.

## 3. FFFF84ED — copied image of FFFF854D

V11's mapping remains correct and is retained:

- \`sub_20DCE\` calls \`copy_longwords_by_size\` at \`0x20EF0\` with destination \`FFFF84D4\`, source \`FFFF8534\`, and length \`0x60\`.
- Offset +0x19 maps source \`FFFF854D\` to destination \`FFFF84ED\`.

The two direct source writers are:

| Writer | Store | Inputs / operation |
|---|---|---|
| \`sub_28BD0\` | \`0x28C2E\` → \`FFFF854D\` | Uses \`U8[FFFF84BF]\` and \`U16[FFFF1854]\`, forms the bounded \`0x8000\)-offset arithmetic term, then rounds through \`sub_223FC\) before the byte store |
| \`sub_3723C\` | \`0x38056\` → \`FFFF854D\` | Uses \`U8[FFFF84BF]\`, ROM lookup \`0xE9BC\`, \`FFFF85DF\) and state/threshold branches before interpolation/rounding and UBYTE storage |

The common query \`FFFF84BF\` is the NTC-curve-derived value from §2. The output remains a calculated internal byte; no physical meaning or MAF relationship is established.

## 4. Corrected source leg — FFFF85A9 from a timer-capture-derived calculation

The V11 source mapping is correct, but its static-xref interpretation is now refined.

### 4.1 Copy into the query image

The \`0x20F08\` \`sub_21FFC\` call copies \`0x28\) bytes from \`FFFF85C4\` to \`FFFF859C\`. Offset +0x0D maps \`FFFF85D1 → FFFF85A9\`.

### 4.2 CPU writer for FFFF85D1

At \`sub_346E0\`:

- \`0x346E6\` loads \`U16[FFFF85C4+0x0A] = U16[FFFF85CE]\`.
- \`0x346E8–0x346F2\` zero-extends, shifts right four bits and caps at \`0xFF\`.
- \`0x346F6\` is \`rts\`; its delay-slot instruction \`0x346F8\` stores the result byte to \`FFFF85C4+0x0D = FFFF85D1\`.

The corrected EA xref has no write row for this byte because it omits this RTS delay-slot store. The pinned LST proves the CPU writer; do not retain the V11 suggestion that the byte may be external-only.

### 4.3 Upstream source of FFFF85CE

In \`loc_3470C\`, the routine establishes GBR = \`FFFF8594\`, reads \`U16[FFFF8596]\), shifts it right three bits and stores the result to \`FFFF85CE\) at \`0x3472C\). It then calls \`sub_346E0\` at \`0x3477C\`, which consumes that word and refreshes \`FFFF85D1\`.

The preceding \`sub_34476\` path updates \`U16[FFFF8596]\`:

- When \`FFFF99E9.bit3\` is set, it reads \`U32[FFFF85E4]\` in the call delay slot, divides the literal \`48,000,000\` by that value through \`sub_21BE4\`, clamps the quotient to U16, and stores it to \`FFFF8596\` in the RTS delay slot at \`0x344A2\`.
- When \`FFFF99E9.bit3\` is clear, it stores the literal \`0x044E\` to \`FFFF8596\`.

Combining the proven shifts and saturation, the query byte after this refresh is:

\[
\mathrm{U8[FFFF85A9]} =
\min\left(\mathrm{U16[FFFF8596]} \gg 7,\;255\right)
\]

This is a timer-capture-derived computed byte. \`FFFF85E4\` has multiple writer paths, including valid timer-difference and sentinel paths; the physical timer frequency, engineering units and any RPM conversion are not established here. Do not label this query RPM, airflow or MAF.

## 5. FFFF119C+2×channel — additional byte-copy helper census

The pinned Stage-16 listing contains 91 direct calls to \`sub_2245C\`. Its target ABI is \`R0=byte length\`, \`R1=destination\`, \`R2=source\`. The callsites were checked for destination effective ranges; none targets or overlaps \`FFFF119C..FFFF11A3\`.

The reviewed V11/V10 helper evidence remains:
- \`sub_21FFC\`, \`copy_longwords_by_size\` / \`0x21F3C\`, and \`sub_22008\` callsites have explicit source/destination/length arguments and no destination overlap with the four channel words.
- The \`0x20EF0\` copy is the specific \`FFFF8534 → FFFF84D4\` mirror above; it is not a transfer into the timer-input array.
- The additional \`sub_2245C\` census closes only this direct-call helper class. It does not rule out hand-written loops, computed-pointer stores, function-pointer callbacks or unmodelled dispatch paths.

The previously decoded \`sub_28C36\` base-proven R8 stores and nested \`sub_56AAA\` candidate stores also remain excluded at their resolved offsets. The three readers of \`FFFF119C+2×channel\` remain \`sub_4A784@0x4A806\`, \`sub_4A912@0x4A942\) and \`sub_4B498@0x4B4F2\`. No producer is assigned.

## 6. Integrated physical-meaning boundary

\`sub_4A4C8\` still computes \`U8[FFFF124C]\` from three byte inputs before the four-channel loop:
- \`FFFF84B8\): AN27 / \`0x0F406\` NTC-curve-derived signal, with vehicle sensor assignment unresolved.
- \`FFFF84ED\): calculated byte mirrored from \`FFFF854D\`, derived from the same NTC-query branch and additional state/lookup inputs.
- \`FFFF85A9\): timer-capture-derived byte via \`FFFF85CE\), with timebase/physical conversion unresolved.

This does not demonstrate a physical MAF transfer, airflow-to-fuel calculation, delivered fuel-mass endpoint, injector K, injector flow, dead-time, base pulse width, AFR/lambda control or timer compare timebase. The downstream timer-compare command path remains structurally established, but its units are not.

## 7. Pins, limits and validation

- ROM and Stage-16 listing hashes are fixed above.
- V11 report/matrix remain immutable prior checkpoints; V12 adds the source corrections and additional helper-class census.
- The V12 matrix preserves the V11 schema: 52 data rows, 10 columns per row.
- V17 XML remains blob \`e9aa71f1de6efd1b49cd014ca4dea2e4146ad8ba\`; no XML write.
- Only the V12 report, V12 matrix and this WO checkpoint are in scope for publication.
- No global no-writer or no-MAF-sensor claim is made.

**Disposition:** The producer graph for all three \`FFFF124C\` query bytes is now connected to target software sources, with the NTC and timer-capture branches explicitly separated. \`FFFF119C+2×channel\` remains producer-open. WO90233 remains IN_PROGRESS.

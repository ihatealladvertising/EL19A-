# EL19A misfire query and result-routing trace — 2026-12-25

## Scope

Target: VERSA `f501.bin`, FID `8CMCKRN5`, SH7058. This note records the target-side query and result routing for the conditional lookup curves at `0x0E598`, `0x0E5A8`, `0x0E64C`, `0x0F3FE`, and the six A2L-guided RPM-reference curves at `0x0ECCE–0x0ED1E`.

Primary target source: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, function `sub_77608`, especially PCs `0x77E22–0x780AA` and `0x78230–0x783BA`. Relevant producer work: `CONTROL/WO65056.md` and `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFF84BE_WRITER_TRACE_V1.md`. Donor symbol guidance: M4R A2L group `KF7-500.26[17]`, “All range misfiring diagnosis”.

## Normalized thermal query provenance

- `sub_77608` reads `U8[FFFF84B9]` directly for the `0x0E598`, `0x0E5A8`, and `0x0E64C` lookups.
- The `0x20ECC` mirror copies `FFFF84BB..FFFF84C1` to `FFFF84B4..FFFF84BA`; therefore `FFFF84B9` is the mirrored `FFFF84C0` byte (+5).
- Callback #22 maintains `FFFF84C0` from current `FFFF84BF` on the active path or from prior-cycle `FFFF84C7` on the hold path.
- `FFFF84BF` is derived by `sub_35570` from `FFFF84C1`, with clamp/rescale arithmetic. The primary `FFFF84C1` source is the AN27 / channel `0x1B` NTC path through `0x0F406`; the callback also has an alternate `FFFF9B20` source path.
- The precise physical sensor identity (ECT versus IAT) is not established. The mirrored byte is a normalized thermal-domain input, not a proven Celsius value. The maps retain raw cell and query values; no temperature conversion is imposed.

## Conditional lookup pair: `0x0E598` and `0x0E5A8`

Both are 16-point UBYTE lookups via `sub_22E10`, using direct `U8[FFFF84B9]`. Both can write their returned value to `FFFF2150+0x242 = FFFF2392`. Selection is controlled by `FFFF350E & 0xC0`, not by the first curve’s returned byte:

| `FFFF350E & 0xC0` | Target path |
|---:|---|
| `0x00` | Call `0x0E598` at PC `0x78082`; store its result at `FFFF2392`. |
| `0x40` | Skip `0x0E598`; call `0x0E5A8` at PC `0x780A2`; store its result at `FFFF2392`. |
| `0x80` | Skip both lookups; no new value is written by these branches. |
| `0xC0` | Skip both lookups and explicitly write zero to `FFFF2392`. |

The initial and secondary tests make the polarity important: `0x0E5A8` is selected for bit 6 set / bit 7 clear (`0x40)), not when both bits are set. Earlier descriptions that said the result of `0x0E598` gated `0x0E5A8`, or that `0xE5A8` required both bits, are superseded by this branch-level trace. Both stock vectors are all-zero; active reader evidence means they are not discarded as dead data.

## Other thermal-dependent curves

- `0x0E64C`: 8-point UBYTE lookup by `sub_22DF8` at PC `0x78238), direct query `U8[FFFF84B9]`. Return is retained in R13; a later gated path stages either this return or ROM byte `0x850E` into `FFFF363C+0x86` for subsequent status qualification. Exact named calibration function remains unresolved. The 8 stock bytes are zero, but the runtime read/use is target-confirmed.
- `0x0F3FE`: 8-point UBYTE lookup by `sub_22DF8` at PC `0x7830C). Query is `q=min(2*U8[FFFF84B9],255)`. The returned R11 value participates in threshold checks with `U8[FFFF84BA]`, ROM bytes `0x8ED6/0x8ED8`, and other state before status-bit handling. Exact physical condition remains unassigned. The 8-point axis remains a raw sample index; no Celsius conversion is applied.

## Six M4R A2L-guided RPM curves and target result routing

The donor function group `KF7-500.26[17]` contains `mTMFPA1`, `mTMFPA3`, and `mTMFPC1–4`, each declared as a 16-point curve on a 400–6400 RPM axis in 400-RPM steps. Target mapping remains provisional ([P]) based on the function group, ordering, matching 16-point UBYTE geometry, and target reader/call sequence. Do not import donor cell conversion.

All six target lookups use the RPM-derived query:
`q=min(2*max(U8[FFFF85A4]-8,0),255)`.
Combined with the target-side `FFFF85A4` 50-RPM-per-count working interpretation, the query points are consistent with the donor 400–6400 RPM grid. Keep the donor correspondence/axis marked provisional, and retain raw UBYTE cell scaling.

| Target ROM address | Provisional A2L symbol | Reader PC | Target result path |
|---|---|---:|---|
| `0x0ECCE` | `mTMFPA1` | `0x78378` | Participates in setting/clearing bits 3/2 of `FFFF3501` based on `H=U8(U16[FFFF8494]>>8)` and `mTMFPA3`. |
| `0x0ECDE` | `mTMFPA3` | `0x78380` | Lower boundary in the same `FFFF3501` bits-3/2 classifier. |
| `0x0ECEE` | `mTMFPC1` | `0x77F70` | First of four ordered threshold curves. |
| `0x0ECFE` | `mTMFPC2` | `0x77F78` | Second threshold curve. |
| `0x0ED0E` | `mTMFPC3` | `0x77F80` | Third threshold curve. |
| `0x0ED1E` | `mTMFPC4` | `0x77F8A` | Fourth/final threshold curve. |

The four PC curves compare their results with `H=U8(U16[FFFF8494]>>8)` and write a five-level state (0–4) to `R8+0x1FA). Both routes entering this classifier set `R8=FFFF2150` (at `0x77E22` or `0x77E42`), so the actual byte is `FFFF234A`, not absolute address `0x000001FA`. The state’s downstream semantic meaning and actuator consequence remain unassigned. The `FFFF3501` flag meaning is also unresolved.

## Calibration disposition and limits

The V23 XML and XDF were updated with provisional names/descriptions, corrected conditional selector logic, and target result destinations. Raw UBYTE cells and raw query axes were retained; no unproven donor conversion or Celsius scaling was added. The target readers, branch selection and RAM destinations are supported by the listing; the final diagnostic meaning of these flags/states and any direct Mode $06/P030x/ignition/torque consequence is not proven here.

Updated definitions:
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`
- `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xdf`


## Bounded downstream follow-through

The earlier completed trace `CONTROL/WO64900.md` follows the four-curve state byte further:

- `FFFF234A` is used by `sub_7A4D8` as an index into ROM table `0xDEDA`.
- Under gate `U8[FFFF38DF+0x112]==0`, the indexed value is added to UDWORD `FFFF2D38`.
- Under the separate gate `U8[FFFF38DF+0x111]==0`, the same state indexes `0xDEDA` and its value is added to UDWORD `FFFF2D3C`.
- This establishes two internal accumulator inputs, but not the meaning of the indexed values, the accumulators' ultimate consumers, or any physical/actuator endpoint.

For the `FFFF3501` byte, the bounded direct same-byte reader review in WO64900 covered `sub_C2754` and `sub_C2814`. Those routines inspect/update other status bits (bit 0 and bit 1 paths) and preserve bits `0x08` and `0x04`; they do not explicitly test the mTMFPA-generated bits 3/2. This is a bounded search, not a global proof that no indirect consumer exists.

For the conditional pair's `FFFF2392` slot, the annotated listing's explicit offset-`0x242` references under the `R8=FFFF2150` base in `sub_77608` are the selector-dependent writes at PCs `0x78076`, `0x7808A`, and `0x780AA`. The routine continues after these writes; no later direct read of this same slot is present in the inspected `sub_77608` range. The listing search for literal `h'242` yields other occurrences with different base registers (e.g. `FFFF1054`, `FFFFA378`, `FFFF2F00`), which are not references to `FFFF2392`. This does not rule out alias, pointer-based, block-copy, or indirect access elsewhere.

### Remaining boundary

The next useful target trace is the downstream reader/aggregator chain for `FFFF2D38` and `FFFF2D3C`, alongside a targeted alias/pointer consumer check for `FFFF2392`. Do not assign the `FFFF3501` bit meanings or any idle/coolant/ignition/torque function until that evidence is found.


## Accumulator consumer follow-through (target listing)

The accumulator writers in `sub_7A4D8` are not the entire observed use of the shared block:

- **`FFFF2D38` / base +0x0C:** external direct-pointer reads occur in the same diagnostic code region.
  - At PC `0x7855C`, `R14=FFFF2D2C` and `mov.l @(0x0C,R14)` reads the full UDWORD `FFFF2D38`. The value is shifted right by 8 at `0x7855E` and compared with the UWORD at `FFFF2DEE` (read through `R14+0xC2` at `0x78558`). The comparison sets a local qualification flag used by subsequent branch/gate logic; exact diagnostic meaning is unresolved.
  - At PC `0x787BC`, `R7=FFFF2D2C` and `mov.l @(0x0C,R7)` reads the full UDWORD again. It is written at `0x787D2` to `FFFFB4A8+0x90 = FFFFB538`. The annotated memory listing marks `FFFFB538` as currently undefined; no absolute-address reader was found in the bounded search. Do not assign it a Mode $06 or cylinder meaning.
- **`FFFF2D3C` / base +0x10:** the matching `mov.l @(0x10,GBR)` read is at `0x7AB54` inside `sub_7A4D8` itself, immediately before its independent table-value addition and writeback at `0x7AB64`. No external direct read of `FFFF2D3C` was found in the scanned target listing. Pointer aliases, copied snapshots, or consumers outside the searched instruction patterns remain possible.
- The explicit writer path remains: `FFFF38DF+0x112 == 0` gates the `FFFF234A -> ROM 0xDEDA` addition to `FFFF2D38`; separate `FFFF38DF+0x111 == 0` gates the same lookup into `FFFF2D3C`. The routine has a reset block at `0x7AB94–0x7AB98` that writes `IVECT1` to both accumulators. Do not infer reset conditions beyond the branch paths in the listing.

### Current semantic boundary

The five-level classifier has a confirmed downstream numeric dataflow and one threshold-test/copy consumer for `FFFF2D38`; the paired `FFFF2D3C` accumulator still lacks an external direct consumer. Neither accumulator is yet proven to represent a misfire count, elapsed-time value, cylinder-specific metric, or Mode $06 result. The next useful step is to trace the consumer routine around PCs `0x78536–0x787DE` to identify what the `FFFF2D38)-dependent local gate controls, then check copy/alias paths for `FFFF2D3C`.


## Threshold-gated diagnostic counter path

The local qualification flag created by the `FFFF2D38` comparison has a further target-visible consequence:

- At `0x7855C–0x78566`, the routine compares `(UDWORD FFFF2D38 >> 8)` with `UWORD FFFF2DEE`. When the comparison passes, it sets a local stack flag at `[R15 + 0x78 + var_50]`.
- That flag participates in branch selection through `0x785B8–0x78604`; it is not itself a DTC or Mode $06 write.
- At `0x78612`, the routine reads byte `FFFF2150+0x702 = FFFF2852`, increments it (saturating at `0xFF`) and stores it back at `0x78638`.
- At `0x7863A`, it reads raw ROM UBYTE `0x8947`; at `0x7863E` the incremented counter is compared against that byte. The resulting branch then enters additional status-byte gating using `FFFFB5EF` bits `0x80`, `0x40`, and `0x20`. This proves a threshold-gated diagnostic counter path, but not the counter's official named purpose or an emission-warning/DTC endpoint.
- The annotated memory map currently calls `FFFF2852` undefined and a bounded absolute-address search found no additional direct reader. The code's effective-address arithmetic is sufficient to establish the increment/compare use; it does not justify naming the byte as a misfire count.

### Donor symbol caution for ROM byte 0x8947

The M4R A2L contains `mMFLOAD` at donor address `0x8847`, exactly one byte before `mMFNACD` at `0x8848`; the target's `0x8947` use and neighbouring `0x8948–0x894B` scalar cluster make the +0x100 correspondence tempting. However, the A2L describes `mMFLOAD` as a TINT-compensation coefficient-learning weighted-average coefficient by cylinder, and its FUNCTION_LIST is empty; it is not assigned to `KF7-500.26[17]`. The target reader treats `0x8947` as a UBYTE threshold compared with an incremented counter. Do **not** transfer the `mMFLOAD` name or assign coefficient scaling based solely on address adjacency. Keep `0x8947` as an unlabelled raw UBYTE threshold operand pending a stronger same-function or target-data relationship.

## Accumulator reset/hold selection refined

The `sub_7A4D8` accumulator handling has both a shared invalid-path reset and independent per-accumulator clears:

- At `0x7AAE4–0x7AB08`, the routine checks `FFFF3628+8` bit 1, `FFFF34C1+0x59` bit 0, `FFFF34C1+0x5A` bit 7, and then `FFFF34C1+0x8E`. If this qualification chain falls through to `0x7AB94`, both accumulators are set to `IVECT1` (`0xFFFFFFFF`) at `0x7AB96` and `0x7AB98`.
- On the qualified path, byte `FFFF34C1+0x8E` is tested separately: if bit 1 is clear, `0x7AB0A–0x7AB0C` writes zero to `FFFF2D38`; if bit 1 is set, that accumulator is retained. If bit 2 is clear, `0x7AB14–0x7AB16` writes zero to `FFFF2D3C`; if bit 2 is set, it is retained.
- The subsequent addition gates `FFFF38DF+0x112` (for `FFFF2D38`) and `FFFF38DF+0x111` (for `FFFF2D3C`) are independent of those preceding per-accumulator clear decisions. This is stateful reset/hold behavior; it does not yet name either accumulator's physical meaning.


### Important initialization caveat for FFFF2852

The same `sub_77608` entry/setup path initializes the byte later read as `FFFF2852`:
- `R11=FFFF2150` is loaded at `0x77642`.
- `R2=IVECT1=0xFFFFFFFF` is loaded at `0x77640`; `0x77664` stores its low byte at `R11+0x702 = FFFF2852`. Adjacent bytes `+0x700`, `+0x701`, and `+0x703` are also initialized to `0xFF`.
- The later `0x78612–0x78638` increment-and-clamp therefore begins from `0xFF` on this setup path and remains saturated at `0xFF`, unless another path changes that byte. The listing's direct immediate-offset references show the initialization and the later read/write; no other direct store to `FFFF2150+0x702` was identified in the targeted scan.
- Consequently, describe it as a **preloaded/saturating state byte used in a threshold comparison**, not as a proven runtime count accumulating from zero. The target read of ROM `0x8947` is real; the semantics of both operands and the purpose of this compare remain unresolved.

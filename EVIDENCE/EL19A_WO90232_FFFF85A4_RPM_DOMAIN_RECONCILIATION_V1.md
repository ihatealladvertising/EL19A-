# EL19A — FFFF85A4 RPM-domain and V23 axis reconciliation

**Date:** 2026-12-24  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** RECONCILE — corrects the 2026-12-22 range-only 50-RPM interpretation for direct `FFFF85A4` consumers; preserves the V23 report as historical review evidence.

## Result

The effective target-side relationship is:

```
U16[FFFF85CE] = U16[FFFF8596] >> 3
U16[FFFF85DA] = U16[FFFF8596] >> 3
U8 [FFFF85CC] = min(U16[FFFF85CE] >> 5, 0xFF)
U8 [FFFF85A4] = snapshot(U8[FFFF85CC])
             = min(U16[FFFF85DA] >> 5, 0xFF)
             = min(U16[FFFF8596] >> 8, 0xFF)
```

Target PID 0x0C encodes `U16[FFFF85DA] * 50`; SAE PID 0x0C decodes each payload count as 0.25 RPM. Therefore `FFFF85DA` is 12.5 RPM/count in the ECU's diagnostic RPM representation, and the direct `FFFF85A4` query is a floored, saturated **400 RPM/bin** representation.

`Axis_RPM_x400_P` is the correct working XML scaling for a ROM axis whose actual runtime query is `U8[FFFF85A4]`. The `P` qualifier remains appropriate for snapshot freshness and bounded alternate-writer coverage; it does not mean the 400-RPM arithmetic is merely a range guess.

## Producer and copy path

1. `sub_257AC` forms the timer/capture interval from current `U32[FFFF14E0]` and previous `U32[FFFF8650]`, including unsigned borrow correction and a right shift by five, into `U32[FFFF85E4]`. Validity gates include `FFFF1E64.bit0`; `FFFF20C4` can cause the invalid marker `0xFFFFFFFF`.
2. `sub_34476` uses the unsigned division helper `sub_21BE4` with numerator `0x02DC6C00 = 48,000,000`, producing the capped UWORD `FFFF8596` on its reciprocal path. Status/fallback and zero-divisor paths are retained as documented in WO65092/WO65181; the absolute timer clock calibration is not inferred from the numerator.
3. `loc_3470C` establishes GBR=`FFFF8594`. At `0x3471A` it reads UWORD `FFFF8596`; the shift sequence at `0x34722–0x34724` forms `R13 = U16[FFFF8596] >> 3`. It stores this intermediate to `FFFF85CE` at `0x3472C`.
4. The BSR delay slot at `0x3477A` stores the pre-call `R0=R13` value to `GBR+0x46 = FFFF85DA`. This is not the return value of `sub_34680`.
5. At `0x34780–0x3478C`, the routine reads `FFFF85CE` and shifts right five. The comparison at `0x3478E` is followed by opcode `8B 00` at `0x34790`: **BF, not BF/S**. BF has no delay slot. If the candidate is <=255, the branch skips `0x34792`; if it is >255, execution falls through and `mov r5,r6` at `0x34792` clamps it to 255. Both paths reach `0x34794` with the correctly capped value.
6. `0x34796` is BSR `sub_3459C`; its actual delay-slot store at `0x34798` executes before callee entry. With GBR=`FFFF8594`, `mov.b r0,@(0x38,gbr)` writes `FFFF85CC`. The helper's later return value does not determine this byte.
7. `sub_20DCE` / `sub_21FFC` at `0x20F08` copies 0x28 bytes from `FFFF85C4` to `FFFF859C`; source offset +8 (`FFFF85CC`) becomes destination offset +8 (`FFFF85A4`).

### Branch evidence and correction

The pinned bytes at `0x34780–0x34799` are:

```
C5 1D E5 FF 65 5C 66 0D 46 09 46 09 46 01 36 56
8B 00 66 53 60 63 BF 01 C0 38
```

The older WO65638 claim that `0x34792` is a delay slot of `BF` is architecturally incorrect: `BF` has no delay slot. Its opcode is `8B 00`, not the delayed `BF/S` form. WO90260's later instruction-level description of the clamp is correct, but its physical-unit paragraph stopped short of joining the PID 0x0C scale. The V18/V19/V21 records supply that diagnostic scale and query relationship.

## Requested map dispositions

| Map | Axis | Query actually used | Axis bytes | Correct disposition |
|---|---|---|---|---|
| `0x0A0E2` | Y `0x0E006` | U8 `FFFF85A4` | 16, 32, 64, 120 | RPM ×400 |
| `0x0A652` | Y `0x0E2A1` | U8 `FFFF85A4` | 16, 24, 56, 64 | RPM ×400 |
| `0x0AC12` | Y `0x0E2A1` | U8 `FFFF85A4` | 16, 24, 56, 64 | RPM ×400 |
| `0x0AB62` | Y `0x0F54E` | U8 `FFFF33E6+8 = FFFF33EE` | 0, 44, 70, 80 | **Raw; physical domain unresolved** |
| `0x0AB72` | Y `0x0F54E` | U8 `FFFF859C+8 = FFFF85A4` | 0, 44, 70, 80 | RPM ×400 |
| `0x0B012` | Y `0x0E0BE` | U8 `FFFF85A4` | 8,16,20,24,32,40,48,56,64,72,80,88,96,104,112,120 | RPM ×400 |
| `0x0B112` | Y `0x0E0BE` | U8 `FFFF85A4` | same | RPM ×400 |
| `0x0B212` | Y `0x0E0BE` | U8 `FFFF85A4` | same | RPM ×400 |

**Critical exception — 0x0AB62:** It shares the ROM axis vector and payload with 0x0AB72, but it does not share the first query source. Its query is `FFFF33EE`, copied from `FFFF33E6`; it is not the `FFFF85A4` query. Do not assign RPM ×400 to 0x0AB62 merely because 0x0AB72 shares its ROM axis.

The second/X query of 0x0AB62 and 0x0AB72 is caller-stack supplied; the separate X vector `0x0F552` remains raw as documented in FND-000040 / REC-000042.

## Per-view warning

ROM axis storage is not itself a physical-domain key. Map `0x0A272` also uses vector `0x0E006`, but its query is UWORD `FFFF85DA` and its reader compares against four-times breakpoint values. Its effective axis presentation remains ×50 for that different query convention. Do not change it to ×400.

## Writer, freshness and physical-calibration boundaries

- The known `FFFF85CC` writer is `loc_3470C@0x34798`; the known `FFFF85A4` propagation is the 40-byte `sub_20DCE` snapshot copy at `0x20F08`.
- WO90245/WO90260's alternate-writer scans are bounded to the recorded GBR/displacement/copy forms. They do not mathematically exclude every computed-pointer or alternate callback writer.
- Producer callback and snapshot-copy invocation order is not globally established. `FFFF85A4` represents the last copied producer byte, not a guaranteed same-cycle live sample.
- PID 0x0C establishes the ECU's diagnostic RPM encoding relationship. The absolute timer/capture clock calibration and independent external tachometer correlation remain outside this proof.
- No table Z-unit or semantic function is inferred from this axis correction.

## V23 integration

Updated only the seven listed map views that actually query `FFFF85A4` to `Axis_RPM_x400_P`; changed `0x0AB62` back to a raw Y axis because it queries `FFFF33EE`. Preserved map payloads, geometry, X axes, categories, descriptions of unresolved function semantics, and all unrelated V23 work. Did not edit the 2026-12-22 review report or any prior V1–V22 XML.

## Evidence reused

- `CONTROL/WO65092.md`, `CONTROL/WO65181.md`, `CONTROL/WO65245.md`, `CONTROL/WO90228.md`
- `CONTROL/WO90245.md`, `CONTROL/WO90260.md`
- `EVIDENCE/EL19A_WO90260_FFFF85CC_SOURCE_VALUE_RECONCILIATION_V1.md`
- `EVIDENCE/EL19A_V18_ACTION_A_TO_C_AND_AXIS_CONSOLIDATION_V1.md`
- `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md`
- `EVIDENCE/EL19A_V23_RPM_AXIS_SANITY_CORRECTION_PASS_2026-12-22.md`
- `FINDINGS/records/FND-000040.md`, `FINDINGS/reconciliations/REC-000042.md`
- `CALIBRATIONS/EL19A_SH7058_tunable_v22_reader_source.json`

**Scope:** bounded producer/axis reconciliation for the eight requested placements; not a global FFFF85A4 consumer census or whole-ECU axis closure.


## Superseding physical-axis interpretation — 2026-12-24

The prior 400 RPM/bin conclusion is withdrawn as a physical calibration interpretation. It follows arithmetically from the traced producer/PID representation, but applying it to the stored breakpoints produces implausible engine-speed domains (for example, 6,400–48,000 RPM for the 0x0A0E2 view). That arithmetic alone does not establish the lookup's physical axis conversion. The seven direct-FFFF85A4 map views are therefore returned to a **provisional ×50 RPM presentation** because it yields contextually plausible engine-speed ranges. This is a working calibration hypothesis, not a closed target-side proof; the lookup comparison/interpolation convention and the apparent producer/PID discrepancy remain unresolved.

| Map | Y axis | Stored breakpoints | Provisional ×50 display |
|---|---|---|---|
| 0x0A0E2 | 0x0E006 | 16, 32, 64, 120 | 800–6,000 RPM |
| 0x0A652 | 0x0E2A1 | 16, 24, 56, 64 | 800–3,200 RPM |
| 0x0AC12 | 0x0E2A1 | 16, 24, 56, 64 | 800–3,200 RPM |
| 0x0AB72 | 0x0F54E | 0, 44, 70, 80 | 0–4,000 RPM |
| 0x0B012 | 0x0E0BE | 8, 16, 20, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120 | 400–6,000 RPM |
| 0x0B112 | 0x0E0BE | same | 400–6,000 RPM |
| 0x0B212 | 0x0E0BE | same | 400–6,000 RPM |

0x0AB62 remains raw/unresolved: it queries FFFF33EE, not FFFF85A4, despite sharing axis storage 0x0F54E with 0x0AB72. 0x0A272 remains ×50 for its distinct UWORD FFFF85DA query convention; it was not changed by this correction.

The 400-RPM producer/PID arithmetic is retained above as evidence of the unresolved discrepancy, not as authority for the physical axis labels. No table payloads, geometries, X axes, Z scalings, or function hypotheses were changed. This correction does not close WO90232 or the global consumer census.

## Lookup-level re-audit — 2026-12-24

The requested lookup/interpolation convention check is now reconciled against the existing target helper evidence. It finds **no hidden ×8, ×4, or ×50 conversion** in the relevant byte-axis lookup helpers:

- `0x0A0E2`: caller `0x43F02` uses `sub_22B44`; `FFFF85A4` is passed directly as the first UBYTE query against Y axis `0x0E006`. `sub_22B44` calls `sub_233CC` for both axes with raw UBYTE comparisons; `loc_231F8`/`sub_231C8` perform index/fraction interpolation, not RPM-unit conversion. Sources: `CONTROL/WO64869.md`, `CONTROL/WO65001.md`, `FINDINGS/records/FND-000028.md`.
- `0x0A652` / `0x0AC12`: both use `sub_22B44`, passing `FFFF85A4` directly as R7 against `0x0E2A1`; both axes are raw UBYTE searches. Source: `CONTROL/WO65001.md`.
- `0x0AB72`: uses `sub_22B7C`, with `FFFF85A4` as the first query against `0x0F54E`; both axis searches use raw `sub_233CC`. `0x0AB62` is a separate query source (`FFFF33EE`) and is not part of this RPM-query cohort. Sources: `CONTROL/WO64967.md`, `FINDINGS/records/FND-000040.md`, `CONTROL/WO90064.md`.
- `0x0B012` / `0x0B112` / `0x0B212`: use `sub_22DA8`; R7 is the direct UBYTE query `FFFF85A4`, and both axes are searched through raw `sub_233CC`. The helper's separate `0x80` handling does not scale the query or breakpoints. Sources: `CONTROL/WO70135.md`, `FINDINGS/records/FND-000025.md`, `EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md`.

Therefore, **the lookup helpers themselves cannot explain ×50**. The ×50 interpretation would require the runtime value arriving in `FFFF85A4` to represent 50 RPM/count (or an alternate writer to supply such a value). The currently documented `loc_3470C` → `FFFF85CC` → snapshot `FFFF85A4` path instead computes `min(U16[FFFF8596] >> 8, 255)`. The same `FFFF8596` source feeds PID 0x0C through `FFFF85DA = FFFF8596 >> 3`; PID 0x0C serialization/SAE decoding gives 12.5 RPM per `FFFF85DA` count. On that known producer path, `FFFF85A4` therefore corresponds arithmetically to floor(RPM/400), not RPM/50.

This creates a real unresolved contradiction, not a lookup-helper multiplier waiting to be discovered. Applying ×400 to the stored axes gives implausible domains for several maps; applying ×50 is contextually plausible but conflicts with the currently known producer path. The historical V19 ×50 promotion is not sufficient to resolve this: later `WO90089` withdrew the fixed-query RPM promotion, `WO90260` corrected the producer's SH-2 branch/delay-slot interpretation, and `FND-000040` corrected the `0x0AB62` query source. Those later target-side corrections supersede the earlier V19 batch where they conflict.

**Disposition:** keep the current XML's ×50 labels explicitly provisional as the user's contextual working hypothesis; do not call them target-verified. Do not promote ×400 as a practical engine-speed axis merely from the producer/PID arithmetic while the map-domain contradiction remains. For an evidence-grade final definition, the honest alternatives are (a) prove a second/alternate writer or call-time value path that makes `FFFF85A4` a 50-RPM coordinate, or (b) retain the affected axes as raw/unresolved. The helper audit is complete; the next discriminator is a broader effective-address writer/precedence audit of `FFFF85CC`/`FFFF85A4` and a call-time freshness/path check. No XML, map payload, geometry, or axis bytes were changed in this re-audit.


## 2026-12-24 six-entry producer-dispatch callback root audit (read-only)

**Input correction:** the exact pinned annotated listing `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` is available in the user's Library (27,045,080 bytes; MD5 `99635224d16ab7705445e27bf233e549`; SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`). It is not present as a directly readable text file in the repository tree, but it was located and read from Library for this bounded root-level pass. This supersedes the preceding checkpoint's broader statement that the pinned listing was unavailable for inspection; no different listing was substituted.

### Dispatcher and exact six roots

WO65021/WO65092 establish the six-entry table `off_21858` at `0x21858..0x2186F`, dispatched in ascending index order by `sub_209A6` when its status gates select this group. The exact targets and root-level outcomes are:

| Index | Target | Root-level effective write/read | Relevance to 85CC/85A4 |
|---:|---|---|---|
| 0 | `loc_253A2` | Calls `sub_2AA64`; root's RTS delay-slot `mov.w r2,@(r0,r6)` at `0x253BA` uses R6=`FFFF1798`, R0=`0x2A`, so writes UWORD `FFFF17C2`. `sub_2AA64` is a bounded peripheral/ADC-register exchange helper; its register-derived peripheral addresses are not the 85xx source-bank addresses. | No root-level 85CC/85A4 write identified. The helper's full indirect/peripheral effect is not generalized into a global alias exclusion. |
| 1 | `loc_3470C` | Known producer: GBR=`FFFF8594`; BSR delay-slot store at `0x34798` writes UBYTE `FFFF85CC`. | **Known writer retained.** |
| 2 | `loc_347C4` | Computes and stores UWORD `FFFF85EA` at `0x347FE` using base `FFFF85C4 + 0x26`; it is called after index 1 in this loop. | Adjacent source-bank field, not 85CC or 85A4. Later snapshot maps it to 85C2, not 85A4. |
| 3 | `locret_43C40` | Entry is a sequence of RTS/NOP pairs (`0x43C40..0x43C4E`); no stores or calls in this root stub. | No root-level writer. |
| 4 | `loc_5337E` | Reads UWORD `FFFF9916`, doubles/caps it, and stores UWORD to `FFFF99D2` at `0x53394` (RTS delay slot). | No root-level 85CC/85A4 write identified. |
| 5 | `loc_70C4C` | Sets GBR=`FFFF9A16`, calls `sub_90EA4`, then updates byte `FFFF9A16` at `0x70C6C`. Within `sub_90EA4`, GBR becomes `FFFF9714`; it reads UWORD `FFFF85DA` at `0x90F44` via R10=`FFFF85C4` plus `0x16`, then performs calculations and writes its own `FFFF9714` state and other separately based destinations. | This is a **consumer** of the adjacent RPM-derived UWORD 85DA, not evidence of a 85CC/85A4 write. |

### Root-level result and limits

- All six root entries are now individually accounted for from the pinned listing. No second root-level writer to UBYTE `FFFF85CC` or UBYTE `FFFF85A4` was found. The known writer remains index 1 / `0x34798`; the only established 85A4 propagation remains the separate `sub_20DCE` 40-byte snapshot copy at `0x20F08`.
- The order inside this selected group is index 0 → 1 → 2 → 3 → 4 → 5. Thus, if the complete six-entry loop executes, index 2's 85EA computation and index 5's 85DA read occur after index 1's 85CC update in that same loop. This does **not** establish that the later 85A4 snapshot runs after this callback group, nor that map consumers see that snapshot before another refresh.
- Index 5's `sub_90EA4` has nested calls to `sub_21BE4`, `sub_22F54`, `sub_91802`, `sub_915A4`, and `sub_91510`. Their full descendant store/effective-address closures were not completed in this bounded pass. Likewise, `sub_2AA64`'s peripheral register interactions were not elevated into a whole-firmware computed-pointer proof. Stack aliases, interrupt re-entry and other callback groups remain outside this six-root review.
- Therefore this is **six-root disposition**, not a whole-descendant or global single-writer proof. It narrows the likely alternate-writer search but does not eliminate computed-pointer, alternate-base, callback-descendant, DMA/peripheral or stack-alias possibilities across the complete firmware.

**Disposition:** no XML changes. Keep the seven direct-`FFFF85A4` ×50 labels provisional; keep `0x0AB62` raw and `0x0A272` separate. The next discriminator is to close the descendant store/effective-address paths of `sub_90EA4` and `sub_2AA64`, then join those results against the existing callback/copy/indexed writer matrices and prove or bound the interrupt ordering between `INT_ATU31_IMI3A` and the `INT_TRAPA62` snapshot. WO90232 remains `IN_PROGRESS`.

### 2026-12-24 nested descendant/effective-destination audit (bounded)

The SHA-pinned annotated listing above was used to inspect the nested descendants of callback index 5 (sub_90EA4) and the peripheral helper beneath callback index 0 (sub_2AA64). This is a bounded call-path audit, not a firmware-wide alias proof.

**sub_90EA4 descendants:**

- sub_90EA4 establishes GBR=FFFF9714 and reads UWORD FFFF85DA at 0x90F44 (base FFFF85C4 + 0x16). Its direct GBR-relative stores are to the FFFF9714 working block.
- It calls sub_915A4 (GBR=FFFF9728), sub_91510 (GBR=FFFF9710), and sub_91802 (GBR=FFFF9744). Their direct GBR-relative stores stay within those respective working blocks.
- The indirect stores in these descendants are supplied through stack-passed destination slots initialized by sub_90EA4 from its current GBR plus local structure offsets (including offsets 0x54, 0x58, 0x5C, 0x6A, 0x6C, 0x6E, 0x70, 0x72, 0x74, 0x76 and computed neighboring slots). The inspected call-site setup resolves the output destinations to the FFFF97xx working area, not FFFF85CC or FFFF85A4.
- sub_91510 writes byte/word results through its stack output pointers; sub_915A4 writes word results through its argument pointers; sub_91802 similarly writes result/status values through caller-supplied pointer slots. No store in these traced paths resolves to the 85CC/85A4 bytes.
- sub_21BE4 and sub_22F54 calls in this descendant chain are arithmetic/division and lookup helpers in the inspected contexts; they do not add a new destination base for the 85xx source bank.

**sub_2AA64 peripheral helper:**

- At callback index 0, the call passes channel selector r4=0x0B. sub_2AA64 masks interrupts while it performs a peripheral ADC register exchange, derives register addresses from the selector, polls the peripheral completion bit, restores the interrupt mask, and returns a UWORD sample. For this selector the computed register window is the FFFFF8xx peripheral region (control/data around FFFFF818/FFFFF819), not RAM at FFFF85CC/FFFF85A4.
- The callback root then scales the returned sample and its RTS delay-slot store at 0x253BA writes UWORD FFFF17C2 (FFFF1798 + 0x2A). The helper's computed peripheral addresses therefore do not provide an alternate 85CC/85A4 writer in this call.

**Updated bounded disposition:** no 85CC/85A4 alias was found in the inspected sub_90EA4 descendant stores or the sub_2AA64 peripheral access path. This closes those two specific callback-descendant questions to the extent of the pinned listing and traced call arguments. It does not prove global single-writer status: other callback groups, interrupt re-entry, DMA/other hardware agents, stack corruption/aliasing outside this call path, and all possible computed writers elsewhere remain outside scope. The FFFF85A4 producer/snapshot ordering question is still open. No XML change; ×50 remains a contextual working hypothesis only, not target-verified. WO90232 remains IN_PROGRESS.

## 2026-12-24 interrupt-entry/exit and producer-to-snapshot ordering (bounded)

Pinned listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst; SHA-256 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.

### 1. TRAPA service and priority eligibility

- ROM vector word 0x200FC points to INT_TRAPA62 at 0x25004. INT_TRAPA62 calls sub_24D98 at 0x2508A; sub_246EC invokes sub_259C4, which writes 0x6FFF to IPRF at FFFFED0A. The IPRF[15:12] assignment gives ATU31 IMI3A priority 6 under the target setup documented in EVIDENCE/EL19A_ATU_IPR_LIFECYCLE_V15.md.
- word_250E4 is bytes FF 0F (0xFFFFFF0F). At 0x25090-0x25094, SR &= 0xFFFFFF0F clears IMASK[3:0]. The wait loop at 0x25098-0x2509C therefore runs with IMASK=0; ATU31 priority 6 is eligible while IPRF=6 remains active.
- On release, the handler calls sub_20DCE at 0x250A8, then branches back to its wait loop at 0x250C8. This is a software-trap service loop, not a fixed-rate hardware scheduler.

### 2. ATU31 setter and callback dispatch

- Vector entry 0x201E4 targets INT_ATU31_IMI3A at 0x2040C.
- The handler increments UWORD FFFFB62A; when the incremented value equals 0x0A, 0x2048C-0x2048E writes FFFF8641 | 0x11, setting release bit 0 and status bit 4. It also sets bit 7 at 0x20458-0x2045A, and conditionally sets bits 6 and 5 from the adjacent counter.
- The handler unconditionally reaches sub_209A6 at 0x20854 and returns with RTE at 0x20874.
- sub_209A6 is a status-driven multi-pass dispatcher. It checks bit 1 on entry, sets bit 1 as its in-progress flag, processes bit-7/bit-6/bit-5 stages, and loops back to re-read status while bit 1 remains set. The six-entry 0x21858 table is reached when bits 7/6/5 have been cleared and bit 3 is set; if bit 3 is clear, the branch at 0x20BCA skips this group.
- The second table entry (0x2185C) is loc_3470C. It writes UWORD FFFF85DA at 0x3477A and UBYTE FFFF85CC at 0x34798. Status bit 3 is independent of release bit 0; sub_2088C sets it at 0x208C6-0x208C8. Thus this producer is available in the same ISR/dispatcher pass, but it is not forced by the bit-0 counter threshold.

### 3. Snapshot masking and copy

- The trap cannot resume until the ATU31 ISR has completed its dispatcher and executed RTE. This supplies a single-core ordering boundary for any producer work completed inside that ISR.
- sub_20DCE raises IMASK to 15 at 0x20DF2, clears FFFF8641.bit0 at 0x20E0E, and copies 0x28 bytes from FFFF85C4 to FFFF859C at 0x20F08.
- At offset +8, that copy propagates FFFF85CC to FFFF85A4; at offset +0x16 it propagates UWORD FFFF85DA to FFFF85B2. sub_2245C, copy_longwords_by_size, sub_21FFC, and the selected unrolled longword-copy stub contain no SR load that lowers the mask before the target copy. The first local lowering is at 0x21108, after the copy.
- Therefore the snapshot cannot race a maskable interrupt updating the source bank during the copy. Any nested higher-priority ISR within the ATU31 dispatcher must return before the outer ISR's RTE, so it also completes before the trap proceeds.

### 4. Bounded conclusion

**Conditional producer-before-snapshot ordering is proven:** if the 0x21858 group is selected in an ATU31 dispatcher pass, the loc_3470C stores to FFFF85DA and FFFF85CC complete before the ISR returns; the subsequent trap snapshot copies their current values to FFFF85B2 and FFFF85A4 under IMASK=15.

**Freshness is not unconditional:** bit 0 is driven by the FFFFB62A == 10 event-count condition, while loc_3470C is driven by the independent bit-3 dispatcher gate (plus the bit-1 entry/re-entry gate). The counter's first-use value remains unknown, and a bit-0 release can snapshot an older source value if the six-entry producer group has not run recently. The later sub_31070 IPR-clear path can also clear IPRF; its runtime reachability relative to the continuing Path B loop remains unresolved. This is event-level serialization, not a guarantee of one fresh producer update per snapshot and not a firmware-wide single-writer proof.

No XML definition is changed by this result. It does not resolve the x50-versus-x400 axis-domain contradiction.


## 2026-12-25 frozen disposition — direct U8 FFFF85A4 map axes

**Freeze scope:** the seven V23 map views whose target readers use UBYTE `FFFF85A4`. This freezes the present definition policy; it does not close WO90232, establish every writer in the firmware, or identify the functions of the seven maps.

### Frozen finding

1. **Secure query representation:** these readers pass `U8[FFFF85A4]` directly into their target lookup helpers. The relevant `sub_22B44`, `sub_22B7C`, and `sub_22DA8` paths compare the byte against stored UBYTE breakpoints; no hidden ×50, ×4, or ×8 query conversion was found. The byte-query coordinate itself is therefore verified as raw UBYTE.

2. **Known producer arithmetic:** the pinned target listing establishes `U16[FFFF85CE] = U16[FFFF8596] >> 3`; `U16[FFFF85DA]` receives the same shifted source in the BSR delay slot at `0x3477A`. The `BF` at `0x34790` is not `BF/S`, so its following instruction performs the saturating clamp only on the fall-through path. At `0x34798`, the BSR delay slot writes `min(U16[FFFF85CE] >> 5, 0xFF)` to `FFFF85CC` before `sub_3459C` begins. That callee's return value is not the stored byte. The known snapshot copy then maps `FFFF85CC` to `FFFF85A4`.

3. **Why ×400 is not adopted:** PID 0x0C serialization and SAE decoding make the known `FFFF85DA` producer representation 12.5 diagnostic RPM per count. Combining that with the known right-shift relation yields a mathematically coherent 400-RPM-per-`FFFF85A4` count on that producer path (subject to the snapshot carrying that producer value). This arithmetic is retained as evidence; it is **not** by itself proof that the seven ROM breakpoint vectors are intended as physical RPM axes. Applying ×400 to those vectors gives ranges such as 6,400–48,000 RPM for `0x0A0E2`, 6,400–25,600 RPM for `0x0A652/0x0AC12`, 0–32,000 RPM for `0x0AB72`, and 3,200–48,000 RPM for the `0x0B012/0x0B112/0x0B212` family. Those outcomes are not a credible basis for promoting ×400 as the practical map-axis definition without independent evidence of the maps' operating domains.

4. **Why ×50 is not verified:** ×50 produces contextually plausible display ranges, but the examined query helpers contain no ×50 conversion and the currently known producer/mirror chain does not produce a 50-RPM-per-count byte. The ×50 presentation remains a user-approved working hypothesis only; it is not target-verified and must not be described as a resolved physical scale.

5. **Freshness boundary:** the recent interrupt trace proves conditional producer-before-snapshot ordering when the bit-3-gated `0x21858` callback group executes. The release bit-0 event does not force that group to run. Therefore a snapshot can copy an older `FFFF85CC` value, and unconditional per-snapshot freshness is not established. The known-path arithmetic does not eliminate the bounded alternate-writer, IPRF-lifecycle, or runtime-cadence boundaries already recorded above.

### Frozen V23 policy

- Canonical evidence-grade disposition for these seven views: **raw UBYTE query coordinate; physical RPM mapping unresolved**.
- Do **not** promote or restore `Axis_RPM_x400` for these map views on the strength of the diagnostic arithmetic alone.
- Preserve the current V23 `Axis_RPM_x50` views only as explicitly **provisional/contextual presentation**. Do not call ×50 verified.
- Keep `0x0AB62` separate and raw: its first query is `FFFF33EE`, not `FFFF85A4`, even though it shares ROM axis storage `0x0F54E` with `0x0AB72`.
- Keep `0x0A272` separate: it shares ROM axis storage `0x0E006` with `0x0A0E2`, but its query is UWORD `FFFF85DA` and its target lookup uses a different breakpoint-comparison convention. This freeze does not alter its separate ×50 view.
- No XML, ROM, LST, A2L, map payload, geometry, or axis bytes are changed by this freeze.

**Disposition:** FROZEN AS ABOVE. Reopen only if independent target evidence resolves the producer/query discrepancy—for example, a proven alternate runtime value path, call-time capture, or independently established physical operating domain. Further repetition of the existing helper arithmetic is not a sufficient reopening trigger. WO90232 remains **IN_PROGRESS**; this bounded axis disposition is not a work-order closure.

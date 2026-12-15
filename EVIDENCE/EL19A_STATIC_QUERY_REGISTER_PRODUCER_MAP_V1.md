# EL19A Static SH-2 Producer and Query-Register Map - V1

**Disposition:** RECORD_ONLY / bounded static trace. No live logging required. No ROM, LST, A2L, XML, calibration, or tooling edits.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, big-endian, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**A2L:** `EVIDENCE/64811000p2_m.a2l`, V6 donor context only.

## 1. Do not conflate the three state/copy paths

| Path | Source / writer | Snapshot/copy | Consequence |
|---|---|---|---|
| Live query word | `loc_28C5A` writes U16[`FFFF8496`] at `0x29302` | `sub_20DCE` copies prior U16[`FFFF8494`] to `FFFF8498`, then U16[`FFFF8496`] to `FFFF8494` at `0x20E34` | CID `0x1208` reads two bytes from live U16[`FFFF8496`]; helper consumers of `FFFF8494` use the rolling snapshot |
| 96-byte mirror bank | `sub_20DCE` copies 0x60 bytes from `FFFF8534` to `FFFF84D4` at `0x20EF0` | Offset map includes source `FFFF856C` (+0x38) to destination `FFFF850C` | `FFFF850C` is a mirrored field, not an independent producer |
| 40-byte snapshot bank | `sub_20DCE` calls `sub_21FFC` at `0x20F08`, source `FFFF85C4`, destination `FFFF859C`, length `0x28` | `FFFF85D1` (+0x0D) -> `FFFF85A9`; `FFFF85D6` (+0x12) -> `FFFF85AE` | The timer-derived `FFFF85D6` path explains `FFFF85AE`, **not** `FFFF85A9` |

The previous assumption that `FFFF85A9` shared the timer-derived `FFFF85D6` producer is rejected. Its source is `FFFF85D1`; the upstream writer of that source remains unresolved. The listing has several GBR+0x0D stores, but their active GBR bases must be resolved before assigning any to `FFFF85D1`.

## 2. Static timer/snapshot chain

### 2.1 Capture into FFFF85E4

`sub_257AC` is called by the periodic path at `0x208A6`. It sets GBR=`FFFF85C4` and applies two gates:

1. `U8[FFFF1E64].bit0`: `tst #1` at `0x257B6` followed by `bf` at `0x257B8`; if set, the routine returns without updating the capture value.
2. `U8[FFFF20C4]`: zero causes UDWORD `0xFFFFFFFF` to be stored at `FFFF85E4`; nonzero permits the calculation.

On the valid path, it reads a longword at effective address `FFFF14E0` (loaded via base `FFFF1054 + 0x48C`) and the previous longword `FFFF8650`. It forms an unsigned delta with borrow/underflow adjustment, shifts it right by five, stores UDWORD `FFFF85E4`, sets `FFFF8627.bit6`, and updates `FFFF8650` with the current longword. This is a timer/counter delta path; engineering meaning and units are not established.

### 2.2 Gate and transform into FFFF8596 / FFFF85D6

`sub_34476` tests `U8[FFFF99E9].bit3`:

- If bit3 is **set**, `bf loc_3449A` at `0x3447E` takes the zero path; `U16[FFFF8596]` is set to zero at the RTS delay slot `0x344A2`.
- If bit3 is **clear**, the routine calls `sub_21BE4` with `R0 = U32[FFFF85E4]` (loaded in the JSR delay slot) and `R1 = 0x02DC6C00`. It caps the result to `0xFFFF` and stores the UWORD at `FFFF8596`.

This branch polarity is confirmed from SH-2 semantics: `tst #imm,r0` sets T=1 when the masked bits are clear; `bt` branches on T=1 and `bf` on T=0. Thus the older V32 annotation that said “bit set calculates” is reversed.

`sub_344A4` reads U16[`FFFF8596`], shifts right six (three `shlr2` operations), and stores U16[`FFFF85D6`] at `0x344B4`. The subsequent 40-byte copy transfers that source field to U16[`FFFF85AE`].

## 3. Separate FFFF856C -> FFFF850C mirror

`sub_36012` establishes GBR=`FFFF8534`. It reads a signed longword from `FFFF3454+0x54`, normalizes it through four arithmetic right shifts, forms a fixed-point value through the multiply/shift sequence, clamps to UWORD, and stores that word at GBR+0x38 = `FFFF856C` at `0x3605C`. The later read of ROM word `0x9534` at `0x36054` is after this store and is not the operand used for the `FFFF856C` write. The periodic 96-byte bank copy then mirrors `FFFF856C` to `FFFF850C`.

This corrects a tempting but unsupported shorthand that treated `0x9534` as the direct scale for `FFFF856C`. Its other use(s) in the function are separate computations.

## 4. Query/source A2L joins: names are not width/units proof

- A2L measurement `vKMRCNT4` names `FFFF14E0` as UWORD, description “A low rotation stage counter”. The target timer routine above statically reads a **longword** at that effective address. Preserve this A2L/code width discrepancy; do not assume the UWORD label fully describes the target access.
- A2L measurement `vTE2INV_1` names `FFFF1860` as ULONG with description “tmp”. The target routine `sub_3723C` reads a **word** at `0x37256` through R13=`FFFF1860`. At `0x3726E`, it also reads a UWORD at `FFFF1054+0x68`. The A2L label does not prove a physical unit.
- A2L measurement `fVTFBONE` / alias `vVTFBONEf` names UBYTE[`FFFF1054`] as the “F/B control permission judgement flag”. The target uses `FFFF1054` as a base for dissimilar effective addresses and widths (e.g. +0x68, +0x48C, +0x1C1); it is not a homogeneous byte-array type.

### Representative downstream consumer

`sub_3723C` at `0x3723C` sets GBR=`FFFF8534`, reads U8[`FFFF857A`], U16[`FFFF1860`], and U16[`FFFF855A`], combines these with multiply/fixed-point shifts, compares/clamps the result, and selects `sub_22E7C` inputs at `0x372A8`. This establishes a static dataflow relationship and query path, not an engineering unit for the result.

## 5. Patent comparison - architecture only

U.S. Patent **US 6,276,333 B1**, “Throttle Control for Engine” (Nissan Motor Co.; granted 2001-08-21), documents an architecture in which the ECU reads accelerator opening and engine speed, computes target torque and a limit, and in one disclosed form uses an intake-flow-ratio representation before selecting a constrained target. See FIG. 6 (patent PDF sheet 6 of 13) and FIGS. 7-10. Source: https://patentimages.storage.googleapis.com/4a/ce/69/e6f5d1db994a06/US6276333.pdf

This is a relevant Nissan-era architecture comparison only. It does **not** establish that any named EL19A RAM cell, ROM table, or routine implements the patented variable or formula. No EL19A physical-unit or function identity is promoted from the patent.

## 6. Stop boundaries

- `FFFF8496/8494`: computation and snapshot are bounded, but physical meaning remains unresolved; CID `0x1208` is an observation of U16[`FFFF8496`], not a label for RPM, load, airflow, or torque.
- `FFFF850C`: source `FFFF856C` and periodic mirror are bounded; physical units remain unresolved.
- `FFFF85AE`: source `FFFF85D6` timer/capture transform and mirror are bounded; physical units remain unresolved.
- `FFFF85A9`: source `FFFF85D1` is known; upstream writer chain remains open.
- A2L/PDF labels provide corroboration and architecture context, not target proof for semantics.

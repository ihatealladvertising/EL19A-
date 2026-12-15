# WO90265 — callback slot 36 V8–V17 store-PC union and corrected-xref reconciliation (V18)

**Disposition:** additive RECORD_ONLY reconciliation. The slot-36 inventory now has a single deduplicated source-PC union across the published path ledgers and the prior callback-rooted indexed-writer audit. It surfaces eight callback-root CFG candidate PCs that were not yet present in the path-specific V8–V17 store ledgers. These eight are confirmed opcode-validated stores with exact corrected-xref spans; their callback reachability remains **CFG_PATH_CANDIDATE_NOT_RUNTIME_PROOF**. WO90265 remains **IN_PROGRESS**.

## Scope and input arithmetic

The explicitly named V8/V9 + V11–V17 ledger set contains **326 input rows / 311 unique store PCs**. The separate V10 `sub_3F500` subtree census contains 67 rows, of which 12 PCs already occur in V8 and **55 are additional unique PCs**. V10 is included in this consolidated slot-36 union so its already-bounded callback subtree is not silently omitted.

| Input family | Rows | Contribution / reconciliation |
|---|---:|---|
| V8 fixed-store additions | 28 | Baseline fixed subset |
| V9 FFFF1054-rooted helpers | 43 | Includes 3 rows already represented by V8 |
| V10 `sub_3F500` subtree | 67 | 12 overlap V8; 55 additional unique PCs |
| V11–V17 callback-root ledgers | 255 | Includes the V17 final-helper 54-row path |
| **V8–V17 total** | **393** | **366 unique store PCs; 27 duplicate ledger references** |
| Original indexed-writer audit, callback slot 36 | 29 | 21 already in V8–V17 union; 8 new PCs |
| **Reconciled union including audit candidates** | **422 input references** | **374 unique PCs; 48 repeated references** |

The specifically requested V8/V9 + V11–V17 subset (excluding V10) has 311 unique PCs. V10 adds 55 distinct PCs, bringing the complete V8–V17 ledger union to 366. The callback audit then contributes eight additional candidate PCs.

**Deduplication rule:** identity is the store instruction PC, not destination address. All distinct PCs remain separate even when they update the same byte/word span. Repeated appearances of the same PC across versions are collapsed to one row with all source versions retained. There are **zero conflicting width/effective-span definitions** for a repeated PC. The union has 192 unique (start, end, width) spans across 374 PCs, preserving alternate branch PCs.

## Corrected global xref join

Source: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`, blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`, 22,308 data rows. The union joins by exact instruction PC and checks write access, corrected start/end EA and width.

- **104/374** union PCs have an exact corrected-xref write row; all 104 agree on destination span and width.
- **270/374** have no PC row in this xref. This is not a negative writer result: the independently traced callback ledgers contain valid store PCs not represented in the xref file. No “no xref row” is used to discard a ledger store.
- **0/374** xref span/width mismatches.
- The original 29 callback-slot-36 audit candidates are **29/29** present in the corrected xref with `PASS_ROM_OPCODE` and matching corrected EA/width.

The xref's coarse function labels alone are not used to promote other stores into the callback closure. Callback-root candidate membership is taken from the audit's explicit slot-36 CFG field; unresolved indirect callback targets and runtime branch feasibility remain limitations.

## Eight previously unrepresented callback-root candidates

These eight rows have `callback_cfg_candidate_slots=36`, `ENTRY_ROOTED_CFG_PATH_CANDIDATE`, `CFG_PATH_CANDIDATE_NOT_RUNTIME_PROOF`, and `PASS_ROM_OPCODE`. They were absent from the V8–V17 per-path union and are added to this consolidated candidate census:

| Store PC | Callback path | Corrected destination | Width | Opcode | Instruction |
|---|---|---|---:|---|---|
| `0x00028C4A` | sub_28C36 | `0xFFFF101A–0xFFFF101B` | UWORD | `815D` | `mov.w r0, @(h'1A,r5)` |
| `0x0003E8A0` | sub_3E67C | `0xFFFF100C–0xFFFF100D` | UWORD | `8156` | `mov.w r0, @(h'C,r5)` |
| `0x0003E944` | sub_3E67C | `0xFFFF100C–0xFFFF100D` | UWORD | `8156` | `mov.w r0, @(h'C,r5)` |
| `0x0003E954` | sub_3E67C | `0xFFFF100C–0xFFFF100D` | UWORD | `8156` | `mov.w r0, @(h'C,r5)` |
| `0x0003E96C` | sub_3E67C | `0xFFFF100C–0xFFFF100D` | UWORD | `8156` | `mov.w r0, @(h'C,r5)` |
| `0x0003E97C` | sub_3E67C | `0xFFFF100C–0xFFFF100D` | UWORD | `8156` | `mov.w r0, @(h'C,r5)` |
| `0x0003F336` | sub_3E67C | `0xFFFF101A–0xFFFF101B` | UWORD | `816D` | `mov.w r0, @(h'1A,r6)` |
| `0x0004057C` | sub_403D8 | `0xFFFF1018–0xFFFF1019` | UWORD | `812C` | `mov.w r0, @(h'18,r2)` |

Path notes:
- The five `sub_3E67C` sites are inside the slot-36 direct helper call at `0x3C49A`; each writes UWORD `FFFF100C–FFFF100D`.
- `0x3F336` is another `sub_3E67C` store, writing UWORD `FFFF101A–FFFF101B`.
- `0x28C4A` is in nested helper `sub_28C36`, called from `sub_3E67C` at `0x3F30C`; it writes UWORD `FFFF101A–FFFF101B`.
- `0x4057C` is in direct slot-36 helper `sub_403D8` (root callsite `0x3C4BE`); it writes UWORD `FFFF1018–FFFF1019`. The V8 structural report already corrected the stale inline address comment for this instruction; it was not a row in the 28-row fixed-additions ledger.

Five PCs to one destination and two PCs to another are deliberately kept distinct; none is collapsed by EA.

## Four blocker-window result

**0/374** effective spans intersect:
- `FFFF84EA`
- `FFFF8494`
- `FFFF119C–FFFF11A3`
- `FFFF1D3E–FFFF1D3F`

The eight new candidates lie in `FFFF100C–FFFF101B`, outside all four windows. This does not resolve possible absolute-RAM aliases of stack-relative stores because the absolute SP high-water bound remains unproven.

## Provenance and limitations

Input blobs:
- V8: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_FIXED_STORE_ADDITIONS_V1.tsv.gz.b64` — blob `1f36403d2fa6a2f0b8336a9998be64d50d6bd989`.
- V9: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_BASE1054_HELPER_DESTINATIONS_V1.tsv.gz.b64` — blob `19e71520fd70015b3d9b90365cafcf499115208d`.
- V10: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F500_STORE_CENSUS_V1.tsv.gz.b64` — blob `4f9dc59fe81c8645386a0fdbf978ddc9d167071c`.
- V11: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3F390_SUB3F3FC_STORE_TRACE_V1.tsv.gz.b64` — blob `62d5970b96abb22a565011b873d9699f6c0e1735`.
- V12: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3E30C_SUB3E390_STORE_TRACE_V1.tsv.gz.b64` — blob `a43631f4266143d2d0d41bfb19fd110c0ba9920b`.
- V13: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3E2D2_COMPUTED_STORE_TRACE_V1.tsv.gz.b64` — blob `e835f6b1f638d082294ae58f2f1865d6357fc3ec`.
- V14: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB3D9FC_DESCENDANT_STORE_CENSUS_V1.tsv.gz.b64` — blob `1a5dcf941fd39ce641a1c140325c15366c2b938f`.
- V15: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB401F4_STORE_TRACE_V1.tsv.gz.b64` — blob `610256dd40a1a93550e5bdf09c4f9697adeb9c5a`.
- V16: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB401E2_SUB4035C_STORE_TRACE_V1.tsv.gz.b64` — blob `994858d22dc392de40bffd8ec46a382530feeef3`.
- V17: `EVIDENCE/EL19A_WO90265_CALLBACK_SLOT36_SUB4110C_SUB4128A_TAIL_STORE_CENSUS_V1.tsv` — blob `d987b5569c556033714c9216b9a1b6c4e158a633`.
- Callback candidate audit: `EVIDENCE/EL19A_WO90265_INDEXED_WRITER_AUDIT_V1.tsv` — blob `ac4936207c5fe97cd0d240cc373cd065ca9921f7`.
- Corrected global xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` — blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`.

The consolidated TSV is a PC-keyed union of these sources. It preserves version provenance, base/offset fields where supplied, corrected-xref join status, callback-36 candidate status, and blocker-window results. It does not infer callback reachability from function-name similarity.

**Status:** WO90265 remains **IN_PROGRESS**. The eight new rows are static CFG candidates only; branch feasibility is not proven. Remaining global computed-destination and indirect callback-target coverage, stack-to-absolute-RAM alias bounds, hardware/state sink coverage, and Population A/B extent reconciliation are not closed by this pass. Population B remains 158 (one exact witness; 157/158 residual). No ROM, LST, A2L, XML, calibration, tools, Findings, unrelated work orders or denominator changes.

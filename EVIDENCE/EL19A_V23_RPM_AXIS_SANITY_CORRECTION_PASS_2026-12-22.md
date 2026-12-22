# V23 RPM Axis Sanity Correction Pass — 2026-12-22

**Disposition:** REVIEW BRANCH ONLY; do not release or use for tuning.  
**Base:** `main` at `0257b0d70e79b8e5fd445104c439f736a8f79891`.  
**Original V23 preview blob:** `f28730250c752c9d5db3a9749fc63178b5ae7be7`.  
**Edited preview:** `out/v23_staging/wo90358_4415384fbc5c6cc4/EL19A_SH7058_tunable_v23.preview.xml`.  
**Branch:** `review/v23-rpm-axis-corrections-20261222`.  
**Latest preview blob:** `084b1c781c9954976dca24a4e6f5dfb4a1be6817`.  
**Target ROM:** `VERSA f501.bin`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Summary

The pass checked the stored breakpoint bytes in the pinned target ROM rather than treating existing XML axis captions as evidence. Several V23 RPM axes had 400 RPM/bin applied to values whose resulting ranges were far outside a plausible engine-speed domain. Other axes were reversed or mislabeled as RPM despite being raw query vectors.

### Corrections made

| Address | V23 presentation | Review-branch presentation | Basis |
|---|---|---|---|
| `0x0E2A1` | 400 RPM/bin | 50 RPM/point, provisional | Bytes `[16,24,56,64]` -> 800..3200 RPM; 400/bin implied 6400..25600. Prior target-axis work identifies this as an RPM-indexed idle correction axis. |
| `0x0F54E` | 400 RPM/bin | 50 RPM/point, provisional | `[0,44,70,80]` -> 0..4000 RPM; 400/bin implied 0..32000. |
| `0x0F49E` | 400 RPM/bin | 50 RPM/point, provisional | `[24,40,56,64,72,80,88,104]` -> 1200..5200 RPM; 400/bin implied 9600..41600. |
| `0x0F4AE` | 400 RPM/bin | 50 RPM/point, provisional | Same plausible 1200..5200 RPM sequence. The paired `0x0F4CA` remains the raw query-index axis. V20 evidence corrected the earlier V19 axis/query association; the 400-RPM multiplier remains implausible. |
| `0x0E5CC` | 400 RPM/bin | 50 RPM/point | `[14,40,96,136]` -> 700..6800 RPM; 400/bin implied 5600..54400. |
| `0x0F186` | 400 RPM/bin | 50 RPM/point, provisional | Shared eight-point vector `[20,36,52,68,84,100,116,132]` -> 1000..6600 RPM; 400/bin is implausible. Six conditional-family roots share this vector. Their Z payloads remain unchanged. |
| `0x0F576` / `0x0F57E` | RPM / raw-X, 400 RPM/bin | NTC temperature / RPM, respectively | Reversed the axis roles. `0x0F576=[20,24,32,40,56,72,88,112]` is the plausible AN27 raw-minus-50 temperature vector; `0x0F57E=[65,80,100,120,130,140,150,155]` is the plausible RPM vector at 50 RPM/point. V19's target note associates `0x0F576` with the `0x0F406` AN27 curve and `0x0F57E` with the RPM snapshot. ECT-versus-IAT identity remains unresolved. |
| `0x0F226` / `0x0F22E` | RPM at 400/bin / raw-X | RPM at 50/point, provisional / raw-X | Retained the later V23 query-role assignment (Y queried by the `FFFF85A4` snapshot; X derived from `U16[FFFF8494]`) but rejected 400/bin: `0x0F226=[14,24,32,42,53,63,74,84]` gives a plausible 700..4200 RPM at 50/point, versus 5600..33600 at 400/bin. The physical relationship of the final `FFFF85A4` byte remains unresolved under WO90260, so this presentation is explicitly provisional. |
| `0x0ECEE` inline static grid | 3200..51200 RPM | 400..6400 RPM, provisional | The query transform is `q=min(max(U8[FFFF85A4]-8,0)<<1,255)`. Under the plausible 50-RPM/count interpretation, the inverse is `RPM=400+25*q`, not `3200+200*q`. Keep provisional because WO90260 leaves the final byte's physical unit unresolved. |
| `0x0E678` / `0x0E688` inline grids | Named RPM, raw scale | 0..6000 RPM at 25 RPM/point, provisional | Both dashpot tables use the explicit monotonic grid `0,16,...,240`; 25 RPM/point gives the normal 0..6000 RPM range. No target reader/unit proof was added in this pass. |

### Deliberately retained

- `0x0F8F2` remains `Axis_RPM_x3p125`: re-reading the exact ROM bytes gives `[0,25,50,100,150,200,300,400,500,600,675,700,725,750,775,800]`, which maps to a plausible 0..2500 RPM range. A preliminary parser pass had accidentally read the parent table's payload instead of this nested axis; that false lead was reverted.
- The known `Axis_RPM_x50`, `Axis_RPM_x25`, `Axis_RPM_x12p5`, `Axis_RPM_u16_shll8`, and other already plausible axes were not globally rescaled.
- Z-cell scalings, table payloads, and the V22 baseline were not changed.
- No semantic promotion was made from donor shape alone.

## Evidence boundaries

- `EVIDENCE/EL19A_V19_RPM_AXIS_BATCH_V1.md` records the earlier target RPM axis sweep, including the `0x0F576` AN27 temperature association, `0x0F57E` RPM association, `0x0E5CC` 50-RPM axis, and the 50-RPM examples at `0x0E2A1`, `0x0F54E`, and `0x0F49E`.
- `CONTROL/WO90260.md` and its evidence report explicitly leave the final physical interpretation of `FFFF85CC/FFFF85A4` unresolved. Therefore breakpoint-range corrections tied to that byte are marked provisional, not target-verified.
- WO90246/V18–V21 evidence records the ROM-resident `0x0F226` / `0x0F22E` pair and the later query-role assignment. The 50-RPM scale on `0x0F226` remains a range-based provisional inference in this patch.
- This pass does not claim that every RPM-labelled axis has been semantically traced, nor that the entire V23 XML is ready for tuning.

## Validation performed

- Target ROM was fetched from the repository and its decoded length was exactly 1,048,576 bytes.
- The edited XML still contains 763 table nodes and 385 axis nodes.
- XML tag nesting check: 0 mismatches, 0 unclosed tags.
- No remaining `Axis_RPM_x400_P` or `Axis_RPM_x200_plus3200_Static` assignments.
- No axis still has an RPM title paired with `Raw_UBYTE` or `Raw_UWORD` scaling.
- This was a structural/tag-balance check, not a RomRaider application import or full project regression run.

**No changes were made to `main`. No PR has been opened.**

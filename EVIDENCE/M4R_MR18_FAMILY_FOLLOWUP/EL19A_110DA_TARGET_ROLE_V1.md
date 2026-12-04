# EL19A 0x110DA — Target-Side Role Trace V1

**Status:** Target role partially resolved; stack gates and downstream consumers open. **Disposition:** RECORD_ONLY.

## Pinned vectors

Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

- Axis `0x0FC40`: 8 UWORD big-endian knots `[50,55,60,65,70,75,80,90]`; bytes `00320037003c00410046004b0050005a`; SHA-256 `b02a86a5872b9e82654b2bd80317494a9001c90939046d8354bc77cc73da9ea5`.
- Curve `0x110DA`: 8 UWORD big-endian values `[2212,2589,2949,3293,3561,3783,4014,4506]`; bytes `08a40a1d0b850cdd0de90ec70fae119a`; SHA-256 `8b3d321053eefdba63c843cf80a97a172c0555bc805283b437ee762db6405898`.

Both windows were independently re-read from the pinned ROM.

## Query input and interpolation

WO90034 proves callback #22 `loc_353EC` writes `U8[FFFF84BE]` at `0x03544E`. The current-input path uses AN27/channel 0x1B NTC curve `0xF406` via `FFFF84C1`; a prior-cycle hold path reads `FFFF84C5`; an alternate source `FFFF9B20+0` is selected when `FFFF9BC0.bit0` is clear.

On the current AN27/F406 path, WO65056 records raw-minus-50°C scaling. Thus knots 50..90 conditionally correspond to 0..40°C on that source path only. The alternate source's physical meaning remains unknown.

`sub_22F54` searches the UWORD axis through `sub_2340C), then interpolates adjacent UWORD curve entries with `sub_231C8`. For in-range queries, the Q16 fraction is `floor((query-lower)*65536/(upper-lower))`, calculated with the unsigned DIV1 helper `sub_23700`. The ascending curve result is `lower_value + floor((upper_value-lower_value)*fraction/65536)`; no rounding. Exact knots and out-of-range queries hold the endpoint values.

| Query | Table result | Result × 64 |
|---:|---:|---:|
| 50 | 2212 | 141568 |
| 52 | 2362 | 151168 |
| 55 | 2589 | 165696 |
| 60 | 2949 | 188736 |
| 65 | 3293 | 210752 |
| 70 | 3561 | 227904 |
| 75 | 3783 | 242112 |
| 80 | 4014 | 256896 |
| 85 | 4260 | 272640 |
| 90 or above | 4506 | 288384 |

## Proven runtime role

`sub_90EA4` reads `U8[FFFF84BE]` at `0x091110` and calls `sub_91510` at `0x09111C`. In the eligible branch, `sub_91510` calls `sub_22F54` at `0x09154A` using curve `0x110DA), axis `0x0FC40), query in R6.

The returned UWORD is zero-extended and shifted left six bits at `0x09154E–0x091554), then compared at `0x091556` against R8. R8 originates from `U32[FFFF9714+0x58]`, loaded at `0x090FD4), moved through R13 and passed as R6; `sub_91510` copies it to R8. Therefore **0x110DA supplies a query-dependent threshold, scaled by 64, for comparison against a separate 32-bit runtime value.** The table result itself is not the returned longword.

Additional caller inputs:
- R5 = `U32[FFFF9714+0xBC]`, read at `0x09111A), required nonzero.
- R7 = `U8[FFFF1992]), read at `0x090FBA), required nonzero for the 0x110DA path.
- `U8[FFFF971C].bit7` must be clear.
- Stack arg +0 (read into R9 at `0x091522`) must equal 1; stack arg +4 (read into R13 at `0x09152C`) must be nonzero. Their defining caller stores remain unresolved.

`sub_91510` writes local flags +6/+7 (one selected flag set to 1), local status +8 (set to 1), and local longword +0 (echo of R8). The caller's output pointers resolve as follows: `0x0910EA -> FFFF1BC5` (flag +6), `0x0910FE -> FFFF1BC6` (flag +7), `0x09110A -> FFFF9768` (longword +0), and `0x091114 -> FFFF1BC7` (status +8). Independent downstream readers of these destinations are not yet identified.

## Alternative curve branch

At `0x0911BC`, the caller tests R7. If R7 is zero, it skips the 0x110DA threshold branch and invokes a separate `sub_22F54` lookup using curve `0x10A74), axis `0x0FB32), and the same `FFFF84BE` query at `0x0911C6). That result is multiplied by 255 and stored at `GBR+0x40`. If R7 is nonzero, the second lookup is skipped. These are alternative lookup branches, not one combined calibration.

## Remaining boundaries

Trace the upstream writer/domain of `U32[FFFF9728]` (copied by `sub_915A4` to comparator field `FFFF976C`), the state producers of selector `U32[FFFF97C8]` and guard `U32[FFFF97D0]`, and independent readers of `FFFF1BC5/1BC6/1BC7`. The two stack gates and the `FFFF9768` first consumer are now resolved. The alternate `FFFF9B20+0` source also remains an explicit provenance boundary. No curve unit/physical output domain is assigned; no M4R semantics or XML changes.


## 2026-12-04 — caller inputs and comparator producer correction

A raw listing re-read corrects the earlier caller register notes:
- Comparator operand is **U32[FFFF976C]**, not FFFF975C. It is loaded at PC `0x0910CE` from GBR=`FFFF9714` + `0x58`, moved through R13/R6, then copied by `sub_91510` into R8.
- The operand is prepared by `sub_915A4`, called at `0x0910CA`. The caller places `FFFF976C` in sub_915A4's stack argument +0xC at `0x091070`; the callee loads `U32[FFFF9728]` at `0x0917D0` and writes it to the supplied pointer at `0x0917DA`. Thus the comparison value is a copied state word, not a value directly loaded at 0x090FD4. The initializer `sub_91A4A` sets `FFFF9728` to `0xFFFFFFFF` at `0x091A8E`; dynamic runtime updates of that word remain to be established.
- R5 is `U32[FFFF97D0]` (GBR+0xBC), read at `0x09111A`, nonzero guard.
- R7 is `U32[FFFF97C8]` (GBR+0xB4), read at `0x0910F2`, nonzero selector for the `0x110DA` branch. The byte `U8[FFFF1992]` was used earlier as an input to `sub_915A4` and is overwritten in R7 at `0x0910F6`; it is not the selector consumed by `sub_91510`.
- Stack mode arg +0 comes from `U8[FFFF1CD1]` (loaded at `0x09108C`, staged at SP+3 at `0x091096`) and must equal 1.
- Stack enable arg +4 uses the low byte `U8[FFFF85DB]` of `UWORD[FFFF85DA]` (word loaded at `0x0910A0`, staged at SP+6 at `0x0910A8`) and must be nonzero.
- Output longword `FFFF9768` is consumed after the call: PC `0x091128` loads it and `0x09112A` copies it to `FFFF3370+0x38`. The three flag/status bytes `FFFF1BC5/1BC6/1BC7` remain unresolved beyond their writes.

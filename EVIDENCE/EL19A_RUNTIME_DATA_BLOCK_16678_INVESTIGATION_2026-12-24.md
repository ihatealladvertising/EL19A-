# EL19A runtime data-block investigation: 0x16678 and adjacent pointer sequences

**Date:** 2026-12-24  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N  
**Status:** additive, record-only investigation; parser reconstruction remains incomplete  
**Calibration/XML impact:** none. No XML definitions or ROM bytes changed.

## Scope

This note preserves the current investigation of the structured data block beginning at ROM `0x16678`, its executable consumers, and the separate adjacent pointer/mixed-longword areas around `0x16D94`, `0x16DD8`, and `0x16F8C`.

The key discipline is to keep the `0x16678` runtime block separate from later data areas until an actual reference or traversal proves a relationship.

## Findings established so far

### 1. The block at 0x16678 is operational runtime data

The block beginning at `0x16678` is not merely an unreferenced catalogue. Several executable routines reference addresses within it:

- `0xB6BC0` refers to `0x1667C` (`0x16678 + 0x04`).
- `0xB77B4` refers to `0x166F8` (`0x16678 + 0x80`).
- `0xB77C0` refers to `0x166F4` (`0x16678 + 0x7C`).
- `0xB7D80` and `0xB7E18` refer to `0x16728` (`0x16678 + 0xB0`).

The data preview contains repeated record-like material, including IDs in the `0x0183`–`0x018B` range, flags/parameters, RAM addresses (including `FFFFB41A` and `FFFFB41E`), and ROM/RAM pointers. These observations establish a structured runtime data area, but do not yet establish its record stride or complete field schema.

### 2. Two consumer paths touch the 0x16728 region; interpretation is not reconciled

The code around `0xB7D1A` uses an index scaled by four, reads a longword from the table base associated with `0x16728`, treats the result as a pointer, and copies four bytes from the pointed-to object into an output buffer.

A separate path around `0xB7D90` uses the same annotated table base, scales an index by two, reads a UWORD, and uses the value in a RAM bit-manipulation operation relative to `FFFF9BD4`. The high byte supplies a RAM-byte offset; remaining bits participate in the mask operation.

These are distinct access patterns. It is not yet established whether they address separate subranges, operate under different modes, or reflect an annotation/boundary issue. Do not collapse them into a single field interpretation until the exact instructions, index bounds, and data bytes are reconciled.

### 3. Related consumers at 0x166F4 and 0x166F8 are also distinct

The `0xB77B4` path reads UWORD values from the region associated with `0x166F8`; the high byte is used as a RAM offset and the remaining bits feed a bit-mask operation.

The `0xB77C0` path references `0x166F4` and uses a four-byte stride consistent with indexed pointer selection. The full record relationship among these areas and the `0x16728` consumers remains to be reconstructed.

A separate path at `0xB7D90` must not be conflated with the `0xB77B4` path merely because both perform indexed RAM bit operations.

### 4. Helper sub_B49BE is an indexed runtime-state helper

`sub_B49BE` accesses `FFFF3DB4` using an index supplied in `r4`, and conditionally writes a byte supplied in `r5`. This is consistent with indexed runtime-state management, but its semantic role and relationship to the `0x16678` records are not established.

### 5. The later 0x16D94 pointer array is a separate confirmed object

`0x16D94–0x16DD4` is a contiguous array of 17 big-endian 32-bit RAM pointers:

| ROM address | RAM target |
|---:|---:|
| `0x16D94` | `FFFF2AC3` |
| `0x16D98` | `FFFFA338` |
| `0x16D9C` | `FFFF98F0` |
| `0x16DA0` | `FFFF84B7` |
| `0x16DA4` | `FFFF84BB` |
| `0x16DA8` | `FFFF98F4` |
| `0x16DAC` | `FFFF84F4` |
| `0x16DB0` | `FFFF28B6` |
| `0x16DB4` | `FFFF2A2E` |
| `0x16DB8` | `FFFF2AC2` |
| `0x16DBC` | `FFFF84B7` |
| `0x16DC0` | `FFFF98F0` |
| `0x16DC4` | `FFFF3209` |
| `0x16DC8` | `FFFF3208` |
| `0x16DCC` | `FFFF98D4` |
| `0x16DD0` | `FFFF28AF` |
| `0x16DD4` | `FFFF28B0` |

The entry at `0x16DB4` points to `FFFF2A2E`, which is the first byte of the five-byte output written by `sub_2ABE0` (`FFFF2A2E–FFFF2A32`). This is a real address overlap, not proof that the pointer array is consumed by that routine. No direct code consumer of the `0x16D94` array has yet been established.

### 6. The sequences at 0x16DD8 and 0x16F8C remain untyped

The longword-oriented sequence beginning at `0x16DD8` contains repeated ROM values including `0x0001502C`, mixed with RAM addresses and repeated pointer patterns. A similar mixed sequence begins around `0x16F8C`. Descriptor-like structured data is plausible, but element width, stride, field roles, and consumer are unproven.

Important correction: the bytes at `0x16F50–0x16F53` are `FF FF A3 38`, i.e. one big-endian longword `0xFFFFA338`. The disassembler's split interpretation of `A3 38` as a branch is a data/code-boundary artefact; there is no established branch to `0x175C6`.

### 7. 0x1502C is not an established callback

`0x1502C` lies inside the larger data object beginning at `0x14658`, at offset `+0x9D4`; the next separately labelled object begins at `0x150A0`. Treat repeated `0x0001502C` values as possible data/substructure pointers, not callback addresses. No executable-code interpretation is supported.

A separate routine around `0x815B0` uses tables at `0x150A0`, `0x150E0`, and `0x15120` to inspect 16 RAM locations and compare pointed-to values against per-entry thresholds. That routine is not evidence that `0x16DD8` belongs to it.

## Parser reconstruction: explicitly still open

The requested parser reconstruction did **not** complete in this pass. In particular, the following must remain unknown rather than being guessed:

- actual record stride and exact record boundaries for the `0x16678` region;
- meanings, widths, and signedness of each record field;
- complete mapping of IDs (including `0x0183`–`0x018B`) to record instances;
- pointer-field target classes and whether they refer to RAM state, four-byte records, or other tables;
- precise mapping from individual record IDs/fields to the two `0x16728` consumer paths and the `0x166F4`/`0x166F8` paths;
- whether the two `0x16728` access patterns use disjoint indexed subranges or mode-dependent interpretations.

No record stride, semantic field label, or XML name is promoted by this note.

## Next bounded investigation

1. Re-read the complete instruction windows around `0xB7D0A–0xB7D90`, including prologue, all branches, index sources, bounds, and register lifetimes. Resolve the apparent four-byte pointer versus two-byte mask access against exact address arithmetic.
2. Dump the exact bytes and aligned longword/word interpretations from `0x16678` through at least `0x16C7A`; identify candidate record boundaries using repeated IDs, padding, and pointer-field alignment.
3. Correlate every candidate field with the actual loads in the `0xB6xxx`, `0xB77xx`, and `0xB7Dxx` routines. Infer stride only where repeated address arithmetic and record starts agree.
4. Map IDs and pointer targets to each consumer path, preserving unresolved fields.
5. Only after that, resume the separate consumer search for `0x16D94`, `0x16DD8`, and `0x16F8C`. Do not assume adjacency implies common ownership.

## Change control

- Record-only evidence update.
- No ROM modification.
- No RomRaider XML modification.
- No work order created, claimed, or closed.
- No scanner/tool development undertaken.

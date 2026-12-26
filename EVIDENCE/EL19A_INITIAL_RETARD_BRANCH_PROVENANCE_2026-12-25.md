# EL19A initial-retard branch provenance — `sub_45AB6` (2026-12-25)

**Disposition:** RECORD_ONLY / bounded target-side branch and state-provenance refinement. WO90274 remains IN_PROGRESS. No ROM, LST, A2L, XML, XDF, calibration payload, axes, scalings, or work-order lifecycle changes.

## Target and evidence identity

- Target: `f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Target ROM MD5: `46991697c502052752a2cabcb84c9e27`.
- Target ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Pinned Stage-16 disassembly listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`.
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- Existing five-window/family record: `EVIDENCE/EL19A_IGNITION_A2L_CHAIN_PROGRESS_2026-12-25.md` §3 and §7.

## 1. `FFFF8486` is a copied vehicle-speed-associated state byte

### Transport provenance

In `sub_20DCE`, the block-copy call at PC `0x20E20` copies ten bytes from `FFFF848A–FFFF8493` to `FFFF8480–FFFF8489`. Therefore destination `FFFF8486` is the copied snapshot of source `FFFF8490` (offset +6). The earlier direct-xref observation that `FFFF8486` had no direct writer is not a no-writer conclusion; the block transport supplies its producer.

### Source byte production

The live byte `FFFF8490` is written by `sub_36166`:

- `sub_35E28` reaches `sub_360C8` and then `sub_36166` through the registered callback path.
- `sub_360C8` reads `U16[FFFF854A]`. For values below `0x14`, it resets `U16[FFFF856A]` to zero. Otherwise it updates `FFFF856A` using a 15:1 history filter (approximately `(input + 15 × previous) / 16`), with a one-count step correction when rounding would leave the filtered value unchanged while the input differs.
- `sub_36166`, when `FFFF8399.bit3` is clear, divides `U16[FFFF856A]` by `0x14`, caps the quotient at `0xFF`, and writes that byte to both `FFFF8490` and `FFFF8591`.
- `sub_360C8` also writes a separately scaled result, `(10 × filtered) / 25`, to `FFFF8492`. This adjacent output is not the byte copied into `FFFF8486`.

The same `FFFF8591` byte is consumed by the Mode 01 OBD PID `0x0D) path in `sub_B89FE`; that path applies its ROM gate, shifts the byte left once and caps the result. This independently supports a **vehicle-speed-associated** interpretation for the shared `FFFF8490/FFFF8591` byte. It does not prove the raw source of `FFFF854A`, a sensor/pin identity, or a native engineering unit for `FFFF8490` / `FFFF8486`.

**Naming boundary:** describe `FFFF8486` as a snapshot of a vehicle-speed-associated state value. Do not call it raw sensor speed or assign km/h scaling from this trace alone.

## 2. Speed-conditioned split between `0x0F316` and `0x0F31A`

Inside `sub_45AB6`:

1. PC `0x45BA8` reads `FFFF8486`.
2. The local state byte's bit 4 is tested. If already set, the routine adds 2 to the copied speed-associated byte before comparing; this is a state-dependent correction/hysteresis term.
3. The adjusted byte is compared with ROM threshold byte `ROM[0x8E59]` at `0x45BC4`.
4. When the adjusted value is above the threshold, local bit 4 is cleared; otherwise local bit 4 is set.
5. That local bit is stored in the routine's state byte at `FFFF1D99+0x85 = FFFF1E1E`, and tested again to select the lookup window:
   - bit 4 set selects `0x0F31A` (read at PC `0x45C1A`);
   - bit 4 clear selects `0x0F316` (read at PC `0x45C02`).

Thus the `0x0F316` / `0x0F31A` split is **vehicle-speed-conditioned**, using a ROM threshold and a prior-state +2 adjustment. The threshold's physical scale is not established. This is not evidence that either branch is an idle-only path, and it does not map either branch to a particular donor suffix.

## 3. `FFFF8613.bit4` is a copied status bit with no established activation source

- In `sub_20DCE`, the block-copy call at PC `0x20FE2` copies seven bytes from `FFFF861A–FFFF8620` to `FFFF8613–FFFF8619`. Thus the bit tested at `0x45E7C` is a snapshot of `FFFF861A.bit4`.
- Startup initialization in `sub_275C` writes the word `0x264C` at `FFFF8618`; this makes the initial source byte `FFFF861A = 0x26`, whose bit 4 is clear.
- The identified source-byte writers update other bits while preserving bit 4: bit 5 in `sub_5279E`; bit 3 in `sub_B0C1A` and the clear in `sub_B37B0`; bit 2 in `sub_B0FD8`, `sub_B1A24`, `sub_B3924`, and `sub_B3AB2); and bit 1 in `sub_5293C`. The inspected `sub_B3FB8` site is a reader. These known updates do not set or clear bit 4.
- The optional branch at `0x45E7C` loads ROM byte `0x84E3` only when the copied bit is set. No activation path for this bit was established in the traced initialization and known-writer set.

**Naming boundary:** the branch appears inactive under the identified software initialization/writer paths, but this is not an absolute proof that the bit can never be set (unindexed, computed, external, or otherwise unmodeled sources remain outside the bounded evidence). Do not label the bit as idle status, coolant prohibition, or `mTTRADV22)'s “step from idle” selector. Do not use it to assign an individual donor suffix.

## 4. Five-window family disposition remains unchanged

The five target windows remain a strong family-level match to the V6 A2L `mTTRADV1`, `mTTRADV2`, `mTTRADV22`, `mTTRADV3`, and `mTTRADV4` set, but their individual suffix mapping is still unresolved:

| Target address | Read PC | Stock bytes |
|---|---:|---|
| `0x0F312` | `0x45BA4` | `07 0A 0F 0F` |
| `0x0F316` | `0x45C02` | `04 07 0A 0F` |
| `0x0F31A` | `0x45C1A` | `07 07 0A 0F` |
| `0x0F31E` | `0x45C7A` | `07 07 0A 0F` |
| `0x0F322` | `0x45C8C` | `04 07 0A 0F` |

The five 4-point windows are indexed with `min(R7 >> 2, 3)` and converge on the common selected-byte store at `FFFF1054+0x5C9 = FFFF161D` (PC `0x45C94`). Keep the current packed storage representation: `0x0F316` remains an 8-byte root covering the `0x0F316` and `0x0F31A` halves; `0x0F312`, `0x0F31E`, and `0x0F322` remain separate 4-point roots. No overlaps or new roots are introduced by this evidence update.

The speed trace resolves only the `0x0F316` / `0x0F31A` branch split. The remaining local selectors for `0x0F312`, `0x0F31E`, and `0x0F322` still require branch-by-branch treatment before suffix-level donor labels can be assigned.

## 5. Reused repository evidence

- `CONTROL/WO65103.md` — block-copy primitives and the `sub_20DCE` transport ledger.
- `CONTROL/WO90271.md` — signal-path atlas context and the `FFFF8490/FFFF8591` vehicle-speed-associated value lineage.
- `CONTROL/WO90274.md` — active ignition/coil trace; this note is an incremental child record, not closure.
- `CONTROL/WO65062.md`, `CONTROL/WO65059.md` — adjacent state-byte/bit reader and writer boundaries.
- `EVIDENCE/WO65118_ram_byte_bit_xref.tsv` and `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` — fixed and unresolved RAM byte/bit cross-reference; block copies and computed/external paths must not be inferred absent from direct-write rows.

**Next bounded trace:** continue inside `sub_45AB6` with the local gates selecting `0x0F312`, `0x0F31E`, and `0x0F322`. Reuse the now-resolved speed/snapshot facts; do not rerun their provenance or repeat the five-window census.


## 6. A2L-order crosswalk: provisional suffix assignments are now made

### Donor-side clue

The V6 A2L inventory in CONTROL/WO65312.md lists five consecutive four-point REC_UBYTE_C curves in the same function group, KF7-320A.15[4] (Initial Retard Calculation):

| Order | A2L symbol | Donor address | A2L description |
|---:|---|---:|---|
| 1 | mTTRADV1 | 0xDB3E | Initial retard quantity table 1 |
| 2 | mTTRADV2 | 0xDB42 | Initial retard quantity table 2 |
| 3 | mTTRADV22 | 0xDB46 | Initial retard quantity table 22; “When it steps from the idle” |
| 4 | mTTRADV3 | 0xDB4A | Initial retard quantity table 3 |
| 5 | mTTRADV4 | 0xDB4E | Initial retard quantity table 4 |

The donor metadata predicts a common four-point axis 0, 1.4, 2.8, 4.2 degrees and identity/1-degree-per-count Z metadata. These are donor definitions only; neither the physical axis nor degree scaling is imported into EL19A.

### Target-side confirmation

The pinned EL19A target contains five ordered four-byte UBYTE lookup windows, read within the same routine sub_45AB6, indexed by the same query-derived four-point selector, and converging on the same output byte FFFF161D. Their target addresses and reader PCs line up in the same ordinal order as the five donor A2L declarations:

| Order | Target window | Reader PC | Stock UBYTE values | Provisional A2L label |
|---:|---|---:|---|---|
| 1 | 0x0F312–0x0F315 | 0x45BA4 | 07 0A 0F 0F | mTTRADV1 |
| 2 | 0x0F316–0x0F319 | 0x45C02 | 04 07 0A 0F | mTTRADV2 |
| 3 | 0x0F31A–0x0F31D | 0x45C1A | 07 07 0A 0F | mTTRADV22 |
| 4 | 0x0F31E–0x0F321 | 0x45C7A | 07 07 0A 0F | mTTRADV3 |
| 5 | 0x0F322–0x0F325 | 0x45C8C | 04 07 0A 0F | mTTRADV4 |

The target selector is q = max(U8[FFFF84B6] - U8[FFFF8527], 0); i = min(q >> 2, 3). The subtraction/underflow clamp is formed at 0x45AEE–0x45B20; the index clamp/divide is repeated for the selected windows. The selected byte is stored at FFFF1054+0x5C9 = FFFF161D at 0x45C94.

The branch matrix confirms that all five windows are real alternatives rather than a mere adjacent-data coincidence:

| Local selector state | Target window |
|---|---|
| FFFF1E1E.bit2 = 0, FFFF1D82.bit6 = 1 | 0x0F312 |
| FFFF1E1E.bit2 = 0, FFFF1D82.bit6 = 0, ordinary arm | 0x0F316 |
| FFFF1E1E.bit2 = 0, FFFF1D82.bit6 = 0, extra state/speed-qualified arm | 0x0F31A |
| FFFF1E1E.bit2 = 1, FFFF1D82.bit6 = 1 | 0x0F31E |
| FFFF1E1E.bit2 = 1, FFFF1D82.bit6 = 0 | 0x0F322 |

For the 2/22 pair, the special split uses the current/previous FFFF860B/FFFF860F.bit3 snapshots, the state byte FFFF3920, and the local speed-threshold/hysteresis bit 4. The exact physical meaning of bit 3 and an EL19A “idle” interpretation have not been independently proven. Nevertheless, the ordered five-object A2L declaration, matching target count/type/length, same routine, same index construction, common sink, and branch-selected 4+4 storage support the provisional ordinal suffix mapping, including the third/special window to mTTRADV22. Retain the donor's step-from-idle description as A2L provenance, not as independently confirmed target operating-state semantics.

### Definition changes

The V23 RomRaider XML and matching TunerPro XDF now carry these provisional names:

- 0x0F312: Nissan [P] mTTRADV1.
- 0x0F316: one packed eight-byte root titled Nissan [P] mTTRADV2 + mTTRADV22; bytes 0–3 are curve 2 and bytes 4–7 are curve 22. No overlapping root was introduced.
- 0x0F31E: Nissan [P] mTTRADV3.
- 0x0F322: Nissan [P] mTTRADV4.

All four roots are categorized under Main//Ignition Timing//Correction Inputs (Provisional). XDF category index is 29. All data remain Raw_UBYTE; each logical four-point curve retains the sample index 0..3 (the packed root stores the second curve in positions 4..7). Donor axis and donor degree Z conversions remain unapplied.

**Disposition:** PROMOTE PROVISIONAL DONOR-SUFFIX LABELS BY ORDERED FUNCTION-GROUP CORRESPONDENCE. This is stronger than a family-only association, but not a target-proven physical degree map. Keep [P] on the four logical curve names and preserve the exact idle-trigger caveat for mTTRADV22.

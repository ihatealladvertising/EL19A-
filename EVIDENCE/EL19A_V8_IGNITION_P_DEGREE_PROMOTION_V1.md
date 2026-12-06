# V8 Tier-B consensus promotion — provisional ignition degree display

**Date:** 2026-12-06  
**Target:** EL19A / VERSA f501.bin / FID 8CMCKRN5 / SH7058 / SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Work order:** WO90220 (IN_PROGRESS; existing ChatGPT integrator owner)  
**Disposition:** PROMOTED AS `[P]` / same-architecture SH7058 consensus; **not target proof**

## Objects changed

| EL19A address | Existing target form | V8 Tier-B form |
|---|---|---|
| `0x09B2E` | 16×16 UBYTE candidate ignition-family map | `[P] Ignition Degrees Candidate Family`; provisional `COMP_0245`-compatible display |
| `0x09C2E` | 16×16 UBYTE candidate ignition-family map | same provisional degree display; remains a separate address |
| `0x09DAE` | 16×16 UBYTE candidate ignition-family map | same provisional degree display; remains a separate address despite payload identity with 0x09C2E |

Cell display scaling is `P_Ign_Degrees_RawMinus64_Bit7Preserving`:

- display expression: `x - 64`
- write-back expression: `x + 64`
- units: `deg (P; bit7 retained)`
- storage: UBYTE, big-endian
- full encoded domain: 0..255 ↔ -64..191 (bijective)

The full-byte transform is deliberately used instead of the historical low-seven-bit transform so RomRaider write-back does not clear a stored bit 7. This is a reversible consensus convention, not an interpretation of the high bit. Values whose encoded bit 7 is set are not independently certified as physical degrees; bit-7 meaning remains unresolved.

## Same-architecture donor convergence

1. **V6 SH7058 A2L:** `EVIDENCE/64811000p2_m.a2l`, file SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`. WO65306 records three 16×16 UBYTE ignition-trim maps `mMADVTRMC`, `mMADVTRMH`, and `mMADVTRMR`, all with `COMP_0245`, formula `x * 1 + -64`, units `deg`, range -64..191. Its method summary explicitly defines `COMP_0245 = x - 64 deg`.
2. **X12C/Juke SH7058 A2L:** `EVIDENCE/RFCC_2XHK19BDF1.a2l`, file SHA-256 `0ad173da11676ef6504bfde507f4c172c45ca3adda1d466b6a13dd61ee5a5d9d`. WO65319 identifies this as the 2012 X12C direct-injection SH7058 donor and documents the S1 ignition/advance family (`mMTRACEMH`, `mMTRACEMR`, `mMMBTTRM` and related trims): 16×16 UBYTE, values `COMP_0245` raw−64 deg, with 50 rpm and 0.78125% axis conventions. The V6 file is a separate 2007 TK_X91 SH7058 donor; both files use the same SH7058RFCC CPU/template and RB4-ASAP2 generator.
3. **Target family correspondence:** EL19A 0x09B2E/0x09C2E/0x09DAE are target-verified 16×16 UBYTE placements with shared `sub_22CB8` reader family and target-side axes 0x0E4AC / 0x0E4BC. FND-000030 / REC-000032 add MED-HIGH CF48D full-payload / helper / ABI family correspondence. The donor COMPU_METHOD is therefore adopted as a tagged working display convention, not as a target-verified actuator quantity.

Pinned repository evidence:
- `CONTROL/WO65306.md` — Git blob `e87d4fd0954cba983353ce03f65a70a675cb5f25`
- `CONTROL/WO65319.md` — Git blob `d8cba5e5e167b8a2beabc39a4dbf8c603605f4cf`
- `FINDINGS/records/FND-000030.md` — Git blob `e1a7be147d350134659f8d997aaa5afadf0bd503`
- `FINDINGS/reconciliations/REC-000032.md` — Git blob `36c4c82b517ae8f07e0be23f52a8776210e219d`
- Target-side limit: `CONTROL/WO90063.md` — Git blob `c2bd386772d45ffe2e2979f35045b00ea70ccaa0`; and `FINDINGS/reconciliations/REC-000045.md` — Git blob `e9ebc843ab343738ded1b3496c72a53066bf9b89`.

## Explicit limitations retained

- This is **not** a claim that the stored map result is final spark advance, MBT, knock retard, or a direct actuator command. WO90063 shows the target lookup result remains an intermediate value through the observed blend/staging consumers; the target's eventual physical endpoint is not established by this promotion.
- No per-map subtype is assigned. In particular, 0x09B2E is not called Cold, 0x09C2E is not called High Octane, and 0x09DAE is not called High Detonation. The three are separate ROM placements; 0x09C2E and 0x09DAE currently have identical payload bytes but different callsites.
- No new axis conversion is inferred here; the already target-supported X/Y display scalings and reader-source assignments are preserved unchanged.
- Bit 7 remains an unresolved flag / data component. The full-byte affine mapping preserves it on write-back. The displayed numeric result for bit-7-set cells must not be treated as independently validated physical degrees.
- Donor convergence is recorded with `is_target_proof=false`. It must not be relabelled as target proof without a later actuator-level trace.

## Policy application and supersession

The active Dec 5 Shift / 2026-12-06 Two-Tier instruction requires Tier-B to emit reviewed XML increments and promote convergent same-architecture SH7058 `[P]` cell scalings and units while preserving `is_target_proof=false`; Tier-A RECORD_ONLY/no-XML restrictions do not govern Tier-B. This V8 promotion applies that rule. It supersedes the earlier conservative recommendation in WO90220's first checkpoint and REC-000045's raw-only representation recommendation as the **current working-definition display policy**. Those earlier reports remain historical target-side evidence and are not deleted: their finding that no final actuator/advance endpoint has yet been proven remains true.

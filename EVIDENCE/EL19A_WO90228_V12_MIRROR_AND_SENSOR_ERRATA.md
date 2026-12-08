# WO90228 V12 — corrected 0x0A272 snapshot alias and first consumers; PID/NTC writer audit

**Disposition:** RECORD_ONLY / RECONCILE. V12 corrects the snapshot address for the 0x0A272 result, identifies its first two readers, and rejects three proposed PID-05 writer PCs as address mismatches. It does not prove a hard rev limiter, a terminal fuel-cut actuator, an ECT/IAT vehicle-sensor assignment, or any new physical scaling.

**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058, 1 MiB.  
**Target MD5:** `46991697c502052752a2cabcb84c9e27`.  
**Listing:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.  
**RAM xref:** `EVIDENCE/WO65118_ram_byte_bit_xref.tsv`, Git blob `2665ee62669ddcc141c1f659c0a1d4ac2cdaf423`.

## 1. Erratum: 0x0A272 snapshot destination is FFFF8507, not FFFF84D7

### Producer and copy

- `sub_3723C` calls the 4×4 UBYTE map `0x0A272` via `sub_22BC0` at PC `0x37CEA). The low byte of the result is stored at `FFFF8534+0x33 = FFFF8567` at PC `0x37CF2`.
- `sub_20DCE` configures `copy_longwords_by_size` at PC `0x20EF0) with source `FFFF8534`, destination `FFFF84D4`, and size `0x60` in the delay slot at `0x20EF2`.
- The byte's offset inside the source block is `FFFF8567 - FFFF8534 = 0x33`. The corresponding destination is therefore `FFFF84D4 + 0x33 = FFFF8507`.

**Correction:** the earlier `FFFF8567 → FFFF84D7` mirror statement in WO90228 V2/V7/V10 and the corresponding residual trace is wrong by `0x30`. The copy does not map source offset `+0x33` to destination offset `+0x03). Preserve the old reports as historical records; V12 supersedes their destination address and their “no first reader” conclusion.

### First consumers of the actual snapshot byte

The pinned RAM xref resolves exactly two UBYTE reads at `FFFF8507):

| Read PC | Function | Instruction / immediate operation |
|---|---|---|
| `0x43DD8` | `sub_43DA6` | `mov.b @(r0,r2),r4`, with `r2=FFFF84D4`, `r0=0x33`; zero-tests the widened byte |
| `0x43F3E` | `sub_43E48` | `mov.b @(r0,r2),r5`, with `r2=FFFF84D4`, `r0=0x33`; widens and uses the byte in fixed-point arithmetic |

Both routines are called from the update sequence in `sub_46744` (`sub_43DA6` at `0x467E8`; `sub_43E48` at `0x467F4`).

- In `sub_43DA6`, zero selects the neutral/sentinel branch. For a nonzero byte, it is combined with `U8[FFFF849A]`, `U16[FFFF1054+0x512]), and fixed-point operations. The bounded UWORD result is stored at `FFFF1054+0x2E2 = FFFF1336` at `0x43E1E`.
- In `sub_43E48`, the byte is combined with a UBYTE lookup result and other runtime factors. The routine stores its bounded UWORD result at `FFFF1054+0x1B6 = FFFF120A` at `0x44026`.

The pinned xref has no direct literal readers for `FFFF1336` or `FFFF120A`. Thus V12 closes the **first-reader** gap for the 0x0A272 result but does not establish a final actuator or a limiter role. No hard-rev, VSL, coil-drive or injector-output effect is inferred from these two correction/state consumers.

## 2. Remaining WO90228 consumer boundaries

- **0x10A84:** V10's result remains valid. The two calls stage results in `FFFF1406` and `FFFF1407`; when the second is nonzero, the routine joins both values in `sub_21BE4` quotient arithmetic and stages the quotient at `FFFF1402`. A local arithmetic consumer is established; its physical purpose and terminal actuator remain unresolved.
- **0x0F256:** the query is derived from `U8[FFFF8531] × 4`; the PID-0D VSS representation is 2 km/h per count, so the lookup input advances by 8 km/h per raw index step. The result at `FFFF2AC0` still has no direct reader in the pinned RAM xref. Keep this as a bounded unresolved output, not a proven vehicle-speed limiter.
- **Hard rev / injector cut:** V11 remains controlling. The `0x47C5C` producer is a DTC-gated low-speed/status calculation, with the corrected separate-return sum before masking. Its `0x2B–0x30` thresholds correspond to approximately 1,075–1,200 RPM using the FFFF85A9 coordinate; they do not establish a high-RPM cut threshold. `FFFF1C70` selects the alternate ATUII compare path in `sub_28794`; it is not the early per-channel loop skip. No terminal pulse-suppression effect or hard-rev calibration has been proven.

The 43-root vector-reader cohort remains open. WO90228 must not be closed on the basis of the newly found 0x0A272 first readers.

## 3. P2 fueling boundary carried forward

- The ADC0-derived producer chain into `U16[FFFF1D04]` remains as documented in V11: `FFFFF800 → FFFF17BA → FFFF858A → snapshot FFFF852A → callback loc_50088 → FFFF1D6E → 0x6A-byte structure copy → FFFF1D04`. This is a compensation term in the ATUII timer-compare path; ADC0's board signal and physical units are unresolved.
- The four-channel buffer passed to `sub_28794` begins at `FFFF1276), built by `sub_4A784). The `FFFF119C..FFFF11A2` source is a signed, saturated per-channel delta written by `sub_5425C`, not a confirmed base-pulsewidth vector.
- PID-10 reporting data `FFFF84A8` and scalar `0x08438` have not been joined to the timer builder. The scalar is a multiplier in the PID-10 reporting calculation, not proven injector K or injector flow.
- PID-44 values `FFFF33DE` and `FFFF1C9A` remain numerator/denominator inputs to the reporting calculation. Neither is proven target AFR, measured lambda, injector flow or K.

Do not promote base PW, dead-time units, K, injector-flow or target-AFR semantics from these staging paths alone.

## 4. P3 temperature-channel / PID writer correction

The closed AN27/AN31 work remains authoritative for the channel identity and its semantic limit:

- AN27 (`0x1B)) and AN31 (`0x1F)) are distinct ADC2 NTC acquisition paths. Both use target curve `0x0F406), but WO65182 does not determine which vehicle sensor is wired as coolant temperature and which as intake-air temperature.
- AN27's curve output is `FFFF84C1), processed through the normalization path to the `FFFF84BF/FFFF84B8` family. AN31's curve output is `FFFF84BC), with separate normalization/status logic.
- Therefore `FFFF84B8` may be identified as an AN27-derived NTC query field, but not assigned ECT or IAT in physical terms. A true °C axis or ECT/IAT category is not yet justified by channel identity alone.

The proposed PID-05 writer PCs do not write `FFFF349E):

| Proposed PC | Actual address context | Result |
|---|---|---|
| `0x57096`, `sub_56AAA` | Function's GBR state changes from `FFFF8A38` to `FFFF8B64` before this store; displacement `+0x94` is in the latter block | Not `FFFF349E` |
| `0x595A2`, `sub_5919A` | GBR is `FFFF8D5C`; displacement `+0x94` writes `FFFF8DF0` | Not `FFFF349E` |
| `0x46990`, `sub_46744` | GBR has been switched to `FFFF1D98`; the instruction's symbolic destination is `FFFF1DE2` | Not `FFFF349E` |

The pinned xref contains 13 reads and no direct literal writer for `FFFF349E`. The PID-05 ECT source therefore remains unresolved. `FFFF3442` has a read but no direct target-side producer established here. The xref's reported `0x630CA` write row for `FFFF99A4` also remains unresolved: its listed GBR base `FFFF8E54` plus displacement `0x2D4` does not equal `FFFF99A4`; do not promote it as a PID-0F IAT writer until its path-specific GBR is reconciled.

**Disposition:** keep AN27 and AN31 as separate NTC channel identities; do not assign coolant/IAT physical names or engineering-unit Celsius axes yet. No V14 XML edits are made in this checkpoint.

## 5. Change and continuation boundary

- This V12 report is additive and supersedes the incorrect `FFFF84D7` destination claim and the no-first-reader conclusion for the 0x0A272 map result.
- WO90228 remains **IN_PROGRESS**. The 0x0F256 output, downstream readers of `FFFF1336/FFFF120A`, the complete 43-root cohort, hard-rev threshold, and terminal fuel-cut/VSL endpoints remain open.
- `CALIBRATIONS/EL19A_SH7058_tunable_v13.xml`, WO70130, other work orders, ROM, listing, A2Ls, tools, Findings and the protected active-work snapshot are unchanged.
- Next P1 action: resolve the first consumer(s) of `FFFF2AC0` and the downstream consumers/conditions of `FFFF1336` and `FFFF120A`; do not loop back to the disproven `FFFF84D7` address.

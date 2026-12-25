# EL19A V23 donor-category reconciliation

**Date:** 2026-12-25  
**Status:** Staged for review on `review/m4r-donor-category-reconciliation-20261225`; not merged to `main`.  
**XML:** `CALIBRATIONS/EL19A_8CMCKRN5_curated_v23.xml`

## Policy decision

The M4R quarantine lift permits source-local EMS3110 A2L evidence to be used to generate and rank hypotheses. It does not make an M4R symbol, unit, axis, function association, conversion, or calibration role target proof.

The V23 category `M4R Donor Hypotheses (Non-Target-Proof)` is therefore still valid as a provenance/evidence category. It must not be interpreted as an active quarantine, but also must not be read as semantic approval. Every retained M4R record now explicitly includes:

- `processor_profile=EMS3110`
- `evidence_class=cross_arch_donor`
- `architecture_transfer_allowed=false`
- `is_target_proof=false`
- `semantic_equivalence_asserted=false`

M4R-712 and M4R-746 are related M4R-lineage sources, not independent votes. No EMS3110 RAM address, code path, scheduler, or actuator implementation is transferred to the SH7058 target.

## Reconciliation result

The previous folder contained 16 records. Fourteen remain in the M4R category. Two were source-provenance leaks and have been moved to their actual donor-source categories:

- `0x0F12E`: `mTTAMBHK` is a V6/CF48D A2L donor label, not an M4R label.
- `0x10EAA`: `mTFDMAX_S` is a Juke 1TV1B DAMOS donor label, not an M4R label.

The V6 `mTHPAMB` label previously attached to `0x0E934` was also removed from the table title. That target retains M4R alternatives in the M4R category; the V6 pressure correction is recorded only as a separate donor reference in its description.

## Per-address disposition

| EL19A address | Current disposition | Reconciliation basis |
|---|---|---|
| `0x0E634` | Retain M4R hypothesis: `Ctp_ajs_etc_coup_clos?` | Eight-point shape lead only. M4R donor is UWORD and uses a gear-ratio axis; EL19A is UBYTE on a target Engine Load axis. No donor axis or function transfer. |
| `0x0E6F8` | Retain M4R hypothesis: `Ctp_owe_toil?` | M4R donor is an oil-temperature conversion curve. Target query is `U16[FFFF8494] >> 7` on a raw 0..224 grid. This is not proof of oil-temperature input or conversion. The valid target root is `0x0E6F8`; `0x0E6F6` remains a false-root exclusion. |
| `0x0E898` | Retain M4R hypothesis: `ip_pwm_cor?` | M4R donor is UWORD percent output on a battery-voltage axis. EL19A is UBYTE on the AN27 coolant-temperature domain. Shape correlation does not overcome the width/axis/query mismatch. |
| `0x0E934` | Retain M4R alternatives; remove V6 title attribution | M4R air-load integral-correction and preventive-knock correction shapes are competing leads. The proposed exact LPG symbol is absent; the near-name is 20-point while the target is 16-point. V6 `mTHPAMB` is a separate donor with a different declared voltage axis. No pressure, air-load, or knock semantics are assigned to the target. |
| `0x0EC08` | Retain M4R hypothesis: `Ctp_owe_toil?` | Strong M4R value-shape lead, but donor is UWORD with oil-temperature axis; target is UBYTE and its query `FFFF98E8` has unresolved physical meaning. |
| `0x0EC30` | Retain M4R hypothesis: `Ctp_sta_off_ofs?` | Candidate remains an unranked shape/search hypothesis. Target reader is known, but target query domain and meaningful result consumer are unresolved. |
| `0x0F072` | Retain M4R near-name hypothesis | The exact proposed `Ctp_eal_l_ti_i_cor_lpg` symbol is absent. The M4R-712 near-name `Ctp_eal_l_ti_i_cor_lean_lpg` is a 20-point engine-air-load correction curve; target geometry is 16 points. Exact identity is withdrawn. |
| `0x0F12E` | Move to V6/CF48D donor category | `mTTAMBHK` is a V6/CF48D A2L symbol, not an M4R symbol. The target query `FFFF851E` has no established physical identity; the V6 intake-air-temperature semantics are not transferred. |
| `0x0F21E` | Retain weak M4R hypothesis: `Ctp_raw_p_d_fac?` | The donor symbol exists in the M4R source, but the stronger address relationships are elsewhere and this target has no unique P/D-control mapping. Preserve raw. |
| `0x0F48E` | Retain M4R shape hypothesis: `Ctp_sta_off_ofs?` | M4R donor is a UWORD RPM-offset curve indexed by coolant temperature. Target is UBYTE with an AN27 ECT-derived query/axis. Do not import RPM units or start-state semantics. |
| `0x105FC` | Retain M4R alternatives; remove `Ctp_eal_l_ti_i_cor?` title prefix | The earlier exact address mapping is not supported by the M4R master symbol index and was already downgraded in the crosswalk. Several distinct M4R characteristic families compete; none is uniquely assigned. Keep the raw axis vector. |
| `0x10B34` | Retain unresolved M4R candidate set | The former `Ctp_sta_off_ofs` label was too specific. The M4R index yields several competing candidates. The payload is identical to `0x10B44`, but the target has a distinct reader call. |
| `0x10B44` | Retain unresolved M4R candidate set | Same payload as `0x10B34`, separate target reader call, and no unique M4R function mapping. The previous `Ctp_sta_off_ofs` label is withdrawn. |
| `0x10EAA` | Move to Juke 1TV1B donor category | `mTFDMAX_S` is a Juke 1TV1B DAMOS lead, not M4R. The older M4R `ip_tco_mes` alternative is not a declared typed target match and is not adopted. Target query `U16[FFFF854A]` remains physically unresolved. |
| `0x110DA` | Retain competing M4R alternatives | `Ctp_sta_off_ofs` is value-shape-only and its own axis is not aligned; `Ctp_raw_p_d_fac` and `Ctp_is_d_err_fac` are competing source-local control hypotheses. Target query `U8[FFFF84BE]` and axis `0x0FC40` do not establish any donor physical domain. |
| `0x1501C` | Retain M4R hypothesis: `Ctd_inj_efy_dz?` (T4 value-shape only) | M4R-712 and M4R-746 share a strong value-shape match, but their declared own axis is cylinder count `Ntb_cyl` 0..7. EL19A uses a fixed raw UWORD grid 0..57344 and a different query field. No injector-efficiency function is established. |

## What changed and what did not

Changed in the V23 XML:

- Table titles were qualified where an old single-symbol label overstated the evidence.
- `0x0F12E` and `0x10EAA` were moved out of the M4R category to V6 and Juke 1TV1B donor-only categories.
- Every retained M4R description now carries the five required policy fields, including `processor_profile=EMS3110`.
- The V6 and Juke entries explicitly identify their actual donor provenance and remain non-target-proof.

Not changed:

- No ROM bytes, calibration cells, raw vectors, axes, axis addresses, lookup calls, scaling expressions, or units were changed.
- No donor semantics were promoted to target semantics.
- No entry was declared safe to tune or production-ready.
- No new work order was created.

## Evidence references

- `CONTROL/DEFINITION_PROGRESS_POLICY.md` — M4R semantic-reference boundary.
- `CONTROL/WO90327.md` — donor-only evidence and production/tunable-promotion guardrails.
- `EVIDENCE/EL19A_V23_M4R_XDF_CELL_CROSSWALK_V1.md` and `.tsv` — target axes, candidate pool, symbol-source provenance, and prior title dispositions.
- `EVIDENCE/EL19A_BLUE_SKY_WO90330_0E934_SEMANTIC_ADJUDICATION_V1.md` — V6 `mTHPAMB` provenance and M4R alternatives for `0x0E934`.
- `EVIDENCE/EL19A_0E6F6_FALSE_ROOT_AND_E6F8_READER_TRACE_V1.md` — valid `0x0E6F8` root/query trace.
- `EVIDENCE/JUKE_1TV1B_DAMOS_CROSS_INDEX_V1.md` — Juke `mTFDMAX_S` provenance.
- `EVIDENCE/ARCHIVE/2026-12-13/EL19A_WO90229_FUNCTIONAL_CROSSWALK_V1.md` — V6 `mTTAMBHK` and other donor-only boundaries.
- `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/M4R_EL19A_RELATIONAL_RANK_V1.md` and `CALIBRATIONS/EL19A_M4R_master_symbol_tree_index.tsv` — M4R candidate ranking and source-local index checks.

The category is now a record of **where the hypothesis came from**, not a quarantine flag and not a declaration of target equivalence.

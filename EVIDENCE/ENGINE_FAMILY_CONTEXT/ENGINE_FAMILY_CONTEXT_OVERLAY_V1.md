# Engine-family context overlay v1

**Date:** 2026-12-15  
**Purpose:** Compact context layer for interpreting the existing five-A2L donor corpus alongside Nissan/Infiniti application branches.  
**Target:** EL19A VERSA f501.bin, FID 8CMCKRN5.  
**Evidence class:** application/family context and donor provenance only; no target semantic proof.

## Executive result

The repository now records four bounded relationship groups and retains the existing Nissan/Infiniti application branches:

1. **MR18DE / MR20DE ↔ Renault M4R family.** Nissan Alliance material identifies MR20DE as a common Renault/Nissan 2.0-liter engine and later identifies M4R as a Renault 1.8–2.0-liter common-unit designation in Renault applications. The two M4R A2Ls already in the repository remain the primary functional-reference pair for MR18DE/MR20DE-family work. Treat M4R-746 and M4R-712 as correlated variants, not independent confirmations.
2. **Nissan VQ35 ↔ Renault V4Y.** Nissan Alliance material explicitly says the Nissan VQ35 3.5-liter V6 was supplied to Renault Vel Satis and Espace. Renault's official Vel Satis manual identifies the 3.5 V6 engine type as V4Y at 3,498 cc. The repository's Renault V6 A2Ls provide two separate software/processor identities; do not collapse them.
3. **Nissan VQ35DE applications: 350Z / Infiniti G35.** Existing public parts-catalogue context records separate ECM branches (CF48D family for 350Z; CM30C/CM32C/CM40C for G35). Shared engine code does not establish ECM interchangeability.
4. **Nissan VK56DE applications: Armada / Infiniti QX56.** Existing public catalogue context records separate ZC020/ZC060 Armada and ZC070/ZC065 QX56 branches. ZC070 remains QX56-supported, not Armada-confirmed.

## Evidence register

| Relationship | Source-backed statement | Repository application | Boundary |
|---|---|---|---|
| MR18DE / MR20DE / M4R | Nissan Alliance 2005/2006 material describes MR20DE as a common 2.0-liter engine used in Nissan applications and Renault Clio III; Nissan Alliance 2008 material lists M4R in Renault Clio, Laguna and RSM SM5 applications. | M4R-746 and M4R-712 A2Ls remain the leading functional references for MR20-family interpretation. | Alliance tables establish shared-engine context, not ECU/software identity or universal one-to-one calibration equivalence. |
| VQ35 / V4Y | Nissan Alliance 2005 material identifies Nissan VQ35 supplied to Renault Vel Satis and Espace. Renault's official Vel Satis manual identifies the 3.5 V6 as V4Y, 3,498 cc. | V6 A2L 64811000p2_m.a2l: 7V4YHZEB2, SH7058RFCC. V4Y713 A2L 64601000_m3.a2l: 7V4Y9VE9, SH7058FCC. | Engine-family bridge only. The two A2Ls are distinct software and processor partitions; no S19/HEX pairing with V4Y713 is established. |
| VQ35DE / 350Z / G35 | Existing public catalogue overlay lists 350Z CF48D branch and separate G35 CM30C/CM32C/CM40C branches. | Use the branch-specific catalogue rows as vehicle/ECM lookup context. | No firmware equivalence or cross-model ECM interchangeability. |
| VK56DE / Armada / QX56 | Existing public catalogue overlay lists Armada ZC020/ZC060 and QX56 ZC070/ZC065 branches. | Use exact vehicle, drivetrain and part-number branch. | ZC070 is QX56-supported, not Armada-confirmed; no firmware equivalence. |

## Pinned A2L identities relevant to the VQ35/V4Y bridge

| Source key | A2L path | Declared version | Processor identity | Disposition |
|---|---|---|---|---|
| V6-RFCC | `EVIDENCE/64811000p2_m.a2l` | `7V4YHZEB2` | SH7058RFCC NO EXTERNAL ROM | Existing Nissan V6 donor source; associated S19 version evidence belongs here. |
| V4Y713-FCC | `upload/4y713/64601000_m3.a2l` | `7V4Y9VE9` | SH7058FCC NO EXTERNAL ROM | Separate sibling source; calibration pairing UNPAIRED. |

The uploaded S19 family carries version `7V4YHZEB2`, not `7V4Y9VE9`. It therefore remains associated with V6-RFCC, not V4Y713-FCC. The RFCC/FCC hardware distinction is retained even though the A2Ls share substantial symbol vocabulary.

## Existing machine-readable records

- `EVIDENCE/ENGINE_FAMILY_CONTEXT/engine_family_context_v1.tsv` — compact cross-family relationship register.
- `EVIDENCE/REPROGRAMMING_CORPUS_DISCOVERY/repro_nissan_infiniti_family_context.tsv` — existing eight-row Nissan/Infiniti catalogue branch register for VQ35DE and VK56DE.
- `EVIDENCE/V4Y713_DONOR_INGEST/five_a2l_donor_manifest_v1.json` — five logical A2L source identities and hardware partitions.
- `EVIDENCE/V4Y713_JUKE_M4R_FIVE_A2L_DONOR_RECONCILIATION_V1.md` — source-local donor reconciliation and V4Y713 ingestion results.

## Source references

1. Nissan Global, Alliance Handbook 2005, powertrain cooperation and common engines, pp. 24–25: https://www.nissan-global.com/EN/DOCUMENT/PDF/ALLIANCE/HANDBOOK/2005/arriance_hb2005_03.pdf
2. Nissan Global, Alliance Handbook 2008, common units table, p. 29: https://www.nissan-global.com/EN/DOCUMENT/PDF/ALLIANCE/HANDBOOK/2008/AllianceFigureAndFacts2008.pdf
3. Nissan Global, Alliance Handbook 2005, VQ35 supplied to Renault Vel Satis/Espace, p. 23: https://www.nissan-global.com/EN/DOCUMENT/PDF/ALLIANCE/HANDBOOK/2005/arriance_hb2005_03.pdf
4. Renault official Vel Satis owner's manual, engine specifications, p. 211: https://www.user-manual.renault.com/sites/renault/files/Vel_Satis_-_739-6_ENG.pdf

## Interpretation rules

- Treat the four relationship groups as **application/functional context**, not ECU equivalence.
- M4R-746 and M4R-712 remain one correlated donor family; do not count their agreement as two independent votes.
- Preserve the two V6 A2L identities and their SH7058RFCC versus SH7058FCC partition.
- Preserve exact ECM part-number branches for 350Z/G35 and Armada/QX56.
- Donor-derived names, units, conversions, axes and strategies remain `is_target_proof=false`. EL19A reader/writer, bounds, and physical-domain evidence remain mandatory before any target semantic promotion.
- No EL19A XML, ROM, LST, A2L source, or calibration image was modified by this overlay.

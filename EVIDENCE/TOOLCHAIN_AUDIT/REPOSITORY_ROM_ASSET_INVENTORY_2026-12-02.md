# Repository ROM and support-asset inventory — 2026-12-02

Audited commit: fb6efaa478d514e8c73a1d09bcee75036681c89e
Full Git tree entries: 3188 (not truncated).
ROM/support-format file entries: 293.
Aggregate stored bytes: 312211654.

| Extension | Files |
|---|---:|
| .a2l | 11 |
| .bin | 38 |
| .dat | 31 |
| .hex | 8 |
| .lst | 2 |
| .ols | 8 |
| .osirisrom | 4 |
| .s19 | 15 |
| .xml | 27 |
| .zip | 149 |

## Duplicate repository objects

Found 21 groups of identical Git blob objects, spanning 49 paths (28 redundant duplicate path copies). These are exact identical Git objects; do not confuse this with decoded ROM identity across ZIP/DAT/container formats.

Examples:
- CALIBRATIONS/EL19A_1.0.xml ↔ CALIBRATIONS/EL19A_1.1.xml
- CALIBRATIONS/f501_ETC.xml ↔ side/f501_ETC.xml
- EVIDENCE/64810223F121200000.hex ↔ EVIDENCE/side project/64810223F121200000.hex
- EVIDENCE/64811000p2_m.a2l ↔ EVIDENCE/side project/64811000p2_m.a2l
- EVIDENCE/CF48D.xml ↔ public/assets/aistudio/CF48D_7797437d.xml
- EVIDENCE/EM43A Back To Stock.OsirisROM ↔ EVIDENCE/osiris/EM43A Back To Stock.OsirisROM
- EVIDENCE/EM43A.OsirisROM ↔ EVIDENCE/osiris/EM43A.OsirisROM
- EVIDENCE/EM43A.bin ↔ EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin
- EVIDENCE/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols ↔ EVIDENCE/renault new/Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols ↔ Nissan GT-R R35 3.81  V6 BiTurbo DOHC Hitachi  1JF51A SH705822N 7KMOQSUW Original.ols
- EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM06.s19 ↔ EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM06.s19 ↔ EVIDENCE/side project/9APCTDEM06.s19
- EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM07.s19 ↔ EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM07.s19 ↔ EVIDENCE/side project/9APCTDEM07.s19
- EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM08.s19 ↔ EVIDENCE/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/Nissan Juke 1.6-dig-T S19 (9APCTDEM06)/9APCTDEM08.s19 ↔ EVIDENCE/side project/9APCTDEM08.s19

## Interpretation limits

- BIN/DAT/S19/HEX/PDX/OsirisROM and ZIP entries are file-format candidates, not automatically decoded SH705x ROMs.
- 149 ZIP entries are containers; their members have not been enumerated or decoded by this inventory.
- DAT decoding status and decoded payload SHA-256 still require existing manifests or a specific decode work package.
- A2L/OLS/LST/XML files are reference material and are listed separately from candidate firmware payloads.
- Git blob SHA is an exact repository content object identifier, not the project's decoded-ROM SHA-256. Use the existing decode/index manifests for cross-source identity.
- The inventory is repository-side only. Local E: staging, external data shares and untracked files require the Worker 1 local inventory.
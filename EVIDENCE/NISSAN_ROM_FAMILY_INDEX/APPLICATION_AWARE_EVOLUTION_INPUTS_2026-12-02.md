# Application-aware G35/VQ35DE evolution input audit — 2026-12-02

**Work order:** WO90012 — CLOSED  
**Purpose:** select a bounded application/year-clean subset for the first matcher run, while retaining all excluded cohort images and their conflicts.  
**Disposition:** RECORD_ONLY; no calibration semantics, equivalence or evolution event asserted.

## Result

The nine primary G35/VQ35DE images from WO70124 resolve by exact image ID and decoded SHA-256 in the current MasterROM application-context artifact. Four images have both unique application membership and a conflict-free normalized year; five have ambiguous application membership and conflicting raw year metadata.

The first matcher input is limited to four images / 872 table observations / six possible image pairs:

| MY | ROM image | MasterROM application | ROM code | Transmission | Observations |
|---|---|---|---|---|---:|
| 2003 | `ROMIMG:6c1fd6d397e2fc5e` | AM607 | AM605 (variant) | AT | 221 |
| 2003 | `ROMIMG:7d73a8d939ee5c7d` | AM905 | AM905 (master) | AT | 186 |
| 2004 | `ROMIMG:d52a9d7d0c5e1451` | AM91A | AM91A (master) | AT | 190 |
| 2006 | `ROMIMG:5de214416c9fabd9` | CM37A | CM37A (master) | MT | 275 |

One pair is same year (2003 AT/AT), two are cross-year AT/AT (2003↔2004), and three compare the 2006 MT image against AT images. Those three are transmission-confounded. The two 2003 records belong to different MasterROM IDs, so this subset does not establish repeated calibrations within one application group.

## Excluded unresolved cohort images

| ROM image | Conflicting raw year strings | Candidate MasterROM IDs | Reason |
|---|---|---|---|
| `ROMIMG:26865ee224e10202` | 04 / 2004 | AC40A / CE811 | Ambiguous application and year |
| `ROMIMG:3960782cfeedffae` | 05 / 2005 | AC80A / CF000 | Ambiguous application and year |
| `ROMIMG:5192f1440b64891b` | 05 / 2005 | AC71A / CF000 | Ambiguous application and year |
| `ROMIMG:6fb9352aedd317be` | 04 / 2004 | AC406 / CE811 | Ambiguous application and year |
| `ROMIMG:da8d1f39e2b1c929` | 04 / 2004 | AC406 / AC40A | Ambiguous application and year |

These images remain in the source cohort and JSON input manifest with explicit exclusion reasons. No two-digit year expansion or winning MasterROM ID is invented.

## Independent source documents

The five G35 XML/A2L docs listed by WO70124 (CE806, CE810, CE811, CF000, CF42C) each have a distinct full source SHA-256 and are independently classified by WO70123 as `independent` with `inherited_from=A2L`. The five documents are not five independent confirmations of every target table.

## Source and build pins

- Full-geometry export: 155,276 rows / 541 image layouts; SHA-256 `3ae7d3c7414b17ac43953ca7d44e0edfea32bfc8b9bc2c8f60274518c14c6623`.
- WO70124 cohort JSON blob: `8a9a15a1fa183f9fd818c6cd6a774f34ad5c1a94`.
- WO70123 independence TSV blob: `f09b2f9689811d7ec644f33a4c4faff25dfac27a`.
- MasterROM context artifact: run `46896975703`, artifact `15611009798`, archive SHA-256 `d01599b5ef5b96f3293d9f733871d386f3b64bd3ac630b081c11869af734c988`; context JSON SHA-256 `26e0d7b1fa3c634b1f37172778f9c806b316560c741e91e4d5d2234965afa150`.
- Exact external catalogue image-part-number links among the nine G35 image IDs: zero.

The machine-readable companion `APPLICATION_AWARE_EVOLUTION_INPUTS_2026-12-02.json` exposes the four image IDs at top level for the existing matcher CLI. It also retains the five excluded images, source pins, independent source documents, comparison-type counts and limitations.

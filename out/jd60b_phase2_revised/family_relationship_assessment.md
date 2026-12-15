# Family relationship assessment — JD60B and the 19 sibling DAT files

Read-only. Data: `cross_file_correlations.tsv`, `bb45d_overlap_runs.tsv`, `string_cross_file_comparison.tsv`, `raw/crossfile.json`, `raw/bb45d_overlap.json`. Scripts: `p2_crossfile.py`, `p2_bb45d_overlap.py`, `p2_strings.py`.

Archive: `dat - Copy.zip`, SHA-256 `11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0`. All 19 files readable.

## Categories kept separate

| Category | Meaning here |
|---|---|
| Container format | length rule, checksum rule, record kinds |
| Software family | shared code or shared runtime text |
| Processor architecture | instruction set of the payload bytes |
| Application code | same application program |
| Calibration data | same calibration tables |
| Exact firmware revision | same bytes for the same build |

## 1. Container format — SHARED in part (CONFIRMED)

| Property | JD60B | 18 of 19 DATs | `23710BB45D.dat` |
|---|---|---|---|
| Record 0 length | 37 | 37 | 37 |
| Record 0 field | `15 00 4a 44` (`JD`) | `15 00 30 30` (`00`) | `15 00 42 42` (`BB`) |
| Records valid under length + sum rule | 21,303 | 3 (67 bytes) | 1 (37 bytes) |
| First failing record | none | record 3 | record 1 |
| Bytes matched against JD60B first 67 bytes | — | field and structure only | 11 of 67 identical |

Common: the 37-byte identifier record with a 4-byte field `15 00 xx xx` where `xx xx` are the first two ASCII characters of the identifier. Then the 18 files continue with two 15-byte records that hold ASCII names (for example `11FK7C00000`, `11FK4A00000`), and the body that follows does not obey the 60-byte framing. JD60B has no such 15-byte records: after record 0 come 60-byte records with field `15 f1 34 82`.

Difference: the 18 identical-size 1,118,483-byte files (plus one 540,947) have a different body framing from JD60B. The rule `(len & 0x3F) + 4` holds only for their first 3 records. It is not shown to hold for the rest of the file.

Verdict: **same container family for the identifier block (SUPPORTED); no evidence that the 60-byte body framing occurs in any DAT (REJECTED as stated in Phase 1, unchanged).**

## 2. Strings — one DAT carries the same runtime name (CONFIRMED bytes)

| String | JD60B | `23710BB45D.dat` | Other 18 DATs |
|---|---|---|---|
| `ERCOSEK` | 1 hit (`0x5EADA`) | 1 hit (`0x130E0`) | 0 hits |
| `V4Y`, `0.1.16`, `MPC555` | 1 hit each | 0 | 0 |
| `JD60B`, `4BEJD500` | present | 0 | 0 |

`23710BB45D.dat` has `ERCOSEK` but not the version banner. One shared word is weak evidence on its own. It gains weight with section 3.

## 3. Shared payload bytes — `23710BB45D.dat` only (CONFIRMED bytes)

Method (`p2_bb45d_overlap.py`): index every 16-byte window of the JD60B r1 payload stream that has 5 or more distinct byte values (971,949 windows); scan the DAT at every byte position; verify each candidate by exact 16-byte compare; merge consecutive hits into runs.

| Measure | Value |
|---|---|
| Fill-window (zero/FF) positions in the DAT | 55,350 (excluded as uninformative) |
| Informative 16-byte hits | 14,121 |
| Informative runs | 4,857 |
| Run length 16-23 bytes | 4,667 |
| Run length 24-31 bytes | 166 |
| Run length 32-47 bytes | 19 |
| Run length 48 or more | 5 (maximum 48) |
| Total unique JD60B payload bytes in runs >= 32 | 910 |
| JD60B records with >= 32 matched bytes | 23 (6 with the full 48) |
| Total unique JD60B payload bytes in all runs | 16,845 (1.46 % of 1,149,606) |

Example matched run (`0x16213` in the DAT, length 16):

```
38210008 4e800020 9421ffb8 7c0802a6     addi r1,r1,8 ; blr ; stwu r1,-72(r1) ; mflr r0
```

These are verbatim PowerPC code blocks shared by the two files, up to the full 48-byte record body. The other 18 DAT files share 0 of 69,905 sampled 16-byte windows each (`cross_file_correlations.tsv`).

**The maximum shared run is 48 bytes, exactly the r6 body length. This supports the claim that the DAT body holds the same kind of 48-byte record bodies, at least in part.**

## 4. Processor architecture — shared with BB45D (SUPPORTED)

The shared blocks decode as PowerPC (`addi r1,r1`, `blr`, `stwu r1`, `mflr r0`). So `23710BB45D.dat` also contains PowerPC code bytes. For the other 18 DATs, only the identifier block was mapped, so the architecture of their bodies is not measured here.

## 5. Application code and calibration data — NOT ESTABLISHED

- The shared code is 910 bytes (23 records) before the ERCOSEK string adds weight: 0.09 % of the JD60B payload. That is a shared fragment, not proof of the same application.
- No calibration table was compared; the data third of JD60B was not mapped into any DAT.
- `23710BB45D.dat` differs in container layout from the others (record 1 length 4, record 2 length 56, first checksum fail at byte 37), so it is not a sibling of the 18-file group by layout.

## 6. Exact firmware revision — NO

No DAT matched a JD60B record as a whole. No DAT contains `JD60B` or `4BEJD500`. No revision equality is shown.

## Summary table

| File group | Container | Family | Architecture | Code | Calibration | Revision |
|---|---|---|---|---|---|---|
| 18 DATs (same 67-byte header, body unframed) | identifier block only | not shown | not measured | 0 shared | not shown | no |
| `23710BB45D.dat` | identifier block, different record 1-2 | SUPPORTED (ERCOSEK + 910 shared code bytes) | SUPPORTED (PowerPC) | shared fragment | not shown | no |

No semantic label is imported from any other Nissan or Siemens file. `JD60B` and `JD59C` in records 21236/21273 are bytes only.

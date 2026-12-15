# String provenance — JD60B (`23701JD60B.bin`)

Read-only. Full machine data: `string_occurrences.tsv`, `string_cross_file_comparison.tsv`, `raw/strings.json`. Script: `p2_strings.py`.

Searched encodings: ASCII, UTF-16 little-endian, UTF-16 big-endian. All hits below are ASCII. No UTF-16 hit exists for any of the 13 strings.

## Result for every requested string

| String | In ROM | Hits | Exact offsets | Record(s) | Class |
|---|---|---|---|---|---|
| `ERCOSEK` | yes | 1 | `0x5EADA` | 6463 | body_60 payload, rel +40 |
| `V4Y` | yes | 1 | `0x5EAE4` | 6463 | body_60 payload, rel +50 |
| `0.1.16` | yes | 1 | `0x5EAF1` | 6464 | body_60 payload, rel +3 |
| `MPC555` | yes | 1 | `0x5EAF8` | 6464 | body_60 payload, rel +10 |
| `JD60B` | yes | 3 | `0x3`, `0x137056`, `0x1378F5` | 0, 21236, 21273 | identifier + payloads |
| `4BEJD500` | yes | 2 | `0x9`, `0x13703B` | 0, 21236 | identifier + payload |
| `23701JD60B` | yes | 1 | `0x1378F0` | 21273 | body_60 payload, rel +21 |
| `JD59C` | yes | 1 | `0x137048` | 21236 | body_60 payload, rel +25 |
| `26013` | yes | 2 | `0x1B`, `0x137043` | 0, 21236 | identifier + payload |
| `3M0450103M04` | yes | 1 | `0x5FF88` | 6552 | body_60 payload, rel +40 |
| `10122581AA` | yes | 1 | `0x5FFA4` | 6553 | body_60 payload, rel +8 |
| `0CA3M04503M04500` | yes | 1 | `0x10124F` | 17556 | body_60 payload, rel +3 |
| `10160891AA` | yes | 1 | `0x101260` | 17556 | body_60 payload, rel +20 |

All 13 strings are present in the canonical ROM. Every hit is in a record payload or in the record 0 identifier block. No hit crosses a record boundary. No hit lies in a 4-byte record field region except `JD60B` at offset `0x3`, which overlaps bytes 3-4 of the record 0 field (`15 00 4a 44` — `4a 44` = `JD`).

## The ETAS block (CONFIRMED bytes, SUPPORTED interpretation)

Records 6463 and 6464 together carry this ASCII text:

```
 ERCOSEK   V4Y ... 0.1.16 MPC555 (c)ETAS Nov 21 2001
```

- Record 6463 payload bytes 39-53: `20 45 52 43 4f 53 45 4b 20 20 20 56 34 59` (` ERCOSEK   V4Y`).
- Record 6464 payload bytes 3-41: `30 2e 31 2e 31 36 20 4d 50 43 35 35 35 20 28 63 29 45 54 41 53 20 4e 6f 76 20 32 31 20 32 30 30 31` (`0.1.16 MPC555 (c)ETAS Nov 21 2001`).
- The first `0` of `0.1.16` is byte 3 of the payload. That byte is `0x30` in every 60-byte record (Phase 1). Here `0x30` is also ASCII `0`. The string continues at payload byte 4. This is consistent with the constant `0x30` being the low byte of the 4-byte ascending word, not a text byte.
- The two records keep the normal structure: length 60, field `15 f1 34 82`, ascending word `0x4CBBC430` and `0x4CBBF430` (step `0x3000`), valid sum checksum.

Interpretation (SUPPORTED, not CONFIRMED): this is the version banner that an ETAS ERCOSEK V4Y OSEK runtime places in its image, listing `MPC555` as the build target, dated 21 Nov 2001. The bytes are a fact. The claim that the file is a compiled ERCOSEK image for an MPC555 is an inference from a text banner. It is strong evidence about the build origin, not a proof of the processor in this file.

## Identifier and label bytes

- Record 0 (`0x0`, length 37, field `15 00 4a 44`): `JD60B`, `4BEJD500`, `26013`.
- Record 21236 (`0x13703B` area): `4BEJD500 26013 JD59C JD60B`.
- Record 21273 (`0x1378F0` area): `23701JD60B`.
- Record 6552/6553: `3M0450103M04`, `10122581AA` (near ASCII `XXXX1113M0004500`).
- Record 17556: `0CA3M04503M04500`, `10160891AA` (near ASCII `1113M0004500`).

These are observed tokens. No role is assigned. `23701JD60B` contains `JD60B`; `4BEJD500` contains `JD50`-like text; none of this is promoted to a FID, a part number, or a firmware identity.

## Cross-file result

Only one of the 19 sibling DAT files contains any of the 13 strings:

| File | String | Hits | Offset |
|---|---|---|---|
| `23710BB45D.dat` | `ERCOSEK` | 1 | `0x130E0` (78,048) |

The other 18 DAT files contain none of the 13 strings (ASCII or UTF-16). The other DAT files carry their own part-style tokens in their first 67 bytes (for example `11FK7C00000`, `11FK4A00000`). Their first record is not the JD60B record 0.

## Classification

| Statement | Label |
|---|---|
| All 13 strings occur as exact ASCII bytes at the recorded offsets | CONFIRMED |
| `ERCOSEK`/`V4Y`/`0.1.16`/`MPC555` form one contiguous version banner across records 6463-6464 | CONFIRMED |
| The banner is an ETAS ERCOSEK V4Y runtime banner targeting MPC555 | SUPPORTED |
| No UTF-16 copy exists in the ROM | CONFIRMED |
| `4BEJD500` or `JD60B` is a FID, application ID or processor ID | REJECTED (no evidence; tokens only) |
| The banner came from an external product listing rather than the binary | REJECTED — the bytes are in the binary |

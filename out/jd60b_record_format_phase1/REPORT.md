# JD60B record format, Phase 1 — structural characterisation

Read-only investigation. The input file was not modified. No tracked repository
file was changed. Nothing was committed or pushed.

- Date: 2026-12-14
- Repository HEAD before and after: `e429f5fb7bea4f97871b1e051158f742992eb8fe`
- Input: `E:\Nissan Consult\ReproProgramming\23701JD60B.bin`
- Size: 1,277,906 bytes (`0x137FD2`)
- SHA-256: `c3157a90658d04e7ca21210155a9dc99b9879a8e53b1fe716b431ceb2b272c14`
- MD5: `c9998f6d39ca1e40ec9e76209d0986b4`

The SHA-256 and MD5 match the Phase 0 lock before the run and after the run.
The input was not modified.

## 1. Executive findings

1. **The container is solved.** The file is a sequence of length-prefixed
   records. The whole file is covered with no gap and no padding: 21,303
   records from offset 0 to the last byte. There is no preamble and no trailer.
2. **The length rule is proven.** For all 21,303 records, the distance to the
   next record equals `(first_byte & 0x3F) + 4`. Bits 7-6 of the first byte are
   `10` in every record. Match rate: 100.0000 %.
3. **The record checksum is proven.** The last byte of every record equals the
   sum of all earlier bytes of that record, modulo 256. Match rate: 100.0000 %
   (21,303 of 21,303). CRC-32, CRC-16/CCITT and XOR-8 checks all fail at 0.0 %.
4. **The record layout is: 1 length byte, 4 field bytes, 54 payload bytes,
   1 checksum byte** for the 60-byte records (21,289 of them).
5. **The 4 field bytes are constant inside a file.** `15 f1 34 82` occurs
   21,302 times in the file, and every occurrence is the field of a record. It
   occurs 0 times anywhere else. The first record has `15 00 4a 44` instead.
6. **The payload is not plain bytes of a consecutive image.** Byte 3 of every
   payload is always `0x30`. The first 4 payload bytes, read as one big-endian
   32-bit value, go up by exactly `0x3000` between 21,232 of the 21,288
   consecutive record pairs (99.74 %), and never go down.
7. **The payload word structure gives a clear result.** Payload words at
   offset +5 from the record start have 84.29 % common opcodes, against a
   42.74 % baseline for the same bytes read at random offsets. Offset +3 gives
   18.56 % and +7 gives 19.99 %. So the payload starts at +5, not at +3.
8. **No duplicate records.** All 21,303 records and all 21,303 payloads are
   unique. There is no repeated block, no fill record, and no record family
   with an identical body.
9. **The 19 DAT files share only the identifier block.** All 19 obey the same
   length rule and the same sum checksum for their first 3 records (67 bytes),
   then stop matching. None of them carries the `15 f1 34 82` field, and none
   of them uses the 60-byte body framing.
10. **CPU and application identity remain unresolved.** The word-level
    statistics fit a big-endian 32-bit instruction stream of the PowerPC
    family. That is a hypothesis with measured support, not a finding. No CPU
    is assigned. `JD60B` and `4BEJD500` stay observed ASCII tokens.

## 2. Record count reconciliation with Phase 0

Phase 0 counted 21,289 occurrences of the 5-byte marker `b8 15 f1 34 82`.
Phase 1 finds 21,303 records:

| Kind | Count | Length |
|---|---|---|
| Records with first byte `0xB8` | 21,289 | 60 bytes |
| Records with another first byte and the `15 f1 34 82` field | 13 | 29 to 56 bytes |
| First record, field `15 00 4a 44` | 1 | 37 bytes |

Sum check: `21,289 x 60 + 529 + 37 = 1,277,906`. The 529 is the sum of the 13
short records. The file ends exactly at the end of the last record. Phase 0
called the last 108 bytes a trailer; they are two complete records.

Length histogram of the 13 short records: 29, 30, 33, 34 (x2), 36, 40, 44 (x2),
47, 48, 54, 56. Every one of them still obeys the length rule and the checksum.

The 13 short records are why the Phase 0 marker scan showed 12 gaps that were
not 60 bytes: with a longer record a following marker is absent, so two
neighbouring markers are further apart than 60 bytes.

## 3. Methodology

Every script only reads the input. Each script walks the record chain itself, so
no script trusts another script's output. The walk is anchored on the length
rule only, and the checksum is then tested against the result; that is an
independent confirmation, not a circular one.

| Script | Purpose | Wall time |
|---|---|---|
| `parse_records.py` | boundary validation, record index | 1 s |
| `profile_positions.py` | 60-position byte profile | 1 s |
| `cluster_records.py` | families, duplicates, ordering | < 1 s |
| `candidate_fields.py` | field hypothesis tests | 3 s |
| `cross_file_compare.py` | 19 DAT files from the zip | 1 s |

Total analysis runtime: about 6 s, Python 3.12.10, standard library only.

Exact commands, run from `EL19A-`:

```
python out/jd60b_record_format_phase1/parse_records.py \
  "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" out/jd60b_record_format_phase1
python out/jd60b_record_format_phase1/profile_positions.py \
  "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" out/jd60b_record_format_phase1
python out/jd60b_record_format_phase1/cluster_records.py \
  "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" out/jd60b_record_format_phase1
python out/jd60b_record_format_phase1/candidate_fields.py \
  "E:/Nissan Consult/ReproProgramming/23701JD60B.bin" out/jd60b_record_format_phase1
python out/jd60b_record_format_phase1/cross_file_compare.py \
  "dat - Copy.zip" out/jd60b_record_format_phase1 \
  "E:/Nissan Consult/ReproProgramming/23701JD60B.bin"
```

All five exit with status 0.

## 4. Confirmed structure

### 4.1 Record layout

```
+0        length byte L      L & 0x3F = total length - 4; bits 7-6 = 0b10
+1..+4    4 field bytes      constant inside a record family
+5..N-2   payload            N - 6 bytes
+N-1      checksum           (sum of bytes 0..N-2) & 0xFF
```

`N = (L & 0x3F) + 4`, and `N` ranges from 29 to 60.

Because bits 7-6 are always `10`, three spellings of the rule are numerically
identical on this file: `(L & 0x3F) + 4`, `(L & 0x7F) + 4` and `L - 0x80 + 4`.
All three match 21,303 of 21,303. `(L & 0x3F) + 3` and `L` match 0 of 21,303,
so the rule is not an off-by-one coincidence.

The payload length is `(L & 0x3F) - 2`, which matches every record.

### 4.2 The 4 field bytes

| Value | Records | Note |
|---|---|---|
| `15 f1 34 82` | 21,302 | second byte `0xF1` |
| `15 00 4a 44` | 1 | record 0; `4a 44` is ASCII `JD` |

Byte 1 is `0x15` in all 21,303 records. So the 4 bytes are not free-form data:
they are a structured field with a fixed first byte and a value that is constant
within a family.

For record 0 the ASCII token `JD60B` starts at offset 3, which is inside the
4-byte field. The field therefore overlaps the identifier string. The same
happens in the DAT files, where bytes 3-4 are ASCII `00` or `11`, the first two
characters of the identifier in the payload. The header/payload boundary inside
those identifier records is therefore not proven.

### 4.3 Record families

| Family | Records | Length | Field |
|---|---|---|---|
| `A_len60_type_F1` | 21,289 | 60 | `15 f1 34 82` |
| `B_len37_type_00` | 1 (record 0) | 37 | `15 00 4a 44` |
| short type `F1` | 13 | 29..56 | `15 f1 34 82` |

Record 0 carries the ASCII blocks `JD60B`, `4BEJD500` and `26013`. These are
observed bytes only. Both tokens also occur later in the file, at `0x13703B`
and `0x137056`, inside payloads.

## 5. Byte-position profile (Investigation B)

Full data: `byte_position_profile.tsv`, 60 rows over the 21,289 60-byte
records.

- Invariant positions: **0, 1, 2, 3, 4, 8**. Positions 0-4 are the length byte
  and the field. Position 8 is `0x30` in every record.
- Payload positions (5..58): entropy 0.0 to 7.9932 bits per byte, mean 5.7026.
  Position 8 is the only payload position below 1 bit.
- Positions above 7 bits per byte: 6, 57, 58, 59 (that is, part of the first
  payload word and the tail of the payload).
- All 256 byte values occur at most payload positions, so the payload is not a
  narrow-alphabet encoding.
- Highest adjacent-position Pearson correlation: 0.4293. No pair of neighbouring
  payload positions is a copy of another.
- Byte repeat rates inside a record: period 1 gives 10.27 %, period 2 gives
  11.61 %, period 4 gives 19.12 %, period 8 gives 20.05 %. A uniform random
  payload would give 0.39 %. So the payload is not random, but it is not a
  short repeating pattern either.

Only two positions are constant. All other variation is real payload data.

## 6. Clustering and ordering (Investigation C)

Full data: `record_clusters.tsv` (64 clusters), `record_index.tsv` (21,303 rows).

- Unique full records: 21,303 of 21,303. Duplicates: 0.
- Unique payloads: 21,303 of 21,303. Duplicates: 0.
- No all-`0x00` payload and no all-`0xFF` payload.
- 64 clusters, formed from family, payload density class and the high byte of
  the first payload word.
- **Every cluster is a contiguous range of record indexes.** For example the
  high-byte-`0x48` group is records 6 to 1366, then `0x49` is 1367 to 2731,
  then `0x4A` is 2732 to 4096, then `0x4B` is 4097 to 5462. The record order
  and the ascending first payload word are the same ordering.
- Because the ascending value rises without a break, no two records can be
  identical, and no block of records repeats.

So the file has an order, and that order is the order of one 32-bit field.

## 7. Candidate fields (Investigation D)

Details, with counter-evidence, in `candidate_fields.md`. Summary:

| Candidate | Test result | Confidence |
|---|---|---|
| Length byte | 100 % of 21,303 records | confirmed |
| Sum-8 checksum byte | 100 % of 21,303 records; CRC-32/CRC-16/XOR-8 at 0 % | confirmed |
| 4-byte field constant per family | 21,302 identical, all occurrences at record starts, 0 elsewhere | confirmed as constant; meaning open |
| Payload starts at +5, 54 bytes | 84.29 % vs 42.74 % baseline; +3 gives 18.56 % | confirmed |
| First payload word = ascending 32-bit value | 99.74 % of steps are exactly `0x3000`; 100 % of steps are positive | behaviour confirmed; meaning open |
| Big-endian 32-bit instruction stream (PowerPC-like) | 84.29 % common opcodes, 4.67 % opcode 0, 622 `4e800020`, 451 `9421ffxx` | hypothesis; not adopted |
| Trailing CRC-32 / CRC-16 / sum-16 | 0 % | rejected |
| Per-record counter at another payload position | best position 18.67 %, baseline 0.39 % | weak; not supported |
| Payload compressed or encrypted | no test performed and no test passed | not claimed |

## 8. Cross-file comparison (Investigation E)

Full data: `cross_file_comparison.tsv` (20 rows: the input plus 19 DAT files).

- All 19 DAT files were readable from `dat - Copy.zip`. None was inaccessible.
- Archive SHA-256: `11499e5e823f77bca2c5b92dc71c627197fe753868f7ebdb112bc6d5d6d075f0`.
- **19 of 19** start with the same record rule: record 0 is 37 bytes, then two
  15-byte records that carry ASCII identifiers, each with a matching sum
  checksum. That is 67 bytes in 3 records.
- **0 of 19** continue with that rule. Each stops at record 3, where the
  checksum does not match. Their bodies are high-entropy data with no 60-byte
  framing.
- **0 of 19** contain the `15 f1 34 82` field.
- **0 of 19** contain the tokens `JD60B` or `4BEJD500`.
- Sizes: 17 files of 1,118,483 bytes, one of 1,819,547 and one of 540,947.
- Structural similarity scores: input 12 of 12; every DAT 2 of 12.

Conclusion: the two file types share the identifier block and the record rules,
so they are in the same format family, but the JD60B body is a different kind of
body. The 60-byte body framing is not shown to occur in any DAT file. A shared
directory or archive is not evidence of a shared body format.

## 9. Negative findings (kept as evidence)

- No CPU can be named. No `SH70xx`, `LOADERxx` or `DATABASE` string occurs.
- `4BEJD500` is not a framed Nissan FID. It is a bare ASCII token in a payload.
- No duplicate, no fill record, no repeated block, no block alignment to 1 KiB
  or 4 KiB.
- No CRC-32, CRC-16 or 16-bit sum anywhere at the record end.
- No field behaves like a per-record counter except the ascending first word.
- The Phase 0 observation "byte after the marker is an ASCII letter" is
  explained: that byte is the high byte of the ascending first payload word,
  which takes 18 values including 10 printable ones (`0x48`-`0x5A`). It is not a
  type letter.
- The dashed hope that the file is a raw flash image is not revived: it is a
  record container. Nothing here shows it is a full image, a partial
  programming stream or a calibration subset.

## 10. Unresolved questions

1. What is the unit of the ascending 32-bit payload field? It spans
   `0x48000030` to `0x87C99030` in steps of `0x3000`, so it is not a byte offset
   into this 1,277,906-byte file. It may be an address in another space, a
   sequence number or a derived value.
2. Why is the low byte of that field always `0x30`? It could be a separate
   constant byte, or the low byte of a 32-bit value with a fixed alignment.
3. What do the 4 field bytes mean, and why does byte 2 (`0xF1` vs `0x00`) split
   the body records from the identifier record?
4. What is the payload? The word statistics fit a big-endian 32-bit instruction
   stream, but the payload is only 54 bytes per record and its position 3 is
   always `0x30`, which a plain instruction stream would not produce.
5. Does the payload reassemble into one image? The payloads are unique and
   ordered, but the 54-byte chunk size is not a multiple of 4, so a simple
   concatenation cannot stay word-aligned.
6. What are the 13 short records? They obey every rule but step the ascending
   field by a non-standard amount.
7. Is the 8-bit sum checksum the only integrity field? It is the only one found
   at the record level.

## 11. Recommended Phase 2 (not started)

1. Test the ascending field as an address: check whether its step of `0x3000`
   matches a page or sector size in any known memory map, and whether the
   record payloads are consistent with a 0x3000-byte region.
2. Attempt to rebuild a byte stream from the payloads using several plausible
   splice rules (ignore the last 2 bytes, pad to 4, overlap by 2) and score each
   with the same opcode test. Only a splice rule that scores well is evidence.
3. Disassemble a small sample under the best splice rule with an independent
   disassembler, and check the branch targets for self-consistency. This is the
   only way to test the instruction-stream hypothesis properly.
4. Check the relation between the 54-byte payload and the `0x3000` step: for
   example, are the payloads a sparse sample of a larger region?
5. Compare the identifier records across the 19 DAT files character by
   character to fix the header/payload boundary inside them.

Phase 2 was not started. Nothing beyond Phase 1 was attempted.

## 12. Deliverables

| Path | Content |
|---|---|
| `REPORT.md` | this report |
| `record_index.tsv` | 21,303 rows: index, offset, length, length byte, field, payload offset and length, hashes, cluster |
| `byte_position_profile.tsv` | 60 rows: per-position statistics |
| `record_clusters.tsv` | 64 structural clusters |
| `cross_file_comparison.tsv` | 20 rows: hashes, framing evidence, similarity score |
| `candidate_fields.md` | hypothesis-by-hypothesis record |
| `parse_records.py`, `profile_positions.py`, `cluster_records.py`, `candidate_fields.py`, `cross_file_compare.py` | reproducible scripts |
| `MANIFEST.sha256` | SHA-256 of every deliverable |
| `raw/records.json` | every record, with summary |
| `raw/position_profile.json` | position profile data |
| `raw/clusters.json` | clustering summary |
| `raw/candidate_tests.json` | every test result |
| `raw/cross_file_comparison.json` | per-file measurement |
| `raw/*_stdout.txt` | console output of each script |
| `raw/timings.txt` | measured wall time per script |

## 13. Acceptance check

| Criterion | Result |
|---|---|
| All proposed records accounted for | yes: 21,303 records, 21,289 of them the Phase 0 ones, 14 exceptions listed in `record_index.tsv` |
| All 60 byte positions characterised | yes: `byte_position_profile.tsv` |
| Duplicate and cluster analysis over the full set | yes |
| Candidate field tests reproducible | yes: `candidate_fields.py` |
| Cross-file comparison covers all 19 DAT files | yes, all readable |
| Results reproducible from the original input | yes: five scripts, one command each |
| Established structure separated from speculation | yes: sections 4-6 against sections 7 and 10 |
| Input hashes unchanged | yes, re-checked after the run |
| No existing repository evidence modified | yes: no tracked file changed |

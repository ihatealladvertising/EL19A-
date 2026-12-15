# Candidate field analysis — JD60B record format

Every hypothesis below was tested on the complete record set (21,303 records).
The raw numbers are in `raw/candidate_tests.json`. The script is
`candidate_fields.py`.

Confidence words used here:

- **confirmed** — the test covers every record and no record contradicts it.
- **supported** — the test gives a large margin over a measured baseline, but
  another reading is not yet excluded.
- **open** — the behaviour is measured, the meaning is not known.
- **rejected** — the test covers every record and fails at or near 0 %.

---

## H1. The first byte of a record is a length field

**Hypothesis.** `total_length = (byte & 0x3F) + 4`.

**Evidence for.**

- 21,303 of 21,303 records: the distance to the next record equals
  `(byte & 0x3F) + 4`. The last record ends exactly at the end of the file.
- Bits 7-6 are `10` in every one of the 21,303 records.
- The high bit is set in 100 % of records.
- The payload length `(byte & 0x3F) - 2` matches every record.
- The same rule works on the 19 DAT files, for their first 3 records.

**Evidence against.** None found. Two alternative spellings of the rule
(`(byte & 0x7F) + 4`, `byte - 0x80 + 4`) also give 21,303 of 21,303, because
bits 7-6 are always `10`. They are the same rule on this file. `(byte & 0x3F) + 3`
and `byte` alone give 0 of 21,303, so the constant is not freely chosen.

**Tests performed.** Full walk of the file, with an independent check against
the position of the next record. Reported match rates for five spellings.

**Confidence.** Confirmed.

**Unresolved.** Why the field stores `length - 4` rather than the length. The
constant 4 equals the size of the 4 field bytes, which is a natural reason, but
this is an inference.

---

## H2. The 4 bytes after the length byte are a record tag

**Hypothesis.** The record carries a fixed 4-byte tag that identifies its kind.

**Evidence for.**

- `15 f1 34 82` occurs 21,302 times in the file. Every occurrence is at offset
  `record + 1`, and it occurs 0 times anywhere else.
- Byte 1 is `0x15` in all 21,303 records, including record 0.
- Byte 2 takes 2 values only: `0xF1` (21,302 records) and `0x00` (record 0).
  This splits the file into a body and one identifier record.
- The same structural slot exists in all 19 DAT files, where byte 1 is `0x15`,
  byte 2 is `0x00`, and bytes 3-4 are the first two characters of the ASCII
  identifier that continues in the payload.

**Evidence against.**

- The value is not a checksum: it is constant while the payload changes in every
  record.
- For record 0 and for the DAT identifier records, the ASCII identifier starts
  at byte 3 of this field, so the field and the payload share one string. The
  field is therefore not a fixed tag in those records.

**Tests performed.** Count of the 4-byte value over the whole file, count at
record headers, count elsewhere, per-byte value histograms, comparison with the
19 DAT files.

**Confidence.** The constant-per-family behaviour is confirmed. The meaning is
open.

**Unresolved.** What `0xF1` and `0x00` select, and what `34 82` is. `34 82` is
not ASCII and is not a checksum of anything tested.

---

## H3. The checksum is an 8-bit sum over the record

**Hypothesis.** The last byte of a record is `sum(all earlier bytes of the
record) & 0xFF`.

**Evidence for.**

- 21,303 of 21,303 records match exactly.
- The same rule matches the first 3 records of all 19 DAT files.
- The rule needs no seed, no complement and no bit order.

**Evidence against.** None. Competing algorithms fail:

| Algorithm | Matches |
|---|---|
| sum-8 over the record except the last byte | 21,303 / 21,303 (100.0 %) |
| sum-8 but skipping the length byte | 0 / 21,303 |
| XOR-8 over the record except the last byte | 152 / 21,303 (0.71 %) |
| CRC-32 in the last 4 bytes, either byte order | 0 / 21,303 |
| CRC-16/CCITT in the last 2 bytes | 0 / 21,303 |

**Tests performed.** Five algorithms, full record set, both byte orders where
the width allows it.

**Confidence.** Confirmed.

**Unresolved.** Nothing about the algorithm. Whether the sum also serves as a
record integrity check at write time is a guess and is not claimed.

---

## H4. The payload starts at offset +5 and is 54 bytes long

**Hypothesis.** After the length byte and the 4 field bytes, the payload runs to
the checksum byte.

**Evidence for.**

- Reading 4-byte words from offset +5 gives 84.29 % of words whose top 6 bits
  (the opcode field of a 32-bit RISC encoding) lie in the ranges 14-23, 31-47,
  and only 4.67 % with opcode 0, which is an illegal encoding.
- The same measure at other offsets is much worse: +3 gives 18.56 % with 48.65 %
  opcode 0, +4 gives 31.12 %, +6 gives 42.15 %, +7 gives 19.99 %.
- Baseline: 20,000 randomly placed 4-byte windows over the same payload bytes
  give 42.74 %. So +5 is far above the baseline and the other offsets are at or
  below it.
- 622 occurrences of `4e 80 00 20` and 451 of `94 21 ff xx` inside the payload
  words at +5. At the other offsets these counts are 2 to 16.
- The rule `payload_len = (length byte & 0x3F) - 2` matches every record.

**Evidence against.**

- 84.29 % is high but not 100 %. Data regions exist in the file, and the
  payloads there are tables, so some words are not instructions.
- Payload byte 3 is always `0x30`. A plain instruction stream would not keep
  one byte of every 4-byte word constant over 21,289 records.

**Tests performed.** Word-opcode statistics at five offsets, random baseline,
counts of two byte patterns, payload length cross-check.

**Confidence.** Supported for the boundary at +5. The 54-byte length is
confirmed by the length rule and the checksum.

**Unresolved.** The constant `0x30` at payload byte 3 does not fit a plain
instruction stream. See H6.

---

## H5. The payload is a big-endian 32-bit instruction stream (PowerPC-like)

**Hypothesis.** The payload holds big-endian 32-bit instructions, at the word
phase measured in H4.

**Evidence for.**

- 84.29 % of words at +5 fall in a set of common opcode ranges, against 42.74 %
  for the same bytes read at random offsets.
- 4.67 % of words have opcode 0, which no real code stream should contain.
- Textbook-looking byte groups appear, for example `94 21 ff f8` followed by
  `7c 08 02 a6`, `90 01 00 0c`, then `4e 80 00 20`, which is the shape of a
  function prologue and return in that instruction set.
- 1,461 of the 2,162 `4e 80 00 20` occurrences in the file lie at an offset that
  is 0 mod 4, which is a word boundary if the payload words are aligned as in
  H4 for the first part of the file.

**Evidence against.**

- **Payload byte 3 is `0x30` in all 21,289 60-byte records.** A continuous
  instruction stream cannot have a constant byte at that position.
- The payload chunk is 54 bytes, which is not a multiple of 4. A simple
  concatenation of the payloads cannot stay word-aligned, so the records cannot
  be a plain slice of one stream at a fixed phase.
- 15.7 % of words are outside the common opcode ranges.
- No disassembly was performed in Phase 1. No branch target was resolved and no
  cross-reference was checked.

**Tests performed.** Opcode histograms, opcode-0 rate, baseline at random
offsets, byte-pattern counts, mod-4 histogram of one pattern.

**Confidence.** Hypothesis only. This is **not** a CPU finding. Per the mission,
no CPU architecture is assigned from suggestive byte patterns, and this
document does not assign one.

**Unresolved.** What the real instruction phase is, whether the payload is code
at all, and how the constant `0x30` fits. Only an independent disassembler with
branch-target checking can settle this.

---

## H6. The first 4 payload bytes are an ascending 32-bit value

**Hypothesis.** The first 4 payload bytes hold one big-endian 32-bit value that
increases from record to record.

**Evidence for.**

- 21,288 consecutive pairs: **100.00 %** of steps are positive. The value never
  goes down.
- 21,232 of 21,288 steps (99.74 %) are exactly `0x3000`.
- The remaining steps are `0x3100` (14), `0x3200` (6), `0x4000` (6), `0x3400`
  (4), `0x3C00` (2), `0x3300` (2) and one large jump. All are positive and all
  are near multiples of the same base step.
- The value runs from `0x48000030` at record 1 to `0x87C99030` at the last
  60-byte record. All 21,289 values are distinct.
- The clusters in `record_clusters.tsv` are contiguous ranges of record indexes
  when grouped by the high byte of this value. The record order and this value
  are the same order.
- The low byte is `0x30` in all 21,289 records, so the test set is self
  consistent.

**Evidence against.**

- The span is about 1.06 GB (`0x3FC99000`). It cannot be a byte offset in this
  1,277,906-byte file.
- Only 23.20 % of records have the value `0x48000030 + i * 0x3000` exactly, so
  the step is almost always `0x3000` but the series is not one single arithmetic
  progression from the first record.
- The 13 short records break the step.

**Tests performed.** Step histogram over all consecutive pairs, sign test, exact
progression test, distinct-value count, grouping by high byte, cross-check
against record index order.

**Confidence.** The ascending behaviour is confirmed. The meaning is open.

**Unresolved.** What the space is. An address in another memory space, a
sequence number and a derived value all remain possible. Nothing supports one
choice over the others yet.

---

## H7. A per-record counter or sequence number elsewhere in the payload

**Hypothesis.** Some other payload byte is a counter.

**Evidence for.** Payload byte 1 rises by one between consecutive records in
18.67 % of pairs, against a 0.39 % random baseline. That is 48 times the
baseline.

**Evidence against.**

- 18.67 % is far from a counter. A counter would be near 100 %.
- The rise is explained by the ascending value in H6: byte 1 of that 4-byte
  value rises in steps of `0x30`, so it hits `previous + 1` only after a carry.
- No other position exceeds 1.9 % (baseline 0.39 %), which is noise.

**Tests performed.** Per-position increment rate over the first 6,000 records,
compared with the random baseline.

**Confidence.** Rejected as a separate field.

**Unresolved.** Nothing here.

---

## H8. A CRC or sum at a fixed payload position

**Hypothesis.** Some payload field protects the payload.

**Evidence for.** None.

**Evidence against.**

- CRC-32 in the last 4 bytes: 0 of 21,303.
- CRC-16/CCITT in the last 2 bytes: 0 of 21,303.
- 16-bit sum in the last 2 bytes, both byte orders: 0 of 21,303.
- 8-bit sum in the last payload byte: 0 of 21,303. The real checksum is the
  record's last byte, outside the payload (H3), and it covers the whole record.

**Tests performed.** Nine combinations of algorithm, field width and byte order,
over the full record set.

**Confidence.** Rejected.

**Unresolved.** A checksum computed over a region that is not yet known (for
example the reassembled stream) was not tested, because the region is not known.

---

## H9. The payload is compressed, encrypted or obfuscated

**Hypothesis.** The payload is not plain data.

**Evidence for.** Nothing measured.

**Evidence against.**

- The payload is ordered and unique, and its word statistics are not random:
  84.29 % common opcodes against 42.74 % baseline.
- All 256 byte values appear, with a mean entropy of 5.70 bits per byte over the
  payload positions. Compression or encryption normally gives higher mean
  entropy and no word structure.
- No compression magic was found inside payloads at a record start.

**Tests performed.** No decoding or decompression was attempted. The statements
above are statistics only. No magic-byte search was repeated in Phase 1; the
Phase 0 search found byte pairs that look like gzip and zlib headers, but
nothing shows they are stream starts.

**Confidence.** Not claimed. There is no positive evidence, and the word
structure argues against it, but this is not proof.

**Unresolved.** A container-level test (attempt to decode the whole payload
stream in each candidate format and score the result) is a Phase 2 task.

---

## H10. `JD60B` is an application identity and `4BEJD500` is a Nissan FID

**Hypothesis.** The ASCII tokens identify the application and the calibration.

**Evidence for.**

- `JD60B` occurs at offsets 3, `0x137056` and `0x1378F5`.
- `4BEJD500` occurs at offsets `0x9` and `0x13703B`.
- Both are inside record 0 or inside payloads, in ASCII.

**Evidence against.**

- `4BEJD500` is not in the `TAG\0\0DATABASE\0+SH70xx` framing that the
  repository uses for a Nissan FID. The canonical loader returns `fid=null`.
- No `SH70xx`, `LOADERxx` or `DATABASE` string occurs anywhere in the file.
- A string in a payload is not a field assignment. Nothing links either token to
  a field in this container.

**Tests performed.** Token search with exact byte patterns, offsets recorded,
comparison with the repository FID framing, and the Phase 0 loader result.

**Confidence.** Rejected as identity findings. Both stay observed bytes only.

**Unresolved.** What the identifiers mean in this container. They are not
promoted.

---

## Summary table

| # | Candidate | Result |
|---|---|---|
| H1 | length byte | confirmed |
| H2 | 4-byte record field | confirmed constant, meaning open |
| H3 | 8-bit sum checksum | confirmed |
| H4 | payload at +5, 54 bytes | supported and length confirmed |
| H5 | big-endian 32-bit instruction stream | hypothesis, not adopted |
| H6 | ascending 32-bit first payload value | behaviour confirmed, meaning open |
| H7 | extra counter field | rejected |
| H8 | payload CRC or sum | rejected |
| H9 | compressed or encrypted payload | not claimed, no evidence |
| H10 | `JD60B` / `4BEJD500` as identity | rejected as identity, kept as bytes |

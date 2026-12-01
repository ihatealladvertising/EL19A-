# Osiris stock/tuned differential vs MR18 donor consensus — 2026-11-30

## Scope and inputs

Read-only comparison of the corrected 1 MiB ROMData payloads from:

- EM43A Back To Stock.OsirisROM (S)
- EM43A.OsirisROM (T)

The extraction uses the verified section format tag + three LE u32 fields + payload + trailing bytes; ROMData begins at file offset 0x74. The analyzed payload-relative window is [0x09000, 0x12000) (36,864 bytes). Three 1 MiB donor ROMs were compared at the same offsets: EL13A, 8W83B, and f501. Every input is SHA-256 pinned in the companion JSON.

**Important boundary:** donor agreement is not known plaintext for either Osiris image. The results below test positional correspondence and simple difference hypotheses only.

## Reproduction of the supplied T/S and donor-consensus counts

The independently rerun source comparison matches the supplied headline metrics:

- T == S: 125 bytes; T != S: 36,739 bytes (99.6609%).
- 126 contiguous non-zero T XOR S spans; 104 are at least 16 bytes.
- 100 spans are longer than 32 bytes. No such span is byte-periodic for any tested period 1–32.
- The nine page-level equality and donor-consensus counts reproduce exactly:

| Page | T==S bytes | Three-donor consensus bytes |
|---|---:|---:|
| 0x09000 | 10 | 719 |
| 0x0A000 | 16 | 2,247 |
| 0x0B000 | 13 | 1,858 |
| 0x0C000 | 11 | 1,156 |
| 0x0D000 | 6 | 1,825 |
| 0x0E000 | 17 | 780 |
| 0x0F000 | 15 | 922 |
| 0x10000 | 14 | 781 |
| 0x11000 | 23 | 1,635 |

The top aligned big-endian T XOR S words per page also reproduce the supplied counts. In particular, page 0x0A000 begins with 0x5B9B9F56 (17), 0x2B744FF8 (15), 0x8CCA02C9 (15), 0xB0256182 (14), and 0x6774FC1D (14).

## Modular subtraction test

At four-byte-aligned, big-endian word boundaries over the full 36 KiB window:

- 9,216 aligned words were compared.
- (T - S) mod 2^32 has 9,211 unique values.
- Only five values repeat, each exactly twice; no value occurs three times.
- At the byte level, (Tbyte - Sbyte) mod 256 uses all 256 possible results.

On the high-consensus 0x0A000 page, all 1,024 aligned (T - S) mod 2^32 values are unique. This does not support a recurring fixed 32-bit additive delta for the tune change.

## Same-offset cross-donor differences on page 0x0A000

The page contains 1,024 aligned 32-bit words, of which 518 are identical across all three donors. Pairwise donor comparisons show:

| Same-offset donor operation | Most common result | Count |
|---|---:|---:|
| EL13A XOR 8W83B | 0x00000000 | 518 |
| EL13A XOR f501 | 0x00000000 | 1,020 |
| EL13A - 8W83B (mod 2^32) | 0x00000000 | 518 |

The four EL13A/f501 word differences are small residual values; the two donors are almost identical throughout this page. Nevertheless, T XOR S equals **none** of the same-offset donor pairwise XORs or the two tested donor modular subtractions at any of the 1,024 aligned page words (0/1,024).

Thus donor-to-donor changes and Osiris stock-to-tuned changes are not the same word-difference stream on this page.

### Addendum — compare both Osiris difference operators with donor streams

An independent re-run from the hash-pinned source archives compared both `T XOR S` and `(T - S) mod 2^32` against five same-offset donor word streams on page `0x0A000`. All words are four-byte-aligned and big-endian.

| Same-offset donor stream | `T XOR S` matches | `(T-S) mod 2^32` matches |
|---|---:|---:|
| `EL13A XOR 8W83B` | 0/1,024 | 0/1,024 |
| `EL13A XOR f501` | 0/1,024 | 0/1,024 |
| `8W83B XOR f501` | 0/1,024 | 0/1,024 |
| `EL13A - 8W83B` mod 2^32 | 0/1,024 | 0/1,024 |
| `EL13A - f501` mod 2^32 | 0/1,024 | 0/1,024 |

The page's 1,024 `(T-S) mod 2^32` values are all unique. Its 1,024 `T XOR S` words have 557 unique values. Across the full 36 KiB analysis window, the aligned modular subtraction has 9,211 unique results among 9,216 words; only five values repeat, each twice.

The donor crosswalk remains informative as a control: `EL13A XOR f501` is zero at 1,020/1,024 words on this page, so those images are nearly identical at these offsets. `EL13A XOR 8W83B` is zero at 518/1,024 words. Yet neither donor difference stream equals the Osiris stock/tuned difference stream at any aligned word.

This rules out direct same-address equality between the Osiris difference operators and the tested donor-difference operators. It does not rule out transformations involving unknown plaintext, offset remapping, word/byte permutations, or state/key dependence. Donor agreement is not verified plaintext for Osiris.

## Do recurring T XOR S words identify fixed byte transitions?

No simple mapping from donor-consensus byte values 0x00, 0x80, or 0xFF to a unique T/S XOR byte mask was found.

| Donor consensus byte value | Full window positions | Distinct T XOR S byte masks | Page 0x0A000 positions | Distinct masks on page |
|---|---:|---:|---:|---:|
| 0x00 | 8,956 | 256 | 1,765 | 253 |
| 0x80 | 1,073 | 248 | 155 | 100 |
| 0xFF | 158 | 86 | 0 | 0 |

The recurring 32-bit XOR masks also occur with different underlying S words, T words, and donor word triples:

| T XOR S mask | Occurrences | Aligned | Unique S words | Unique T words | Unique donor triples | Three-donor-equal occurrences |
|---|---:|---:|---:|---:|---:|---:|
| 0x183C6370 | 7 | 0 | 7 | 7 | 6 | 3 |
| 0xB3D96186 | 20 | 20 | 20 | 20 | 17 | 5 |
| 0x6488FC19 | 23 | 23 | 23 | 23 | 19 | 3 |
| 0x8CCA02C9 | 51 | 51 | 51 | 51 | 33 | 19 |
| 0xB0256182 | 46 | 46 | 46 | 46 | 32 | 16 |
| 0x6774FC1D | 45 | 45 | 45 | 45 | 29 | 17 |
| 0xD042BECA | 14 | 14 | 14 | 14 | 12 | 1 |
| 0x8936DE33 | 19 | 19 | 19 | 19 | 13 | 9 |

0x183C6370 is an important alignment exception: it appears seven times only when searching at every byte start, and zero times as a four-byte-aligned word. Its occurrences at 0x0AA42 and 0x0B7EA happen to sit over donor consensus words 00000000 and 80008000, respectively.

Examples of the same aligned mask occurring over differing donor content:

- 0xB0256182 at 0x0A830 and 0x0A838: all three donors contain FEFEFEFE.
- The same 0xB0256182 at 0x0AD8C and 0x0AD90: all three donors contain 00000000.
- The same mask at 0x0ADC4: donors are 8B8B8B6D, 9C9C9C9C, and 8B8B8B6D.
- 0x8CCA02C9 at 0x0A90C: all three donors contain 00000000, while other occurrences of that mask sit over non-uniform donor words.

These repeated masks therefore do not identify one fixed donor-byte transition. They are recurring ciphertext difference values observed across distinct S/T words and distinct donor contexts. Because donor bytes are not verified EM43A plaintext, this does not identify the underlying state or cipher mechanism.

## Conclusion and next evidence boundary

This test rules against two narrow explanations:

1. T XOR S is not a static byte-mask lookup keyed only by the donor-consensus byte values 0x00, 0x80, or 0xFF.
2. T - S mod 2^32 is not a recurring aligned additive word delta in this window.

It also shows that the stock/tuned Osiris XOR stream is distinct from the tested same-address donor XOR/subtraction streams on 0x0A000.

It does **not** prove a particular block cipher, non-linear transform, or state-coupling mechanism. The evidence is compatible with several possibilities, including differences in underlying calibration content, state/key parameters, or a stateful transform. No plaintext is recovered.

## Reproducible artifacts

- osiris_ts_donor_differential_probe.py — read-only probe; validates pinned source hashes and correct 0x74 payload framing.
- OSIRIS_TS_DONOR_DIFFERENTIAL_2026-11-30.json — machine-readable per-page statistics, modular subtraction, cross-donor comparisons, recurring-mask positions, and fixed-transition tests.

No source ROM, Osiris parser, EL19A calibration XML, Findings, workbook, or active worker FIFO was modified by this analysis.
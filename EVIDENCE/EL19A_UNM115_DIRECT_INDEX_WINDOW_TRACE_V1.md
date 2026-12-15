# EL19A UNM_115 — direct-index window trace V1

**Target:** EL19A / FID 8CMCKRN5 / SH7058 big-endian  
**Pinned disassembly:** `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
**Pinned listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Parent:** WO90043  
**Disposition:** target-read raw lookup family; no physical semantics or XML change.

## Inventory baseline

The frozen `INDEX/el19a_vs_el13a_unmapped_targets.tsv` row UNM_115 describes the diff span `0x0E5F0–0x0E5FA` (11 bytes), with EL19A bytes:

`00 00 00 00 FF FF FF FF 00 00 00`

and EL13A comparison bytes:

`09 0D 04 00 1A 1A FF FF 09 0D 04`.

The 11-byte diff span is not one 11-point curve. Target code in `sub_5B336` performs three distinct direct-index byte reads through three consecutive four-byte windows. The third window extends one byte beyond the UNM_115 diff span.

## Three logical direct-index windows

| Window | Effective addresses | Reader PC | Base pointer / selector | Target bytes within verified UNM_115 span | EL13A comparison bytes within span |
|---|---|---:|---|---|---|
| A | `0x0E5F0–0x0E5F3` | `0x5B510` (BRA delay slot) | base `0x0E5EF` + selector 1–4; selected when `FFFF99FE.bit0=0` | `00 00 00 00` | `09 0D 04 00` |
| B | `0x0E5F4–0x0E5F7` | `0x5B4B6` | base `0x0E5F4` + selector 0–3 | `FF FF FF FF` | `1A 1A FF FF` |
| C | `0x0E5F8–0x0E5FB` | `0x5B516` | base `0x0E5F7` + selector 1–4; selected when `FFFF99FE.bit0=1` | `00 00 00 ??` — `0x0E5FB` is outside UNM_115 | `09 0D 04 ??` — donor byte `0x0E5FB` also outside UNM_115 |

The windows are consecutive and non-overlapping. UNM_115 covers windows A and B plus the first three bytes of C. It does not establish the fourth byte read by window C.

## Reader and selector evidence

`sub_5B336` is called from `sub_5BF04` at PC `0x5BF04`, after `sub_5B124`, `sub_5B1F4` and `sub_5B29C`. The routine consumes shared RAM/state; no explicit stack arguments are passed by the observed call.

### Window B — selector from FFFF84CA

- At `0x5B3FA`, the routine reads UBYTE `FFFF84CA`.
- It clamps the selector to 1–4 at `0x5B460–0x5B46A`, subtracts one at `0x5B46C`, and places the resulting 0–3 index in `r4` at `0x5B472`.
- At `0x5B4B0–0x5B4B6`, it loads base `0x0E5F0`, adds four, then reads `U8[0x0E5F4+r4]`.
- The selected byte is multiplied by the computed nonnegative intermediate in `r6`; the UWORD product is stored at `FFFF1054+0x108 = FFFF115C` at `0x5B4C4`.

### Windows A/C — selector from FFFF84CB and branch bit

- At `0x5B4E4–0x5B4EC`, the routine reads UBYTE `FFFF84CB` and clamps it to 1–4; this value is copied to `r4` at `0x5B4FA`.
- At `0x5B4FC–0x5B504`, it reads `U8[FFFF99FE]` and tests bit 0.
- If bit 0 is clear, `0x5B50A` changes the base from `0x0E5F0` to `0x0E5EF`; the indexed byte read at `0x5B510` is in the BRA delay slot. With selector 1–4, the effective addresses are `0x0E5F0–0x0E5F3` (window A).
- If bit 0 is set, `0x5B512` adds seven to the base and `0x5B516` reads it. With selector 1–4, the effective addresses are `0x0E5F8–0x0E5FB` (window C).
- The selected byte is multiplied by UBYTE `FFFF2150+0x908 = FFFF2A58`; the UWORD product is stored at `FFFF115C` at `0x5B530`. The branch at `0x5B52E` may then return when the selector in `r7` is below one; the store occurs in its delay slot.

The separate helper-selected windows at `0x0E5D0–0x0E5EF` belong to the local-worker trace WO90093 and are not re-investigated here.

## First sink and paired result path

- The first direct consumer of UWORD `FFFF115C` is in `sub_5B772` at `0x5B8F4`.
- Under the condition that the current UWORD at `FFFF14E8` is below `U8[FFFF2A58] << 8`, the routine adds `FFFF115C`, saturates the intermediate at `0xFFFF`, caps it at that upper bound, and writes the resulting UWORD back to `FFFF14E8` at `0x5B90E`.
- The sibling result `FFFF115A`, produced by the other branch of `sub_5B336` using the UNM_111–UNM_114 helper-selected vectors, is read by `sub_5BA8A` at `0x5BA3A`. That path subtracts it from the same `FFFF14E8` accumulator, floors at zero, and writes back at `0x5BA48`.

This establishes two distinct target result paths that update the same RAM word in opposite arithmetic directions. It does **not** establish what the accumulator or selectors represent physically.

## Limits and representation decision

1. UNM_115's 11-byte diff span is a byte-difference inventory region, not a logical 11×1 calibration object.
2. The target reader proves two complete 4×1 UBYTE windows (`0x0E5F0–0x0E5F3` and `0x0E5F4–0x0E5F7`) and a third 4-byte read window (`0x0E5F8–0x0E5FB`) whose final byte lies outside the recorded diff span.
3. The third window's byte at `0x0E5FB` must be checked against the hash-pinned target ROM before any full four-point object is emitted. The GitHub-root file named `VERSA f501.bin` was deliberately excluded from this check: its fetched blob `3c0b1a261a13801ecd703ba05f8f4e88d8bb4267` decodes to 1,066,054 bytes rather than 1,048,576 and does not contain the expected FID bytes at `0x13A98`; it is not the pinned target image.
4. The repository's V7 XML contains no object at `0x0E5F0`. No XML edit is made in this trace. If the missing byte is verified, the direct-index objects can be considered separately as raw 4×1 vectors with selector-index axes; do not combine them into one 11×1 curve.
5. Producers/physical domains of `FFFF84CA`, `FFFF84CB`, `FFFF99FE.bit0`, and `FFFF2A58`, and the physical meaning of `FFFF14E8`, remain unresolved.

**Confidence:** HIGH for target reader instructions, effective selector ranges, pointer branches, first result RAM store and first consumer mechanics; PARTIAL for the full third window payload because `0x0E5FB` is not included in UNM_115's byte inventory; LOW / unresolved for physical meaning.

**No-repeat boundary:** do not repeat the 11-byte diff count or call it one 11-point vector. Do not claim the third four-byte payload is fully verified until `0x0E5FB` is read from the hash-pinned target ROM.

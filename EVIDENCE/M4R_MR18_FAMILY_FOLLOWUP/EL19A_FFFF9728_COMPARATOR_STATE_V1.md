# EL19A FFFF9728 — Comparator State Provenance V1

**Status:** Bounded provenance resolved — zero-fill and reset are proven; no post-reset runtime update found in direct or audited copy paths.
**Date:** 2026-12-04
**Disposition:** RECORD_ONLY; no physical domain or unit assigned.

## Pinned target

- ROM SHA-256: bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a.
- Annotated LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549.
- Target address range: U32[FFFF9728], bytes FFFF9728..FFFF972B.

## Address-space collision resolved

The short LST label dword_9728 appears in two address spaces:
- ROM file offset 0x09728: DATA value 0x02000000; off_5CAA8 references ROM address 0x0972A.
- RAM FFFF9728..FFFF972B: undefined/reserved RAM object bytes.

The ROM symbol and pointer are unrelated to the runtime RAM comparator word. A string-only label search is unsafe without resolving the effective address.

## Proven writers and reset ordering

### 1. Broad zero-fill at sub_24EA8

The interrupt-side caller invokes sub_24EA8 at PC 0x025066. Within the helper:

- 0x024EAC–0x024EAE sets GBR to ROM descriptor table 0x13B00.
- Descriptor off_13B00 gives RAM start FFFF8478; off_13B04 gives exclusive end FFFF9840.
- 0x024EBA executes mov #IVECT1,r6; opcode E6 00 makes R6 zero.
- The fill loop at 0x024EBC–0x024EC4 stores R6 as a longword at [R2], increments R2 by four, and repeats while R2 is below FFFF9840.

This range includes FFFF9728:
FFFF9728 - FFFF8478 = 0x12B0, a four-byte-aligned offset from the range start. Thus the call at 0x025066 writes zero to U32[FFFF9728] as part of the broad RAM zero-fill.

The helper also zero-fills FFFF1000..FFFF2117. Its separate descriptor-table copy uses destination FFFFB61C, source ROM 0x16CD0, and exclusive destination end FFFFBA64; that copy is unrelated to FFFF9728.

### 2. Direct reset immediately afterward

The main interrupt handler orders the operations as follows:

| PC | Operation |
|---|---|
| 0x025066 | BSR sub_24EA8: broad zero-fill described above |
| 0x02506A | BSR sub_24E42 |
| 0x024E4A–0x024E4C | sub_24E42 jumps into loc_29500 after its first subcall |
| 0x0297DE–0x0297E0 | loc_29500 calls sub_7434C |
| 0x0747D6 | sub_7434C calls sub_91A4A |
| 0x091A8E | sub_91A4A writes zero to U32[FFFF9728] |
| 0x02506E | BSR sub_24F42, which transfers to loc_28C5A and returns |
| 0x0250A8 | calls sub_20DCE, starting the callback sweep containing sub_90EA4 and the 0x110DA comparison |

The broad fill and direct reset therefore both write zero, and the direct reset occurs after the broad fill but before the callback sweep. The helper sub_91A4A also initializes the adjacent comparator-state block fields, including FFFF972C.

### 3. Comparator read/copy/self-echo

sub_915A4 is the only proven direct GBR-base user for this state word:
- 0x0915B6–0x0915B8: sets GBR = FFFF9728.
- 0x0917D0: reads U32[FFFF9728] into R0.
- 0x0917D2: copies the value to R6.
- 0x0917D6: loads the caller's +0xC pointer argument (FFFF976C).
- 0x0917DA: writes R6 through that pointer to U32[FFFF976C].
- 0x0917EA: writes unchanged R0 back to U32[FFFF9728].

The 0x0917EA store is a same-value self-echo, not an independent runtime producer. sub_915A4 also writes the copied value to the separate adjacent word FFFF972C; that field is not part of the comparator input.

The subsequent comparison uses U32[FFFF976C] as its independent operand:
U32[FFFF976C] >= UWORD(lookup(FFFF84BE))*64.

## Bounded copy-helper and callsite audit

I audited the static direct callsites for the copy helpers whose effective ranges could plausibly cover the comparator word:

| Helper | Static callsites | Resolved coverage relevant to FFFF9728 |
|---|---:|---|
| sub_2245C | 91 | All 91 callsites inventoried. ISR copies use explicit source/destination pairs in other RAM regions or stack buffers; the large sub_8A3A0 family has GBR=FFFFA074 and stack/output buffers, not a destination reaching FFFF9728. No resolved source/destination range overlaps FFFF9728..2B. |
| sub_21FFC | 4 | FFFF2CEC→FFFF2D0C (0x20); FFFF180C→FFFF181C (0x10); FFFF85C4→FFFF859C (0x28); FFFFA34C→FFFFA324 (0x28). No overlap. |
| copy_longwords_by_size | 1 | FFFF8534→FFFF84D4, 0x60 bytes. No overlap. |
| sub_22008 | 1 | FFFF2118→FFFF2134, 0x1C bytes. No overlap. |
| sub_24EA8 | 3 | Includes the broad zero-fill covering FFFF9728 at interrupt call 0x25066; all such fill operations write zero. Descriptor-table copy is 0x16CD0→FFFFB61C..FFFFBA63, no overlap. |

sub_2245C copies bytes from R2 (source) to R1 (destination), with R0 as length. The sub_21FFC, copy_longwords_by_size, and sub_22008 call arguments were resolved at the effective callsite, including delay slots. sub_24EA8 is not merely a copy helper; its broad fill and separate descriptor copy are recorded above.

## Bounded conclusion

**No nonzero runtime update to U32[FFFF9728] is proven.** On the audited INT_TRAPA62 path:
1. The broad helper zero-fill writes zero to the word.
2. sub_91A4A writes zero again after the fill.
3. The callback sweep then runs.
4. sub_915A4 reads the word, copies it to FFFF976C, and self-echoes that same value.

No additional direct literal/base reference, same-GBR store, or resolved bulk-copy destination to FFFF9728..2B was found. This is not proof that the runtime value is always zero: opaque downstream routines in the post-reset call path and any computed/aliased pointer store not materialized as an exact RAM address remain possible update sources. No application-specific unit or physical role can be assigned to the comparator word from this negative trace.

No M4R semantics, RomRaider XML, calibration value, or target conversion was changed.

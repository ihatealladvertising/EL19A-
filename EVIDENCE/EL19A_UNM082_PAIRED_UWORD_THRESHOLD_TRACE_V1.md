# UNM_082 — two adjacent UWORD thresholds behind a three-byte diff region

Date: 2026-12-05
Target: EL19A / 8CMCKRN5 / SH7058
Source listing: EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst
Pinned LST SHA-256: 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549
Source WO: WO90043.

## Correct object geometry

The diff region is 0x09661–0x09663: target bytes 38 00 38, donor bytes 46 00 46. Target ROM readback at 0x09660–0x09663 is 00 38 00 38, so the actual object is two adjacent UWORD_BE thresholds:
- U16[0x09660] = 0x0038 (donor 0x0046)
- U16[0x09662] = 0x0038 (donor 0x0046)

The unchanged byte at 0x09662 is the high byte of the second word. The changed bytes at 0x09661 and 0x09663 are the low bytes of the two words.

## Actual reads and pointer-literal corrections

Actual data-read PCs:
- sub_A0946 at 0xA0B7C reads U16[0x09660].
- sub_A0946 at 0xA0BAA reads U16[0x09662].
- sub_A0946 at 0xA0C1A reads U16[0x09660] again.
- sub_A1090 at 0xA1180 reads U16[0x09662].

The pointer literals are off_A0D48 (0x09660), off_A0D4C (0x09662) and off_A1260 (0x09662). Their data locations at 0xA0D48, 0xA0D4C and 0xA1260 are not read PCs. The inventory's sub_A0CBA attribution is false: that routine uses thresholds at 0x931A and 0x93E8, not 0x09662. The sub_A1090 location 0xA1260 is also a pointer literal, not a read.

The parent routine calls sub_A0946 at 0xA6C40, sub_A0CBA at 0xA6C46, and sub_A1090 at 0xA6C4C.

## Threshold use and state sinks

Both UWORD thresholds are shifted left 16 and compared against U32[FFFFA6DC]. Target threshold 0x0038 therefore compares as 0x00380000; donor 0x0046 compares as 0x00460000. The pair is used as two threshold values, not as an axis.

In sub_A0946, the threshold branches feed state updates including U8[FFFF2684].bit3, U8[FFFF2682].bit0, U8[FFFF34FC].bit4, U8[FFFF34B5].bit5 and U8[FFFF34E8]. In sub_A1090, the second threshold controls branches that update U8[FFFF37E8] and FFFF351A.bit4. These are gated by additional status conditions; the thresholds do not alone determine the final state.

## Disposition

Correct the object to a two-UWORD threshold pair spanning 0x09660–0x09663, while preserving the exact diff region 0x09661–0x09663. Correct the reader list to four actual data-read PCs in two functions. Keep raw; no physical units and no XML change.

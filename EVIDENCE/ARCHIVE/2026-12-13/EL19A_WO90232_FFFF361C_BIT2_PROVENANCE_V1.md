# WO90232 — FFFF361C.bit2 source and producer provenance V1

**Disposition:** bounded target-side producer trace. Upstream dependencies remain explicitly unresolved. This is not proof of runtime event occurrence, callback execution, physical signal identity or a globally exhaustive writer census.

## Pinned inputs

Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB. ROM SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`; LST SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Consumer and alias path

The P1715-compatible `sub_B38B2` event path reads `FFFF361C.bit2` at 0xB38C4. It must be clear before the sentinel writes to FFFF8562/FFFF8570. In `sub_20DCE`, the 122-entry callback table begins at ROM 0x2187C; entry 0x21980 (slot66) points to `loc_5BE56`.

After the callback loop, `sub_20DCE` sets R2=FFFF3628 and R1=FFFF3616, calls `sub_2245C` at 0x21284, and passes length 0x12 in the delay slot. The helper copies R2 to R1. Byte+6 therefore maps FFFF362E to FFFF361C. This is a post-callback snapshot, not a guaranteed same-cycle sample.

## Bounded producer of FFFF362E.bit2

Slot66 establishes GBR=FFFF8CCC and tests RAM FFFF8CD3.bit7 at 0x5BE64 and 0x5BE88. When set, the callback calls `sub_5A0BE` at 0x5BE8E. If clear, the helper is skipped and the prior bit2 may persist.

`sub_5A0BE` reads byte+6 using base FFFF3628. It sets bit2 at 0x5A12C (prior OR 0x04) or clears it at 0x5A132 (prior AND 0xFB). If FFFF99F0.bit7 is set, it clears bit2. Otherwise it compares seven UBYTE inputs unsigned against 0x0B: FFFF9884, FFFF9885, FFFF98B2, FFFF98B3, FFFF98B4, FFFF988C and FFFF988D. Any >=0x0B sets bit2; all below clears it.

The seven input addresses are confirmed but their producers are not. Producers of FFFF99F0.bit7 and RAM FFFF8CD3.bit7 are also unresolved. RAM FFFF8CD3 is distinct from ROM byte 0x8CD3.

## Other same-byte writers and bounded negatives

Other reviewed RMW writes affect bit5 (sub_6FF48), bit7 (sub_800E2/sub_80120) and bit1 (0x80532), preserving bit2 in those paths. Apparent GBR+0x63 candidates 0x44468/0x607E2/0x64234 were rejected by their actual bases (FFFF1028 or FFFF8E54). PC 0xA9DCC resolves to FFFF3B21; 0xAA09C reads FFFF362E.bit7, not bit2.

This is a bounded writer trace. Indexed/computed writers and aliases outside examined paths remain open. The only direct bit2 set/clear producer established in this callback path is sub_5A0BE.

## Provenance dispositions

- FFFF361C.bit2 consumer: confirmed.
- FFFF362E.bit2 -> FFFF361C.bit2 copy alias: confirmed, including direction, offset and order.
- Bounded slot66 sub_5A0BE bit2 producer: confirmed.
- Seven state-byte producer chains: unresolved.
- FFFF99F0.bit7 and RAM FFFF8CD3.bit7 producers: unresolved.
- Callback/event runtime feasibility and snapshot freshness: unproven.
- Physical identity and units: not assigned.

The parent Population-A dependency matrix records these source, input and copy dependencies under PA-SINK-0005. Row-level trace is `EVIDENCE/EL19A_WO90232_FFFF361C_BIT2_PROVENANCE_V1.tsv`.

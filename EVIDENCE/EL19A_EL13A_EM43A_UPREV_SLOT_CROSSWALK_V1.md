# EL19A / EL13A / EM43A — referenced UpRev slot crosswalk

**Disposition:** RECORD_ONLY — read-only exact-payload/reference comparison. No ROM, XML, calibration or tool source was modified.

## Verified image pins

| Image | Repository path | Bytes | SHA-256 |
|---|---|---:|---|
| EL19A MT | `VERSA f501.bin` | 1,048,576 | `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a` |
| EL13A CVT | `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` | 1,048,576 | `50acb08f0e913a048d96846b0a87da633e787627b33dfea29110bd8b5d1af54a` |
| EM43A stock | `EVIDENCE/EM43A.bin` | 1,048,576 | `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` |
| EM43A Osiris tuned | `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` | 1,048,576 | `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` |

EL13A and EL19A share FID `8CMCKRN5` and are both SH705822N C11 1 MiB images. The pinned EL13A image name labels it CVT; the edited C11 firmware list separately labels 23710-EL13A as 4AT at source line 2702. That conflict remains unresolved.

The EM43A stock aliases were verified byte-for-byte: `EVIDENCE/EM43A.bin` and `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` have the same decoded SHA-256 and identical repository blob. The tuned payload is a distinct 1 MiB image.

## Method

The read-only comparison reproduced the built-in `EM43A_BUILTIN_SLOT_SPECS` and the relevant logic of `collect_movl_pool_sites` / `match_em43a_live_tables` from `tools/uprev_live_sci_port.py` (Git blob `b9431fb3a9532f871df3ccdef64c09892879b315`).

1. Scan the EL19A code region from `0x20000` for SH-2 `mov.l @(disp,PC),Rn` literal pools.
2. Keep referenced target addresses in the calibration window `[0x08200, 0x20000)`. This produced **2,842 distinct referenced calibration target addresses**.
3. Compare each referenced candidate extent against the 15 built-in EM43A stock-slot SHA-256 fingerprints, requiring exact payload hash and byte length.
4. Apply the tool's documented context, adjacency and address-shift disambiguation when payload bytes recur at multiple referenced addresses.
5. Compare the selected EL19A extents with the same offsets in EL13A, and compare the original EM43A stock extents with the corresponding offsets in the tuned EM43A image.

This is a reproduction of the tool's built-in slot-matching logic over the fetched ROM bytes; it is **not** a full invocation of `probe_mr18_port_target`. It does not report init-hook, SCI/KWP, CAN ABI, RAM allocation, erased-flash tail or checksum probe results.

## Results

**15/15 built-in EM43A stock-slot fingerprints were found among EL19A's referenced calibration payload candidates.** Ten had a single exact-hash candidate. Five had multiple exact-hash candidates and required a disambiguator: two address-proximity selections, two surrounding-context selections and one adjacency selection. All selected objects have at least one EL19A `mov.l` reference.

| Tool slot label | EM43A stock address | EL19A selected address | Bytes | Exact-hash candidates | Selection basis | EL19A mov.l reference sites | EL19A vs EL13A changed bytes |
|---|---:|---:|---:|---:|---|---:|---:|
| `uprev_scalar_blk_16b` | `0x9568` | `0x95D6` | 16 | 1 | unique | 1 | 0 |
| `uprev_scalar_blk_14b` | `0x96D8` | `0x9746` | 14 | 1 | unique | 1 | **4** |
| `engine_op_curve_64x1_u16` | `0xFB0C` | `0xFEE0` | 128 | 1 | unique | 1 | 0 |
| `op_corr_map_8x8_u8` | `0xAA6A` | `0xAB22` | 64 | 1 | unique | 1 | 0 |
| `throttle_map_16x16_u16_a` | `0xCA9E` | `0xCD56` | 512 | 2 | payload + address proximity | 11 | 0 |
| `throttle_map_16x16_u16_b` | `0x11BC4` | `0x11FC4` | 512 | 2 | payload + address proximity | 8 | 0 |
| `engine_op_map_16x16_u16` | `0xD61E` | `0xD8D6` | 512 | 1 | unique | 1 | 0 |
| `fuel_comp_map_16x16_u8` | `0xA49A` | `0xA552` | 256 | 1 | unique | 2 | 0 |
| `uprev_scalar_u16_a` | `0x9784` | `0x97F4` | 2 | 1 | unique | 5 | 0 |
| `uprev_scalar_u16_b` | `0x9486` | `0x94EE` | 2 | 1 | unique | 2 | 0 |
| `uprev_scalar_u16_mid` | `0x9692` | `0x9700` | 2 | 8 | payload + surrounding context | 2 | 0 |
| `uprev_scalar_u16_c` | `0x9724` | `0x9796` | 2 | 1 | unique | 5 | 0 |
| `uprev_scalar_blk_4b` | `0xECF0` | `0xF050` | 4 | 18 | payload + surrounding context | 1 | 0 |
| `engine_op_curve_16x1_u8` | `0xEAA0` | `0xEDF0` | 16 | 1 | unique | 1 | 0 |
| `engine_op_map_8x8_u16` | `0xD59E` | `0xD856` | 128 | 4 | payload + adjacency to `0xD8D6` | 1 | 0 |

### The MT/CVT discriminator inside the shared slot set

Fourteen of the 15 matched extents are byte-identical between EL19A and EL13A at the selected target addresses. The only difference is the 14-byte slot at `0x9746–0x9753`:

| Image | Bytes at `0x9746–0x9753` |
|---|---|
| EL19A | `00 0A 00 32 FF FE 00 00 38 A4 07 D0 00 32` |
| EL13A | `00 0A 00 32 00 1A 09 38 38 A4 07 D0 00 32` |

Exactly four bytes differ, at `0x974A–0x974D`: EL19A has `FF FE 00 00`; EL13A has `00 1A 09 38`. The source tool labels this object `uprev_scalar_blk_14b`; its physical meaning is not established by this crosswalk.

### EM43A stock versus tuned

At the 15 original EM43A stock addresses and extents, the stock and Osiris-tuned images are byte-identical (**0 changed bytes across these slot payloads**). The global EM43A stock-to-tuned diff remains 12,341 bytes in 166 contiguous ranges, so the resident tune's other modified regions are outside these 15 original payload extents.

## Interpretation and limits

- EL13A and EL19A are the strongest A/B comparison: their 3,708 differing bytes are confined to the calibration region, with the rest of the 1 MiB images byte-identical. Four of those 3,708 bytes fall inside the EM43A-matched 14-byte slot at `0x9746`; the other 14 matched slots are unchanged between the siblings.
- EM43A is not a byte-near substitute for EL19A: EL19A differs from EM43A stock at 702,886 byte positions. Its value is as a family reference for recurring referenced calibration payloads and for the separate Osiris resident-extension architecture.
- Exact payload hash plus an actual target `mov.l` reference is stronger than shape similarity alone. It still does not prove the physical table name, units, axes, selector semantics or identical control purpose.
- Five selected locations have repeated exact payload candidates; the chosen address is context-, adjacency- or proximity-based. Preserve those placements as candidate crosswalks, not equal-confidence unique identities.
- The built-in labels are carried from the UpRev tool's slot specification. They are not independently proven physical descriptions by this binary join.
- No donor names, units, axes, scale factors or RomRaider XML semantics are transferred to EL19A or EL13A by this report.

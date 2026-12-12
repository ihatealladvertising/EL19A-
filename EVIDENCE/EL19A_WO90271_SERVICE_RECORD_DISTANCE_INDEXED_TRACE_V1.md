# WO90271 — Service-record dispatch and distance indexed-address trace V1

**Disposition:** RECORD_ONLY / TARGET_PROVEN instruction-level address derivations. This report resolves the local pointer/index calculations for the service-record dispatcher, its three service handlers, five previously unresolved `sub_B0850` indexed stores, and the `sub_35F38` auxiliary indexed reads/writer. It does not identify a physical sensor or service-field meaning, and it does not close the upstream writers of the three service source pairs.

## Pinned source identity

- Target: `VERSA f501.bin`, 1 MiB, SH705822N, raw FID `8CMCKRN5`, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.
- Listing used: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst` (Library source), 27,045,080 bytes.
- Listing SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`; MD5: `99635224d16ab7705445e27bf233e549`.
- The two similarly named `NEXT6_14_GBR_BASE_RESOLVED` copies were not used; their SHA-256 is `3b5babdde3adb6fb5afebd78d9f3143184944223715facfebc0764304a604461`, not the pinned listing hash above.

## 1. Parent service-record dispatcher: pointer and selector provenance

The dispatcher begins at PC `0xB01F4`. It establishes `GBR=FFFF2F00` at `0xB0204`, calls `sub_B0850` at `0xB0220`, then initializes the record walk:

- `R13=IVECT1=0` at `0xB0224`; `extu.b` preserves index 0.
- `R11=FFFF9A66` at `0xB0226`; `R12=0x1E` (30 records) at `0xB022A`.
- At `0xB022E–0xB0234`, `R5=R13<<2` and `R2=R11+R5`. Therefore the record pointer is exactly `FFFF9A66 + 4*i`.
- PC `0xB0236` reads record byte `+0`; only value `1` enters selector dispatch.
- PCs `0xB0244` and `0xB024E` read bytes `+2` and `+3`; shifts/addition at `0xB024C–0xB0254` form the big-endian UWORD selector.
- PCs `0xB0540–0xB0548` increment the byte index and continue while it is below `0x1E`. The walk is therefore 30 records, indices 0–29, record bases `FFFF9A66` through `FFFF9ADA` (four-byte records).

The direct selector routes are:

| Selector | Dispatch PC / target | Handler |
|---|---|---|
| `0x5080` | compare `0xB02E2–0xB02E6`; branch to `0xB03F6) | `sub_B133A` |
| `0x5000` | compare `0xB02EC–0xB02F2`; branch to `0xB03EC) | `sub_B13BC` |
| `0x6A80` | compare `0xB032A–0xB032E`; branch to `0xB038A) | `sub_B1CA4` |

The selector determines which handler executes. These handlers do not consume the current `FFFF9A66 + 4*i` record pointer as their source-pair pointer; each reconstructs a separate fixed source address locally.

## 2. Handler-local source-pair effective addresses

All three handlers assemble a big-endian UWORD, apply their own status/ROM gates, and store the resulting word at `U16[FFFF8534+0x16] = U16[FFFF854A]`.

| Selector / handler | Local base + offset derivation | Exact source bytes | Gate and conversion |
|---|---|---|---|
| `0x5080 / sub_B133A` | `R5=FFFF2F00`; `R4=0xDF`; `R6=R5+R4=FFFF2FDF`; reads `R6+4` and `R5+R4+5` at `0xB135C/0xB1362` | `FFFF2FE3`, `FFFF2FE4` | `FFFF8399.bit3=0`, `U8[FFFF839E]=2`, `ROM[0x8AF5] != 0`; `0xFFFF` maps to zero, otherwise `sub_21AC0(input,10)`. Store at `0xB1380`. |
| `0x5000 / sub_B13BC` | `GBR=FFFF2F00`; `R4=0x125`; `R2=GBR+R4=FFFF3025`; reads `R2+4` and `GBR+R4+5` at `0xB13E0/0xB13EC` | `FFFF3029`, `FFFF302A` | `FFFF8399.bit3=0`, `U8[FFFF839E]=1`, `ROM[0x8AF5] != 0`; no explicit `0xFFFF` sentinel branch in this handler; `sub_21AC0(input,10)`. Store at `0xB13FA`. |
| `0x6A80 / sub_B1CA4` | `R5=FFFF2F00`; `R4=0x1BB`; `R6=R5+R4=FFFF30BB`; reads `R6+0` and `R5+R4+1` at `0xB1CC4/0xB1CC8` | `FFFF30BB`, `FFFF30BC` | `FFFF8399.bit3=0`, `U8[FFFF839E]=2`, `ROM[0x8AF5] == 1`; `0xFFFF` maps to zero, otherwise `sub_21AC0(input,10)`. Store at `0xB1CE8`. |

The source-byte reads, pair order, effective addresses and target word-store addresses are proven by the pinned listing. This does not identify the upstream writer of any source byte pair, nor the real-world meaning/units of the fields.

## 3. Resolution of the five `sub_B0850` indexed stores

`sub_B0850` establishes `GBR=FFFF2F00` at `0xB0854`. Before the record loop, it loads `R4=FFFF2F00` at `0xB092C`. The five indexed stores previously marked `index_not_provable` now have constant index values visible in the instruction stream:

| Store PC | Index load | `R0` | Base `R4` | Effective write address |
|---|---|---:|---|---|
| `0xB0934` | `word_B0A78` at `0xB0930` | `0x41F` | `FFFF2F00` | `FFFF331F` |
| `0xB0960` | `word_B0A7C` at `0xB095E` | `0x30D` | `FFFF2F00` | `FFFF320D` |
| `0xB096E` | `word_B0A7E` at `0xB096C` | `0x227` | `FFFF2F00` | `FFFF3127` |
| `0xB0986` | `word_B0A82` at `0xB0982` | `0x27D` | `FFFF2F00` | `FFFF317D` |
| `0xB09AA` | `word_B0A86` at `0xB09A8` | `0x41E` | `FFFF2F00` | `FFFF331E` |

None of these five effective addresses intersects the service-handler source-pair bytes `FFFF2FE3/2FE4`, `FFFF3029/2A`, or `FFFF30BB/BC`. Thus these particular `sub_B0850` indexed stores are **not** the writers of those six bytes. This is a bounded negative for the five audited PCs, not a complete writer-exclusion result for the three source pairs.

## 4. `sub_35F38`: exact effective address and local previous-sample update

The indexed accesses at `0x35F6C` and `0x35F8A` are now resolved from their preceding register definitions:

- `0x35F44`: `GBR=FFFF8534`.
- `0x35F60`: `mov.b @(0x5D,GBR),r0` reads `U8[FFFF8591]`; `0x35F64` zero-extends it into `R4`.
- `0x35F62`: `R13=FFFF2F00`.
- `0x35F66` loads `R0=0x448); `0x35F6C` performs `mov.b @(r0,r13),r2`. Effective address: `FFFF2F00+0x448 = FFFF3348`.
- `0x35F86` reloads `R0=0x448); `0x35F8A` reads the same `FFFF3348) byte into `R5`.
- `0x35FC6` reloads `R0=0x448); `0x35FC8` writes `R4) to the same address: `U8[FFFF3348] = U8[FFFF8591]`.

Between those accesses, the routine forms a current-minus-previous byte difference (current filtered byte from `FFFF8591`, prior stored byte from `FFFF3348`) and passes the difference through `sub_22494`. The helper result is recorded in the `FFFF9916+0x5A` monitor byte; the companion branch writes its bounded signed result to `FFFF9916+0x59`. The current filtered byte is then saved at `FFFF3348`.

Consequently, `FFFF3348` is a **local previous-sample/state byte updated by this routine**, not an unresolved dynamic sensor address. Its initialization value, any other writers, physical source identity, units and update cadence remain unproved. This resolves the indexed effective address without relabeling the source as VSS or an odometer pulse.

The OBD distance accumulator ownership remains as already corrected in the parent checkpoint: `sub_3661A` writes `U32[FFFFA34C]` (+0x00, PID 0x31); `sub_361D0` is the separate `U32[FFFFA36C]` (+0x20, PID 0x21) writer. Do not attribute the +0x20 field to `sub_3661A`. The present result does not collapse those counters into the `sub_35F38` local sample-difference state.

## Disposition and remaining boundary

- **TARGET_PROVEN:** 30-record pointer arithmetic and selector-byte provenance; three handler routes; six handler source-byte effective addresses; five `sub_B0850` indexed-store effective addresses; both `sub_35F38` indexed-read addresses and its same-address writeback.
- **NEGATIVE (bounded):** the five audited `sub_B0850` stores do not write the six handler source-pair bytes.
- **UNRESOLVED:** upstream writers/origins and physical meaning of `FFFF2FE3/2FE4`, `FFFF3029/2A`, `FFFF30BB/BC`; initialization/other-writer census for `FFFF3348`; physical semantics and cadence of the service-fed filtered quantity.
- RECORD_ONLY. No ROM, LST, A2L, XML, calibration baseline, scanner/tooling, Findings, family index, or child work order was changed.

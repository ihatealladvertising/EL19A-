# EL19A VVT targeted trace — seven-channel classifier producers

**Status:** evidence-only follow-on; no ROM/XML/XDF/calibration changes. WO90375 remains open.  
**Target:** VERSA f501, FID 8CMCKRN5, SH7058.  
**Disassembly basis:** pinned annotated LST `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.

## Executive result

The seven selector bytes `FFFF1054+0x1AB..0x1B1` are all set by the active `INT_ATU02_ICI0A` service. Four lanes are thresholded against a ratio of consecutive timer intervals; three are thresholded against the latest timer interval. The interval is measured by sampling `TCNT1A` during successive ICI0A service invocations. This ties the selector group to the cadence of the existing ICI0A event path.

Important precision: the ISR separately reads the raw `ICR0A` register and stores that sample at `FFFF1990+0x2C`; the seven selector-threshold calculations do **not** directly use that stored raw capture word. They use the TCNT1A inter-arrival interval and its ratio. Do not describe the seven flags as values calculated directly from the raw ICR0A count.

The seven bytes `FFFFA378+0x224..0x22A` are software classifier/filter outputs. The active ISR runs two seven-index transformation passes over these records. The functions read prior record values, selector/status flags, other RAM state, and ROM lookup tables; they do not read a separate capture register. A separate qualification routine can invalidate the first record.

This trace therefore does not reveal a distinct cam PHASE edge-capture path. It makes the P0340/P0335 classifier branch more clearly derivative of the already identified ICI0A timing/event path, while leaving other polling or hardware routing possibilities open.

## 1. ICI0A service captures and interval state

The vector table at `0x20154` points `ATU02_ICI0A` to `INT_ATU02_ICI0A` at `0x25D5A`.

At the beginning of that service:

- `0x25D84` loads the ATU-II register base `FFFFF420` (the listing labels this base with the ICR0D high-word symbol).
- `0x25D8A` reads base+`0x0C` (`FFFFF42C`, TSR0) and `0x25D92` writes the clear value back.
- `0x25D9C` reads base+`0x14`, the `ICR0A` sample at `FFFFF434`. `0x25DA0` stores the raw 32-bit sample in `FFFF1990+0x2C`.

Separately, the same service samples the free-running timer:

- `0x25DD4` reads `TCNT1A` at `FFFFF456` (base `FFFFF440` + `0x16`).
- `0x25DD8` saves that timer sample to `FFFF1054+0x23C` for the next service invocation.
- The prior sample is read at `0x25DD2`. When the relevant status gate permits, the code computes current-minus-prior at `0x25DEA–0x25DF2`; otherwise it writes `0xFFFF` as invalid at `0x25DF4–0x25DF8`.
- The resulting interval is stored in `FFFF1990+0x29E` at `0x25E06`. The previous `+0x29E` value is loaded before the new value is stored, so the ISR retains both the current and preceding intervals for the following ratio calculation.

The ratio path at `0x25F64–0x25F92` passes the current interval multiplied by 64 as the numerator and the preceding interval as the denominator to `sub_21AC0`. That helper performs integer division and returns the quotient byte. The result is stored at `FFFF1054+0x5A6`. If the previous interval is zero, the path uses an invalid/sentinel value instead.

So `FFFF1990+0x29E` is the most recent timer inter-arrival interval, and `FFFF1054+0x5A6` is the scaled current/previous interval ratio. Both are updated within the ICI0A service. These are timer-derived event-cadence quantities, not direct cam-angle values.

## 2. All seven selector-flag producers

The selector base is `FFFF1054`. Each flag is conditionally set to 1 by `INT_ATU02_ICI0A`:

| Selector byte | Primary comparison | Set site |
|---|---|---:|
| `+0x1AB` | `+0x5A6 >= ROM[0x8E33]` | `0x2600A–0x26010` |
| `+0x1AC` | `+0x5A6 >= ROM[0x8E34]` | `0x26044–0x2604E` |
| `+0x1AD` | `+0x5A6 >= ROM[0x8E35]` | `0x26090–0x26096` |
| `+0x1AE` | `+0x5A6 >= ROM[0x8E36]` | `0x260C8–0x260CE` |
| `+0x1AF` | `+0x29E >= ROM[0x97F6]` | `0x260FE–0x26104` |
| `+0x1B0` | `+0x29E >= ROM[0x97F8]` | `0x26130–0x2613A` |
| `+0x1B1` | `+0x29E >= ROM[0x97FA]` | `0x26162–0x2616A` |

The first four comparisons also check that `FFFF1054+0xDE` is not `0x0F`. There are additional preceding validity and status gates in the ISR; the table records the primary threshold comparison, not an assertion that the threshold alone is sufficient.

When a selector lane is newly set, the routine can also snapshot `FFFF9916+0x6E` into corresponding history bytes `FFFFA378+0xEB9..0xEBE`. Those history destinations are separate from the classifier records at `+0x224..0x22A`.

### Selector invalidation/reset path

`sub_85AF4` also writes the seven selector bytes based on a separate qualification block at `FFFF1EBD+0xD6..0xDC`:

- `+0x1AB` is set to `0xFF` when the `+0xD6` byte is zero (`0x85B10–0x85B16)).
- `+0x1AC..+0x1B0` are set to zero when their corresponding `+0xD7..+0xDB` bytes are zero (`0x85C3C–0x85C8A)).
- `+0x1B1` is set to `0xFF` when `+0xDC` is zero (`0x85C8C–0x85CBA`).

These are qualification/reset writes, not another hardware capture source. The semantic origin of each `FFFF1EBD+0xD6..0xDC` byte is not assigned by this note.

## 3. Producers of the seven classifier records

The active ICI0A service writes `FFFFA378+0x224..0x22A` in two explicit passes:

1. `0x26A86–0x26AE0`: calls `sub_25B5C` for indices 0 through 6 and stores the seven returned bytes at offsets `0x224..0x22A`.
2. `0x26C84–0x26CEE`: calls `sub_25A9C` for indices 0 through 6 and stores the second set of returned bytes to the same offsets.

Neither helper reads a timer/capture SFR. Both read the existing indexed record byte from `FFFFA378+0x224..0x22A`, apply validity/status logic, and use ROM lookup data (including `0x13C40` and `0x13C4A`) to transform or reject the prior value.

- `sub_25B5C` selects one of `FFFF1054+0x1AB..0x1B1`, reads its corresponding `FFFFA378+0x224..0x22A` byte, and applies additional status/threshold conditions involving `FFFF1054+0x1A4`, `+0x1134`, `+0x1144/+0x1145`, `FFFF3613`, and ROM threshold `0x8414`. Values at or above 5 are normalized to invalid (`0xFF`) before the table/qualification logic.
- `sub_25A9C` reads the same indexed record byte, checks `FFFFA378+0x384` and `FFFF1054+0xDF`, and applies lookup/qualification logic. On its failure path it can set `FFFFA378+0x384` to `0xFF` and `+0x36A` to 1.

A separate caller, `sub_85AF4`, can also invalidate record `FFFFA378+0x224` by writing `0xFF` at `0x85C36` when its accumulated qualification mask is nonzero. The direct evidence therefore supports classifier/filter state, not raw sensor samples, for the seven `+0x224..+0x22A` bytes.

## 4. Adjacent capture-vector boundary

The vector table entries show:

- `0x20154` (`ATU02_ICI0A`) → active handler `0x25D5A`.
- `0x2015C` (`ATU02_ICI0B`) → `alt_Poweron_Reset` at `0x21A9C`.
- `0x20164` (`ATU03_ICI0C`) → `alt_Poweron_Reset`.
- `0x2016C` (`ATU03_ICI0D`) → `alt_Poweron_Reset`.

This is evidence that the adjacent ICI0B/ICI0C/ICI0D vectors do not have their own active handlers in this image. It does **not** prove the corresponding registers or pins are unused: polling reads, shared-handler dispatch, alternate peripheral modes, or board-level routing are not excluded by a vector-table check.

## 5. Interpretation and remaining limits

1. All seven selector flags are generated from ICI0A-service timer interval/ratio thresholds, with additional software qualification.
2. The seven `FFFFA378+0x224..0x22A` bytes are repeatedly transformed classifier state. Their direct producers do not sample a separate capture register.
3. The raw `ICR0A` sample is stored separately at `FFFF1990+0x2C`. Do not collapse that raw sample and the timer-cadence-derived selector arithmetic into one data path.
4. This P0340/P0335 branch supplies no positive identification of a distinct cam PHASE capture input. The result is bounded to the traced handler, its direct helpers, the identified invalidation routine, and the displayed vector entries. Polling or non-interrupt use of another capture channel remains an open software question; the ECU board/harness PHASE net also remains untraced.

No ROM, XML, XDF, or calibration data was changed. `CONTROL/WO90375.md` was not edited; WO90375 remains open.

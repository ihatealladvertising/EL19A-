# EL19A FFFFB2E2 — sub_5D2AC R4=0x03 serial trace (V1)

**Work order:** WO90047 — Trace the first sub_5D2AC caller-pointer write to FFFFB2E2  
**Executor:** `aistudio-sh705x-worker2`  
**Trace date:** 2026-12-04  
**Disposition:** RECORD_ONLY — static trace only; no physical meaning, device identity, units, EEPROM map or calibration equivalence is claimed.

## Result

The first `sub_5D2AC` call at `0x64B7C` is `R4=0x03`, `R5=0xFFFFB2E2`, with `GBR=0xFFFFB2E0`. The helper saves the caller pointer at `[R15+0]` (`0x5D2C4`), reloads it into `R1` at `0x5D3FE`, and executes `MOV.W R6,@R1` at `0x5D408`.

The stored value is the 16-bit big-endian word assembled from two SCI2 receive bytes:

```text
FFFFB2E2 = (RDR2_selector_6 << 8) | RDR2_selector_7
```

`RDR2` is the SCI2 receive data register at `0xFFFFF015`. The first iteration (selector `0x0006`) reads the high byte and saves it; the second iteration (selector `0x0007`) reads the low byte, combines it with the saved high byte, and stores the word. No ROM table, arithmetic transform or sentinel is involved.

## Call argument setup

At `0x64B60` the caller loads `GBR=0xFFFFB2E0` from `word_64BC8`. It then reaches the serial path only when both guards are clear:

```text
serial_path = (sub_22986(0x67) == 0) AND (U8[0xFFFFB5E9].bit6 == 0)
```

If either guard selects the ROM fallback at `0x64BA2`, `sub_5D2AC` is not called. For the serial path:

- `0x64B76` `stc gbr,r5` → `R5=0xFFFFB2E0`
- `0x64B7A` `add #2,r5` → `R5=0xFFFFB2E2`
- `0x64B7C` `jsr @r2` → `sub_5D2AC`
- `0x64B7E` `mov #3,r4` (delay slot) → `R4=0x03`

## Pointer preservation and use

The helper prologue saves `R8-R14` and `PR` (32 bytes) and allocates a 20-byte local frame. At `0x5D2C4` it stores the caller pointer:

```text
2F 52   mov.l r5,@r15      ; [R15+0] = 0xFFFFB2E2
```

At `0x5D2C6` it saves the selector base `(R4 & 0xFF) << 1 = 6` at `[R15+4]`. On the second iteration it reloads the pointer and performs the store:

```text
5D3FC  85 F6   mov.w @(12,r15),r0   ; high byte
5D3FE  61 F2   mov.l @r15,r1        ; R1 = 0xFFFFB2E2
5D400  66 03   mov   r0,r6
5D402  84 E5   mov.b @(5,r14),r0    ; RDR2 = 0xFFFFF015
5D404  62 0C   extu.b r0,r2
5D406  26 2B   or    r2,r6
5D408  21 61   mov.w r6,@r1         ; STORE to 0xFFFFB2E2
```

The pointer is not modified. The store is a 16-bit big-endian SH-2 store: the high byte lands at `0xFFFFB2E2` and the low byte at `0xFFFFB2E3`.

At entry the helper also reads a word at `[R15+8]` into `R11` (`0x5D2C0`), but `R11` is overwritten at `0x5D344`/`0x5D346` before any use, so this read does not affect the command-0x03 transaction.

## Helper structure and gates

The helper runs exactly two iterations (`R12=0` then `R12=1`, `cmp/ge #2` at `0x5D444`). Each iteration calls the SCI2 init helper `sub_5D79E` and the finish helper `sub_5D828`, then transmits four bytes:

| Order | Value | PC | Role |
| --- | --- | --- | --- |
| 1 | `0x03` | `0x5D314` | hard-coded wire command |
| 2 | `selector >> 8` = `0x00` | `0x5D35A` | selector high byte |
| 3 | `selector & 0xFF` | `0x5D38E` | selector low byte |
| 4 | `0xFF` | `0x5D3C2` | terminator/dummy |

Iteration 0 uses selector `0x0006`; iteration 1 uses selector `0x0007`. The receive path waits on `SSR2.RDRF` (bit 6) at `0x5D3CC`/`0x5D3DA`, reads `RDR2`, and clears `RDRF` at `0x5D40A`.

The only R4-dependent behaviour is the selector pair `(R4*2, R4*2+1)`. The wire command `0x03` is a literal, not `R4`. There is no command-0x03-specific branch inside the helper. The caller-side guards and the SCI2 polling are helper-global for all four calls.

## Write predicates and no-write alternatives

`FFFFB2E2` is written only when:

1. the caller takes the serial path (both guards clear), and
2. iteration 0's receive completes and saves the high byte, and
3. iteration 1's receive completes and passes the `0x5D3E0` re-check.

No-write alternatives:

- either guard selects the ROM fallback, so the helper is not called;
- the `0x5D3E0` re-check observes `RDRF` clear and branches to `0x5D412` before the store;
- iteration 0 never stores by design;
- the receive waits are blocking with no timeout, so a missing response hangs rather than returning a no-write result.

## Byte validation

The pinned ROM and the pinned annotated listing agree on every emitted byte in the traced intervals.

| Interval | Listing entries | Emitted bytes | Mismatches | Bytes SHA-256 |
| --- | ---: | ---: | ---: | --- |
| callsite `[0x64B5C,0x64BC8)` | 54 | 108 | 0 | `c04335168043757e565da3a2a485450e09d2f9d6ac11af053535d1ac6d512d05` |
| helper `[0x5D2AC,0x5D460)` | 218 | 436 | 0 | `909cfbd4bb343cac045cd963eb751d03c0e0e0df83b5f023ab630f5758d494f5` |
| SCI2 init `[0x5D79E,0x5D828)` | 69 | 138 | 0 | `e8eb65844e7bfc1009afee5551f00510c259af6c46b70c288e900e60f5d09ccd` |
| SCI2 finish `[0x5D828,0x5D850)` | 20 | 40 | 0 | `e323edd64673a33bfc77c7ec784325e7d255d27d18db87dabc26976f28903f43` |

Total mismatches: **0**.

## Evidence pins

- Target ROM: `VERSA f501.bin`, 1,048,576 bytes, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`, MD5 `46991697c502052752a2cabcb84c9e27`.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, 27,045,080 bytes, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`, MD5 `99635224d16ab7705445e27bf233e549`. The SHA-256 matches the WO90047 pin. The listing was extracted from the tracked `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` container.
- Parent fallback: `EVIDENCE/M4R_MR18_FAMILY_FOLLOWUP/EL19A_FFFFB2E2_SUB64B5C_FALLBACK_TRACE_V1.md`.
- Corrected xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv`.

## Boundaries

- No runtime execution or device emulation was performed; the transmit/receive sequence is a static reconstruction.
- The external device protocol, device identity, physical meaning, units and scheduling cadence are not inferred.
- Only the first call (`R4=0x03`, `R5=0xFFFFB2E2`) is traced; the other three calls (`0x7B`, `0x04`, `0x7C`) are out of scope.
- No EEPROM parameter map or calibration equivalence is claimed.

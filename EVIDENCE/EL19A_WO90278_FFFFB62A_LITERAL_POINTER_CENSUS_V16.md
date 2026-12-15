# EL19A WO90278 — FFFFB62A literal-pointer census (V16)

**Status:** ADDITIVE RECORD_ONLY continuation; WO90278 remains **IN_PROGRESS**.
**Target:** `VERSA f501.bin` · SH705822N · FID `8CMCKRN5`
**ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`
**ROM size:** 1,048,576 bytes
**Pinned LST SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`
**Execution:** RECORD_ONLY. No ROM/LST/A2L/XML/workbook/Findings/tool source changed.

## 1. Raw-ROM longword literal scan

The hash-pinned ROM was scanned for big-endian 32-bit literal occurrences of the relevant addresses:

| Address literal | ROM occurrences |
|---|---|
| `0xFFFFB62A` | none |
| `0xFFFFB61C` | one at ROM offset `0x13B20` |
| `0xFFFF8641` | none |
| `0xFFFFED0A` | none |
| `0xFFFFED00` | none |

The sole `0xFFFFB61C` literal is consistent with the ISR's base-pointer-plus-`0x0E` access to `FFFFB62A`. No standalone literal pointer to the counter address exists in the pinned ROM.

## 2. Interpretation boundary

This raw literal scan supports the V6 corrected-xref result: the visible target-ROM CPU accesses to `FFFFB62A` are the ATU31 ISR read/increment/reset sequence, not a separately encoded direct-address initializer.

It does **not** exclude:
- computed pointer arithmetic or table-driven aliases;
- DMA/peripheral writes whose destination is formed at runtime;
- loader-side initialization before entry to this ROM;
- retained-RAM state across a reset mode that does not clear the relevant RAM.

No initial counter value is inferred.

## 3. First-use disposition

The initial UWORD at `FFFFB62A` remains **unresolved**. ATU31 priority 6 and the Path B wait-loop polarity are established by V12–V14; the handshake bit is set only when the incremented UWORD equals ten. The ROM and corrected xref do not establish the value presented to the first ISR invocation.

**Next evidence needed:** a matching loader image, reset-entry RAM capture, or concrete DMA/computed-alias trace that covers `FFFFB62A`. Without one, preserve the first-use value as unknown and do not claim a fixed interrupt count or elapsed time.

WO90278 remains **IN_PROGRESS / RECORD_ONLY**. No selector maximum, physical units, sensor identity, actuator role, or calibration semantics are promoted.

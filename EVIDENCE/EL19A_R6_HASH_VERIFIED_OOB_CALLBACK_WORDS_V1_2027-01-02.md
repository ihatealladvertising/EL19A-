# EL19A R6 hash-verified out-of-table callback words V1

**Date:** 2027-01-02  
**Target file recovered from Library:** `VERSA f501.bin`  
**Size:** 1,048,576 bytes (0x100000)  
**MD5:** `46991697c502052752a2cabcb84c9e27`  
**SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** exact target-image bytes confirmed; interpretation limited to the static JSR operands below.

## Verified raw words

The file was materialized from the Library's `VERSA f501.bin` object and its MD5/SHA-256 independently matched the project target hashes before reading. The file has 1 MiB and the following offsets contain four 0xFF bytes each (big-endian dword `0xFFFFFFFF`):

| Effective read address | Bytes | Dword | Static use |
|---:|---|---:|---|
| `0x657C` | `FF FF FF FF` | `0xFFFFFFFF` | `sub_36A6` / R6 JSR at `0x3718`, selector `0xFF`, field +16 |
| `0x6580` | `FF FF FF FF` | `0xFFFFFFFF` | `sub_36A6` / R6 JSR at `0x384C`, selector `0xFF`, field +20; also `sub_3B90` / R6 JSR at `0x3CCA`, context selector `0xFF`, field +20 |
| `0x17BA8` | `FF FF FF FF` | `0xFFFFFFFF` | `loc_B4C44` / R6 JSR at `0xB4CB6`, selector `0xFF`, descriptor field +16 |
| `0x17BAC` | `FF FF FF FF` | `0xFFFFFFFF` | `loc_B4C44` / R6 JSR at `0xB4DE2`, selector `0xFF`, descriptor field +20 |

These values are the raw ROM contents at the exact effective addresses, not inferred from table stride or neighbouring code.

## Static callsite consequences

- `0x3718`: the local zero test does not suppress `R6=0xFFFFFFFF`; the call instruction receives that invalid/OOB pointer value.
- `0x384C`: there is no local null test; the call instruction receives `R6=0xFFFFFFFF` for selector FF.
- `0x3CCA`: the local zero test does not suppress `R6=0xFFFFFFFF`; this applies to first-level context 0/1 when the parser selector byte is FF. For first-level context FF, the selector is instead read from RAM `FFFF861D`, whose full value remains unresolved.
- `0xB4CB6`: the local null test does not suppress `R6=0xFFFFFFFF`; the call instruction receives that invalid/OOB pointer value for selector FF.
- `0xB4DE2`: no local null test; the call instruction receives `R6=0xFFFFFFFF` for selector FF.

The raw value is not an in-table descriptor target and does not establish a valid function or code entry. It is also not a zero/null pointer, so a `tst`/branch-on-zero guard does not protect the call. This static analysis does not assert whether the SH7058 fetches, faults, traps, wraps, or otherwise handles a JSR through `0xFFFFFFFF`; that is beyond the evidence established here. Nor does the word read alone prove that all gating conditions permit execution at runtime.

## Reconciliation boundary

The generated call graph remains Batch 14: 6,443 resolved edges; 119 unresolved observations (11 R6 + 108 non-R6); 2,068 summary rows; 1,878 function-index rows; 7,851 nodes; 10,722 typed relationships. This note adds source-image-confirmed invalid target values only; no generated graph, unresolved register, summary, nodes or typed relationships were changed.

No ROM bytes were edited. No calibration, XML/XDF/A2L, ECU state, hardware or tool configuration was changed.

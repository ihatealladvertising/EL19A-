# EL19A Master Function Atlas — callback-table ownership reconciliation

**Date:** 2027-01-02  
**Work order:** WO90394 — additive, read-only evidence reconciliation  
**Target:** Nissan VERSA f501.bin / FID `8CMCKRN5` / SH7058–SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** `TARGET_PROVEN_TABLE_OWNERSHIP`; no ROM, calibration, XML/XDF, tooling, ECU or hardware change.

## Question

The function-boundary audit established that `0x219C4` contains a ROM longword pointing to `loc_AE670`, but left the table owner/selector unresolved. This note reconciles that open item against earlier target-pinned work.

## Evidence

1. `CONTROL/WO65030.md` closes the earlier claim that `0x219C0` begins a separate 41-entry pointer vector. It is the suffix of the already-established 122-entry big-endian longword callback table beginning at `0x2187C`, owned by `sub_20DCE`. The suffix begins at zero-based slot 81.
2. `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` identifies `sub_20DCE` as the periodic state routine entered by `INT_TRAPA62`; it iterates 122 function pointers from `0x2187C` in the loop at `0x2120C–0x21218`. It explicitly identifies the longword at `0x219C4` as `0x000AE670`, table entry 83 (zero-based index 82).
3. `EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md` independently records the same 122-entry table, entry address and index, and the called worker's state path.
4. `EVIDENCE/EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_01_2027-01-02.md` establishes the local target boundary of `loc_AE670` as `[0xAE670,0xAE6D6)` and reassigns its 14 BSR call sites from the preceding setup routine. Its earlier statement that the table owner was unresolved is superseded by the evidence above.

## Address arithmetic and ruling

- Table base: `0x2187C`.
- Entry word: `0x219C4`.
- Offset: `0x219C4 - 0x2187C = 0x148 = 82 × 4`.
- Therefore the pointer is zero-based slot 82 / one-based entry 83.
- Stored target: `0x000AE670` → `loc_AE670`.
- The owning scheduler is `sub_20DCE`; its caller is `INT_TRAPA62`. The table is the 122-entry periodic callback table, not a separate 41-entry dispatcher. The `0x219C0` suffix begins at slot 81; `0x219C4` is the next word, slot 82.

**Result:** table ownership and callback index for `loc_AE670` are closed at high confidence from target-side evidence. The existing function-index ID `FN_0AE670` and local extent are retained. The 14 outgoing calls remain owned by `loc_AE670`.

## Scope limits and separate open items

- This closes table ownership/reachability for entry 83 only. It does not assert that all 122 callback targets have been integrated as function nodes/edges in the Master Function graph.
- The existing `VECTOR_02187C` node / `I277` edge in the old ISR-dispatch map occupies the same address as the proven callback-table base/entry 0. That source-role collision is retained for separate adjudication; this note does not silently delete or reclassify the old vector-map evidence.
- The separate pointer `0x217F4 → loc_36814` remains unresolved as to its owning selector/table. It is not the `0x219C0` callback-table suffix.
- No VVT/VTC physical actuator meaning, solenoid assignment, pin routing, callback wall-clock cadence or hardware endpoint is inferred from this table-owner result.

## Master Atlas delta

The Master Function Atlas now adds a typed callback-table node and three target-proven relationships: `sub_20DCE` iterates the table; the table contains the `0x219C4` entry word; and that entry word targets `FN_0AE670`. Existing node/function notes are amended so the obsolete unresolved-owner wording is no longer treated as current.

### Source identities

- `CONTROL/WO65030.md` — blob `07430656a449b69d5e8d419b2e7e46e751ced2c5`.
- `EVIDENCE/EL19A_CHANNEL7_BFR7B_STATE_PATH_TRACE_2026-12-25.md` — blob `e922a4ab2e30bc83d336df53ec919e812cd54779`.
- `EVIDENCE/EL19A_350Z_INTAKE_CAM_MAP_CORRELATION_2026-12-25.md` — blob `1aab0bc99964c14e1de1e203088b8d60bd7ed8c5`.
- `EVIDENCE/EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_01_2027-01-02.md` — blob `47ad5a29332a907221194162e1642d03ee5cf28e`.


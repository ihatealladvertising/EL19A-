# EL19A Master Function Atlas — ATU31 callback-table ownership reconciliation

**Date:** 2027-01-02  
**Work order:** WO90394 — additive, read-only evidence reconciliation  
**Target:** Nissan VERSA f501.bin / FID `8CMCKRN5` / SH7058–SH705822N  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Disposition:** `TARGET_PROVEN_TABLE_OWNERSHIP`; no ROM, calibration, XML/XDF, tooling, ECU or hardware change.

## Question

The boundary audit established that the ROM longword at `0x217F4` points to `loc_36814`, but left its selector/table owner unresolved. Existing scheduler evidence shows that this address is inside the 62-entry ATU31 callback group.

## Evidence

1. `CONTROL/WO65021.md` confirms six callback tables dispatched by `sub_209A6`, including the 62-entry big-endian longword table at `0x21760`. Its documented byte range is `0x21760–0x21857` inclusive, i.e. extent `[0x21760,0x21858)`.
2. `EVIDENCE/EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md` establishes `sub_209A6` as the dispatcher called from `INT_ATU31_IMI3A`; it documents the 62-entry group loop at `0x20C4C–0x20C64`, loading callback pointers from `off_21760` and calling them through the loop. The 62-entry group is status-gated; the presence of an entry does not mean it executes on every interrupt.
3. `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md` reconfirms the `INT_ATU31_IMI3A → sub_209A6` call on every serviced handler path and the group-specific callback model. It keeps hardware-source enable/period and real vehicle execution outside the static proof.
4. `EVIDENCE/WO65120_isr_dispatch_map.tsv` records the exact target-side longword at `0x217F4` as `0x00036814` → `loc_36814`. The older row's generic text calls it a “vector entry”; that classification is inconsistent with the address's independently established membership in `off_21760` and is retained only as a source-role conflict.
5. `EVIDENCE/EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_02_2027-01-02.md` establishes the local entry boundary `loc_36814 = [0x36814,0x369A6)`, the two outgoing call sites at `0x36838` and `0x368DE`, and the pointer literal at `0x217F4`. Its earlier unresolved-owner statement is superseded by this reconciliation.

## Address arithmetic and ruling

- Table base: `0x21760`.
- Table size: 62 consecutive big-endian longwords = 248 bytes = `0xF8`; end-exclusive address: `0x21858`.
- Entry word: `0x217F4`.
- Offset: `0x217F4 - 0x21760 = 0x94 = 37 × 4`.
- Therefore the pointer is zero-based slot 37 / one-based entry 38.
- Stored target: `0x00036814` → `loc_36814`.
- Owner: `sub_209A6`, called from `INT_ATU31_IMI3A`; the 62-entry group is selected under the scheduler's FFFF8641 status gates.

**Result:** table ownership and callback index for `loc_36814` are closed at high confidence from target-side code/table evidence. The existing function-index ID `FN_036814` and local extent are retained. The two outgoing calls remain assigned to `loc_36814`.

## Scope limits and separate open items

- This proves the scheduler/table owner and the entry index for `0x217F4`; it does not prove that entry 38 runs on every ATU31 interrupt, nor its real-world execution frequency.
- It does not assign a physical sensor, actuator, VVT/VTC role, pin, or hardware output to `loc_36814`.
- The old `VECTOR_0217F4` node / `I243` edge at the same address is retained as an index-derived source-role conflict. The proven callback-table membership means that edge must not be read as proof of a separate CPU-vector execution path without additional evidence.
- This 62-entry ATU31 table is distinct from the 122-entry `sub_20DCE` callback table at `0x2187C`. Do not merge their indexes, loop gates or timing assumptions.
- Remaining global census, other callback populations, indirect-call and physical endpoint gaps remain outside this bounded correction.

## Master Atlas delta

The Master Function Atlas adds typed node `CALLBACK_TABLE_021760` and three target-proven relationships: `sub_209A6` dispatches the table; the table contains entry word `0x217F4`; and that entry word targets `FN_036814`. The node/function notes are amended so the obsolete unresolved-owner wording is no longer current.

### Source identities

- `CONTROL/WO65021.md` — blob `2e06680791501d8878be377fbb99767572d33c4d`.
- `EVIDENCE/EL19A_PATH_B_ATU31_FIRST_SLOT41_GATE_AUDIT_V1_2027-01-01.md` — blob `9f0ceee89ecf4a4193d41b23cf60b3dd7f435177`.
- `EVIDENCE/EL19A_PATH_B_ATU31_STATIC_LANE_M1_M6_V1_2027-01-02.md` — blob `8942797c636ff5efbd9c172690348dfa28662208`.
- `EVIDENCE/WO65120_isr_dispatch_map.tsv` — blob `c98819a2bdf434224706affa479493c723d83b0d`.
- `EVIDENCE/EL19A_FUNCTION_BOUNDARY_ADJUDICATION_BATCH_02_2027-01-02.md` — blob `f55f626babfac406754f675a553bc3f1bf12aeaa`.


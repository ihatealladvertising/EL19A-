# EM43A Post-Tune Readback Inventory — 2026-12-02

## Search scope
- Repository tree (all files) searched by name for `*EM43A*`, `*OsirisROM*`, `*readback*`, `*post*tune*`, `*live*`, `*save*`, `*snapshot*`, `*project*`, and by extension for `.bin/.dat/.rom/.romdata/.s19/.hex/.ols/.a2l`.
- Searched directories: `EVIDENCE/`, `EVIDENCE/osiris/`, entire repo.
- Search date: 2026-12-02.

## Candidate artifacts located
| File | Size | SHA-256 | Classification |
|---|---|---|---|
| `EVIDENCE/osiris/EM43A.OsirisROM` | 1,049,801 B | `651ef3357032807c484b23fdbaab47a868cfc23462b5794093b0c457b5a0b7d5` | RESIDENT_EXTENSION_BASELINE_CANDIDATE (lifecycle unresolved) |
| `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM` | 1,048,838 B | `08edbbe5a00939e50db745380c0dba86a58bc0ba8dc9c626efa78f7dc0efc4a9` | STOCK_REFERENCE |
| `EVIDENCE/osiris/EM43A.OsirisROM.romdata.bin` | 1,048,576 B | `a5df3efd5425442362184664be3daeb107d66509bd4b6a3019d0127270b361ca` | RESIDENT_EXTENSION_BASELINE_CANDIDATE decoded ROMData |
| `EVIDENCE/osiris/EM43A Back To Stock.OsirisROM.romdata.bin` | 1,048,576 B | `cabefd4be7cf13cfb8c81753cee830e0713a156d39487e3ab11f2636b885692c` | STOCK_REFERENCE decoded ROMData |
| `EVIDENCE/EM43A.OsirisROM` (top-level) | — | `651ef335...` (identical container) | DUPLICATE of osiris copy |
| `EVIDENCE/EM43A Back To Stock.OsirisROM` (top-level) | — | `08edbbe5...` (identical container) | DUPLICATE of osiris copy |

## Lifecycle stage availability
- LIVE_RAM_SNAPSHOT: none found
- LOCAL_PROJECT_SAVE: none found
- POST_COMMIT_READBACK: none found
- PARTIAL_OR_UNKNOWN: none found

## Result
**NO_POST_TUNE_READBACK_AVAILABLE**

No distinct post-tune/live/committed EM43A artifact exists in the searched scope. The only EM43A images are the resident-extension baseline candidate and the stock reference, already characterized by WO70112.

## Acquisition contract (for future user-supplied samples)
1. Pre-commit live RAM snapshot: full calibration mirror/page or documented memory region, captured while live edits present and before NVM commit.
2. Post-commit NVM readback: fresh full flash/ROM readback after explicit Program/Flash/Commit.
3. Host project Save artifact: exact locally saved/exported Osiris/project file for that edit session.

For each acquisition require: vehicle/ECU/ROM identity and hardware/software version; host app/editor/flasher version and exact operation; date/time and whether live/local-save/post-commit; full/partial coverage and address mapping; page/bank selection or mirror mapping; container/decryption/export settings and original unmodified file; SHA-256 of original and decoded image; note of edits performed and whether/when commit was pressed.

No live capture, ECU connection, read, write or programming is authorized by this WO.
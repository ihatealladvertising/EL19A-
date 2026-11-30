# Reader Trace v0.2 Implementation Supplement — Typed SH-2 Memory Provenance

**Status:** Implemented under WO90001; synthetic regression verified 2026-11-30  
**Scope:** Additive per-path data-access events emitted by the existing shared SH-2 processor. This supplement does not revise the original v0.2 contract's address model or physical-semantics boundaries.

## 1. Supported memory instruction families

The processor emits typed events for these explicitly decoded forms:

| SH-2 form | Direction | Widths | Address mode |
|---|---|---:|---|
| `MOV.B/W/L @Rm,Rn` | read | 1/2/4 | register indirect |
| `MOV.B/W/L @Rm+,Rn` | read | 1/2/4 | post-increment |
| `MOV.B/W/L Rm,@Rn` | write | 1/2/4 | register indirect |
| `MOV.B/W/L Rm,@-Rn` | write | 1/2/4 | pre-decrement |
| `MOV.B/W/L @(R0,Rm),Rn` | read | 1/2/4 | indexed |
| `MOV.B/W/L Rm,@(R0,Rn)` | write | 1/2/4 | indexed |
| `MOV.L @(disp,Rm),Rn` | read | 4 | displaced |
| `MOV.L Rm,@(disp,Rn)` | write | 4 | displaced |
| `MOV.B/W R0,@(disp,Rm)` | write | 1/2 | displaced |
| `MOV.B/W @(disp,Rm),R0` | read | 1/2 | displaced |
| `MOV.B/W/L R0,@(disp,GBR)` | write | 1/2/4 | GBR-relative |
| `MOV.B/W/L @(disp,GBR),R0` | read | 1/2/4 | GBR-relative |

Only these explicitly recognized patterns are added. All other opcodes remain governed by the existing processor support classifier and unresolved-boundary behavior.

## 2. Event contract

Each entry in `cfg.call_site_states[].memory_events[]` and the exact attached `call_state.cfg_call_site_states[].memory_events[]` includes:

- instruction identity: `event_id`, PC, opcode word and mnemonic;
- direction and storage width; byte/word reads record signed extension;
- addressing mode, base/index/source/destination registers and scaled displacement;
- known base/index values, computed `effective_data_ea` or a symbolic `address_expression`;
- source register value and origin for stores, with width mask;
- post-increment/pre-decrement update status;
- path-variant identity when attached to a call path.

The processor does **not** read bytes from an assumed RAM image. A load marks its destination value unknown with an instruction-attributed origin. A store records the source register value/origin at that instruction; it does not establish that the destination is a calibration object or that the store is caused by a helper return.

## 3. Address-domain separation

`effective_data_ea` is an SH-2 data-space arithmetic candidate only. The event schema fixes:

- `address_space = SH2_DATA_EA_CANDIDATE`;
- `memory_classification = unclassified_data_memory`;
- `ram_ea = null`, `rom_ea = null`, `file_offset = null`.

A numerically computed address may still point into RAM, ROM-mapped data, an I/O register or another data region. No mapping is inferred here. GBR-relative events remain symbolic because this tracker does not establish a numeric GBR base in the memory-event model. An unknown base/index also yields a symbolic address and no effective EA.

For byte/word loads, the record states the SH-2 sign-extension operation. Store values are retained as the source register value plus a width mask; the memory contents are not synthesized.

## 4. Path propagation and limitations

Memory events are carried with each bounded CFG worklist state, retained separately at branch joins, and replayed with the already decoded block instructions for each call-site path variant. Thus two paths reaching the same call can retain different access histories without unioning their events.

The following remain explicit boundaries or deferred work:

- no whole-program memory image, alias analysis, loop fixpoint or interprocedural walk;
- no helper-return-to-store causal taint in this WO;
- no promotion of a nearby store to a lookup result;
- no target RAM/ROM map or file-offset conversion;
- no inference of table extent, axes, calibration meaning, units or scale;
- pre/post increment/decrement same-register alias cases are marked unresolved rather than guessed;
- unsupported instructions and unresolved path boundaries remain governed by the bounded CFG contract.

## 5. Synthetic verification

The regression fixtures cover:

1. direct signed byte load, sourced word store and displaced long load;
2. indexed long read and symbolic GBR-relative word read;
3. post-increment and pre-decrement pointer updates;
4. two branch paths converging on one JSR, retaining separate read and write histories;
5. exact path variant IDs and strict separation of data EA from RAM EA, ROM EA and file offset.

These tests establish processor-model behavior on synthetic instruction sequences only. They do not substitute for the unavailable hash-pinned EL19A F501 production run.

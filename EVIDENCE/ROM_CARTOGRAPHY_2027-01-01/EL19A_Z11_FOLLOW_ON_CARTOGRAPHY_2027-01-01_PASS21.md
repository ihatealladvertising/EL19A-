# EL19A Z11 Follow-On Cartography - 2027-01-01 Pass 21

**Scope:** Read-only static cartography of the ROM zone `0x05F330-0x05FA6F`, continuing the `2027-01-01` pass. This increment maps `sub_5F330` through `sub_5F86C`, including trailing restores, padding, embedded/far pools, the `INT_ATU31_IMI3B` interrupt entry, and the `loc_5F81E` dispatcher/trampoline. The next confirmed entry is `0x05FA70` (`sub_5FA70`). No ROM, calibration, XML/XDF, A2L, tool, Findings, workbook, or work-order changes.

**Disposition:** RECORD_ONLY.

## Evidence basis and pins

- Target ROM: `VERSA f501.bin`, FID `8CMCKRN5`, SH7058 / SH705822N.
- Annotated listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`.
- `RTS` on SH-2 has no delay slot. Instructions after `RTS` are unreachable unless a branch or literal reference targets them.
- Companion register: `EL19A_Z11_FOLLOW_ON_CARTOGRAPHY_2027-01-01_PASS21.tsv`.
- Reference check: `0x05F330` is the next entry after Pass 20; `sub_5F330` and `sub_5F39C` share pool `0x05F3CA-0x05F403`; `sub_5F518` and `sub_5F5A8` share pool `0x05F660-0x05F69B`; `loc_5F70E` and `loc_5F81E` share pool `0x05F858-0x05F86B`; `sub_5F86C` has pool `0x05FA52-0x05FA6F`; and `0x05FA70` is the next entry. The check is static and limited to the supplied listing.

## Executive summary

`0x05F330-0x05FA6F` contains 9 entries: `sub_5F330`, `sub_5F39C`, `sub_5F478`, `sub_5F518`, `sub_5F5A8`, `loc_5F70E`, `INT_ATU31_IMI3B`, `loc_5F81E`, and `sub_5F86C`. The region also includes trailing r13/GBR restores, NOP padding, shared pools, an interrupt RTE, and a dispatcher/trampoline with no RTS. The next confirmed entry is `0x05FA70`.

- `0x05F330-0x05F399` / `0x05F39A-0x05F39B`: `sub_5F330` with NOP padding; shared pool `0x05F3CA-0x05F403`.
- `0x05F39C-0x05F475` / `0x05F476-0x05F477`: `sub_5F39C` with trailing r13 restore; shared pool `0x05F3CA-0x05F403`.
- `0x05F478-0x05F511` / `0x05F512-0x05F513`: `sub_5F478` with NOP padding; pool `0x05F514-0x05F517`.
- `0x05F518-0x05F5A5` / `0x05F5A6-0x05F5A7`: `sub_5F518` with NOP padding; shared pool `0x05F660-0x05F69B`.
- `0x05F5A8-0x05F70B` / `0x05F70C-0x05F70D`: `sub_5F5A8` with unreachable GBR restore; shared pool `0x05F660-0x05F69B`.
- `0x05F70E-0x05F763` / `0x05F764-0x05F765`: `loc_5F70E` with NOP padding; shared pool `0x05F858-0x05F86B`.
- `0x05F766-0x05F80F` / `0x05F810-0x05F811`: `INT_ATU31_IMI3B` with NOP padding; pool `0x05F812-0x05F81D`.
- `0x05F81E-0x05F857`: `loc_5F81E` dispatcher/trampoline with no RTS; shared pool `0x05F858-0x05F86B`.
- `0x05F86C-0x05FA4F` / `0x05FA50-0x05FA51`: `sub_5F86C` with NOP padding; pool `0x05FA52-0x05FA6F`.

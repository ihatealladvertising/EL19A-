# WO90228 — 0x0ECEE RPM query and threshold-band follow-through (bounded)

Date: 2026-12-09  
Parent: `CONTROL/WO90228.md` — remains IN_PROGRESS  
Target: `VERSA f501.bin` / FID `8CMCKRN5` / SH7058 / big-endian / 1 MiB  
ROM SHA-256: `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
Pinned annotated LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`

## Scope / reuse

This trace follows the single V6 43-root-register entry for ROM table `0x0ECEE` at `sub_77608@0x77F70`, from its exact query source through the first threshold classifier and its status-code write. It does not repeat the broader curve catalogue or the RPM producer trace.

Reuse:
- WO90228 V24 / Action C and WO90260 establish `U8[FFFF85A4] = min(U16[FFFF8596] >> 8, 0xFF)`, a 50 RPM/count RPM snapshot byte. No producer work is repeated.
- WO90261 establishes `U16[FFFF8494]` as the rolling snapshot of `U16[FFFF8496]`; it does not establish physical Load/airflow units. Keep the comparison input raw.
- WO90232 V19 query census remains a separate parent task; this is a targeted WO90228 root follow-through, not a V19 census update.
- WO90247 remains user-retired/blocked and is not involved.

## 1. Query source, arithmetic and call

The pinned V6 register records one callsite for `0x0ECEE`: `0x77F70` in `sub_77608`. Target LST confirms the effective source and formula:

- `0x77642` loads R11 with `FFFF2150`; independently, `0x7764E` loads R8 with immediate zero (SH-2 opcode `mov #0,r8`; IDA names the immediate `IVECT1`).
- `0x77F32` loads R14 with `FFFF859C`.
- `0x77F36 mov.b @(8,R14),R0` reads `U8[FFFF859C+8] = U8[FFFF85A4]`; `0x77F38` zero-extends it.
- `0x77F3C` subtracts 8. `cmp/pz` at `0x77F3E` and the branch at `0x77F40` implement a floor at zero; negative values take the branch whose delay slot `0x77F44` sets R2=0, while nonnegative values subtract 8 from R6 at `0x77F5A`.
- `0x77F60 shll R2` doubles the floored value. `0x77F64 cmp/hi R9,R2` compares against the zero-extended 0xFF in R9. The `BF/S` at `0x77F66` plus delay slot `0x77F68 mov R2,R14` preserves values <=255; values >255 take `0x77F6A mov R9,R14`. Therefore the exact query is:

  `q = min(2 * max(U8[FFFF85A4] - 8, 0), 255)`

- `0x77F6C` loads table base `0x0ECEE`, `0x77F6E` loads helper `sub_22E10`; `0x77F70` calls it and delay slot `0x77F72` zero-extends R14 into R5 before helper execution.

Given the proven `FFFF85A4` factor of 50 RPM/count, the unsaturated query coordinate is `q = 2*(RPM/50 - 8)`; for the helper's 16-point implicit grid `q=0,16,...,240`, the inverse presentation is `RPM = 400 + 25*q`. This is consistent with the existing provisional engine-speed-indexed threshold classification. It supports the query-axis coordinate only; it does not assign physical meaning to the table output.

## 2. Sibling curves and first consequential use

The same routine evaluates four additional 16-point UBYTE curves with the same R14 query:
- `0x0ECEE` at `0x77F70`, captured into R13 in the following call's delay slot `0x77F7A`;
- `0x0ECFE` at `0x77F78`, captured into R12 in the following call's delay slot `0x77F82`;
- `0x0ED0E` at `0x77F80`, captured into R11 in the following call's delay slot `0x77F8C`;
- `0x0ED1E` at `0x77F8A`, captured into R6 in the delay slot `0x77F98` after the next comparison. This ordering follows from SH-2 JSR delay-slot execution: each capture records the result of the preceding lookup.

The target then reads UWORD `FFFF8494`:
- `0x77F88` loads R14=`FFFF8494`;
- `0x77F8E mov.w @R14,R2` reads the full word;
- `0x77F90 extu.w R2,R2` zero-extends, and `0x77F92 shlr8 R2` forms `U8(U16[FFFF8494] >> 8)`.

This high-byte value is compared with the four curve outputs in the classifier at `0x77F94–0x7802A`. Branches assign a categorical byte value from 0 to 4. Critically, the comparison result is not sent as a pulsewidth, timer compare, spark command or vehicle-speed command; it is a status/band code.

## 3. Exact output effective address and semantic boundary

The classifier writes each category through `mov.b R5,@(R0,R8)` / `mov.b R2,@(R0,R8)`, with the offset loaded from `word_77FCA` / `word_7815C` = `0x01FA`. R8 was explicitly set to zero at `0x7764E` and is not re-established to a FFFF RAM base in the inspected path. The effective write is therefore **absolute address `0x000001FA`**, with category values 0–4 at `0x77F9E`, `0x77FAC`, `0x77FBA`, `0x78020` or `0x7802A`.

Do not conflate this address with the separate `FFFF2150+0x1FA = FFFF234A` fields used by other routines (e.g. the independently based reads at `0x7AB28/0x7AB4E)); those have an explicit R3=`FFFF2150` base and are not this store. The actual memory/peripheral role of absolute `0x000001FA` is not established by this trace. No physical sink or actuator designation is made.

The routine subsequently continues into other state/monitor checks, including AN27-derived query paths, but no edge from this specific category byte to a hardware rev-cut, VSL, ignition timer, throttle or VTC output is established here. A full global indexed/callback consumer census for address `0x000001FA` is outside this bounded follow-through.

## 4. Denominator and disposition

- V6 43-root register: one listed `0x0ECEE` call, `0x77F70`.
- Pinned-listing verification: table base literal `off_78008 -> 0x0ECEE`; call at `0x77F70`; enclosing routine's base setup, query arithmetic, delay slots, four sibling comparisons and category-store paths inspected.
- `U8[FFFF85A4]` source is RPM-derived (50 RPM/count) by independent V24/WO90260 target evidence; `U16[FFFF8494]` remains a raw rolling query input under WO90261.
- The trace identifies an RPM-indexed threshold/band-classification contribution. It does not prove that the result is a rev-limiter threshold, VSL function, or physical actuator signal. It does not close the entire 43-root cohort or WO90228's independent VSL feature boundary.
- No XML, ROM, LST, A2L, V19, scanner/tooling, manifest, Findings, closed WO, or WO90247 change.

**Disposition:** `0x0ECEE` — **RPM query confirmed; first consequential consumer is a four-boundary status classifier writing category 0–4 to absolute `0x000001FA`; low-address storage role and any physical-control connection remain unresolved.** Keep WO90228 IN_PROGRESS.

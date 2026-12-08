# WO90228 V16 — 0x0F256 Effective-Address Resolution and Diagnostic-Path Boundary

**Date:** 2026-12-08  
**Work order:** WO90228 (IN_PROGRESS; this is a bounded checkpoint, not a closeout)  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`

## Result

V13's effective-address attribution for the three downstream indexed stores in `sub_A8736` is incorrect. The pinned target listing shows that `r11` remains `0xFFFF2150` throughout the relevant path. The `0xFFFF1054` pointer is loaded into `r7`, not `r11`, and is used for the coefficient read at `0xA8AF6` (`U8[0xFFFF13E6]`).

Consequently, the three stores resolve as:

| PC | Instruction / offset | Effective address | Operation |
|---|---|---|---|
| `0xA8B28` | `mov.b r6,@(r0,r11)`; `r0=0x7DC` | `0xFFFF292C` | Store bounded lookup-derived byte |
| `0xA8B3C` | `mov.w r5,@(r0,r11)`; `r0=0x8DC` | `0xFFFF2A2C` | Store saturated UWORD accumulator |
| `0xA8B60` | `mov.b r6,@(r0,r11)`; `r0=0x162` | `0xFFFF22B2` | Store bounded byte in branch delay slot |

The V13 attributions `0xFFFF1830`, `0xFFFF1930`, and `0xFFFF11B6` are withdrawn for these three instructions. In particular, the old `FFFF1830` attribution contradicted the independent zero-writer evidence in WO65493/WO65505. Those older no-writer conclusions apply to `FFFF1830`; they must not be transferred to the corrected addresses above.

## Register proof and local data flow

The exact listing sequence is decisive:

1. At `0xA8A34`, `mov.l off_A8BA8,r11` loads `r11=0xFFFF2150`.
2. At `0xA8AEA`, `mov.l off_A8BAC,r7` loads `r7=0xFFFF1054`. At `0xA8AF6`, the code reads `U8[r7+0x392] = U8[0xFFFF13E6]`. This is the coefficient input; it is not the base for the later `@(r0,r11)` stores.
3. No intervening instruction writes `r11` before `0xA8B60). The next reload of `r11=0xFFFF2150` is at `0xA8D98`.
4. At `0xA8B22`, `r0=0x7DC`; `0xA8B28` stores to `FFFF2150+0x7DC = FFFF292C`.
5. At `0xA8B2C`, `r0=0x8DC`; `0xA8B2E` reads the prior UWORD at `FFFF2A2C`. The code adds the newly bounded value, saturates the sum, and writes the updated UWORD back at `0xA8B3C`. This is a persistent local accumulator.
6. At `0xA8B3E–0xA8B40`, the routine reads `U8[FFFF2150+0x974] = U8[FFFF2AC4]`. On the qualifying branch it calls `sub_21AC0`, bounds the returned byte, and writes it to `FFFF22B2` at `0xA8B60` (the delay slot of the branch at `0xA8B5E`). On the alternate branch, `0xA8BCC` writes the `0xFF` sentinel to the same `FFFF22B2` field.
7. Later in the same routine, `0xA8C28` reads `U8[FFFF22B2]` and `0xA8C2C` copies that state byte to `FFFF2150+0x152 = FFFF22A2`. The alternate state path initializes these fields to sentinel values.

The first table lookup remains as previously established: `U8[FFFF8531]` (OBD PID 0x0D representation, 2 km/h/count) is multiplied by four and saturated before the `0x0F256` / `sub_22E10` lookup at `0xA8AC4`. The raw lookup index therefore advances in 8 km/h increments on that diagnostic representation, subject to the helper's clamp. The return is stored as a shadow byte at `FFFF2AC0` (`0xA8ACE`) and remains live in `r4` for the local arithmetic path; the stored shadow's independent external readers are not established here.

## Functional boundary

The corrected path demonstrates a VSS-conditioned lookup feeding internal diagnostic/qualification state: a bounded intermediate at `FFFF292C`, a persistent UWORD accumulator at `FFFF2A2C`, and a bounded/sentinel state byte at `FFFF22B2`, later consumed locally and mirrored to `FFFF22A2`.

The DTC crosswalk independently records `sub_A8736@0xA8CF2 -> sub_71F74` for DTC slot 150 / P0128 (and a corresponding clear path at `0xA8D68`). This places the routine in a diagnostic path. It does **not** prove that `0x0F256` directly commands a road-speed limiter, engine cut, injector suppression, or another physical actuator. No such terminal VSL endpoint is established by this trace.

The whole-program reader/consumer coverage for `FFFF292C` and `FFFF2A2C` remains open; the local read-back and accumulation described above are established. Do not claim a global no-reader negative from the generic RAM xref's unresolved indexed-address rows.

## Pinned sources

- Target listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`, SHA-256 `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`. The repository ZIP `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` (blob `d07ae7727a23b6781cfcae7babcbd448f8429d20`) contains the matching 27,045,080-byte listing; its extracted SHA-256 was independently recomputed and matched the pinned listing hash.
- WO90228 V13 report: `EVIDENCE/EL19A_WO90228_V13_F256_REGISTER_CONSUMER.md` (blob `28ba9abe2fbef308bd1db11443ce1974daee5535`); its three `FFFF1054+` effective-address attributions are superseded by this V16 register proof.
- WO65038 F256 caller record: `CONTROL/WO65038.md` (blob `b6dfd459562bd6a80f524fa293555898185c19cf`); confirms the F256 query, `FFFF2AC0` shadow store and live register arithmetic, but its older `FFFF2150+0x7DC` destination note is now anchored directly to the V16 listing trace.
- WO65118 unresolved indexed RAM xref: `EVIDENCE/WO65118_ram_byte_bit_xref_unresolved.tsv` (blob `9561c1abb75e213815a2efaab115e1ecf945930b`); the four relevant indexed operands were recorded `index_not_provable` / `base=?`.
- WO65803 corrected global RAM xref: `EVIDENCE/WO65803_ram_byte_bit_xref_corrected.tsv` (blob `2e7771338842e6700874ca00bfafea5fe8f1ceee`); fixed-EA rows do not replace the path-sensitive register-base proof above.
- WO65493 (blob `d0cbc4326dff8350bdf58a44298229f8c0f851d4`) and WO65505 (blob `5c60a389e1ae7974cfaa36540e44ceaebd26744c`) establish the separate no-writer boundary for `FFFF1830`; those results exposed the V13 address conflict and are not evidence about `FFFF292C`.
- DTC crosswalk `INDEX/dtc_198_crosswalk.tsv` (blob `059b4cfae8550c453356548c061fb21d1e57e208`); P0128 slot 150 records the `sub_A8736` trip/clear calls.

## Disposition

- Correct the V13 destination map as stated above; retain its query derivation and live-register-consumer conclusion.
- Keep `0x0F256` as a raw/provisional VSS-indexed lookup. No cell scaling or physical limiter label is justified.
- No V15 XML, ROM, A2L, LST, global xref, Findings index, or another work order was modified.
- WO90228 remains **IN_PROGRESS**. Continue the remaining 43-root vector cohort and the separate VSL endpoint investigation; do not use this diagnostic lookup as positive VSL evidence.

# WO90335 — 0x0EB40 source-path and consumer-boundary checkpoint

**Disposition:** PARTIAL SOURCE PATH RESOLVED; OUTPUT SINK / READER CENSUS STILL OPEN  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH705822N / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`  
**Listing SHA-256:** `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
**Mode:** read-only static evidence integration; no ROM, listing, A2L, S19, ULP, XML, calibration or ECU changes.

## 1. Main result

The producer of the word queried by the sole established `0x0EB40` call is no longer an unidentified sensor/ADC value.

The target writer `sub_3968C` stores a conditional UWORD at `FFFF8558` (PC `0x396C0`). The periodic 96-byte snapshot in `sub_20DCE` copies `FFFF8534` to `FFFF84D4` (PC `0x20EF0`, length `0x60`), carrying source offset `+0x24` unchanged: `U16[FFFF8558] → U16[FFFF84F8]`.

The target branch logic is:

```text
if U8[FFFF99E9].bit3 == 1:
    U16[FFFF8558] = 0
else if U8[FFFF1E65].bit0 == 1:
    U16[FFFF8558] = U16[FFFF85DA]
else:
    U16[FFFF8558] = sub_21AC0(U16[FFFF1C30], 0xA2C2)
```

The three branches are confirmed in the V5 producer trace:
- `FFFF99E9.bit3` is tested at `0x39696–0x3969C`; the set-bit branch writes zero at `0x396BE` before the common store.
- With that bit clear, the code tests **`FFFF1E65.bit0`** (the byte at `FFFF1E64+1`) at `0x3969E–0x396A4`. Set selects a full-word pass-through from `FFFF85DA`, read at `0x396A6`.
- Clear selects UWORD `FFFF1C30`, read at `0x396B2), with divisor `0xA2C2` and helper `sub_21AC0` called at `0x396B6`. The result is stored at `0x396C0`.

**Bit-address correction:** this selector is `FFFF1E65.bit0`, not `FFFF1E64.bit0`. The latter is a different state bit, also used by timer/capture-related paths. The summary sentence in the earlier V5 evidence had an off-by-one address; its detailed instruction trace and formula already identify `FFFF1E64+1`. That summary typo is corrected in the same commit as this checkpoint.

## 2. What the two nonzero source branches mean — and do not mean

### RPM-related pass-through

`FFFF85DA` is independently traced as a timer/capture-derived UWORD. The Mode 01 PID 0C handlers read that same cell and encode it as `min(0xFFFF, FFFF85DA × 50)` in the two-byte PID payload. Applying the standard PID 0C interpretation yields a **12.5 RPM/count diagnostic representation within the unsaturated range**.

This supports calling the branch RPM-related in the ECU's diagnostic/software representation. It does **not** prove the raw timer clock, exact physical RPM accuracy, runtime selection state, or a physical sensor connection.

### Idle-opening-area-derived branch

The A2L identifies `FFFF1C30` as `vAISCMX_S`, described as “ISC opening area upper limit value” (UWORD, `COMP_0042`). The target then passes that word through `sub_21AC0(…, 0xA2C2)`.

This is an idle-control-related input declaration and a target arithmetic path. The result's physical units, interpretation, and downstream consumer are not established. Do not copy the A2L input conversion onto the helper output.

### Zero branch / state selection

When `FFFF99E9.bit3` is set, the word is zero regardless of the other branch selector. The runtime values, initialization, transition conditions and freshness of both selector bits remain unresolved in this bounded trace.

## 3. Reconciliation with the 0x0EB40 reader

WO90334 established one pointer use and one call to `sub_22E10` for table `0x0EB40` at PC `0x4F90C`, over 16 UBYTE values at `0x0EB40–0x0EB4F`.

The query formation is:
- read UWORD `FFFF84F8` at `0x4F8F0` (R13 is `FFFF84D4`);
- double the word;
- saturate to `0xFF`;
- zero-extend as UBYTE at delay-slot PC `0x4F90E`.

Thus the effective query is `min(2 × U16[FFFF84F8], 255)` on the helper's implicit UBYTE grid `0, 16, …, 240`. Values at or above `0xF0` select the last point.

The result is staged at `FFFF1308` (PC `0x4F918`). The related signed correction is staged at `FFFF1309`; the lookup result and correction are combined at `0x4F95C`, followed by local range/arbitration handling including comparison/clamping against `U8[FFFF88A3]` (bounded call path described in WO65038, PCs `0x4F92A–0x4F974`).

The input to this lookup therefore has a documented state-dependent producer: zero, the RPM-diagnostic state, or a transformed idle-opening-area limit. That is not the same declared input contract as the M4R voltage-to-temperature curves.

## 4. Re-adjudication of the M4R IAT / ECT shape matches

The M4R sensor graph remains valid **as M4R A2L evidence**:
- `ip_tia_mes` is an IAT linearization curve declared in `BiAsiIat`, using the explicit voltage axis `vp_tia[0]`.
- `ip_tco_mes` is an ECT linearization curve declared in `BiCliCoi`, using the explicit voltage axis `vp_tco[0]`.
- Both use 16-point UWORD axes with voltage conversion (declared 0–approximately 5 V) and °C output conversion.
- Their UBYTE payloads exhibit shape similarity to the EL19A `0x0EB40` payload (recorded literal-byte correlations approximately 0.9787 for IAT and 0.9753 for ECT).

That morphology does not overcome the target-side input mismatch. The EL19A query is not shown to be a voltage measurement; it is formed from the `FFFF84F8` word whose source branches are above. M4R IAT/ECT are therefore retained as **shape-only donor comparisons**, not supported target sensor identities or direct sensor-linearization matches. M4R-712 and M4R-746 are correlated variants, not independent votes.

**Current adjudication:** direct IAT/ECT identification is **WEAKENED / NOT SUPPORTED** by the present target input trace. A non-sensor state/control interpretation is now the better-supported lead. Exact function remains unresolved because the helper output and subsequent state consumers are not yet identified.

## 5. Output-reader boundary and remaining work

What is positively established:
- `FFFF1308` is written by the `0x0EB40` lookup result at `0x4F918`.
- `FFFF1309` receives the related signed correction in the same local routine.
- The bytes participate in the local correction/arbitration/clamp path described above.

What is **not** established in this checkpoint:
- a complete direct-reader census for `FFFF1308` and `FFFF1309`;
- any later named semantic measurement, diagnostic export, scheduler hand-off, or actuator/peripheral endpoint;
- an exclusive/global writer census for `FFFF8558`;
- runtime selector values, branch frequency, or update freshness;
- engineering units for `FFFF8558`, the helper output, `FFFF1308`, or `FFFF1309`.

Repository searches of the existing work-order and evidence records found no independent documented downstream reader for `FFFF1308/FFFF1309`. This is **not** a full negative proof from every LST instruction or computed/GBR alias. The exact remaining task is to enumerate those readers from the pinned listing/xref source and continue only to the first defensible semantic boundary.

## 6. Source anchors and evidence classes

- `EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V5.md`: `sub_3968C`, writer PC `0x396C0`, gates and source branches; V5's summary bit-address typo is corrected alongside this report.
- `EVIDENCE/EL19A_STATIC_QUERY_REGISTER_PRODUCER_MAP_V4.md`: `FFFF84F8` mirror context and V4 consumer relationship.
- `EVIDENCE/EL19A_BLUE_SKY_WO90334_0EB40_QUERY_AND_CONSUMER_V1.md` and `…CALLSITE_LEDGER_V1.tsv`: table extent, callsite, byte query transform, result/correction staging and prior donor comparisons.
- `CONTROL/WO65038.md`: bounded local EB40 caller/correction path.
- `CONTROL/WO65245.md`, `CONTROL/WO65092.md`, `CONTROL/WO65103.md`: `FFFF85DA` diagnostic/timer lineage and relevant snapshot relationships.
- `EVIDENCE/EMS3110_M4R_SENSOR_LINEARIZATION_GRAPH_V1.md/.tsv`: donor-side IAT/ECT curve, input axis and conversion declarations.

Target instruction/dataflow rows in the accompanying TSV are target evidence (`is_target_proof=true`); the M4R comparisons are donor-only (`is_target_proof=false`, `semantic_equivalence_asserted=false`). No target semantic promotion is made.

**WO90335 remains IN_PROGRESS.** Do not close until the direct readers of `FFFF1308/FFFF1309` are enumerated or bounded from the pinned instruction/xref evidence and the first meaningful consumer boundary is reported.

## Additional writer and partial reader census — 2026-12-16

The pinned annotated LST was searched for the literal GBR displacement `h'2B4` and the `FFFF1054` base references, then the candidate instruction windows were read in context. This adds one confirmed writer and one conditional reader candidate; it does **not** close the full reader/writer census.

### Confirmed second writer: initialization sentinel

`sub_51E48` is an explicit second writer to `FFFF1308`:
- At `0x51E62`, `r10` is loaded with `FFFF1054`.
- At `0x51E64`, `r12` is loaded with `0xFFFFFFFF`.
- At `0x51F86`, the routine loads displacement `0x2B4`.
- At `0x51F88`, `mov.b r12,@(r0,r10)` stores the low byte `0xFF` at `FFFF1054+0x2B4 = FFFF1308`.

The routine is called at `0x290B8–0x290BA` through a direct call to `sub_51E48`, in a larger setup sequence that subsequently calls `sub_4FBC2` and `sub_748B8`. This supports classifying the write as an initialization/reset-style sentinel in that call sequence; it does not establish how long the sentinel persists, call frequency, or exact runtime state transitions.

The primary lookup path separately writes the table result byte to the same address at `0x4F918`. Therefore `FFFF1308` is shared mutable state: it can contain the `0x0EB40` lookup result or an explicit `0xFF` sentinel depending on execution order/path. The table result is not a persistent invariant of this byte.

### Unresolved GBR-relative candidate

At `0x64410`, the LST contains `mov.l @(h'2B4,gbr),r0`; shortly afterwards, the low byte is copied to `GBR+0x39` at `0x64416`. A preceding path at `0x64018` also writes a longword to `GBR+0x2B4`. However, the active GBR base for this flow is not established by the local instruction window. These accesses are therefore **candidate structure-field accesses only**, not proven reads/writes of `FFFF1308`. Do not link them to `FFFF1054+0x2B4` without a valid GBR reaching-definition trace.

### Same displacement, different base

Other textual `h'2B4` occurrences cannot be treated as aliases of `FFFF1308`:
- `0x21544` uses a separate base register pointing to `0x13B44`.
- `0x29A18` uses `r5 = FFFF1F9A`, so its byte destination is `FFFF224E`.
- `0x213F2` and `0x21472` are within GBR-scoped helper paths that restore GBR on exit; they are retained as separate unresolved structure accesses, not assigned to FFFF1054.

The literal `h'2B5` occurrence found in the pinned LST is the local correction store at `0x4F956–0x4F958` to `FFFF1309`. This is a search result, not proof that no computed/indexed/bulk-copy reader or writer exists.

**Updated disposition:** two direct writers of `FFFF1308` are now established (lookup result at `0x4F918`; sentinel `0xFF` at `0x51F88`). The potential `0x64410` reader remains unassigned because GBR is unknown. `FFFF1308/FFFF1309` downstream semantics and an exhaustive reader/writer census remain open; WO90335 stays IN_PROGRESS.

## Final direct-reader/writer census — 2026-12-17

The pinned NEXT6_16 listing was searched for literal `h'2B4` / `h'2B5` displacements, bytes `FF FF 13 08` / `FF FF 13 09`, `FFFF1308` / `FFFF1309` symbols, and all `GBR`-relative uses. The candidate `GBR+0x2B4` accesses at `0x64018` and `0x64410` are now resolved to **`FFFF9108`**, not `FFFF1308`.

### GBR/candidate resolutions

- `sub_5FA70` sets `GBR = FFFF8E54` at `0x5FA86` and keeps it through `0x6449C`. Therefore `0x64018` writes and `0x64410` reads `FFFF8E54 + 0x2B4 = FFFF9108`. This is a separate structure field.
- `loc_21366` sets `GBR = FFFF2150` at `0x21378`; `0x213F2` and `0x21472` write `FFFF2150 + 0x2B4 = FFFF2404`. `sub_21542` also writes `FFFF2404` via `r6=FFFF2150` at `0x2154A`.
- `0x29A18` stores a byte through `r5=FFFF1990`, so its target is `FFFF1C44`, not `FFFF1308`.
- Other `h'2B4` hits are data constants or unrelated `h'2B414` / `h'2B472` operands.

### Direct access census for `FFFF1308` / `FFFF1309`

- `FFFF1308` direct writes: `0x4F918` (0x0EB40 lookup result) and `0x51F88` (`0xFF` sentinel). No third direct write was found.
- `FFFF1309` direct write: `0x4F958` (local signed correction). No second direct write was found.
- No instruction in the pinned listing directly reads `FFFF1308` or `FFFF1309` by literal absolute address, literal displacement, or the resolved candidate GBR/base paths. Reads inside the 0x0EB40 routine use the live registers (`R6` for the lookup result, `R2` for the correction), not memory reloads from these two bytes.

**Final disposition:** the two bytes are direct write/staging cells with **no direct reader in the pinned listing**. The first meaningful semantic consumer remains **UNRESOLVED** and is bounded to indirect/indexed pointers, bulk copies, or unlisted computed-address access. This is a direct-access negative, not a global proof over every possible alias. No later named measurement, diagnostic export, scheduler hand-off, or actuator endpoint is established. No IAT/ECT label is promoted; M4R IAT/ECT remain donor shape-only comparisons. WO90335 closes as BOUNDED COMPLETE.

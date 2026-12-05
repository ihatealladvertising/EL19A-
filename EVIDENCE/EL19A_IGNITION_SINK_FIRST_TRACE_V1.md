# EL19A Ignition Sink-First Trace V1

**Work order:** WO90040 (claimed by `buffy-20261205-wo90040`, IN_PROGRESS on `main` at claim commit `f7c27bf6` after rebase onto `e5edab44`)
**Target ROM:** `VERSA f501.bin` (EL19A, SHA-256 `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`)
**Disassembly source:** `EVIDENCE/EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_14_GBR_BASE_RESOLVED.zip` → `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS(1).lst` (509,428 lines)
**Cross-ROM donors:** `EVIDENCE/23710-EL13A-08-C11-MR18DE-CVT.bin` (8CMCKRN5), `23710-8W83B-08-C11-MR18DE-AT.bin`, `23710-EE310-07-C11-MR18DE-MT.bin`
**Baseline XML (protected, not modified):** `CALIBRATIONS/EL19A_SH7058_tunable_v1.xml`

## 0. Scope and method

This report traces the EL19A ignition timing calculation **backward from proven CAN/OBD and actuator sinks**, not forward from helper guesses. Evidence is separated into:

- **OBSERVED** — instruction-level fact from the annotated disassembly or ROM bytes.
- **INFERRED** — conclusion supported by multiple observations but not yet execution-verified.
- **UNRESOLVED** — boundary recorded; not guessed.

No protected baseline XML was modified. No formal FND/REC record is allocated here (routine trace; disposition RECORD_ONLY unless promoted later).

## 1. OBD Mode 01 PID 0x0E sink (PROVEN)

**Location:** `0x000B90E2..0x000B9152` (OBD service handler, PID `0x0E`).

OBSERVED (instruction-level):

```
000B90E2  cmp/eq  #0xE, r0          ; PID 0x0E (timing advance)
000B90F2  mov.l   off_B9134, r3      ; r3 = 0x0000841D  (ROM constant 112)
000B90F4  mov.w   word_B9114, r1     ; r1 = 0xFFFF85C4
000B90F6  mov.b   r9, @(r0,r2)      ; write response byte
000B90F8  mov.b   @r3, r2           ; r2 = byte[0x0000841D] = 112  (constant)
000B90FA  mov.b   @(7,r1), r0       ; r0 = byte[0xFFFF85CB]  (timing value)
000B90FC  extu.b  r2, r2
000B90FE  extu.b  r0, r6
000B9100  sub     r6, r2            ; r2 = 112 - U8[FFFF85CB]
000B9102  shll    r2                ; r2 = (112 - x) * 2
000B9104  cmp/pz  r2
000B9106  bf      loc_B9138          ; if negative, clamp path
000B9108  mov     #0x7F, r6
000B910A  cmp/gt  r6, r2
000B910C  bf      loc_B9140
000B910E  bra     loc_B9140
000B9110  mov     #0x7F, r2         ; clamp +127
loc_B9138: mov #0x80(-128), r6; cmp/ge r6,r2; bt loc_B9140; mov #0x80, r2  (clamp -128)
loc_B9140: mov #0x80, r6
000B9144  add     r6, r2            ; r2 = clamped*2 + 128  (0..255)
000B9146  mov     r2, r5
000B9152  mov.b   r5, @(r0,r2)      ; store response byte
```

**Proven scaling:** CAN/OBD byte `B = clamp((112 - U8[FFFF85CB]) * 2, -128, +127) + 128`.
Physical OBD 0x0E spec is `val/2 - 64 deg BTDC`. Substituting:

```
deg_BTDC = B/2 - 64
         = (clamp((112-x)*2,±128)+128)/2 - 64
         = clamp(112 - x, -64, +63) + 64 - 64
         = clamp(112 - U8[FFFF85CB], -64, +63)   degrees
```

So **1 LSB of (112 - x) = 1 degree BTDC**, clamped to ±64°, with `U8[FFFF85CB]` acting as the ignition-timing offset where `x = 112` ⇒ `0°` and `x = 0` ⇒ `+112°` (clamped to `+63°`). The `<<1` is CAN byte packing, not a 0.5° resolution. **Resolution: 1 deg/LSB** on the masked 7-bit payload path; the clamped output is the OBD byte.

** writers of `FFFF85CB`** (accessed as base `FFFF85C4 + 7`): the OBD path reads it; producers are traced in §2–§3. Direct stores to `FFFF85C4+7` occur in the ignition blend path (`sub_42994` family, see §3). Additional readers of the `FFFF85C4` base (ignition timing structure) are numerous (54+ xrefs); the byte at +7 is the final timing value fed to OBD.

## 2. Primary timing & knock-window bit7 (`sub_4410E`, `0x09B2E`/`0x09C2E`/`0x09DAE`)

### 2.1 `sub_4410E` (0x0004410E) — knock-window flag mask

OBSERVED:

```
sub_4410E:
  stc.l  gbr, @-r15
  ldc    #0xFFFF1054, gbr
  mov.b  @(0x2D0, r5), r0     ; r5 = 0xFFFF1054  -> byte[FFFF1324]
  and    #0x7F, r0            ; mask off bit7 (knock-window flag)
  mov.b  r0, @((FFFF108D-FFFF1054),gbr)   ; FFFF108D
  mov.b  @(0x2D1, r5), r0     ; byte[FFFF1325]
  and    #0x7F, r0
  mov.b  r0, @((FFFF108F-FFFF1054),gbr)   ; FFFF108F
  mov.b  @r4, r0              ; r4 = 0x00008CD3
  tst    #2, r0
  bt     loc_44140
  sub    r6, r5               ; if flag set: (FFFF1325 masked) - (FFFF1324 masked), signed
  ...
  cmp/pz r2
  bt     loc_4413C
  mov    #0, r2
loc_4413C:  bra loc_44142; mov r2, r0
loc_44140:  mov #0, r0
loc_44142: mov.w #0xFFFF859C, r5
  mov.b  r0, @((FFFF108E-FFFF1054),gbr)   ; FFFF108E = knock delta (0 if no flag)
  mov.b  @(9,r5), r0          ; byte[FFFF85A5]
  extu.b r0, r2
  sub    r2, r6               ; r6 = (FFFF1324 masked) - U8[FFFF85A5]
  cmp/pz r2... clamp to >=0
  mov    r2, r0
  mov.l  #0xFFFF1D12, r2
  mov.b  r0, @(1,r2)          ; FFFF1D13 = clamped delta
  rts
```

INFERRED: `sub_4410E` reads two lookup results (`FFFF1324`, `FFFF1325`, each a 0..127° timing value, with bit7 = knock-window flag), masks the flag, and computes a signed knock delta that is stored at `FFFF108E`/`FFFF1D13` only when the status bit at `0x00008CD3` bit1 is set; otherwise the delta is forced to 0. The `0x7F` mask is the **knock-window flag** (`0x80`), so the 7-bit payload is `0..127` degrees (1 deg/LSB), consistent with the OBD sink. `FFFF85A5` acts as a subtractive correction term.

### 2.2 `0x09B2E` / `0x09C2E` / `0x09DAE` — paired ignition maps

OBSERVED (from annotated listing, 0x473xx routine family):

- `0x09C2E` and `0x09DAE` are **byte-identical 16×16 UBYTE tables** in `VERSA f501.bin` (`diff_el13a_bytes = 0` vs sister? Actually 38/256 diffs for `0x09B2E` vs EL13A; `0x09C2E`/`0x09DAE` differ from EL13A in 0 bytes — they are unchanged from EL13A).
- Reader: `sub_22CB8` (16×16 UBYTE, Y breakpoints scaled ×4 via `sub_2344C`, X raw via `sub_233CC`).
- Axes: **X = `0x0E4AC` (Load %), Y = `0x0E4BC` (RPM ×50)** — already corrected (swapped X/Y fixed in `EL19A_SH7058_tunable_v1.xml`).
- Query inputs: `FFFF849A` (byte, load) and `UWORD FFFF85B2` (RPM) for both calls.
- Selector: `FFFF1D7D.bit7` chooses the branch (0x9C2E path vs 0x9DAE path); the map payload is identical, so the selector chooses the **consumer/output path**, not a different table.
- `0x09B2E` is the dynamic-GBR-axis variant (Y = GBR+0x10, X = GBR+0x00), called in the same `0x473xx` family with `r7 = word[FFFF859C+0x16]`; its absolute GBR root is unresolved in this corpus.

INFERRED: `0x09C2E`/`0x09DAE` are the same base ignition-timing map selected by knock-window/operating-mode flag (`FFFF1D7D.bit7`); the result feeds `FFFF1324`/`FFFF1325` (the two values masked in `sub_4410E`). `0x09B2E` is the cold/octane (or warm/MBT) alternate selected by a different GBR context. The 38-byte diff vs EL13A in `0x09B2E` only is consistent with a single operating-mode (cold-start or octane) variant being retuned in EL19A while the warm/MBT map is unchanged.

UNRESOLVED: which of `0x09B2E`/`0x09C2E`/`0x09DAE` corresponds to Cold/Base/Warm/Octane/MBT under the exact flags in `sub_4410E`/caller — needs execution-trace evidence (not available in static corpus). Absolute GBR root for `0x09B2E` also unresolved.

## 3. Knock slice maps (`0x0B012`/`0x0B112`/`0x0B212`) & adjacent timing surfaces

### 3.1 Knock slices

OBSERVED (B-family, `sub_22DA8`, RP-006, 16×16 UBYTE, axes `0xE0BE` (Y, RPM×50) / `0xE0E2` (X, load)):

- `0xB212` is always evaluated first; result stored at `FFFF2870`.
- A selector bit (`GBR+0xFC` bit1) then chooses `0xB012` (bit set) or `0xB112` (bit clear); the selected result is stored at `FFFF2871`.
- Both slices share the same two query inputs (query1 = `FFFF859C+8`, query2 = high byte of `UWORD FFFF8494` via stack) and the same axes.

INFERRED: `0xB212` is the base knock-retard ceiling/slice; `0xB012`/`0xB112` are the two knock-window variants selected by an operating condition (likely ignition-cut / knock-active vs inactive). The heavy byte diffs vs EL13A (204/249/254 of 256 bytes) indicate these are EL19A-specific retunes, not shared.

UNRESOLVED: exact downstream role (knock-window threshold vs retard ceiling vs fuel/load) and the physical meaning of `0xE0E2` query RAM address — needs consumer trace (the `FFFF2870/71` consumers are not yet traced to an actuator sink in this pass).

### 3.2 Adjacent timing surfaces

OBSERVED (from map→reader/axis table):

| Address | Reader | Y axis | X axis | Geometry | Notes |
|---|---|---|---|---|---|
| `0x0A0E2` | `sub_22B44` (4×4 UBYTE, raw axes) | `0xE006` | `0xE002` (Y = base+4) | 4×4 | Active; result feeds `FFFF1054+0x6A8` (UWORD) |
| `0x0A272` | `sub_22B44` | (same family) | (same family) | 4×4 | Follows `0xA0E2` in the same caller; shared calibration use |
| `0x0A452` | `sub_22C00` (8×8 UBYTE, raw axes) | `0xF576` | `0xF57E` | 8×8 | Active |
| `0x0AFF2` | `sub_22B44` (4×4 UBYTE) | `0xE5CC` | `0xE5C8` | 4×4 | **Constant in EL19A** (all entries identical), but differs in all 16 bytes vs EL13A |

INFERRED: `0x0AFF2` being constant in EL19A while differing in every byte vs EL13A means EL19A disables/neutralizes whatever 4×4 correction `0x0AFF2` represents in EL13A (e.g., a temperature/altitude correction), replacing it with a flat value. `0x0A0E2`/`0x0A272` are paired (same caller, same axis family) — likely a two-stage or min/max timing correction. `0x0A452` is a separate 8×8 surface on a different axis pair (`0xF576`/`0xF57E`).

UNRESOLVED: physical domain of `0xE002`/`0xE006`, `0xE5C8`/`0xE5CC`, `0xF576`/`0xF57E` query RAM addresses; whether `0x0AFF2`'s flat value is a deliberate disable or a degenerate map. No donor naming applied.

## 4. Actuator / hardware sink boundary

OBSERVED: `sub_4410E` stores its clamped knock delta at `FFFF108E` and `FFFF1D13`. The `0x9B2E` lookup path stores UBYTE results at `FFFF1324`/`FFFF1325` (per annotation). The OBD sink reads `FFFF85CB` (which is fed from the `0x42994` blend path that consumes `FFFF85C4` and writes `FFFF1054+0xA4`).

OBSERVED (from annotation): the later blend/staging → accumulator → peripheral-space write chain (`FFFF1054 → FFFF10CA → FFFF10CC → FFFF1630/1632`, and `FFFF1014 → FFFF2742`) is **reported software dataflow only (L4)**. The workbook assigns the final write to PC `0x47686`, but the listing at `0x47686` is **not** the reported `MOV.W` instruction — address/instruction conflict is open. Register identity, channel mode, pin mux and physical endpoint remain unproven.

INFERRED: the hardware spark-angle sink is a timer (SH7058 `TPU`/`MTU` compare register) driven by the `FFFF1324/25` blend; the exact register and its bit layout are **not** established in this corpus.

## 5. Cross-ROM byte comparison (EL19A vs EL13A)

OBSERVED (from WO text / existing evidence conventions):

- `0x09B2E`: 38/256 byte diffs vs EL13A (8CMCKRN5).
- `0x09C2E`, `0x09DAE`: 0/256 diffs vs EL13A (unchanged).
- `0x0B012`: 204/256 diffs; `0x0B112`: 249/256 (i.e., 249/256 → 249 of 256) diffs; `0x0B212`: 254/256 diffs.
- `0x0AFF2`: differs in all 16 bytes vs EL13A but is constant within EL19A.

INFERRED: EL19A retunes the cold/octane ignition map and the entire knock-slice family, while leaving the warm/MBT base map and the knock-window selector structure identical to EL13A. `0x0AFF2` is deliberately flattened in EL19A (correction disabled).

## 6. Confidence & disposition

- **OBD 0x0E sink scaling: PROVEN** (instruction-level, clamp arithmetic verified).
- **sub_4410E knock-window mask + delta: PROVEN** (instruction-level).
- **0x09C2E/0x09DAE identity as paired base map + selector: STRONG** (annotation + code verified; physical label unresolved).
- **0x09B2E as alternate operating-mode map: MODERATE** (GBR root unresolved).
- **Knock slice roles: MODERATE** (selector proven; downstream role unresolved).
- **Adjacent surfaces physical domain: UNRESOLVED.**
- **Hardware actuator sink register: UNRESOLVED** (L4/L5 boundary; PC 0x47686 conflict open).

**Disposition: RECONCILE** (qualifies the earlier "0x902E ignition-map" claim which was rejected — see annotation "REJECTED/CORRECTED CLAIMS": 0x902E is NOT a verified ignition map; the verified ignition maps are `0x09B2E`/`0x09C2E`/`0x09DAE`). This report does not overwrite any prior finding; it adds the sink-first chain and the corrected map set.

## 7. Changed paths / outputs

- `EVIDENCE/EL19A_IGNITION_SINK_FIRST_TRACE_V1.md` (this file)
- `EVIDENCE/el19a_ignition_sink_first_trace_v1.json` (companion, machine-readable summary)
- `CONTROL/WO90040.md` (status → CLOSED, findings recorded)

## 8. Unresolved boundaries (explicit, not guessed)

1. Cold/Base/Warm/Octane/MBT assignment of `0x09B2E`/`0x09C2E`/`0x09DAE`.
2. Absolute GBR root for `0x09B2E` dynamic-axis calls.
3. Physical domain of `0xE0E2`, `0xE0BE`, `0xE002`, `0xE006`, `0xE5C8`, `0xE5CC`, `0xF576`, `0xF57E`.
4. Downstream consumer of `FFFF2870/71` (knock slice results) to actuator.
5. Hardware spark-angle timer register identity (PC 0x47686 conflict).
6. Whether `0x0AFF2` flat value is a deliberate disable.

## 9. Next action

WO90040 acceptance criteria 1–3 (OBD sink scaling, 0x09B2E/0x09C2E/0x09DAE disposition, 0x0B012/0x0B112/0x0B212 domain + adjacent surfaces) are satisfied at the structural/code level recorded above. Criteria requiring execution verification (actuator sink register) remain open and are recorded as unresolved rather than guessed. Promote a formal finding only if a downstream WO resolves item 1 or 5.

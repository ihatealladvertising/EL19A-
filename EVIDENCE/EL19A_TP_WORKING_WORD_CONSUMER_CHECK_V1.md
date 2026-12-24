# EL19A — TP working-word direct-consumer check (2026-12-24)

**Disposition:** bounded consumer follow-through; no TP Min/Max clamp identified in the inspected direct comparison path.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N.  
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Why this check was performed

The preceding TP Min/Max candidate screen recommended tracing comparisons that consume the computed word at `FFFF8496` and its rolling mirror `FFFF8494`, then tracing opposing operands back to ROM lookups. This note records the first direct UWORD comparison path already enumerated by WO90261, and reconciles it with the earlier A552 caller evidence.

The purpose is specifically to distinguish a TP lower/upper clamp from a state/history comparison. It is not a complete census of all 87 known FFFF8494 reads or all computed-pointer/alternate-base uses.

## 2. FFFF8496 source and rolling mirror (reused)

- `sub_28C36` writes UWORD `FFFF8496` at PC `0x29302`, after a saturating/fixed-point calculation. The store is clamped to 0..0xFFFF.
- `sub_20DCE` periodically saves the prior `FFFF8494` to `FFFF8498`, then copies current `FFFF8496` to `FFFF8494` at PC `0x20E34`.
- Physical engineering units for the full UWORD remain unassigned in WO90261's source audit.
- The target TP-like interpretation of the `0x10FEA` / `0x0A552` arithmetic is recorded separately in `EVIDENCE/EL19A_TP_INITIAL_VALUE_FUEL_CORRECTION_RECONCILIATION_2026-12-23.md`. That working interpretation must not be mistaken for proof that every FFFF8496 reader is a TP clamp consumer.

## 3. Direct comparison path at 0x37CFE / 0x37D1A

WO90261 records two direct reads of full UWORD `FFFF8496` in the B-family reader path. The word is compared using `cmp/gt` against a UWORD sourced from `FFFF2F00+0x3EA`. No shift, multiply or byte extraction is visible at these comparison sites.

The adjacent context is resolved by `CONTROL/WO70088.md`:

1. The separate `0x0A552` lookup is called at `0x37CC6`; its result proceeds to `0x0A272` at `0x37CEA`, and the result byte is stored at `FFFF8567` at `0x37CF2`.
2. The map result does **not** participate in the immediately following comparison block.
3. The block at `0x37CF4–0x37D10` tests `FFFF35DB.bit3`. Under that condition it one-shot copies UWORD `FFFF8496` into UWORD `FFFF32EA` (effective address `FFFF2F00+0x3EA`).
4. The later block at `0x37D12–0x37D38` compares the current `FFFF8496` against `FFFF32EA`, gated by `FFFF864A.bit7`.

**Interpretation:** this is a conditional baseline/history comparison of the working word against a stored copy of itself. It is not a lower/upper clamp supplied by a ROM calibration curve. The precise state-machine purpose of the comparison is not assigned here.

This also corrects a possible over-reading of the WO90261 summary: the existence of a direct UWORD compare is real, but it is not itself evidence for TP Min/Max. The comparison value is a conditional RAM snapshot, not a ROM curve output.

## 4. The A552 / A272 second caller remains distinct

The second `0x0A552` caller at `0x37CC6` is already documented in WO65305 and WO90041:

- It evaluates `0x0A552` in its own caller context (including its state-selected query).
- The result is followed by a separate `0x0A272` lookup.
- The resulting value is staged at `FFFF8567` (not the `FFFF32EA` comparison baseline).
- WO65305 follows related correction/status staging through `FFFF18DC` and `FFFF85FB.bit7`; the target-side endpoint is an internal correction/selector loop, not a proven injector pulse, fuel quantity, or AFR target.

Therefore do not conflate:
- the `0x0A552 → 0x0A272 → FFFF8567` caller result,
- the independent conditional copy `FFFF8496 → FFFF32EA`, and
- the comparison `FFFF8496` versus `FFFF32EA`.

## 5. Other direct comparisons are not automatically clamps

Existing evidence also records a comparison involving `FFFF8494` and a separately computed state word at `FFFF15D0` under multiple mode/status gates, followed by event dispatch or status updates (`CONTROL/WO90234.md`). That path is a threshold/event comparison of a delta; it is not evidence of a ROM TP Min/Max table.

The many other `FFFF8494` readers predominantly use the word as a query input to lookup helpers. Their individual transformed coordinates and downstream consumers are caller-specific. No global Load/airflow unit is assigned to the raw word by this report.

## 6. Result and remaining boundary

**No TP Min/Max table is identified by this direct-consumer check.**

- The `0x37CFE/0x37D1A` compare is a conditional RAM baseline/history comparison.
- The adjacent `0x0A552/0x0A272` output has a separate staging and internal correction/selector path.
- The `FFFF8494 - FFFF15D0` event comparison is not a ROM clamp.
- No inspected comparison supplies a candidate ROM curve result as a lower or upper bound around the computed TP-like working quantity.

The broader all-reader census remains out of scope. In particular, this note does not claim that every `FFFF8494` lookup consumer has been traced to its final sink, and it does not close the separate fuel-quantity / injector-PW endpoint question.

## 7. Reused evidence

- `EVIDENCE/EL19A_WO90261_FFFF8496_FFFF8494_SOURCE_AUDIT_V1.md` and `EVIDENCE/EL19A_WO90261_FFFF8496_FFFF8494_PATH_MATRIX_V1.tsv` — writer, rolling mirror, direct UWORD comparison sites and bounded coverage.
- `CONTROL/WO70088.md` — exact `0x37CC6–0x37D38` separation of A552/A272 output, conditional copy and later comparison.
- `CONTROL/WO65305.md` — A552 second caller, 0xA272 result, correction/state loop and no demonstrated fuel-pulse endpoint.
- `EVIDENCE/EL19A_WO90041_RESIDUAL_SCOPE_AUDIT_V1.md` — explicit boundary that A552 caller outputs have not been proven to reach fuel quantity, injector PW or AFR.
- `CONTROL/WO90234.md` — FFFF8494 versus FFFF15D0 delta/event path.
- `EVIDENCE/EL19A_TP_MIN_MAX_CANDIDATE_SCREEN_V1.md` — prior bounded candidate no-match screen.

No XML, ROM, LST, A2L, manifest, tool or control file was changed. No work order was created, closed, reopened or edited. This is an additive evidence note only.

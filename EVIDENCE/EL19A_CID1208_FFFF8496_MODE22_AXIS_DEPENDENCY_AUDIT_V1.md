# CONSULT-II CID 0x1208 / FFFF8496 and shared query-axis reconciliation

**Disposition:** RECORD_ONLY / additive correction  
**Target:** VERSA f501.bin / FID 8CMCKRN5 / SH7058 / big-endian / 1 MiB  
**Target SHA-256:** bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a  
**Pinned LST SHA-256:** 148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549  
**No changes:** ROM, LST, A2L, XML, tooling, Mode22 index, closed source WOs, Population B denominator, or physical-unit labels.

## Result in brief

The target ECU's CONSULT-II Mode 22 handler does expose **CID 0x1208 as a two-byte value read from U16[FFFF8496]**. This is stronger than the generated address map alone: the target handler retrieves the group-0x12/sub-ID-0x08 pointer and takes the generic two-byte extraction path, reading bytes at pointer offsets +0 and +1 before finalizing the response buffer.

The periodic routine `sub_20DCE` then copies U16[FFFF8496] into U16[FFFF8494] at PC 0x20E34, saving the previous FFFF8494 value to FFFF8498 at 0x20E2C. Thus a CID 0x1208 sample is the live producer-side word corresponding to the later rolling-query word, subject to the snapshot refresh cadence.

**Of the 11 objects named in the proposed target set, 10 have a demonstrated query dependency on U16[FFFF8494] (with several different transforms). The exception is 0x10E6A.** It is an 8-point 1D UWORD vector queried from U8[FFFF859C+0x0D], not from FFFF8494 and not a 3D map. The CID therefore supplies a high-value common observation channel, but it does not give all consumers one interchangeable physical axis formula.

## 1. CID 0x1208 response-width proof

### Address map

`INDEX/consult_mode22_pid_map.tsv` row:

| CID | ROM pointer-table entry | Pointer | Space | Generated handler note |
|---|---:|---|---|---|
| 0x1208 | 0x140A4 | FFFF8496 | RAM | `1B (0x1200=4B mask; check handler for 2B)` |

The neighboring references remain distinct:
- CID 0x1201 -> FFFF85DA (Mode 01 PID 0x0C engine-speed source).
- CID 0x1117 -> FFFF3478 (Mode 01 PID 0x04 calculated-load source).

The Python builder `tools/extract_diagnostic_rosetta.py::build_consult_mode22` emits the pointer table and static group-format annotation. It does not itself prove the data width for an individual CID; the group-0x12 note explicitly calls for checking the handler.

### Target handler and two-byte extraction

The pinned target listing resolves that caveat:

1. At 0x2EA88 the handler selects group 0x12. At 0x2EA90 it loads the pointer from the group-0x12 table at 0x14084 + 4 × R6. R6 is the CID sub-ID. For sub-ID 0x08 this selects the table pointer stored at 0x140A4, i.e. FFFF8496.
2. A valid pointer is retained in R7. Sub-ID 0x08 is not one of the special 0x0B, 0x20 or 0x40 branches, so it follows the ordinary pointer-backed path at loc_2EB7E.
3. That path reads U8[R7] at 0x2EB80 and U8[R7+1] in the branch delay slot at 0x2EB8E. With R7=FFFF8496, these are the high and low bytes of the big-endian UWORD at FFFF8496.
4. The two data bytes are staged in the diagnostic message buffer. At 0x2EBD8 the handler calls `sub_2B734` with the staged length in R5. That routine calls the message-field finalizer and checksum helper, appends the resulting byte to the FFFF810A transmit queue, and updates the message state.

Therefore CID 0x1208 is a **two-byte big-endian read of U16[FFFF8496]** in this target's handler. The generated index's generic “1B” annotation is not the per-CID response width; the actual target handler establishes two data bytes for this sub-ID.

## 2. FFFF8496 writer identity correction

The final store is confirmed at **0x29302**:

`U16[FFFF8496] = R2`

However, the closed WO90257 and WO90261 reports attribute this writer to `sub_28C36`. That function identity is incorrect and is corrected here additively; neither closed report is edited.

- PC 0x24F42 loads the code pointer 0x28C5A; 0x24F44 jumps to `loc_28C5A`.
- The long handler body beginning at `loc_28C5A` contains the A552 lookup / multiplier path and the FFFF8496 store at 0x29302.
- The same body calls `sub_28C36` at 0x290DC. But `sub_28C36` is a separate short helper at 0x28C36–0x28C4E: it reads U8[FFFF84BF], calls lookup 0x0E984, and writes U16[FFFF101A] at 0x28C4A plus U16[FFFF1044] in the RTS delay slot at 0x28C50. It does **not** write FFFF8496.

The accurate writer description is therefore: **the handler entered through loc_28C5A, with its final U16[FFFF8496] store at 0x29302**. Do not create or use a `sub_28C5A` symbol; the pinned listing labels the entry `loc_28C5A`.

### Proven computation boundary

The handler's route into the result includes:
- U8[FFFF84BF] -> lookup 0x10FEA at 0x2917A -> U16[FFFF1848] at 0x29182.
- A second lookup at 0x29194 uses ROM base 0x0A552 with vectors 0x0E291 and 0x0E339; the caller query state includes U8[FFFF857A] and U16[FFFF85DA].
- At 0x29286 the handler reads U16[FFFF1848], multiplies it by the carried lookup result, applies fixed-point extraction/rounding and clamps, then stores the clamped word to FFFF8496 at 0x29302.

This establishes that FFFF8496 is a derived runtime word influenced by those lookup inputs. It does **not** establish that it is literally PID 0x04 load, PID 0x10 MAF, RPM, mg/stroke, or any other engineering quantity.

## 3. Rolling mirror: live value versus query snapshot

At 0x20E1E–0x20E34, `sub_20DCE` sets R14=FFFF8494 and performs:

| PC | Operation | Result |
|---|---|---|
| 0x20E24 | read U16[FFFF8494] | old snapshot |
| 0x20E2C | store old value at +4 | U16[FFFF8498] = prior FFFF8494 |
| 0x20E30 | read U16[FFFF8496] at +2 | current producer word |
| 0x20E34 | store at [R14] | U16[FFFF8494] = U16[FFFF8496] |

The copy is full-width UWORD. CID 0x1208 reads the live FFFF8496 word; lookup consumers that read FFFF8494 see the rolling snapshot after this refresh. The two channels are therefore directly related but not necessarily sampled at precisely the same instant.

## 4. Which proposed maps actually use the rolling word?

| Proposed object | Exact query use | Disposition |
|---|---|---|
| 0x0B012 / 0x0B112 / 0x0B212 | X/R6 query = U16[FFFF8494] >> 8 against ROM axis 0x0E0E2; Y/R5 uses U8[FFFF85A4] against 0x0E0BE. | **Direct dependency.** The query is the high byte of the rolling word, not RPM. |
| 0x0AC62 / 0x0ACE2 | In `sub_962B8`, GBR=FFFF8494 at 0x962BE. The operand at 0x962D8 simplifies to GBR+0, therefore reads U16[FFFF8494]. Sign/byte-selection operations at 0x962DA–0x962F6 form the caller-stack second query; R5/R6 axes are 0x0F226/0x0F22E. | **Direct dependency.** Corrects the previous FFFF84A0 interpretation. |
| 0x0ACA2 / 0x0AD22 | `sub_AC488` loads R6=FFFF8494 at 0xAC4A2 and reads U16[R6] at 0xAC4A6. Subsequent sign/byte operations at 0xAC4A8–0xAC4C4 create the stack second query; map calls are 0xAC4CE and 0xAC4FC. | **Direct dependency**, with a caller-specific transform. |
| 0x0ADF2 / 0x0AF72 | `sub_AE8CE` loads R6=FFFF8494 at 0xAE8F2, reads U16[R6] at 0xAE8F4, then shifts right eight at 0xAE8F8. Calls at 0xAE910 and 0xAE928 use the resulting second query; first/Y query is U8[FFFF859C+8] (numeric FFFF85A4). | **Direct dependency** on the high byte, alongside a separate first/Y query. |
| 0x0B956 | U16[FFFF8494] is loaded at 0x969FC, zero-extended, and passed as the first/X query to `sub_22D30` at 0x96A08 against axis 0x10994. The other axis 0x0FDAC uses U16[FFFF85B2]. | **Direct dependency**, but uses the full UWORD, not >>8. |
| 0x10E6A | Query at 0x5C53E–0x5C558 is `max(0, (U8[FFFF859C+0x0D] << 8) - 0x2000)`, passed to `sub_22E60` at 0x5C556. It is an 8-point 1D UWORD curve. | **Not a FFFF8494/FFFF8496 dependency.** Keep independent. |

**Count:** 10 of the 11 named objects have a demonstrated FFFF8494-derived query dependency; 0x10E6A is the exception. These consumers do not share one universal axis conversion:
- some use the high byte;
- some transform the UWORD into a stack byte with caller-specific zero/sign handling;
- 0x0B956 uses the full UWORD.

An additional related object outside the supplied 11 is **0x0B756**, which uses full U16[FFFF8494] for its Y query, while its X query is the separate RPM-derived U16[FFFF85B2]. Existing FND-000041 / REC-000044 evidence preserves this distinction.

## 5. Correction: transient-map GBR expression is not FFFF84A0

WO90232's earlier note assigned the 0x0AC62/0x0ACE2 caller read to FFFF84A0. That interpretation confused a ROM label used inside an address expression with a RAM pointer.

At 0x962D8 the displacement is:

`(dword_8488 + 0x0C - 0x8494)`

Here `dword_8488` is the listing label at ROM address 0x8488; it is not a loaded RAM base value. The displacement therefore equals:

`0x8488 + 0x0C - 0x8494 = 0`

Since GBR was loaded with FFFF8494 at 0x962BE, the effective address at 0x962D8 is **FFFF8494**, not FFFF84A0. This also explains why the literal-reference audit of FFFF84A0 found no actual reference. Do not retain FFFF84A0 as the transient-map query source on the basis of this operand.

## 6. Empirical logging and uploaded file

The uploaded `trackLog-2026-Dec-10_14-29-02.csv` contains 46 timestamp rows (14:30:08.492–14:30:53.492 on 10-Dec-2026). Its second column is empty in all 46 rows. It contains no CID 0x1208, PID 0x04, PID 0x10, or RPM samples; no correlation or engineering conversion can be calculated from this file.

A future synchronized log of CID 0x1208 with PID 0x04, PID 0x10 and RPM could test correlations. That would be an empirical calibration of the observed relationship, not proof that CID 0x1208 equals one of those PIDs. The raw target computation and distinct per-map query transforms must remain explicit. Do not promote physical units from correlation alone without repeatability and source/consumer consistency.

## 7. Disposition

- **Supported:** CID 0x1208 returns two bytes from U16[FFFF8496] in this target's Mode 22 handler.
- **Supported:** U16[FFFF8496] is periodically copied into U16[FFFF8494] at 0x20E34.
- **Supported:** 10/11 proposed objects have a FFFF8494-derived query; 0x10E6A is independent. 0x0B756 is an additional related consumer.
- **Corrected:** 0x0AC62/0x0ACE2 use FFFF8494 at the GBR-relative read; the FFFF84A0 interpretation is rejected.
- **Corrected:** FFFF8496 is written by the handler at loc_28C5A (PC 0x29302), not by the small `sub_28C36` helper.
- **Unresolved:** physical meaning/units of the FFFF8496/FFFF8494 word and the per-consumer conversion to a physical query. Do not call it PID 0x04 Load, PID 0x10 MAF, RPM, or a known airflow unit.
- No XML/A2L/ROM/LST, calibration definition, physical identity, Findings, or Population B changes.

References: `INDEX/consult_mode22_pid_map.tsv`; `tools/extract_diagnostic_rosetta.py`; `CONTROL/WO90232.md`; `EVIDENCE/EL19A_WO90232_AXIS_QUERY_DEPENDENCY_V1.md`; `EVIDENCE/EL19A_WO90257_LOAD_AIRFLOW_QUERY_SCALE_V1.md`; `EVIDENCE/EL19A_WO90261_FFFF8496_FFFF8494_SOURCE_AUDIT_V1.md`; `CONTROL/WO65058.md`; `CONTROL/WO65078.md`; `FINDINGS/records/FND-000041.md`; `FINDINGS/reconciliations/REC-000044.md`; pinned annotated listing anchors above.

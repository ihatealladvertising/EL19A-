# EL19A DTC navigation layer — MAF consumer census checkpoint

**Date:** 2026-12-24  
**Disposition:** RECORD_ONLY; additive target-evidence synthesis. No new work order, no lifecycle transition, no ROM/LST/A2L/XML/calibration/tool changes.  
**Target:** `VERSA f501.bin`, FID `8CMCKRN5`, SH7058/SH705822N, 1 MiB.  
**Target SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## 1. Investigation strategy

Treat DTCs as navigation anchors into the wider control architecture, not as an isolated subsystem. For each useful event, preserve the chain:

`physical input → acquisition/conversion → RAM signal → diagnostic monitor → DTC decision → fault response → operational consumers → calibration inputs`.

Keep three evidence relationships separate:

1. **Diagnostic relationship:** a signal is read by a monitor or contributes to fault qualification.
2. **Operational relationship:** a signal is consumed by normal control, protection or actuation logic.
3. **Fault-response relationship:** the fault decision changes a control path, substitutes a value, disables a function or applies a limit.

A monitor reference alone does not prove operational control authority. A shared helper or shared table does not establish shared physical meaning. A DTC name does not establish the physical sensor or its connector pin.

The 198-slot DTC index, status helpers and report path are existing infrastructure; this checkpoint reuses them and does not reopen their census or SCI reporting trace.

## 2. ADC4 / 0x0FEE0 branch — diagnostic and operational consumers

### 2.1 Acquisition and diagnostic consumers

The pinned target trace establishes:

- `loc_252A0` calls `sub_2AA64(4)`; selector 4 reads ADC0 ADDR4 at `FFFFF808`.
- Three SHLR2 operations normalize the sample by >>6 and store UWORD `FFFF17B6`.
- `loc_37E18` copies the sample to `FFFF848E`.
- The 10-byte snapshot copies `FFFF848A` to `FFFF8480`, so source offset +4 (`FFFF848E`) appears at destination `FFFF8484`.
- P0102 slot 133 (`sub_76448`, `sub_7652C`) and P0103 slot 134 (`sub_7631A`) test `U16[FFFF8484]` on opposing low/high sides using ROM-indirect thresholds `0x914E`, `0x9150`, and `0x9146`. Enable, status, presence and debounce gates remain part of qualification.

This is strong target software evidence that ADC4 is the MAF-circuit diagnostic input. The physical connector-to-board bridge remains conditional: 2007 MR18DE service information labels ECM terminal F11-45 as MAF, but the target 2008 ECU path F11-45 → PCB net → MCU AN4 has not been demonstrated.

### 2.2 Operational lookup and ETC consumer

The 64×1 UWORD_BE table `0x0FEE0–0x0FF5F` is queried by `q=U16[FFFF184C]<<4` through `sub_22E98`. The effective software index is `floor(FFFF184C/16)`, with query knots 0,16,…,1008 and terminal saturation at the last element for `FFFF184C >= 1008`.

The result stages through `FFFF84A6`, is clamped into `FFFF1840`, and enters the first-order filtered state `FFFF1810` (coefficient `ROM[0x87C6]=0x1A`, when the filter gate is active). `sub_36E02` compares `FFFF1810` against `FFFF1820` in the ETC control loop. This establishes an operational ETC target/feedback comparison consumer. It does not establish the physical identity of `FFFF1820`, a throttle actuator endpoint, or the table's engineering units.

### 2.3 Reporting consumer

The active PID 0x10 writer derives `FFFF84A8` from `FFFF1840`, `FFFF1CD4`, and `FFFF1822`; for the target branch it computes the rounded/saturated average described in FND-000086 / REC-000091. The PID serializer applies `ROM[0x8438]=0x5C`.

This is a diagnostic reporting transformation. The 0x5C factor is not established as the physical sensor transfer scale or a direct g/s conversion.

### 2.4 Fuel/ignition boundary

No target instruction edge has been established from `FFFF84A8`, `FFFF1810`, or the ADC4/`0x0FEE0` branch into the known normal-fuel inputs `FFFF8494` / `FFFF1024` or the ignition calculation family. The global airflow-to-load K remains NOT LOCATED. Do not infer a normal-fueling connection from PID 0x10, the P0102/P0103 diagnostic role, or the conditional MAF identity.

## 3. P0101 — separate diagnostic model with a normal-control counterpart

P0101 slot 132 is a separate monitor path. `sub_76736` reads:

- `FFFF9888`;
- `FFFF84FA`, a snapshot/mirror of `FFFF855A`;
- `FFFF10BC`.

It forms a scaled query, branches around the `0x3C00` split, and uses `0x10AA4` / `0x10A84` through `sub_22E7C). A second path uses `0x0F712) with axis `0x10F8A` and fixed query `0x0B5C`. Results stage at `FFFF1406`, `FFFF1068` and `FFFF1407`. The inspected monitor body does not read `FFFF17B6`, `FFFF84A8` or `0x0FEE0`.

The normal-control routine `sub_3723C` shares `sub_22E7C`, tables `0x10A84` / `0x10AA4`, and input `FFFF10BC), but constructs its query from `FFFF1860` and `FFFF855A`, and updates `FFFF857A` / `FFFF8548`. Its second lookup family differs from the P0101 monitor's second family.

This shared monitor/control lookup structure is a high-value navigation lead. It does not prove that the shared tables represent MAF airflow or that the normal-control output feeds fuel/ignition. `FFFF857A` is a query input to the `0x0A552` fuel-compensation lookup, but that alone does not establish an airflow-derived load value.

## 4. Consumer classification and current status

| Signal/path | Diagnostic use | Operational use | Reporting use | Boundary |
|---|---|---|---|---|
| ADC4 → `FFFF17B6` → `FFFF8484` | P0102/P0103 circuit monitors | Upstream of `0x0FEE0) ETC conditioning path | Indirectly contributes to PID 0x10 path | Physical F11-45→AN4 bridge conditional |
| `0x0FEE0` → `FFFF1840` → `FFFF1810` | Not the P0101 monitor input | ETC target/feedback comparison | Contributes to PID 0x10 writer | No voltage/g/s units or actuator endpoint |
| `FFFF9888` / `FFFF84FA` / `FFFF10BC` | P0101 model inputs | Shared `FFFF10BC` and lookup pair also used by `sub_3723C` | Not established here | Physical domains unresolved |
| `FFFF857A` / `FFFF8548` | Not P0101 outputs | Normal-control lookup outputs; `FFFF857A` queries `0x0A552` | Not established here | Downstream control sink unresolved |
| `FFFF8494` / `FFFF1024` | Not shown as MAF monitor inputs | Normal fuel calculation inputs | Not relevant | No proven ADC4/`0x0FEE0` edge |

## 5. Corrections and explicit negatives

- Do **not** state that P0101 directly monitors ADC4 or `0x0FEE0`; its monitor body uses a distinct input/model branch.
- Do **not** state that P0101 proves the reported PID 0x10 value is the monitor's measured-airflow input.
- Do **not** call `0x0FEE0` a verified standalone MAF voltage-to-g/s transfer. It remains a strong conditional MAF-source control-conversion candidate with unresolved physical input bridge, voltage axis/AVref and output units.
- Do **not** identify `FFFF1820` as a physical TPS signal or claim the ETC comparison path reaches the throttle actuator.
- Do **not** join the ADC4/`0x0FEE0` path to normal fueling or ignition without a target dataflow edge.
- Do **not** relabel `0x0A552` as global airflow-to-load K; current target evidence supports a multiplicative TP-like initial-value correction surface.

## 6. Next bounded investigations

1. **Finish the ETC operational branch:** backtrace producers and downstream consumers of `FFFF1820`, `FFFF1838`, `FFFF8548` and `FFFF857A`; identify any commanded-output / actuator sink only where the target code proves it.
2. **ETC/pedal plausibility:** trace redundant pedal and throttle inputs, monitor gates, commanded throttle, actual feedback and fault-dependent authority separately.
3. **MAF-to-fuel discriminator:** search for a direct target read/use edge from the ADC4/`0x0FEE0` state family into normal fuel inputs; retain a bounded negative if absent in the defined search.
4. **Fault response:** for each monitor, trace the post-event branch and prove any substitute value, closed-loop disable, torque/throttle limit or function inhibit. Do not infer fallback behavior from DTC status alone.

No new scanner development is proposed. Reuse the DTC index, writer/caller evidence and existing SH-2 analysis infrastructure. No work order is created or closed by this record.

## 7. Existing evidence anchors

- `FINDINGS/records/FND-000086.md` and `FINDINGS/reconciliations/REC-000091.md` — current conditional ADC4/`0x0FEE0` MAF-source interpretation, P0102/P0103 bridge and PID 0x10 calculation.
- `WO90355_scratch/WO90355_MAF_TRACE.md` — bounded acquisition, P0101 monitor and shared normal-control lookup comparison.
- `EVIDENCE/EL19A_INJECTOR_MAF_K_BACKTRACE_V2.md` — fuel/MAF separation and unresolved global K.
- `EVIDENCE/EL19A_ATUII_CHANNEL8_CLOCK_AND_TP_STATE_INPUT_RECONCILIATION_2026-12-23.md` — FFFF857A query provenance and MAF-to-TP gap.
- `EVIDENCE/WO90366_FINAL_CONSUMER_BACKSLICE_REPORT.md` — target-side consumer boundaries and calibration dispositions.
- `CONTROL/WO90353.md` / `CONTROL/WO90354.md` — typed DTC navigation model and completed endpoint tracer scope.

**Record status:** additive evidence checkpoint only. WO90353/WO90354 lifecycle records are not changed. WO90273 remains IN_PROGRESS. No calibration/XML promotion is authorized by this checkpoint.

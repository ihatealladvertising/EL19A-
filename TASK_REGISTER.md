# EL19A Task Register — Entries 3–7

Recorded 2027-01-01. Entries 1–2 were not supplied; this register records only the supplied entries 3–7.

| ID | Task | Scope | Objective | Outcome / rationale |
|---|---|---|---|---|
| 3 | Fuel and ignition pathway closure | Z07–Z11, plus Z09 | Trace Z07 state consumers into Z08/Z10; close Z10's common-to-Z11 channel boundary; resolve Z09 injector-duration and timer-count-to-time conversion. | Connects calibration surfaces to actual fuel and ignition behavior rather than just identifying tables. |
| 4 | Throttle/torque control | Z14 and Z13 `0x0644B2–0x070000`, `0x05FA70–0x0644B2` | Map APS/TPS/ETC and torque-related consumers; resolve the `FFFF8E22` source and its downstream `0x0EEDE` lookup contract. | Important for throttle response, torque control and pedal behavior. |
| 5 | Monitor/qualification gaps | Z17 `0x090000–0x0AE670` | Map the remaining three gaps and trace selected monitor children into `sub_ABD58`. | Improves diagnostic and protection-gate understanding; less direct tuning payoff than the first four. |
| 6 | Mirror/trustful calibration bank | R14 `0x0119C4–0x012E38` | Establish mirror relationships object by object; avoid assuming every adjacent surface is a live mirror. | Useful for distinguishing primary calibration from secondary copies and related support data. |
| 7 | Startup and infrastructure boundaries | R01/R02 | Close the outer physical boundaries, startup helper around `0x000830`, and the `0x002C00` transition. | Needed for a complete whole-ROM map, but not currently the strongest tuning return. |

## Status

- 3–4: first-four priority; direct tuning/behaviour relevance.
- 5: lower direct tuning payoff than the first four.
- 6: diagnostic/trust-worthiness value; not assumed to be live mirroring.
- 7: whole-ROM completeness; not currently the strongest tuning return.

No work order, ROM, calibration, XML/XDF, A2L, tool, workbook, or ECU state is changed by this record.
# EL19A Static Query Register Map - V2 Addendum

**Disposition:** RECORD_ONLY. Additive register/query lineage extension to the V1 static producer map. No live log, ROM, LST, A2L, XML, or calibration changes. Target and pinned hashes are unchanged.

## New query-register lineages confirmed from pinned listing

| Consumer | Query source | Static transform/path | Remaining boundary |
|---|---|---|---|
| `0x0E700` @ `0x452DA` | U8[`FFFF11B8`] | GBR/base R11=`FFFF1054`; R0=`0x59<<2=0x164` | Writer and semantic meaning of the byte remain open |
| `0x0E708` @ `0x452EE` | U8[`FFFF11BC`] | R11=`FFFF1054`; R0=`0x5A<<2=0x168`; delay-slot U8 extension | Writer and semantic meaning remain open |
| `0x0EA14` @ `0x4605A` | U8 stack `var_1C` | Prior `0x0EA0C` lookup reads signed U8[`FFFF1D3B`], bounds/converts it, and returns the byte staged in stack before the second lookup | Meaning of intermediate curve result remains open |
| `0x0EE28` @ `0x3BEB8` / `0x3F3C8` | min(2*U8[`FFFF1C71`],255) | GBR=`FFFF1C6C`; `0x3F3C8` selects `0xEE08` when `FFFF85FF.bit6` clear and `0xEE28` when set | State producer/physical identity remain open |
| `0x0EE28` @ `0x3BED6` | U8 stack `var_2C` | Result of `sub_22E10(0xEE08,0x80)`, staged by preceding call | Upstream curve-result meaning remains open |
| `0x0EF9C` @ `0xA8CA0` | U8 stack `var_28` | U8[`FFFF98F0`] is guarded; middle interval is passed through `sub_21AC0(0x0A,(value-0x1E)<<5)`, lower/upper branches give 0/`0xFF` | Source signal meaning and surrounding guards remain open |
| `0x0F6D2` @ `0x59008` | U8[`FFFF84B7`] | Caller reads `FFFF84B4+3`; R6 is query to `sub_22F80`; R5=`0x1128A` is axis pointer | Producer and physical meaning remain open |
| `0x1109A` @ `0x6AF50` | Computed U16 R5 | Callback uses U16[`FFFF13D8`], U16[`FFFF8502`], U16[`FFFF1288`], `sub_21BE4`, and ROM U16[`0x93F4`] before U16 saturation | Upstream writers/units remain open |

These are numeric query origins, not new physical axis identifications. The `FFFF1054` base remains heterogeneous; local offsets and access widths control each read. The `FFFF1C71` state byte and `FFFF84B7` state byte remain raw query inputs with no inferred sensor labels.

## Existing bank-separation invariant retained

- `FFFF8496` is the live two-byte CID 0x1208 value; `sub_20DCE` rolls it to U16[`FFFF8494`] and stores the previous snapshot at `FFFF8498`.
- The separate 96-byte `FFFF8534 -> FFFF84D4` mirror maps source `FFFF856C` to destination `FFFF850C`.
- The separate 40-byte `FFFF85C4 -> FFFF859C` copy maps `FFFF85D1` to `FFFF85A9` and `FFFF85D6` to `FFFF85AE`. The timer-derived source explains `FFFF85AE`, not `FFFF85A9`.
- The `sub_34476` gate remains: `FFFF99E9.bit3` set -> zero write to `FFFF8596`; bit clear -> calculation from U32[`FFFF85E4`] via `sub_21BE4`, then shift right six into `FFFF85D6`.

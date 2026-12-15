# UNM_155 / UNM_156 / UNM_161 — state-gate readers, zero threshold and RAM outcomes

Date: 2026-12-05  
Target: EL19A / 8CMCKRN5 / SH7058  
Source listing: `EL19A_Complete_Disassembly_ANNOTATED_V3_NEXT6_16_ALL_PENDING_ANNOTATIONS.lst`  
Pinned LST SHA-256: `148385bbec91f6a491dcaa403962836f709c2f273df9a17ec51f1dea5f7f4549`  
Reader block: `loc_67D94`  
Source WO: WO90043.

## 1. Reader and surrounding map path

`loc_67D94` first evaluates the Trustful 16×16 map pair:
- Map pointers `0x121C4` and `0x123C4`.
- Shared axes `0x128DE` and `0x12E18`.
- Queries `U16[FFFF1026]` and `U16[FFFF84FE]`.
- Actual `sub_230B0` calls at `0x67DCA` and `0x67DE8`.
- Results stored at `FFFF1732` and `FFFF1734`; weighted combination stored at `FFFF1028` and held in `R13`.

The state-gate path then reads the three unmapped candidates. Pointer-literal locations are not data-read PCs; the corrected actual reads are listed below.

## 2. UNM_161 — zero UWORD threshold at 0x11738

The literal at `0x68000` resolves to `0x11738`. At `0x67E2E`, the code executes `mov.w @r2,r6`, reading a UWORD_BE from `0x11738–0x11739`. The target bytes are `00 00`, so the threshold is exactly zero.

The inventory's prior one-byte candidate `UNM_161=0x11739` is the low byte of this halfword, not the start of the reader's object.

The query is `U16[FFFF84FE]`. At `0x67E30`, `cmp/hi` tests whether that query is greater than the zero threshold:
- If `qY > 0`, the branch to `0x67E8E` is taken. The routine writes `FFFF172C=0` and `FFFF172E=qY`, then bypasses the UNM_155 calculation and both UNM_156 thresholds.
- Only `qY=0` can continue into the later state-gate path.

## 3. UNM_155 — scalar byte and companion zero multiplier

The literal at `0x6800C` resolves to `0x11370`; the actual data read is `U8[0x11370]` at `0x67E60`. Its target value is `0xFF`.

The same path also reads companion byte `U8[0x11384]=0x00` at `0x67E56` (offset `0x14` from the `0x11370` data region; this companion is outside the one-byte UNM_155 inventory extent).

The calculation multiplies `U16[FFFF84E2]` by `U8[0x11384]`, so the numerator is exactly zero. `sub_21AC0` is called with divisor `0x64` and numerator zero, returning zero. The `0xFF` byte at `0x11370` is then subtracted from that result; the subsequent nonnegative clamp forces the stored adjustment to zero.

For this path:
- `FFFF172C` is written as zero.
- If the qY-zero path passes the preceding state gates, `FFFF172E` receives the clamped UWORD residual `U16[FFFF1026] - U16[FFFF1028]`.
- If those gates fail, `FFFF172E` remains zero through the qY-zero bypass path.
- For `qY>0`, the earlier UNM_161 branch instead writes `FFFF172E=qY`.

## 4. UNM_156 — two UWORD thresholds and reachability

The literals at `0x68014` and `0x68018` resolve to `0x113C4` and `0x113C6`. The actual reads are:
- `0x67ED8`: `U16[0x113C4]=0x015E` (350).
- `0x67F22`: `U16[0x113C6]=0x02FC` (764).

The four-byte pair is also present at the target-side twin `0x091EE` (UNM_073); keep the two placements separate.

The first threshold compares `qY=U16[FFFF84FE]` with `0x015E`. However, UNM_161 has already restricted this path to `qY=0`. Therefore the comparison is always false when reached; the code sets bit 5 of state byte `FFFF35AC` and branches around the second threshold.

The second threshold at `0x113C6` is consequently unreachable in this reader's control-flow path:
- `qY>0`: UNM_161 exits before either UNM_156 read.
- `qY=0`: the `0x015E` comparison fails and branches around the `0x02FC` read.

No physical units are assigned to either threshold.

## 5. State synchronization and final sink

After the UNM_156 branch, the routine compares `FFFF3589.bit7` with `FFFF35AC.bit5`. If the two state bits differ, it clears both; if they agree, it preserves them.

The residual at `FFFF172E` is read at `0x67FAE` only when the later mode/state gates permit it and `FFFF35AC.bit5` is clear. Otherwise the routine selects `U16[FFFF1026]`. The selected value is stored at `FFFF1730`.

The later gates include:
- `U8[FFFF988A]` values 1 or 4;
- `U8[FFFF98B5]` value 3;
- `FFFF8B52.bit3`;
- `FFFF8B51.bit0`;
- `FFFF8CD3.bit7`;
- `FFFF35AC.bit5`.

## 6. Corrected inventory attribution and disposition

- UNM_155: actual data read `U8[0x11370]` at `0x67E60`; companion `U8[0x11384]` at `0x67E56`.
- UNM_156: actual UWORD reads at `0x67ED8` and `0x67F22`; pointer literals `0x68014/0x68018` are not reader PCs.
- UNM_161: actual UWORD read at `0x67E2E` begins at `0x11738`; the old `0x11739` byte candidate is only the low byte.

Keep the raw constants and their state effects separate. Do not infer sensor/control units, do not promote these to XML, and do not merge UNM_073 with UNM_156. The second UNM_156 threshold is a statically bypassed branch in this reader. No XML change.

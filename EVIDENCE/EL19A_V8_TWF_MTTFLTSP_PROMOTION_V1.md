# V8 Tier-B SH7058 consensus promotion — mTFLTSP TWF time-constant candidate

**Date:** 2026-12-06  
**Work order:** WO90220 (existing P0 integrator; remains IN_PROGRESS)  
**Disposition:** provisional `[P]` / `[SH7058-CONSENSUS]`; `is_target_proof=false`.

## Independent SH7058 donor convergence

EL19A `0x0E7D0` is 8×1 UBYTE_BE, exact payload `05 06 07 08 09 0A 0B 0C`, SHA-256 `a6f12f405cc3dab754664147cb8562b1ca2c6e3ede35c3f0ca81d7a583287725`. The WO65324 crosswalk records the same 8-byte payload, geometry and `mTFLTSP` symbol in both V6 and Juke SH7058 A2Ls.

- V6 A2L `EVIDENCE/side project/64811000p2_m.a2l`, SHA-256 `6c1248fb0acf5e80a77ff470cf8e14cda97260b291a556f330967748a7b30a88`, object `0x0000D0C6`; paired HEX SHA-256 `8cf39f78efc67f6ae162386454c121fcc6be4771fd624150ca7c2b4102679c0a`.
- Juke A2L `EVIDENCE/RFCC_2XHK19BDF1.a2l`, SHA-256 `0ad173da11676ef6504bfde507f4c172c45ca3adda1d466a6b13dd61ee5a5d9d`, object `0x00011E3C`; paired S19 SHA-256 `a3bac2abaffd71fee628419903e9422116047d87663f41148c928668a6613352`.
- Both A2Ls use `COMP_0149`, RAT_FUNC coefficient `0.000488282`, unit dash / unitless.
- Both declare an 8-point fixed axis 0..0.875 step0.125, unit `1` (V6 `COMP_0324_S`; Juke `COMP_0424_S`; both coefficient 0.125).

## EL19A lookup and reversible display

Target `sub_3723C` calls `sub_22DF8` at `0x37F64`; r5/r6 derive from `FFFF857A`. The documented helper contract is fixed raw grid `0,32,...,224`; multiplying by `0.00390625` maps exactly to donor `0,0.125,...,0.875`.

RAT_FUNC is physical-to-internal; V8 uses inverse display transforms: curve cells `raw*0.000488282`, unit `1`; static input axis `raw*0.00390625`, unit `1`, with reciprocal write-back expressions.

## Limits retained

The physical meaning and producer of `FFFF857A`, first meaningful return consumer, more specific EL19A functional identity and final control endpoint remain unresolved. `mTFLTSP` / “TWF change time constant table” is a provisional same-architecture donor label, not target-proven semantics. The M4R `Ctp_ajs_etc_coup_clos` shape-only coincidence is excluded. Target bytes and geometry are unchanged.
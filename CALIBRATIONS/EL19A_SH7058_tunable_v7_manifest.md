# EL19A SH7058 Tunable Definition V7 — query-domain correction successor

**Status:** PUBLISHED — additive successor to v6 under the active `dec5-shift` profile. This is the first V7 integration checkpoint; remaining-surface closure in WO90043 continues.
**Target ROM:** `VERSA f501.bin`, FID `8CMCKRN5`, SH705822N, 1 MiB.
**Target ROM SHA-256:** `bfe037e8e6c389e2a90214047058eb6dc3bcaaaac5b5931bf98a3f5d9f64fd6a`.

## Lineage and structural result

- Source: `EL19A_SH7058_tunable_v6.xml` (316 top-level calibration objects; v1–v6 preserved).
- Output: `EL19A_SH7058_tunable_v7.xml` (321 top-level calibration objects, 348 axes, 669 inline scaling declarations; zero root-level scaling declarations).
- This successor preserves all 316 v6 roots, changes seven axis views, neutralizes one stale root title, adds raw 8-entry vectors at `0x10BAE` and `0x10BD8`, reclassifies the target-read `0x10BC8` data vector from M4R-only quarantine to raw target evidence, adds target-read raw vectors at `0x0E848` and `0x0E858` with the fixed 0..224/32 query grid, and includes the already documented all-zero constant vector at `0x10C28`; all other existing calibration payloads and geometry are preserved.
- v6 remains byte-for-byte unchanged.

## Mandatory query-domain corrections

1. `0x0A0E2` Y axis `0x0E006`: RPM display removed; raw UBYTE breakpoints retained. The query is the `FFFF85A4` fixed-255 candidate, not a proven RPM signal. The map title is neutralized to remove the stale `Coarse RPM` claim; its existing cell scaling is preserved from v6 and remains subject to separate data-unit verification.
2. `0x0AFF2` X/Y axes `0x0E5C8` / `0x0E5CC`: both RPM labels removed; raw UBYTE breakpoints retained with the same fixed-query qualification. The map's flat payload remains quarantined as a constant surface.
3. `0x0B012`, `0x0B112`, `0x0B212` Y axis `0x0E0BE`: RPM display removed; raw UBYTE breakpoints retained. The known writer/mirror evidence supports a fixed-query candidate, not RPM.
4. `0x0A552` Y axis `0x0E291`: reader comparison is ×4. The XML now expresses only the raw query-coordinate transform `x*4` / `x/4`; no RPM, load, temperature or other physical unit is assigned. X remains raw.
5. `0x0A272`, the three ignition maps, and the independently supported RPM vectors on `0x0B756` / `0x0B956` are not changed by this correction.

## Evidence and limits

- WO90088 / WO90089: dimension-specific axis-domain reconciliation and the FFFF85A4 constant-255 correction.
- WO90090 / WO90091: helper multipliers are query-coordinate transforms; the CD56 / 11FC4 row/column assignments use V2 registers. Unresolved FFFF13D8 / FFFF196C producers remain unresolved and are not borrowed by analogy.
- WO90043: FND-000042 confirms `0x10146` as an all-FFFF threshold sentinel retained raw/non-tunable; FND-000043/REC-000046 establish `0x10BAE` as an 8-entry direct-index Q15-style coefficient vector, now included raw with selector axis 0–7 and no physical units promoted.
- WO90043 incremental trace: `0x0E848` and `0x0E858` are target-read 8×1 UBYTE vectors selected in `sub_441B0` (call PC `0x44268`, table pointer loads `0x4421E` / `0x44244`) and queried through `sub_22DF8` using `U8[FFFF85A8]` on the implicit `0,32,…,224` grid. Their output is staged at `FFFF1237` and consumed in further signed correction arithmetic that stages `FFFF1239` and `FFFF1D38`; physical identity and query units remain unresolved. Both are included as raw provisional objects.
- The fixed-255 writer's global alternate-writer completeness, callback execution conditions and snapshot freshness/order remain open. This release does not claim every runtime read of FFFF85A4 is always 0xFF.
- No M4R symbol, unit or conversion is promoted.
- RomRaider desktop GUI import has not been performed.

## Regression

The V7 regression asserts all six raw-axis corrections, the `0x0A552` ×4 raw-query-coordinate scaling, retention of unaffected RPM/display domains and ignition-family objects, object-count preservation, the neutralized `0x0A0E2` title, and strict RomRaider XML validation. The axis-only V7 revision passed in GitHub Actions run #477 (ID `47589452145`). The current revision includes five net additions over v6 (`0x10BAE`, `0x10BD8`, `0x0E848`, `0x0E858`, `0x10C28`), reclassifies `0x10BC8`, and retains the 0x10C28 all-zero constant vector. Counts are 321 roots, 348 axes and 669 inline scaling declarations. Full regression run #47592200538 on an intermediate commit had one failure: the preserved-object assertion compared XML sibling whitespace tails after insertion near `0x0E840`. The XML sibling indentation has been normalized and the test now compares table nodes without their sibling tails; a rerun against the corrected commit is pending. This is not a fresh real-ROM `xml-audit`; target-ROM audit remains a separate follow-up. RomRaider desktop GUI import remains unverified.


- `0x10C28` reviewed under FND-000045/REC-000048; both the fixed-query helper and direct-selector reader reach only eight zero UWORD entries. The helper contributes zero and the direct-index subtraction is a no-op. Added under `System & Non-Tunable // Constant Surfaces` with static index 0–7.
- Current V7 category counts: 109 `System & Non-Tunable // Constant Surfaces`, 84 `Unresolved Dynamic Surfaces (SH7058 Raw)`, and 36 `M4R Cross-Arch Quarantined Leads (Raw Only)`.


## Count reconciliation — 2026-12-06

The v7 XML already contains the 0x10C28 all-zero UWORD constant vector documented below, in addition to the four raw additions first listed in the earlier summary. Comparing the parsed root addresses against v6 yields 316 preserved roots plus five additions = 321; immediate child axes total 348 and inline scaling declarations total 669. The original manifest/test count of 320/347/667 omitted this existing 0x10C28 root and its axis/scaling declarations. The XML payload was not changed by this count correction.

## Track 0 hygiene & real-ROM audit — 2026-12-06

- Unified `0x10C28`'s XML `category` attribute from `"System &amp; Non-Tunable // Constant Surfaces"` to `"[System &amp; Non-Tunable // Constant Surfaces]"` (matching all `108` sibling constant surfaces = `109` total) and aligned `tools/test_romraider_xml_export.py` so the full V7 regression passes. No payload, storage address, extent, or axis changed.
- Verified real-ROM `tools/nissan_sh705x_workbench.py xml-audit` against pinned `VERSA f501.bin`: `321 tables, 348 axes, errors=0, warnings=140, unavailable=0, valid=True`.
- Next additive release (`EL19A_SH7058_tunable_v8.xml`, tracked in `WO90220`) promotes `[SH7058-CONSENSUS]` / `[P]` cell scalings, units, and functional categories across the raw functional surface set (`311/321` tables remain `Raw_*` in `v7`).

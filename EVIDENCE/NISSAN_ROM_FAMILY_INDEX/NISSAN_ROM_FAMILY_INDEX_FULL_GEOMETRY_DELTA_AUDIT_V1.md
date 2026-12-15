# Nissan ROM Family Index — Full Geometry Delta Audit V1

**Source run:** [49478190655](https://github.com/ihatealladvertising/EL19A-/actions/runs/49478190655)
**Source commit:** `c8d58ae1ce8ec0244576b6b39ebdd99c404c3102`

## Reconciled image population

- Prior indexed full-geometry image profiles: **559**.
- Current verified full-geometry image profiles: **542**.
- Added image profiles: **1**; excluded from the verified index: **18**.
- Of the exclusions, **17** are the 17 DAT-derived images with decoded-hash identity mismatches; **1** is the 512 KiB EE310 image.
- Full-geometry export unique images: **542**.
- Stage 3 full-corpus unique images: **542**.
- Pinned EL19A target present: **True**, rows: **291**.

The former fixed 541 assertion was stale. The previous 559-profile index included 17 DAT-derived images whose observed decoded hashes do not match the historical source-index expected hashes, plus one 512 KiB EE310 image. The new verified family index excludes those 18 identities, while preserving their raw scan evidence separately. It also adds one new Q1_JA93A image, yielding 542 verified full-geometry profiles.

## Added image

- Image: `ROMIMG:b3276637f0fa79ae`
  - Decoded SHA-256: `b3276637f0fa79ae528eec55fda78a62bf5f72c79146461a4b50023195bef77a`
  - Source paths: EVIDENCE/rr roms/Q1_JA93A.zip
  - Scan datasets: rr_roms_workbench;workbench_structural_catalogue
  - Extracted pin: `{"container_file": {"bytes": 700269, "exists": true, "git_blob_sha256": "a1ae98e8a83144b8c3bc026f214251bb1f0209a3", "path": "EVIDENCE/rr roms/Q1_JA93A.zip", "sha256": "557fb544fb58b87e548d211ddd606b5aa757b9b68883752546186955302390cc"}, "container_sha256": "557fb544fb58b87e548d211ddd606b5aa757b9b68883752546186955302390cc", "decoded_rom_sha256": "b3276637f0fa79ae528eec55fda78a62bf5f72c79146461a4b50023195bef77a", "fid": "7TRKEEJNU2", "source_path": "EVIDENCE/rr roms/Q1_JA93A.zip"}`

## Excluded prior profiles

- `ROMIMG:0fe6450df899e27b` — `dat - Copy.zip::237101FK7C.dat` — decoded SHA-256 `0fe6450df899e27ba724618390b30b85abe67fead21763aaad7c2a03983a2a9b`.
- `ROMIMG:1526e17fdf4a3424` — `dat - Copy.zip::23710BB14E.dat` — decoded SHA-256 `1526e17fdf4a3424fba93dc6675654db98bdfb25c72c2ea065075d5969627b39`.
- `ROMIMG:3379326c7845f7b7` — `dat - Copy.zip::237109AH0E.dat` — decoded SHA-256 `3379326c7845f7b7f5fd3c8b0005ada2fa02526d83ee54200dc6cb408f50fdc6`.
- `ROMIMG:47b575a99ae921b6` — `dat - Copy.zip::23710BB88A.dat` — decoded SHA-256 `47b575a99ae921b63255f119d27210f92d80a89a8380893e4f20c283437c3e1b`.
- `ROMIMG:5b255ef749638b4c` — `dat - Copy.zip::237104ME7C.dat` — decoded SHA-256 `5b255ef749638b4c4ed4f190b272827abae2432ae18b80db9f95a0a0c9618647`.
- `ROMIMG:66078f0f38ae8795` — `dat - Copy.zip::237109SA0A.dat` — decoded SHA-256 `66078f0f38ae87951e7c5d5df9917e93013aedf0ade6329063074c5ebeca35af`.
- `ROMIMG:680be19d3483c0d6` — `EVIDENCE/23710-EE310-07-C11-MR18DE-MT.bin` — decoded SHA-256 `680be19d3483c0d6b338ee7c2f7f9ee176f75469a1393721c74142ab4daa110f`.
- `ROMIMG:699e541ac5ee219e` — `dat - Copy.zip::237109SA1B.dat` — decoded SHA-256 `699e541ac5ee219e2595406a6cd641f306d35634818415102f2af8d84a56d73a`.
- `ROMIMG:83307bfa95e467dd` — `dat - Copy.zip::237104ME3E.dat` — decoded SHA-256 `83307bfa95e467ddc1d820c07ce0706ed9ea0d100366b0f0a9f6c5608f9012d0`.
- `ROMIMG:84daedc5c24cbd3f` — `dat - Copy.zip::23710BB93D.dat` — decoded SHA-256 `84daedc5c24cbd3fe2d95bd9f2efdc578984ed2a001f8423fe716fe2fddce018`.
- `ROMIMG:9b18cb7272983ccd` — `dat - Copy.zip::23710BB27E.dat` — decoded SHA-256 `9b18cb7272983ccd9ab1baa639bcfca404b777333fe190b08bd4ee813551393b`.
- `ROMIMG:9ccbd0671562e709` — `dat - Copy.zip::237109AH1E.dat` — decoded SHA-256 `9ccbd0671562e7096057b551bbacfb3621062ae7e901c69ecf8ad5f8767ab35f`.
- `ROMIMG:bb5037d2720a4b40` — `dat - Copy.zip::237109SA0B.dat` — decoded SHA-256 `bb5037d2720a4b40564d86182763945e7713a681a47c422ca69165ea2a4eb902`.
- `ROMIMG:c10df3d208a163d0` — `dat - Copy.zip::237109AH3E.dat` — decoded SHA-256 `c10df3d208a163d063b963937adf296f10647cd3754042abe91aa59800296aa7`.
- `ROMIMG:c91215dfa7aa1657` — `dat - Copy.zip::237109AH2E.dat` — decoded SHA-256 `c91215dfa7aa165733b9f71de78d9f6150383834d169745a1e68c97078c2ff21`.
- `ROMIMG:d06c032c15d26496` — `dat - Copy.zip::23710BB01E.dat` — decoded SHA-256 `d06c032c15d2649609cecf0467f7d7a1685bc8cffa2d49776dad742b2852b122`.
- `ROMIMG:e17fe4648635a38a` — `dat - Copy.zip::237109SA1A.dat` — decoded SHA-256 `e17fe4648635a38ae637c02994b0bd83eeaeafceb500df9d6f7d1ef23ac138d7`.
- `ROMIMG:e95f06f1def9cf72` — `dat - Copy.zip::23710BB97D.dat` — decoded SHA-256 `e95f06f1def9cf7248e90303c36c5c8e84adf93b2640f16699e841d5e466e84d`.

The 17 DAT profiles' decoded SHA-256 values match the current rerun's observed decoded hashes, but not the historical expected hashes. They remain available in the WO90276 raw scan package and are excluded only from the verified family-index population.

## Stage 3 integrity

- LST table bytes verified: 291; mismatches: 0.
- Candidate components: 49.
- All XML crosswalk rows retain `is_target_proof=False`: True.
- No physical semantics, engineering units, or target-proof claims were promoted by this finalization.

The full scan artifact was generated before this finalization workflow; this workflow validates and publishes that artifact without repeating the 541-image scan.

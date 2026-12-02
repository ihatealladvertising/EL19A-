# Post-2000 Nissan ECM/EPC catalogue seed — 2026-12-02

**Scope:** post-2000 Nissan applications only. This initial bounded seed is a provenance-preserving input to the existing MasterROM application-context provider, not a complete Nissan EPC mirror.

## Sources and extracted records

PartSouq Nissan EPC application/diagram pages:
- TIIDA SEDAN SC11X, MR18DE, General/Asia LHD, BASE, AT, 01.2007. The page lists nine 23710 ECM P/Ns, one 23703 blank ECM P/N and four 23701 ROM-data IDs: [PartSouq TIIDA SEDAN](https://partsouq.com/en/catalog/genuine/diagram?c=NISSAN201809&number=23703EM60A). Exact 237108W94B and 237108W95B each occur in the repository's image-index source paths.
- X-TRAIL T30, QR25DE, General/Asia LHD, SLX, 09.2001–07.2013 catalogue period, ten 23710 ECM P/Ns: [PartSouq X-TRAIL](https://partsouq.com/en/catalog/genuine/diagram?c=Nissan&number=23710EQ510).
- CIVILIAN W41, TB45E, General/Asia LHD, STD, 10.2002–04.2015 catalogue period, eight 23710 ECM P/Ns: [PartSouq CIVILIAN](https://partsouq.com/en/catalog/genuine/vehicle?c=Nissan&cid=&q=&ssd=%24%2AKwFAdGV8QQpAWCElHE5pFRgMLCs1REtGR1VTUBYzD1cbB1ZMCXV4IDI5V15RGQRCQRtIUTM5UF9WG1gHA1AkQERQX1YTTVMbSEFGWVAWFVQRfhtDLDZXXlFGKX9nDUc2VllQQCslaQcVUEcrIl0wOFQHBwwtNDE7UF9WQHR2bTZRWFdFLDkiCXhEAAAAAMqIh5s%24&vid=).
- QASHQAI J10E, HR16DE, Europe RHD, ACENTA, 01.2010–12.2013, EURO4 section with nine 23710 ECM P/Ns; separate VISIA/LHD EURO4 section contains three 23703 blank ECM P/Ns and six 23701 ROM-data IDs. The explicit EURO4 value is retained in the application identity field: [PartSouq QASHQAI ECM](https://partsouq.com/en/catalog/genuine/diagram?c=NISSAN201809&number=22690ED000), [PartSouq QASHQAI blank ECM/ROM-data](https://partsouq.com/en/catalog/genuine/diagram?c=NISSAN201809&number=237031KH0A).

NissanPartsDeal product pages explicitly identify ECM, Lookup Code 22611, model/year/engine fitment, Direct Replacement and replaced P/Ns:
- [Murano 23710-1AL2A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-1al2a.html), 2008–2010 VQ35DE.
- [Rogue 23710-JM71A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-jm71a.html), 2008–2010 QR25DE.
- [Sentra 23710-ZJ71A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zj71a.html), 2009–2010 MR20DE; [ZJ61A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zj61a.html) and [ZJ72A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zj72a.html), 2008–2010 MR20DE.
- [Titan 23710-ZT10A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zt10a.html), [ZT02A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zt02a.html) and [ZT27A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zt27a.html), 2008–2010 VK56DE.
- [Maxima 23710-9N00A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-9n00a.html), 2009–2010 VQ35DE.

## Data contract

The TSV contains one row per explicit part/application/source observation. The importer:
- keeps 23710 ECM P/Ns, 23701 ROM-data IDs and 23703 blank ECM P/Ns in distinct namespaces;
- accepts only dated application periods wholly on/after 2000; pre-2000, cross-boundary and undated records are rejected;
- retains PartSouq catalogue period strings separately from explicit NissanPartsDeal model-year ranges;
- preserves repeated EPC/source rows and section qualifiers;
- attaches claims to indexed ROM images only through exact complete part-number tokens in source paths;
- models replacement chains as directed `SUPERSEDES` relations, not as fitment of the superseded number or firmware equivalence;
- gives vehicle applications a distinct graph identity from MasterROM_ID.

The external TSV is optional for `MasterRomApplicationContextProvider` and `tools/masterrom_application_context.py build`. It never creates or changes MasterROM membership.

## Current exact-image overlap

A direct token scan of all 11,294 indexed images found two exact overlaps in the TIIDA part-number subset:
- `237108W94B` → `ROMIMG:5783e52caf76fb89`, decoded SHA-256 `5783e52caf76fb89739034338efa9a75b9f6ce2ddaf820fe747ab1195e25de88`.
- `237108W95B` → `ROMIMG:8f88386e81f41e4a`, decoded SHA-256 `8f88386e81f41e4a12de09747251e481d36c2198cd1864e7e7d0e1d07c2cf181`.

These are exact application metadata links, not claims that the binaries are identical or that every part number in a single diagram denotes the same calibration state.

**Not done:** no bulk website scrape, no automated resolution of all 8,011 unmatched repository tokens, no fitment propagation along replacement chains, and no year inference from filenames/software chronology. Future acquisition should prioritize exact part numbers already present in the repository, obey source access rules and rate limits, and measure newly resolved image coverage.


## Nissan North America service-bulletin cross-reference

Three first-party Nissan North America bulletins are transcribed as a separate evidence class for current ECM P/N applicability, not as general replacement-part fitment:
- [NTB17-053a](https://static.nhtsa.gov/odi/tsbs/2019/MC-10161342-9999.pdf), Table A printed p.4/10: 2016–2017 Titan (VK56VD), applied vehicles Titan/Titan XD (A61), transmission RE7R01B, separate 2WD/4WD rows.
- [NTB18-050A](https://static.nhtsa.gov/odi/tsbs/2018/MC-10141434-9999.pdf), Table A printed pp.6–7/13: 2014–2017 Rogue with QR25DE (T32), campaign PC633/P8325; only certain vehicles registered in Arizona or Nevada in July 2018. The amended bulletin is dated 2023-03-09.
- [NTB20-021a](https://static.nhtsa.gov/odi/tsbs/2020/MC-10174419-0001.pdf), Table A printed p.3/6: 2019–2020 named applications under campaigns PC734, PM940 and P0A05; eligibility requires Service COMM/DBS verification.

The bulletin addition is **316 source rows** covering **315 distinct ECM part numbers**. Exact full-token comparison against the 11,294-image source-path index finds:
- NTB17-053a: **47** distinct part numbers across **47** image IDs.
- NTB18-050A: **138** distinct part numbers across **138** image IDs.
- NTB20-021a: **28** distinct part numbers across **28** image IDs.

In total, the bulletins resolve **213 distinct ECM part numbers** to **213 unique image IDs**. There is no image-ID overlap with the earlier EPC/replacement-part seed; combined image attribution is **215 unique images**.

All bulletin rows use relation type `SERVICE_BULLETIN_APPLICABILITY`, not `DIRECT_FITMENT`. Source URL, table/page locator, model year, issue/campaign boundary and explicitly stated engine/transmission details are preserved. Bulletin applicability is not full production fitment, supersession, or binary/calibration equivalence. The ledger includes optional `drive_type` and `campaign_id`; Titan 2WD and 4WD claims remain distinct application identities.


## Infiniti North America bulletin cross-reference — ITB17-050B

Infiniti bulletin EC17-031B / ITB17-050B, amended 2023-11-06, applies to 2016–2018 Q50 (V37) and 2017 Q60 (CV37), with applied engine VR30DDTT. Table A lists current ECM P/Ns and instructs technicians to compare the vehicle's current ECM P/N before reprogramming. It applies only to the stated MIL/exhaust-gas-temperature DTC condition (P0544–P0549 and P2080–P2083). These rows are recorded as `SERVICE_BULLETIN_APPLICABILITY`, not universal direct fitment.

The table contains 264 distinct current ECM numbers. Exact source-path matching found 240 in the ROM corpus. Of those, **239 remain unmatched to the UpRev crosswalk** and are now added to the existing ledger:
- 2016 Q50: 72 listed, 72 repository matches.
- 2017 Q50: 72 listed, 72 repository matches.
- 2018 Q50: 24 listed, 24 repository matches.
- 2017 Q60: 96 listed, 72 repository matches.
- 24 entries lack an image source-path match; one of the 240 image matches already had an exact UpRev crosswalk match and was not counted in the 239-number expansion.

The 239 added claims resolve **239 previously unlinked image IDs**, with no overlap against the previous external-catalogue image set. The projected combined image coverage is **454 images**. This is application/service evidence only; no MasterROM membership, binary equivalence, calibration identity or supersession is inferred.

Source: [Infiniti ITB17-050B, amended 2023-11-06](https://static.nhtsa.gov/odi/tsbs/2023/MC-10246428-0001.pdf), Table A printed pp.5–6/12. Applied vehicles/engine are printed p.1; the P/N check rule is on printed p.4.


## Nissan Rogue Sport + NissanPartsDeal replacement lookup tranche

Nissan bulletin [EC17-033 / NTB17-113](https://static.nhtsa.gov/odi/tsbs/2017/MC-10127471-9999.pdf), dated 2017-11-06, applies to 2017 Rogue Sport (J11). It lists 24 current ECM P/N suffixes in Table A. The bulletin is limited to cold-start/after-soak symptoms after the engine has been off for more than two hours (long crank, engine stall/restart, hesitation, rough idle or misfire); technicians compare the vehicle's current ECM P/N to Table A before applying the reprogramming action. All 24 numbers occur as exact full tokens in 24 distinct image source paths and all 24 remain unmatched to the UpRev crosswalk. They are added as `SERVICE_BULLETIN_APPLICABILITY`, with no engine field inferred.

A targeted NissanPartsDeal lookup also returned [23710-ZX71A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zx71a.html): explicit 2009–2011 Maxima VQ35DE fitment and a replacement list of 23710-ZX71B and 23710-ZX71C. The corpus has an image with source path 23710ZX71C and its suffix is already in the UpRev crosswalk. The new number ZX71A is not in the image corpus; its direct fitment is recorded only for ZX71A. The ZX71A→ZX71B/ZX71C relationships are stored as directed `SUPERSEDES` links, without propagating Maxima fitment or ROM equivalence to ZX71C.

This tranche adds **24 new unmatched part numbers / 24 new ROM-image IDs**, plus one NPD replacement-part source claim. The external ledger now has **639 source claims**. 


## Additional Nissan campaign table lookups

Two more first-party Nissan tables produced exact image-corpus hits:
- [NTB16-073 / campaign R1620](https://static.nhtsa.gov/odi/tsbs/2016/SB-10091322-2280.pdf), dated 2016-07-28, applied to 2015–2016 Altima (VQ35DE only), Juke excluding NISMO RS, 2016 Maxima, 2015–2016 Murano excluding Hybrid, 2015–2016 Pathfinder excluding Hybrid, and Quest. Table A (printed p.9/22) yielded **21 exact still-unmatched part-number/image matches**. The claims retain campaign R1620 and vehicle/engine limitations.
- [NTB22-006 / campaign P1A25](https://static.nhtsa.gov/odi/tsbs/2022/MC-10209066-0001.pdf), dated 2022-02-09, applied only to California-specification 2013–2016 Sentra (B17) SULEV vehicles. Table A (printed p.3/12) yielded **24 exact still-unmatched part-number/image matches**. The rows retain model year and SULEV-only/campaign constraints.

The Versa NTB14-104 table (36 part numbers) and Titan XD diesel NTB24-061 table (20 part numbers) were also checked against the same ROM corpus; neither produced a source-path image match, so no empty-hit claims were added. Combined, the two successful tables add **45 new part numbers and 45 new image IDs**, taking the external-catalogue image set to **523** if the prior 478 links remain unchanged.


### Rogue source reconciliation — correction

The 201 Rogue part-number rows previously attributed to NTB13-054c are now correctly attributed to the amended Nissan bulletin EC18-020A / NTB18-050A (2023-03-09). The complete Table A sequence and all 138 exact ROM-image matches are unchanged. The source's actual scope is a voluntary service campaign for certain 2014–2017 Rogue (T32) vehicles with QR25DE that were registered in Arizona or Nevada in July 2018, under PC633/P8325; eligibility must be checked in Service COMM/DBS. The previous hot-ambient hesitation/engine-stall description was incorrect and has been removed from these 201 claims.


## Sentra hot-ambient bulletin and Pathfinder parts-chain lookup

- [Nissan EC16-026b / NTB16-086b](https://static.nhtsa.gov/odi/tsbs/2018/MC-10138224-9999.pdf), amended 2018-04-19, applies to 2013–2014 Sentra (B17) when the engine turns off or hesitates while accelerating from a stop in ambient temperatures of at least 100°F, and can be restarted. Its amended Table A (printed p.5/11) contains the exact current ECM number list. Ten table numbers occur in the image index, remain unmatched to UpRev and were not already in the ledger: six MY2013 and four MY2014. They are added as condition-specific `SERVICE_BULLETIN_APPLICABILITY`; no engine code is inferred.
- [NissanPartsDeal 23710-ZL93A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zl93a.html) explicitly identifies 2009–2011 Pathfinder VQ40DE fitment and says ZL93A replaces ZL97A and ZL93C. The image corpus contains ZL97A, not ZL93A. The new ECM's fitment is not transferred to the old ROM image; the source produces a directed `SUPERSEDES` relationship only.

This adds **10 new exact image IDs** and one replacement-part claim. The external evidence ledger now contains **695 claims**. 

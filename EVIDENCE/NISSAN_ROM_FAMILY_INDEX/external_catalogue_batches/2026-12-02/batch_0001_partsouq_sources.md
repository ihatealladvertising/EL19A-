# PartSouq EPC batch 0001 — source and retrieval notes

**Batch:** 0001 · **Targets:** 20 · **Date:** 2026-12-02  
**Disposition:** 20 `PAGE_UNAVAILABLE`; 0 positive EPC claims accepted.

## Provider method verified

PartSouq's official product-search page exposes a field for “Part number or VIN/frame” and explains that the store can search by a part number. Its FAQ explicitly describes searching by the part number of a specific spare part and says the product detail page provides availability and product information.

- [PartSouq product search interface](https://partsouq.com/es/shop/product/index) — the search field is shown in the page body.
- [PartSouq FAQ — search by part number](https://partsouq.com/en/how-to-place-an-order-on-the-partsouq-com-368.html).
- [Observed PartSouq exact-search route example](https://partsouq.com/es/search/all?q=0442812250) — a PartSouq result page reached from the product search interface, demonstrating the `/es/search/all?q=` route.

## Batch query results

Exact P/N searches were issued for all 20 batch targets using the PartSouq domain and complete part-number token. No exact target listing was returned by the indexed search results. The corresponding `/es/search/all?q=<part-number>` URLs were attempted, but direct query pages were inaccessible through the current retrieval interface. Because no target-specific PartSouq product/diagram page could be inspected, none of these are labelled “not found in checked pages”; each is retained as `PAGE_UNAVAILABLE`.

| Rank | Part number | Outcome | Attempted PartSouq query |
|---:|---|---|---|
| 1 | `23710LC51A` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC51A) |
| 2 | `23710LC51B` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC51B) |
| 3 | `23710LC51C` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC51C) |
| 4 | `23710LC51D` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC51D) |
| 5 | `23710LC52B` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC52B) |
| 6 | `23710LC52C` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC52C) |
| 7 | `23710LC52D` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC52D) |
| 8 | `23710LC52E` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC52E) |
| 9 | `23710LC57E` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC57E) |
| 10 | `23710LC58D` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC58D) |
| 11 | `23710LC58E` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC58E) |
| 12 | `23710LC59D` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LC59D) |
| 13 | `23710LD43A` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD43A) |
| 14 | `23710LD43B` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD43B) |
| 15 | `23710LD43C` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD43C) |
| 16 | `23710LD43D` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD43D) |
| 17 | `23710LD43E` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD43E) |
| 18 | `23710LD44A` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD44A) |
| 19 | `23710LD44B` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD44B) |
| 20 | `23710LD44C` | PAGE_UNAVAILABLE | [Exact search](https://partsouq.com/es/search/all?q=23710LD44C) |

## Claim disposition

The accepted-claims TSV contains only the canonical header and no data rows. There is no defensible positive `EPC_LISTED_IN_APPLICATION` claim from this batch because no exact PartSouq ECM application page/diagram was retrieved and inspected. No vehicle, engine, market, year, transmission, PNC or trim data is inferred.

**Important:** `PAGE_UNAVAILABLE` means the exact source could not be inspected in this run. It is not evidence that the part number is invalid, unavailable, unsupported, or has no vehicle application.

## Next step

Proceed to WO90010's NissanPartsDeal lookup for the same frozen 20 target numbers. Do not substitute other part numbers. PartSouq targets may be retried in a later, separately checkpointed batch/session if its query pages become accessible.

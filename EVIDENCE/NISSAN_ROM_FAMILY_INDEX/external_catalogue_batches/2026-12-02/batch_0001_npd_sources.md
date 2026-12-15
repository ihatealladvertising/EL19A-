# NissanPartsDeal batch 0001 — source and retrieval notes

**Batch:** 0001 · **Targets:** 20 · **Date:** 2026-12-02  
**Disposition:** 20 `PAGE_UNAVAILABLE`; 0 accepted direct-fitment/supersession claims.

## Provider method verified

NissanPartsDeal's product pages expose an explicit search bar (“Search by Part Number, Part Name, or Vehicle”) and product details including full manufacturer part number, product type, `Lookup Code`, `Replaces` and a structured Vehicle Fitment section. A valid claim requires an exact full part-number match and inspection of those fields.

- [NissanPartsDeal example ECM product page — 23710-ZW51A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-zw51a.html) — demonstrates exact product identity, lookup code 22611, replacement list and 2008–2010 Versa / MR18DE fitment.
- [NissanPartsDeal example ECM product page — 23710-EL51A](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-el51a.html) — a separate exact part number and replacement chain, not a match for any batch target.

The exact-site queries and candidate product-page routes were attempted for each target below. No exact NPD page was returned by the site-scoped search; direct candidate product URLs were inaccessible to the current retrieval interface. Similar strings such as `23710-EL51A` and `23710-ZW51A` are not normalized aliases for `23710-LC51A` or any other target and were not accepted as evidence.

## Batch outcomes

| Rank | Part number | Outcome | Attempted exact product page |
|---:|---|---|---|
| 1 | `23710LC51A` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc51a.html) |
| 2 | `23710LC51B` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc51b.html) |
| 3 | `23710LC51C` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc51c.html) |
| 4 | `23710LC51D` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc51d.html) |
| 5 | `23710LC52B` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc52b.html) |
| 6 | `23710LC52C` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc52c.html) |
| 7 | `23710LC52D` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc52d.html) |
| 8 | `23710LC52E` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc52e.html) |
| 9 | `23710LC57E` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc57e.html) |
| 10 | `23710LC58D` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc58d.html) |
| 11 | `23710LC58E` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc58e.html) |
| 12 | `23710LC59D` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-lc59d.html) |
| 13 | `23710LD43A` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld43a.html) |
| 14 | `23710LD43B` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld43b.html) |
| 15 | `23710LD43C` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld43c.html) |
| 16 | `23710LD43D` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld43d.html) |
| 17 | `23710LD43E` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld43e.html) |
| 18 | `23710LD44A` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld44a.html) |
| 19 | `23710LD44B` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld44b.html) |
| 20 | `23710LD44C` | PAGE_UNAVAILABLE | [Attempted URL](https://www.nissanpartsdeal.com/parts/nissan-engine-control~23710-ld44c.html) |

## Claim disposition

The accepted-claims TSV contains only the canonical external-ledger header and no data rows. No target was associated with a vehicle, model year, engine or replacement chain because no exact target product page could be inspected. In particular, no fitment is propagated from a similar-looking P/N or from a replacement chain involving another complete identifier.

**Important:** `PAGE_UNAVAILABLE` records a source-retrieval limitation; it is not proof that an ECM part number is invalid, unsupported, superseded, or has no vehicle application.

## Next step

WO90011 should compile the two bounded provider-attempt packages without adding any positive claims. Keep the canonical external claims ledger unchanged; retain both PartSouq and NissanPartsDeal retry opportunities as unresolved batch outcomes.

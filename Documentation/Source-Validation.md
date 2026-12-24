# Private Source Validation

**Status:** Internal validation report, 2026-12-24. Read-only probes; no accounts created, no contacts made, no partnerships or consent implied, no dataset or model changes.
**Scope:** Candidate private sources listed in `Documentation/Private-Collection-Plan.md`.

## Result summary

- **No directory or registry provides reusable photographs.** CFA, FIFe, GCCF, WCF and PawPeds are reachable reference/identity or pedigree sources only; TICA and LOOF were not usable from this environment; listing/contact pages do not grant image licences. Any breeder photographs require explicit recorded consent through the existing intake workflow.
- **Wikimedia Commons** is usable with reliable provenance/open-licence metadata. After fixing category parsing and transient search handling, the 2026-12-24 rerun staged 10 NFO rows (7 provisional distinct single-cat candidates, 1 multi-cat household, 2 repeat views); Manx and Tonkinese remained at 0 new candidates after gates.
- **Openverse** worked briefly and exposed valid licence/provenance fields, but anonymous quota is exhausted (HTTP 429, retry-after ~83,500 s on all three target queries) and no registered API key exists.
- **Wellcome Collection** API offers open-licensed historical/general images, but almost no breed-relevant photographs and no NFO/Tonkinese/Siberian matches.
- **Smithsonian Open Access API** was reachable with `DEMO_KEY`; only a CC0 1889 Manx etching and a non-media book record appeared, so no usable cat photographs. **Europeana, Library of Congress and TICA** returned HTTP 403; **LOOF** timed out.
- **Direct Flickr is disabled**; Openverse excludes Flickr. **iNaturalist/GBIF** remain wild-Felidae-only and out of scope.

## Repository probes

| Source | Probe (2026-12-24) | Usable photographs? | Provenance / licence | Verdict |
| --- | --- | --- | --- | --- |
| Wikimedia Commons | API HTTP 200. Initial probe missed search results because MediaWiki category titles were not parsed and transient `cirrussearch-too-busy-error` responses aborted search; both fixed. Rerun: NFO 10 rows written (7 provisional distinct single-cat candidates, 1 multi-cat, 2 repeat views); Manx 0 (2 legacy hashes, 1 missing author); Tonkinese 0 (2 legacy hashes, 1 monochrome). | Yes for NFO; **0 usable Manx/Tonkinese candidates**. | Reliable: file page, artist, description URL, licence metadata, categories/tags. Re-check per file. | **NFO candidate route opened; Manx/Tonkinese still exhausted.** |
| Openverse (Flickr excluded) | Brief early probes HTTP 200; 2026-12-24 rerun HTTP 429 `retry-after` 83,529-83,532 s on NFO, Manx, Tonkinese queries. No registered key. Flickr excluded from allowed providers and gated on responses. | Potentially yes from non-Flickr providers, but **0 obtained** while throttled. | API returns creator, licence, version, landing page, source; landing page must be stored and rechecked (stale-licence precedent). | **Temporarily blocked.** Retry only after registered key or quota reset; non-Flickr providers are the best open-source route for Manx/Tonkinese lockbox gaps. |
| Wellcome Collection API | `images?query=cat` HTTP 200 (1,190 results). Breed queries: Manx 68 (mostly unrelated illustrations/man/cat matches), Siamese 2, NFO 0, Tonkinese 0, Siberian 0. | Only general/historical images; no breed-specific relevant photographs found. | Per-item credit, IIIF image endpoint and licence/access fields (e.g., CC BY 4.0); reliable when open. | **Low relevance.** Not useful for breed/lockbox gaps. |
| Smithsonian Open Access | Website returned HTTP 403, but API worked with `DEMO_KEY`: NFO/Tonkinese returned a book record with no media; Manx returned a CC0 1889 etching, not a photograph. | No usable cat photographs. | Open Access metadata marked CC0 where media exists. | **Low relevance; not usable for specimens.** |
| Europeana | HTTP 403; API key needed. | Unverified. | Per-item rights metadata varies; cannot validate without API access. | **Unavailable without key; not a priority.** |
| Library of Congress P&P | HTTP 403 for photo JSON/API. | Unverified/unavailable. | Public-domain items possible, but historical and rarely breed-verified. | **Not usable from this environment; low fit.** |
| Direct Flickr / Flickr Commons | Direct collection disabled by policy; Openverse excludes Flickr. | Not collected. | Item rights vary; cannot bypass policy. | **Do not enable without explicit approval.** |
| iNaturalist / GBIF | Wild Felidae staging only; out of scope for domestic breeds. | Not applicable to this plan. | Open licences only in staging. | **Out of scope.** |

## Directory, registry and pedigree probes

| Source | Probe | Photographs / licence? | Relevance |
| --- | --- | --- | --- |
| CFA (`cfa.org`, breed pages) | HTTP 200. | No reusable image licence or breeder consent; standards and club/breeder resources only. | Breed-standard and cattery/name verification support if a consented submission arrives. |
| TICA (site and breeder listings) | HTTP 403 from this environment (search confirms listing pages exist). | Listing/directory content, not an image repository; no licence. | Potential cattery/breeder references only; **no contact made**, no consent. |
| FIFe (`fifeweb.org`, cattery names) | HTTP 200. | Registry/cattery-name lookup; no reusable photographs or image licence. | Cattery-name validation support. |
| GCCF (`gccfcats.org`) | HTTP 200. | Registry/club information; no image licence. | UK cattery/breed identity support. |
| WCF (`wcf.de`) | HTTP 200. | Member-club/breeder information; no image licence. | European cattery/identity support. |
| LOOF (`loof.asso.fr`) | Connection timed out. | Unverified; not usable. | Not currently accessible. |
| PawPeds (`pawpeds.com`, databases) | HTTP 200. | Pedigree/health databases for NFO, Siberian, Tonkinese; **no photographs or image licence**. | Pedigree/individual/cattery corroboration only; no bulk extraction; requires a real submission to verify. |

## Candidate staging outcome (2026-12-24)

- Separate staging workflow (`backend/scripts/stage_private_candidates.py`) excludes authors, titles and hashes from `breed-v1`, `breed-v2-test` and all frozen snapshot manifests (1,020 exclusion rows) and never modifies existing datasets, lockboxes or frozen snapshots.
- Commons-only rerun after collector fixes: **NFO 10 rows staged** (7 provisional distinct single-cat candidates, 1 multi-cat household, 2 repeat views; all pending/unverified); **Manx 0** (2 legacy validation-fixture hash overlaps, 1 missing attribution); **Tonkinese 0** (2 legacy validation-fixture hash overlaps, 1 monochrome).
- Openverse retried for NFO/Manx/Tonkinese and still blocked by HTTP 429 quota throttling; no key configured. Flickr excluded.
- The Manx lockbox floor gap (4 valid author groups, 1 below floor / 6 below target) and Tonkinese target gap (8 author groups, 2 below target) remain **open** until Openverse access returns or a real consented breeder submission arrives.
- Detailed candidates, rejected rows and remaining gaps: `Documentation/Private-Collection-Run-2026-12-24.md`.

## Stage-separation rule for new candidates

Every staged candidate is tracked in four independent stages (`tracking.jsonl` generated by the staging script):

1. **Collection:** file downloaded, hashed and stored with source metadata; `review_status=pending`, `label_confidence=unverified`, `individual_id=null`, `training_eligible=false`.
2. **Human verification:** separate reviewer decision; collection never verifies or promotes.
3. **Specimen identification:** separate evidence-backed `individual_id`/`cattery_id` assignment; unknown remains `null`; never inferred from author/title alone.
4. **Training eligibility:** separate derived status after human verification, asset-type, licence and consent checks; staging rows are always ineligible until explicitly imported into an approved root.

## Licence/provenance requirements reconfirmed

- Accept only open licences: CC0, public domain, CC BY, CC BY-SA (no NC/ND/all-rights-reserved/unknown).
- Missing author or licence fails automatically; every row needs title, author, licence, upstream description/landing URL and stored hash.
- Re-check the upstream page for Openverse/aggregator rows; store the upstream landing page URL.
- Breeder/private sources require registered contributor, active `machine_learning` consent, registered animal/cattery, photographer/date/reference; never treat public visibility or directory listing as permission.
- Do not contact any source; do not create accounts; keep the collection private.

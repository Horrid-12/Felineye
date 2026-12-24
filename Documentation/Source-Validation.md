# Private Source Validation

**Status:** Internal validation report, 2026-12-24. Read-only probes; no accounts created, no contacts made, no partnerships or consent implied, no dataset or model changes.
**Scope:** Candidate private sources listed in `Documentation/Private-Collection-Plan.md`.

## Result summary

- **No directory or registry provides reusable photographs.** CFA, FIFe, GCCF, WCF and PawPeds are reachable reference/identity or pedigree sources only; TICA and LOOF were not usable from this environment; listing/contact pages do not grant image licences. Any breeder photographs require explicit recorded consent through the existing intake workflow.
- **Wikimedia Commons** is technically usable and has reliable provenance/open-licence metadata, but adds **0 new independent candidates** for NFO, Manx or Tonkinese after exclusion and quality checks.
- **Openverse** worked briefly and exposed valid licence/provenance fields, but anonymous quota is again exhausted (HTTP 429, retry-after ~84,400 s) and no registered API key exists.
- **Wellcome Collection** API offers open-licensed historical/general images, but almost no breed-relevant photographs and no NFO/Tonkinese/Siberian matches.
- **Smithsonian Open Access, Europeana, Library of Congress and TICA** returned HTTP 403 to this environment; **LOOF** timed out. These are unvalidated or unavailable as collection sources here.
- **Direct Flickr is disabled**; Openverse excludes Flickr. **iNaturalist/GBIF** remain wild-Felidae-only and out of scope.

## Repository probes

| Source | Probe (2026-12-24) | Usable photographs? | Provenance / licence | Verdict |
| --- | --- | --- | --- | --- |
| Wikimedia Commons | API HTTP 200. Candidate scan: Manx 36 listed / 3 fresh authors; Tonkinese 63–67 listed / 3 fresh authors; NFO 61 listed / 0 fresh authors. Staging run: Manx 0 written (1 missing-author licence rejection, 2 legacy validation-fixture hash overlaps); Tonkinese 0 written (2 legacy fixture overlaps, 1 monochrome rejection); NFO 0 fresh. | Technically yes, but **0 new usable candidates** for these breeds. The only fresh files overlapped earlier validation fixtures or failed author/colour gates. | Reliable: file page, artist, description URL, licence metadata (CC BY-SA / public domain found). Re-check per file. | **Exhausted for new independent candidates.** Keep for provenance/verification checks, not more bulk collection. |
| Openverse (Flickr excluded) | Brief early probes HTTP 200; subsequent requests HTTP 429 `retry-after=84414` (~23.5 h). No registered key. Flickr excluded from the allowed-provider filter and gated on every response. | Potentially yes from non-Flickr providers, but **0 obtained** while throttled. | API returns creator, licence, version, landing page, source; landing page must be stored and rechecked (stale-licence precedent). | **Temporarily blocked.** Retry only after registered key or quota reset; non-Flickr providers are the best open-source route for Manx/Tonkinese lockbox gaps. |
| Wellcome Collection API | `images?query=cat` HTTP 200 (1,190 results). Breed queries: Manx 68 (mostly unrelated illustrations/etchings), Siamese 2 (advertising works), NFO 0, Tonkinese 0, Siberian 0. | Only general/historical images; no breed-specific relevant photographs found. | Per-item credit, IIIF image endpoint and licence/access fields (e.g., CC BY 4.0); reliable when open. | **Low relevance.** Not useful for breed/lockbox gaps; possible only for generic archival/colour references, not priority. |
| Smithsonian Open Access | HTTP 403 from this environment; API key not configured. | Unverified. | Open Access items are CC0 when available, but service was not reachable/verified here. | **Unvalidated/unavailable.** Low likelihood of breed-specific individual evidence. |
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

- Created a separate staging workflow (`backend/scripts/stage_private_candidates.py`) that excludes authors, titles and hashes from `breed-v1`, `breed-v2-test` and all frozen snapshot manifests (1,020 exclusion rows) and never modifies existing datasets, lockboxes or frozen snapshots.
- Commons-only run result: **0 Manx, 0 Tonkinese, 0 NFO candidates written**. Breakdown: Manx 1 rejected for missing attribution, 2 legacy-validation hash overlaps; Tonkinese 2 legacy-validation hash overlaps, 1 monochrome rejection; NFO 0 fresh.
- Openverse run not completed because of HTTP 429 quota throttling; no key configured.
- Therefore the Manx lockbox floor gap (4 valid author groups, 1 below floor / 6 below target) and Tonkinese target gap (8 author groups, 2 below target) remain **open** until Openverse access returns or a real consented breeder submission arrives.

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

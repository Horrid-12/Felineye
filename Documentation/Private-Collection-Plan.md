# Private Collection Plan

**Status:** Internal working report, 2026-12-24. Private to Felineye.
**Scope:** Five domestic breeds in `breed-v1` — Manx, Norwegian Forest Cat (NFO), Siamese, Siberian, Tonkinese. Wild Felidae are out of scope and remain untouched.
**Guardrails:** No public release, announcement, promotional material, outreach, or contact with breeders, organisations, photographers, or sources. No invented contacts, partnerships, or consent. No training, production-model change, dataset freeze, or modification of frozen snapshots/lockboxes.

---

## 1. Current dataset status

### Eligible training pool (`backend/datasets/breed-v1/manifest.jsonl`)

- **272 training-eligible images** across 5 breeds; 205 train / 67 val; 221 atomic image groups; 0 unassigned rows / 0 cross-partition groups.
- **19 identified individuals**; **60 identified images**; **212 images (78%) with unknown individual identity**. Image counts are not specimen counts.
- Evidence tiers: **0 breeder-attested**, 16 cattery-documented, 54 named-specimen documented, 10 institutional-documented, **192 category-only (71%)**.
- Source mix: 249 Wikimedia Commons / 23 Openverse (Flickr-origin). 112 unique authors; only 2 catteries (`edenvane`, `van-zuylenhove`, both Tonkinese). 141/272 titles do not name the breed; 249/272 (92%) have a description URL.
- Diversity tags are sparse: 36/272 rows have any tags; 236/272 (87%) lack coat, age, pose, or lighting metadata. Tagged values are unverified collection tags, not curator annotations.
- **Image-count target already met for every breed.** `COLLECTION_TARGET_PER_BREED=30`; all five breeds have at least 35 eligible images. The real deficit is independently identified cats and identity/breed evidence.

| Breed | Eligible images | Identified individuals | Identified images | Unknown ID | Max images/cat | Tagged rows | Category-only evidence | Author groups | Distinctive reliance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Manx | 35 | 2 | 6 | 29 | 4 | 1/35 | 23 | 20 | 29 Wikimedia / 6 Openverse; 2 named series only |
| Norwegian Forest Cat | 59 | 1 | 2 | 57 | 2 | 8/59 | 56 | 20 | Elma household = 28 images (47%); single identified cat |
| Siamese | 86 | 7 | 25 | 61 | 8 | 8/86 | 57 | 40 | 85 Wikimedia / 1 Openverse; includes 10 historical photos |
| Siberian | 42 | 3 | 7 | 35 | 3 | 8/42 | 34 | 15 | 42 Wikimedia only; author concentration (Titkov / Murmur's 8 each) |
| Tonkinese | 50 | 6 | 20 | 30 | 7 | 11/50 | 22 | 11 | 44 Wikimedia / 6 Openverse; 2 catteries; author concentration |
| **Total** | **272** | **19** | **60** | **212** | **8** | **36** | **192** | — | — |

### Independent test lockbox (`backend/datasets/breed-v2-test/manifest.jsonl`)

Live lockbox: 77 candidates reviewed — 60 verified, 13 rejected, 4 ambiguous. Permanent licence exclusions remove 5 non-open Flickr-origin rows, leaving **55 valid rows** (all verified), all with unknown individual identity.

| Breed | Valid test images | Valid author groups | Floor (5) / target (10) | Remaining to floor / target | Source mix (valid rows) |
| --- | ---: | ---: | --- | ---: | --- |
| Manx | 4 | 4 | **below floor** / below target | 1 / 6 | Flickr 4 |
| Norwegian Forest Cat | 12 | 12 | met / met | 0 / 0 | Flickr 5, Wikimedia 7 |
| Siamese | 15 | 14 | met / met | 0 / 0 | Flickr 4, Wikimedia 11 |
| Siberian | 11 | 11 | met / met | 0 / 0 | Flickr 1, Wikimedia 10 |
| Tonkinese | 13 | 8 | above floor / below target | 0 / 2 | Flickr 11, Wikimedia 2 |

- Test author groups are an **upper bound** on independent cats: no valid test row has a confirmed `individual_id`. Every test row uses unknown identity as a singleton group.
- Excluded non-open rows: 3 Manx (A.Davey *Lucy the Cat*, *Kneading Cat* — All Rights Reserved; Anne Worner *May the Force Be With You* — CC BY-NC-SA 2.0) and 2 Tonkinese (Andy Atzert *Catitude*, *Shugo* — CC BY-NC-SA 2.0). They remain excluded via `backend/app/data/license_exclusions.json`.
- Frozen `breed-v2-test-freeze-2026-12-07` (35 rows) is untouched and still verifies; it contains one non-open row (*Shugo*) flagged by the registry, not rewritten.
- Frozen validation (57 rows) is 100% Wikimedia; live validation (67) is 63 Wikimedia + 4 Flickr-origin Tonkinese. Validation/test source mix differs, so calibration transfer remains unstable.
- **Freeze decision remains NO.** `breed-v1` proposed manifest is `PROPOSED_NOT_FROZEN`; readiness is `READY_FOR_APPROVAL_WITH_WARNINGS`, not the v3 bar. No new freeze snapshot is proposed here.

### Licence and intake state

- Cross-dataset licence sweep (2026-12-22, 610 unique rows across v1, v2-test, wild-staging, 5 frozen snapshots): **604 open, 6 non-open, 0 unknown**; the 6 non-open are the 5 registry-excluded rows plus one already-rejected row. Zero active unregistered non-open rows.
- Breeder intake ledgers (`contributors.jsonl`, `consents.jsonl`, `animals.jsonl`, `contributions.jsonl`) are absent from the repository: **0 contributors, 0 consents, 0 animals, 0 contributions**. No breeder rows exist to count.
- Wild Felidae staging (159 rows / 37 species, pending/ineligible) is out of scope and untouched.

---

## 2. Breed-specific collection targets

The binding deficits are **independent individuals**, not total images. Planning targets below align with existing workflow thresholds (5 = measurement floor, 10 = comfortable goal; 30 = existing eligible-image target, already met). They are planning targets only and do not change code, splits, models, or frozen data.

| Breed | Pool identified cats | Additional to floor (5) | Additional to goal (10) | Valid test groups | Additional test groups to floor/target | Collection target |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Manx | 2 | **3** | **8** | 4 | **1 / 6** | Highest priority. New independent cats from new, non-Flickr authors/catteries; test needs ≥1 to restore floor and 6 to target 10. Prefer new catteries/breeders with registry/pedigree evidence and single-cat colour photos. |
| Norwegian Forest Cat | 1 | **4** | **9** | 12 | 0 / 0 | Highest priority for specimen diversity. Avoid more Elma-household images. Need distinct cats from distinct authors/catteries, pedigree evidence, winter/seasonal coat and full-body views. |
| Tonkinese | 6 | 0 | **4** | 8 | 0 / **2** | Priority for new test author groups and cattery breadth; reduce author concentration (`angelaathomas` 3, `Preconscious Eye` 3, `VirtKitty` 2 in valid test). |
| Siamese | 7 | 0 | **3** | 14 | 0 / 0 | Lower immediate urgency; add distinct cats only, plus non-Wikimedia validation diversity if licensed. Improve breed evidence on new rows; do not add more photos of existing named cats. |
| Siberian | 3 | **2** | **7** | 11 | 0 / 0 | Lower urgency for test; pool needs distinct individuals and source diversity (currently 100% Wikimedia). |
| **Total** | **19** | **9** | **31** | — | **1 / 8** | To reach 10 identified cats/breed: 31 new distinct cats. To reach 10 valid test groups/breed: 8 new independent author groups (assuming one new cat per group). |

**Required additional independent individuals (minimum actionable ask):**

1. **Manx: 3 new identified cats** to reach the 5-cat floor, at least **1 new independent lockbox cat/author** to restore the 5-group test floor, and 6 independent test groups to reach the test target. Each must be a new individual with new author/cattery/title/hash, not another photo of the 2 known cats.
2. **NFO: 4 new identified cats** to reach the 5-cat floor (9 to goal). Do not count unknown-ID rows or the Elma household as distinct cats.
3. **Tonkinese: 2 new independent test groups** to reach the 10-group test target (2 new cats with distinct authors); 4 more pool cats to reach the 10-cat goal.
4. **Siberian: 2 new identified cats** to reach pool floor (7 to goal).
5. **Siamese: 3 new identified cats** to reach pool goal; no mandatory test or image count gap.
6. **Validation source diversity:** add non-Wikimedia validation rows (via licensed non-Flickr Openverse or consented breeder contributions) without touching frozen validation or the lockbox.

**Do not prioritise:** more images of already-identified cats (60 identified images already cover 19 cats; per-cat cap is 12), duplicates/near-duplicates (pHash ≤5 rejected), multi-cat households without per-photo subject attribution, wild Felidae, or non-photographic assets.

---

## 3. Useful photographic variations

Because 87% of eligible rows have no diversity tags, the following is a collection wish-list to record per photo via the existing intake fields (`pose`, `lighting`, `coat_pattern`, `coat_color`, `age_class`) — not a reason to re-tag or rewrite existing rows.

**Common to all five breeds:**
- One clearly identifiable single cat per photo; no multi-cat households unless each cat is separately documented.
- Full-body standing side profile (body proportions, legs, tail), front portrait/face, sitting, walking/playing, resting; uncropped whole body plus one face close-up.
- Lighting/setting spread: outdoor daylight, indoor ambient, studio/neutral light; avoid monochrome scans for coat-colour-dependent breeds (existing colour gate rejects greyscale/sepia for new rows).
- Age spread: kitten, adult, senior; coat and body change with age, so record age at photo date.
- Photographer credit, original source/landing page, collection date, licence/consent, and an explicit individual ID reused across that cat's photos.

**Breed-specific emphasis:**

| Breed | High-value variations |
| --- | --- |
| Manx | Tail/body type clearly visible (rumpy, riser, stumpy, longy) in side and rear/three-quarter views; gait/walking; shorthair and longhair (Cymric-type coat) if source-verified; coat colours/patterns (tabby, black/white, calico, tortie, solid, pointed if documented); adult and kitten; single-cat full body. Avoid cropping the hindquarters or hiding the tail. |
| Norwegian Forest Cat | Full-body side/front showing double coat, neck ruff, ear tufts, bushy tail and size; winter vs summer coat; kitten vs adult; common colours/patterns (brown/black tabby, black/white, red, silver, amber, solid); outdoor natural light plus indoor; single-cat photos from new households/catteries. |
| Siamese | Pointed coat pattern and point colour (seal, chocolate, blue, lilac if documented) in colour-balanced daylight; coat darkening with age (kitten vs adult/senior); blue eyes, head/muzzle/ear profile, shorthair body type; full body and face close-up; studio/neutral background for true colour. Historical monochrome rows are weak breed/colour evidence and should not be expanded without strong provenance. |
| Siberian | Full body showing long coat, ruff, bushy tail and size; tabby, bicolor, solid, and colourpoint (Neva Masquerade-type) only when documented; winter/summer coat; kitten to adult; outdoor/indoor; single-cat profile and portrait. |
| Tonkinese | Coat pattern class (mink, colourpoint, solid) and colour (seal, chocolate, blue, lilac, natural/platinum/champagne if source-verified) in neutral daylight; coat length and body type; head/ear profile and eye colour; full-body side and face close-up; kitten vs adult; single-cat photos from new catteries/authors. |

---

## 4. Evidence required to establish breed identity

### Current position

- Labels are human reviewer visual decisions, not pedigree verification. 192/272 eligible rows are category-only evidence; 141/272 titles do not name the breed.
- An `individual_id` is assigned only with evidence of one specific cat across ≥2 rows: named series, same-photo crop pair, or same-session series. **Never** from a single named photo, author alone, generic colour title, or multi-cat household. Unknown stays `null`.
- A `cattery_id` is recorded only when the source states it. Never infer a cattery or individual from author alone.

### Required for new independent cats (priority order)

1. **Registry/pedigree evidence:** registered cat name, registration number, cattery name, breed, and registry/association (e.g., CFA, TICA, FIFe, GCCF, WCF, LOOF, PawPeds pedigree record) linking the individual cat to the breed and cattery; owner/breeder attestation tying the photographed cat to that record.
2. **Breeder/cattery provenance:** cattery ID and breeder reference, active `machine_learning` consent, contributor identity/reference, so the cat is traceable to a source that can confirm identity.
3. **Photo provenance:** photographer (release if photographer ≠ contributor), original filename/date, original source/landing page, licence/consent reference, and an `animal_id` reused across all photos of that cat.
4. **Reviewer confirmation:** breed identification status `confirmed`, `unverified`, or `ambiguous`; only a human reviewer verifies an `unverified` animal/photo; `ambiguous` animals cannot upload until resolved.
5. **Individual linkage:** evidence that photos show the same cat (same session, captions, markings, registry record). At least 2 photos per identified cat is useful for grouping, but only one is required to register an individual; do not create a new ID per image.

### Evidence tiers for planning

- **Strongest:** breeder-attested + registry/pedigree record + cattery + individual ID + explicit consent (currently 0 rows).
- **Strong:** cattery-documented or named-specimen documented with same-cat evidence (currently 16 + 54 rows across pool).
- **Weak:** institutional archival record without breed document (10 rows), category-only (192 rows), generic titles, colour-only tags, author-only assumptions.
- **Not evidence:** model predictions, visual breed similarity, public availability, author match alone, another photo of the same known cat without new identity value.

**Collection rule:** new rows should arrive with stronger evidence than the pool average (at minimum cattery + identified individual + consent; preferably registry/pedigree link). Unknown-identity rows may be retained as unverified candidates but must not be counted as new specimens.

---

## 5. Potential private sources (research only — no contact made)

No individual contacts, partnerships, partnerships-in-progress, or consent records are recorded or implied. All sources below are candidate listing/registry/collection pages for internal evaluation only; licence verification happens per item, and any use of private/breeder material requires explicit recorded consent through the existing intake workflow.

### Breeder and cattery directories

| Source | Access / relevance | Current fit |
| --- | --- | --- |
| TICA breeder listings (`https://tica.org/find-a-cat/find-a-cat-breeder-listings`) | Public breed/cattery listing pages; potential source of cattery names and breeder references for Manx, NFO, Siamese, Siberian, Tonkinese. | Relevance high for identifying catteries/individuals; **no consent exists**, so no collection or contact. |
| CFA (`https://cfa.org/`, breed pages `https://cfa.org/breeds/`) | Breed standards and club/cattery resources; registered breed names and cattery references. | Useful for breed standards and validating cattery names; no image licence/consent implied. |
| FIFe (`https://fifeweb.org/`; cattery names `https://fifeweb.org/cats/cattery-names/`) | Registered cattery-name lookup and member associations. | High relevance for verifying cattery IDs; no breeder contact or image rights. |
| GCCF (`https://www.gccfcats.org/`) | UK governing body; breed standards, club/cattery listings via member clubs. | Relevant for UK catteries/identity; no rights granted. |
| WCF (`https://www.wcf.de/en/`) | Member clubs and breeder/cattery listings. | Relevant for European catteries; no contact made. |
| LOOF (`https://www.loof.asso.fr/`) | French feline registry; breed/cattery references. | Relevant for pedigree/cattery verification; no contact made. |
| National breed clubs/societies listed by the registries | Breed-specific breeder/cattery information for Manx, NFO, Siamese, Siberian, Tonkinese. | Candidate directory layer only; do not harvest contacts or assume participation. |

### Breed registries and associations (identity evidence)

| Source | Relevance | Limits |
| --- | --- | --- |
| CFA, TICA, FIFe, GCCF, WCF, LOOF registries/studbooks | Corroborate registered names, cattery names, registration numbers, titles, breed standards. | Registries do not grant image licences; access to studbook/pedigree data may be private or fee-based. No account/contact created. |
| PawPeds (`https://pawpeds.com/`, databases including `https://pawpeds.com/cms/index.php/en/databases`) | Pedigree/health databases for Norwegian Forest Cat, Siberian/Neva Masquerade and Tonkinese; useful for individual/cattery identity checks and pedigree evidence. | Not an image repository; no photos/consent; use only to verify submitted evidence if a real submission arrives, not for bulk extraction. |

### Existing institutional and photographic collections

| Source | Relevance | Limits |
| --- | --- | --- |
| Wellcome Collection (`https://wellcomecollection.org/`) | Historical cat photographs/illustrations and prints; some open licences (per item; many images are illustrations rather than animal photographs). | Mixed licences; check each item; breed specificity weak; not a source of modern breeder cats. |
| Smithsonian Open Access (`https://www.si.edu/openaccess`) | Digitized collections under CC0 where marked. | Limited breed-specific cat photography; no individual/cattery evidence. |
| Library of Congress Prints & Photographs (`https://www.loc.gov/pictures/`) | Public-domain historical photographs; useful only for archival/breed-history context. | Breed evidence weak; often monochrome and non-photographic for colour-dependent breeds. |
| Wikimedia Commons GLAM/institutional categories | Institutional imports already contribute 10 institutional-documented rows in the pool; categories can hold unused files. | Already heavily mined; 2026-12-22 Commons collection found 0 new authors for Manx/Tonkinese lockbox; verify licence per file. |
| Europeana (`https://www.europeana.eu/`) | Aggregated cultural-heritage images; per-item rights metadata. | Rights vary; rarely breed-verified; check source institution terms. |
| Internet Archive / Flickr Commons institutional collections | Digitized archival photographs and books. | Rights vary; **direct Flickr collection is disabled**; do not re-enable without explicit approval; verify item rights at source. |

### Freely licensed image repositories

| Source | Relevance | Current status / limits |
| --- | --- | --- |
| Wikimedia Commons (`https://commons.wikimedia.org/`) | Currently 249/272 eligible images; still the main open-licence source. | Largely exhausted for new independent authors in Manx/Tonkinese; new files require inspection for author/individual/source diversity; verify licence and upstream page. |
| Openverse (`https://openverse.org/`, API with provider filters) | Cross-repository search; Flickr already excluded via `OPENVERSE_EXCLUDED_PROVIDERS`; non-Flickr providers could add validation diversity and new authors. | **Blocked:** no registered `OPENVERSE_API_KEY`; anonymous search quota exhausted (~24 h). Requires registered key or quota reset; store upstream landing page to avoid stale-licence risk (5 Flickr rows were stale). |
| Wellcome Collection / Smithsonian / Europeana / Library of Congress | Open-licensed institutional images as above. | Low breed-specific yield; check item-level licences. |
| iNaturalist / GBIF | Valid sources for **wild Felidae staging only**; out of scope here. | Do not use for domestic-breed collection in this plan. |
| Flickr direct | Not used. | Direct collection disabled; Openverse Flickr results filtered. |

**Discovery result:** no new source was contacted, no account was created, and no partnership/consent exists. The actionable private-source path is: use registry/cattery listings only to validate identity evidence when a real submission arrives, and use licensed repositories (Wikimedia, non-Flickr Openverse after access is restored) for non-Wikimedia validation diversity. Breeder images require real consent through the existing workflow, not directory scraping.

---

## 6. Collection priorities and tracking

### Priority order

1. **Manx — new independent individuals (highest):** restore lockbox floor (currently 4 valid groups), target 6 new test groups, add 3 pool cats minimum (8 to goal), new catteries/authors, non-Flickr source diversity, tail/body-type documentation.
2. **Norwegian Forest Cat — distinct individuals (highest for identity):** 4 new cats to pool floor (9 to goal); stop adding Elma-household images; require new authors/catteries and pedigree evidence.
3. **Tonkinese — new authors/catteries:** 2 independent test groups to target 10; 4 new pool cats to goal; reduce repeated-author concentration; expand beyond the 2 known catteries.
4. **Siamese — evidence/diversity only:** 3 new cats to goal; non-Wikimedia validation rows if licensed; avoid more photos of known named cats.
5. **Siberian — pool diversity:** 2 new cats to floor (7 to goal); diversify source beyond Wikimedia.

### Per-row tracking requirements (existing fields + intended evidence)

| Field group | Required tracking |
| --- | --- |
| Individual cat | `animal_id` / `individual_id` reused across photos of the same cat; never create per image; reuse cap 12; keep `null` when unknown. |
| Breeder / cattery | `breeder_reference`, `cattery_id`; registry name, registration/pedigree reference in `identification_evidence` when available; never infer from author. |
| Breed evidence | `breed_identification_status` (`confirmed` / `unverified` / `ambiguous`), `identification_evidence`, reviewer decision, source title/caption, registry/pedigree document reference. |
| Appearance | `coat_pattern`, `coat_color`, `age_class` per photo when it differs from animal baseline; body/tail type where relevant (Manx); note uncertainty. |
| Photo conditions | `pose`, `lighting` (plus setting if recorded), single-cat vs multi-cat; collection date; original filename. |
| Provenance | Photographer, original source URL/landing page, retrieval date, method, asset type, SHA-256, pHash, dimensions. |
| Licence / consent | Licence name/version/URL, attribution flag, upstream licence recheck date; consent reference, scope, active/revoked status; photographer release if different from contributor. |
| Split safety | Partition/split, group ID, lockbox flag, independence checks (author/title/hash/individual/cattery/pHash). |

---

## 7. Existing breeder intake workflow audit

**What works as designed:**
- Reviewer-authenticated workflow only; not a public upload endpoint.
- Requires registered contributor, active consent including `machine_learning`, registered animal with `animal_id`, cattery, identification evidence, explicit breed-ID status, photographer, date, and matching consent reference.
- Append-only contributor/consent/animal/contribution ledgers; `ambiguous` animals blocked; uploads enter `pending` / `unverified` / `training_eligible=false`; manual review required.
- Duplicate SHA-256 rejected; near-duplicate pHash ≤5 rejected against same root; per-individual cap default 12; JPEG/PNG validation.
- Revocation blocks new uploads and removes contributor rows from eligibility without deleting provenance; breed scope limited to the five intake breeds (wild Felidae excluded).
- Existing dashboard reports per-breed gaps, specimen/identity coverage, test coverage, source shift, and evidence tiers.

**Actual gaps (no infrastructure rewrite recommended now):**
1. **No real intake data:** `contributors.jsonl`, `consents.jsonl`, `animals.jsonl`, `contributions.jsonl` do not exist in `breed-v1`; zero submissions, zero consents. This is the primary blocker; code cannot substitute for a real breeder contribution.
2. **No separate breeder lockbox path:** documentation says breeder test rows are registered in a separate lockbox root and never uploaded through training intake, but `record_contribution` is a single-root operation tied to the reviewer session and `_root()`; no dedicated lockbox form/route or cross-root duplicate/independence guard exists in intake. A separate root would need manual contributor/consent/animal setup, and duplicate checks only inspect the target root.
3. **Animal evidence/status is free-text and immutable:** `identification_evidence`, `cattery_id`, `breeder_reference`, and `breed_identification_status` have no structured registry-number/document fields, no verification date/reviewer separate from the uploader, and no append-only update path to resolve `ambiguous` or promote `unverified` → `confirmed`. Reusing an existing `animal_id` is rejected, so re-registering would fragment identity.
4. **Photographer rights gap:** consent is contributor-level; `photographer` is required text but there is no separate photographer release or confirmation when the photographer differs from the contributor.
5. **Consent details thin:** only binary status, scope list, free-text `consent_reference`, and timestamps; no stored consent document/hash, terms version, expiry, attribution preference, or explicit licence grant. Exact string match on reference is the only check.
6. **Optional photo metadata / no multi-cat flag:** `pose`, `lighting`, `coat_pattern`, `coat_color`, `age_class` are optional free text; no enumerated vocabulary, no `is_multi_cat`/subject-count field, no body/tail-type field (important for Manx), and animal-level coat/age values can become stale as kittens mature.
7. **Contributor cattery not checked against animal cattery:** upload checks `animal.cattery_id` matches form `cattery_id`, but does not require the contributor's recorded `cattery_id` to match. Cattery IDs have no registry namespace.
8. **EXIF/GPS privacy:** original bytes are written unchanged to `images/contributed/...`; no EXIF/GPS stripping or warning for breeder uploads. Keep provenance hashes, but private breeder location metadata could leak if files are ever shared.
9. **Same reviewer records and verifies:** the existing single-reviewer model lets one session register consent, animal, upload, and review; no second-reviewer confirmation for breeder breed claims. This is a process limitation, not an immediate code change.
10. **Cross-root independence not enforced at collection time:** existing audit scripts can check overlap after the fact, but intake itself does not prevent a new breeder image/author/title from duplicating the live lockbox or frozen snapshots.

**Recommended stance:** do not build new infrastructure before a real submission exists. When the first genuine consented submission arrives, use the existing intake, record registry/pedigree details in `identification_evidence`, require photographer confirmation, keep lockbox rows in a separate root, and run existing overlap/licence audits. Only then decide whether minimal append-only fixes (animal status update, structured evidence fields, EXIF/photographer checks) are justified.

---

## 8. Remaining blockers

- **No registered Openverse API key; anonymous quota exhausted** (~24 h retry). Blocks non-Flickr Openverse collection and additional validation source diversity. Needs registered key or quota reset.
- **No breeder submissions or consent records**; no contact/outreach permitted, so intake cannot produce rows until a breeder voluntarily enters the existing workflow. Required extra Manx/Tonkinese authors and NFO individuals cannot be obtained from this repository alone.
- **Manx below test floor:** 4 valid author groups after exclusions; needs ≥1 new independent group for the floor, 6 for target 10.
- **Tonkinese test below target:** 8 author groups (concentrated authors); needs 2 new independent groups.
- **All 55 valid test rows lack individual identity;** author groups are upper bounds, not confirmed cats.
- **Public sources near exhaustion:** Commons collection produced 0 new Manx/Tonkinese lockbox authors and 0 new NFO training rows on 2026-12-22; direct Flickr is disabled.
- **Licence cleanup needs human reviewer:** the 5 non-open rows remain human-approved in the append-only review log; agents cannot override human decisions. The exclusion registry blocks use, but only a human rejection can clean the review record (if desired).
- **Frozen v2 snapshot contains one flagged non-open row (*Shugo*):** immutable, documented only; not rewritten.
- **Expanded live lockbox unbenchmarked:** no benchmark/freeze until licence, Manx floor, identity, and source/calibration warnings are addressed under separate approval; no threshold tuning on test.
- **No new freeze:** v3 readiness remains `READY_FOR_APPROVAL_WITH_WARNINGS`; `PROPOSED_NOT_FROZEN`; no training or production model changes.

---

## 9. Actionable internal next steps

1. **No outreach:** keep this report internal; do not contact directories, registries, breeders, or photographers; do not create accounts or campaigns.
2. **Unblock Openverse (internal action only):** if a registered API key is added to the environment (or after quota reset), re-run non-Flickr lockbox collection, ensure upstream landing page/licence fields are retained, re-verify licences, and do not freeze.
3. **Accept breeder submissions only through existing consent-gated intake:** when a real, voluntary submission is available, prioritise Manx (new cat + new author/cattery; non-Flickr where possible), then NFO distinct individuals, Tonkinese new authors, Siamese/Siberian distinct cats; require registry/pedigree evidence, cattery/animal IDs, photographer confirmation, and single-cat colour photographs with metadata fields.
4. **Use registry/cattery listings only as internal validation aids** for submitted cattery names/identities; never treat a listing as consent or image licence.
5. **Test additions:** route only new independent cats/catteries/authors into a separate lockbox root with recorded consent; never promote existing rows; keep frozen snapshots byte-identical; verify independence with existing audit scripts before any future approval request.
6. **Re-run existing audits after any addition:** `audit_dataset_licenses.py`, `audit_breed_v3.py --check`, specimen identity coverage; do not alter thresholds/models or freeze data in this plan.
7. **Minimal intake fixes only when real submissions arrive:** decide on append-only animal-status update, structured evidence/registry references, photographer release field, and EXIF/GPS privacy handling; otherwise leave infrastructure unchanged.

---

## References

- `Documentation/Breed-Dataset-v3.md` — pool status, specimen diversity, review/licence audit, freeze decision.
- `Documentation/Specimen-Identity.md` — identity rules, coverage, deliberately unknown subjects.
- `Documentation/Breeder-Collection-Workflow.md` — consent-gated intake workflow and API.
- `Documentation/Dataset-License-Audit.md` — cross-dataset licence sweep.
- `Documentation/Taskflow.md` — roadmap and open blockers.
- `backend/app/services/breeder_collection.py`, `specimen_identity.py`, `breed_evidence.py`, `collection_gap.py`, `breed_v3.py`.
- `backend/app/data/license_exclusions.json` — permanent licence exclusions.
- `Documentation/Source-Validation.md` — 2026-12-24 read-only source validation and staging result.
- `Documentation/Private-Collection-Run-2026-12-24.md` — targeted collection run results, candidates, rejections and gaps.
- `backend/scripts/stage_private_candidates.py` — separate candidate staging root plus four-stage `tracking.jsonl` (collection, human verification, specimen identification, training eligibility).

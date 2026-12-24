# Private Collection Run - 2026-12-24

**Status:** Internal working report. Private to Felineye. No auto-approval, no test-lockbox changes, no training, benchmarking, model change or dataset freeze.
**Scope:** Domestic Norwegian Forest Cat (NFO), Manx and Tonkinese candidates staged through `backend/scripts/stage_private_candidates.py` into `backend/datasets/private-candidate-staging/`.
**Stage rule:** Every row is `review_status=pending`, `label_confidence=unverified`, `individual_id=null`, `cattery_id=null`, `training_eligible=false`. Collection, human verification, specimen identification and training eligibility remain separate stages in `tracking.jsonl`.

## Summary

- **NFO target met provisionally:** 10 candidate rows staged from 7 distinct authors, covering **7 provisional distinct single-cat candidates** (4 named or source-described cats, 3 unnamed cats), plus 1 multi-cat household image and 2 repeat views of already staged cats. All await human review.
- **Manx:** 0 new candidates staged. The 3 fresh Commons hits failed gates (2 legacy validation-fixture hash overlaps, 1 missing attribution). Target remains open: +3 pool cats, at least +1 independent test author group.
- **Tonkinese:** 0 new candidates staged. The 3 fresh Commons hits failed gates (2 legacy validation-fixture hash overlaps, 1 monochrome rejection). Target remains open: +2 independent test author groups.
- **Openverse retried:** HTTP 429 with `retry-after` 83,529-83,532 s (~23.2 h) on all three target queries; no registered key. Flickr remains excluded.
- **No existing dataset, lockbox, frozen snapshot, model or wild Felidae staging was modified.**

## Staged candidates (all NFO, pending review)

Full provenance, categories, tags, descriptions and hashes are preserved in `backend/datasets/private-candidate-staging/manifest.jsonl` and `tracking.jsonl`. The staging image bytes are gitignored under `backend/datasets/private-candidate-staging/images/`.

| # | Staged ID | Source title | Author | Licence | Source URL | Breed evidence | Specimen information (source-attested) | Assessment |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `49512404dec2` | File:Norsk Skogkatt.jpg | Durator | Public domain | https://commons.wikimedia.org/wiki/File:Norsk_Skogkatt.jpg | Desc: Norwegian Forest Cat in snow; categories: Red blotched tabby and white Norwegian Forest Cats, Norwegian Forest Cats in snow | Named **S\* Reedbank Kadrilj** ("Spock"); red tabby/white; snow, single cat | Distinct candidate cat |
| 2 | `22afd8391cb3` | File:Noorse-boskat wikipedia 1.JPG | Wieke de Rijk, Netherlands at nl.wikipedia | CC BY 2.5 | https://commons.wikimedia.org/wiki/File:Noorse-boskat_wikipedia_1.JPG | Desc: "Noorse Boskat, head"; categories: Black tabby Norwegian Forest Cats, Norwegian Forest Cat portraits, Cats with full manes | Unnamed; black/brown tabby with full mane; head portrait, single cat | Distinct candidate cat (no name) |
| 3 | `785eb60c17d7` | File:Famiglia di NFO - Gigante Buono.jpg | Gigante Buono NFO | CC BY-SA 4.0 | https://commons.wikimedia.org/wiki/File:Famiglia_di_NFO_-_Gigante_Buono.jpg | Desc: family of Norwegian Forest Cats; categories: Black tabby Norwegian Forest Cats, Norwegian Forest Cat kittens | Multi-cat household (5 cats visible); no individual attribution | **Not counted as a single distinct cat**; review as multi-cat household |
| 4 | `ee398fba9d9a` | File:Dalaja Doll-norvegien ambre-blotched-tabby-blanc-neige2009b.jpg | Gangburgondes | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Dalaja_Doll-norvegien_ambre-blotched-tabby-blanc-neige2009b.jpg | Desc: Norwegian forest, amber blotched tabby and white, on snow; categories: Female Norwegian Forest Cats, Norwegian Forest Cats in snow | Named **Dalaja Doll**; amber blotched tabby/white; female category; snow, single cat | Distinct candidate cat |
| 5 | `82840c094b61` | File:NorwegianForestCat.jpg | Qualit-E at English Wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:NorwegianForestCat.jpg | Desc: Breed: Norwegian Forest Cat; categories: Black tabby and white Norwegian Forest Cats, Cats of Scotland | Unnamed; black tabby/white; source says age 8, pet, female, Scottish farm, year 2001; single cat | Distinct candidate cat (no name) |
| 6 | `49a242a93b2d` | File:Exposition FIFé Vitré 15.JPG | Abujoy | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Exposition_FIF%C3%A9_Vitr%C3%A9_15.JPG | Desc: blue-and-white NFO at Vitré cat show; categories: Blue and white Norwegian Forest Cats, 2014 Vitré cat show | Unnamed; blue/white; held at 2014 Vitré show, single cat | Distinct candidate cat (no name) |
| 7 | `d7c2da85e522` | File:Norskskogkatt Evita 2.JPG | User Carl-Johan Aberger on sv.wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:Norskskogkatt_Evita_2.JPG | Desc: Norsk Skogkatt, Evita, 5 years; categories: Black blotched tabby and white Norwegian Forest Cats, Norwegian Forest Cats in snow | Named **Evita**; 5 years; black blotched tabby/white; harnessed, snow, single cat | Distinct candidate cat; same cat as row 10 |
| 8 | `acb55f30736f` | File:Exposition FIFé Vitré 03.JPG | Abujoy | CC BY 4.0 | https://commons.wikimedia.org/wiki/File:Exposition_FIF%C3%A9_Vitr%C3%A9_03.JPG | Desc: blue-and-white NFO at Vitré cat show; categories: Blue and white Norwegian Forest Cats, 2014 Vitré cat show | Unnamed; blue/white; same show/handler/markings as row 6 | Repeat view of row 6; not an additional cat |
| 9 | `bbbce5d1b552` | File:Miapicture.PNG | User Seanutbutter on en.wikipedia | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Miapicture.PNG | Desc: "my Norwegian Forest cat Mia"; categories: Black and white Norwegian Forest Cats | Named **Mia**; black/white; single cat | Distinct candidate cat |
| 10 | `e6109ff95152` | File:Norskskogkatt Evita 3.JPG | User Carl-Johan Aberger on sv.wikipedia | Public domain | https://commons.wikimedia.org/wiki/File:Norskskogkatt_Evita_3.JPG | Desc: Norsk Skogkatt, Evita, 5 years; categories: Black blotched tabby and white Norwegian Forest Cats | Named **Evita**; 5 years; black blotched tabby/white; single cat | Repeat view of row 7; not an additional cat |

**Provisional distinct NFO cats:** 7 (rows 1, 2, 4, 5, 6, 7, 9) from 7 authors. Against the request for 4 genuinely new identifiable NFO cats, this meets the target at candidate level only; none are human-verified, assigned `individual_id`s, or added to the training pool.

## Rejected candidates

| Breed | Title | Author | Licence | Reason |
| --- | --- | --- | --- | --- |
| NFO | File:EP-CH Timotei.jpg | *(empty in Commons metadata)* | CC BY-SA 3.0 | Missing attribution/author -> licence gate |
| NFO | File:Norskskogkatt Evita 1.JPG | User Carl-Johan Aberger on sv.wikipedia | Public domain | Toned monochrome -> colour gate |
| NFO | File:Dalaja-Doll-norvégien-ambre-blotched-tabby avec-blanc 2008 (cropped).jpg | Gangburgondes | CC BY-SA 3.0 | SHA-256 overlap with frozen validation fixtures -> legacy overlap |
| Manx | File:Manx kitten.jpg | TheEaterofCorn | CC BY-SA 4.0 | SHA-256 overlap with frozen validation fixtures -> legacy overlap |
| Manx | File:Mayor Stubbs.jpg | Jenni Konrad | CC BY-SA 2.0 | SHA-256 overlap with frozen validation fixtures -> legacy overlap |
| Manx | File:Manx Beatrice.jpg | *(empty in Commons metadata)* | CC BY-SA 3.0 | Missing attribution/author -> licence gate |
| Tonkinese | File:Red Tonikinese.jpg | Danny Darko (talk) | CC BY-SA 3.0 | SHA-256 overlap with frozen validation fixtures -> legacy overlap |
| Tonkinese | File:Position of phrenic nerve in cat.jpg | Julia.cmcf | CC BY-SA 3.0 | SHA-256 overlap with frozen validation fixtures -> legacy overlap |
| Tonkinese | File:Tonkinese cat selfie.jpg | Agrim Kushwaha | CC BY-SA 4.0 | Monochrome -> colour gate |

Two further colour-passing NFO Commons hits were left unprocessed when the 10-row per-breed staging quota filled: `File:Ma'Honey01.jpg` (Gigante Buono NFO, CC BY-SA 4.0) and `File:Dalaja-Doll-norvégien-ambre-blotched-tabby avec-blanc.jpg` (Gangburgondes, CC BY-SA 3.0). Neither is counted as a candidate.

## Source limitations and collector fixes

- **Wikimedia Commons** was the only usable source today. Search intermittently returned `cirrussearch-too-busy-error`; the collector now retries transient API errors and skips a busy query rather than aborting the run. MediaWiki `prop=categories` returns category `title` keys; the collector had only read `*`, which suppressed non-English/localised breed matches and category metadata. Both fixes are covered by tests.
- **Openverse** remains blocked by anonymous quota (HTTP 429, no key); Flickr is excluded from allowed providers and responses.
- **Smithsonian Open Access API** was reachable with `DEMO_KEY` this run: NFO/Tonkinese returned only a library book record with no media; Manx returned one CC0 1889 etching (*Manx Cats--Isle of Man*), not a modern cat photograph. No usable candidates.
- **Wellcome Collection**: no breed-relevant photographs (Manx query returns unrelated man/cat illustrations; NFO and Tonkinese query returns zero).
- **Europeana, Library of Congress, TICA** returned HTTP 403; **LOOF** timed out. CFA/FIFe/GCCF/WCF/PawPeds are identity/pedigree references only, with no image licence or consent. No contacts, accounts, outreach or partnerships created.

## Remaining gaps

- **NFO:** 7 provisional distinct cats staged (target 4 met provisionally); the staged rows must pass human verification and specimen identification before counting as new pool individuals. Pool/identified totals are unchanged.
- **Manx:** 0 new cats and 0 new independent test author groups found. Pool needs +3 cats to floor (8 to goal); live test lockbox remains 4 valid author groups (1 below floor / 6 below target).
- **Tonkinese:** 0 new independent test author groups found. Live test lockbox remains 8 valid author groups (2 below target 10); pool needs +4 cats to goal.
- **Next collection route:** wait for Openverse quota reset / registered key for non-Flickr candidates, or receive real consent-gated breeder submissions. Do not re-enable direct Flickr or scrape directories.

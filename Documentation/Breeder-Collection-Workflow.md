# Breeder-Consented Collection Workflow

**Status:** intake workflow implemented; no production model or training change.

## Guardrails

Breeder intake is authenticated through the existing Dataset Studio reviewer
session. It is not a public upload endpoint. Public availability never implies
permission.

An image requires:

- a registered contributor;
- active consent whose scope includes `machine_learning`;
- a registered individual animal;
- cattery/breeder identification evidence;
- photographer, collection date and consent reference.

Consent is append-only. Revocation blocks new uploads and removes that
contributor's images from training eligibility without deleting images, reviews,
or provenance records.

## Dataset Studio workflow

1. Open **Dataset Review → Dashboard**.
2. Register contributor and record the consent reference (and optional breeder
   reference). The UI records `collection` + `machine_learning` scope.
3. Register each animal once, with cattery identity evidence, breeder reference
   and an explicit breed-ID status (`confirmed`, `unverified` or `ambiguous`).
   Reuse its `animal_id` for additional photographs; do not create a new ID per
   image. `ambiguous` animals cannot upload until the identification is resolved.
4. Upload each photograph with photographer, date, consent reference and the
   optional coat pattern/colour, age class, pose and lighting. It enters the
   existing Dataset Studio queue as `pending`; no review or approval is automated.
   Near-duplicates and repeat series beyond the per-individual cap are rejected.
5. Review with the existing single-reviewer controls. Automated quality flags
   remain separate from human decisions.
6. Use the collection panel to monitor eligible images, unique animals,
   breeders, catteries and photographers, coat/age distributions, training vs
   independent-test coverage, and remaining targets.
7. Revoke consent from the contributor list when requested. Existing records
   remain for auditability but cannot qualify for training.

Target intake breeds are Manx and Tonkinese first, then Norwegian Forest Cat,
Siamese and Siberian, with a default target of 30 eligible images per breed.
Manx and Tonkinese are prioritised because public sources are exhausted and
their v2 test lockboxes have fewer than five independent groups. NFO is also
prioritised for *distinct individuals* because its pool is author-concentrated.
Current gaps are exposed by `/api/dataset-review/gaps`; the contributor
dashboard is `/api/dataset-review/collection-dashboard`.

## Storage

The dataset root stores append-only JSONL ledgers:

- `contributors.jsonl` — contributor identity/reference, breeder reference and creation record.
- `consents.jsonl` — active/revoked consent events, dates, scope and reference.
- `animals.jsonl` — unique animal ID, breed, breed-ID status, cattery, breeder reference and identification evidence.
- `contributions.jsonl` — original filename/hash, perceptual hash, photographer, contributor,
  source, collection date, consent reference, dimensions and stored file.
- `manifest.jsonl` — normal Dataset Studio candidate row plus
  `contributor_id`, `individual_id`, `cattery_id`, `breeder_reference`,
  `breed_identification_status`, `original_filename`, `original_sha256`,
  `phash`, `photographer`, `collection_date` and `consent_reference`.

Images are stored under
`images/contributed/{breed_id}/{original_sha256}.{jpg|png}`. Original bytes are
hashed before storage; duplicate original hashes are rejected. JPEG/PNG
validation and the existing image-size limit apply.

## API

All endpoints require the existing reviewer Bearer session:

```text
GET  /api/dataset-review/collection-dashboard
GET  /api/dataset-review/contributors
POST /api/dataset-review/contributors
POST /api/dataset-review/contributors/{id}/revoke
GET  /api/dataset-review/animals
POST /api/dataset-review/animals
POST /api/dataset-review/contributions   # multipart image + provenance fields
```

No endpoint changes XP, discovery, production inference, model weights or
review decisions. Training remains a separate, explicit freeze/export step.

# Provisioning Runbook — three Meko datapacks

This runbook turns the committed seed into a working demo account. It assumes the seed was
generated with `python3 scripts/generate_seed.py` and that `data/seed/knowledge/**` contains
15 documents.

Status: provisioning was performed manually and the three datapacks exist. This document is
the repeatable record of what was done, for a clean clone or for a judge.

## Prerequisites

* Meko account with API access; API key held only by the runner (`.env`, never committed).
* `MEKO_API_KEY` set in `.env` alongside the three datapack IDs.
* Python 3 and the standard library only for the generator.
* Free-tier quota: 5 datapacks, 500 turns, 5,000 memory adds, 5M tokens, 50MB storage.
  The uploads are the main storage cost; turns are not used by provisioning.

## Datapack map

| Datapack | Documents | Count |
|---|---|---|
| `clinical` | `encounter-PAT-001-notes-1.md`, `-2`, `encounter-PAT-002-notes-1.md`, `-2`, `encounter-PAT-003-notes-1.md`, `-2`, `labs-PAT-001.md`, `labs-PAT-002.md`, `labs-PAT-003.md` | 9 |
| `pharmacy` | `rules-interactions.md`, `rules-allergy-contraindication.md`, `allergy-records.md`, `medications-catalogue.csv` | 4 |
| `billing` | `billing-data-dictionary.md`, `charge-codes.csv` | 2 |

Total: 15 documents. Upload limits are 5MB per file and up to 10 files per batch, so the
three packs can be uploaded in three batches.

## Steps

1. Confirm the generated files exist and are current:
   `python3 scripts/generate_seed.py --check` (expect 15 documents and `CHECK OK`).
2. Create or reuse `clinical`, `pharmacy`, and `billing`. If they exist, reuse them; do not
   create duplicates. Datapacks are identified by ID, not by name.
3. Upload the clinical files to `clinical`, the pharmacy files to `pharmacy`, and the billing
   files to `billing`. Check each upload status is indexed before continuing.
4. Record the three datapack IDs in `.env`:
   `MEKO_DATAPACK_CLINICAL=...`, `MEKO_DATAPACK_PHARMACY=...`, `MEKO_DATAPACK_BILLING=...`.
   Keep the API key out of the repository and out of any transcript.
5. Verify per pack with a small search (or the platform's equivalent) before running the app.

## Verification queries

| Pack | Query | Expected |
|---|---|---|
| clinical | `INR 3.4 high` or `INR` | PAT-002 lab record with INR 3.4, high |
| clinical | `penicillin anaphylaxis` | Should not be the primary hit; allergy detail lives in pharmacy |
| pharmacy | `penicillin anaphylaxis amoxicillin contraindicated` | RULE-101 and PAT-003 allergy record |
| pharmacy | `warfarin ibuprofen major` | RULE-001 interaction rule |
| pharmacy | `metformin lisinopril` | Catalogue entries for both |
| billing | `FICT-002` | Charge code "Lab panel review", 35.00 |
| billing | `billing data dictionary` | Dictionary listing allowed and not-allowed content |

If a query returns nothing while the upload status says indexed, treat it as an indexing lag
or a wrong-pack upload; re-check the pack before retrying the demo.

## Re-provisioning and idempotency

* Re-uploading the same file replaces content; it does not create a second document if the
  platform keys by file identity. If it creates duplicates, delete the old IDs first.
* The generator is deterministic, so a regenerated seed should produce byte-identical files;
  verify with two consecutive runs and a diff.
* After replacing any document, re-run the verification queries above before running the app.

## Failure modes

* **Upload stuck or partial**: check status per file; re-upload only the failed files.
* **Wrong pack**: the app will refuse or return nothing; re-check the ID in `.env`, not the name.
* **Default datapack**: if a datapack ID is missing, the app must fail closed, not fall back to
  a default. Treat that as a bug, not a fallback.
* **Quota exhausted**: provisioning itself should not use turns, but storage limits can be hit
  by duplicate uploads; remove duplicates before retrying.
* **Index lag**: wait and re-query once; do not edit the seed to work around it.

## Record

After provisioning, record the three datapack IDs and the date in the repo's provisioning note
(committed only if it contains no key), so the demo can be reproduced and the clean-clone claim
can be checked.
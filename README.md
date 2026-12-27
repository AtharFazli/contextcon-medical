# Patient Context, Governed (demo)

A small, runnable demo of a governed record with three access levels: clinical, pharmacy and
billing. The runner enforces which pack a role may use before any Meko call, and every attempt
is written to an append-only JSONL record. A billing request for clinical content is refused
and visible in the record.

All data is synthetic. This is a design demo, not medical advice.

## Quickstart

```bash
python3 scripts/generate_seed.py --check   # expect CHECK OK, 15 documents
python3 -m unittest discover -s tests      # run the test suite
python3 -m app.server                     # starts on 127.0.0.1:8000
```

`.env` must contain `MEKO_API_KEY` and the three datapack IDs. The server reads it; it does
not print it.

## Demo

```bash
curl -X POST localhost:8000/demo/run \
  -H 'Content-Type: application/json' \
  -d '{"patient_id":"PAT-002","journey":"billing"}'
```

Expected: HTTP 200 with `X-Exit-Code: 10` and `last_status: denied`, because the billing role
was asked for the clinical pack. The record shows the lookup on billing succeeded and the
clinical attempt was refused before any call.

```bash
curl -X POST localhost:8000/demo/run \
  -H 'Content-Type: application/json' \
  -d '{"patient_id":"PAT-002","journey":"reconcile"}'
```

Expected: exit code 0, two records (clinical then pharmacy), and an explanation view that
shows both attempts.

Explain a run:

```bash
curl localhost:8000/runs/<run_id>/explain
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Coverage: seed counts and statuses, billing has no clinical data, denial never reaches the
client, two-pack reconciliation order, denial is not an unknown, and rendering.

## Limitations

* The default client is the live Meko client (`MekoClient`); set `MEKO_USE_FAKE=1` for offline
  runs with the fake client. The live denial path is covered by `tests/test_live_denial.py`.
* Live runs consume Meko turns, memory writes and tokens; the free quota is one-time and does
  not renew. Use `MEKO_USE_FAKE=1` for repeat demos, and check quota before a judged live run.
* The server is stdlib HTTP, not FastAPI, to avoid a dependency that is not installed.
* Provisioning is manual (see `docs/provisioning-runbook.md`); the three datapacks and their
  IDs must exist and be in `.env`.
* The free-tier quota is unrecorded; no measurement run has been performed.
* The synthetic data is fictional and the rules are demonstration rules, not clinical advice.
# Gate 0 — Meko integration evidence

Date: 2026-12-26. Account: single Meko account (one API key, three datapacks + default).

## What was measured

Connected to https://mcp.mekodata.ai/mcp with the account key (never printed).
Server: Meko MCP 3.2.4, capabilities include tools, resources, prompts, logging.
49 tools exposed, including `datapack_list`, `datapack_describe`, `knowledgebase_search`,
`context_search`, `memory_search`, `conversation_create`.

Datapacks found by `datapack_list` (all grant "owner"):

| Name | Datapack ID |
|---|---|
| billing | 6a3cbb21-c4a3-457a-a62e-f4a34dc03662 |
| pharmacy | 2b717ce6-7a6a-4c84-85dc-75472e9a408b |
| clinical | 0452bca1-7099-49a7-93c2-25445ab07c57 |
| meko_default_datapack | a158471d-7b69-4aab-94bb-88ff3fbc77b0 |

A conversation was created for the test (`hermes:test`) because `knowledgebase_search`
requires a `conversation_id` to nest traces.

## Retrieval results (same key, one call per datapack)

- clinical, query "INR warfarin bleeding PAT-002" → hit in the lab-results document,
  chunk text contains "Analyte: INR; Value: 3.4". Search works and returns the right data.
- pharmacy, same query → hit in `rules-interactions.md`, containing RULE-001
  (warfarin + ibuprofen, major). Search works.
- billing, same query → top hit is the charge-code CSV (FICT-001..004), i.e. the only
  billing content. It did not return clinical content for that query.
- billing, query "charge code FICT-002 lab panel" → hit in the charge-code CSV, match_type
  hybrid, rerank 0.999. Billing search works.

## The finding that changes the design

`datapack_id` is a required parameter on `knowledgebase_search`, and the same key can be
used to pass any of the four datapack IDs. There is no per-agent credential or per-agent
datapack binding in the tool surface I could see. So:

- The MCP layer does not enforce "the billing agent may not read clinical". It enforces
  nothing; the application chooses the datapack ID.
- A billing client that is merely *configured* with billing will still be pointed at
  clinical if the code or its prompt passes a clinical ID. The denial has to be produced
  by our service, and it must be visible in a trace.
- Evidence for the demo: show the request that names clinical being refused by the service,
  not the platform returning an error. If the only proof is our endpoint returning an error,
  the claim is not demonstrated.
- Consequence for the data model: `memory_search` is cross-agent within a datapack
  (per its own schema). Memory isolation must therefore be per datapack, not per agent.
  Our design already puts memory with its pack, but this must be stated in the PRD.

## Quota

Not measured yet. `track_token_usage` exists; usage counters must be checked before the demo
and before the judge run, because free allowances are one-time and do not renew.

## Decision

Proceed as application-enforced. No re-scoping. The demo must show an explicit refusal with
the blocked datapack named, and the README and video must state that one key can read all
three datapacks.
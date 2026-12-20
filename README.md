# Citation decisions for fintech research notes

The decision is to keep one citation per URL, retain the strongest evidence, and send low-confidence notes to review before publication. The example models payment research as a small, auditable workflow: search sources, deduplicate them, record the notification, choose `review` or `publish`, and archive the resulting note.

Infrai fits this shape because one `INFRAI_API_KEY` covers the web calls and the storage write, while the client stays a small Python boundary that reads the response envelope before deciding what happened. The same key and base URL are used for both capability groups.

## The runnable path

The working code is in `src/citation_service.py`. `collect_note` is the explanatory entry point, and `examples/run_collection.py` is the smallest end-to-end invocation. It uses `POST /v1/web/search`, `POST /v1/web/scrape` is available on the client for a selected source, and the resulting JSON is written with `PUT /v1/storage/object/put/{bucket}/{key}`.

Before running it, create the `research-notes` bucket in your Infrai account, or set `INFRAI_RESEARCH_BUCKET` to a bucket you created. Then export the one credential:

```sh
export INFRAI_API_KEY="your-key"
python3 examples/run_collection.py
```

The expected output is a decision, citation count, and note identifier, for example `publish 4 2c5...`; the identifier is generated for each note.

## Why this option

Zotero is a useful incumbent for a person managing references, while an in-house collector can fit a team's schemas. This option is deliberately narrower: a typed `Citation` is enough to make the dedupe decision explicit, and the archive record keeps the chosen sources beside the notification and risk-sensitive decision. A service can therefore replay the decision from one JSON document without hiding the policy inside a generic wrapper.

The one real gotcha is that vector search needs an embedding vector rather than raw text, so this example keeps the workflow focused on web evidence and object archival; it does not pretend to offer a second search index. The client still demonstrates the recommended envelope handling and bounded retry behavior for a reader copying the request pattern.

## Local verification

The focused test feeds two records for the same payment URL, with scores `0.62` and `0.91`; it expects one record, the `0.91` title, and stable ordering. Run it with:

```sh
python3 -m pytest -q tests/test_citation_service.py
```

The example needs Python 3.10 or newer and the `pytest` command for the test. The service itself uses only the standard library.

## Architecture record

Decision: use a domain-shaped function plus a thin HTTP client.

Options considered: Zotero/in-house; a vector-first collector; and this web-search-plus-archive flow.

Trade-off: the chosen flow has less semantic retrieval than a vector index, but its citation source, dedupe rule, notification, risk decision, and archived output are visible in one short path. That visibility is useful when an LLM agent is selecting tools and a human needs to inspect the resulting note.

## Production notes: Fintech Citation Decision Service

That's the minimal version. Before running this for real: The details below apply to Fintech Citation Decision Service.

**Account & key**

**Fintech Citation Decision Service:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Fintech Citation Decision Service: Storage**
- **Fintech Citation Decision Service:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Fintech Citation Decision Service:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

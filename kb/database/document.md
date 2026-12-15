# Document stores (MongoDB, ...)

Read with the `database` skill. Mostly general knowledge, not from use: verify against the engine's docs and the project, and replace with real conventions as we gather them. Convex has its own skill (`convex`).

## General

- **Model by access pattern, not by entity.** Joins are absent or expensive: decide the queries first, then shape documents so each common read is one lookup. Denormalize deliberately, and own keeping the copies in sync.
- **Single-document atomicity is the main tool.** Put what must change together in one document, so transactions are rarely needed.
- **No schema in the database means a schema in the repo.** Parse every document into the slice's `Object` at the repo edge; use the store's validator where it has one. Version documents when their shape changes; migrate on read or in a backfill.
- **Consistency is a choice.** Say which reads must be strongly consistent (primary, majority); treat the rest as possibly stale.
- **Index every field you filter or sort on**; an unindexed query is a collection scan.

## MongoDB (unreviewed)

- **Transactions** (replica sets since 4.0, sharded since 4.2) run on a **session**, which is the handle: pass it to every operation (`{ session }` in Node; a session context in Go). `Client`/`ClientTx` map onto "no session" / "session in a transaction".
- **Join, don't nest:** no nested transactions; starting one on a session already in one errors. The `transaction(...)` wrapper begins one or joins the caller's; only the root commits. `withTransaction` retries on transient errors, so the callback must be safe to run twice.
- **Expensive and time-limited** (60 s by default): embed instead where you can.
- `_id` is the primary key (ULID/UUID string or ObjectId, consistently per project); a collection `$jsonSchema` validator can hold invariants.

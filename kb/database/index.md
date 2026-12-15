# Database

Engine- and language-neutral. Rules by data model live next to this file and load only when relevant ("NoSQL" isn't one model: Mongo and Redis share almost nothing):
- **SQL** (Postgres, SQLite): read [sql.md](sql.md): sqlc-style codegen, query naming, schema conventions.
- **Document stores** (MongoDB): read [document.md](document.md) (largely unreviewed).
- **Key-value / data-structure stores** (Redis): read [key-value.md](key-value.md) (largely unreviewed). Redis's transactions don't roll back, so the transaction rules below don't apply there.

Language specifics: `golang-style`, `typescript-style`. Engine choice: Postgres by default, SQLite for local-first or single-machine tools (`software-craft`).

## Where data access lives

- **Every query lives in the slice's repository layer**, nowhere else. Above the repo, code speaks domain verbs (`Get`, `Put`, `Remove`), never the database's language.
- The repo is the friendly API over raw queries: usually one method per query, but a method may combine several (in a transaction when they must be atomic).
- Typed all the way: queries return the slice's `Object`, converted at the repo edge.
- **The database is precious: sort in the application, not in the database, unless ordering is required for query correctness** (e.g. `LIMIT`/top-K, pagination). Don't add default `ORDER BY` clauses to unbounded reads; instead, put reusable sort comparators/helpers on each slice's `Object` and sort at the application layer where callers actually rely on order. Why: app instances scale horizontally far more easily than a single database, and caching can lose row order anyway, so callers depending on order end up sorting in the app regardless.

## The handle is an argument

- Pass the database handle (connection pool, transaction, or Mongo session) explicitly, right after the context/request argument. Never store it in a struct field, a module-level singleton, or a context value. Only the top-level caller (router, CLI command, job) holds the pool.
- **Why:** a handle frozen into a struct is in one state forever, so the same code can't run both on the pool and inside a caller's transaction. Passing it lets every caller decide.
- **Three handle types**, so the type system checks what a context value can't:
  - `Client`: pool or transaction; the default that most code takes.
  - `ClientTx`: guaranteed to be in a transaction (e.g. `select ... for update`).
  - `ClientPool`: guaranteed not to be (code that must not hold a transaction open).

## Transactions are opt-in, and they nest

- `client.transaction(tx => ...)` (Go: `Transaction(ctx, func(postgresClient ClientTx) error)`) begins a transaction on the pool, or **joins** the one the caller is already in.
- A caller can force code into a transaction; it can never take code out of one. Code inside doesn't know, or need to know, whether it started the transaction.
- **Only the call that began the transaction commits it.** When an inner `transaction(...)` returns, the transaction may well still be open, because a caller above started it. So a repo can stitch several mutations into one atomic call, and a core above it can stitch two repo calls together, without either knowing about the other.
- **No savepoints:** an error anywhere rolls back the whole transaction.
- Name the callback's handle like the outer one (`postgresClient`), so the pool is shadowed and can't be used by mistake inside.
- A transaction is one connection: never use it concurrently. Run parallel reads on the pool.
- Roll back on a fresh context: the caller's may already be cancelled, which is often why it failed.

## Commit hooks

- **`AnteCommit(fn)`** runs just before commit, still inside the transaction, so its error rolls everything back: the place for the riskiest step.
- **`PostCommit(fn)`** runs on the pool once the transaction has committed, and is dropped if it rolls back (e.g. enqueue a job, notify, invalidate a cache only for writes that happened). Its error can't undo the commit, so it surfaces as a distinct `ErrPostCommit`: the writes stand.
- Outside a transaction, both run immediately.

## Use transactions sparingly

Transactions cost throughput and hold locks. Design so you rarely need one: single-statement (or single-document) writes and upserts, idempotent operations with client-generated IDs, invariants as constraints in the schema, `returning *` instead of read-after-write. Reach for a transaction only when several mutations must succeed or fail together. And remember other writers exist (replicas, migrations, people with psql): see `software-craft` on caching.

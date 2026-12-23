# SQL (Postgres, SQLite)

Read with the `database` skill; this adds what's specific to SQL.

## Codegen

- **Gold standard: sqlc-style codegen.** Hand-written `.sql` per slice/table generates typed functions and row types; the repo passes the handle to the generated code and converts rows to the slice's `Object`. Without codegen, hand-written queries still live only in the repo (a query-holder module), never inline elsewhere.
- Generated queries are the raw, granular layer; the repo is the friendly API over them.

## Queries

- **Always `select *` on reads and `returning *` on writes**, with named arguments (`@name`): queries stay general and return whole rows instead of hand-picked column projections rewritten per caller.
- **Prefer multi-row queries (`:many`) over single-row (`:one`) in SQL** — use `unnest(...)` for inserts and `= any(@ids::uuid[])` for selects/updates even when the app currently passes one row. Why: one general SQL query handles both single-row and batch calls without duplicating single- vs bulk-query pairs later.
- **No default `order by` on unbounded reads:** only sort in SQL when the query's semantics depend on order (e.g. `limit`/top-K, pagination). Otherwise sort in the application layer using a helper on the slice's `Object` (see [index.md](index.md#where-data-access-lives)).
- **Separate focused queries (`SelectByService`, `SelectByName`, `SelectAll`) over one catch-all `SelectBy` with optional `coalesce(cardinality(...), 0) = 0 or ...` filters.** Why: separate queries guarantee Postgres uses the exact primary/unique index without `or`-branch planner traps, and keep `sqlc` call sites explicit.
- A query is named after its SQL verb (`SelectOne`, `Upsert`, `Delete`), and the repo method wrapping it has the same name. Above the repo, an `Upsert` is exposed as `Put`.
- `GetOne` returns one; `Get` / `GetBy<X>` return many, in cores and repos. At the API edge, RPC methods may say `List...` (the usual RPC convention) or `Get...`.

## Formatting

- **One clause per line, list items tab-indented below their clause:** `select *` / `from service` / `where ...`, each on
  its own line; an `update ... set` puts each assignment on its own indented line, as do `unnest(...)` columns, `on
  conflict ... do update set` assignments, and every `and` after the first `where` condition. No trailing whitespace.
  Why: a query reads top to bottom like the plan it describes, and adding a column or condition is a one-line diff.

  ```sql
  -- name: UpdateName :many
  update service set
  	name = @name,
  	updated_at = now()
  where service = @service
  returning *;
  ```

## Schema

- Tables are singular (`invoice`, `team`).
- The primary key is named after its table (`invoice.invoice`); a foreign key after the table it points to (`invoice.team`). No `_id` suffix.
- **Store ULIDs in PostgreSQL as `uuid`, not `text`.** ULIDs are 128-bit values whose big-endian byte order matches timestamp order; `uuid` stores 16 bytes binary (smaller indexes, faster joins, native 128-bit validation) and converts to/from canonical lowercase ULID strings at the repo/sqlc boundary.
- An absent value is `null`, never a sentinel like `''` or `0`.
- A value format is a named `immutable strict parallel safe` function used in a check (`check (is_md5_hex(md5_hex))`, `check (is_symbol(name))`), not `create domain`. Why: column names stay semantic (`name`, not `symbol`), columns stay plain `text` (no `sqlc.yaml` domain overrides), and any table reuses the format check without duplicating regexes or length caps.
- **Relational spine, plain Go-validated `jsonb` only for genuine low-volume document config:** keep identity/relationship keys and multi-row lists in real tables/columns. When a single-owner Go service genuinely needs a config blob, use plain Go structs + `encoding/json` (`DisallowUnknownFields()`) + `Validate()` rather than an internal `repo.proto`. Why: avoids proto codegen ceremony on private DB storage while keeping strict validation.
- Encoded values name their encoding (`sha256_hex`).
- Migrations are plain DDL in order; a schema change that existing rows can't satisfy starts nullable/optional, is backfilled, then tightened.

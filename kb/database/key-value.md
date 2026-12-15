# Key-value and data-structure stores (Redis, ...)

Read with the `database` skill. Mostly general knowledge, not from use: verify against the project. Redis is not a document store: it's an in-memory data-structure server, and most of the SQL/document rules don't transfer.

- **Usually not the source of truth.** Treat Redis as a cache, queue, rate limiter, lock or pub/sub, backed by a real database. If it must hold durable data, that's a deliberate decision with persistence (AOF/RDB) configured, written down.
- **Every cached key has a TTL**, and a cached value is a hint with an age (`software-craft` on caching): a miss means "unknown, go to the database", not "absent".
- **Atomicity is per command.** `MULTI`/`EXEC` queues commands and runs them together but never rolls back; `WATCH` gives optimistic retries; a Lua script (or a function) is the way to make a read-modify-write atomic. So the `database` skill's transaction wrapper doesn't apply; design around single atomic commands.
- **Key names are namespaced and typed:** `<slice>:<id>` (`session:01H...`), one data structure per key pattern, documented next to the repo that owns it. Only the slice's repo touches its keys.
- **The client is still an argument** (a `redisClient`), never a global; parse values into typed objects at the repo edge.
- Bound memory: an eviction policy that matches the use (cache: `allkeys-lru`; queue: `noeviction`).

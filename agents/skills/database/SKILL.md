---
name: database
description: "How I access databases in any language and engine: data access only in the repo layer, the handle (pool, transaction, session) passed as an argument, opt-in transactions that join the caller's (only the root commits), AnteCommit/PostCommit hooks, transactions used sparingly. Use whenever writing or reviewing code that reads or writes a database (Postgres, SQLite, MongoDB, ...), designing a schema or data model, or writing migrations. Also read the file for the engine's data model: sql.md (Postgres, SQLite), document.md (MongoDB), key-value.md (Redis)."
---

# database

In this skill's folder, read `database/index.md` (and as needed: `database/document.md`, `database/key-value.md`, `database/sql.md`).

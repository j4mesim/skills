# Go

Conventions for my Go repos. A repo's own `STYLE.md` / `AGENTS.md` wins where it is more specific; read it first.

## Workflow

- **Commits and PRs:** follow the global policy in `AGENTS.md` (PR for every change; the repo's `AGENTS.md` sets who commits and merges).
- **Read the repo's `AGENTS.md` first**; its rules win.

- **Their branch → their checkout; your own work → worktrees.**
  - If the user asks for an edit to the branch they have open, make it in their checkout, on that branch. Keep any uncommitted changes they have there.
  - Everything else goes in a worktree of that repo, never in their checkout: new or stacked PRs, CI, fixing other PRs' conflicts, and side work. Say which worktree.
  - For a submodule repo, use a worktree off its own clone, not off the submodule checkout inside an app.
  - Remove the worktree as soon as its PR is pushed (global rule in `AGENTS.md`), so they can check the branch out.
- **Squash-merge.** For a submodule repo (the shared Go library):
  1. Open its PR.
  2. Pin the app PR to the PR branch's commit.
  3. After the squash, re-pin the app to the squashed commit.
- **In worktrees**, git stamping fails, so set `GOFLAGS=-buildvcs=false`.

## Types and constructors

- **Return the concrete type whenever possible**, constructors (`func NewClient(...) *clientType`) and every other function (`ParseMetadata(...) (*metadataType, error)`), never the interface. Return an interface only where the caller's package must write the type and can't name the concrete one.
  - Go's function types aren't covariant, so where a function type wants the interface (`file.MetadataParser`), keep the function concrete and adapt it where it is wired, with a generic adapter (`file.MetadataParserOf(upload.ParseMetadata)`) that assigns the result only after its error check.
- **Construct structs in one composite literal, not empty-then-mutate.** Compute fields (including `sync.OnceValue` closures that call earlier locals) in local variables first, then return `&domainType{repo, core}` instead of `d := &domainType{}; d.repo = ...; d.core = ...`. One literal keeps every field initialized in one place and avoids mutating a half-built struct.
- **Pointer receivers basically always.**
- **Every unexported struct ends in `Type`**, almost without exception: concrete implementations (`coreType`), but also JSON shapes (`psLineType`), template data (`pageDataType`) and helpers (`groupType`). The suffix says at a glance it's a private struct, not a value or a func.
- **Enums are full enums**, one per file `enum_<name>.go`, never a bare `type X string` with consts, and the Go type name ends in `Enum` (`DialectEnum`, `PubsubModeEnum`):
  - a string type ending in `Enum` and its consts (`DialectEnumPostgres`);
  - `XEnumValues` (every value, in a deliberate order), `XEnumMap` (string → value) and `XEnumMapInverted`;
  - `NewXEnum(string) (*XEnum, error)`, whose error names the valid values;
  - `UnmarshalJSON` that parses through `NewXEnum`, and `String()`.
  Why: the `Enum` suffix distinguishes closed choice types from open string value types at a glance. Every config value that is a choice (an environment variable like `ENV`, a mode, a source) is one, even with no other callers yet. Optional means `*XEnum` (nil when unset), never a magic empty string.
- **Keep the exported surface strict:** a package typically exports an interface (`Core`, `Client`), its `Config` interface when callers supply configuration (`NewClientPool(config Config)`), a constructor returning the unexported concrete type (`NewCore(...) *coreType`), its `Object`, and little else. Why export `Config`: callers and tests implement it to wire constructors, so exporting `Config` lets them name the type and compile-check implementations (`var _ postgres.Config = (*myConfigType)(nil)`).
- **Every `Core` embeds `types.Ready` (which embeds `types.Health`)** (the shared library's `types` package): `Health(ctx) error` verifies initialization and local invariants (for `/healthz`, without hitting remote dependencies), and `Ready(ctx) error` verifies `Health` plus live downstream reachability (for `/readyz`). Ask `domain.Core()` directly instead of adding pass-through `Health`/`Ready` methods to slice `Domain`s; compose checks across cores in parallel with `types.HealthAll` / `types.ReadyAll`. Why: constructors never fail, so probes report initialization and dependency state directly to Kubernetes.
- **Return at most two values:** `T`, `*T`, or `(*T, error)`. A fallible function returns `(*T, error)`, never `nil, nil` (the `nilnil` linter enforces it); constructors can't fail and return `*T`. Wanting three values means a missing type: return a struct (`(*Address, error)`, not `(string, Route, error)`). A result that may legitimately be absent is `(*Box[*T], error)`: the box is never nil, the caller must check what's inside. (`Box` isn't in the shared library yet; add it with the first caller.)
- **Don't dependency-inject a clock (`now func() time.Time`).** Call `time.Now().UTC()` directly on the server — everything server-side is UTC, and injecting a clock adds wiring/health-check noise across constructors and tests for minimal gain.
- **No generic command runners.** Each external system gets a typed client named after it (`crontabClient`, `tailscaleClient`, `dockerClient`), with the commands or API calls inside the client; cores hold typed clients, and each client has a `client_fake.go`. Prefer a real API over shelling out where cheap. Keep logic in pure functions over data and test those.
- **Strict `.golangci.yml` in every repo** (v2): `nilnil`, `wrapcheck`, `mnd`, `errcheck` with blank checks, `gocognit` (at 30 as a sanity check — lower caps force artificial helper splits on flat declarative code like CLI subcommands), `gosec`, `gci`, ... Fix findings; don't loosen the config.
- **Export only what another package uses.** A helper used by its own package and in-package tests stays lowercase (`section`, not `Section`); every export is API someone may come to depend on.
- **A slice's main data type is `Object`** (exported): `machine.Object`, `service.Object`. `Object` is the complete ("Platonic ideal") domain representation of the entity — carrying everything a caller needs, including when an entity merges multiple sources (e.g. `migration.Object` merges a disk `FileObject` with its DB `MigrationRow`). It carries its relations too, loaded by the repo (`service.Object.Grants []GrantObject`); see `software-craft` on complete objects. Name partial or single-source inputs/rows around `Object` (`FileObject`, `MigrationRow`), not the other way around, so callers always reach for `<slice>.Object` first. The package already names it, so `machine.Machine` stutters. If `<slice>.Object` would be ambiguous, the slice name is the problem: name it so it's clear (`dailynote`, not `daily`, which could be a daily note or a daily cron).
- **Files are named after their layer, not the feature:** a slice's core lives in `core.go` (`repo.go`, `service.go`, `handler.go`, `router.go`, `config.go` likewise), tests in `core_test.go`, fakes in `<layer>_fake.go` (`client_fake.go`, `config_fake.go`). Wire/RPC DTOs live beside `router.go` in `router_dto.go` (not a standalone `dto.go`), so their association with the router and RPC layer is clear. The folder already names the feature, so `mount/mount.go` says nothing; `mount/core.go` says which layer you're in.
- **Fakes:**
  - Each fake lives in `<file>_fake.go`, named after the file it fakes (`client_fake.go`).
  - It is built by `NewFakeX(FakeFuncsOptions{...})` and returns the unexported `*fakeXType`.
  - `NewFakeX` fills every unset `FakeFuncsOptions` field once in the constructor with a default func returning `errutils.ErrNil` ("not implemented"), so fake methods never repeat `if f.funcs.X == nil` checks and the same fake doubles as a safe uninitialized stub.
- **Dependency interfaces are never nil.**
  - Every method on a dependency/port interface (`Core`, `Client`, `Repo`, `Router`) returns `error` (so a default stub can always fail cleanly instead of panicking).
  - Name the default error-returning stub `default<Layer>Type` (e.g. `defaultRepoType`, `defaultCoreType`, `defaultClientType`, `defaultTeamDomainType`), or reuse `NewFakeX(FakeFuncsOptions{})`. Constructors (including `NewDomain`) substitute it for any nil dependency via `transform.OrElse` so method bodies never repeat `if c.dep == nil` checks.
  - **Never construct a full/real dependency inside a constructor as a fallback for nil — always default to a fake/stub.** Creating a real instance hides wiring mistakes and couples the constructor to its dependency's concrete setup; a fake fails cleanly with `errutils.ErrNil`.
- **Plain data structs, owned by convention.**
  - A slice's `<slice>.Object` is a plain exported data struct (e.g. `invoice.Object`, `file.Object`), not a sealed interface with getters and a concrete twin. Keep `Object` method-free (pure data) with derived/sub-object fields already populated instead of lazy conversion methods or extra sibling `*Object` variants (`PublicObject`); one general `Object` keeps a slice's API and tests simple. Only the owning slice constructs it in production code; other slices treat it as read-only (tests may construct literals directly).
  - Reserve sealed interfaces (`hashutils.SHA256`, `result.Result`) strictly for small leaf value-objects with format invariants, not domain entities.
- **Parse, don't validate.**
  - Parse untrusted input once at the edge and pass the parsed type inward.
  - Reserve `*Input` + `Parse()` wrapper structs for multi-field payloads with cross-field invariants or non-trivial parsing (`file.PutOneInput` → `*putOneParsedType`). Don't create a slice-local `input.go` just to wrap 1–2 standard typed values (`ulid.ULID`, `*XEnum`, `time.Duration`): pass the typed values directly (reusing the shared library's parsers at the edge) so core methods stay concise and at one abstraction level. No `Validate()` that hands back the same unchecked struct: a parsed type proves the check ran.
- **Optional sealed values are nil interfaces.**
  - Convert them with helpers, never a per-field `if x != nil` block: `hashutils.Nilable(d).Hex()` gives a `*string`, and `hashutils.ParseNilable*Hex(*string)` goes back.
  - Never let a typed nil into an interface: parse into a local, and assign only after the error check.
- **Slices hold values:** return `[]Object`, not `[]*Object`, unless there's a real reason.
- **No magic numbers** (`mnd` on). Make them consts with a reason comment, in a `const` block right after the imports. Prefer stdlib constants (`http.StatusOK`).
- **Tests too: no magic strings or numbers.** Name a fixture's values once in a `const` block and build the fixture and the assertions from them (`fmt.Sprintf` the JSON from the consts, compare against a `want` struct), so a reader sees which values matter. Keep `goconst` on for tests; `mnd` can't check them (go-mnd always skips `_test.go`), so this one is by convention.
- **Config flags have no default in code:** a urfave flag reads its env var (`EnvVars: []string{"MEP_SERVE_PORT"}`) with no `Value`, `Required: true` when the command can't run without it. One variable per value: derive the rest (serve listens on `:port`, the CLI asks `127.0.0.1:port`) instead of a second variable that repeats it.
- **Range over values, not indexes.** Write `for _, v := range xs`, never `for i := 0; i < len(xs); i++` or `xs[i]`.
  - If the slice grows while you loop, drain it in rounds: take the slice, reset it, and range over what you took.
  - Index only when you need a pointer into the slice (`&xs[i]`), or write each result to its own index from a goroutine.
- **Build a list in a named local, then pass it.** Don't nest a long literal list inside a call:
  ```go
  checks := []types.NamedReady{
  	{Name: "upload router", Ready: d.router()},
  	{Name: "postgres", Ready: d.postgresClient},
  }
  return errutils.NoWrap(types.ReadyAll(ctx, checks...))
  ```
  Name the local after what the items are (`checks`), and spread it into a variadic with `...`.
- **Use a shared `RWShared[T]` primitive over raw `sync.RWMutex` + field pairs** for shared cached/mutable values, so locking stays encapsulated in one tested primitive instead of per-struct lock/unlock helpers.
- **No tiny single-use helpers.** Do one-off work inline. A private helper needs reuse or real multi-step work (e.g. at least two calls in sequence) — never extract a single-call passthrough whose only job is wrapping one call's error.
- **Map slices with the shared library's `transform` helpers**, not hand-written convert-and-append loops.
  - Use `Map`, `MapPtr` or `FallibleMapPtr` to match the converter's shape.
  - Use `FallibleMapPtrDeref(rows, rowToObject)` for a `func(*I) (*O, error)` converter.
- **Change the shared library freely:** every app pins a commit, so rename or remove APIs outright, with no deprecated aliases or
  shims. The app that bumps its pin updates its call sites in that PR.
- **A program gets only the database drivers it uses.** Go links only imported packages, but every requirement in a module's `go.mod` enters each consumer's module graph (`go.sum`, MVS version floors, downloads, vulnerability scans). So each driver-backed client in the shared library (`db/postgres` with pgx, `db/sqlite` with modernc, likewise a cloud SDK) is its own nested module, with its own `replace` line in each app that uses it; the root module and engine-neutral packages (`db`, `db/migration`) require no driver. CI keeps a checked-in list of each module's external dependencies, so a driver reaching the wrong module shows up in review. Ordinary libraries (urfave/cli, which every program uses; yaml) need no such split.
- **A feature slice has injected dependencies; pure code goes in the shared library.** An app's `internal/feature/<slice>` exists to wire dependencies (a repo, a client, another slice's core) through a domain. Code with nothing to inject (pure functions over data, formats, protocols such as JWT/JWKS signing and verification) is not an app feature: put it in the shared library, so any app can use it without depending on the app that wrote it first. App-specific *policy* (which issuer, which lifetimes, which keys are active) stays in the app. The exception is app-neutral infrastructure every app needs in the same form, which has dependencies and state but no app's policy: the driver-free contract (`db`), database clients (`db/postgres`, `db/sqlite`), and the single engine-neutral migrator (`db/migration`, `migration.NewCore(dbClient, files)`) live in the shared library too.
- **A `Domain` that would hold only `Core` is dropped:** callers build the core directly (`migration.NewCore(postgresClient)`). A `Domain` earns its place when it wires several cells (a core plus a CLI command, a router, another slice's core), app or shared library alike. Why: a one-cell `Domain` is a layer every caller must learn that adds nothing; the migrator's went once its CLI moved to `migrationcli`.

## Checks and errors

- **Error first, early return; never branch on `err == nil`.** `if err != nil { return ... }`, happy path flat after.
  An error branch is a few lines ending in `return`; answering a failure is one helper call.
- **Separate logical operations with a blank line.** Keep each call paired tightly with its `if err != nil` check, put a blank line between distinct operations, and put a blank line before a trailing `return`. Grouping each step with its error handling and separating steps makes control flow scannable at a glance:
  ```go
  a, err := first()
  if err != nil {
  	return nil, fmt.Errorf("first: %w", err)
  }

  b, err := second(a)
  if err != nil {
  	return nil, fmt.Errorf("second: %w", err)
  }

  return b, nil
  ```
- **Env vars:** the `env` skill. Each core takes a narrow `envInterface` with only the getters it uses (`PostgresURL() (*url.URL, error)`); getters parse on first call and cache; an optional variable returns `(*Box[*T], error)`, empty when absent and an error when malformed.
- **Logging:** structured, one canonical line per request, level from the outcome (the `logging` skill).
- **Answer failures with `ReturnAndLogError(logger, msg, errs...)`** (`rpcutils` / `echoutils`):
  - The logger is the request's (`zerolog.Ctx(ctx)`), carrying its ID, method and path. It is injected, not global.
  - The caller gets `msg`, plus the error's text only for an invalid argument (`errutils.PublicMessage`). The log gets the whole chain.
  - The level comes from the code: Error for 5xx (ours or a dependency's), Info for the caller's.
  - The HTTP helper returns an `*echo.HTTPError`, so middleware sees the failure.
- **The mapping is pure:** `ErrorToCode` / `ErrorToStatus`, first match wins. Cancellation and deadlines come first, then `ErrUpstream` (never the caller's), then the categories.
- **Errors carry their meaning; no mapping tables.**
  - A specific sentinel wraps its category (`fmt.Errorf("%w: invoice", errutils.ErrNotFound)`), so every bespoke error carries it.
  - "What" sentinels (`ErrNilValue`, `ErrUnknownValue`, `ErrParse`) are ours on their own. Code that knows the value was the caller's adds `ErrInvalidArgument`.
  - A fault of ours never wraps `ErrInvalidArgument`.
- **A dependency's error is never the caller's.**
  - Every remote error carries `errutils.ErrUpstream`.
  - A core that turns a dependency's answer into a caller meaning returns its own sentinel without `%w`-wrapping the dependency's error.
- **Wrap by default — including same-package private/inner helpers; keep `errutils.AlreadyWrapped` rare.** Every error return (whether from another package or an unexported helper like `c.load(...)`) should check and wrap with operation context (`fmt.Errorf("<operation and key inputs>: %w", err)` — e.g. the command/resource/target) rather than writing a bare `return err` or tail-returning `return helper(...)`. `wrapcheck` only flags cross-package returns, so bare returns from private helpers silently drop the caller's step from the error chain. Reserve `errutils.AlreadyWrapped(err)` strictly for thin boundary pass-throughs (such as a single-call CLI entrypoint or adapter) where adding another layer would only repeat the exact message already returned.
- **Wrap with what the failing call did, not what the enclosing function is for.** Inside `planNextMonth`, a failing `c.stripeCore.GetSubscriptionOne(...)` wraps as `"error getting one subscription from stripe core: %w"`, while the caller of `planNextMonth` wraps its error as `"error planning next month credit: %w"`. Why: each layer adds its own step to the chain so the resulting error reads as a call stack from high-level intent down to the failing call instead of repeating or hiding which call failed.

- **Check order in a method:**
  1. the receiver's dependencies (`c.backblazeClient == nil`)
  2. each argument for nil, one check each, naming it
  3. `Parse()` the input into its parsed type

## Naming

- **No `ID` suffix:**
  - Fields: `Pile string`, not `PileID`.
  - Parameters and variables: `file string` is the file's ID. Anything else about the file gets a qualifier (`filePath`).
- **Name variables for what their data is, not what the code does with it:** `codes []int`, not `matched`;
  `row`, not `r`. The function name gives the context.
- **Lead with what the data is:** `users_assigned`, not `assigned_users`; `statusesRetry`, not `retryStatuses`.
- **Encoded values name their encoding:** `sha256_hex` / `Sha256Hex`. A parsed type needs no suffix.
- **`req` is only an `*http.Request`.** An RPC message is `message`, a core input is `input`, a `PutRequest` is `put`.
- **Name clients after what they talk to:** `postgresClient`, `backblazeClient`. Never `db` or a bare `client`.
- **Dependency fields are `<feature><Layer>`:** `fileCore`, `invoiceCore`.
- **Verbs by layer:**
  - The repo may use SQL verbs (`SelectOne`, `Upsert`).
  - The core and above use `Get`, `Put` and `Remove`, never `Update`, `Insert` or `Select`. A repo `Upsert` is exposed as `Put`.
  - `GetOne` returns one. `Get` or `GetBy<X>` (no `One`) returns a slice. Inside cores and repos, not `List…`.
  - RPC methods may use `List…` (the usual RPC convention) or `Get…`; either is fine. tRPC/oRPC procedures use `Get…`.

## Database

The design (queries in the repo, handle as an argument, opt-in nested transactions, commit hooks, schema conventions) is language- and engine-neutral: the `database` skill (SQL details in its [sql.md](database/sql.md)). Go specifics:

- **sqlc:** SQL in `internal/feature/<feature>/db/<table>.sql`; sqlc generates package `db` beside it. The repo calls `db.New(postgresClient)` and converts rows with `rowToObject`. No SQL strings in Go.
- **Handles:** `postgres.Client`, `postgres.ClientTx`, `postgres.ClientPool` (the shared library's `db/postgres`). Their `Exec`/`Query`/`QueryRow` are sqlc's `DBTX`, so `db.New` takes any handle.
- **Name handles after their restriction:** use `postgresClient` only for neutral `postgres.Client` (pool or tx), `postgresClientPool` for `postgres.ClientPool`, and `postgresClientTx` for `postgres.ClientTx` — including `Transaction(ctx, func(postgresClientTx postgres.ClientTx) error)`. Why: the variable name makes pool-vs-tx semantics visible at every call site (so nobody runs parallel queries on a `ClientTx` or expects a `ClientPool` to join a transaction) instead of hiding the restriction behind shadowing.
- Core and repo methods take the handle second, right after `ctx`. A `pgx.Tx` is not safe for concurrent use.

## Why (from past corrections)

- **Postgres handle as argument:** a handle stored in a struct is frozen in one state, so the same code can't run both in a transaction and on the pool. Explicit `Client`/`ClientTx`/`ClientPool` types let the compiler check what `context.Value` can't. Unlike node-postgres, a `pgx.Tx` is not safe for concurrent use.
- **Dependencies checked first:** a missing dependency means the object is broken whatever it is asked.
- **No SQL verbs above the repo:** keeps the storage/domain boundary visible; the core shouldn't read as SQL.
- **Unexported fakes:** nobody should build one except through the package's constructor.
- **No `ID` suffix:** the type and context already say it is an ID (ULID/UUID).
- **Encoding suffix:** a SHA-256 can also travel as base64 or bytes, so a string field says which.
- **Pure code in the shared library:** every Go app depends on the shared library, not on each other. A JWT verifier written inside one app would force another app to import it (or copy it) just to check a token; in the shared library it is one import.
- **Sealed types:** prefer them over `IsX(string) bool` plus string fields; a shared `result.Result` is the precedent.
- **`mnd`:** where a repo has it off, turn it on when touching lint config.

## Stacked PRs

Squash the base PR, retarget the child to main, then update it: merge main into the child (a merge commit, no force-push; see "Words for branch work" in `AGENTS.md`). Rebase (`git rebase --onto origin/main <old-base>`) only when asked.

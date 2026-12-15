# Environment variables

Language-neutral. TypeScript mechanics: `typescript-style`; Go: `golang-style`.

## Load lazily, per variable, once

- **A variable is read and parsed when a feature first needs it, not at startup.** Each variable has its own getter; the first call parses it, and the result (value or error) is cached.
- **Why:** a binary should run whatever features don't need missing config. Reading a file from disk must work even when the proxy settings for some network feature are absent or the network is down. Run with the fewest features and you may need no variables at all.
- Initialize the things that depend on a variable (clients, pools) on the first request that needs them, too.

## Narrow interfaces

- One object holds every getter (`env.postgresURL()`, `env.proxyURL()`, ...).
- **Each core takes an interface with only the getters it uses** (`interface { postgresURL() }`), so its dependencies are explicit, tests pass a tiny fake, and nothing else is ever read on its behalf.
- **Wrap the accepted `Config` in a slice-local `configType` for stricter domain bounds.** The app-wide `env` module only parses generic types (`time.Duration`, URL, enum); when a slice needs tighter invariants (e.g. a TTL bounded to `[MinKeyTTL, MaxKeyTTL]`, or `rotationWindow < keyTTL`), embed the `Config` interface in an unexported `configType` constructed inside `NewCore`, override only the getters with slice-specific bounds, and let `core.go` read trusted values without repeating sanity checks. Why: keeps app-wide env parsing general and keeps domain range/sign checks out of core methods.
- Getters are passed in (dependency injection); a core never reads the process environment itself. All raw environment access lives in the one env module.

## Required, optional, and never defaulted

- **Required and missing:** an error when the feature that needs it runs, naming the variable. Not before.
- **Optional and absent:** fine; the getter reports "absent" (Go: `(*Box[*T], error)` with an empty box; TS: `undefined`). The feature does without.
- **No defaults in code.** A default is configuration baked into the binary; if a value is needed, it's required, and environments set it. (Constants that are truly not configuration are constants, not env vars.)
- **Present means valid, optional or not.** A set variable that doesn't parse is a hard error, never ignored or replaced: if you provide it, it must be right.
- **Boolean env vars and CLI flags accept the `strconv.ParseBool` set (used by `urfave/cli` v2) plus `y`/`yes`:** case-insensitive `1|t|true|y|yes` for true and `0|f|false|n|no` for false across scripts and CLIs — never require only exact lowercase `true`. Why: humans and shells pass `1`, `t`, `y`, `yes`, or `TRUE` interchangeably; accepting all standard spellings prevents silent no-ops.
- Parse into typed values (URL, duration, enum, port range) in the getter: parse, don't validate.

## Shape

- **Name every variable `<CONSUMER>_<THING>`** — prefixed by the process that reads it, not its source (`POSTGRES_USER`/`POSTGRES_PASSWORD` are read by the Postgres container; `APP_POSTGRES_URL` is read by the app binary and stays explicit about the engine rather than generic `DATABASE_URL`). Why: makes ownership unambiguous in shared env files and avoids collisions when multiple services live in one repo. One flat variable per field, no JSON in env vars.
- Model environments that differ (dev vs cloud) so a variable only one environment has is only reachable in that environment (TS: discriminated union on the environment getter).

## One source per value (never repeat yourself)

Repeating a value is a trap: two copies drift, and the stale one wins somewhere you don't look.

- **Every value lives in exactly one file**, and everything else reads it from there: code, Compose, Kubernetes, scripts, Makefiles, CI. Never assume a value (a port, a host, a user) anywhere else.
- **Kubernetes manifests hold no env values.** Pods get them with `envFrom` from a ConfigMap and a Secret made from the env files by the deploy script (`kubectl create configmap|secret ... --from-env-file=... --dry-run=client -o yaml | kubectl apply -f -`), never typed into the YAML. The same goes for ports: a port anywhere but an env file is a copy.
- **Never write a port number literally, anywhere.** Ports come from env vars everywhere they're used: listen addresses, port-forwards, NodePorts, Service and container ports, Compose `ports:` (`'${X_PORT:?}:${X_PORT:?}'`), URLs in scripts, health checks, docs. A third-party default (K3s's API on 6443, ssh on 22, a port an image hard-codes) is still a value: name it once in `common.env` and reference the name. Why: a literal port is a copy that drifts silently, and ports are the values most often repeated across files.
- **Image tags and tool versions are values too:** each lives once in `common.env`/`tools.env`, and manifests use `${X_IMAGE}`. Why: two copies of a version get bumped one at a time.
- **Standalone stacks are the exception, not a loophole:** a box kept deliberately self-contained (one Compose stack someone else's server runs) keeps its values in its own `.env` next to its compose file, still without literal ports.

## Files per environment

`ENV` names the environment (dev, staging, prod) and selects the files; it defaults to `dev`, and whatever runs says which environment it loaded. **CI runs as `dev`:** tests and CI need no `test` environment of their own, because dev already means a throwaway, local-or-CI setup. A script that needs the values reruns itself through `env.sh` when they aren't loaded, so it works when run directly.

| File | Holds | Committed |
|---|---|---|
| `common.env` (or `tools.env`) | Values that don't vary by environment: tool versions, tool settings, anything you'd run the same way everywhere | yes |
| `config.$ENV.env` | Non-secret config for that environment | yes |
| `secrets.$ENV.enc.yml` | Secrets for that environment, SOPS-encrypted with age | yes, encrypted |

- **Secrets: SOPS + age.** Versioned with git, readable by nobody without the key. YAML over an opaque blob: SOPS encrypts only the values, so anyone can see *which* variables are set, and diffs stay reviewable.
- **The age key lives outside the repo:** for personal projects, derived from my SSH key (or `~/.config/sops/age/keys.txt`); in a professional setting, a global key store (KMS, a secrets manager). Doppler would replace this if available.
- **One injector, `env.sh`:** `ENV=${ENV:-dev}`, prints the environment it loaded, then loads `common.env`, `config.$ENV.env` and `sops -d secrets.$ENV.enc.yml` into the process and execs the command (`./env.sh go run ./cmd/app`, `ENV=prod ./env.sh kubectl apply -k ...`). Everything runs through it, so there's one way values get in.
- Plain-text secret files (`.env` with passwords, a hand-written `secrets.yml`) are a migration target, not a pattern; they stay git-ignored until encrypted.

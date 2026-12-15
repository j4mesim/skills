# Kubernetes style

## Shared cluster library, thin app repos

- Imperative cluster mechanics (`kind.sh`, `kube.sh`, `deploy.sh`, `render.sh`, `secrets.sh`, `psql.sh`) live in one shared submodule (`infra/cluster`), never copy-pasted into each app repo.
- Each app repo supplies only its declarative files (`k8s/values/<ENV>.env`, `k8s/templates/<service>/`, `config.<ENV>.env`, `Dockerfile`) and a thin `Makefile` delegating to `infra/cluster/scripts/`.
- **Why:** every app gets the exact same `up / down / reset / status / forward / secrets / psql` workflow with zero per-repo script drift, and fixes in the shared library propagate to every app via a submodule bump.

## Dev databases are disposable; prod databases live outside the cluster

- **Dev:** PostgreSQL runs in-cluster on `kind` (`StatefulSet` + PVC), so resetting to a clean database is one command (`scripts/deployment.sh reset` / `up --purge` / `down --purge` deletes the namespace/PVC and starts a fresh container).
- **Prod:** use a managed database external to the cluster. Destructive cluster commands (`reset`, `--purge`) cannot touch production data because the cluster does not own the database — wiping prod has to be a deliberate, high-friction action outside the cluster scripts.
- **Why:** safety comes from architecture, not just confirmation flags; making dev resets effortless while keeping prod structurally unreachable by dev tooling gives fast iteration without blast radius.

## Lifecycle CLI semantics (`--recreate` vs `--purge`)

- **`--recreate` (or `RECREATE=true|t|yes|y|1`)** recreates compute (pods/containers) while **keeping persistent data (PVCs/volumes)**, matching Docker's `--force-recreate`. On `kind.sh` (which manages the cluster node itself), `--recreate` deletes and recreates the node so cluster-local PVCs go with it, and must state that explicitly in its help and log output.
- **`--purge` (or `PURGE=true|t|yes|y|1`)** wipes persistent data (PVCs/volumes/namespace) as well. `down --purge` tears down and deletes data; `up --purge` (and its alias `reset`) wipes data and brings everything back up clean.
- **Explicit data-impact logging:** every `down`, `--recreate`, and `--purge` log line must state explicitly whether persistent data (PVCs) is kept or deleted — never vague messages like "deleting namespace X and everything in it".
- **Why:** overloading `--recreate` to wipe volumes surprises anyone used to Docker and risks accidental data loss when someone only wanted to bounce pods.

## Separate secrets and config from workload infra per service

- Each service under `k8s/templates/<service>/` separates its `Secret` and `ConfigMap` from its `Service` and workload (`Deployment` / `StatefulSet`):
  - `k8s/templates/<service>/secret.yml` — `Secret`
  - `k8s/templates/<service>/configmap.yml` — `ConfigMap` (when the service has one)
  - `k8s/templates/<service>/<service>.yml` — `Service` + `Deployment` or `StatefulSet`
- **Why:** secrets and config change on a different cadence and security boundary than workloads; separating them keeps diffs focused and makes it obvious at a glance what credentials and env vars a service consumes.

## Ephemeral dev secrets via `infra/cluster`

- Development credentials are ephemeral and never committed to git (`/secrets.*.env` is gitignored, mode `600`).
- Declare them in `K8S_SECRETS` inside `k8s/values/<ENV>.env` (e.g. `K8S_SECRETS="POSTGRES_PASSWORD APP_ENCRYPTION_KEY:base64:32"`) and let `infra/cluster/scripts/kube.sh` + `scripts/secrets.sh` manage `secrets.<ENV>.ephemeral.env`.
- Rule: if the ephemeral secrets file exists, reuse its values; if it is missing, generate fresh random values from scratch. Never hand-roll per-app `scripts/secrets.sh` wrappers or cluster-adoption logic — if you wiped the file against an existing PVC, run `make db-reset`.
- Derive host-side connection URLs (like `<APP>_DATABASE_URL`) in `env.sh` from `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_FORWARD_PORT`, and `POSTGRES_DB` instead of duplicating them into the secrets file.
- **Why:** every app uses one shared mechanism for ephemeral credentials, with zero per-repo script drift.

## Quote substituted YAML scalars

- Always quote `"${VAR}"` in `ConfigMap.data` and `Secret.stringData`.
- **Why:** an unquoted hex or numeric value (e.g. `123e45...` or all digits) is parsed by YAML as a number/float and rejected by Kubernetes as a non-string.

## Pod defaults

- **`enableServiceLinks: false`** on app pods — prevents Kubernetes from injecting `<SERVICE>_PORT=tcp://...` variables that collide with the app's own `<APP>_PORT`.
- **Hardened securityContext:** `runAsNonRoot: true`, `seccompProfile.type: RuntimeDefault`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `capabilities.drop: [ALL]`.
- **Split probes:** `livenessProbe` checks `/healthz` (process wiring only, so a DB outage never restart-loops pods); `readinessProbe` checks `/readyz` (includes DB/dependency readiness).
- **Config-hash rollout annotation:** hash `config.<ENV>.env`, `k8s/values/<ENV>.env`, and `secrets.<ENV>.ephemeral.env` into a pod template annotation so config or secret changes roll the Deployment automatically.

# Convex

Examples come from a Convex monorepo; the patterns are general. TypeScript rules: the `typescript-style` skill.

## Convex vertical-slice architecture

Backend features are organized as vertical slices. A slice owns its domain behavior and exposes a small public
interface from its barrel/index file. Keep persistence, orchestration, authorization, and transport concerns in
their respective layers:

- **`repo`** — persistence primitives for the slice's tables. Repositories do not enforce application policy or
  orchestrate other slices.
- **`core`** — general-purpose use-case and composition logic. Core may orchestrate repositories and other slice
  cores to assemble a complete domain result. It should be reusable when no authorization decision is required.
- **`service`** — authorization and policy-aware orchestration. Service may coordinate multiple slices when the
  workflow requires authentication, authorization, membership, or other policy checks.
- **`handler`** — the public application boundary for a slice. Handlers call services and shape the result/error
  contract expected by Convex entry points.
- **top-level Convex modules** — thin `query`/`mutation`/`action` wrappers required for Convex API paths. They
  validate arguments and delegate to a slice handler; business logic does not belong here.

Each slice's `index.ts` is its composition root: construct repositories, inject dependencies into core, service,
and handler, and export the slice's public objects. Cross-slice imports use another slice's public barrel interface,
never its internal `repo.ts`, `core.ts`, `service.ts`, or `handler.ts` module.

Each layer's production singleton belongs in the same file as its constructor: `repo.ts` creates the repository,
`core.ts` creates the core, `service.ts` creates the service, and `handler.ts` creates the handler. Always instantiate
through the constructor and inject production dependencies there; do not replace the constructor with an inline
object literal. This keeps the singleton wiring explicit while allowing unit and integration tests to substitute
fakes or mocks. An integration module such as `auth-api.ts` is reserved for external API/infrastructure composition,
not as a general registry for a slice's core, service, and handler singletons. A slice without such an integration
does not need a runtime module.

### Public Convex namespace and naming

Use the top-level Convex module as the public namespace and let function names exploit that scope:

- `api.admin.hasAccess`, not a separate `adminAccess` module with `requireAdmin` exposed as a public namespace.
- `api.signup.provisionUser`, not `api.auth.storeUser` when the operation is account-provisioning orchestration.
- `api.source.listSources`, `api.comparison.getNodesWithComparisons`, and `api.org.findMyOrgsByName` use verbs that
  describe the response and access scope truthfully.
- Prefer `list`, `get`, `create`, `update`, `count`, `has`, and `find` as scoped verbs; retain qualifiers when they
  distinguish behavior (`searchAccessibleNodes`, `getStatsForOrgs`, `createApiToken`).

Do not mechanically shorten every name. `api.org.getMembers` is clearer than `api.org.getOrgMembers`, but a name
such as `getNodeHistory` may still need its qualifier when the slice exposes multiple histories. A predicate and a
guard are different interfaces: `hasAccess` returns a boolean and is safe for anonymous callers; `requireAdmin`
may remain an internal service guard that throws and returns the authenticated identity.

Every public operation should have one canonical transport namespace. Do not re-export review-packet functions from
`proposals.ts` merely to preserve a convenient old path; move callers to `api.reviewPacket.*` and remove duplicate
aliases unless a compatibility window is an explicit product requirement. When renaming a Convex endpoint, update
web components, SvelteKit server loads/actions, MCP adapters, tests, generated API types, and current architecture
docs together.

Names are also a design diagnostic. If `nodes.ts` contains node CRUD, edge mutations, graph projections, access
checks, and org statistics, do not solve the problem with more prefixes. Record a separate seam decision: an edge
slice may be needed, graph and edge may share a namespace, and org projections may belong under `api.org.*`. Keep
the naming migration behavior-preserving until ownership is decided.

### External integrations are slice-private

An external API, SDK client, provider, or adapter is an implementation detail of the slice that owns the related
use case. Do not export it as part of the slice's public barrel or pass it directly to another slice. Instead:

- define a narrow slice-owned port, such as `IdentityProvider`, in the owning slice;
- inject the concrete integration at that slice's runtime/composition boundary;
- expose domain capabilities through the owning slice's `core`, `service`, or `handler`;
- have other slices depend on those public capabilities, never on the external client or provider.

For example, signup may call `authCore.getAuthenticatedProfile()`; it should not import Better Auth's client or
`authRuntime.identityProvider`. The same rule applies to future GitHub, Stripe, AWS, Convex, or other integrations.
Runtime modules may be imported directly only by infrastructure that must register or configure the integration
(for example, an HTTP route module), not by another domain slice.

### Keep slices cohesive during migration

A vertical slice should be a rich interface for one domain purpose, not a container for every function that
happens to need the same user or database context. During migration, it is acceptable for a slice façade to carry
legacy responsibilities so existing call sites can move incrementally, but treat that façade as transitional and
revisit its seams as the domain slices become clearer.

In particular, Auth should focus on identity, authentication, and generic authenticated-user context. Access rules
that require knowledge of a domain object belong to that domain's service: organization membership belongs to Org,
node grants belong to Node, and similar rules should stay with the resource they protect. A method such as
`authCore.resolveNodeAccess()` is a signal to examine the boundary; the long-term shape is usually closer to
`nodeService.requireAccess()` using an authenticated user supplied by Auth.

Do not split every method prematurely. First preserve a stable public seam, then move a method when its domain
knowledge and policy clearly belong elsewhere. The goal is cohesive ownership and narrow dependencies, not a
mechanical one-table-per-slice rule.

When an endpoint name implies a stronger invariant than the implementation provides, treat it as a behavior review,
not merely a rename. For example, `hasAccepted` should mean acceptance of the currently published legal hashes if
the product requires re-acceptance after a document update; a check that only finds any historical acceptance should
be named or redesigned accordingly. Preserve acceptance history while making the current-version predicate explicit.

### Auth and legal composition

Authentication and legal acceptance are separate slices with separate storage ownership:

- `authRepo` stores authentication and user records.
- `legalRepo` stores document versions, hashes, and acceptance records.
- `legalCore` owns legal-specific operations.
- `authCore` may orchestrate `authRepo` and `legalCore` to assemble the complete user/application result.
- `authService` may orchestrate auth and legal workflows when authorization checks are required.
- `authHandler` shapes the resulting response.

Splitting storage across Convex tables does not require splitting the conceptual user across application results.
For example, a current-user result may include:

```ts
{
  ...authUser,
  legal: {
    tos: /* accepted version/hash or absence */,
    privacy: /* accepted version/hash or absence */,
  },
}
```

This does not put legal persistence inside auth. Legal remains the source of truth for acceptance data. The auth
composition simply presents the data needed by an authenticated-user workflow. Avoid a dependency cycle: legal
core should not depend on auth core. When legal needs identity for a standalone operation, authorization belongs in
the legal service or in a narrow injected identity/authorization port.

The same boundary applies to Better Auth itself: its component client and identity provider are private Auth
implementation details. Auth exposes an application-level capability such as `getAuthenticatedProfile()` rather
than exporting the provider to signup or another slice.

When a workflow creates or updates a user and records legal acceptance, coordinate the operation at the appropriate
auth core/service boundary so Convex can preserve the intended transaction semantics. Do not duplicate legal
version/hash rules in auth; delegate those decisions to legal core.

## Schema changes

When adding a new field to an existing Convex table, always declare it as `v.optional()` first. Required fields cause schema validation failures on documents that were written before the field existed.

```ts
// ✅ — safe to deploy against existing docs
defineTable({
  name: v.string(),
  newField: v.optional(v.string()),
})

// ❌ — breaks existing docs on deploy
defineTable({
  name: v.string(),
  newField: v.string(),
})
```

Promote to required only after a migration has backfilled all existing documents.

Track the follow-up migration that promotes it to required as a task, blocked on the deploy of the optional version.

## Database access and billing

In Convex backend code, do not fan out database reads or writes with `Promise.all(items.map(...))`. Each database operation contributes to usage and billing; parallelizing an N+1 access pattern does not make it cheaper. First redesign the operation to use an index, one bounded query, already-fetched documents, or denormalized data. Use `Promise.all` only for non-database work or when the number of required operations is fixed, small, and cannot be reduced.

```ts
// ❌ still one billed read per item
const rows = await Promise.all(items.map(item => ctx.db.get(item.id)));
```

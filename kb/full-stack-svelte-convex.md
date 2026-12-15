# Full-stack SvelteKit + Convex

The glue between the `svelte` skill (components, SvelteKit) and the `convex` skill (backend slices). Load both.

## Stack

- **SvelteKit** (SSR, form actions, `+page.server.ts`, `hooks.server.ts`)
- **Convex** via `@mmailaender/convex-svelte` (client-side reactive queries) and `ConvexHttpClient` (SSR)
- **Better Auth** session stored as a JWT cookie; read in `hooks.server.ts` and injected into `locals`
- Workspace packages: `@app/convex` (compiled API: `api`, `internal`, `Id`), `@app/core` (`getClientConfig`, `getServerConfig`, typed env)

## `locals` shape (set in `hooks.server.ts`)

```ts
locals.token   // string | undefined — raw Better Auth JWT cookie
locals.config  // ServerConfig — full parsed server config
locals.user    // { id, name, email, emailVerified, image, theme, isAdmin, orgs[] } | null
```

`locals` is populated once per request in `hooks.server.ts`. Never call `getServerConfig()` inside a load function — use `locals.config`.

## Adding a new route

### `+page.server.ts` — load with Convex (SSR)

```ts
import { error, redirect } from '@sveltejs/kit';
import { createConvexHttpClient } from '$lib/server/convex-auth';
import { api } from '@app/convex';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ locals }) => {
  if (!locals.user) throw redirect(302, '/');        // auth gate
  if (!locals.user.isAdmin) throw error(404);        // role gate

  const convex = createConvexHttpClient({
    convexUrl: locals.config.convex.url,
    token: locals.token,                             // forwards user auth
  });

  const data = await convex.query(api.someModule.someQuery, {});
  return { data };
};
```

**Rules:**
- Always pass `token` to `createConvexHttpClient` so Convex queries run as the authenticated user.
- Omit `token` only for public queries (no auth required).
- Non-fatal Convex calls go in a try/catch; fatal ones let the error propagate.

### `+page.server.ts` — form actions

```ts
import { fail, redirect } from '@sveltejs/kit';
import type { Actions } from './$types';

export const actions: Actions = {
  default: async ({ locals, request }) => {
    const data = await request.formData();
    const value = data.get('field') as string;

    const convex = createConvexHttpClient({
      convexUrl: locals.config.convex.url,
      token: locals.token,
    });

    try {
      await convex.mutation(api.someModule.someMutation, { value });
    } catch (e) {
      return fail(400, { error: e instanceof Error ? e.message : 'Unknown error' });
    }

    throw redirect(302, '/success');
  },
};
```

## Reactive Convex queries (live-updating)

```svelte
<script lang="ts">
  import { useQuery, useConvexClient } from '@mmailaender/convex-svelte';
  import { api } from '@app/convex';

  // Reactive — re-subscribes when args change, live-updates on Convex writes
  const itemsQuery = useQuery(api.items.list, {});
  const items = $derived(itemsQuery.data ?? []);

  // Imperative writes
  const client = useConvexClient();
  async function create() {
    await client.mutation(api.items.create, { name: 'new' });
  }
</script>
```

**SSR safety:** `useQuery` returns `{ data: undefined }` on the server. Always derive with a fallback (`?? []`).

## When to use SSR vs client queries

| Use `+page.server.ts` load | Use `useQuery` in component |
|---|---|
| Data needed for SEO / initial HTML | Data that live-updates |
| Auth-gated initial data | Data that depends on user interaction |
| One-time fetch, no subscriptions | Reactive to Convex mutations |
| Redirecting unauthenticated users | Secondary/optional data |

Don't duplicate: if `+page.server.ts` already fetches data, don't also `useQuery` the same thing client-side unless you need live updates.

## Auth patterns

```ts
// Auth gate in load
if (!locals.user) throw redirect(302, '/');

// Auth gate with return_to
if (!locals.user) throw redirect(302, `/?return_to=${encodeURIComponent(url.pathname + url.search)}`);

// Role gate
if (!locals.user.isAdmin) throw error(404);

// Org membership (check in Convex, not here)
// Pass org ID to the query — requireOrgAccess / getOrgAccess in access.ts handles it
```

## `setupConvex` and auth wiring (layout only)

Only `+layout.svelte` calls `setupConvex`. Child pages use `useQuery`/`useConvexClient` — the context is already set.

```svelte
<!-- +layout.svelte -->
<script lang="ts">
  import { setupConvex, useConvexClient } from '@mmailaender/convex-svelte';
  import { browser } from '$app/environment';
  import { getAuthClient } from '$lib/auth-client';

  setupConvex(data.config.convex.url);  // must be called once at layout level

  const convexClient = useConvexClient();
  if (browser) {
    const auth = getAuthClient();
    convexClient.setAuth(async () => {
      const { data: tokenData } = await auth.convex.token();
      return tokenData?.token ?? null;
    });
  }
</script>
```

## Common mistakes

- **Calling `getServerConfig()` in a load function** — use `locals.config` instead; config is already parsed in `hooks.server.ts`.
- **Forgetting `token` in `createConvexHttpClient`** — queries run unauthenticated; Convex throws or returns null for protected data.
- **`useQuery` in `+page.server.ts`** — that's a Svelte hook, server context only. Use `ConvexHttpClient` on the server.
- **`createConvexHttpClient` in `+page.svelte`** — use `useConvexClient()` on the client.
- **Returning sensitive data from `load`** — anything returned from `load` is serialised into the page HTML. Don't return tokens or private keys.

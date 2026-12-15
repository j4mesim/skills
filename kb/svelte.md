# Svelte

- Small, focused components, one per distinct UI piece; no giant files.
- Filename case (kebab vs snake) is per project; follow the repo.
- Global `app.css` only for truly shared styles (reset, layout primitives, tokens, classes used in 2+ places); everything else scoped in the component's `<style>`.
- TypeScript rules: the `typescript-style` skill.

## Component pipeline (`.svelte` files)

Structure every component as a three-layer pipeline — data flows top → middle → bottom. Each layer has one job. (Examples use Svelte 5; the same pipeline applies in Svelte 4 with `$:` reactive declarations instead of `$derived`/`$effect`.)

### Top: I/O (`<script module>`)

Pure functions and parameterised read/write utilities. No reactive state, no side effects. Anything that could be unit-tested in isolation lives here.

```svelte
<script module lang="ts">
  // Parameterised I/O — no state, no reactivity
  async function fetchRows(client: ConvexClient, params: Params): Promise<Row[]> { ... }
  function transformRow(row: Row): DisplayRow { ... }
  function handleError(e: unknown) { console.error(e); }
</script>
```

### Middle: reactive pipeline (`<script>`)

Compressed reactive helpers that fetch, assign, and transform. Each step in the chain is as small as possible. UI side-effects (toasts, console errors) live here, not in the template.

```svelte
<script lang="ts">
  import { useConvexClient } from '@mmailaender/convex-svelte';

  let { data }: { data: PageData } = $props();

  const client = useConvexClient();

  // 1. Fetch into state
  let rows = $state<Row[] | undefined>();
  $effect(() => {
    fetchRows(client, data.params).then(r => rows = r).catch(handleError);
  });

  // 2. Transform
  const displayRows = $derived(rows?.map(transformRow) ?? []);

  // 3. Derived UI state
  const isEmpty = $derived(displayRows.length === 0);

  // 4. Write helpers — compressed, named, no inline logic in the template
  async function save(id: string) {
    await client.mutation(api.items.update, { id }).catch(handleError);
  }
</script>
```

### Bottom: flat render (HTML)

The template only renders. No ternaries hiding computation, no inline transforms, no method calls beyond event handlers that delegate to middle-layer helpers.

```svelte
{#if isEmpty}
  <EmptyState />
{:else}
  {#each displayRows as row (row.id)}
    <Row {row} on:save={() => save(row.id)} />
  {/each}
{/if}
```

**Rule:** if you're doing computation in the template (`{rows.filter(...).map(...)}`) it belongs in the middle as a `$derived`. The template should read like a wireframe.

## SvelteKit routes

- Load functions gate first (auth, role), then fetch; anything returned from `load` is serialized into the HTML, so never return tokens or secrets.
- Form actions return `fail(400, { error })` on a caught error and `redirect` on success (redirect-after-action).
- Parse config once per request in `hooks.server.ts` into `locals`; load functions read `locals`, never re-parse.

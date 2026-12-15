# TypeScript

## General

- **File names are kebab-case** (`invoice-preview.tsx`, `how-it-works.tsx`, `final-cta.tsx`): consistent across URLs and case-insensitive filesystems, without mixing PascalCase and camelCase filenames.
- **Formatting:** Prettier with tabs, single quotes, 80-char width, semicolons, `experimentalTernaries`, `bracketSameLine`, `singleAttributePerLine`.
- **Named exports only.** No default exports: one name per thing makes search and refactors reliable.
- **`.forEach` / `.map` over `for (const x of xs)`**: reads as a transformation, not a procedure (lint can ban `for...of`). Parallel async: `Promise.all(xs.map(async ...))`. Use `for...of` only for order-dependent sequential awaits, and say why.
- **No `await` inside a condition.** Assign first, then check; the awaited value gets a name you can read and log.
  ```ts
  const access = await getOrgAccess(ctx, org);
  if (!access) return [];
  // not: if (!(await getOrgAccess(ctx, org))) return [];
  ```
- **`undefined` over `null`** for absent values: it is JS's natural absence and needs no initialization (`let id: string | undefined`, `$state<string | undefined>()`). Use `null` only to tell "explicitly cleared" from "never set", or when an API requires it (Convex optional fields, DOM).
- **Checking absence:** for `object | undefined` (never falsy), use plain truthiness (`if (nodesQuery.data)`, `if (!data)`). For primitives where falsy values (`0`, `false`, `""`) are valid, use a `validish` helper that narrows out both `null` and `undefined` (`if (validish(node.dueAt))`), where `!== undefined` lets `null` through. To tell `null` and `undefined` apart, use `isdefined` or explicit `=== null`/`=== undefined`.
- **`Record<K, V>` over `Map`:** a plain object survives `JSON.stringify` and Convex serialization, spreads naturally, and needs no `.get`/`.set` API. Use `Map` only for non-string keys or heavy mutation at scale; `WeakMap` is unaffected. Index or group with a named helper (`toRecord`/`toRecordArray` in the shared core package) instead of re-deriving the accumulator loop.
- **Database access** follows the `database` skill (queries in the repo layer, handle as an argument, opt-in nested transactions with `transaction(tx => ...)`, AnteCommit/PostCommit); **logging** follows the `logging` skill.
- **Initialisms are uppercase** in identifiers: `BillingStripeAPI`, `getGraphURL`, `toBase64URL`, `verifyPKCE`. A rename toward this form is deliberate, not drift.

## Environment variables

Follow the `env` skill (lazy per-variable getters, narrow interfaces, no defaults, malformed optional = error). TypeScript mechanics:

- All `process.env` access lives in one `env.ts`; an inline `process.env.X` anywhere else, even in a guard clause, is a bug.
- `requiredEnv` (and `optionalEnv`) live in the project's shared core package; never redefine them locally. Use the core package's `EnvEnum`, never string literals like `'development'`.
- Each getter is memoized: parse on first call, cache the value or the error.
- A core takes `Pick<Env, 'convexSiteUrl'>` (or a small interface), never the whole env, and never imports `env.ts` itself.
- Environment differences are a discriminated union on the environment getter, so dev-only variables are only reachable after narrowing.

```ts
// env.ts
const memo = <T>(load: () => T): (() => T) => {
  let cached: { value: T } | { error: unknown } | undefined;
  return () => {
    cached ??= (() => { try { return { value: load() }; } catch (error) { return { error }; } })();
    if ('error' in cached) throw cached.error;
    return cached.value;
  };
};

export type Env = {
  convexSiteUrl: () => URL;              // required: throws on first use if missing or malformed
  proxyUrl: () => URL | undefined;       // optional: undefined if absent, throws if set but malformed
};

export function createEnv(): Env {
  return {
    convexSiteUrl: memo(() => new URL(requiredEnv('CONVEX_SITE_URL'))),
    proxyUrl: memo(() => { const raw = optionalEnv('PROXY_URL'); return raw === undefined ? undefined : new URL(raw); }),
  };
}

// a core asks only for what it uses
export function buildAuthConfig(env: Pick<Env, 'convexSiteUrl'>): AuthConfig { ... }
```

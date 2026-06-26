# AGENTS.md — Web

Context for AI assistants working in the `web/` directory.

## Stack

- **SvelteKit 2** with **Svelte 5 runes**
- **TypeScript** strict mode
- **Tailwind CSS v4** (CSS-first, no `tailwind.config.js`)
- **Vite** with `/api` proxy → `localhost:8000`
- **Vitest** for unit tests

## Commands

```bash
# From web/
npm install
npm run dev          # Dev server at http://localhost:5173
npm run check        # svelte-check + tsc (run before committing)
npm run build        # Production build
npm run test         # Run vitest (unit tests)
npm run test:watch   # Watch mode
```

## Svelte 5 runes — required patterns

Always use runes. Never use legacy `$:` reactive statements.

```svelte
<script lang="ts">
  let value = $state(''); // reactive variable
  const doubled = $derived(value * 2); // derived value
  $effect(() => {
    /* side effects */
  });

  // Component props
  let { todo, onDelete }: Props = $props();
</script>
```

## Architecture

- `src/routes/+page.svelte` — single page; owns all list state and dispatches mutations
- `src/lib/components/TodoItem.svelte` — stateless row; receives callbacks via `$props`
- `src/lib/api.ts` — typed fetch client, all calls use `/api` prefix (proxied by Vite)
- `src/lib/types.ts` — `Todo`, `TodoCreate`, `TodoUpdate`, `Filter` types

## API proxy

The Vite dev server (`vite.config.ts`) proxies `/api/*` → `http://localhost:8000` and strips
the `/api` prefix. **Never hardcode `localhost:8000`** in component or client code — always use
relative `/api` paths via `api.ts`.

In production (Docker), Nginx performs the same proxy (`/api/` → `http://api:8000/`).

## Tailwind v4

No JS config file. The full entrypoint is one line in `src/app.css`:

```css
@import 'tailwindcss';
```

Custom tokens go in a `@theme {}` block in the same file. Use utility classes inline on elements;
avoid `@apply`.

## Adding a new feature

1. Add TypeScript types to `src/lib/types.ts` if new shapes are needed
2. Add API method to `src/lib/api.ts`
3. Update state in `+page.svelte` (`$state`, `$derived`)
4. Create or update components in `src/lib/components/`
5. Run `npm run check` — zero errors required before commit

## Tests

Tests live in `web/tests/`. Mocks for SvelteKit env vars are in `web/tests/mocks/`.
Run with `npm run test`. Tests use vitest and do not require a running API server.

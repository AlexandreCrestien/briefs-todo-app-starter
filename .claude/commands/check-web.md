# check-web

Validate the frontend after modifying Svelte or TypeScript files: type-check then run vitest.

## TRIGGER

Auto-invoke this skill whenever you have finished modifying files inside `web/src/` or
`web/tests/`. Run it before reporting the task as done.

## Steps

1. From the `web/` directory, run the full Svelte + TypeScript type-check:

   ```bash
   cd web && npm run check
   ```

2. Run ESLint:

   ```bash
   cd web && npm run lint
   ```

3. Run the vitest unit tests:

   ```bash
   cd web && npm run test
   ```

4. If any command reports errors, fix them before marking the task complete.

## Notes

- `npm run check` runs `svelte-kit sync && svelte-check --tsconfig ./tsconfig.json`.
- Tests use vitest and do not require a running API server.
- Never use legacy `$:` reactive syntax — Svelte 5 runes only (`$state`, `$derived`, `$effect`).
- The API client always uses relative `/api` paths — never hardcode `localhost:8000`.

# stack-reset

Stop all containers, remove volumes, and rebuild the full Docker stack from scratch.

## When to use

Use this command when:
- The database state is corrupted or needs a clean slate
- A Dockerfile or dependency change requires a full rebuild
- Containers are in an unrecoverable state
- Testing the full onboarding flow from zero

## Steps

1. Stop all running containers and remove volumes:

   ```bash
   docker compose down -v
   ```

2. Remove dangling build cache (optional, use when Dockerfile layers are stale):

   ```bash
   docker compose build --no-cache
   ```

3. Start the stack and wait for all services to be healthy:

   ```bash
   docker compose up --build -d
   docker compose logs -f
   ```

4. Verify all three services are running:

   ```bash
   docker compose ps
   ```

5. Confirm the API responds:

   ```bash
   curl -s http://localhost:8000/todos | head -c 100
   ```

6. Confirm the web UI loads at http://localhost:8080.

## Warning

This command **deletes all data** in the `pgdata` volume. All todos will be lost.
Always confirm with the user before running `docker compose down -v` in a non-dev environment.

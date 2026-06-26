# check-docker

Validate Docker configuration after modifying Dockerfiles, docker-compose files, or nginx.conf.

## TRIGGER

Auto-invoke this skill whenever you have finished modifying any of the following:
`api/Dockerfile`, `web/Dockerfile`, `docker-compose.yml`, `docker-compose.override.yml`,
`web/nginx.conf`.

## Steps

1. Validate the Compose configuration (no daemon needed):

   ```bash
   docker compose config --quiet
   ```

2. Attempt a full build to catch Dockerfile errors:

   ```bash
   docker compose build
   ```

3. If any build fails, inspect the error, fix the Dockerfile, and re-run step 2.

4. Optionally, start the stack and verify all services reach a healthy state:

   ```bash
   docker compose up -d --wait
   docker compose ps
   docker compose down
   ```

## Notes

- The `db` service health check must pass before `api` starts (`depends_on` + healthcheck).
- Environment variables are loaded from `.env` — ensure it exists (copy from `.env.example`).
- `docker-compose.override.yml` exposes port 5432 locally; it is not committed to Git.
- Image tags must always be pinned (no `latest`).

# inventory-api

inventory-api

A FastAPI service on Python 3.12 and PostgreSQL, created from the Forge `fastapi-service` golden
path. Owner: `platform`. Docs: TechDocs in the portal (`docs/`).

## Run locally

Needs [uv](https://docs.astral.sh/uv/) (it installs Python 3.12 if missing) and a PostgreSQL you
can reach (e.g. `podman run -d -p 5432:5432 -e POSTGRES_PASSWORD=dev postgres:18-alpine`).

```sh
uv sync                      # creates .venv from uv.lock
export DATABASE_URL=postgresql://postgres:dev@localhost:5432/postgres
export OIDC_ISSUER_URL=https://keycloak.forge.localtest.me/realms/forge
export OIDC_AUDIENCE=inventory-api
uv run alembic upgrade head
uv run uvicorn app.main:create_app --factory --reload --port 8080
```

Then open <http://localhost:8080/docs>. `/items` needs a Keycloak access token whose client
roles include `inventory-api:read` (GET) or `inventory-api:write` (POST, PUT, DELETE).
`uv run python -m app` starts it the way the container does (JSON logs, no reload).

## Test and lint

```sh
uv run ruff check .          # lint (CI runs this)
uv run ruff format .         # format
uv run pytest                # no database or network needed (SQLite in memory, local JWKS)
```

After changing routes or schemas refresh the committed `openapi.json` (the catalog's API page
reads it; a test fails while it is stale):
`UPDATE_OPENAPI=1 uv run pytest tests/test_openapi.py`.

Dependencies: `uv add <package>` (or `uv add --dev`), then commit `pyproject.toml` and `uv.lock`.

## Change the database schema

Edit the models (`app/items/models.py`), then against your local PostgreSQL:
`uv run alembic revision --autogenerate -m "<change>"`, review the file it writes under
`migrations/versions/`, and commit it. A test fails while the models and migrations disagree.
In Kubernetes the `migrate` init container runs `alembic upgrade head` before the new version
starts.

## Deploy

Push to `main`. The CI workflow (`.github/workflows/ci.yml`, the platform's reusable pipeline)
lints, tests, builds and scans the image, pushes it to `ghcr.io/dev-forge-tiger/inventory-api`,
signs it and bumps `image.tag` in `dev-forge-tiger/forge-gitops` (`dev/inventory-api/values.yaml`).
Argo CD then rolls the Helm chart in `charts/inventory-api/` out to namespace
`platform-dev` as a canary: <https://inventory-api.dev.forge.localtest.me>.

To release to prod run the `promote` workflow (Actions tab, optionally with an image tag) and
merge the pull request it opens in the GitOps repo.

## Layout

| Path | What |
|---|---|
| `app/main.py` | App factory: probes, `/metrics`, OpenAPI, request logs, routers |
| `app/__main__.py` | `python -m app`: uvicorn with JSON logs (the container command) |
| `app/auth.py` | Keycloak JWT verification and the `require_role()` dependency |
| `app/items/` | Example resource (router, pydantic schemas, SQLAlchemy model). Replace it with your own |
| `app/config.py`, `app/log.py`, `app/metrics.py` | Env config (pydantic-settings), JSON logs, RED metrics |
| `app/db.py`, `app/tls.py` | SQLAlchemy engine and sessions; CA trust for outbound HTTPS |
| `migrations/` | Alembic environment and migrations |
| `charts/inventory-api/` | Helm chart: Argo Rollouts canary, Service, Ingress, HPA, ServiceMonitor, CloudNativePG cluster |
| `tests/` | pytest with FastAPI's TestClient |

The service follows the Forge service contract (ports, probes, metrics, auth, labels); keep
those parts as they are so the platform's dashboards, probes, canary checks and SSO keep working.

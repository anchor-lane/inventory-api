# inventory-api

inventory-api

Created from the Forge `fastapi-service` golden path. Owned by `platform`, part of the
`forge` system.

## Endpoints

| Path | Auth | Purpose |
|---|---|---|
| `GET /healthz` | none | Liveness: the process is up |
| `GET /readyz` | none | Readiness: 503 until PostgreSQL answers |
| `GET /metrics` | none | Prometheus metrics (`http_requests_total`, `http_request_duration_seconds`) |
| `GET /openapi.json`, `GET /docs` | none | OpenAPI document and Swagger UI |
| `GET /items`, `GET /items/{id}` | role `inventory-api:read` | Example resource |
| `POST /items`, `PUT /items/{id}`, `DELETE /items/{id}` | role `inventory-api:write` | Example resource |

Errors use FastAPI's shape, `{"detail": ...}`; an invalid body is a 422.

## Authentication

Send a Keycloak access token from realm `forge` as `Authorization: Bearer <token>`. The service
checks the signature against the realm JWKS, the issuer, the expiry, and that the token was
issued for client `inventory-api` (`aud` contains it, or `azp` equals it).

Roles are read from the token's `resource_access.inventory-api.roles` (client roles, the
Keycloak default) and `realm_access.roles` (realm roles).

## Environments

| Environment | URL | Namespace |
|---|---|---|
| dev | <https://inventory-api.dev.forge.localtest.me> | `platform-dev` |
| prod | <https://inventory-api.prod.forge.localtest.me> (after the first promotion) | `platform-prod` |

Deployments are driven by Argo CD from `dev-forge-tiger/forge-gitops` (`<env>/inventory-api/`).
CI writes the image tag to dev after every build on `main`. The `promote` workflow (run it from
the Actions tab) opens a pull request that puts the image dev runs into prod; merging it releases.

Each release is an Argo Rollouts canary: half the pods run the new version, the platform checks
their error ratio and p95 latency in Prometheus, then the rest follow. If the check fails the
rollout stops and the previous version takes all traffic again; revert the change in Git to clear
the Degraded state in Argo CD.

## Configuration

| Variable | Default | Notes |
|---|---|---|
| `PORT` | `8080` | |
| `LOG_LEVEL` | `info` | `fatal` … `trace`, `silent` |
| `OIDC_ISSUER_URL` | | Keycloak realm URL |
| `OIDC_AUDIENCE` | | Keycloak client ID (`inventory-api`) |
| `DATABASE_URL` | | From Secret `inventory-api-db-app` (CloudNativePG) |
| `SSL_CERT_FILE` | | Platform CA, added to the public CAs for outbound HTTPS (`app/tls.py`) |

## Database

PostgreSQL is a CloudNativePG cluster `inventory-api-db` created by the Helm chart. The
tables are SQLAlchemy models (`app/items/models.py`); Alembic migrations in
`migrations/versions/` are applied by the `migrate` init container before each new version starts.

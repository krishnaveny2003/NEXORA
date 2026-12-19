# Contributing

This repository follows [Conventional Commits](https://www.conventionalcommits.org/). Clear history makes reviews, releases, and bisects easier — treat every commit message as part of the product.

---

## Commit format

```text
<type>(optional-scope): short description
```

- **type** — required; lowercase (see table below)
- **scope** — optional; area of the codebase (service, package, or layer)
- **description** — imperative mood, lowercase start preferred, no trailing period

```text
feat(auth): add refresh-token rotation
fix(inventory): correct quarantine status transition
```

Optional body (after a blank line) for non-obvious rationale. Keep it short.

---

## Types

| Type | When to use |
|------|-------------|
| `feat` | New user-facing or API capability |
| `fix` | Bug fix |
| `refactor` | Internal change with no intended behavior change |
| `docs` | README or comment-only updates |
| `test` | Tests only |
| `chore` | Tooling, ignore rules, housekeeping |
| `perf` | Performance improvement |
| `build` | Dependencies, Dockerfiles, image build |
| `ci` | CI/CD configuration |
| `style` | Formatting / UI styling with no logic change |

---

## Scopes (this monorepo)

Prefer a single, specific scope:

| Scope | Area |
|-------|------|
| `auth` | `erp_backend/auth_service` |
| `purchase` | `erp_backend/purchase_service` |
| `inventory` | `erp_backend/inventory_service` |
| `production` | `erp_backend/production_service` |
| `sales` | `erp_backend/sales_service` |
| `common` | `erp_backend/common` |
| `frontend` | `erp_frontend` |
| `analytics` | `erp-analytics` |
| `compose` | Root `docker-compose.yml` / shared env wiring |
| `schema` | Cross-service ORM / `schema_sync` / Alembic patterns |

Omit the scope when the change is truly repo-wide and no single area fits.

---

## Examples from this project

### Feature

```text
feat(common): add shared logging, secrets, metrics, and service image build
feat(frontend): add eslint and vitest with permissions tests
```

### Fix / hardening

```text
fix(inventory): align notification CREATE DDL to NUMERIC
```

### Refactor

```text
refactor(schema): use NUMERIC money/qty and add audit soft-delete columns
refactor: remove finance service and GL integrations
```

### Chore / docs

```text
chore: ignore docs and align inventory notify NUMERIC DDL
docs: refresh READMEs and commit UI screenshots
chore(backend): add Alembic baselines for each service database
```

---

## Rules

1. **One concern per commit** — prefer several small commits over one mixed bag.
2. **Imperative, present tense** — `add`, `fix`, `remove`, not `added` / `fixes`.
3. **Explain why in the subject when needed** — “what” alone is often enough; put longer rationale in the body.
4. **No secrets** — never commit `.env`, keys, or credentials (use `.env.example` only).
5. **Match existing style** — look at recent `git log` on `main` before inventing new scopes or tone.
6. **Author trailer** — commit as yourself; do not add AI co-author trailers unless the project explicitly requires them.

### Good

```text
feat(sales): restore finished-goods stock on void
fix(purchase): retry failed inventory notify from outbox
```

### Avoid

```text
update stuff
Fixed bug
WIP
feat(auth): Add Login API.
```

---

## Pull requests

- Base on an up-to-date `main`.
- Title should read like a commit subject (conventional form welcome).
- Summarize **what changed** and **how to verify** (compose rebuild, endpoints touched, UI paths).
- Keep PRs focused; unrelated refactors belong in a separate PR.

---

## Local checks (when you touch that area)

| Area | Suggested check |
|------|-----------------|
| Backend service | `docker compose up -d --build <service>` · hit `/health` and `/docs` |
| Frontend | `npm run lint` · `npm test` · `npm run build` (in `erp_frontend`) |
| Schema / money | Confirm `NUMERIC` / `Decimal` — do not reintroduce floats for amounts |
| Secrets | Non-dev `APP_ENV` must not ship weak `JWT_SECRET` / `INTERNAL_SERVICE_KEY` defaults |

---

## Questions

If scope or commit type is unclear, mirror the nearest recent commit on `main` for that folder. Service-level details live in each package’s `README.md` under `erp_backend/*/`, `erp_frontend/`, and `erp-analytics/`.

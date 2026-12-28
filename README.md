# Folio

Folio is a small shared document editor. Sign in, write, import a file, share a document, comment, restore an earlier version, and edit live with another seeded user.

## How this was built

This project was built test-first. The loop for each behavior was:

1. **Red.** Write the smallest failing automated test.
2. **Green.** Write the minimum implementation that makes that test pass.
3. **Refactor.** Clean the code and re-run the suite.

`pytest`, `mypy --strict`, and `tsc --noEmit` are the development gate. A route or screen was not treated as done until that gate passed.

The backend recovery suite locked auth, documents, sharing, import, and schema rules. The frontend Zod, library-grouping, save-state, share-panel, and import-limit tests were written before those modules existed.

## Stack

- UI: React 19, TypeScript (strict), Vite, Tailwind, TipTap
- Client validation: Zod, with types generated from the FastAPI OpenAPI document
- API: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- Database: PostgreSQL 16
- Runtime: Docker Compose (`web`, `api`, `db`)

## Run

```bash
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080).

## Seeded accounts

One password for all three: `FolioDemo123`

| Email | Role in the demo |
|---|---|
| `ava@ajaia.test` | Owner |
| `ben@ajaia.test` | Person Ava shares with |
| `casey@ajaia.test` | No access |

## Import

Accepted types: `.txt`, `.md`, `.docx`. Maximum size: 2 MB. Word images, tables, and comments are dropped.

## Gate

From the host, with Compose running:

```bash
docker compose exec api mypy
docker compose exec api pytest
docker compose exec web npm run typecheck
docker compose exec web npm run test
```

Pytest inside the API container uses `folio_test`, not the demo database. The same four commands also run on the host from `apps/api` and `apps/web`.

## Docker images

Each Dockerfile has two outputs:

| Stage | Used by | Contents |
|---|---|---|
| `dev` | `docker compose` (`target: dev`) | App, tests, and development tools |
| `production` | Render, and any build without `--target` | Only what the app needs to run |

`production` must stay the last stage in each Dockerfile, because Render always builds the last one. To build the production images locally:

```bash
docker build --target production -t folio-api:prod apps/api
docker build --target production -t folio-web:prod apps/web
```

## Postman

1. Import `postman/Folio.postman_collection.json`.
2. Import `postman/Folio.local.postman_environment.json`.
3. Select the Folio local environment and run the folders in order.

Regenerate the OpenAPI document and client types with:

```bash
cd apps/api
DATABASE_URL=postgresql+psycopg://folio:folio@localhost:54329/folio \
  .venv/bin/python -c 'import json; from app.main import create_app; print(json.dumps(create_app().openapi(), indent=2))' \
  > ../web/openapi.json
cd ../web
npm run generate:api
npm run check:api
```

## Live URL

A public deployment is not up yet. Local Compose is the runnable review path.

## Collaboration, comments, and history

Open the same document as Ava and Ben. Each editor shows who else is here and their caret. Comments sit in a sheet on the editor. History lists saved snapshots; Restore puts one back.

## Left out of version 1

Suggestion mode, PDF or Markdown export, view/edit roles, SSO, offline editing, and full Word fidelity.

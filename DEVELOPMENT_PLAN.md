# Folio — Development Plan

Internal document editor for Ajaia. This plan covers the assignment in `Collaborative Document Editor.pdf` and the revisions below. Implementation starts only after this plan is approved.

## Revisions in this version

1. Test-driven development is the required way of working, and every written deliverable says so.
2. The API is Python and FastAPI. The Node.js API is retired.
3. Strict type checking and schema validation run on both the browser and the API.
4. Version 1 contains only the features listed in [Version 1 scope](#version-1-scope). Everything in [Ignored for now](#ignored-for-now) stays out.
5. The repo ships a Postman collection and a Postman environment.
6. The code carries real documentation comments, under the standard in [Comment standard](#comment-standard).

The assignment timebox is still 4–6 hours. Stop at the limit and submit a working slice with honest notes. A focused build beats an unfinished extra feature.

## What reviewers grade, and what we ship

| Evaluation point | Version 1 response |
|---|---|
| Open prompt turned into a coherent product slice | One product, Folio: create, edit, import, save, reopen, and share a document. Cuts are written down. |
| Full stack across UI, API, persistence, and access | React client, FastAPI service, Postgres, owner and share records enforced on every route. |
| Quality of editing inside the chosen scope | TipTap, mobile-first: bold, italic, underline, headings, bullet list, numbered list, autosave, formatting intact after reload. |
| File upload and sharing | Import `.txt`, `.md`, and `.docx` into a new document. An owner grants another user access. The library separates **Yours** and **Shared with you**. |
| Infrastructure and a testable build | `docker compose up` locally. The same images deployed to a free host. Reviewers pay for nothing. |
| Code clarity, maintainability, delivery discipline | Strict mypy, strict TypeScript, Pydantic and Zod at the boundaries, TDD, and a comment standard. |
| Prioritization under time pressure | Version 1 list only. Ignored items are named in the architecture note and the video. |
| Written and verbal communication | README, architecture note, AI note, `SUBMISSION.md`, Postman files, seeded credentials, 3–5 minute walkthrough. |
| Mature use of AI | AI may draft a failing test or a screen. A test written after the code, a widened scope, or an untyped boundary is rejected. Correctness is the passing suite plus a two-user pass in the browser. |

## Test-driven development

TDD is mandatory for this project, not a polish step at the end. Every document a reviewer reads states that the suite was written first and that the implementation was filled in to make those tests pass.

Cycle for each behavior:

1. **Red.** Write the smallest failing automated test that describes the behavior.
2. **Green.** Write the minimum implementation that makes that test pass.
3. **Refactor.** Clean the code without changing the test’s meaning. Re-run the suite.

Rules:

- A route, schema, or UI state does not get implementation code until a failing test exists for it.
- A bug fix starts with a test that reproduces the bug.
- AI-generated implementation that arrives without a failing test is rewritten so the test lands first. The AI workflow note records that.
- The suite must pass before a feature is called done. Type checks are part of that gate.

### Where each document says this

| Document | Required TDD statement |
|---|---|
| `README.md` | Opens with a “How this was built” note: tests first, then implementation. Documents `pytest`, `mypy`, and `tsc` as the gate. Includes the red-green-refactor loop a reviewer can follow. |
| `ARCHITECTURE.md` | Section “Test-driven development” explaining layers, what is tested first, and why the access and import tests are the spine of the design. |
| `AI_WORKFLOW.md` | Which tests were drafted with AI, which AI-written tests were rejected, and that generated production code was accepted only after a failing test existed. |
| `SUBMISSION.md` | States that the project was built test-first. Lists the test command, the type-check commands, and the Postman files. |
| Postman collection `info.description` | States that the collection mirrors the behaviors already locked by the automated tests. |
| Video script | One short beat: a failing access test, then the same behavior in the UI. |
| Module docstrings | Each test module states the behavior it locked before the implementation existed. |

### What is written first

Backend, in this order, each file failing before its route exists:

1. Auth: login, logout, current user, rejected password.
2. Documents: create, rename, save content, reopen, missing document.
3. Sharing: owner grants access, shared user reads and edits, stranger receives 404, only the owner can share or delete.
4. Import: `.txt` becomes a document, `.md` becomes a document, `.docx` becomes a document, a disallowed type and an oversized file are rejected.
5. Schema: extra JSON fields are rejected, response bodies match the Pydantic response models.

Frontend, after the API tests are green:

1. Zod schemas reject an empty title, a bad email, and a disallowed file extension.
2. API response parsers reject a payload that does not match the contract.
3. Library grouping: an owner document renders under **Yours**, a shared document under **Shared with you**.
4. Viewer of a shared document can edit. A signed-out session is sent to sign-in.

Browser verification of the two-user flow still happens after these tests pass. The automated tests do not replace that pass.

## Version 1 scope

These are the only product features to build.

### Documents

- Create a document.
- Rename a document.
- Edit content in the browser.
- Save and reopen, including after a full refresh.
- Formatting: bold, italic, underline, heading levels (paragraph, heading 1, heading 2), bulleted list, numbered list.
- Autosave after a short pause, with a visible `Saving…` / `Saved` / `Couldn’t save — Retry` state.

### File upload

- Import `.txt`, `.md`, or `.docx` up to 2 MB into a **new** editable document.
- The accepted types and the size limit are visible in the UI before the user picks a file, and again in the README.
- The original file is stored as an attachment record on the new document.
- `.txt` and `.md` keep their text. `.docx` keeps the text and the basic formatting Mammoth can extract (headings, bold, italic, lists). Images, tables, and comments inside a Word file are dropped, and the UI says so.

### Sharing

- Every document has one owner.
- The owner can grant another existing user access by email.
- A shared user can open, rename, and edit. They cannot delete the document or change who has access.
- The library shows two groups: **Yours** and **Shared with you**.
- A user with no access receives not-found, so the document’s existence stays private.
- Seeded accounts are printed on the sign-in screen and in the README:
  - `ava@ajaia.test` — owner in the demo
  - `ben@ajaia.test` — person Ava shares with
  - `casey@ajaia.test` — no access
- One shared password for all three, documented in the README, the sign-in screen, `SUBMISSION.md`, and the Postman environment.

### Persistence

- Documents, share records, users, sessions, and attachment metadata live in Postgres.
- Document HTML is sanitized before it is stored, and the sanitized HTML is what the editor reloads.
- Sharing still works after a refresh and after a new sign-in.

### Engineering quality required by the brief

- Setup and run instructions a reviewer can follow.
- A live URL on a free host, using the same container images.
- Validation and error handling on every input.
- Automated tests, written first, covering auth, documents, sharing, and import.
- `ARCHITECTURE.md` with priorities and tradeoffs.
- `AI_WORKFLOW.md` covering tools used, where AI sped the work up, what AI output was changed or rejected, and how correctness, UX, and reliability were checked.
- A 3–5 minute walkthrough (unlisted Loom or YouTube) covering the main flow, what works end to end, what was left out, key decisions, and how AI was used.
- Google Drive folder containing source, README, architecture note, AI note, `SUBMISSION.md`, the live URL, `walkthrough-url.txt`, and screenshots of sign-in, library, editor, import, and sharing. Docker setup is an extra step for reviewers, so the folder also includes a short shot of `docker compose up`.

### Added engineering deliverables

- Postman collection export plus a local environment, as specified in [Postman](#postman).
- Strict type checking and schema validation, as specified in [Type checking and schema validation](#type-checking-and-schema-validation).
- Documentation comments, as specified in [Comment standard](#comment-standard).

## Ignored for now

These are good later. They are not in version 1, and they are not started “while we are here.”

- Suggestion mode
- Export to PDF
- Export to Markdown
- Role-based permissions beyond basic access (no separate view and edit roles)
- Organizations, SSO, password reset, and email delivery
- Offline editing
- Full Word fidelity (images, tables, headers, footnotes)
- Any paid dependency or hosted service

`ARCHITECTURE.md` and the video name this list. `SUBMISSION.md` still includes the brief’s required note: what works, what is incomplete, and what another 2–4 hours would add. Live co-editing, comments, and version history were added after version 1. The suggested next slice, if asked, is suggestion mode.

## Stack

The UI stack is the one behind Lovable’s interface work: React, Vite, Tailwind, and shadcn/ui. Screens are designed mobile-first in this repo so Docker, tests, and persistence stay in one place we can run.

| Layer | Choice | Role |
|---|---|---|
| UI | React 19, TypeScript (strict), Vite, Tailwind, shadcn/ui | Mobile-first screens. |
| Editor | TipTap | Rich text, HTML in and out. |
| Client validation | Zod | Forms, file choice, and API response parsing. |
| Client types | `openapi-typescript` from the FastAPI schema | The browser’s request and response types are generated from the API. |
| Server state | TanStack Query | Loading, error, and save state between library and editor. |
| API | Python 3.12, FastAPI, Uvicorn | HTTP, OpenAPI, dependency injection. |
| API schemas | Pydantic v2, `extra = "forbid"` | Every request and every response. |
| API types | mypy `--strict` | No untyped API boundary. |
| ORM | SQLAlchemy 2.0 typed mappings, Alembic | Schema migrations, explicit SQL. |
| Database | PostgreSQL 16 | Users, sessions, documents, shares, attachments. |
| Passwords | Argon2 via `pwdlib` | Seeded accounts and the login form. |
| HTML safety | `nh3` | Allowlist sanitizer before save and before returning HTML. |
| Word import | Mammoth (Python) | `.docx` to HTML. |
| Markdown import | `markdown` | `.md` to HTML, then the same sanitizer. |
| Tests | pytest, FastAPI `TestClient`, pytest against Postgres | Written before implementation. |
| API client export | Postman Collection v2.1 and an environment file | Reviewers can call the API without the UI. |
| Runtime | Docker Compose: `web`, `api`, `db` | One command. Nginx serves the static app and proxies `/api` so the session cookie is same-origin. |

Document content is sanitized HTML. Mammoth and the Markdown converter already produce HTML, and TipTap loads HTML, so import and editing share one stored format.

### Type checking and schema validation

One contract, checked on both sides.

**Backend**

- `mypy` runs in strict mode. Untyped defs, untyped calls, and `Any` leaking across a route are failures.
- Every path operation declares `response_model`. FastAPI’s default response validation stays on.
- Every body, query, and path parameter is a Pydantic model or an annotated primitive. Models use `extra = "forbid"` so unknown fields fail with 422.
- ORM rows are never returned directly. A route maps a row into a response schema.
- Pydantic is the source of the OpenAPI document. That document is the contract the client and Postman consume.
- File uploads declare the content type and a size ceiling. The handler checks the extension and the magic of the payload before it parses.

**Frontend**

- `tsconfig` is strict: `strict`, `noUncheckedIndexedAccess`, `noImplicitOverride`, `exactOptionalPropertyTypes`.
- `tsc --noEmit` is part of the same gate as `pytest` and `mypy`.
- Zod schemas validate sign-in, rename, share-by-email, and the file the user picked.
- Every API response used by the UI passes through a Zod parser at the client boundary. A shape the parser rejects surfaces as an error state, not a half-rendered document.
- TypeScript types for those calls are generated from `openapi.json`. A committed check fails if the generated file drifts from the running API schema.
- The editor does not trust raw HTML from the server. The API has already sanitized it, and the client renders it only through TipTap’s parser.

**Gate, run from the Compose stack and from the host**

```text
docker compose exec api mypy
docker compose exec api pytest
docker compose exec web npm run typecheck
docker compose exec web npm run test
```

The README lists these four commands and states that they were the development gate, in TDD order: a new pytest failed first, then the implementation made it pass, then mypy and `tsc` stayed clean.

## Product behavior

### Screens

Phone layout is the default. From about 768px the editor column widens and the toolbar can sit on one line. Nothing depends on hover. Targets are at least 44px.

1. **Sign in.** One-tap buttons for Ava, Ben, and Casey, plus email and password. The password and the purpose of each account are on the screen.
2. **Library.** New and Import in the header. Cards under **Yours** and **Shared with you**. Each card shows the title, the relative update time, and a badge: Owner or Shared.
3. **Editor.** Back, inline title, save state, horizontally scrolling toolbar, paper canvas. Share opens a full-height sheet on a phone and a dialog from 768px up.
4. **Import.** The accept list and the 2 MB limit are visible before the file picker. A bad file stays on the library with a specific message: type, size, or unreadable content.
5. **States.** Empty library, missing document, failed save, API unavailable, validation errors on the form that caused them.

Visual direction: warm paper for the document, neutral chrome, one accent, system UI type for the app, a serif face for the document body.

### Access

| Action | Owner | Shared user | No access |
|---|---|---|---|
| Open | yes | yes | 404 |
| Rename or edit content | yes | yes | 404 |
| Grant or remove access | yes | 403 | 404 |
| Delete | yes | 403 | 404 |

Sharing with yourself, an unknown email, or someone who already has access returns a field message. Title length is 1–200 characters. Stored HTML is capped at about 500 KB.

There is one access level besides ownership. Separate view and edit roles are in the ignored list.

### API

| Method and path | Behavior |
|---|---|
| `POST /api/auth/login` | Email and password. Sets an httpOnly session cookie. |
| `POST /api/auth/logout` | Clears the session. |
| `GET /api/auth/me` | Current user, or 401. |
| `GET /api/documents` | Documents the user owns or can access. Each item includes `relationship`: `owner` or `shared`. |
| `POST /api/documents` | Create an empty document owned by the caller. |
| `POST /api/documents/import` | Multipart file. Creates the document and the attachment. |
| `GET /api/documents/{id}` | Document plus, for the owner, the list of people with access. |
| `PATCH /api/documents/{id}` | Title, content, or both. Owner or shared user. |
| `DELETE /api/documents/{id}` | Owner only. |
| `POST /api/documents/{id}/shares` | `{ "email": "..." }`. Owner only. |
| `DELETE /api/documents/{id}/shares/{user_id}` | Owner only. |

Error body, also a Pydantic model:

```json
{ "error": { "code": "not_found", "message": "Document not found." } }
```

Validation failures use FastAPI’s 422 payload, and the client maps it to the form fields. Autosave waits about 800ms after the last edit. The title saves on blur.

## Data model

```mermaid
erDiagram
  User ||--o{ Document : owns
  User ||--o{ Session : has
  User ||--o{ DocumentShare : receives
  Document ||--o{ DocumentShare : shared_via
  Document ||--o{ Attachment : has

  User {
    string id
    string email
    string name
    string passwordHash
  }
  Document {
    string id
    string title
    string contentHtml
    string ownerId
    datetime updatedAt
  }
  DocumentShare {
    string id
    string documentId
    string userId
  }
  Attachment {
    string id
    string documentId
    string filename
    string mimeType
    int byteSize
  }
  Session {
    string id
    string userId
    datetime expiresAt
  }
```

`DocumentShare` is unique on document plus user. The owner is not also a share row. There is no permission column in version 1.

## Infrastructure

```mermaid
flowchart LR
  Browser --> Nginx
  subgraph compose [Docker Compose]
    Nginx[web: Nginx static plus /api proxy]
    Api[api: FastAPI via Uvicorn]
    Db[(db: Postgres 16)]
    Nginx --> Api
    Api --> Db
    Api --> Volume[uploads volume]
  end
```

- `docker compose up --build` migrates, seeds Ava, Ben, and Casey, and serves `http://localhost:8080`.
- `api` and `web` are multi-stage images. Python dependencies install inside the API image. The web image is a Node build stage plus Nginx.
- Postgres data and uploads use named volumes.
- The API container waits on a healthy database, then runs Alembic and the seed.
- `.env.example` lists every variable. Secrets stay out of git.
- Tests use a separate Postgres database created by Compose, so the suite never writes the demo data.

**Live URL.** Deploy the same images to Render or Fly.io on a free tier, with that tier’s Postgres. The README and `SUBMISSION.md` repeat the URL and the seeded password.

## Repository

```text
folio/
  apps/web/                         React app
    src/
    openapi.json                    Pulled from the API and committed
    src/api/schema.d.ts             Generated. Drift check fails the gate
  apps/api/
    app/
      main.py
      models.py                     SQLAlchemy mappings
      schemas.py                    Pydantic request and response models
      sanitizer.py
      routers/
      services/
    tests/
      test_auth.py
      test_documents.py
      test_sharing.py
      test_import.py
      test_schemas.py
    alembic/
    pyproject.toml                  mypy strict, pytest, ruff
  postman/
    Folio.postman_collection.json
    Folio.local.postman_environment.json
  docker-compose.yml
  README.md
  ARCHITECTURE.md
  AI_WORKFLOW.md
  SUBMISSION.md
  walkthrough-url.txt
  screenshots/
```

## Postman

Committed under `postman/` so a reviewer can import both files and call the API.

**`Folio.postman_collection.json`** (Collection v2.1), folders in this order:

1. Auth — login as Ava, login as Ben, login as Casey, current user, logout, bad password.
2. Documents — create, list, get, rename, update content, delete.
3. Sharing — Ava shares with Ben, Ben reads and updates, Casey gets 404, Ben cannot share or delete.
4. Import — `.txt` success, `.pdf` rejected.

Collection tests, written against the same behaviors as pytest:

- Login stores nothing sensitive beyond the cookie jar. Postman uses the session cookie from the login response.
- Create stores `documentId` in the collection variables.
- Share and the forbidden calls assert status codes and the `error.code` field.

The collection `info.description` states that these requests mirror the pytest suite, and that the suite was written before the routes.

**`Folio.local.postman_environment.json`**

| Variable | Value |
|---|---|
| `baseUrl` | `http://localhost:8080` |
| `avaEmail` | `ava@ajaia.test` |
| `benEmail` | `ben@ajaia.test` |
| `caseyEmail` | `casey@ajaia.test` |
| `password` | the seeded password |
| `documentId` | empty, set by the create request |

A second environment file is added only when the live URL exists: `Folio.live.postman_environment.json` with that host as `baseUrl` and the same accounts. `SUBMISSION.md` names both files and the import steps (Postman → Import → collection, then the environment).

The collection is generated from the FastAPI OpenAPI document and then the test scripts above are added by hand. Regeneration does not drop those scripts. The README records the generate command.

## Comment standard

Comments explain a decision a reader cannot see from the next line. They do not narrate the code.

Required:

- Every Python package and every router module starts with a module docstring: what it owns, who may call it, and the failure modes (401, 403, 404, 422).
- Every public function and FastAPI dependency has a docstring with purpose, arguments, the auth expectation, and what it raises.
- Every Pydantic model has a one-line docstring when the field names are not enough, plus `Field` descriptions that show up in OpenAPI and Postman.
- Every test module docstring names the behavior it locked and notes that the test was written before the implementation.
- React components that encode a product rule (library grouping, save state, share sheet, import limits) have a short file-level comment pointing at that rule.
- Zod schemas have a comment naming the matching Pydantic model.

Inline comments are required at:

- The 404-versus-403 branch, because hiding existence is a product decision.
- The sanitizer allowlist, listing which tags formatting needs and why images are absent.
- The import size and extension checks.
- The autosave timing constant.
- The session cookie flags (`HttpOnly`, `SameSite`, `Secure` outside local).

Not allowed:

- Comments that restate the next statement.
- Commented-out code.
- TODOs for ignored features. Those live only in `ARCHITECTURE.md`.

## Written deliverables

**README.md.** What Folio is. A “How this was built” section that states test-driven development in plain language and lists the red-green-refactor loop. Stack, including FastAPI and strict mypy / `tsc`. `docker compose up`. The four gate commands. Seeded users. Accepted file types and the 2 MB limit. Postman import steps. Live URL. The ignored list.

**ARCHITECTURE.md.** Priorities. Why HTML storage, why one access level plus ownership, why FastAPI, why Postgres, why the OpenAPI document is the contract. A “Test-driven development” section covering the pytest spine and the frontend schema tests. Access rules. Sanitizer. What another 2–4 hours would add (version history), without building it.

**AI_WORKFLOW.md.** Tools: Cursor and Grok. Where AI sped the work: failing tests, Pydantic models, shadcn layout. What was rejected: tests written after the fact, real-time collaboration, view/edit roles, untyped handlers, decorative UI. Verification: pytest, mypy, `tsc`, Zod contract check, two-browser share pass, phone-width pass.

**SUBMISSION.md.** Inventory of the Drive folder. States test-driven development. Live URL. Credentials. Postman collection and environment filenames. What works. What is incomplete. The next 2–4 hours.

**walkthrough-url.txt.** Link, filled after recording.

**Video, 3–5 minutes.** Ava signs in, formats a note, reloads, imports a file, shares with Ben, Ben edits, Casey is blocked. Then: ignored features, FastAPI plus strict schemas, TDD (the access test was written first), and how AI output was checked. A timed script ships next to the README.

## Build order

Each step starts with a failing test. Implementation for that step starts only after the failure is seen.

| Step | Time | Test written first | Then |
|---|---|---|---|
| 1 | 50 min | Auth tests against an empty app | Compose, Postgres, SQLAlchemy models, Alembic, seed, session login |
| 2 | 70 min | Document and sharing tests | Routes, 404/403 rules, sanitizer, mypy clean |
| 3 | 40 min | Import tests, including rejected types | Multipart handler, Mammoth, Markdown, attachment row |
| 4 | 30 min | Schema tests for unknown fields and response models | Pydantic `extra = forbid`, OpenAPI export |
| 5 | 80 min | Zod and library-grouping tests | Mobile-first library and editor, autosave, generated client types |
| 6 | 40 min | Share-sheet and import-limit tests | Share sheet, import UI, error copy |
| 7 | 30 min | Postman assertions for the share flow | Collection export, local environment, descriptions |
| 8 | 40 min | README gate section reviewed against the commands | Deploy, `ARCHITECTURE.md`, `AI_WORKFLOW.md`, `SUBMISSION.md` |
| 9 | 20 min | — | Screenshots, video script, buffer |

Step 9 has no new test. If the clock hits six hours earlier, stop, write the incomplete-work note, and submit. Do not start the ignored list to fill time.

## Definition of done

- A reviewer can sign in as Ava, edit, refresh, import, share with Ben, and see Casey blocked, on the live URL and via `docker compose up`.
- `pytest` and the frontend tests were written before the code they describe, and they pass.
- `mypy --strict` and `tsc --noEmit` pass. Unknown JSON fields are rejected. API responses are parsed by Zod.
- `postman/Folio.postman_collection.json` and `postman/Folio.local.postman_environment.json` import cleanly and run the auth, document, sharing, and import folders against localhost.
- README, `ARCHITECTURE.md`, `AI_WORKFLOW.md`, `SUBMISSION.md`, and the Postman description each state that the project was built test-first.
- Public modules and route handlers follow the comment standard.
- The ignored list is absent from the product.
- Phone width and a desktop width both complete the Ava → Ben flow.
- The Drive folder matches the brief: source, README, architecture note, AI note, `SUBMISSION.md`, live URL, `walkthrough-url.txt`, screenshots.

## Approval

No application code is written until this plan is approved. After approval, work starts at step 1 with the failing auth tests.

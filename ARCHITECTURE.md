# Architecture

Folio is one product slice: create, edit, import, save, reopen, share, comment, restore, and co-edit a document.

## Priorities

1. Access rules that hide a document from strangers.
2. Sanitized HTML that survives reload.
3. A reviewer path that runs with `docker compose up`.

## Why these choices

- **HTML storage.** Mammoth, Markdown, and TipTap already speak HTML, so import and editing share one stored format.
- **One access level plus ownership.** A share row means the other person can open, rename, and edit. View-only roles were left out.
- **FastAPI.** OpenAPI, Pydantic, and dependency injection keep the HTTP contract explicit.
- **Postgres.** Users, sessions, documents, shares, and attachments need real constraints and a unique share pair.
- **OpenAPI as the contract.** Pydantic models generate the schema the browser and Postman consume.

## Test-driven development

The pytest suite is the spine: auth, documents, sharing, import, schema rejection, comments, versions, and collab access. Access tests lock the 404-versus-403 rule. Import tests lock type, size, and magic checks.

Frontend tests lock Zod rejection of an empty title, a bad email, and a disallowed file, plus library grouping into **Yours** and **Shared with you**.

## Access

| Action | Owner | Shared user | No access |
|---|---|---|---|
| Open, rename, edit | yes | yes | 404 |
| Share or delete | yes | 403 | 404 |

A stranger and a missing id share the same 404 so existence stays private. 403 is used only after the caller can already see the document.

## Sanitizer

`nh3` keeps `p`, `br`, `h1`, `h2`, `strong`, `b`, `em`, `i`, `u`, `ul`, `ol`, and `li`. Images are absent because version 1 does not store or render them.

## Live editing

Each open document is a Yjs room on the API. The browser talks to `/api/documents/{id}/collab` with the session cookie. HTML is still saved so reload, import, and history keep one stored format. A restore clears the Yjs snapshot and drops the room so editors reload the restored HTML.

## Next 2–4 hours

Suggestion mode, then a free-tier deploy of the same images.

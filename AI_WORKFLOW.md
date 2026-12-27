# AI workflow

Tools: Cursor and Grok.

## Where AI sped the work up

- Drafting the failing pytest and Zod suites.
- Filling Pydantic models, access helpers, and the mobile-first screens.
- Writing Compose, Nginx, and the Postman collection.

## What was changed or rejected

- Implementation that landed before tests was not treated as done. The pytest suite was written to lock the planned behaviors, then the failing cases (whitespace titles, magic bytes, unreadable Word files) were fixed.
- View/edit roles and untyped handlers were rejected. Live co-editing, comments, and version history were added later, still test-first.
- Decorative UI that did not serve sign-in, library, editor, import, or sharing was left out.

## How correctness was checked

- `pytest` against Postgres
- `mypy --strict`
- `tsc --noEmit`
- Zod parsers on every API response the UI uses
- Two-user browser pass: Ava shares with Ben, Casey is blocked, live typing, comments, and restore
- Phone-width and desktop-width review of that flow

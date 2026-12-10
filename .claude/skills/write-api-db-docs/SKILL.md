---
name: write-api-db-docs
description: Writes and reviews the API and database docs for a feature (stages 3d and 3e) - endpoint docs in docs/api/endpoints/*.md with the api.md index, and the shared schema in docs/database/db.md, derived from the spec and screens, extended in place from the templates, checked for consistency with the spec, screens and existing docs, and trimmed of noise. Use when the user asks to design or document an API, endpoints, request/response, database schema, tables, ERD or migrations, or when stage 3c is done and 3d/3e start. Also use when a spec or screen change affects an existing endpoint or table.
license: MIT
---

# Write API and DB docs

Stages 3d and 3e of the workflow in `CLAUDE.md`. These docs are shared across features and stages: stage 4 builds directly from them and test cases check them, so a duplicated, drifting or contradictory entry misleads every later stage. The spec says what the feature does; these docs say how it is exposed and stored, without restating behavior.

Use inside the stage 3 brainstorm (`superpowers:brainstorming`). Do 3d and 3e only for what the task needs (a feature with no new data or endpoint skips the matching step). Write into `docs/`, and do not invoke `superpowers:writing-plans` afterwards (that is 4a).

## Workflow

### 1. Read before writing

Read the feature's spec (`docs/specs/CODE-feature-name.spec.md`), its `docs/screens/*.screen.md` (fields, states, errors, which API field each element maps to), the stack's `docs/architecture/*_ARCHITECTURE.md` (data access, naming, auth), and the current `docs/api/api.md`, `docs/api/endpoints/*.md` and `docs/database/db.md`. If the spec is missing, stop and send the user back to 3b; do not invent behavior.

### 2. Plan the delta

List what the feature adds or changes: endpoints (grouped by resource, not by feature `CODE`), tables, columns, indexes, and which existing entries are touched. Derive each from a spec rule or screen element; anything without a source is dropped or asked about (AskUserQuestion, recommended option first). Undecided items go to the doc's notes with an owner, never guessed. Show the delta to the user and confirm before writing.

### 3. Write the API docs (3d)

- `docs/api/api.md` is created from `.claude/skills/init-project/templates/api.md` on the first loop: adapt its conventions to the project and confirm them with the user. Afterwards only add rows to the group table; change a convention only with the user's agreement, since it applies to every endpoint.
- One `docs/api/endpoints/<group>.md` per resource group from `.claude/skills/init-project/templates/api-endpoint.md`. Extend an existing group file in place. Per endpoint: method and path, one-line purpose, request, success response, side effects, and one error line per status/code. Link the related spec at the top.
- Use the `api.md` envelope and error format exactly; never redefine them per endpoint. Do not return sensitive fields, and keep error wording from leaking information the spec says must not leak.
- Do not copy spec rules (limits, durations, flow) into endpoints beyond what a client needs to call them; link or name the spec rule instead.

### 4. Write the DB doc (3e)

- `docs/database/db.md` is one shared doc, from `.claude/skills/init-project/templates/db.md` on the first loop and extended in place afterwards. Never create a per-feature file.
- Schema in DBML. Per table: primary key, `not null` and defaults, timestamps, foreign keys, indexes and unique constraints the spec needs, and a `Note` naming the spec that defines it. Types and naming follow existing tables.
- `Notes` section: only what the schema cannot express (lifecycle, invariants, enum meanings, migration order, backfills, destructive changes).
- Store only data some spec rule requires. Secrets and credentials are stored hashed or not at all, matching the spec's Security Notes.

### 5. Review: consistency and conflicts

Fix each failure before moving on:

1. **Spec and screen coverage:** every spec requirement and error that needs a call or stored data has an endpoint or column; every screen element's mapped API field exists in a request or response; every error state on a screen has an error code.
2. **Cross-doc agreement:** endpoint field names, types, optionality and limits match the DB columns and the spec values; one name per concept across spec, screens, API and DB; status codes and error codes follow the `api.md` convention.
3. **Existing entries:** the delta does not duplicate, rename or break an existing endpoint or table; a breaking change to one is flagged to the user, not made silently.
4. **Upstream gaps:** if the spec or a screen is wrong or silent, report it and send the user back to 3b or 3c; do not edit those files here.
5. **Testability:** each endpoint's success and error lines can become pass/fail test cases.

### 6. Review: trim the noise

Remove what lengthens the docs without informing: text restating the spec or `api.md` conventions, rationale and history, implementation hints (ORM, framework, query code), example payloads that add no field, unused tables, columns or endpoints, empty template sections and placeholder text, and defensive filler ("etc.", "as needed"). Keep every field, constraint and error a developer would otherwise have to guess.

### 7. Report

Report the files changed, review results (conflicts found and resolved, what was trimmed), spec or screen gaps sent back upstream, and open points carried forward. These docs have no index status; the user reviews them with the rest of stage 3, and commits happen only when the user asks, following `.claude/rules/git-workflow.md`. Do not start build work.

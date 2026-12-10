---
name: nextjs-code-review
description: Reviews Next.js App Router code (stage 4d) against this project's NEXT_ARCHITECTURE.md, the feature spec and the screen prototype - Server/Client Component boundaries, Server Actions, data fetching and caching, middleware, route handlers, metadata, performance and security - and reports findings by severity. Use when the user asks to review Next.js code, check a Next.js change before merge, or when stage 4c passes and 4d starts for a Next.js sub-project. Also use after implementing or changing a feature under src/<next-project>/, even if the user only says "review".
license: MIT
---

# Next.js code review

Adapted from [giuseppe-trisciuoglio/developer-kit `nextjs-code-review`](https://github.com/giuseppe-trisciuoglio/developer-kit/tree/main/plugins/developer-kit-typescript/skills/nextjs-code-review) (MIT). The generic App Router checks are kept; what counts as correct comes from this project's own docs, because a review that only knows generic best practice would approve code that breaks the agreed architecture.

Stage 4d of the workflow in `CLAUDE.md`, counterpart of `flutter-dart-code-review`. App Router only; do not suggest Pages Router migration or style preferences the architecture does not require.

## Workflow

### 1. Set scope and read the standards

Scope is the diff against `main` (`git diff main...HEAD`) unless the user names files. Read, in order: `docs/architecture/NEXT_ARCHITECTURE.md` (layering, folders, naming, error handling, auth, styling), the feature's spec and plan in `docs/`, and the `.screen.md` / `.screen.html` of the screens it builds. Check the project's Next.js version, since caching defaults differ between versions. Stop and say so if `NEXT_ARCHITECTURE.md` is missing.

### 2. Check against the architecture first

Any deviation from `NEXT_ARCHITECTURE.md` (folder placement, dependency direction, naming, forbidden libraries, layering) is a finding, because stage 4 must follow it unless the user approved a change. Then check against the spec and screens: every spec rule, error and screen state has code, and nothing extra was built.

### 3. Check the code

Report only issues you verified in the actual code; each item below is a prompt to look, not a quota.

**Component boundaries**
- `'use client'` only where state, effects, handlers or browser APIs are needed, and as deep in the tree as possible; not on pages or layouts.
- Server Components do not import client-only modules; Client Components do not import `server-only` modules, Prisma or env secrets (only Server Actions).
- Props crossing to a Client Component are serializable; context providers sit in their own Client Component.

**Server Actions and route handlers**
- Input validated server-side with the feature's Zod schema; authorization checked (not just authentication); returns the typed result, never throws raw errors across the boundary.
- Mutations call `revalidatePath` / `revalidateTag` for the data they change.
- Route handlers exist only for cases actions cannot cover (webhooks, non-browser clients, non-HTML responses) and validate input and auth themselves.

**Data fetching and caching**
- Reads go through `queries/`, none inline in `page.tsx`; independent fetches use `Promise.all`; slow independent sections stream via `<Suspense>`.
- Static vs dynamic rendering is deliberate; `generateStaticParams` where params are known; no sensitive data in props sent to the client.

**Middleware and auth**
- `middleware.ts` scoped by `config.matcher`, Edge-safe (no Prisma), only route protection; session access via the shared server helper.

**Routes, metadata, UI**
- Each route segment that loads data has `loading.tsx`, `error.tsx` and `not-found.tsx` where it can fail or be empty; `generateMetadata` on dynamic pages.
- Images use `next/image` with dimensions (`priority` on the LCP image), fonts via `next/font`, third-party scripts via `next/script`; no layout shift from dynamic content.
- Styling uses tokens and shared primitives from `docs/design/`; no hardcoded colors or spacing; semantic HTML, labels and focus states as the screen spec states.

**Security and quality**
- No secrets or `NEXT_PUBLIC_` misuse, no `dangerouslySetInnerHTML` with unsanitized input, no sensitive fields in responses or logs.
- Immutable updates, no `console.log`, functions under ~50 lines and files under ~800, errors handled explicitly. Security-sensitive changes (auth, user input, DB, external calls) also go to the `security-reviewer` agent.

### 4. Verify, then trim

Before reporting, re-read the code around each finding and drop it if the pattern is not actually violated, if the fix does not fit this codebase, or if it is a style preference. Merge duplicates (one root cause, one finding). Fewer high-confidence findings beat a long list that hides the important ones.

### 5. Report

Findings first, grouped by severity, each with `file:line`, what is wrong, why it matters here and a concrete fix:

| Severity | Meaning | Action |
|---|---|---|
| CRITICAL | Security hole, data exposure, broken behavior | Must fix |
| HIGH | Spec or architecture violation, real bug or performance problem | Should fix |
| MEDIUM | Maintainability concern | Consider |
| LOW | Minor | Optional |

Then list what was checked and found fine in one or two lines, and any spec or doc gaps for the user to take back to the matching stage. Review only: do not edit code. Stage 4d passes when no CRITICAL or HIGH findings remain; the user decides when to re-review after fixes.

---
name: write-spec
description: Writes and reviews the functional spec for a feature (stage 3b) - one docs/specs/CODE-feature-name.spec.md built from the accepted intent and the template, checked for consistency against the intent, existing specs and core docs, trimmed of noise, and registered in docs/specs/01_spec.md as Draft. Use when the user asks to write, draft, update or review a spec or functional requirements, or when stage 2 is Accepted and stage 3b starts. Also use when a requirement change or bug fix alters what a feature does, even if the user does not say "spec".
license: MIT
---

# Write spec

Stage 3b of the workflow in `CLAUDE.md`. The spec is the single source of truth for what a feature does; screens, API, DB, plan and test cases are all derived from it, so a wrong or vague line here is copied into every later stage. That is why this skill writes and reviews in one pass: a spec that has not been checked for conflicts and noise is not done.

Use inside the stage 3 brainstorm (`superpowers:brainstorming`). Write into `docs/specs/`, not the brainstorming skill's default location, and do not invoke `superpowers:writing-plans` afterwards (that is 4a).

## Workflow

### 1. Read before writing

Read, in this order: the intent in `docs/plan/` (must be `Accepted` in `01_plan.md`; if not, stop and say so), its source requirement, `docs/specs/01_spec.md` and every existing spec that shares the feature area or the same actors/data, and the stack's `docs/architecture/*_ARCHITECTURE.md` only for constraints that change behavior. Read `docs/api/`, `docs/database/db.md` and `docs/screens/` entries of the feature when they exist, because they already encode decisions the spec must not contradict.

### 2. Settle the open points

List the intent's Open questions plus anything the requirement leaves ambiguous (limits, durations, who can do what, what happens on failure). Ask only what changes the behavior (AskUserQuestion when options are clear, recommended option first). Whatever the user cannot decide goes to the spec's `Open Questions / Follow-ups` with an owner, never guessed into a requirement. Do not reopen decisions the intent already made.

### 3. Write the spec

Create `docs/specs/CODE-feature-name.spec.md` from `.claude/skills/init-project/templates/spec.md`. That template is the only format: keep its sections and order, delete the ones that do not apply, add none. `CODE` is a short uppercase feature-area id, reused from existing specs in the area; `feature-name` is kebab-case. Updating an existing spec edits it in place.

- **Summary:** two or three sentences, what and why.
- **Scope:** in and out of scope; every out-of-scope item names where it lives ("separate spec") or that it is dropped.
- **Actors:** only actors that appear in Requirements.
- **Requirements:** numbered, testable rules with exact values (limits, durations, thresholds, formats). Write behavior, not implementation: no endpoints, table names, component names or libraries; those belong to API, DB and architecture docs.
- **Error Handling:** one line per condition with the exact behavior or message intent, including wording that must not leak information.
- **Security Notes / Open Questions:** only if real; delete otherwise.

Every intent requirement must land somewhere in the spec, and every line in the spec must trace back to the intent or to an answer from step 2. If a line cannot be traced, remove it.

### 4. Review: consistency and conflicts

Re-read the finished spec against its sources and check each point, fixing what fails before moving on:

1. **Intent coverage:** every requirement and constraint in the intent appears; every Open question is answered or carried forward.
2. **Internal consistency:** one term per concept; every value stated once and equal everywhere it is mentioned (a limit in Requirements matches the one in Error Handling and Security Notes); steps do not contradict each other; every out-of-scope item is absent from Requirements.
3. **Cross-spec conflicts:** compare with each related spec for the same actor, data, state or rule (for example a shared token lifetime, role, or status value). If they disagree, do not pick silently: tell the user which spec should change and fix it in the same task only with their agreement.
4. **Downstream docs:** existing `docs/api/`, `docs/database/db.md` or screens that the change makes wrong are listed for the cascade, not edited here.
5. **Testability:** each requirement can be turned into a pass/fail test case; replace vague words ("fast", "secure", "appropriate") with a value or delete them.

### 5. Review: trim the noise

Cut what makes the spec longer without making it clearer, because readers (and later stages) have to read all of it:

- text that restates the Summary, the template, or another section;
- rationale, history, alternatives considered and implementation hints (those live in the intent, architecture or git);
- defensive filler ("etc.", "as needed", "and so on"), generic best-practice advice, and obvious statements;
- empty or placeholder template sections and unused actors;
- examples that add no rule.

Keep every rule, value and error that a developer or tester would otherwise have to guess. Aim for the shortest spec that still leaves nothing to guess; do not shorten by dropping a requirement.

### 6. Register and report

Add or update the entry in `docs/specs/01_spec.md` with `Status: Draft`, using `.claude/skills/init-project/templates/spec-index.md` (one or two sentence overview, no duplicated detail). Update the entry in place when a spec changes; a changed Approved spec goes back to `Draft`.

Report briefly: the spec path, the review results (conflicts found and how they were resolved, what was trimmed), carried-forward Open Questions, and downstream docs that need updating. The spec stays `Draft` until the user reviews it; then set `Approved` and commit only when the user asks, following `.claude/rules/git-workflow.md`. Do not start 3c-3e or any build work.

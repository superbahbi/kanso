# Context architecture

Design proposals never modify the workspace. Adapt to what exists.

## Principles

- **Route, don't dump.** A parent file says where to look and when; the child holds the detail. The agent loads a child only when the task needs it.
- **One home per fact.** Every rule lives in exactly one file. Others link.
- **Scope matches relevance.** The more specific the task, the deeper the file.
- **Source and tools over prose.** If code, config, or a check expresses it, do not restate it, unless a short pointer saves the agent real discovery effort or prevents a likely mistake (for example which of several entry points or commands is canonical).
- **Small always-loaded set.** Everything loaded on every task must earn its tokens.

## Layers (use only the ones that pay off)

| Layer | Holds | Loaded |
|---|---|---|
| Global | What the project is, how to build/test/run, hard cross-cutting rules, routing table | Always (keep short) |
| Domain | Conventions for an area (frontend, API, data, infra) | When working in that area |
| Feature | Intent, constraints, and decisions for one feature | When working on that feature |
| Task | Checklist or contract for one kind of job (migration, release, review) | When doing that job |
| Role | How to behave for a stage (see `roles-workflows.md`) | When acting in that role |

A small project may need only a global file. A monorepo may need a global file plus one per package. Do not create empty layers.

## Routing pattern

A routing entry says what and when, in one line each:

```
## Where to look
- API handlers, auth, errors: `docs/api.md`
- Database migrations: `docs/migrations.md`
- Releasing: `docs/release.md`
```

Rules for routing:
- Relative paths from the file that contains them, resolving inside the root.
- One level of indirection where possible; deep chains hide context.
- No cycles (A routes to B routes to A) unless one side is a mere "see also".
- Tool-specific entry files (`CLAUDE.md`, `GEMINI.md`) should point at one shared file (for example an `@` import of `AGENTS.md` or a one-line route) where the tool supports it, rather than duplicating it.
- Prefer path-scoped or glob-scoped rules (such as `.claude/rules/` or `.cursor/rules/`) for directory-specific conventions when the host supports them, so domain rules load automatically only when editing matching paths instead of bloating the root file.

## Designing a proposal

1. Inventory existing context and note what is already well placed.
2. List the task types agents actually perform here.
3. For each, decide the minimum context needed. That defines the scoped files.
4. Propose the smallest change from the current layout that achieves it: which files stay, which split, which merge, which are removed.
5. Show the result as a tree and, if useful, a Mermaid routing diagram (paths only).
6. Estimate the always-loaded size before and after, labeled as an estimate.
7. List risks: behavior that depends on a rule you propose to move.

## When not to restructure

- The workspace already routes well and files are short.
- The cost of moving files (broken links, tool conventions, team habits) exceeds the context saved.
- A tool requires a specific filename or location. Keep it and slim its content instead.

Say so plainly. "No structural change recommended" is a valid design.

## Example tree (illustrative, not a template)

```
AGENTS.md                 global: purpose, build/test, routing (short)
docs/
  api.md                  domain
  release.md              task
.agents/roles/
  reviewer.md             role
```

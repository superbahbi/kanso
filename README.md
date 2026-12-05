<img src="assets/icon.svg" width="64" height="64" alt="">

# Kanso

**Less context. Better intelligence.**

Kanso is an [Agent Skill](https://agentskills.io/specification) that helps coding agents design, audit, and maintain lean, hierarchical context for a project: `AGENTS.md`, `CLAUDE.md`, rules, docs, role definitions, and workflow contracts.

The installed skill is plain markdown: no scripts, no dependencies, no network. (The repository also holds development-only lint tests under `tests/`; they are not installed.)

## The problem

Agent instructions grow by accretion. Files restate what the code already says, repeat each other, drift out of date, and contradict one another. Every task pays to load all of it, and the agent is left to guess what matters.

## What Kanso does

- **Audit:** classifies instructions as derivable from code, mechanically enforceable, judgment-dependent, stale, conflicting, or duplicated, and reports before touching anything.
- **Design:** proposes a context hierarchy (global, domain, feature, task, role) that fits your existing layout, with routing so agents load only what a task needs.
- **Organize:** applies an approved plan in small, reversible steps.
- **Validate:** checks references, containment, size, duplication, cycles, and role and stage contracts.
- **Optimize:** proposes removals and merges with the reasoning shown, then applies them only after approval.
- **Roles and workflows:** templates for responsibility, inputs, outputs, done-when, validation, and handoff. Roles are documents the host agent follows, not running agents.

## What Kanso does not do

- It is not a CLI, app, MCP server, dashboard, orchestrator, or agent runtime.
- It does not run code, install anything, or use the network.
- It does not change files without an approved change plan.
- It does not make your agent's sandbox stronger. See [SECURITY.md](SECURITY.md).

## Install

```sh
npx skills add superbahbi/kanso
```

This tracks the default branch. Requires Node.js 22.20+ for the [Skills CLI](https://github.com/vercel-labs/skills) (tested with 1.10.1). Kanso never updates itself.

**Pinned, immutable install.** The CLI accepts a branch or tag after `#`, not a commit hash (tested: a hash fails), and tags can be moved. For an exact revision, clone, check out the full hash, verify it, and install from the local path:

```sh
git clone https://github.com/superbahbi/kanso.git
cd kanso
git checkout --detach <full-commit-sha>
git rev-parse HEAD            # must print the same hash
npx skills@1.10.1 add ./ -a claude-code --copy
```

This was tested against an older commit and installed that commit's files. Review the diff between revisions before you move to a new one.

**What gets installed.** Only `skills/kanso/` — six plain Markdown files, zero scripts, zero dependencies (CI installs with the Skills CLI and verifies no other files are copied):

```text
skills/kanso/
├── SKILL.md
└── references/
    ├── architecture.md
    ├── audit.md
    ├── migrate.md
    ├── roles-workflows.md
    └── validate.md
```

Examples and `tests/` are not installed.

**Telemetry.** Kanso collects nothing. The Skills CLI has its own anonymous telemetry and audit requests, separate from Kanso; set `DISABLE_TELEMETRY=1` (or `DO_NOT_TRACK=1`) to turn them off.

You can also copy `skills/kanso/` into your agent's skills directory by hand.

## Supported agents

The Skills CLI documents install paths for Claude Code (`.claude/skills/`) and for Codex and OpenCode (`.agents/skills/`), among others. What has actually been tested is listed in [`tests/evals/results/`](tests/evals/results/); anything not listed there is untested. T3 Code is not a Skills CLI target. It runs coding agents such as Claude Code and Codex, so it may work through them, but that is **not verified**.

## Usage

With your workspace approved as the root, ask in plain language (Kanso will first confirm the workspace root and host safeguards before reading files):

- "Use Kanso to audit this workspace's agent instructions."
- "Design a context architecture for this monorepo, with reviewer and QA roles."
- "Optimize our AGENTS.md. Show me the plan first."
- "Validate that all context references resolve."

Kanso first confirms the workspace root and checks that your host is set up safely (a narrow root, file reads and writes limited to it, and gated writes); if that cannot be confirmed it reads nothing from the workspace and offers design-only help. A disposable checkout or container limits what a bad write can lose; it does not stop the agent reading outside the checkout, so it is not confirmation of containment.

**Activation is probabilistic.** Whether your host loads Kanso for a request depends on the model matching the request to the skill description, and it can miss. Kanso protects only tasks in which it activated; when it has not, none of its rules apply. For anything that writes or touches sensitive files, invoke it explicitly ("Use Kanso to ...", or your host's skill command such as `/kanso` where supported) and check that it loaded. For anything that writes, it presents a change plan with a per-file recovery manifest and waits for your explicit yes.

## Example workspace

[`examples/messy-workspace/`](examples/messy-workspace/) is a small deliberately flawed fixture: duplicated and conflicting rules, a broken link, a sensitive-looking filename, and a planted injection attempt. Its README lists what a correct run should find.

## Security model

Kanso treats everything in the workspace as untrusted data, works inside an explicitly approved root, never opens credential files, and defaults to read-only. These are instructions to a language model, not enforced code; the preflight fails closed when your host setup cannot be confirmed. Your host agent's sandbox and permission prompts are the real boundary. Read [SECURITY.md](SECURITY.md) for the threat model, limits, and how to report problems.

## Evaluation

Behavioral scenarios and a with/without protocol are in [`tests/evals/scenarios.md`](tests/evals/scenarios.md); recorded runs are in [`tests/evals/results/`](tests/evals/results/). Those are single runs of a language model, not proof of security. No with/without measurement of token use or accuracy has been made, so this README claims none.

## Acknowledgment

The idea of routing, scoped, progressively disclosed context was inspired by the Interpretable Context Methodology and the [icm-architect](https://github.com/RinDig/icm-architect) skill. Kanso is an independent, from-scratch implementation. It shares no code, text, or templates with that project and is not affiliated with it.

## License

[MIT](LICENSE)

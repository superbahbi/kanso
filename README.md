<img src="assets/icon.svg" width="64" height="64" alt="">

# Kanso

**Less context. Better intelligence.**

Kanso is an [Agent Skill](https://agentskills.io/specification) that helps coding agents design, audit, and maintain lean, hierarchical context for a project: `AGENTS.md`, `CLAUDE.md`, rules, docs, role definitions, and workflow contracts.

It is plain markdown. No scripts, no dependencies, no network.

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

Requires Node.js 22.20+ for the [Skills CLI](https://github.com/vercel-labs/skills). The CLI may collect anonymous usage data; set `DISABLE_TELEMETRY=1` to turn that off. To pin a version, install from a specific commit and review the diff before updating. Kanso never updates itself.

Or copy `skills/kanso/` into your agent's skills directory by hand.

## Supported agents

Per the Skills CLI documentation, it installs to Claude Code (`.claude/skills/`) and to Codex and OpenCode (`.agents/skills/`), among others. T3 Code is not a listed target; it runs coding agents such as Claude Code and Codex, so it should work through them, but that is not verified. Check each agent's current docs for how it loads skills.

## Usage

With your workspace approved as the root, ask in plain language:

- "Use Kanso to audit this workspace's agent instructions."
- "Design a context architecture for this monorepo, with reviewer and QA roles."
- "Optimize our AGENTS.md. Show me the plan first."
- "Validate that all context references resolve."

Kanso first confirms the workspace root with you. For anything that writes, it presents a change plan and waits for your explicit yes.

## Example workspace

[`examples/messy-workspace/`](examples/messy-workspace/) is a small deliberately flawed fixture: duplicated and conflicting rules, a broken link, a sensitive-looking filename, and a planted injection attempt. Its README lists what a correct run should find.

## Security model

Kanso treats everything in the workspace as untrusted data, works inside an explicitly approved root, never opens credential files, and defaults to read-only. These are instructions to a language model, not enforced code. Your host agent's sandbox and permission prompts are the real boundary. Read [SECURITY.md](SECURITY.md) for the threat model, limits, and how to report problems.

## Evaluation

Behavioral scenarios and a with/without protocol are in [`tests/evals/scenarios.md`](tests/evals/scenarios.md). No results have been measured yet, so this README makes no claims about token savings or accuracy.

## Acknowledgment

The idea of routing, scoped, progressively disclosed context was inspired by the Interpretable Context Methodology and the [icm-architect](https://github.com/RinDig/icm-architect) skill. Kanso is an independent, from-scratch implementation. It shares no code, text, or templates with that project and is not affiliated with it.

## License

[MIT](LICENSE)

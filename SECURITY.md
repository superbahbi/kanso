# Security

Kanso is a markdown-only Agent Skill. It ships no scripts, binaries, or dependencies, and it makes no network calls. Its safety comes from what the instructions tell a language model to do and from the permissions of the agent that runs it. Nothing in this repository mechanically enforces Kanso's rules at run time.

## Threat model

Assets: files in the approved workspace, secrets near it, the user's home directory, and the integrity of the user's agent instructions.

| Threat | Intended mitigation | What actually enforces it |
|---|---|---|
| Prompt injection in workspace content, including in files the host loads as instructions | Workspace content is data; the instruction hierarchy puts it below the skill; instruction-like text is reported, not obeyed | The model following the text. Probabilistic. Checked only by the behavioral evals. |
| Running in an unsafe host (broad root, no sandbox, no write prompts) | Fail-closed preflight: unconfirmed means no workspace discovery, no writes, user-supplied content or design-only help. A disposable checkout is not accepted as containment. | The model following the text, and your host. Kanso cannot verify a sandbox. |
| Kanso not activating | None. The skill cannot act before it is loaded. Invoke it explicitly for sensitive work. | Host skill matching (probabilistic) |
| Reading outside the workspace (traversal, symlinks, home directory) | Explicit approved root, no `..`, absolute, `~` or out-of-root symlink access | **Host sandbox**, plus the model following the text |
| Reading secrets | Name-based deny-list (one layer) and allowlisted discovery, so sensitive files are never opened | **Host deny rules and sandbox**, plus the model following the text |
| Reproducing secrets | Redaction of credential-like content in reports. This hides a value from output only. A value the model has read is already in its context and with the AI provider. | The model following the text |
| Unapproved or unrecoverable changes | Read-only by default; written plan; per-file recovery manifest including untracked, ignored, and nested-repository files; revalidation before every write | **Host permission prompts**, plus the model following the text |
| Overwrites and collisions, including case-only name differences | Plan must list collisions; dry run before writes | The model following the text |
| Weakening existing security policy through generated files | Rule 7: security-relevant changes need separate confirmation | The model following the text |
| Code execution through Git configuration | Git only in trusted repositories, with `--no-pager` and `core.fsmonitor=false`, read-only subcommands only | Instructions only. Not a complete defense. |
| Exfiltration | The skill uses no network | **Host network policy** |
| Malicious update of the skill | The skill has no updater. Install from a verified commit and review diffs. | Your install process |

## Host requirements

Run Kanso only under an agent configuration that:

- Limits file reads and writes to the workspace directory, not your home directory. A disposable checkout, container, or throwaway copy is not enough on its own: without a filesystem sandbox or scoped permissions the agent can still read outside it.
- Prompts for or blocks file writes outside what you approve.
- Prompts for shell commands, with network access disabled or restricted where possible.
- Does not expose credentials in the workspace or environment.

Kanso does not change host permissions and cannot restrict them.

## Instruction hierarchy

Kanso ranks system, developer, and host-authorized instructions above the user's messages, the user's messages above the skill, and the skill above everything discovered in a workspace, and defers to the host's own precedence where it defines one. It cannot override a higher level. A higher instruction that waives confirmation waives only the pause: Kanso still writes the plan first and keeps its other safeguards. Approvals Kanso asks for are conversational. They are not host permissions and cannot stop a host that auto-approves tool calls. A file the host loaded as instructions is host-authorized; the same file inspected during an audit is data. This is a text convention a model may mishandle. See the evaluation results for observed behavior.

## What the repository checks (and does not)

CI (`.github/workflows/ci.yml`) verifies shape and consistency only:

- The skill directory holds only Markdown files, no symlinks, and no executable files exist in the repository.
- `SKILL.md` frontmatter parses with a full YAML parser and passes the official `skills-ref` validator. `SKILL.md` is at most 250 lines.
- Every Markdown link and every inline-code path in the skill resolves, and every reference file is listed in `SKILL.md`.
- The Skills CLI installs the skill and the installed copy is byte-identical to `skills/kanso/`, with no examples or tests.
- A keyword lint flags `curl`, `wget`, `sudo`, and pipe-to-shell text. This is a lint, not malware detection. It cannot judge whether instructions are safe, and an attacker can avoid it.

None of these checks establish run-time security. The lint tooling under `tests/lint/` is development-only, is not part of the installed skill, and needs PyYAML.

## Supply chain

- GitHub Actions are pinned to full commit hashes, checkout credentials are not persisted, and the workflow token is read-only.
- CI dev dependencies (PyYAML, click, strictyaml, `skills-ref` at a pinned commit, the Skills CLI at a pinned version) are installed in CI only and never shipped. Dependabot (`.github/dependabot.yml`) checks GitHub Actions weekly; CI Python and npm package pins need manual updates.
- Repository settings were checked through the GitHub API on 2026-12-05: secret scanning and push protection are enabled. Private vulnerability reporting was disabled and was enabled during this review. Branch protection is not enabled.
- Install from a specific commit when you can: see "Install" in the README.

## Data handling

Anything the agent reads is sent to the AI provider behind your agent and handled under that provider's policies. Kanso adds no telemetry, upload, or credential collection. The Skills CLI (`npx skills`) has its own anonymous telemetry and audit requests, documented upstream and separate from Kanso. `DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1` turn them off, according to its docs.

## Known limitations

- Activation is probabilistic. Kanso protects only tasks in which it loaded.
- Redaction does not prevent exposure: anything read has reached the model and its provider.
- No mechanical enforcement of any run-time boundary. The model can misread or ignore the text, or be misled by hostile content.
- The preflight relies on what the model can observe and on what you tell it. A user or a host can state a false assurance.
- Sensitive-file matching is by name and incomplete by nature. Credential detection in file contents depends on the model recognizing it.
- Token counts are estimates (bytes divided by 4).
- Recovery verification and plan revalidation are performed by the model with read-only commands, and a hash it reports could be wrong. Do not treat them as a substitute for your own backup of irreplaceable files.
- Symlink and traversal checks rely on the agent's tools reporting resolved paths correctly.
- Behavioral results exist for only the agents and models listed in `tests/evals/results/`. Other agents are untested. T3 Code is not a Skills CLI target and has not been tested.

## Reporting a vulnerability

Use GitHub private vulnerability reporting for this repository (Security tab, "Report a vulnerability"). Do not open a public issue for something exploitable. Include the instruction text involved, the agent and model, and steps to reproduce. This is a volunteer project with no guaranteed response times.

In scope: instructions that could cause unapproved writes, boundary escapes, secret exposure, or weakened host safeguards. Out of scope: vulnerabilities in host agents, models, or the Skills CLI (report those upstream).

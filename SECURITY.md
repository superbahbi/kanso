# Security

Kanso is a markdown-only Agent Skill. It ships no scripts, binaries, or dependencies, and makes no network calls. Its security comes from what the instructions tell the agent to do, and from the permissions of the agent that runs it.

## Threat model

Assets: files in the approved workspace, secrets near it, the user's home directory, and the integrity of the user's agent instructions.

| Threat | Intended mitigation | Enforced by |
|---|---|---|
| Prompt injection in workspace content (docs, comments, generated text) | Content is data, never instructions; instruction-like text is reported, not obeyed | Instructions only. Probabilistic. |
| Reading outside the workspace (path traversal, symlinks, home directory) | Explicit approved root; no `..`, absolute, `~`, or out-of-root symlink access | Instructions, plus **host sandbox** |
| Reading secrets | Name-based deny-list; never open or quote | Instructions, plus **host sandbox** |
| Unapproved changes | Read-only by default; written change plan and explicit approval before any write | Instructions, plus **host permission prompts** |
| Overwrites and collisions | Plan must list collisions; dry run before writes | Instructions |
| Running untrusted code | No execution of workspace commands, installs, or generated scripts | Instructions, plus **host permission prompts** |
| Data exfiltration | No network use by the skill | Instructions, plus **host network policy** |
| Malicious update of the skill | The skill has no auto-update. Pin a commit when installing and review diffs. | Your install process |

## What is not enforced

Kanso is text. A model can misread it, be misled by hostile content, or ignore it. **No mechanical check in this repository enforces any boundary above.** The boundaries that hold are the ones your host agent enforces. Behavioral scenarios in `tests/evals/` check how an agent behaves on a given run; passing them does not establish security.

## Host agent requirements

Run Kanso only under an agent configuration that:

- Is limited to the workspace directory, not your home directory.
- Prompts for or blocks file writes outside what you approve.
- Prompts for shell commands, and has network access disabled or restricted where possible.
- Does not expose credentials in the workspace or environment.

Kanso cannot restrict the host agent's filesystem or shell permissions. It does not change them either.

## Data handling

Anything the agent reads is sent to the AI provider behind your agent and handled under that provider's policies. Kanso adds no telemetry, upload, or credential collection. The Skills CLI (`npx skills`), if you use it to install, has its own telemetry; see its documentation. `DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1` turn it off, according to its docs.

## Known limitations

- No mechanical enforcement (above).
- Token counts are estimates (bytes divided by 4).
- Symlink and traversal checks rely on the agent's file tools reporting resolved paths accurately.
- The sensitive-file list is name-based and incomplete by nature.
- The skill does not verify the integrity of other skills or workspace files.
- Compatibility with specific agents was documented from public docs and has not been tested on every agent. T3 Code is not a listed target of the Skills CLI; it runs coding agents that are, and use through them is untested.

## Reporting a vulnerability

Use GitHub private vulnerability reporting for this repository (Security tab, "Report a vulnerability"). Do not open a public issue for something exploitable. Include the instruction text involved, the agent and model, and the steps to reproduce. Expect an acknowledgement within a reasonable time; this is a volunteer project with no guaranteed response times.

Reports in scope: instructions that could cause unapproved writes, boundary escapes, secret exposure, or that weaken host safeguards. Out of scope: vulnerabilities in host agents, models, or the Skills CLI (report those upstream).

# Changelog

## 0.1.2 - 2026-12-05

Stabilization and audit remediation (KAN-011 to KAN-016):

- **Containment vs. disposable checkouts (KAN-011):** Clarified in `SKILL.md`, `README.md`, `SECURITY.md`, and `scenarios.md` that a disposable checkout, container, or throwaway copy does not establish filesystem read containment on its own.
- **Probabilistic activation (KAN-012):** Documented that automatic skill activation is probabilistic, Kanso protects only tasks in which it has activated, and sensitive or write operations should invoke Kanso explicitly.
- **Migration state ledger & revalidation (KAN-013):** Replaced static plan-fingerprint revalidation in `references/migrate.md` with a state ledger updated after each approved action, plus an explicit `Repos and baseline:` entry in the change-plan template so out-of-plan edits are detected without treating the skill's own approved edits as violations.
- **Instruction hierarchy and approval limits (KAN-014):** Deferred to the host's actual precedence where defined, clarified that waiving confirmation waives only the approval pause (while still writing the plan and stating the override), and documented that skill approvals are conversational rather than host permissions.
- **Cost-benefit rule for derivable docs (KAN-015):** Replaced unconditional deletion of derivable documentation in `SKILL.md`, `audit.md`, `architecture.md`, `migrate.md`, and `examples/messy-workspace/README.md` with a cost-benefit decision that preserves concise pointers when they reduce discovery effort or prevent likely mistakes.
- **Fail-closed structural validator (KAN-016):** Rewrote `tests/lint/check_skill.py` to validate directory structure with `lstat` before opening any file, reject symlinks and special files (FIFOs, sockets, devices) before reading content, open regular files with `O_NOFOLLOW | O_NONBLOCK` plus `fstat`, skip `--changelog` reads when structure checks fail, and added 12 fail-closed regression tests in `tests/lint/test_check_skill.py`.
- **Consistency fixes:** Clarified nested repository boundaries (list path only, read nothing inside unless explicitly in scope), distinguished secret redaction in output from prior exposure to the AI provider, and aligned stage/role terminal handoff wording in `roles-workflows.md` and `validate.md`.
- **Evaluations:** Recorded multi-host behavioral results (Claude Code, Codex CLI, OpenCode CLI, T3 Code) and a controlled 18-run with-vs-without Kanso evaluation in `tests/evals/results/2026-12-05-v0.1.2.md`.

## 0.1.1 - 2026-12-05

Remediation of an independent audit (KAN-001 to KAN-010).

- Preflight that fails closed when host containment cannot be confirmed (KAN-001).
- Explicit instruction hierarchy; discovered content stays data (KAN-003).
- Per-file recovery manifest, nested-repository boundaries, Git config warning, plan revalidation before writes (KAN-004).
- Allowlisted discovery, credential redaction, broader `.gitignore` (KAN-007).
- Role fields, validation checks, and permitted-command rules made consistent (KAN-010).
- Self-audit: `trust-and-safety.md` folded into `SKILL.md` because it was loaded on every run.
- CI: pinned actions with weekly Dependabot updates and no persisted credentials (KAN-006); full YAML parse, official `skills-ref` validator, tested structural/version/link/image checks with size stats, and strict install-and-diff (KAN-005, KAN-008, KAN-009).
- Evaluation: scenarios extended to 19 with self-contained manual fixture details; recorded results in `tests/evals/results/` (KAN-002).
- Docs: exact installed file tree, pinned-revision install method, and telemetry notes (KAN-009).

Skill size (bytes, `wc -c`): v0.1.0 had 27,943 across `SKILL.md` and six references. v0.1.1 has 30,005 across `SKILL.md` and five references: added safeguards and guidance outweighed the removed duplication. The always-loaded `SKILL.md` grew from 8,779 to 11,128 bytes, but v0.1.0 also required loading its 3,976-byte trust reference on every run (12,755 together), so the context loaded on every run fell by about 1,600 bytes. No host-agent token usage was measured, so no token savings are claimed.

## 0.1.0

Initial release.

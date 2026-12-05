# Changelog

## 0.1.1 (unreleased)

Remediation of an independent audit (KAN-001 to KAN-010).

- Preflight that fails closed when host containment cannot be confirmed (KAN-001).
- Explicit instruction hierarchy; discovered content stays data (KAN-003).
- Per-file recovery manifest, nested-repository boundaries, Git config warning, plan revalidation before writes (KAN-004).
- Allowlisted discovery, credential redaction, broader `.gitignore` (KAN-007).
- Role fields, validation checks, and permitted-command rules made consistent (KAN-010).
- Self-audit: `trust-and-safety.md` folded into `SKILL.md` because it was loaded on every run.
- CI: pinned actions and no persisted credentials (KAN-006); official `skills-ref` validator, link and inline-path checks, install-and-diff (KAN-005, KAN-008, KAN-009).
- Evaluation: scenarios were extended to 19 and run during development, then the `tests/` directory and its scripts were removed at the maintainer's request (they remain in the pull request history).
- Docs: pinned-revision install method and telemetry notes (KAN-009).

Skill size (bytes, `wc -c`): v0.1.0 had 27,943 across `SKILL.md` and six references. v0.1.1 has 28,121 across `SKILL.md` and five references: added safeguards outweighed the removed duplication. The always-loaded `SKILL.md` grew from 8,779 to 10,664 bytes, but v0.1.0 also required loading its 3,976-byte trust reference on every run (12,755 together), so the context loaded on every run fell by about 2,100 bytes. No host-agent token usage was measured, so no token savings are claimed.

## 0.1.0

Initial release.

# Changelog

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

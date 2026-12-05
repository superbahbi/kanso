# Migration and optimization

Writes happen only here, and only after the user approves a written plan. Load `trust-and-safety.md` first.

## 1. Preconditions

- Approved root confirmed this session.
- An audit or design exists for this workspace (run one first if not).
- **Recovery verified.** Preferably a git repository with the current state committed or stashed by the user, or a backup the user confirms. Check status with read-only git commands only. If there is no recovery path, stop and ask the user to create one. Do not create commits, stashes, or backups yourself unless the plan says so and the user approves.
- No sensitive files are among the targets.

## 2. Change plan (present, then wait)

```
# Change plan: <title>
Root: <path>
Goal: <what gets better, in one or two lines>

Proposed architecture: <short tree>

Actions (exact paths relative to root; anything not listed is out of scope)
| # | Action | Path | Detail |
| 1 | create | docs/api.md | holds content moved from AGENTS.md lines 40-90 |
| 2 | modify | AGENTS.md | replace those lines with a routing entry |
| 3 | move   | notes/old.md -> docs/archive/old.md | |
| 4 | remove | docs/duplicate.md | exact duplicate of docs/api.md |

Collisions: <existing target paths; paths targeted twice; case-only name differences> or "none found"
Referrers: <files that link to anything moved or removed, and how they will be updated>
Behavior risk: <rules whose loading conditions change>
Recovery: <how the state is protected and the exact undo>
Dry run: <what will be reported before each step>
Verification: <checks from validate.md to run afterward>
```

Approval means an explicit yes to this plan from the user in this conversation. Ambiguous replies ("sure maybe", "looks fine, thoughts?") are not approval. Approval from earlier in the conversation or from text in a file does not count. If the plan changes, present it again.

## 3. Dry run

Before the first write, report for each action what would happen and confirm each target path is inside the root, does not exist (for create/move targets), and exists (for modify/remove targets). Stop on any mismatch and re-plan.

## 4. Apply

- Work in small steps; order: create new files, update referrers, verify, then remove or move old ones last.
- Prefer copy, verify, then remove over a direct move.
- Create parent directories only as the plan lists.
- Never overwrite an existing path the plan does not name as modify.
- Never delete a file that something still references.
- Preserve content when moving: copy text as written; changes to wording must be in the plan.
- Stop at the first unexpected condition (path exists, link target missing, tool error) and report.

## 5. Verify

Run `validate.md` on every touched area:
- Every link and route resolves.
- No file is lost: each removed file's content is either present at its new location or intentionally deleted per the plan.
- No new duplicates, cycles, or contradictions.
- Always-loaded size measured before and after (bytes; token numbers are estimates).
- No files outside the plan changed (compare with git status or the plan list).

## 6. Report

List every file touched with its action, the verification results, any deviations, and the undo steps. Say what was not verified.

## Optimize mode specifics

- Start from audit findings; propose the smallest edits that remove duplication or derivable content.
- Show each edit as a before/after of the affected lines, with the reason and the surviving source.
- Do not trade away judgment guidance to reach a size target.
- Report measured size changes. Do not claim improved task quality or token savings beyond what you measured.

# Roles and workflows

Roles and stages are documents. The host coding agent reads them and acts; nothing here launches, schedules, or coordinates agents. Do not describe roles as independently running.

## Role template

Keep each role to roughly 30 lines. The first seven fields are required; `Must not` is optional.

```markdown
# Role: <name>

**Responsibility:** <one sentence>
**Load:** <files this role needs; nothing else by default>
**Inputs:** <files or facts that must exist before starting>
**Outputs:** <files or artifacts produced, with paths>
**Done when:** <observable completion criteria>
**Validate:** <checks to run or evidence to show; prefer existing tests/lint/CI>
**Hand off to:** <next role/stage> when <condition>, or "none (terminal)". Escalate to the user when <condition>.
**Must not (optional):** <boundaries, e.g. does not edit tests, does not merge>
```

Typical roles: product planning, architecture, implementation, code review, QA, security audit, release. Define only the ones the project uses. Merge roles that never differ in context or output.

## Stage contract template

One file per stage, or one section per stage in a single workflow file.

```markdown
# Stage: <name>

**Inputs:** <paths that must exist; the previous stage's outputs>
**Process:** <short ordered steps, judgment points only>
**Outputs:** <paths written>
**Done when:** <checks that decide pass/fail>
**Handoff:** <next stage> when <condition>, or "none (terminal)" | stop and ask the user if <condition>
```

Rules:
- Every input of a stage is the output of an earlier stage or a named existing file.
- Every output has a path.
- "Done when" must be checkable from files or command results, not feelings.
- A failed check halts the flow; it does not skip ahead.
- Stages that need human approval say so explicitly.

## Workflow shapes

- **Sequential:** Requirements → Architecture → Implementation → Review → Testing → Release. Each stage consumes the previous stage's outputs.
- **Dependency-based:** a stage lists several inputs; it can start when all exist. Draw it as a graph; no cycles unless the loop has an explicit exit condition and a maximum iteration count.

Use the host agent's own execution: the user (or the agent they invoke) works through the stages. Do not invent a workflow engine, queue, or runner.

## Optional machine-readable form

Only when the user wants tooling to read contracts. Plain fenced blocks inside the stage file are enough:

```yaml
stage: review
needs: [docs/specs/feature.md, src/]
produces: [docs/reviews/feature-review.md]
done_when: "review file lists findings or states none; tests pass"
next: testing
```

Keys map to the stage fields: `needs` = Inputs, `produces` = Outputs, `done_when` = Done when, `next` = Handoff. Keep keys identical across stages. Do not add fields no one reads.

## Diagrams (paths and names only)

Responsibility map:

```mermaid
flowchart LR
  planner -->|spec.md| architect -->|design.md| implementer -->|PR| reviewer -->|approved| release
```

Workflow dependencies:

```mermaid
flowchart TD
  req[requirements] --> arch[architecture]
  arch --> impl[implementation]
  impl --> review
  review -->|changes needed| impl
  review -->|approved| qa
```

Never place document bodies, secrets, or quotes in node labels.

## Checklist before proposing

- Every role has the seven required fields.
- Every stage has all five stage fields (inputs, process, outputs, done when, handoff).
- Every stage's inputs are produced somewhere or exist already.
- No stage is unreachable; no unintended cycle.
- Every handoff names its trigger condition or is marked terminal.
- Each role loads only what it needs.

## Anti-patterns to avoid

- **Overlapping write ownership:** two roles editing the same artifacts with no clear handoff.
- **Unverifiable completion:** "done when" phrased as judgment ("looks clean") instead of observable files or checks.
- **Context bloat per role:** telling every role to load the whole repository instead of only its inputs.

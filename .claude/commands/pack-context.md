---
name: pack-context
description: Generate an optimized context pack for a specific session type. Pack is written to prepared-context/session/ and is structured for use as a Claude API prompt-cached prefix. Pass the session type as argument.
argument-hint: <session-type>
---

Generate a context pack for session type: $ARGUMENTS

Valid session types and their source maps:

| Session type | What to include |
|---|---|
| `brewmind-planning` | identity, voice, memory-policy, workflows, source-priority, open loops, open proposals |
| `memory-pipeline` | memory-policy, source-priority, evidence inventory, synthesis inventory, open proposals |
| `site-build` | identity, voice, open loops (Site domain only), relevant synthesis docs |
| `full-audit` | all governed-state surfaces, all pipeline inventories, event log summary |
| `stub-populate` | identity, both stub surface READMEs, relevant in-repo docs for that surface |

If `$ARGUMENTS` is not in this list, default to `brewmind-planning` and tell Xavier.

## Step 1 — Read source files

Based on the session type, read each file in the source map. For JSON files, extract the human-relevant fields (skip schema boilerplate). For Markdown docs, read fully.

Keep a running list of: filename, type (governed-state | synthesis | evidence | open-loop), and a 1-line summary of what it contributes.

## Step 2 — Check synthesis availability

Read `prepared-context/synthesis/` for any documents whose target surface overlaps with this session type.

If synthesis documents exist: include their "Observed pattern" and "Readiness" sections.
If synthesis documents are missing for a relevant surface: note the gap.

## Step 3 — Build the context pack

Write `prepared-context/session/context-$ARGUMENTS-YYYYMMDD.md`:

```markdown
# Context Pack: $ARGUMENTS — YYYY-MM-DD

**Session type:** $ARGUMENTS
**Generated:** YYYY-MM-DD HH:MM UTC
**Source files:** N files read
**Caching note:** This file is structured for use as a prompt-cached prefix.
  Place everything before "## Live Session Context" as a user turn in the Claude API
  with cache_control: {"type": "ephemeral"}. The live section changes each session
  and should NOT be cached.

---

## Governed Identity (stable — cacheable)

[From identity/instance.json: instance_id, owner, purpose, capabilities, operational_bridges]

## Active Policies (stable — cacheable)

### Memory Policy
[Key rules from memory-policy/policy.json: capture_when, do_not_capture, tag taxonomy]

### Source Priority
[Hierarchy from source-priority/policy.json in plain English]

### Voice / Session Behavior
[Rules from voice/session-behavior.json]

## Synthesis Snapshot (semi-stable — cacheable)

[For each relevant synthesis doc: title, confidence, key pattern, readiness]

## Open Proposals (semi-stable — refresh weekly)

[List from proposals/queue/: id, target_surface, summary, created_at]

---

## Live Session Context (session-specific — do NOT cache)

### Open Loops Today
[Relevant sections from brewmind-open-loops.md for this session type]

### Pipeline State
- Evidence items: N (N raw)
- Synthesis ready to propose: N
- Stub surfaces: [list]

### Notes for this session
[Space for Xavier to add session-specific intent before using this file]
```

## Step 4 — Emit usage instructions

Tell Xavier:

> "Context pack written to `prepared-context/session/context-$ARGUMENTS-YYYYMMDD.md`.
>
> To use with the Claude API (prompt caching):
> 1. Read everything before `## Live Session Context` into a variable
> 2. Pass it as a user-turn content block with `cache_control: {"type": "ephemeral"}`
> 3. Append the live section fresh each call — only the cacheable prefix is reused
>    (cache writes cost +25% tokens; cache reads cost -90% — profitable at 2+ calls)
>
> For in-session use: reference this file at the start of any session."

## Step 5 — Expiry note

Add to the file header:

> "Regenerate with `/pack-context $ARGUMENTS` after any governed-state approval or major synthesis update. Packs older than 7 days should be refreshed."

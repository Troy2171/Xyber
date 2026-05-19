---
name: govern-stub-surface
description: Populate a stub governed-state surface by synthesizing in-repo docs into a draft policy and queuing a proposal. Pass the surface name as argument (tools or runtime-bridges).
argument-hint: <surface-name>
---

Populate the stub surface: $ARGUMENTS

## Pre-flight

Read `users/cici/governed-state/surface-map.json`. Confirm `$ARGUMENTS` has `status: "stub"`.
If the surface is already `"active"`, stop and tell Xavier: "Surface `$ARGUMENTS` is already active. Use `/draft-proposal $ARGUMENTS` to update it."

## Step 1 — Gather source material

Read the stub surface README:
- `users/cici/governed-state/$ARGUMENTS/README.md`

Then read the related doctrine docs based on the target surface:

| Surface | Additional sources |
|---|---|
| `tools` | `CLAUDE.md` (AI client list), `bridges/supabase/README.md`, `config/authority-map.json` |
| `runtime-bridges` | `bridges/supabase/README.md`, `docs/governed-state-doctrine.md`, `users/cici/governed-state/identity/instance.json` (operational_bridges field) |

Read all sources listed for the target surface. Annotate each claim you find with `[B]` (structured doc with traceable source) or `[C]` (inferred from context).

## Step 2 — Draft synthesis document

Create `prepared-context/synthesis/YYYYMMDD-$ARGUMENTS-initial-policy.md`:

```markdown
# Synthesis: $ARGUMENTS — Initial Policy Draft

**Date:** YYYY-MM-DD
**Target surface:** $ARGUMENTS
**Confidence:** [0.0–1.0]
**Evidence refs:** [list the files read in Step 1]
**Tier:** B (sourced from in-repo docs) / C (inferred)

## What the sources show

[For each claim in the policy, cite the source file and section. Use [B] or [C] annotation.]

## Proposed policy content

[Draft the actual policy artifact — what would live in
`users/cici/governed-state/$ARGUMENTS/policy.json`]

## Gaps

[List any decisions that need Xavier's input before this is ready to propose.
For each gap: what is the question, and what options exist?]

## Readiness

- [ ] Ready to propose (Xavier should review gaps first)
- [ ] Needs more input (list what)
```

Do NOT write directly to `users/cici/governed-state/`. The synthesis document is staging only.

## Step 3 — Present synthesis for review

Show Xavier:
1. The synthesis document content
2. The gaps list
3. Your confidence estimate and why

Ask: "Are you ready for me to draft a formal proposal from this synthesis, or would you like to fill in the gaps first?"

## Step 4 — On Xavier's approval: draft proposal

If Xavier approves, invoke `/draft-proposal $ARGUMENTS` using the synthesis document as the primary evidence ref.

Set `evidence_refs` to `["prepared-context/synthesis/YYYYMMDD-$ARGUMENTS-initial-policy.md"]`.
Set `confidence` to the value from the synthesis document.

After writing the proposal, run:
```bash
python3 scripts/validate-governed-state.py
```

Echo: "Synthesis at `prepared-context/synthesis/YYYYMMDD-$ARGUMENTS-initial-policy.md`. Proposal `<id>` in queue. Run `/review-governed-change <id>` when ready."

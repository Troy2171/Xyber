---
name: govern-cursor-rules
description: Audit .cursor/rules/ against current governed-state surfaces and companion contract. Fill in stub details, identify drift, and propose canonicalizing the rules as a governed workflow artifact.
---

Audit and update Cursor governance rules.

## Step 1 — Read current Cursor rules

Read both rule files:
- `.cursor/rules/governance.mdc`
- `.cursor/rules/operators.mdc`

For each rule, note:
- Is this claim backed by a governed-state artifact?
- Is it consistent with the current `users/cici/governed-state/surface-map.json`?
- Are any surface paths, field names, or policy rules that differ from the current governed-state files?

## Step 2 — Read authoritative sources

Read these files as the ground truth:
- `users/cici/governed-state/surface-map.json` (canonical surface list)
- `config/authority-map.json` (canonical write authority)
- `users/cici/governed-state/source-priority/policy.json` (canonical source hierarchy)
- `docs/companion-agent/brewmind-companion-contract.md` (behavioral rules)

## Step 3 — Identify gaps and drift

Produce a table:

| Rule location | Claim | Source | Status |
|---|---|---|---|
| `.cursor/rules/governance.mdc` | [claim text] | [governed file] | current / STALE / MISSING |

Flag any rule that:
- References a surface that does not exist in `surface-map.json`
- Uses a field name that does not match the current schemas
- Is a placeholder / stub (contains angle-bracket placeholders or generic text)
- Is absent from Cursor rules but present in governed state as an important constraint

## Step 4 — Draft updated rule content

For each gap or stub, draft replacement text sourced from a specific governed-state file and section. Format as valid `.mdc` frontmatter + body — same format as the existing rules.

Present the draft to Xavier. Do NOT write to `.cursor/rules/` yet — Cursor rules are in the `canonical` write class and require owner approval.

## Step 5 — Draft a proposal

Ask: "Would you like me to queue a proposal to canonicalize these updated Cursor rules as a `workflows` surface artifact? This would make the rules a governed workflow rather than a manually maintained stub."

If yes:
1. Create `prepared-context/synthesis/YYYYMMDD-cursor-rules-audit.md` summarizing the drift found and the proposed updates.
2. Run `/draft-proposal workflows` with the synthesis document as the evidence ref.
3. Note in the proposal `rationale` that Cursor rules govern Cursor agent behavior the same way Claude Code skills govern Claude Code — keeping them in sync with governed-state surfaces is a hygiene requirement.

## Step 6 — Apply on approval

If Xavier approves the proposal AND explicitly says to apply the Cursor rule updates:
1. Rewrite `.cursor/rules/governance.mdc` with the reviewed content
2. Rewrite `.cursor/rules/operators.mdc` with the reviewed content
3. Run `python3 scripts/validate-governed-state.py`
4. Commit: `git add .cursor/rules/ && git commit -m "governed: update cursor rules from prop-<id> — sync with surface-map and authority-map"`

Do not apply changes without the explicit approval echo: "Applying `.cursor/rules/` updates from proposal `<id>`."

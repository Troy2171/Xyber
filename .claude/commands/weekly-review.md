---
name: weekly-review
description: Run the weekly Cici cadence check. Reviews pipeline health, surfaces stale items, updates open loops, and produces this week's action plan. No governed-state changes — outputs a working summary only.
---

Run the Cici weekly review.

## Step 1 — Pipeline snapshot

Run:
```bash
python3 scripts/generate-dossier.py --instance cici
```

If the script fails, manually read and summarize:
- `users/cici/governed-state/surface-map.json`
- `proposals/queue/` (count and list all items)
- `evidence/` (count files, exclude README.md)
- `prepared-context/synthesis/` (count files)
- `prepared-context/pending-review/` (count files, note oldest by filename date)

## Step 2 — Stale item check

Flag any item that meets these thresholds:

| Location | Stale threshold | Flag as |
|---|---|---|
| `proposals/queue/` | > 7 days since `created_at` | Overdue for review |
| `prepared-context/synthesis/` | > 14 days, not yet proposed | Ready to propose or archive |
| `prepared-context/pending-review/` | > 14 days | Needs decision: propose or archive |
| `evidence/` items | > 30 days, `promotion_status: "raw"` | Review for synthesis or archive |

For each stale item: note its filename, age, and recommended action (propose / synthesize / archive / extend).

## Step 3 — Open loops health check

Read `docs/companion-agent/brewmind-open-loops.md`.

For each domain section:
- Count items with no `[YYYY-MM-DD]` marker
- Count items whose marker is > 14 days old
- Flag any item that appears to be a Blocker and is unresolved

Update the `**Last updated:**` line in the file to today's date.

Do NOT add or remove loop entries — only surface what you see and flag inconsistencies for Xavier.

## Step 4 — Compose weekly action plan

Write to `prepared-context/session/weekly-YYYY-MM-DD.md`:

```markdown
# Weekly Review — YYYY-MM-DD

## Pipeline Snapshot
- Stub surfaces: [list]
- Open proposals: N (oldest: prop-id, N days)
- Evidence items: N (N raw / N in-synthesis)
- Synthesis ready to propose: N
- Pending review items: N

## Stale Items
| Item | Age | Action |
|---|---|---|
| [filename] | N days | [propose / archive / synthesize] |

## Open Loop Health
- Partners: N items (N stale)
- Site: N items (N stale)
- Content: N items (N stale)
- Budget: N items (N stale)
- Blockers: N items (N stale)

## This Week's Recommended Actions
1. [Highest priority — usually: oldest stale item]
2. [Second priority]
3. [Third priority]

## One AI Pattern to Try This Week
[One specific AI development pattern relevant to where Xavier is in the learning cycle.
Pick from: prompt caching, sub-agent spawning, Cursor rules refinement, synthesis scripting,
context packing, evidence pipeline automation. Explain in 2 sentences why it fits this week.]
```

## Step 5 — Deliver summary to Xavier

Present:
1. The three recommended actions
2. The one AI pattern suggestion
3. The session file location: `prepared-context/session/weekly-YYYY-MM-DD.md`

Then ask: "Would you like me to start on any of these now, or are you using this as a planning reference?"

Do not begin any action without Xavier's direction.

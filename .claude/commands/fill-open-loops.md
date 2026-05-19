---
name: fill-open-loops
description: Walk through brewmind-open-loops.md with Xavier. Add new loop entries from session context, triage stale ones, and optionally promote mature loops into proposals. Pass a domain name as argument to focus on one domain.
argument-hint: [domain: Partners|Site|Content|Budget|Blockers]
---

Fill open loops. Focus domain: $ARGUMENTS (all domains if no argument given)

## Step 1 — Read current state

Read `docs/companion-agent/brewmind-open-loops.md`.

If `$ARGUMENTS` is provided, focus on that domain section only.

List what you find:
- Domains with active items: [list with item count]
- Domains currently showing `_(no open items)_`: [list]
- Any items missing a `[YYYY-MM-DD]` marker or evidence tier annotation

## Step 2 — Scan session context for candidate loops

Scan the current session conversation for:
- Business facts mentioned without a governed-state artifact
- Decisions referenced but not yet in `proposals/queue/`
- Partners, pricing, dates, or site items mentioned without `[A]` or `[B]` tier annotation
- Any phrase like "we decided", "it's confirmed", "the plan is" — these are loop candidates

Also read:
- `prepared-context/pending-review/` for items that might map to a domain
- `proposals/queue/` to avoid duplicating loops that already have proposals

For each candidate loop: note the domain, the thread description, the evidence tier, and a suggested next step.

## Step 3 — Present candidates to Xavier

Show a table:

| Domain | Thread | Evidence tier | Suggested next step |
|---|---|---|---|
| [domain] | [short description] | [A/B/C] | [add loop / already in proposals / needs verification] |

Ask: "Which of these should I add as loop entries? You can say 'add all', name specific ones, or 'skip'."

## Step 4 — On Xavier's direction: update the file

For each approved loop entry, append to the correct domain section in `docs/companion-agent/brewmind-open-loops.md`:

```
- [YYYY-MM-DD] [Thread description] — [what's open, next step].
  Evidence tier: [A/B/C]. Source: [file or session reference if any].
```

Respect the format exactly. Do not change existing entries unless Xavier explicitly says to.

Update the `**Last updated:**` line at the top of the file to today.
Update the `**Session:**` line to today's date if it exists.

## Step 5 — Triage stale items

For any existing item in the focused domain(s) with a `[YYYY-MM-DD]` marker older than 14 days:

Present options:
- **Promote:** "This loop has enough context to become a proposal — run `/draft-proposal <surface>`?"
- **Extend:** "Still open but not yet ready — note why and update the date"
- **Resolve:** "This thread is closed — remove the entry or mark resolved"
- **Defer:** "Put in a lower-priority holding note"

Do not modify any entry without Xavier's explicit go-ahead.

## Step 6 — Commit prompt

After all updates, show the diff summary:
- N new entries added
- N entries updated (staleness dates refreshed)
- N entries removed or resolved

Ask: "Shall I commit this as a DOCSYNC? (`git add docs/companion-agent/brewmind-open-loops.md && git commit -m 'docsync: update open loops YYYY-MM-DD'`)"

Wait for Xavier's yes before committing.

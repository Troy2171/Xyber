---
name: synthesize-evidence
description: Synthesize evidence/ and prepared-context/pending-review/ items into prepared-context/synthesis/ documents. Optionally uses the Claude API (scripts/synthesize-evidence.py) for large batches. Pass a tag filter or surface name as argument.
argument-hint: [tag-filter | surface-name]
---

Synthesize available evidence into promotion-ready documents. Filter: $ARGUMENTS

## Step 1 — Inventory available inputs

List all files in:
- `evidence/` (exclude README.md)
- `prepared-context/pending-review/` (exclude README.md)

If both directories are empty, tell Xavier:
> "No evidence or pending-review items found. Run `/stage-evidence` first to extract from a Supabase export, or add files manually to `evidence/`."
Stop here.

If `$ARGUMENTS` is provided, filter to items whose filename or content tags match `$ARGUMENTS`.

Report:
- N evidence items (by tag if tagged)
- N pending-review items
- Estimated synthesis clusters (grouped by tag or surface hint)

## Step 2 — Check for synthesis script

Look for `scripts/synthesize-evidence.py`. If it exists and is not a stub, proceed to Step 3.

If the script does NOT exist or is a stub, tell Xavier:
> "The synthesis script is not yet fully implemented. I'll synthesize manually using in-session reasoning. For large evidence sets (10+ items), the script would be faster — it uses the Claude API with prompt caching."
Proceed to Step 3 using in-session synthesis.

## Step 3 — Synthesize each cluster

Group items by tag or target surface. For each cluster:

**Manual synthesis (< 10 items):** Read each item, identify the core pattern, draft a synthesis document.

**API-assisted synthesis (10+ items, script present):**
```bash
python3 scripts/synthesize-evidence.py \
  --input evidence/ \
  --pending prepared-context/pending-review/ \
  --output prepared-context/synthesis/
```

For each cluster, create `prepared-context/synthesis/YYYYMMDD-<surface-slug>-<topic-slug>.md`:

```markdown
# Synthesis: <surface> — <topic>

**Date:** YYYY-MM-DD
**Target surface:** <surface>
**Confidence:** 0.0–1.0
**Evidence refs:** [filenames of source items]
**Synthesis method:** manual | claude-api

## Observed pattern

[What the evidence shows, in plain language. No invented facts.]

## Why this should become governed state

[The argument for canonicalization.]

## Tier annotations

[For each key claim: [A], [B], or [C] and the source.]

## Readiness

- [ ] Ready to propose (confidence >= 0.7)
- [ ] Needs more data (revisit: YYYY-MM-DD)
- [ ] Needs Xavier input (question: ...)

## Notes

[Caveats, tensions, open questions. Use Tension: pattern from source-priority policy.]
```

## Step 4 — Update evidence promotion_status

For each evidence file whose content was used in a synthesis, ask:
"Evidence file `<filename>` — update `promotion_status` to `in-synthesis`? (yes/skip)"

On Xavier's yes: update the `promotion_status` field in those evidence JSON files.

## Step 5 — Present synthesis summary

Report:
- N synthesis documents created (list filenames and target surfaces)
- N evidence items still unprocessed (with reason: no clear surface, low confidence, etc.)
- Which synthesis documents are ready to propose (confidence >= 0.7)

Ask: "Would you like me to queue proposals for the ready synthesis documents?"

---

## Implementation notes: scripts/synthesize-evidence.py

When building the API script, use this pattern for prompt caching:

```python
import anthropic

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

# Cache the static evidence corpus — profitable at 2+ synthesis calls over the same evidence
response = client.messages.create(
    model="claude-opus-4-5",
    max_tokens=2048,
    system=[
        {
            "type": "text",
            "text": SYNTHESIS_SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"}
        }
    ],
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": evidence_corpus_text,       # the large static corpus
                    "cache_control": {"type": "ephemeral"}
                },
                {
                    "type": "text",
                    "text": f"Synthesize for target surface: {surface}"  # varies per call
                }
            ]
        }
    ]
)
```

Key details:
- `ANTHROPIC_API_KEY` must be in environment or `.env` (gitignored) — never committed
- Cache writes cost 25% more; cache reads cost 90% less — worthwhile for 10+ doc batches
- Use `--dry-run` flag to preview what would be synthesized without calling the API

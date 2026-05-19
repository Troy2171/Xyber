#!/usr/bin/env python3
"""
synthesize-evidence.py

Synthesizes evidence/ and prepared-context/pending-review/ items into
promotion-ready synthesis documents in prepared-context/synthesis/.

Uses the Claude API with prompt caching for efficient multi-document aggregation.
Profitable for batches of 10+ evidence items (cache reads cost 90% less than writes).

STAGE 2 of the Cici promotion pipeline:
  evidence/ → prepared-context/synthesis/ → proposals/ → governed-state/

See docs/promotion-doctrine.md for the full pipeline.

---

USAGE

  python3 scripts/synthesize-evidence.py [options]

  Options:
    --input DIR       Evidence input directory (default: evidence/)
    --pending DIR     Pending-review input directory (default: prepared-context/pending-review/)
    --output DIR      Synthesis output directory (default: prepared-context/synthesis/)
    --tag TAG         Filter by tag (repeatable: --tag brewmind --tag strategy)
    --surface NAME    Filter to items targeting a specific governed-state surface
    --dry-run         Print what would be synthesized; don't write files or call API

  Example:
    python3 scripts/synthesize-evidence.py --tag brewmind --dry-run
    python3 scripts/synthesize-evidence.py --surface tools --output prepared-context/synthesis/

---

IMPLEMENTATION STATUS

  NOT YET IMPLEMENTED — this is a documented stub.

  The script exits with a clear message rather than silently doing nothing.
  Use /synthesize-evidence in manual (in-session) mode until this script is built.

  When implementing, follow the Claude API prompt caching pattern documented in
  .claude/commands/synthesize-evidence.md (Implementation notes section).

  Required: ANTHROPIC_API_KEY in environment or .env file (gitignored, never committed).

---

PROMPT CACHING PATTERN

  import anthropic

  client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env

  response = client.messages.create(
      model="claude-opus-4-5",
      max_tokens=2048,
      system=[
          {
              "type": "text",
              "text": SYNTHESIS_SYSTEM_PROMPT,
              "cache_control": {"type": "ephemeral"}   # cache system prompt
          }
      ],
      messages=[
          {
              "role": "user",
              "content": [
                  {
                      "type": "text",
                      "text": evidence_corpus_text,            # large static corpus
                      "cache_control": {"type": "ephemeral"}   # cache corpus
                  },
                  {
                      "type": "text",
                      "text": f"Synthesize for target surface: {surface}"  # varies per call
                  }
              ]
          }
      ]
  )

  Cache writes cost 25% more tokens. Cache reads cost 90% less.
  Break-even at ~2 calls over the same corpus; profitable beyond that.
"""

import argparse
import sys


def main():
    parser = argparse.ArgumentParser(
        description="Synthesize evidence into promotion-ready documents using the Claude API."
    )
    parser.add_argument("--input", default="evidence/", help="Evidence input directory")
    parser.add_argument(
        "--pending",
        default="prepared-context/pending-review/",
        help="Pending-review input directory",
    )
    parser.add_argument(
        "--output",
        default="prepared-context/synthesis/",
        help="Synthesis output directory",
    )
    parser.add_argument(
        "--tag", action="append", metavar="TAG", help="Filter by tag (repeatable)"
    )
    parser.add_argument(
        "--surface", metavar="NAME", help="Filter to items targeting a specific surface"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be synthesized; don't write files or call API",
    )
    args = parser.parse_args()

    print(
        "synthesize-evidence.py: NOT YET IMPLEMENTED\n\n"
        "Use /synthesize-evidence in a Claude Code session for manual synthesis.\n"
        "See the Implementation notes in .claude/commands/synthesize-evidence.md\n"
        "for the Claude API prompt caching pattern to use when building this script.\n\n"
        f"Would have processed: --input {args.input} --pending {args.pending} "
        f"--output {args.output}"
        + (f" --tag {' --tag '.join(args.tag)}" if args.tag else "")
        + (f" --surface {args.surface}" if args.surface else "")
        + (" --dry-run" if args.dry_run else ""),
        file=sys.stderr,
    )
    sys.exit(1)


if __name__ == "__main__":
    main()

# A rules-kit command that prints chosen transcript lines for the rule reviewer

Source: the retro of ClaudeDevKit, 2026-12-13, `task:` line: «команда rules-kit, що друкує задані рядки журналу, і згадка в agents/rule-reviewer.md (item rules-kit/reviewer-parses-transcripts-by-hand)». Pass `--item rules-kit/reviewer-parses-transcripts-by-hand` to `rules-kit change`.

Problem: the `rules-kit:rule-reviewer` agent parses session transcripts by hand to read the lines it checks.

Success criterion: a `rules-kit` command prints the asked lines of a transcript (by line numbers or range) in a readable form; `plugins/rules-kit/agents/rule-reviewer.md` tells the reviewer to use it; tests cover the command.

## Spend

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

# Who starts and closes the weekly retro session

Status: discussion started 2026-11-29 by L: ClaudeDevKit, on the owner's request relayed from «Retro: тиждень».

## Now

The weekly retro starts from the SessionStart hook (`retro-start.py`, `retro.py` `weekly_start`, `only_when_due`, once
in 7 days) with any new session. Nobody closes the old weekly retro session: no rule found, so the owner closes it by
hand.

## Options to discuss

- Owner's idea: the Lead starts the weekly retro, so it knows the session and closes it itself.
- «Retro: тиждень»'s view (not approved by the owner): keep the hook start and make a new run close the previous
  weekly retro session; the Lead way ties the retro to a live, free Lead and spends its tokens.

The owner wants both talked over. The outcome goes into «Owner's approval» below.

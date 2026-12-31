"""The title prefixes of the sessions dev-kit makes or tells apart (docs/features/hand-work-to-the-project-lead.md, "Roles"): one place for the hook
`lead-reply-form.py`, `docs_weekly.py` and `sessions.py`. A script that makes a title uses the new prefix; a script that
matches a title uses the `*_PREFIXES` tuple, which holds the new prefix and the old one, so a session that runs under an
old title keeps working until it ends. Drop the old prefixes once no such session is left. The retro slot's plugin keeps
a copy of these constants in its own `scripts/session_titles.py` (no plugin imports another's code); change both together."""

import re

LEAD = "L:"  # the project lead, `L: <project>`
MANAGER = "M:"  # a task session, `M: <task>`
DISCUSS = "Discuss:"  # a discussion session, `Discuss: <topic>`
DESIGN = "Design:"  # a live design session the owner talks with, `Design: <topic>`
INTERACTION = "Do:"  # a session the owner works through with the agent (a test, a walk-through), `Do: <what>`
RETRO = "Retro:"  # the background retro session, `Retro: <project folder>`
DOCS = "Docs:"  # the docs session, `Docs: <project folder>`

LEGACY_LEAD = "P:"
LEGACY_MANAGER = "C:"
LEGACY_DISCUSS = "Обговорення:"
LEGACY_INTERACTION = "Interaction:"
LEGACY_RETRO = "Ретро:"
LEGACY_DOCS = "Документація:"

LEAD_PREFIXES = (LEAD, LEGACY_LEAD)
MANAGER_PREFIXES = (MANAGER, LEGACY_MANAGER)
DISCUSS_PREFIXES = (DISCUSS, LEGACY_DISCUSS)
DESIGN_PREFIXES = (DESIGN,)
INTERACTION_PREFIXES = (INTERACTION, LEGACY_INTERACTION)
TALK_PREFIXES = DISCUSS_PREFIXES + DESIGN_PREFIXES + INTERACTION_PREFIXES  # sessions where the owner talks; their waits are longer
RETRO_PREFIXES = (RETRO, LEGACY_RETRO)
DOCS_PREFIXES = (DOCS, LEGACY_DOCS)

MARK_RE = re.compile(r"^\((?:\d+!?>?|>|Z|\?|!\?|M)\) ")  # every mark; copies: pc-kit's sync-app-titles.py, pc_memory.py, resume-lib.ps1


def bare(name):
    """A session's name without marks: a session that wakes may have taken the app's title over as its own name
    (plugins/dev-kit/claude-facts.md, "A woken session takes the app's title as its own name")."""
    name = str(name or "").strip()
    while MARK_RE.match(name):
        name = MARK_RE.sub("", name).strip()
    return name

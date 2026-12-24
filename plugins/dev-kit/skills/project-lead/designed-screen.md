# Build a designed screen

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Build a designed screen

For a feature whose file has an «Approved design» section in state `approved, not built`. The steps
run one after another; nothing unfinished is merged.

1. The Lead starts a Manager as in "Start a Manager", from the feature file. Its first prompt adds: the owner's «так» to
   the mockup is consent for `check-look`, `check-ui` and `check-usability` of that screen
   (`dev-kit:test-change`); build the screen on your own branch and check it yourself in the
   test-change order (`check-look` as the slot's skill sets it; then `check-ui`, then `check-usability`); the done report
   carries shots of the built screen next to the mockup.
   It also adds: before you show anything, judge each state's look yourself against 2-3 real-world
   references (photos of the real thing; for a moving state, frames sampled across its clip), not only
   that every mockup element is there: a mockup that is only a scheme does not decide colour, saturation,
   size or shape, the references do. Never leave a visible look defect for the owner to name; the done
   report names the references. For each state whose point is a change over time (eyes that narrow and
   relax, a redness that fades, a tear that runs and dries), the done report and every later reply carry
   a short clip of that change next to the same mockup state, besides the still: made with the clip tool an extension plugin of the project gives (its profile
   section names it), saved where the review session can read
   it, with its resolution and why that is enough to read what is judged; a project with no clip tool
   says so in the done report. The owner's «так» to the mockup also
   covers the clip's Play Mode run.
2. On the Manager's done report the Lead neither merges nor stops the Manager, and puts no question or shots of the screen
   in its own queue or chat. The Lead starts a review session «Discuss: <feature>» as in "Start a
   «Discuss:» session", and in its own chat writes only that section's one launch line. Its first
   prompt replaces that section's one: the Manager's session name, which it may message; the task file and
   feature file paths; where the Manager's shots, clips and the mockup are; "first load the show-idea slot's skill (`${CLAUDE_PLUGIN_ROOT}/slots.md`, the manager's slot tables) before
   the first shot, when one fills it: its picture, show and gallery rules hold here; judge each shot against real-world
   references too (your own remark goes to the Manager as a `ВКАЗІВКА` with the reference, and to the owner with
   the shot); show the owner each state's shot of the built screen next to its mockup, and for a state that is a
   change over time its clip next to the mockup too (ask the Manager for a missing clip), and ask «екран
   прийнято?» («так» / «є питання») in a message of its own: only those pictures and that one question, no
   defect note or other question beside it; every other question (your own remark, a user-walk point) comes
   in a later message, one at a time (the show-idea slot's show rules), never as a batch, and a
   «так» to a batch never accepts the screen; pass each remark to the Manager (a `ВКАЗІВКА` with the
   owner's words and what to change); a remark that needs a structure no mockup draws is drawn here first
   (the show-idea slot's mockup stage, its designer pass and the owner's «так») and only then goes to the Manager,
   which builds approved mockups only; show the new shots the Manager sends back, and repeat until the
   owner's «так» to the result; then update the feature file's «Approved design» if a remark changed
   it, on the owner's «так» to «Це все, що хотів обговорити?» write the short plan and send the Lead `ЗАКРИТО`".
   Why of the stage 1 and load lines: a Manager builds, it does not draw mockups. Then the Lead sends the Manager a `ВКАЗІВКА`:
   «May message: <the review session's name>»; wait for fixes from that session.
3. The Manager fixes each remark on its own branch, only to an approved mockup (the show-idea slot's polish stage), checks the look as in step 1 and replies to the review session
   (a `ВІДПОВІДЬ`) with the new shots and clips next to the mockup. Until step 4 the Manager's `ГОТОВО` is no merge
   signal: the Lead shows it as `працює`, and a `gone:` line for it is a crash (after the check in "Wake-up"). When its context gets too
   full, the watcher orders the handoff and the Lead refreshes it as in "Refresh an overfull Manager": after the new Manager's «picked up» the Lead sends it the
   same «May message» line (a `ВКАЗІВКА`) and sends the review session the new Manager's `[ref]`, since the
   name stays the same.
4. On the review session's `ЗАКРИТО` the Lead merges the Manager's branch, then the review session's, as in
   "Acceptance and merge" (a refused merge goes back to its session), closes both sessions once both
   are merged, then sets the section's state to `built` in the main
   checkout and commits it.

Why: the design flow goes one step after another, with nothing lost. Why the review session: the owner talks
over the built screen with a session, not through the Lead (`docs/features/design-a-screen.md` of the plugin repo);
accepted weak spots: a session for every built screen, even for a bare «так», and the Manager's context grows with
each fix. Why references and clips: a look defect any photo of the real thing would have ruled out reached the
owner, and a mostly moving feature was shown in stills (same feature file). Why the screen question alone: the
screen question, a defect note and a batch of questions once came in one message.

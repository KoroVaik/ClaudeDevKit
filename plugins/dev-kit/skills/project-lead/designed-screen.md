# Build a designed screen

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Build a designed screen

For a feature whose file has an «Approved design» section in state `approved, not built`. The «Discuss:» session where the
owner approved it builds it ([discuss.md](discuss.md), "Build in the talk"); when that talk is already closed, the Lead starts a new
one from the feature file, with no question. Only approved mockups are built.

1. The owner's «так» to the mockup is consent for `check-look`, `check-ui` and `check-usability` of that screen, and for
   the Play Mode run of its clips (`dev-kit:test-change`). After the build they run in that order, each by helpers that did
   not build the screen, on shots of the built screen beside the mockup.
2. The look check also judges each state against 2-3 real-world references (photos of the real thing; for a moving state,
   frames sampled across its clip), not only that every mockup element is there: a mockup that is only a scheme does not
   decide colour, saturation, size or shape, the references do. The session fixes what it finds; it never leaves a visible look defect for
   the owner to name.
3. For each state whose point is a change over time (eyes that narrow and relax, a tear that runs and dries), the owner
   gets, besides the still, a short clip next to the same mockup state, made with the clip tool an extension plugin of the
   project gives (its profile section names it), at a resolution enough to read what is judged; a project with no clip tool says so.
4. Then the session shows the owner each state's shot of the built screen next to its mockup, by the show-idea slot's show
   rules (load its skill first), and asks «екран прийнято?» («так» / «є питання») in a message of its own: only those
   pictures, their one conclusion line and that one question. Every other question comes in a later message, one at a time; a «так» to a batch never
   accepts the screen.
5. A remark is fixed and shown again until his «так» to the result. A remark that needs a structure no mockup draws is
   drawn first (the show-idea slot's mockup stage and his «так»). When a remark changed the design, update «Approved
   design». After his «так» the part is ready to merge; its commit sets the section's state to `built`.

Why the helpers' look: the session that built a screen does not see its own defects, and one that any photo of the real thing would
have ruled out reached the owner (`docs/features/design-a-screen.md` of the plugin repo). Why the screen question alone:
the screen question, a defect note and a batch of questions once came in one message.

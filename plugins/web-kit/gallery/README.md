# Gallery of the owner's decisions

The owner's approved and rejected looks, shared by all projects, since his taste is the same in every one. An entry
is an example with its context, not a fixed rule: for each new case the reader judges what the entry means there
(its data, its size, why parts are shown or hidden).

This plugin repository is public, so an entry holds no screenshot, project name or real data: it is a mockup piece
redrawn with neutral sample text.

## Who reads it

- `web-kit:designer` and the fresh designer that checks the designer's own fix. Before a verdict they name the
  closest entries, approved and rejected, and say which one the look is nearer to and why.
- `design-kit:page-drawer` and `design-kit:page-judge`, for pages outside a web project; choices made there go to that plugin's own `lessons.md`.
- `web-kit:user` does not read it: it stays blind by its own rule.

## How an entry is added

When the owner rejects a look that a helper passed, the session that showed it adds an entry here: the piece
redrawn with neutral text and the owner's words why, with no step from the owner. An approved look is added the
same way when it is a useful counterpart to a rejected one. Then the session adds a line to the INDEX below. The entry is written in the plugin repo
(`plugins/web-kit/gallery/` of ClaudeDevKit), never in the installed plugin copy, by the route of `dev-kit:manager`,
"Exception: a project's own kit plugin".

## Entry format

One file per entry: `<slug>.json`, the slug in lowercase words joined by hyphens.

| Field | Meaning |
|---|---|
| `verdict` | `approved` or `rejected`. |
| `component` | The component type, one of the catalogue's INDEX types (`../catalogue/README.md`). |
| `projectKind` | The kind of project and screen, for example `recipe app, admin desktop`; never the project's name. |
| `date` | The day of the owner's decision, `YYYY-MM-DD`. |
| `why` | The owner's words verbatim for a rejection; for an approval a short neutral note that he accepted it. |
| `context` | What data the block shows, its size spread (shortest and longest real sample), why parts are shown or hidden. |
| `frame` | `phone` or `desktop`, as in a mockup spec. |
| `blocks` | The redrawn piece: blocks valid per `../skills/design-screen/spec-format.md`, neutral text only, with the shortest and the longest sample side by side. |

## INDEX

### Inline messages and warnings
- [photo-warning-bulky-framed-block](photo-warning-bulky-framed-block.json) - rejected: an always-open framed yellow block with chip, reason and hint under a photo.
- [hint-icon-says-nothing](hint-icon-says-nothing.json) - rejected: a pointing-finger icon over two photos as the hint "tap to choose" (about hints only: an icon button with a common icon needs no visible label).
- [hint-text-once-replaces-icon](hint-text-once-replaces-icon.json) - approved: a one-time plain text line that says the action in words.

### Status chips and tags
- [photo-warning-chip-grows-open](photo-warning-chip-grows-open.json) - approved: a small warning chip whose details open inside its own yellow frame.

### Disclosure / show more
- [photo-warning-details-apart-from-chip](photo-warning-details-apart-from-chip.json) - rejected: open details drawn as a separate grey line under the chip.
- [chevron-over-short-list](chevron-over-short-list.json) - rejected: a chevron over a short list that folds nothing (a working count+chevron toggle is fine).

### Cards
- [dispute-two-sides-cards](dispute-two-sides-cards.json) - approved: two equal open cards, one per side of a dispute, each with evidence and its own button.

### Buttons and actions
- [text-button-unclear-meaning](text-button-unclear-meaning.json) - rejected: a text button «Повернути» at the end of each list row, unclear what it returns.
- [list-removed-by-cross-icon](list-removed-by-cross-icon.json) - approved: a × icon with an accessible name that removes the row.

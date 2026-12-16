# Catalogue of free components and design solutions

This catalogue holds looks taken from free design systems: Material Design 3, the GOV.UK Design System and the
Atlassian Design System. An entry describes a look, not the code of one technology. It says when the look fits,
when it does not, and where free ready code for it lives.
Atlassian is used as guidance only: its code packages are licensed only for Atlassian add-ons, so its entries link free implementations.

How it is used:

- Recommend an entry only when it truly fits the case. The "fits" and "notFits" lists decide that, not taste.
- The session or coder drawing the mockup copies the recommended entry's `blocks` into it and fills them with the
  project's real data. It is a copy: the entry does not change how parts work.
- Name the entry and its source page when you recommend it, so the owner can see the original picture.

## Entry format

One JSON file per entry, `<slug>.json`, in this folder.

| Field | Meaning |
|---|---|
| `title` | The entry's name. |
| `component` | The component type: one of the INDEX headings below. |
| `source` | `{ "system", "url" }`: the design system and its own guidance page. |
| `picture` | URL of the system's page that shows the component's picture. |
| `fits` | List of cases where the look fits. |
| `notFits` | List of cases where it does not, often with the entry to use instead. |
| `implementations` | List of `{ "name", "url", "license" }`: free ready code. |
| `frame` | `phone` or `desktop`: the board the blocks are drawn on. |
| `blocks` | Mockup blocks (`skills/design-screen/spec-format.md`) with neutral sample data, a short and a long sample where text varies. |
| `overlay` | Optional. A phone `overlay` (`{ "type": "popup" or "sheet", "title", "blocks" }`) for dialogs and sheets. |

## Principles

- A detail belongs inside its own element. Put a hint or an error next to the field it is about, not in a separate
  block far away. Sources: [GOV.UK error message](https://design-system.service.gov.uk/components/error-message/),
  [Material text fields](https://m3.material.io/components/text-fields/overview).
- A block's visual weight matches its importance. A colored, bordered, full-width block is for what the user must
  act on. A side remark is plain text or inset text. Sources:
  [GOV.UK inset text](https://design-system.service.gov.uk/components/inset-text/),
  [Atlassian section message](https://atlassian.design/components/section-message).
- Inline message, banner or dialog. An inline message is about one place on the screen. A banner is about the whole
  page or product. A dialog stops the user and is only for a decision they must take now. Sources:
  [Atlassian inline message](https://atlassian.design/components/inline-message),
  [Atlassian banner](https://atlassian.design/components/banner),
  [Material dialogs](https://m3.material.io/components/dialogs/overview).
- Progressive disclosure. Show what most users need. Put the rest behind a "show more" or a details control. How
  parts are ranked and a supplement set apart is set in dev-kit `slots.md`, section "Screen parts by rank".
  Sources: [GOV.UK details](https://design-system.service.gov.uk/components/details/),
  [Material lists](https://m3.material.io/components/lists/overview).
- Status with color also carries a word. Color alone is not enough. Sources:
  [GOV.UK tag](https://design-system.service.gov.uk/components/tag/),
  [Atlassian lozenge](https://atlassian.design/components/lozenge).

## INDEX

### Inline messages and warnings
- [GOV.UK warning text](govuk-warning-text.json) - fits when one important legal or safety point must not be missed.
- [GOV.UK inset text](govuk-inset-text.json) - fits when a side remark should stand apart but stay quiet.
- [Atlassian section message](atlassian-section-message.json) - fits when a section needs a status message with a title.
- [Atlassian inline message](atlassian-inline-message.json) - fits when a short note belongs next to one element.
- [GOV.UK error message](govuk-error-message.json) - fits when one field has a wrong value.
- [GOV.UK error summary](govuk-error-summary.json) - fits when a submitted form has several errors.
- [Atlassian banner](atlassian-banner.json) - fits when a message is about the whole product or page.
- [GOV.UK notification banner](govuk-notification-banner.json) - fits when the user must know something before using the page.

### Status chips and tags
- [Material chips](material-chips.json) - fits when the user filters or picks short options.
- [GOV.UK tag](govuk-tag.json) - fits when an item shows its status in one or two words.
- [Atlassian lozenge](atlassian-lozenge.json) - fits when a status sits inline in a row or a heading.
- [Material badge](material-badge.json) - fits when a count or "new" dot sits on another element.

### Disclosure / show more
- [GOV.UK details](govuk-details.json) - fits when help text most users do not need is folded.
- [Material tooltip](material-tooltip.json) - fits when a short label explains an icon or control.

### Buttons and actions
- [Material buttons](material-buttons.json) - fits when a screen has one main action and lesser ones.
- [Material segmented button](material-segmented-button.json) - fits when the user switches between two to five views or options.

### Forms and inputs
- [GOV.UK radios](govuk-radios.json) - fits when the user picks exactly one of a few options.
- [GOV.UK checkboxes](govuk-checkboxes.json) - fits when the user picks any number of options.
- [GOV.UK text input](govuk-text-input.json) - fits when the user types one short value with a hint.
- [Atlassian inline edit](atlassian-inline-edit.json) - fits when a shown value is edited in place.

### Lists and tables
- [GOV.UK summary list](govuk-summary-list.json) - fits when the user checks key and value pairs before submitting.
- [GOV.UK table](govuk-table.json) - fits when the user compares values across rows.
- [Material lists](material-list-item.json) - fits when the user scans and opens items of one kind.

### Navigation
- [Material tabs](material-tabs.json) - fits when related content splits into a few views at one level.

### Empty states
- [Atlassian empty state](atlassian-empty-state.json) - fits when a list or page has nothing to show yet.

### Feedback / toasts
- [Material snackbar](material-snackbar.json) - fits when a short note confirms an action, maybe with Undo.
- [Atlassian flag](atlassian-flag.json) - fits when a desktop app reports an event outside the current task.

### Cards
- [Material cards](material-card.json) - fits when items of one kind are shown as separate units with actions.
- [GOV.UK panel](govuk-panel.json) - fits when a finished task shows its confirmation.

### Dialogs and sheets
- [Material dialog](material-dialog.json) - fits when the user must decide now before going on.
- [Material bottom sheet](material-bottom-sheet.json) - fits when a phone shows extra actions or details for the current item.

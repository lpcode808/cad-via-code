# Interaction patterns from prior implementations

## Teaching shortcuts

Start with three frequent actions. Show the key, the feedback to expect, and how to recover. For example, type a few letters in a picker, watch the results narrow, then press Enter to open a match or Escape to return. In long guides, highlight the current section and scroll its table of contents entry into view.

## Dashboards

Place search before secondary filters. Show the picker and help keys near their controls. Search across titles, descriptions, status, and next actions. Let people resume an item from either its row or the picker.

When opening the picker, focus its input and render the initial results. Test arrow navigation, Enter selection, Escape dismissal, and focus return. Restore the last view, filters, and sort order on reload.

## Readers

Use Cmd/Ctrl+K to switch sections and / to focus the sidebar filter. Reveal a collapsed sidebar before focusing it. Keep the picker, previous and next buttons, and j/k navigation in sync with the active filter. Include the selected variant in shareable hash routes and remember sidebar state locally.

Handle reading mode and open dialogs before page shortcuts. Use real buttons for tap zones and aria-pressed for toggles. Keep focus inside modal dialogs, return it on close, and respect reduced motion. For generated readers, edit the source template so the changes survive regeneration.

## Direct manipulation

Bind arrows to the selected object and Escape to the active mode. Use memorable letters for frequent actions such as S for swap. In React, keep typed callbacks in a small hook, guard editable targets, and remove the listener during effect cleanup.

---
name: interaction-shortcuts
description: Design and implement keyboard shortcuts, command palettes, quick switchers, sidebar navigation, reader controls, and local-first interaction layers for static websites, dashboards, educational readers, agent-conversation browsers, and direct-manipulation tools. Use when Codex is asked to add, audit, document, or reuse keyboard/navigation behavior such as Cmd/Ctrl+K or Cmd/Ctrl+O palettes, / search focus, Escape close/clear, j/k or arrow navigation, persisted view/filter state, hash routes, shortcut help, or accessible keyboard flows.
---

# Interaction Shortcuts

Design fast, keyboard-friendly navigation that fits the host website.

## First Pass

1. Identify the surface register: product UI, reader/reference, direct-manipulation tool, classroom/game, or brand page.
2. Inventory existing inputs, links, dialogs, routes, filters, and localStorage keys before adding shortcuts.
3. Choose shortcuts from the grammar below only when they fit the user's task. Keep every shortcut reachable by visible controls too.
4. Implement modal priority, typing guards, focus behavior, and help text together. A shortcut is unfinished until it is discoverable and testable.
5. Verify keyboard behavior with Playwright or a manual browser pass, including mobile/touch fallback and reduced-motion where relevant.

## Shortcut Grammar

- Search: `/` focuses the page's main filter/search when the user is not typing. If a sidebar is hidden, reveal it first.
- Quick switcher: prefer `Cmd/Ctrl+K` for global object switching. `Cmd/Ctrl+O` is acceptable when the product metaphor is "open project/thread".
- Help: `?` and/or `Cmd/Ctrl+/` opens shortcut help. Keep help short and grouped by task.
- Escape: close the active modal first; otherwise clear search, blur the focused filter, or exit transient mode. Do not make Escape destructive.
- Lists/readers: `j`/`k` and ArrowDown/ArrowUp or ArrowLeft/ArrowRight move through adjacent records when focus is not in an input.
- Direct manipulation: arrows adjust the selected object; letter shortcuts should name domain actions (`S` swap, `Y` orientation) rather than generic app chrome.
- Multi-key prefixes: use `g h`, `g g`, etc. only on dense reader/reference surfaces where users benefit from Vim-like jumps.
- Browser/system collisions: avoid overriding `Cmd/Ctrl+S`, `Cmd/Ctrl+F`, `Cmd/Ctrl+P`, and common text-editing keys unless the app is an editor and the override is explicit.

## Implementation Rules

- Always guard single-key shortcuts with an `isTypingTarget` check for `input`, `textarea`, `select`, and `contenteditable`.
- Use a priority order: reading/fullscreen mode, command palette, help/dialog, focused input behavior, then page-level shortcuts.
- On palette open: clear or preserve query intentionally, reset selected index, render initial results, set `aria-hidden="false"`, and focus the input.
- In palettes: Arrow keys update selection, Enter opens/selects, Escape closes, and selected rows scroll into view with `block: "nearest"`.
- Persist durable preferences such as view mode, sidebar collapsed state, filters, sort mode, and theme in localStorage with project-specific keys.
- Use hash routes for static readers and shareable deep links when route state must survive reloads or direct sharing.
- Make rows keyboard-openable with Enter/Space when they behave like buttons; prefer real buttons/links over clickable divs when editing.
- Show copy/resume actions inline when they are high-frequency, and stop propagation so copying does not also open detail views.
- Provide toast or inline feedback for copied/toggled actions.

## Visual And Copy Defaults

- Preserve the host project's design system. Do not import old dark-gradient, pill-heavy, Space-Grotesk styling just because a reference used it.
- Show shortcut hints sparingly near the relevant control, not as a dense always-visible cheat sheet.
- Use `<kbd>` for literal keys; keep labels task-based: "Open project picker", "Filter lessons", "Close modal / clear search".
- Do not hide core mobile controls behind keyboard-only flows. Touch users need equivalent buttons, tabs, or swipe/tap zones.

## Reference And Helper

- Read `references/evidence.md` for examples and the reasoning behind each pattern.
- Copy or adapt `scripts/shortcut-layer.js` for vanilla/static apps when the project has no existing shortcut helper.
- For React apps, prefer a project-local hook with typed callbacks, an input guard, and cleanup in `useEffect`.

## QA Checklist

- `/`, `Cmd/Ctrl+K` or `Cmd/Ctrl+O`, `Escape`, Enter, arrows, and `j/k` behave as documented.
- Shortcuts do nothing surprising while typing in inputs, textareas, selects, or contenteditable regions.
- Palette/help/dialog states set focus and close cleanly by keyboard, backdrop, and visible buttons.
- State persists only for durable preferences, not transient modal selection unless intentional.
- Tests or smoke notes cover keyboard navigation, search/palette selection, modal close, and persisted view/filter state.

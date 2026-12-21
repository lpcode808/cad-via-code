/*
 * Copyable vanilla shortcut layer for static tools.
 *
 * Usage:
 *   const shortcuts = createShortcutLayer({
 *     openPalette: () => openCommandPalette(),
 *     openHelp: () => openHelp(),
 *     focusSearch: () => document.querySelector('#search')?.focus(),
 *     closeActive: () => closeTopModalOrClearSearch(),
 *     nextItem: () => step(1),
 *     prevItem: () => step(-1),
 *     toggleSidebar: () => toggleSidebar(),
 *   });
 *   shortcuts.mount();
 */

export function createShortcutLayer(actions = {}) {
  const state = {
    gBuffer: '',
    gTimer: 0,
  };

  function isTypingTarget(target = document.activeElement) {
    if (!target) return false;
    const tag = target.tagName;
    return tag === 'INPUT' ||
      tag === 'TEXTAREA' ||
      tag === 'SELECT' ||
      target.isContentEditable;
  }

  function resetGBuffer() {
    state.gBuffer = '';
    if (state.gTimer) window.clearTimeout(state.gTimer);
    state.gTimer = 0;
  }

  function handleKeydown(event) {
    const key = String(event.key || '');
    const lower = key.toLowerCase();
    const cmd = event.metaKey || event.ctrlKey;

    if (actions.isReadingMode?.()) {
      if (lower === 'escape') {
        event.preventDefault();
        actions.closeActive?.();
      } else if (lower === 'j' || lower === 'arrowright' || lower === 'arrowdown') {
        event.preventDefault();
        actions.nextItem?.();
      } else if (lower === 'k' || lower === 'arrowleft' || lower === 'arrowup') {
        event.preventDefault();
        actions.prevItem?.();
      }
      return;
    }

    if (cmd && lower === 'k' && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      actions.openPalette?.();
      return;
    }

    if (cmd && lower === 'o' && actions.openObjectPicker) {
      event.preventDefault();
      actions.openObjectPicker();
      return;
    }

    if (cmd && key === '/') {
      event.preventDefault();
      actions.openHelp?.();
      return;
    }

    if (cmd && key === '\\') {
      event.preventDefault();
      actions.toggleSidebar?.();
      return;
    }

    if (lower === 'escape') {
      event.preventDefault();
      actions.closeActive?.();
      resetGBuffer();
      return;
    }

    if (isTypingTarget(event.target)) return;

    if (key === '?') {
      event.preventDefault();
      actions.openHelp?.();
      return;
    }

    if (key === '/') {
      event.preventDefault();
      actions.focusSearch?.();
      return;
    }

    if (lower === 'j' || lower === 'arrowright' || lower === 'arrowdown') {
      event.preventDefault();
      actions.nextItem?.();
      return;
    }

    if (lower === 'k' || lower === 'arrowleft' || lower === 'arrowup') {
      event.preventDefault();
      actions.prevItem?.();
      return;
    }

    if (lower === 'g') {
      event.preventDefault();
      if (state.gBuffer === 'g') {
        resetGBuffer();
        actions.goTop?.();
      } else {
        state.gBuffer = 'g';
        state.gTimer = window.setTimeout(resetGBuffer, 700);
      }
      return;
    }

    if (state.gBuffer === 'g' && lower === 'h') {
      event.preventDefault();
      resetGBuffer();
      actions.goHome?.();
    }
  }

  return {
    isTypingTarget,
    mount(target = document) {
      target.addEventListener('keydown', handleKeydown);
    },
    unmount(target = document) {
      target.removeEventListener('keydown', handleKeydown);
      resetGBuffer();
    },
  };
}

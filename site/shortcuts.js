/* Keyboard interaction for the generated CAD via code reference. */
(() => {
  'use strict';
  const data = window.cvcNavigation;
  if (!data || typeof HTMLDialogElement === 'undefined' || !HTMLDialogElement.prototype.showModal) return;
  const root = new URL('.', document.currentScript.src);
  const page = document.body.dataset.page;
  const palette = document.getElementById('cvc-palette');
  const help = document.getElementById('cvc-help');
  const search = document.getElementById('cvc-search');
  const list = document.getElementById('cvc-results');
  const status = document.getElementById('cvc-status');
  let results = [], selected = 0, returnFocus = null;

  const urlFor = item => new URL(item.path, root);
  const pageIndex = data.pages.findIndex(item => item.path === page);
  const typing = target => target instanceof Element &&
    (target.closest('input,textarea,select,[role="textbox"]') || target.isContentEditable);
  const interactive = target => target instanceof Element &&
    target.closest('a,button,summary,[role="button"],[role="link"]');
  const activeDialog = () => palette.open ? palette : help.open ? help : null;
  const normalize = s => s.toLowerCase().normalize('NFKD').replace(/\p{Diacritic}/gu, '');
  const textOf = item => normalize([item.title, item.context, item.detail, item.id].filter(Boolean).join(' '));

  function render() {
    const terms = normalize(search.value.trim()).split(/\s+/).filter(Boolean);
    const candidates = terms.length ? data.entries : data.pages;
    results = candidates.map((item, order) => {
      const haystack = textOf(item), title = normalize(item.title);
      if (!terms.every(term => haystack.includes(term))) return null;
      const score = terms.reduce((n, term) => n + (normalize(item.id || '') === term ? 100 :
        title === term ? 40 : title.startsWith(term) ? 20 : title.includes(term) ? 10 : 1), 0);
      return { item, order, score };
    }).filter(Boolean).sort((a, b) => b.score - a.score || a.order - b.order).map(x => x.item);
    const total = results.length;
    results = results.slice(0, 80);
    selected = 0;
    list.replaceChildren();
    results.forEach((item, i) => {
      const row = document.createElement('div');
      row.className = 'cvc-result';
      row.id = 'cvc-result-' + i;
      row.setAttribute('role', 'option');
      const title = document.createElement('strong');
      title.textContent = item.title;
      const detail = document.createElement('span');
      detail.textContent = item.context || 'Page';
      row.append(title, detail);
      row.addEventListener('click', () => choose(i));
      list.append(row);
    });
    status.textContent = total ? (total > results.length ? 'Showing ' + results.length + ' of ' + total + ' matches' :
      total + (total === 1 ? ' result' : ' results')) : 'No matches. Try a lesson ID, tool, or keyword.';
    list.scrollTop = 0;
    highlight(false);
  }

  function highlight(scroll = true) {
    [...list.children].forEach((row, i) => row.setAttribute('aria-selected', String(i === selected)));
    const row = list.children[selected];
    if (row) {
      search.setAttribute('aria-activedescendant', row.id);
      if (scroll) row.scrollIntoView({block: 'nearest'});
    } else search.removeAttribute('aria-activedescendant');
  }

  function open(dialog) {
    if (activeDialog()) return;
    returnFocus = document.activeElement;
    dialog.showModal();
    if (dialog === palette) {
      search.value = '';
      search.setAttribute('aria-expanded', 'true');
      render();
      search.focus();
    } else dialog.querySelector('[data-close]').focus();
  }

  function close(dialog, restore = true) {
    if (!dialog.open) return;
    dialog.close();
    if (dialog === palette) search.setAttribute('aria-expanded', 'false');
    if (restore && returnFocus instanceof HTMLElement && returnFocus.isConnected) returnFocus.focus({preventScroll:true});
    returnFocus = null;
  }

  function revealHash() {
    if (!location.hash) return;
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const el = document.getElementById(id);
    if (!el) return;
    for (let p = el; p; p = p.parentElement) if (p instanceof HTMLDetailsElement) p.open = true;
    el.scrollIntoView({block:'start'});
  }

  function choose(i) {
    const item = results[i];
    if (!item) return;
    const url = urlFor(item);
    const samePage = url.pathname === location.pathname ||
      (page === 'index.html' && url.pathname === new URL('index.html', root).pathname && location.pathname === root.pathname);
    close(palette, samePage);
    if (samePage && url.hash) {
      if (location.hash !== url.hash) location.hash = url.hash;
      revealHash();
    } else if (samePage) {
      history.replaceState(null, '', url);
      window.scrollTo({top:0});
    } else location.assign(url);
  }

  function movePage(delta) {
    const item = data.pages[pageIndex + delta];
    if (item) location.assign(urlFor(item));
  }

  search.addEventListener('input', render);
  search.addEventListener('keydown', e => {
    if (e.isComposing || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (results.length) {
        selected = Math.max(0, Math.min(results.length - 1, selected + (e.key === 'ArrowDown' ? 1 : -1)));
        highlight();
      }
    } else if (e.key === 'Enter') {
      e.preventDefault();
      choose(selected);
    }
  });

  for (const dialog of [palette, help]) {
    dialog.addEventListener('keydown', e => {
      if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); close(dialog); }
    });
    dialog.addEventListener('cancel', e => { e.preventDefault(); close(dialog); });
    dialog.querySelector('[data-close]').addEventListener('click', () => close(dialog));
    // Only clicks outside the dialog rectangle dismiss it, not interior padding.
    dialog.addEventListener('click', e => {
      if (e.target !== dialog) return;
      const r = dialog.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) close(dialog);
    });
  }

  document.getElementById('cvc-open-search').addEventListener('click', () => open(palette));
  document.getElementById('cvc-open-help').addEventListener('click', () => open(help));
  const pager = document.getElementById('cvc-pager');
  for (const [delta, id, label] of [[-1, 'cvc-prev', 'Previous'], [1, 'cvc-next', 'Next']]) {
    const link = document.getElementById(id), item = data.pages[pageIndex + delta];
    if (item) { link.href = urlFor(item); link.textContent = label + ': ' + item.title; link.hidden = false; }
  }
  pager.hidden = false;
  document.getElementById('cvc-controls').hidden = false;

  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.isComposing || e.repeat) return;
    const key = e.key.toLowerCase(), cmd = e.metaKey || e.ctrlKey;
    if (activeDialog()) return; // Native dialog + search handlers own all modal keys.
    if (cmd && !e.altKey && !e.shiftKey && key === 'k') {
      e.preventDefault(); open(palette); return;
    }
    if (cmd && !e.altKey && !e.shiftKey && key === '/') {
      e.preventDefault(); open(help); return;
    }
    if (cmd || e.altKey || typing(e.target)) return;
    if (e.key === '?') { e.preventDefault(); open(help); }
    else if (e.key === '/') { e.preventDefault(); open(palette); }
    else if (!e.shiftKey && !interactive(e.target) && (key === 'j' || key === 'k' || key === 'arrowright' || key === 'arrowleft')) {
      const delta = key === 'j' || key === 'arrowright' ? 1 : -1;
      if (data.pages[pageIndex + delta]) { e.preventDefault(); movePage(delta); }
    } else if (key === 'escape') { /* No transient page state to clear. */ }
  });
  window.addEventListener('hashchange', revealHash);
  if (location.hash) revealHash();
})();

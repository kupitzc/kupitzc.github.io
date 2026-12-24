(() => {
  'use strict';
  const strip = document.querySelector('.page-id-strip');
  if (strip && document.querySelector('.coord-chip, .approve-box')) {
    const note = document.createElement('p');
    note.className = 'release-policy';
    note.innerHTML = '<a href="participants.html">Colin approved as work in progress</a> · Full sign-off and independent review are recorded separately.';
    strip.after(note);
  }
  const root = document.documentElement;
  const menu = document.querySelector('.mast .more');
  if (menu) {
    document.addEventListener('click', event => {
      if (menu.open && (!menu.contains(event.target) || event.target.closest('a'))) {
        menu.open = false;
      }
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && menu.open) {
        menu.open = false;
        menu.querySelector('summary').focus();
      }
    });
    document.addEventListener('focusin', event => {
      if (menu.open && !menu.contains(event.target)) menu.open = false;
    });
  }

  let frame = 0;
  function progress() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      const range = root.scrollHeight - innerHeight;
      const position = range > 0 ? Math.min(1, Math.max(0, scrollY / range)) : 0;
      root.style.setProperty('--progress', position.toFixed(5));
    });
  }
  addEventListener('scroll', progress, {passive: true});
  addEventListener('resize', progress);
  addEventListener('pageshow', progress);
  if (window.ResizeObserver) new ResizeObserver(progress).observe(document.body);
  progress();

  // Open the compact catalog before the Matrix positions a shelf, row or culture entry.
  function openCollection(hash) {
    if (!hash) return;
    const id = hash.slice(1);
    const target = document.getElementById(id) || document.getElementById(id.toLowerCase());
    const panel = target?.closest('details.collection');
    if (panel) panel.open = true;
  }
  openCollection(location.hash);
  addEventListener('hashchange', () => openCollection(location.hash));
  addEventListener('pageshow', () => openCollection(location.hash));
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href]');
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (link.origin === location.origin && link.pathname.replace(/index\.html$/, '') === location.pathname.replace(/index\.html$/, '') && link.search === location.search) openCollection(link.hash);
  }, true);
  const directory = document.querySelector('#take-matrix');
  const table = directory?.querySelector('table.atlas');
  if (!table) return;
  const search = directory.querySelector('#find');
  const subject = directory.querySelector('#subject');
  const counter = directory.querySelector('#matches');
  const noMatch = directory.querySelector('.nomatch');
  const views = [...directory.querySelectorAll('.views nav a')];
  const shelves = [...directory.querySelectorAll('.shelf')];
  const records = [...directory.querySelectorAll('.record[data-rows]')].map(el => ({
    el, ids: el.dataset.rows.split(/\s+/), shelf: el.closest('.shelf')
  }));
  const groups = [...table.querySelectorAll('tbody[data-group]')];
  const words = text => text.normalize('NFKD').toLowerCase()
    .replace(/\p{M}/gu, '').replace(/['’]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const rows = [...table.querySelectorAll('tr.topic')].map(el => {
    const group = el.closest('tbody');
    const titles = [...el.querySelectorAll('a.entry[title]')].map(a =>
      a.title.split(' · ').slice(0, 2).join(' '));
    const names = [...el.querySelectorAll('.entry-name')].map(x => x.textContent);
    const category = group.querySelector('.group').textContent;
    const text = words([el.id, category, ...names, ...titles].join(' '));
    return {el, group, text};
  });
  const rowById = new Map(rows.map(row => [row.el.id, row.el]));
  const culture = new Map([...document.querySelectorAll('#culture, #culture [id]')].map(el => [el.id, el]));
  const targets = new Set([directory.id, ...shelves.map(el => el.id), ...rowById.keys(), ...culture.keys()]);
  let shelf = null;
  function render() {
    const terms = words(search.value).split(/\s+/).filter(Boolean);
    const visible = new Set();
    const sections = new Set();
    for (const {el, group, text} of rows) {
      const hit = (!subject.value || subject.value === group.dataset.group) &&
        terms.every(term => /^r\d+$/.test(term) ? el.id === term : text.includes(term));
      el.hidden = !hit;
      if (hit) {
        visible.add(el.id);
        sections.add(group);
      }
    }
    for (const group of groups) group.hidden = !sections.has(group);
    let count = 0;
    for (const record of records) {
      const hit = record.ids.some(id => visible.has(id));
      record.el.hidden = !hit;
      if (hit && record.shelf === shelf) count++;
    }
    if (!shelf) count = visible.size;
    const unit = shelf?.getAttribute('aria-label') || 'topics';
    counter.textContent = count + ' ' + (count === 1 ? unit.replace(/s$/, '') : unit);
    noMatch.hidden = count !== 0;
    table.hidden = !!shelf || count === 0;
    for (const el of shelves) el.hidden = el !== shelf || count === 0;
    progress();
  }
  function clearFilters() {
    search.value = '';
    subject.value = '';
  }
  function reveal(fragment, scroll, focus) {
    const id = fragment.replace(/^#/, '').toLowerCase();
    const target = rowById.get(id);
    // Culture lives below every view. Leave the current shelf and its filters in place.
    const pick = culture.get(id);
    if (!pick) shelf = shelves.find(el => el.id === id) || null;
    for (const a of views) {
      if (a.hash === '#' + (shelf || directory).id) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    }
    if (target && target.hidden) clearFilters();
    render();
    if (!scroll || !targets.has(id)) return;
    // Keep the controls available when a reading depth changes, even on mobile.
    const dest = pick || target || directory;
    if (focus) {
      if (!dest.hasAttribute('tabindex')) dest.tabIndex = -1;
      dest.focus({preventScroll: true});
    }
    dest.scrollIntoView({block: 'start', behavior: 'instant'});
  }
  search.addEventListener('input', render);
  subject.addEventListener('change', render);
  noMatch.querySelector('button').addEventListener('click', () => {
    clearFilters();
    render();
    search.focus();
  });
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey) return;
    const a = event.target.closest('a[href]');
    if (!a || a.target || a.hasAttribute('download') || !targets.has(a.hash.slice(1)) ||
        a.origin !== location.origin || a.search !== location.search) return;
    const path = url => url.replace(/\/index\.html$/, '/');
    if (path(a.pathname) !== path(location.pathname)) return;
    event.preventDefault();
    if (location.hash !== a.hash) history.pushState(null, '', a.hash);
    reveal(a.hash, true, true);
  });
  addEventListener('hashchange', () => reveal(location.hash, true, false));
  addEventListener('pageshow', event => {
    if (event.persisted) reveal(location.hash, false, false);
  });
  directory.querySelector('.filters').hidden = false;
  reveal(location.hash, true, false);
  // Browsers can apply their own fragment scroll once the remaining assets load.
  if (location.hash) addEventListener('load', () => reveal(location.hash, true, false), {once: true});
})();
const keyPanel = document.querySelector('.help details');
if (keyPanel) {
  document.addEventListener('click', e => {
    if (keyPanel.open && (!keyPanel.contains(e.target) || e.target.closest('a'))) keyPanel.open=false;
  });
  document.addEventListener('keydown', e => {
    if (keyPanel.open && e.key==='Escape') {keyPanel.open=false;keyPanel.querySelector('summary').focus();}
  });
}

// Add the level entrances to existing article menus without changing the manuscripts.
(() => {
 const menu=document.querySelector('.mast .more > div');
 if (!menu || !document.querySelector('link[href^="edition/"]')) return;
 for(const old of document.querySelectorAll('.mast .more > div a[href="../index.html"], footer.end a[href="../index.html"], .mast .more > div a[href="../hams.html"], footer.end a[href="../hams.html"]')){
  if(/Research|CV/.test(old.textContent))old.href='../consulting.html#background';
 }
 const link=(label,href)=>{const a=document.createElement('a');a.href=href;a.textContent=label;return a};
 const home = menu.querySelector('a[href="index.html"]');
 if (home) home.href = '../index.html';
 const addOnce = (label, href) => {
   if (!menu.querySelector('a[href="'+href+'"]')) menu.append(link(label,href));
 };
 addOnce('Short essays · HAMS','../hams.html');
 addOnce('Long essays · Singularity','index.html');
 addOnce('Number Go Up','14-the-one-true-enemy-number-go-up.html');
 addOnce('Send a correction','feedback.html');
 const id=document.querySelector('.coord-chip')?.textContent.match(/^R(\d+)·T3$/);
 if(id){
 const host=document.querySelector('.approve-box');
 if(host && Number(id[1])<47){
 const note=document.createElement('p');note.className='release-policy';
 note.append(link('Cite this edition or challenge a claim →','feedback.html?row=r'+id[1]+'#respond'));host.before(note);
 }}
})();

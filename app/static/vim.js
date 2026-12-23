// Vim keys: moving through the lists and controlling playback with plain letters, like in (n)vim. Off by default,
// switched on in the Keyboard shortcuts dialog and kept in this browser.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

// Shown in the shortcut overview while switched on (keyboard.js); keep it in step with docs/user-guide.md.
const VIM_SHORTCUTS = [
  ['j / k', 'Down / up (with a count: 5j)'],
  ['h / l', 'Left / right: between covers, or between the columns and the list'],
  ['gg / G', 'First / last entry (12G: the 12th)'],
  ['Ctrl+D / Ctrl+U', 'Half a page down / up'],
  ['f and a letter', 'Next entry that starts with the letter'],
  ['Enter / o', 'Open the folder or album, select the column entry, play the track'],
  ['-', 'One folder up (Live mode), back (TIDAL)'],
  ['/', 'Search (Enter or Esc leads back to the list)'],
  ['gt / gT', 'Next / previous view (Queue, Live, Library, TIDAL, Radio)'],
  ['gp', 'Go to the playing track'],
  ['a / A', 'Add the track / its album to the queue'],
  ['dd', 'Remove the entry from the queue (3dd: three)'],
  ['p', 'Play / pause'],
  ['L / H', 'Next / previous track'],
  ['> / <', 'Seek 10 seconds forward / back'],
  ['K / J', 'Volume up / down (5K: five steps)'],
  ['m', 'Mute / unmute'],
  ['?', 'Show this overview'],
];

const VIM_LISTS = {
  library: ['#content', '.livecard, tr[data-item], #liveMore'],
  queue: ['#queueList', 'tr[data-id], tr[data-first]'],
  tidal: ['#tidalResults', '.livecard, tr[data-ti]'],
  radio: ['#radioResults', 'tr[data-rs], tr[data-rf]'],
};
const vim = {
  on: false,
  count: '',
  pending: '', // the first key of gg, gt, gp, dd, f{letter}
  col: -1, // the column of the column browser the cursor is in, -1: the list
  at: {}, // the cursor per list (and per folder): {key, i} -- by its data, as the lists are drawn again
};
try {
  vim.on = localStorage.getItem('flou_vim') === '1';
} catch (e) {}

// ---------- The cursor ----------
const vimColumns = () => facetCols.filter((c) => currentTab() === 'library' && c.offsetParent !== null);
// The list the cursor is in: its element, its entries, and the name its cursor is remembered under.
function vimPane() {
  const cols = vimColumns();
  if (vim.col >= cols.length) vim.col = -1;
  if (vim.col >= 0) {
    const el = cols[vim.col];
    return { el, items: [...el.querySelectorAll('li')], ctx: `col${vim.col}` };
  }
  const tab = currentTab();
  if (!VIM_LISTS[tab]) return null;
  const [box, rows] = VIM_LISTS[tab];
  const folder = tab === 'library' && isLive() ? JSON.stringify(live.stack.map((c) => [c.id, c.search])) : '';
  return { el: $(box), items: [...$(box).querySelectorAll(rows)], ctx: tab + folder };
}
const vimKey = (el) => el.id + JSON.stringify(el.dataset);
// Where the cursor is: the remembered entry; if it is gone from the queue or the folder, the one in its place;
// else the first one.
function vimIndex({ items, ctx }) {
  const at = vim.at[ctx];
  if (!at) return 0;
  const i = items.findIndex((el) => vimKey(el) === at.key);
  if (i >= 0) return i;
  return ctx === 'queue' || (ctx.startsWith('library') && isLive()) ? Math.max(0, Math.min(at.i, items.length - 1)) : 0;
}
function vimDraw(scroll = false) {
  document.querySelectorAll('.vimcursor').forEach((el) => el.classList.remove('vimcursor'));
  const pane = vim.on && vimPane();
  const el = pane && pane.items[vimIndex(pane)];
  if (!el) return;
  el.classList.add('vimcursor');
  if (scroll) el.scrollIntoView({ block: 'nearest' });
}
function vimSet(pane, i) {
  i = Math.max(0, Math.min(i, pane.items.length - 1));
  if (pane.items[i]) vim.at[pane.ctx] = { key: vimKey(pane.items[i]), i };
  vimDraw(true);
}
// The lists are drawn again by their own code (a folder opened, the queue changed): put the cursor back.
const vimObserver = new MutationObserver(() => vimDraw());
function setVim(on) {
  vim.on = on;
  vim.count = vim.pending = '';
  vim.col = -1;
  $('#vimToggle').checked = on;
  vimObserver.disconnect();
  if (on) {
    for (const [box] of Object.values(VIM_LISTS)) vimObserver.observe($(box), { childList: true, subtree: true });
    facetCols.forEach((c) => vimObserver.observe(c, { childList: true, subtree: true }));
    vimObserver.observe(document.querySelector('main'), { attributes: true, attributeFilter: ['data-tab'] });
  }
  vimDraw();
}
$('#vimToggle').addEventListener('change', (e) => {
  setVim(e.target.checked);
  try {
    if (vim.on) localStorage.setItem('flou_vim', '1');
    else localStorage.removeItem('flou_vim');
  } catch (x) {}
  drawShortcuts(); // keyboard.js
});
// A click puts the cursor on the entry clicked.
document.addEventListener(
  'click',
  (e) => {
    if (!vim.on || !e.isTrusted) return;
    const col = vimColumns().findIndex((c) => c.contains(e.target));
    const list = VIM_LISTS[currentTab()];
    if (col < 0 && !(list && $(list[0]).contains(e.target))) return;
    vim.col = col;
    const pane = vimPane();
    const i = pane.items.findIndex((el) => el.contains(e.target));
    if (i >= 0) vim.at[pane.ctx] = { key: vimKey(pane.items[i]), i };
    vimDraw();
  },
  true,
);

// ---------- Moving ----------
// The album list is drawn in chunks: draw on until `n` entries are there (or all).
function vimPaneWith(n) {
  let pane = vimPane();
  if (!pane) return null;
  if (pane.ctx === 'library' && n > pane.items.length) {
    let have = pane.items.length;
    let albums = 0;
    for (const [, ts] of state.view.entries.slice(state.view.rendered)) {
      if (have >= n) break;
      have += ts.length;
      albums++;
    }
    if (albums && renderMoreAlbums(albums)) pane = vimPane();
  }
  return pane.items.length ? pane : null;
}
// The entry one line below / above. Covers stand side by side: there it is the nearest one in the next line.
function vimLine(items, i, dir) {
  const isCard = (el) => el.classList.contains('livecard');
  if (!isCard(items[i])) return i + dir;
  const from = items[i].getBoundingClientRect();
  let best = -1,
    line = null,
    dist = Infinity;
  for (let k = i + dir; items[k]; k += dir) {
    const r = items[k].getBoundingClientRect();
    if (Math.abs(r.top - from.top) < 2) continue; // still the same line
    if (line === null) line = r.top;
    if (Math.abs(r.top - line) >= 2) break;
    if (!isCard(items[k])) return k;
    const d = Math.abs(r.left - from.left);
    if (d < dist) [best, dist] = [k, d];
  }
  return best < 0 ? i : best;
}
function vimMove(dir, n) {
  let pane = vimPaneWith(1);
  if (!pane) return;
  let i = vimIndex(pane);
  if (dir > 0) pane = vimPaneWith(i + n + 1);
  for (; n > 0; n--) {
    const next = vimLine(pane.items, i, dir);
    if (next === i || !pane.items[next]) break;
    i = next;
  }
  vimSet(pane, i);
}
function vimHalfPage(dir) {
  const pane = vimPaneWith(1);
  if (!pane) return;
  let box = pane.el;
  while (box.parentElement && !(box.clientHeight && box.scrollHeight > box.clientHeight + 1)) box = box.parentElement;
  const start = vimIndex(pane),
    from = pane.items[start].getBoundingClientRect().top,
    way = Math.min(box.clientHeight, innerHeight) / 2;
  let i = start;
  while (pane.items[i + dir] && Math.abs(pane.items[i].getBoundingClientRect().top - from) < way) i += dir;
  vimSet(pane, i);
  if (pane.ctx === 'library') fillAlbums(); // the next half page is there already
}
function vimSideways(dir, n) {
  const pane = vimPane();
  const i = pane ? vimIndex(pane) : 0;
  if (pane?.items[i]?.classList.contains('livecard')) return vimSet(pane, i + dir * n);
  const cols = vimColumns().length; // the columns from left to right, then the list
  if (!cols) return;
  const to = Math.max(0, Math.min((vim.col < 0 ? cols : vim.col) + dir * n, cols));
  vim.col = to === cols ? -1 : to;
  vimDraw(true);
}
function vimFind(letter, n) {
  const pane = vimPaneWith(1);
  if (!pane) return;
  const text = (el) => sortKey(el.dataset.v ?? (el.querySelector('.livetitle, .title, .qalbum b') || el).textContent);
  const all = pane.items.map((el, i) => i).filter((i) => text(pane.items[i]).startsWith(letter.toLowerCase()));
  if (!all.length) return;
  const at = vimIndex(pane);
  const next = all.findIndex((i) => i > at);
  vimSet(pane, all[((next < 0 ? 0 : next) + n - 1) % all.length]); // from the last one on to the first
}

// ---------- Doing something with the entry ----------
const vimEntry = () => {
  const pane = vimPane();
  return pane && pane.items[vimIndex(pane)];
};
function vimOpen() {
  const el = vimEntry();
  if (!el) return;
  if (el.tagName === 'TR')
    el.dispatchEvent(new CustomEvent('rowopen', { bubbles: true })); // onRowDoubleClick, core.js
  else {
    const pane = vimPane();
    // "Load more" is gone afterwards: the cursor goes on with the first of the new entries
    vim.at[pane.ctx] = { key: el.id === 'liveMore' ? '' : vimKey(el), i: vimIndex(pane) };
    el.click();
  }
}
function vimUp() {
  if (currentTab() === 'tidal') document.querySelector('#tidalResults [data-tback]')?.click();
  else if (currentTab() === 'library' && isLive() && live.stack.length > 1) liveOpen(live.stack.slice(0, -1));
}
async function vimDelete(n) {
  if (currentTab() !== 'queue') return;
  const pane = vimPane(),
    i = vimIndex(pane),
    rows = pane.items.slice(i, i + n);
  const ids = new Set(
    rows.flatMap((tr) =>
      tr.dataset.id ? [tr.dataset.id] : tr.querySelector('[data-qdel-group]').dataset.qdelGroup.split(','),
    ),
  );
  if (!ids.size) return;
  // on to the entry after them, so that another dd removes that one
  let next = i;
  while (pane.items[next] && (next < i + n || ids.has(pane.items[next].dataset.id))) next++;
  vimSet(pane, pane.items[next] ? next : i - 1);
  try {
    for (const id of ids) await queueApi({ action: 'delete', id: +id }); // the device removes one at a time
  } catch (x) {
    notify(x.message);
  }
  pollQueue(true);
}
function vimView(dir) {
  const views = [
    ['#tabQueue', currentTab() === 'queue'],
    ['#tabLive', currentTab() === 'library' && isLive()],
    ['#tabLibrary', currentTab() === 'library' && !isLive()],
    ['#tidalBtn', currentTab() === 'tidal'],
    ['#radioBtn', currentTab() === 'radio'],
  ].filter(([id]) => !$(id).disabled);
  const cur = views.findIndex(([, on]) => on);
  const [id] = views[cur < 0 ? 0 : (cur + dir + views.length) % views.length];
  // back to the way of browsing that is still open: as it was left, not from the top
  if (id === (isLive() ? '#tabLive' : '#tabLibrary')) showTab('library');
  else $(id).click();
}
async function vimToPlaying() {
  if (currentTab() !== 'queue') {
    if (currentTab() !== 'library') showTab('library');
    await jumpToNowPlaying();
  }
  vim.col = -1;
  const pane = vimPane();
  const i = pane.items.findIndex((el) => el.classList.contains('playing'));
  if (i >= 0) vimSet(pane, i);
  if (currentTab() === 'queue') scrollToCurrentQueue();
}
function vimSearch() {
  const own = { tidal: '#tidalSearch', radio: '#radioSearch' }[currentTab()];
  if (!own && currentTab() !== 'library') showTab('library');
  vim.col = -1;
  const field = $(own || '#search');
  field.focus();
  field.select();
}
function vimSkip(action) {
  const b = btnFor(action);
  if (!b.classList.contains('nocap')) b.click();
}

// ---------- The keys ----------
const VIM_PLAYBACK = {
  p: () => togglePlayPause(),
  L: () => vimSkip('next'),
  H: () => vimSkip('previous'),
  '>': (n) => seekBy(10 * n),
  '<': (n) => seekBy(-10 * n),
  K: (n) => volumeBy(n),
  J: (n) => volumeBy(-n),
  m: () => toggleMute(),
};
const VIM_KEYS = {
  j: (n) => vimMove(1, n),
  k: (n) => vimMove(-1, n),
  h: (n) => vimSideways(-1, n),
  l: (n) => vimSideways(1, n),
  G: (n, given) => {
    const pane = vimPaneWith(given ? n : Infinity);
    if (pane) vimSet(pane, given ? n - 1 : pane.items.length - 1);
  },
  gg: (n) => {
    const pane = vimPaneWith(n);
    if (pane) vimSet(pane, n - 1);
  },
  gt: () => vimView(1),
  gT: () => vimView(-1),
  gp: () => vimToPlaying(),
  o: () => vimOpen(),
  Enter: () => vimOpen(),
  '-': () => vimUp(),
  '/': () => vimSearch(),
  a: () => vimEntry()?.querySelector('[data-qadd], [data-tadd], [data-radd]')?.click(),
  A: () => vimEntry()?.closest('.album')?.querySelector('[data-qadd-album]')?.click(),
  dd: (n) => vimDelete(n),
  '?': () => toggleShortcuts(),
};
// Fields you type in keep their keys; a slider or a checkbox needs no letters.
const vimTyping = (t) =>
  t.isContentEditable ||
  /^(textarea|select)$/i.test(t.tagName) ||
  (t.tagName === 'INPUT' && !/^(range|checkbox)$/.test(t.type)) ||
  !!t.closest?.('.picker');

// In the capture phase: a key used here must not reach the type-ahead of the columns and the other handlers.
document.addEventListener(
  'keydown',
  (e) => {
    if (!vim.on || e.isComposing) return;
    const k = e.key;
    if (['Shift', 'Control', 'Alt', 'AltGraph', 'Meta', 'CapsLock'].includes(k)) return; // on the way to G, gT, 3> ...
    const { count, pending } = vim;
    vim.count = vim.pending = '';
    if (vimTyping(e.target)) {
      if (k === 'Escape' && e.target.matches('#search, #tidalSearch, #radioSearch')) e.target.blur();
      return;
    }
    if (e.altKey || e.metaKey) return;
    const overview = !$('#keysModal').classList.contains('hidden');
    if (overview && k !== '?') return;
    if (['diagModal', 'metaModal', 'aboutModal', 'lightbox'].some((id) => !$('#' + id).classList.contains('hidden')))
      return;
    const n = Math.min(+count || 1, 9999);
    const take = () => {
      e.preventDefault();
      e.stopPropagation();
    };
    if (e.ctrlKey) {
      const half = { d: 1, u: -1 }[k.toLowerCase()];
      if (!half || e.shiftKey || isConcert()) return;
      take();
      for (let i = 0; i < Math.min(n, 100); i++) vimHalfPage(half);
      return;
    }
    if (k === 'Enter') {
      // a button reached with Tab is pressed
      if (isConcert() || e.target.matches('button:focus-visible, a:focus-visible')) return;
    } else if (k.length !== 1 || k === ' ') return;
    take();
    if (isConcert()) {
      concertWake(); // concert.js
      if (/\d/.test(k)) vim.count = count + k;
      else VIM_PLAYBACK[k]?.(n);
      return;
    }
    if (pending === 'f') return vimFind(k, n);
    if (!pending && (/[1-9]/.test(k) || (k === '0' && count))) {
      vim.count = count + k;
      return;
    }
    if (!pending && 'gdf'.includes(k)) {
      vim.pending = k;
      vim.count = count;
      return;
    }
    const keys = pending + k;
    if (keys === 'dd' && e.repeat) return; // a key held down must not empty the queue
    (VIM_KEYS[keys] || VIM_PLAYBACK[keys])?.(n, !!count);
  },
  true,
);
// Enter in a search field searches (its own handler), then the keys are for the list again. On keyup: the form is
// only sent while the field has the focus.
document.addEventListener('keyup', (e) => {
  if (vim.on && e.key === 'Enter' && e.target.matches?.('#search, #tidalSearch, #radioSearch')) e.target.blur();
});
setVim(vim.on);

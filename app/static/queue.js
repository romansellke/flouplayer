// The device queue (OpenHome Playlist): Queue tab, add/play, polling.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

// ---------- Device queue (OpenHome Playlist) ----------
const queue = {
  supported: false,
  active: false,
  token: null,
  entries: [],
  currentId: 0,
  state: '',
  repeat: false,
  shuffle: false,
};
const dev = () => $('#renderer').value;
async function queueApi(body) {
  return api(`/api/devices/${encodeURIComponent(dev())}/queue`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}
const queueItem = (t) => ({ uri: t.resources[0].uri, metadata: t.metadata });
function tracksOfAlbum(key) {
  return (state.view.groups[key] || []).filter((t) => t.resources?.[0]);
}
async function queueAdd(tracks, play = false, replace = false) {
  if (!dev() || isLocal()) return notify('The queue needs a Linn/OpenHome output device.');
  if (!tracks.length) return;
  try {
    await queueApi({ action: replace ? 'replace' : 'insert', items: tracks.map(queueItem), play });
    notify(
      replace
        ? `Playing ${tracks.length} track${tracks.length > 1 ? 's' : ''}`
        : `Added ${tracks.length} track${tracks.length > 1 ? 's' : ''} to the queue`,
    );
    pollQueue(true);
  } catch (e) {
    notify(e.message);
  }
}
$('#content').addEventListener('click', (e) => {
  const add = e.target.closest('[data-qadd]'),
    addA = e.target.closest('[data-qadd-album]'),
    playA = e.target.closest('[data-qplay-album]');
  if (add) {
    e.stopPropagation();
    const t = state.view.byId.get(add.dataset.qadd);
    if (t) queueAdd([t], !queue.entries.length || !queue.active);
  } else if (addA) {
    queueAdd(tracksOfAlbum(addA.dataset.qaddAlbum), !queue.entries.length || !queue.active);
  } else if (playA) {
    queueAdd(tracksOfAlbum(playA.dataset.qplayAlbum), true, true);
  }
});
// Everything currently listed (respects the column selection and search),
// in the order shown: album by album, tracks in album order.
// Double-click on a Linn/OpenHome device: the track's album goes into the device's own playlist
// and plays from that track. The device then plays on by itself -- gapless, and also when Flou
// Player is closed. Falls back to playing the single track if the queue can't be used.
const useDeviceQueue = () => !isLocal() && queue.supported;
async function playViaQueue(t) {
  const album = tracksOfAlbum(albumKey(t));
  const start = album.findIndex((x) => x.id === t.id);
  if (start < 0) return playItem(t);
  try {
    await queueApi({ action: 'replace', items: album.map(queueItem), start });
    pollQueue(true);
  } catch (e) {
    logErr(`Playing through the device queue failed (${e.message}); playing the single track instead.`);
    playItem(t);
  }
}
const shownTracks = () => state.currentPlaylist.filter((t) => t.resources?.[0]);
$('#qAddAll').onclick = () => queueAdd(shownTracks(), !queue.entries.length || !queue.active);
$('#qPlayAll').onclick = () => queueAdd(shownTracks(), true, true);
const fmtDurClock = (d) => {
  const n = parseClock(d || '');
  return n ? fmtClock(n) : '';
};
// The queue is the output device's own playlist, not a list kept by this app.
const QUEUE_HELP =
  'The queue is the playlist stored on the output device itself (OpenHome Playlist), ' +
  'so it only exists on Linn/OpenHome devices. The device plays it by itself: tracks keep playing in order ' +
  'even if Flou Player is closed, and other control apps (e.g. Linn app) see and change the same queue. ' +
  'Add tracks with + or + Queue, reorder, remove, shuffle and repeat here.';
// Albums (#112): consecutive entries of the same album are shown under one album row (cover, album, artist,
// length), as in the Linn app; a single track of an album stays a plain row. Switched with the "Albums" button;
// remembered (on by default).
let queueGrouped = true;
try {
  queueGrouped = localStorage.getItem('queue_grouped') !== '0';
} catch (e) {}
// Same album: the same name and the same album artist -- or, where the tags name none, the same cover
// (two "Greatest Hits" are different albums).
const sameAlbum = (a, b) =>
  !!a.album &&
  a.album === b.album &&
  (a.album_artist || b.album_artist ? a.album_artist === b.album_artist : (a.album_art || '') === (b.album_art || ''));
function queueGroups(entries) {
  const groups = [];
  entries.forEach((en, i) => {
    const g = groups[groups.length - 1];
    if (g && sameAlbum(g.entries[0], en)) g.entries.push(en);
    else groups.push({ start: i, entries: [en] });
  });
  return groups;
}
// The artist the album row names: the album artist, else the one artist of all its tracks.
function groupArtist(list) {
  if (list[0].album_artist) return list[0].album_artist;
  const artists = new Set(list.map((en) => en.artist).filter(Boolean));
  return artists.size === 1 ? [...artists][0] : artists.size ? 'Various Artists' : '';
}
function queueRow(en, pos, inGroup = null) {
  const cur = queue.active && en.id === queue.currentId;
  const n = cur ? '▶' : inGroup ? en.track_number || pos + 1 : pos + 1;
  const artist = inGroup ? (en.artist && en.artist !== inGroup.artist ? en.artist : '') : en.artist;
  return `<tr class="clickable${cur ? ' playing' : ''}${inGroup ? ' qin' : ''}" data-id="${en.id}"><td class="n">${esc(String(n))}</td><td class="qcover">${inGroup ? '' : `<div ${cover(en.album_art)}></div>`}</td><td class="title">${esc(en.title)}</td><td class="artist sub">${esc(artist)}</td><td class="sub">${inGroup ? '' : esc(en.album)}</td><td class="time">${esc(fmtDurClock(en.duration))}</td><td class="qx"><button type="button" data-qdel="${en.id}" title="Remove from queue" aria-label="Remove">×</button></td></tr>`;
}
function queueAlbumRow(list, artist) {
  const playing = queue.active && list.some((en) => en.id === queue.currentId),
    total = list.reduce((a, en) => a + parseClock(en.duration || ''), 0),
    ids = list.map((en) => en.id).join(','),
    info = [artist, `${list.length} tracks`].filter(Boolean).join(' · ');
  return `<tr class="qgroup${playing ? ' current' : ''}" data-first="${list[0].id}"><td class="n"></td><td class="qcover"><div ${cover(list[0].album_art)}></div></td><td class="qalbum" colspan="3"><b>${esc(list[0].album)}</b><span class="sub">${esc(info)}</span>${discogsLink(list[0].album, list[0].album_artist || artist)}</td><td class="time">${total ? esc(fmtClock(total)) : ''}</td><td class="qx"><button type="button" data-qdel-group="${ids}" title="Remove this album from the queue" aria-label="Remove album">×</button></td></tr>`;
}
let queueDrawn = '';
function renderQueue() {
  const usable = queue.supported && !isLocal();
  $('#tabQueue').disabled = !usable;
  $('#tabQueue').title =
    QUEUE_HELP +
    (usable ? '' : '\n\nNot available now: select a Linn/OpenHome output device (not "This computer") to use it.');
  if (!usable && currentTab() === 'queue') showTab('library');
  const n = queue.entries.length;
  $('#queueCount').textContent = n;
  $('#queueCount').classList.toggle('hidden', !n);
  $('#queueEmpty').classList.toggle('hidden', n > 0);
  $('#qShuffle').classList.toggle('on', queue.shuffle);
  $('#qRepeat').classList.toggle('on', queue.repeat);
  const total = queue.entries.reduce((a, en) => a + parseClock(en.duration || ''), 0);
  $('#queueInfo').textContent = n ? `${n} track${n > 1 ? 's' : ''}${total ? ' · ' + fmtLong(total) : ''}` : '';
  if (currentTab() !== 'queue') return;
  // The queue poll calls this every 2 seconds, nearly always with the same list: build the table (all rows,
  // with their covers) only when the list or the playing entry changed.
  const drawn = JSON.stringify([queue.active, queue.currentId, queue.entries, queueGrouped]);
  if (drawn === queueDrawn) return;
  queueDrawn = drawn;
  $('#qGroup').classList.toggle('on', queueGrouped);
  $('#qGroup').setAttribute('aria-pressed', String(queueGrouped));
  $('#queueList').innerHTML = (
    queueGrouped ? queueGroups(queue.entries) : queue.entries.map((en, i) => ({ start: i, entries: [en] }))
  )
    .map(({ start, entries: list }) => {
      if (list.length < 2) return queueRow(list[0], start);
      const artist = groupArtist(list);
      return queueAlbumRow(list, artist) + list.map((en, i) => queueRow(en, start + i, { artist })).join('');
    })
    .join('');
}
$('#qGroup').onclick = () => {
  queueGrouped = !queueGrouped;
  try {
    localStorage.setItem('queue_grouped', queueGrouped ? '' : '0');
  } catch (e) {}
  renderQueue();
};
const fmtLong = (sec) => {
  const h = Math.floor(sec / 3600),
    m = Math.floor((sec % 3600) / 60);
  return h ? `${h} h ${m} min` : `${m} min`;
};
// ---- Tabs: Library <-> Queue
const currentTab = () => document.querySelector('main').dataset.tab;
// Live and Library (header icons) are the two ways to browse (live vs. the cached scan); Queue is the icon next to them.
function drawTabs() {
  const name = currentTab(),
    lib = name === 'library',
    live = typeof isLive === 'function' && isLive();
  for (const [id, on] of [
    ['Live', lib && live],
    ['Library', lib && !live],
    ['Queue', name === 'queue'],
  ]) {
    $('#tab' + id).classList.toggle('active', on);
    $('#tab' + id).setAttribute('aria-pressed', String(on));
  }
}
function showTab(name) {
  if (name === 'queue' && $('#tabQueue').disabled) return;
  document.querySelector('main').dataset.tab = name;
  drawTabs();
  if (name === 'queue') {
    renderQueue();
    pollQueue(true);
    scrollToCurrentQueue(false);
  }
  for (const [id, view] of [
    ['#healthBtn', 'health'],
    ['#tidalBtn', 'tidal'],
    ['#radioBtn', 'radio'],
  ]) {
    $(id).classList.toggle('active', name === view);
    $(id).setAttribute('aria-pressed', String(name === view));
  }
  if (name === 'health') renderHealth();
  if (name === 'tidal') renderTidal();
  if (name === 'radio') renderRadio();
}
function scrollToCurrentQueue(smooth = true) {
  const row = document.querySelector('#queueList tr.playing');
  if (row) row.scrollIntoView({ block: 'center', behavior: smooth ? 'smooth' : 'auto' });
}
$('#tabLive').onclick = () => {
  setLibMode('live');
  showTab('library');
};
$('#tabLibrary').onclick = () => {
  setLibMode('cached');
  showTab('library');
};
$('#tabQueue').onclick = () => showTab('queue');
// The Health view is opened from the icon in the header (a toggle: click again to go back to the library).
$('#healthBtn').onclick = () => showTab(currentTab() === 'health' ? 'library' : 'health');
$('#qCurrent').onclick = () => scrollToCurrentQueue();
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'q') {
    e.preventDefault();
    showTab(currentTab() === 'queue' ? 'library' : 'queue');
  }
});
$('#queueList').addEventListener('click', async (e) => {
  const del = e.target.closest('[data-qdel]'),
    delGroup = e.target.closest('[data-qdel-group]');
  if (!del && !delGroup) return;
  // The device removes one entry at a time: an album is removed entry by entry.
  const ids = del ? [del.dataset.qdel] : delGroup.dataset.qdelGroup.split(',');
  try {
    for (const id of ids) await queueApi({ action: 'delete', id: +id });
  } catch (x) {
    notify(x.message);
  }
  pollQueue(true);
});
// Double-click: play this entry; on an album row, the album from its first track.
$('#queueList').addEventListener('dblclick', async (e) => {
  if (e.target.closest('button, a')) return;
  const tr = e.target.closest('tr[data-id], tr[data-first]');
  if (!tr) return;
  try {
    await queueApi({ action: 'seek', id: +(tr.dataset.id || tr.dataset.first) });
    pollQueue(true);
  } catch (x) {
    notify(x.message);
  }
});
$('#qClear').onclick = async () => {
  try {
    await queueApi({ action: 'clear' });
    pollQueue(true);
  } catch (x) {
    notify(x.message);
  }
};
$('#qShuffle').onclick = async () => {
  try {
    await queueApi({ action: 'shuffle', value: !queue.shuffle });
    pollQueue(true);
  } catch (x) {
    notify(x.message);
  }
};
$('#qRepeat').onclick = async () => {
  try {
    await queueApi({ action: 'repeat', value: !queue.repeat });
    pollQueue(true);
  } catch (x) {
    notify(x.message);
  }
};
let queueBusy = false;
// Playback started from the device queue (▶ Play all, + Queue ...) never goes through playItem:
// find the library track by its URI so the ▶ marker and the Now Playing button work too.
// The lookup walks the whole library, so its answer is kept per URI until the list shown or the library changes
// (the queue poll asks every 2 seconds, nearly always about the same track).
let queueSync = { uri: '', view: null, tracks: null, live: 0, t: null };
function syncNowPlayingFromQueue(cur) {
  if (!cur.uri) return;
  if (
    queueSync.uri !== cur.uri ||
    queueSync.view !== state.view ||
    queueSync.tracks !== state.tracks ||
    queueSync.live !== liveSeen.byUri.size
  ) {
    const hit = (t) => t.resources?.some((r) => r.uri === cur.uri);
    const t =
      [...state.view.byId.values()].find(hit) || state.tracks.find(hit) || liveSeen.byUri.get(cur.uri)?.t || null;
    queueSync = { uri: cur.uri, view: state.view, tracks: state.tracks, live: liveSeen.byUri.size, t };
  }
  const t = queueSync.t;
  if (!t || t.id === state.nowPlayingId) return;
  const prev = state.nowPlayingId;
  state.nowPlayingId = t.id;
  $('#jumpNowPlaying').disabled = false;
  markNowPlaying(prev, t.id);
}
const QUEUE_MAX_MISSES = 3;
let queueMisses = 0; // polls in a row that failed without the device saying it has no queue
// A read asked for while one is under way (after a button, or a device event) must not get lost: it runs right
// after, so the display shows the state after the change instead of waiting for the next poll.
let queueAgain = null;
async function pollQueue(force = false) {
  if (!dev() || isLocal()) {
    queue.supported = false;
    queue.active = false;
    renderQueue();
    return;
  }
  if (queueBusy) {
    queueAgain = { force: force || !!queueAgain?.force };
    return;
  }
  queueBusy = true;
  const asked = dev();
  try {
    const r = await api(
      `/api/devices/${encodeURIComponent(dev())}/queue` +
        (!force && queue.token != null ? `?token=${encodeURIComponent(queue.token)}` : ''),
    );
    if (dev() !== asked) return; // another device was chosen meanwhile: this answer is about the old one
    queue.supported = true;
    queueMisses = 0;
    queue.active = r.active;
    queue.token = r.token;
    queue.currentId = r.current_id;
    queue.state = r.state || '';
    queue.repeat = !!r.repeat;
    queue.shuffle = !!r.shuffle;
    reportSourceFromQueue(r.source);
    if (r.entries) queue.entries = r.entries;
    renderQueue();
    const cur = queue.entries.find((en) => en.id === queue.currentId);
    if (queue.active && cur) {
      $('#playing').textContent = cur.title;
      setNowSub(cur.artist, cur.album, cur.album_artist);
      setNowCover(cur.album_art);
      syncNowPlayingFromQueue(cur);
      if (r.duration) setProgress(r.seconds, r.duration, queue.state === 'Playing');
      else clearProgress();
    } else if (queue.active) {
      // Empty queue (or no current track): nothing is playing, so stop the clock.
      clearProgress();
    }
  } catch (e) {
    // "No playlist on this device" (400) or "device not found" (404) is an answer: there is no queue.
    // Anything else (the device didn't answer this once, a network hiccup) is not: the queue stays as it is,
    // and only after QUEUE_MAX_MISSES in a row it counts as gone.
    if (dev() !== asked) return;
    const gone = e.status === 400 || e.status === 404;
    if (!gone && queue.supported && ++queueMisses < QUEUE_MAX_MISSES) return;
    queueMisses = 0;
    queue.supported = false;
    queue.active = false;
    queue.entries = [];
    queue.token = null;
    renderQueue();
    if (!isLocal()) prog.playing = false;
  } finally {
    queueBusy = false;
    if (queueAgain) {
      const again = queueAgain;
      queueAgain = null;
      pollQueue(again.force);
    }
  }
}
$('#renderer').addEventListener('change', () => {
  // another device: nothing is known about its queue yet
  queue.supported = false;
  queue.active = false;
  queueMisses = 0;
  queue.token = null;
  queue.entries = [];
  pollQueue(true);
});
poll(() => pollQueue(), 2000, 2);

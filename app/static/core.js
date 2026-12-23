// Shared setup: state, the diagnostics log, the API helper and small helpers used by every other file.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

const $ = (s) => document.querySelector(s);
const state = {
  devices: [],
  tracks: [],
  filters: { album_artist: '', artist: '', album: '', year: '' },
  nowPlayingId: null,
  currentPlaylist: [],
};
const FACET_ORDER = ['album_artist', 'artist', 'album', 'year'];
// The album list is rendered in chunks as you scroll, so even the whole
// unfiltered library can be shown without making the window sluggish.
const ALBUM_CHUNK = 40;
const LOCAL_RENDERER_ID = '__local__';

// ---------- Background polling ----------
// poll(fn, ms) runs fn every `ms`, the next run only once the previous answer is in (a slow device never gets a
// pile of overlapping requests), and `hiddenFactor` times slower while the window is hidden (minimized, another
// workspace): the music plays on, but nobody looks at the display. When the window comes back every poll runs
// at once, so the display is current. A poll is never doubled: kick() while one runs just lets that one finish.
// stop() ends a poll (no timer left at all), start() runs it again at once; {on:false} creates it stopped.
const pollers = [];
function poll(fn, ms, hiddenFactor = 4, { on = true } = {}) {
  const p = { timer: null, busy: false, on };
  p.kick = async () => {
    clearTimeout(p.timer);
    p.timer = null;
    if (p.busy || !p.on) return; // the running one schedules the next
    p.busy = true;
    try {
      await fn();
    } catch (e) {
    } finally {
      p.busy = false;
    }
    if (p.on) p.timer = setTimeout(p.kick, document.hidden ? ms * hiddenFactor : ms);
  };
  p.stop = () => {
    p.on = false;
    clearTimeout(p.timer);
    p.timer = null;
  };
  p.start = () => {
    p.on = true;
    p.kick();
  };
  if (on) p.timer = setTimeout(p.kick, ms);
  pollers.push(p);
  return p;
}
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) pollers.forEach((p) => p.kick());
});

// ---------- Diagnostics log ----------
// Keeps the last LOG_MAX entries (timestamp, level, text) instead of only
// the latest message; the Diagnostics dialog shows them, can copy a
// complete report, and a badge counts errors that arrived unseen.
const LOG_MAX = 300;
const logEntries = [];
let logUnseenErrors = 0;
function log(x, level = 'info') {
  const msg = typeof x === 'string' ? x : JSON.stringify(x, null, 2);
  logEntries.push({ t: new Date(), level, msg });
  if (logEntries.length > LOG_MAX) logEntries.shift();
  if (level === 'error' && $('#diagModal').classList.contains('hidden')) logUnseenErrors++;
  drawDiagBadge();
  if (!$('#diagModal').classList.contains('hidden')) drawDiag();
}
const logErr = (x) => log(x, 'error');
const hhmmss = (d) => d.toTimeString().slice(0, 8);
function drawDiagBadge() {
  const b = $('#diagBadge');
  if (!b) return;
  b.textContent = logUnseenErrors;
  b.classList.toggle('hidden', !logUnseenErrors);
}
function drawDiag() {
  const errOnly = $('#diagErrOnly').checked;
  const rows = logEntries.filter((e) => !errOnly || e.level === 'error');
  $('#diagList').innerHTML = rows.length
    ? rows
        .map(
          (e) =>
            `<li class="${e.level}"><time>${hhmmss(e.t)}</time><span class="lv">${e.level}</span><span class="msg">${esc(e.msg)}</span></li>`,
        )
        .join('')
    : '<li class="empty">Nothing logged yet.</li>';
  const l = $('#diagList');
  l.scrollTop = l.scrollHeight;
}
$('#diagBtn').onclick = () => {
  logUnseenErrors = 0;
  drawDiagBadge();
  $('#diagModal').classList.remove('hidden');
  drawDiag();
};
$('#diagClose').onclick = () => $('#diagModal').classList.add('hidden');
$('#diagModal').addEventListener('click', (e) => {
  if (e.target === $('#diagModal')) $('#diagModal').classList.add('hidden');
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('#diagModal').classList.add('hidden');
});
$('#diagClear').onclick = () => {
  logEntries.length = 0;
  logUnseenErrors = 0;
  drawDiagBadge();
  drawDiag();
};
$('#diagErrOnly').onchange = drawDiag;
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) {}
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch (e) {}
  ta.remove();
  return ok;
}
async function buildReport() {
  const lines = [];
  try {
    const a = await api('/api/app/about');
    lines.push(
      `Flou Player ${a.version} (build ${a.build}${a.source?.describe ? ', ' + a.source.describe : ''})`,
      `Python ${a.python} on ${a.platform}`,
      'Dependencies: ' +
        Object.entries(a.dependencies)
          .map(([k, v]) => `${k} ${v}`)
          .join(', '),
    );
  } catch (e) {
    lines.push('(about info unavailable: ' + e.message + ')');
  }
  const d = dev();
  if (d && !isLocal()) {
    try {
      const x = await api(`/api/devices/${encodeURIComponent(d)}/services`);
      lines.push(
        '',
        `Output device: ${x.name} (${x.model || '?'})` +
          (x.friendly_name && x.friendly_name !== x.name ? ` -- UPnP name: ${x.friendly_name}` : ''),
      );
      const fw = await firmwareLine(d),
        mk = await makerLine(d);
      if (fw) lines.push(fw);
      if (mk) lines.push(mk);
      (x.peers || []).forEach((p) =>
        lines.push(`  ${p.name} @ ${p.location}`, ...p.service_types.map((t) => '    ' + t)),
      );
    } catch (e) {
      lines.push('(device info unavailable: ' + e.message + ')');
    }
  }
  lines.push('', 'Log:', ...logEntries.map((e) => `${hhmmss(e.t)} ${e.level.toUpperCase()} ${e.msg}`));
  return lines.join('\n');
}
$('#diagCopy').onclick = async () => {
  const ok = await copyText(await buildReport());
  showToast(ok ? 'Report copied to the clipboard' : 'Could not copy -- please select the log text manually');
};
$('#diagDevice').onclick = async () => {
  const d = dev();
  if (!d || isLocal()) return log('Select an output device first.', 'warn');
  try {
    const x = await api(`/api/devices/${encodeURIComponent(d)}/services`);
    const fw = await firmwareLine(d),
      mk = await makerLine(d);
    log(
      `Output device: ${x.name}` +
        (x.friendly_name && x.friendly_name !== x.name ? ` (UPnP name: ${x.friendly_name})` : '') +
        '\n' +
        (fw ? fw + '\n' : '') +
        (mk ? mk + '\n' : '') +
        (x.peers || [])
          .map((p) => `${p.name} @ ${p.location}\n` + p.service_types.map((t) => '  ' + t).join('\n'))
          .join('\n'),
    );
  } catch (e) {
    logErr(e.message);
  }
};

async function api(url, opt) {
  let r;
  try {
    r = await fetch(url, opt);
  } catch (e) {
    if (e.name === 'AbortError') throw e;
    throw Error('Lost connection to the Flou Player background service -- please restart Flou Player.', { cause: e });
  }
  // A crash in the backend answers with plain text ("Internal Server Error"), not JSON: report that, not a JSON parse error.
  const text = await r.text();
  let j;
  try {
    j = JSON.parse(text);
  } catch (e) {
    throw Error(
      `The background service answered ${[r.status, r.statusText].filter(Boolean).join(' ')}: ${text.trim().slice(0, 200) || '(empty)'} (${url})`,
      { cause: e },
    );
  }
  if (!r.ok) {
    const d = j?.detail; // a string, or FastAPI's list of validation errors
    const err = Error(
      typeof d === 'string'
        ? d
        : Array.isArray(d)
          ? d.map((x) => x?.msg || JSON.stringify(x)).join('; ')
          : `${r.status} ${r.statusText}`,
    );
    err.status = r.status; // lets a caller tell "the device can't do this" (4xx) from "didn't answer this time" (502)
    throw err;
  }
  return j;
}
function isLocal() {
  return $('#renderer').value === LOCAL_RENDERER_ID;
}

// "Name · Model", but only the name where it already holds the model: a Linn device calls itself "Linn Majik DSM",
// model "Majik DSM" -- shown as the Linn app does, not as "Linn Majik DSM · Majik DSM".
function deviceLabel(d) {
  const name = d.name || '',
    model = (d.model || '').trim();
  return model && !name.toLowerCase().includes(model.toLowerCase()) ? `${name} · ${model}` : name;
}
function deviceOption(d) {
  return `<option value="${esc(d.id)}" data-icon="${esc(d.icon || '')}">${esc(deviceLabel(d))}</option>`;
}
// Filling a device list again (a new search) keeps the device that is selected, if it is still there, without a
// 'change' event: nothing changed, so the open folder, the queue and the device readings stay as they are.
function fillDeviceSelect(sel, html) {
  const chosen = sel.value;
  sel.innerHTML = html;
  if (chosen && [...sel.options].some((o) => o.value === chosen)) sel.value = chosen;
}
function populateRendererSelect(devs) {
  fillDeviceSelect(
    $('#renderer'),
    '<option value="">Select output device</option>' +
      `<option value="${LOCAL_RENDERER_ID}" data-icon="${ICON_LOCAL}">This computer (local speakers)</option>` +
      devs.map(deviceOption).join(''),
  );
  rendererPicker.refresh();
  drawDevChip(); // devices.js
}
function populateServerSelect(devs) {
  fillDeviceSelect($('#server'), '<option value="">Select media server</option>' + devs.map(deviceOption).join(''));
  serverPicker.refresh();
  drawDevChip(); // devices.js
}

// Fills in derived fields once per loaded track:
// - year: plain YYYY pulled out of whatever date string the server sent.
// - trims artist/album_artist/album/genre: some taggers leave stray
//   leading/trailing whitespace, which otherwise creates duplicate-looking
//   entries that only differ by an invisible space.
// No computed fallback for album_artist: the column browser shows and
// filters strictly on the tag as delivered by the server, nothing more.
// (iTunes' "infer from Artist" behaviour happens once at library import,
// permanently rewriting its own stored value -- not on every read/filter
// in the browser. MinimServer streams the file tags live and does no such
// import step, so replicating that here would just be guessing on top of
// someone else's data.) If album_artist isn't tagged, the track simply
// doesn't appear under any Album Artist entry, like any other empty field.
// A track can have several artists, album artists and genres (#127): the server sends each as a list ("artists",
// "album_artists", "genres"), and "artist", "album_artist" and "genre" are those lists in one line for showing.
// Libraries scanned by older versions, the queue and TIDAL have only the one line.
function tagList(t, listKey, lineKey) {
  const list = Array.isArray(t[listKey]) ? t[listKey] : t[lineKey] ? [t[lineKey]] : [];
  return [...new Set(list.map((a) => String(a || '').trim()).filter(Boolean))];
}
function artistList(t) {
  return tagList(t, 'artists', 'artist');
}
function albumArtistList(t) {
  return tagList(t, 'album_artists', 'album_artist');
}
// The values a track has for a column of the browser: for Artist and Album Artist one per name (a track is listed
// under each of them), otherwise its one tag.
function facetValues(t, key) {
  if (key === 'artist') return t.artists || artistList(t);
  if (key === 'album_artist') return t.album_artists || albumArtistList(t);
  return [t[key] || ''];
}
// Does the track pass the browser's selection (an empty one passes everything)?
function facetMatch(t, key, value) {
  return !value || facetValues(t, key).includes(value);
}
function enrichTracks(tracks) {
  tracks.forEach((t) => {
    t.year = (t.date || '').match(/\d{4}/)?.[0] || '';
    t.artist = (t.artist || '').trim();
    t.artists = artistList(t);
    t.album = (t.album || '').trim();
    t.genre = (t.genre || '').trim();
    t.album_artist = (t.album_artist || '').trim();
    t.album_artists = albumArtistList(t);
    t.quality = qualityClass(t);
  });
  return tracks;
}

// Audio quality of a track's first (= original) resource, for the quality filter:
//   'lossy'  MP3, AAC, Ogg/Opus, WMA ...      'cd'  lossless, up to 16 bit and 48 kHz
//   'hires'  lossless above 16 bit or 48 kHz  ''    can't tell (shown only under "All qualities")
const LOSSY_MIME = /^audio\/(mpeg|mp3|x-mp3|mpeg3|aac|x-aac|ogg|x-ogg|opus|vorbis|x-vorbis|x-ms-wma)\b/;
function qualityClass(t) {
  const res = t.resources?.[0];
  if (!res) return '';
  const mime = ((res.protocol || '').split(':')[2] || '').trim().toLowerCase();
  const rate = parseInt(res.sample_rate) || 0,
    bits = parseInt(res.bits_per_sample) || 0;
  if (LOSSY_MIME.test(mime)) return 'lossy';
  if (/^audio\/(mp4|x-m4a|m4a)\b/.test(mime) && !bits) return 'lossy'; // AAC; ALAC states its bit depth
  if (bits > 16 || rate > 48000) return 'hires';
  if (bits || rate || /^audio\/(x-)?(flac|wav|wave|aiff|dsf|dff)/.test(mime)) return 'cd';
  return '';
}
// Does the track pass the quality dropdown? ('lossless' = cd + hires)
function qualityMatch(t) {
  const f = $('#qualityFilter').value;
  return !f || (f === 'lossless' ? t.quality === 'cd' || t.quality === 'hires' : t.quality === f);
}

// Guidance messages need to be impossible to miss -- the Diagnostics dialog
// is closed by default, so a plain log() alone can look like nothing
// happened at all. notify() logs AND shows a brief on-screen toast.
let toastTimer;
function showToast(msg) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add('hidden'), Math.max(3200, msg.length * 55));
}
function notify(msg) {
  log(msg, 'warn');
  showToast(msg);
}

// Double-click on a row of a list: run(row). Two clicks on the same row count, whether or not the system reports
// them as a double-click: that depends on the desktop's settings and on the mouse not moving, and a double-click it
// doesn't report was simply lost. The browser's own dblclick still counts (a longer interval set on the desktop).
const DOUBLE_CLICK_MS = 600;
function onRowDoubleClick(list, rows, run) {
  let first = null, // the click that may become a double-click: {key, at}
    done = false; // the last click already ran it: the dblclick that follows is the same one
  const rowOf = (e) => (e.target.closest('button, a') ? null : e.target.closest(rows));
  // by its data, not the element: the list may be drawn again between the clicks
  const keyOf = (row) => JSON.stringify(row.dataset);
  list.addEventListener('click', (e) => {
    const row = rowOf(e);
    done = !!row && !!first && first.key === keyOf(row) && e.timeStamp - first.at <= DOUBLE_CLICK_MS;
    first = row && !done ? { key: keyOf(row), at: e.timeStamp } : null;
    if (done) run(row);
  });
  list.addEventListener('dblclick', (e) => {
    const row = rowOf(e);
    if (row && !done) run(row);
    done = false;
    first = null;
  });
  // Opened with the keyboard (vim.js).
  list.addEventListener('rowopen', (e) => {
    const row = rowOf(e);
    if (row) run(row);
  });
}

// Dims the transport controls and hints in the display when playback
// can't actually do anything yet (no output device chosen) -- so it's
// visible up front instead of only failing silently on double-click.
function updateReadyState() {
  const ready = !!$('#renderer').value;
  document
    .querySelectorAll('.transport button, .transport input[type=range]')
    .forEach((el) => el.classList.toggle('disabled', !ready));
  if (!state.nowPlayingId)
    setNowSub(ready ? 'Local Music Control' : 'Choose an output device (bottom left) to play', '');
}

// Busy state for buttons: a spinner and new label, same width (no
// layout jump), no focus ring left behind; the button ignores clicks meanwhile.
function setBusy(btn, on, label) {
  if (on) {
    btn._label = btn.textContent;
    btn.style.minWidth = btn.offsetWidth + 'px';
    btn.innerHTML = `<span class="spinner" aria-hidden="true"></span>${esc(label)}`;
    btn.classList.add('busy');
    btn.setAttribute('aria-busy', 'true');
    btn.blur();
  } else {
    btn.textContent = btn._label ?? btn.textContent;
    btn.style.minWidth = '';
    btn.classList.remove('busy');
    btn.removeAttribute('aria-busy');
  }
}

// ---------- Discogs: look an album up ----------
// A Discogs search for the album: its (album) artist and its title, without edition notes like "(Remastered 2011)"
// or "[Deluxe Edition]" that Discogs titles don't carry, and without the artist for a compilation ("Various
// Artists"). Discogs ranks the album itself first. The link opens in the browser (target=_blank: the window hands
// it on), so the app itself sends nothing to Discogs.
const DISCOGS_SEARCH = 'https://www.discogs.com/search/?type=all&q=';
const EDITION_NOTE =
  /\s*[([][^)\]]*\b(remaster(ed)?|deluxe|edition|expanded|anniversary|bonus|reissue|remix(ed)?|mono|stereo|version)\b[^)\]]*[)\]]/gi;
const VARIOUS = /^(various( artists)?|va|v\.a\.|verschiedene( interpreten)?|diverse( interpreten)?)$/i;
function discogsUrl(album, artist) {
  const title = (album || '').replace(EDITION_NOTE, '').replace(/\s+/g, ' ').trim();
  if (!title || /^unknown album$/i.test(title)) return '';
  const who = VARIOUS.test((artist || '').trim()) ? '' : (artist || '').trim();
  return DISCOGS_SEARCH + encodeURIComponent([who, title].filter(Boolean).join(' '));
}
const DISCOGS_ICON =
  '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="currentColor" stroke-width="1.300"/><circle cx="8" cy="8" r="2.100" fill="none" stroke="currentColor" stroke-width="1.300"/><circle cx="8" cy="8" r=".6" fill="currentColor"/></svg>';
// The link with the record icon, or '' where there is nothing to look up.
function discogsLink(album, artist) {
  const url = discogsUrl(album, artist);
  return url
    ? `<a class="discogs" href="${esc(url)}" target="_blank" rel="noopener noreferrer" title="Look this album up on Discogs" aria-label="Look this album up on Discogs">${DISCOGS_ICON}</a>`
    : '';
}
// The line under the title in the header (artist · album), and the Discogs link beside it for the album.
function setNowSub(artist, album, albumArtist = '') {
  $('#playingSub').textContent = [artist, album].filter(Boolean).join(' · ');
  const url = discogsUrl(album, albumArtist || artist);
  if (url) $('#npDiscogs').href = url;
  $('#playingSub').parentElement.classList.toggle('haslink', !!url);
}

// Albums are told apart by name AND album artist, so e.g. several
// "Greatest Hits" by different artists don't merge into one.
// The disc of a track in an album of several (0: unknown), and the order of an album's tracks: disc, then number.
// Tracks without a number keep their place (the sort is stable).
const discOf = (t) => parseInt(t.disc_number) || 0;
const byDisc = (a, b) => discOf(a) - discOf(b);
const byTrack = (a, b) => byDisc(a, b) || (parseInt(a.track_number) || 0) - (parseInt(b.track_number) || 0);
const hasDiscs = (ts) => new Set(ts.map(discOf).filter(Boolean)).size > 1;
function albumKey(t) {
  return (t.album || 'Unknown Album') + '\u0001' + (t.album_artist || '');
}

function esc(v = '') {
  return String(v).replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
}
// A URL inside a CSS url('...'): quotes, brackets, backslashes and whitespace are percent-encoded, so a cover or
// logo address (radio logos come from a public directory) can never end the string and add CSS of its own.
// esc() alone doesn't do that: the browser turns &#39; back into ' before it reads the style.
function cssUrl(uri) {
  return String(uri).replace(/['"\\()\s]/g, (c) => '%' + c.charCodeAt(0).toString(16).padStart(2, '0'));
}
// data-art marks a cover that has an image (the CSS for covers in their original shape, #125, needs it).
function cover(uri) {
  return uri ? `style="background-image:url('${esc(cssUrl(uri))}')" data-art` : '';
}

// ---------- Interface zoom ----------
// The whole page can be scaled (Ctrl/⌘ + / - / 0, remembered), for screens where the desktop's own scaling
// doesn't reach the app window and everything looks tiny (for example HiDPI under GNOME).
// html{zoom} scales the layout; the CSS compensates viewport units with var(--z).
const ZOOM_STEPS = [0.75, 0.9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3];
function loadZoom() {
  try {
    const z = parseFloat(localStorage.getItem('flou_zoom'));
    return ZOOM_STEPS.includes(z) ? z : 1;
  } catch (e) {
    return 1;
  }
}
let uiZoom = 1;
function setZoom(z, { save = true, toast = false } = {}) {
  uiZoom = z;
  document.documentElement.style.setProperty('--z', z);
  document.documentElement.style.zoom = z === 1 ? '' : z;
  if (save)
    try {
      localStorage.setItem('flou_zoom', z);
    } catch (e) {}
  if (toast) showToast(`Zoom ${Math.round(z * 100)}%`);
}
function stepZoom(dir) {
  // dir: +1 / -1; 0 resets
  const i = ZOOM_STEPS.indexOf(uiZoom);
  setZoom(dir === 0 ? 1 : ZOOM_STEPS[Math.max(0, Math.min(ZOOM_STEPS.length - 1, i + dir))], { toast: true });
}
setZoom(loadZoom(), { save: false });

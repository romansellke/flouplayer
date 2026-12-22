// Dialogs and overlays: metadata inspector (right-click), About, cover size and shape and the full-size cover.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

// ---------- Metadata inspector (right-click a track or an album) ----------
function showMetadata(title, text) {
  $('#metaTitle').textContent = title;
  $('#metaBody').textContent = text;
  $('#metaModal').classList.remove('hidden');
}
$('#metaClose').onclick = () => $('#metaModal').classList.add('hidden');
$('#metaModal').onclick = (e) => {
  if (e.target.id === 'metaModal') $('#metaModal').classList.add('hidden');
};
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('#metaModal').classList.add('hidden');
});

function formatTrackMeta(t) {
  const r = t.resources[0] || {};
  return [
    `Title: ${t.title}`,
    `Artist: ${t.artist || '(not set)'}`,
    `Album Artist (tag): ${t.album_artist || '(not set)'}`,
    `Album: ${t.album || '(not set)'}`,
    `Genre: ${t.genre || '(not set)'}`,
    `Date: ${t.date || '(not set)'}`,
    `Track #: ${t.track_number || '(not set)'}`,
    `Disc #: ${t.disc_number || '(not set)'}`,
    `Object class: ${t.class || '(not set)'}`,
    `Album art URI: ${t.album_art || '(not set)'}`,
    '',
    `Playback URI: ${r.uri || ''}`,
    `Protocol info: ${r.protocol || ''}`,
    `Duration: ${r.duration || '(not set)'}`,
    `Sample rate: ${r.sample_rate || '(not set)'}`,
    `Bits per sample: ${r.bits_per_sample || '(not set)'}`,
    `Bitrate (bytes/s): ${r.bitrate || '(not set)'}`,
    '',
    '--- Raw DIDL-Lite XML from the server ---',
    t.metadata || '(none)',
  ].join('\n');
}
function formatAlbumMeta(albumName, ts) {
  const lines = [`Album: ${albumName}`, `Tracks: ${ts.length}`, ''];
  ts.forEach((t) => {
    lines.push(`#${t.track_number || '?'}  ${t.title}`);
    lines.push(`    Artist: ${t.artist || '(not set)'}    Album Artist (tag): ${t.album_artist || '(not set)'}`);
    lines.push(`    Genre: ${t.genre || '(not set)'}    Date: ${t.date || '(not set)'}`);
  });
  return lines.join('\n');
}
function qualityLabel(res) {
  if (!res) return '';
  const parts = [];
  if (res.sample_rate) parts.push(`${(parseInt(res.sample_rate) / 1000).toFixed(1)}kHz`);
  if (res.bits_per_sample) parts.push(`${esc(res.bits_per_sample)}bit`);
  if (!parts.length && res.bitrate) parts.push(`${Math.round((parseInt(res.bitrate) * 8) / 1000)}kbps`);
  return parts.join('/');
}
function bitrateLabel(res) {
  if (!res || !res.bitrate) return '';
  return `${Math.round((parseInt(res.bitrate) * 8) / 1000)}kbps`;
}

// ---------- About ----------
$('#aboutBtn').onclick = async () => {
  $('#aboutModal').classList.remove('hidden');
  try {
    const a = await api('/api/app/about');
    $('#aboutVersion').textContent = `Version ${a.version}`;
    const src = a.source || {};
    const rows = [
      ['Build', a.build],
      ...(src.describe ? [['Source', [src.describe, src.date].filter(Boolean).join(' · ')]] : []),
      ['License', a.license],
      ['Python', a.python],
      ['System', a.platform],
      ...Object.entries(a.dependencies).map(([k, v]) => [k, v]),
    ];
    $('#aboutTable').innerHTML = rows.map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('');
    $('#aboutRepo').textContent = a.repo;
    $('#aboutRepo').href = a.repo;
    $('#aboutChangelog').href = a.changelog;
  } catch (e) {
    $('#aboutVersion').textContent = e.message;
  }
};
$('#aboutClose').onclick = () => $('#aboutModal').classList.add('hidden');
$('#aboutModal').addEventListener('click', (e) => {
  if (e.target === $('#aboutModal')) $('#aboutModal').classList.add('hidden');
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('#aboutModal').classList.add('hidden');
});

// ---------- Cover size and shape + full-size cover view ----------
function applyCoverSize(px) {
  const c = $('#content');
  c.style.setProperty('--cover', px + 'px');
  c.classList.toggle('bigcovers', px >= 140);
}
(function () {
  let v = 88;
  try {
    v = +localStorage.getItem('flou_cover_size') || 88;
  } catch (e) {}
  $('#coverSize').value = v;
  applyCoverSize(v);
})();
$('#coverSize').oninput = (e) => {
  const v = +e.target.value;
  applyCoverSize(v);
  try {
    localStorage.setItem('flou_cover_size', v);
  } catch (x) {}
};
// Covers in their original shape (#125): a cover that isn't square is shown whole, with room beside or above
// it, instead of filling the square and being cut off at the edges. Off by default, kept in this browser.
function applyCoverShape(original) {
  if (original) document.documentElement.dataset.covers = 'original';
  else delete document.documentElement.dataset.covers;
  $('#coverShapeToggle').checked = original;
  $('#coverCenterToggle').disabled = !original;
  $('#coverCenterToggle').closest('label').classList.toggle('off', !original);
}
// ... and where in its square (#125): next to its title by default, or in the middle (kept in this browser, and
// kept while the original shape is off, so switching that on again brings back the choice made before).
function applyCoverAlign(centered) {
  if (centered) document.documentElement.dataset.coverAlign = 'center';
  else delete document.documentElement.dataset.coverAlign;
  $('#coverCenterToggle').checked = centered;
}
(function () {
  let on = false,
    centered = false;
  try {
    on = localStorage.getItem('flou_cover_shape') === 'original';
    centered = localStorage.getItem('flou_cover_align') === 'center';
  } catch (e) {}
  applyCoverShape(on);
  applyCoverAlign(centered);
})();
$('#coverShapeToggle').addEventListener('change', (e) => {
  applyCoverShape(e.target.checked);
  try {
    if (e.target.checked) localStorage.setItem('flou_cover_shape', 'original');
    else localStorage.removeItem('flou_cover_shape');
  } catch (x) {}
});
$('#coverCenterToggle').addEventListener('change', (e) => {
  applyCoverAlign(e.target.checked);
  try {
    if (e.target.checked) localStorage.setItem('flou_cover_align', 'center');
    else localStorage.removeItem('flou_cover_align');
  } catch (x) {}
});
// Artist header (#126): in Live browsing, a folder with a picture of its own gets a header with the picture and its
// name (see liveHeader in live.js). Off by default, kept in this browser.
function artistHeaderOn() {
  try {
    return localStorage.getItem('flou_artist_header') === '1';
  } catch (e) {
    return false;
  }
}
$('#artistHeaderToggle').checked = artistHeaderOn();
$('#artistHeaderToggle').addEventListener('change', (e) => {
  try {
    if (e.target.checked) localStorage.setItem('flou_artist_header', '1');
    else localStorage.removeItem('flou_artist_header');
  } catch (x) {}
  if (isLive()) renderLive(); // live.js
});
// Position bar: the times as large light figures over a thin line by default; the option brings back the dot-matrix
// digits and the bar in blocks (see drawProgress in playback.js). Kept in this browser.
function applyPixelClock(on) {
  if (on) document.documentElement.dataset.clock = 'pixel';
  else delete document.documentElement.dataset.clock;
  $('#pixelClockToggle').checked = on;
  if (typeof drawProgress === 'function') drawProgress(); // playback.js, loaded later
}
(function () {
  let on = false;
  try {
    on = localStorage.getItem('flou_clock') === 'pixel';
  } catch (e) {}
  applyPixelClock(on);
})();
$('#pixelClockToggle').addEventListener('change', (e) => {
  applyPixelClock(e.target.checked);
  try {
    if (e.target.checked) localStorage.setItem('flou_clock', 'pixel');
    else localStorage.removeItem('flou_clock');
  } catch (x) {}
});
function openCover(el, caption) {
  const m = /url\(["']?(.*?)["']?\)/.exec(el.style.backgroundImage || '');
  if (!m) return;
  const lb = $('#lightbox');
  lb.querySelector('img').src = m[1];
  lb.querySelector('span').textContent = caption || '';
  lb.classList.remove('hidden');
}
$('#lightbox').onclick = () => $('#lightbox').classList.add('hidden');
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') $('#lightbox').classList.add('hidden');
});
$('#content').addEventListener('click', (e) => {
  const cv = e.target.closest('.cover');
  if (!cv || cv.closest('.livecard')) return;
  const al = cv.closest('.album');
  const ts = al && state.view.groups[al.dataset.album];
  const head = cv.closest('.livehead'); // the artist header's picture: its name as the caption
  openCover(
    cv,
    ts ? `${ts[0].album || 'Unknown Album'} · ${ts[0].album_artist || ''}` : head ? head.dataset.name || '' : '',
  );
});
$('#npCover').onclick = () =>
  openCover($('#npCover'), `${$('#playing').textContent} · ${$('#playingSub').textContent}`);
// The cover thumbnail in the title display: hidden while there is no cover.
function setNowCover(uri) {
  const c = $('#npCover');
  c.style.backgroundImage = uri ? `url('${cssUrl(uri)}')` : '';
  c.classList.toggle('hidden', !uri);
}

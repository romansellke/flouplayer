// OpenHome device controls: mute, standby, source, pins, stream quality, capabilities, firmware.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

// ---------- Device extras (OpenHome): mute, source, pins, stream quality ----------
// All of these only exist on Linn/OpenHome devices; each part hides itself
// where the device doesn't offer it. Not verified against real hardware.
let muted = false;
function drawMute(m) {
  const b = $('#muteBtn');
  b.classList.toggle('hidden', m == null); // null: no mute available (local speakers, plain UPnP)
  muted = !!m;
  b.setAttribute('aria-pressed', String(muted));
  b.title = muted ? 'Unmute' : 'Mute';
}
$('#muteBtn').onclick = async () => {
  if (!$('#renderer').value || isLocal()) return;
  try {
    await api('/api/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: $('#renderer').value, action: 'mute', value: muted ? 0 : 1 }),
    });
    drawMute(!muted);
  } catch (e) {
    logErr(e.message);
  }
};

const dev2 = () => (!$('#renderer').value || isLocal() ? null : $('#renderer').value);
let sourceCount = 0,
  sourceTypes = {},
  sourceNow = null;
// The device's active source is something other than its Playlist (Radio, AirPlay, an input ...):
// then the transport buttons control the device itself, not our track list.
const deviceOwnsPlayback = () =>
  !isLocal() && sourceNow != null && (sourceTypes[sourceNow] || 'Playlist') !== 'Playlist';
async function loadSources() {
  const d = dev2();
  const box = $('#sourceSel');
  if (!d) {
    box.classList.add('hidden');
    updateDevTools();
    return;
  }
  try {
    const r = await api(`/api/devices/${encodeURIComponent(d)}/sources`);
    $('#sourceSel').innerHTML = r.sources
      .map(
        (s) =>
          `<option value="${s.index}">${esc(s.name)}${s.type && s.type !== s.name ? ' (' + esc(s.type) + ')' : ''}</option>`,
      )
      .join('');
    $('#sourceSel').value = String(r.current);
    sourceCount = r.sources.length;
    sourceTypes = Object.fromEntries(r.sources.map((s) => [s.index, s.type]));
    sourceNow = r.current;
    box.classList.toggle('hidden', !sourceCount);
  } catch (e) {
    box.classList.add('hidden');
  } // no Product service: no source switching
  updateDevTools();
}
let sourceChangedAt = 0; // the device takes a moment to switch; don't let the poll snap the dropdown back meanwhile
$('#sourceSel').onchange = async (e) => {
  const d = dev2();
  if (!d) return;
  sourceChangedAt = Date.now();
  sourceNow = +e.target.value;
  try {
    await api('/api/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: d, action: 'set_source', value: +e.target.value }),
    });
    showToast(`Source: ${e.target.selectedOptions[0].textContent}`);
    log(`Source: ${e.target.selectedOptions[0].textContent}`);
    setTimeout(pollSource, 3000);
    if (typeof pollQueue === 'function') pollQueue(true);
  } catch (x) {
    notify(x.message);
    loadSources();
  }
};
// The queue poll reads the device's current source anyway (to know whether the Playlist is active) and passes it on,
// so the source poll can stay quiet for a few seconds after each queue answer.
let queueSourceAt = 0;
function reportSourceFromQueue(idx) {
  if (idx == null || !sourceCount || document.activeElement === $('#sourceSel') || Date.now() - sourceChangedAt < 2500)
    return;
  queueSourceAt = Date.now();
  sourceNow = idx;
  $('#sourceSel').value = String(idx);
}
async function pollSource() {
  // follow changes made from other controllers
  const d = dev2();
  if (!d || !sourceCount || document.activeElement === $('#sourceSel') || Date.now() - sourceChangedAt < 2500) return;
  if (Date.now() - queueSourceAt < 6000) return; // the queue poll reports the source as well, and is more frequent
  try {
    const r = await api(`/api/devices/${encodeURIComponent(d)}/sources?light=true`);
    $('#sourceSel').value = String(r.current);
    sourceNow = r.current;
  } catch (e) {}
}

async function loadPins() {
  const d = dev2();
  const box = $('#pinsBox');
  if (!d) {
    box.classList.add('hidden');
    updateDevTools();
    return;
  }
  try {
    const r = await api(`/api/devices/${encodeURIComponent(d)}/pins`);
    const art = (u) => (/^https?:/i.test(u || '') ? ` style="background-image:url('${esc(cssUrl(u))}')"` : '');
    $('#pinList').innerHTML = r.pins
      .map(
        (p) =>
          `<button type="button" class="pin" data-slot="${p.slot}" title="${esc(p.title)}"><span class="pinart"${art(p.artwork)}></span><span class="pintitle">${esc(p.title)}</span></button>`,
      )
      .join('');
    box.classList.toggle('hidden', !(r.supported && r.pins.length));
  } catch (e) {
    box.classList.add('hidden');
  }
  updateDevTools();
}
// The group under the output device in the device menu (standby, source dropdown, pins button) shows only when one
// of them has something to offer. The device chip shows on / standby.
function updateDevTools() {
  $('#devTools').classList.toggle(
    'hidden',
    ['#powerBtn', '#sourceSel', '#pinsBox'].every((s) => $(s).classList.contains('hidden')),
  );
  drawDevChip(); // devices.js
}
function setPinMenu(open) {
  $('#pinList').classList.toggle('hidden', !open);
  $('#pinsBtn').setAttribute('aria-expanded', String(open));
}
$('#pinsBtn').onclick = (e) => {
  e.stopPropagation();
  setPinMenu($('#pinList').classList.contains('hidden'));
};
document.addEventListener('click', (e) => {
  if (!e.target.closest('.pinpicker')) setPinMenu(false);
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') setPinMenu(false);
});
$('#pinList').addEventListener('click', async (e) => {
  const b = e.target.closest('.pin');
  const d = dev2();
  if (!b || !d) return;
  setPinMenu(false);
  try {
    await api('/api/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: d, action: 'invoke_pin', value: +b.dataset.slot }),
    });
    showToast(`Playing pin: ${b.title}`);
    log(`Pin: ${b.title}`);
    setTimeout(() => {
      pollSource();
      pollStream();
      if (typeof pollQueue === 'function') pollQueue(true);
    }, 1500);
  } catch (x) {
    notify(x.message);
  }
});

// What the device really plays: codec / sample rate / bit depth / bit rate.
const fmtKhz = (hz) => `${+(hz / 1000).toFixed(1)} kHz`;
// The device's stream details and capabilities change when the track or the source does. While the queue is
// playing, the background polls therefore ask only then (and now and then, in case something else changed them);
// without an active queue (radio, pins, other controllers) they ask every time. `force` skips the check.
const DEV_QUIET_MS = 20000;
const devSig = () => [dev2(), sourceNow, queue.supported && queue.active, queue.currentId, queue.state].join('|');
const devQuiet = (last, force) =>
  !force && queue.supported && queue.active && last.sig === devSig() && Date.now() - last.at < DEV_QUIET_MS;
const streamLast = { sig: '', at: 0 },
  capsLast = { sig: '', at: 0 };
// The quality line keeps its room while it is empty for a moment (a track change: the device reports nothing
// until the next track plays, or a reading that failed), so that the header doesn't shrink and grow again; it goes
// (.none) only where the output device reports no stream details at all (this computer, a plain UPnP renderer).
function showQuality(text, reported = true) {
  const el = $('#npQuality');
  if (text) el.textContent = text;
  el.classList.toggle('hidden', !text);
  el.classList.toggle('none', !reported);
}
async function pollStream(force = true) {
  const d = dev2();
  if (!d) {
    showQuality('', false);
    return;
  }
  if (devQuiet(streamLast, force)) return;
  streamLast.sig = devSig();
  streamLast.at = Date.now();
  try {
    const r = await api(`/api/devices/${encodeURIComponent(d)}/stream`);
    const parts = r.supported
      ? [
          r.codec,
          r.sample_rate && fmtKhz(r.sample_rate),
          r.bit_depth && `${r.bit_depth} bit`,
          r.bit_rate && `${Math.round(r.bit_rate / 1000)} kbps`,
        ].filter(Boolean)
      : [];
    showQuality(parts.join(' · '), r.supported);
    // Playback the device started itself (a pin, radio, another controller): the queue poll doesn't cover it, so follow the device's own title.
    const n = r.supported && r.now;
    if (n && !isLocal() && !(queue.supported && queue.active)) {
      $('#playing').textContent = n.title;
      $('#playingSub').textContent = [n.artist, n.album].filter(Boolean).join(' · ');
      setNowCover(n.art);
    }
  } catch (e) {
    showQuality('', !$('#npQuality').classList.contains('none'));
  }
}

// Standby / wake (OpenHome Product service).
let standby = false;
function drawPower(s) {
  const b = $('#powerBtn');
  b.classList.toggle('hidden', s == null);
  if (s != null) {
    standby = s;
    b.classList.toggle('standby', s);
    b.setAttribute('aria-pressed', String(!s));
    b.title = s ? 'In standby -- click to wake up' : 'On -- click for standby';
  }
  updateDevTools();
}
async function pollStandby() {
  const d = dev2();
  if (!d) {
    drawPower(null);
    return;
  }
  try {
    const r = await api(`/api/devices/${encodeURIComponent(d)}/standby`);
    drawPower(r.supported ? r.standby : null);
  } catch (e) {
    drawPower(null);
  }
}
$('#powerBtn').onclick = async () => {
  const d = dev2();
  if (!d) return;
  const want = !standby;
  try {
    await api('/api/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ device_id: d, action: 'standby', value: want ? 1 : 0 }),
    });
    drawPower(want);
    showToast(want ? 'Standby' : 'Waking up');
    setTimeout(pollStandby, 2500);
  } catch (e) {
    notify(e.message);
  }
};

// Grey out what the active source can't do (e.g. pause / skip on live radio). Unknown stays enabled.
// Next/previous only count when the device does the skipping, not our own track list.
async function pollCaps(force = true) {
  const d = dev2();
  const el = (s) => document.querySelector(`.transport [data-action=${s}]`);
  const set = (s, off) => el(s).classList.toggle('nocap', !!off);
  if (!d) {
    ['pause', 'next', 'previous'].forEach((s) => set(s, false));
    return;
  }
  if (devQuiet(capsLast, force)) return;
  capsLast.sig = devSig();
  capsLast.at = Date.now();
  try {
    const c = await api(`/api/devices/${encodeURIComponent(d)}/capabilities`);
    const device = deviceOwnsPlayback() || (queue.supported && queue.active);
    set('pause', c.supported && deviceOwnsPlayback() && c.can_pause === false); // our own track list: CanPause is unreliable, leave Pause usable
    set('next', c.supported && device && c.can_skip_next === false);
    set('previous', c.supported && device && c.can_skip_previous === false);
  } catch (e) {
    ['pause', 'next', 'previous'].forEach((s) => set(s, false));
  }
}

// Firmware (Linn Update service), shown in the Device info log and the report.
async function firmwareLine(d) {
  try {
    const f = await api(`/api/devices/${encodeURIComponent(d)}/firmware`);
    if (!f.supported) return '';
    return (
      `Firmware: ${f.version || '?'}${f.channel ? ' (' + f.channel + ')' : ''}` +
      (f.update
        ? ` -- update available: ${f.update.version}${f.update.date ? ' (' + f.update.date + ')' : ''}`
        : f.status === 'update_available'
          ? ' -- update available'
          : ' -- up to date')
    );
  } catch (e) {
    return '';
  }
}

// The maker's logo at the bottom right (OpenHome Product.Manufacturer: a Linn device names one), while its device
// is the output device. A logo on a clear background is drawn as a mask in the theme's colour, like the icons beside
// it; one on a solid background (a photo, a white box) as it is. Nothing shows where the device names none.
// Size: a wide logo (a word) 13px high, a square or upright one (an emblem over a word, like Linn's) up to 22px,
// at most 78px wide -- about the same weight either way.
let makerToken = 0;
function makerBox(ratio) {
  const h = ratio <= 1 ? 22 : ratio >= 3 ? 13 : 22 - (ratio - 1) * 4.5;
  return h * ratio > 78 ? { w: 78, h: 78 / ratio } : { w: h * ratio, h };
}
async function loadMaker() {
  const d = dev2(),
    el = $('#makerLogo'),
    token = ++makerToken;
  el.classList.add('hidden');
  el.removeAttribute('style');
  if (!d) return;
  try {
    const m = await api(`/api/devices/${encodeURIComponent(d)}/maker`);
    if (!m.supported || !m.logo || token !== makerToken) return;
    const url = `/api/devices/${encodeURIComponent(d)}/maker/logo`;
    const r = await fetch(url); // first on its own, for the reason when it fails (kept by the browser for the image)
    if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || `HTTP ${r.status}`);
    const img = new Image();
    img.src = url;
    await img.decode().catch(() => {
      throw Error('the image could not be read');
    });
    if (token !== makerToken) return;
    const w = img.naturalWidth,
      h = img.naturalHeight;
    const clear = !w || !h || clearEdges(img, w, h);
    const box = makerBox(w && h ? w / h : 3);
    el.classList.toggle('mask', clear);
    el.style.setProperty('--logo', `url('${cssUrl(clear && w && h ? boldMask(img, box) : url)}')`);
    el.style.width = Math.round(box.w) + 'px';
    el.style.height = Math.round(box.h) + 'px';
    el.title = m.name || '';
    el.setAttribute('aria-label', m.name || 'Maker');
    el.classList.remove('hidden');
  } catch (e) {
    if (token !== makerToken) return;
    el.classList.add('hidden');
    log(`The maker's logo is not shown: ${e.message}`, 'warn');
  }
}
// A logo's mask at the size it is shown, with its lines made stronger: a logo drawn with hairlines for a menu
// (Linn's: 50x70 px, 1px lines) fades to a faint grey when made smaller, next to icons drawn with 1.4px strokes.
function boldMask(img, box) {
  const dpr = window.devicePixelRatio || 1,
    c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(box.w * dpr));
  c.height = Math.max(1, Math.round(box.h * dpr));
  const g = c.getContext('2d', { willReadFrequently: true });
  g.imageSmoothingQuality = 'high';
  g.drawImage(img, 0, 0, c.width, c.height);
  const px = g.getImageData(0, 0, c.width, c.height);
  for (let i = 3; i < px.data.length; i += 4) px.data[i] = Math.min(255, px.data[i] * 2.2);
  g.putImageData(px, 0, 0);
  return c.toDataURL();
}
// The maker as the device names it, for the Device info log and the report.
// With a logo: whether it could be fetched, and if not, why (the logo's server, its answer).
async function makerLine(d) {
  try {
    const m = await api(`/api/devices/${encodeURIComponent(d)}/maker`);
    if (!m.supported) return '';
    let line = `Maker: ${m.name || '?'} -- logo: ${m.image || 'none'}`;
    if (m.logo) {
      const r = await fetch(`/api/devices/${encodeURIComponent(d)}/maker/logo`);
      line += r.ok
        ? ` (${r.headers.get('Content-Type') || '?'}, ${Math.round((await r.arrayBuffer()).byteLength / 102.4) / 10} KB)`
        : ` (not shown: ${(await r.json().catch(() => ({}))).detail || 'HTTP ' + r.status})`;
    }
    return line;
  } catch (e) {
    return '';
  }
}
// Whether the image's border is transparent: its corners and the middle of each edge.
function clearEdges(img, w, h) {
  const cw = Math.min(w, 240),
    ch = Math.max(1, Math.round((h * cw) / w)),
    c = document.createElement('canvas');
  c.width = cw;
  c.height = ch;
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(img, 0, 0, cw, ch);
  const xs = [0, cw >> 1, cw - 1],
    ys = [0, ch >> 1, ch - 1];
  return xs.every((x) =>
    ys.every((y) => (x !== xs[1] || y !== ys[1] ? g.getImageData(x, y, 1, 1).data[3] < 32 : true)),
  );
}

function refreshDeviceExtras() {
  loadMaker();
  loadSources();
  loadPins();
  pollStream();
  pollStandby();
  pollCaps();
  if (!dev2()) drawMute(null);
}
poll(pollSource, 5000);
poll(loadPins, 60000);
poll(() => pollStream(false), 4000);
poll(pollStandby, 6000);
poll(() => pollCaps(false), 3000);
refreshDeviceExtras();

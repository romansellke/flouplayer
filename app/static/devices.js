// Device search and the two device dropdowns (media server / output device) with their icons.
// (Classic script: shares one global scope with the other files, loaded in the order given in index.html.)

// ---------- Device pickers with icons ----------
// Native <select> options can't show images, so each device <select> gets
// a custom dropdown on top that shows the device's own UPnP icon (from its
// description's <iconList>, as the Linn app does). The hidden <select>
// stays the source of truth: the picker only sets its value and fires
// 'change', so everything reading $('#server')/$('#renderer') is unchanged.
const svgIcon = (body) =>
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#6b7480" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`,
  );
const ICON_SERVER = svgIcon(
  '<rect x="4" y="3" width="16" height="7" rx="1.5"/><rect x="4" y="14" width="16" height="7" rx="1.5"/><circle cx="8" cy="6.5" r=".8" fill="#6b7480"/><circle cx="8" cy="17.5" r=".8" fill="#6b7480"/>',
);
const ICON_RENDERER = svgIcon(
  '<rect x="6" y="2" width="12" height="20" rx="2"/><circle cx="12" cy="14.5" r="3.5"/><circle cx="12" cy="6.5" r="1.3"/>',
);
const ICON_LOCAL = svgIcon('<rect x="4" y="5" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>');

function createDevicePicker(select, fallbackIcon) {
  const root = document.createElement('div');
  root.className = 'picker';
  root.innerHTML =
    '<button type="button" class="picker-btn" aria-haspopup="listbox" aria-expanded="false"></button><ul class="picker-menu hidden" role="listbox" tabindex="-1"></ul>';
  select.after(root);
  select.classList.add('picker-source');
  const btn = root.querySelector('.picker-btn'),
    menu = root.querySelector('.picker-menu');
  let active = -1;

  function itemHtml(opt) {
    const icon = opt.value ? opt.dataset.icon || fallbackIcon : '';
    return (
      (icon ? `<img class="picker-icon" alt="" src="${esc(icon)}">` : '<span class="picker-icon"></span>') +
      `<span class="picker-label">${esc(opt.textContent)}</span>`
    );
  }
  // Unreachable/broken device icons fall back to the generic symbol.
  function guardIcons(el) {
    el.querySelectorAll('img.picker-icon').forEach((img) =>
      img.addEventListener(
        'error',
        () => {
          img.src = fallbackIcon;
        },
        { once: true },
      ),
    );
  }
  function refresh() {
    const opt = select.options[select.selectedIndex];
    btn.innerHTML = opt ? itemHtml(opt) : '';
    btn.classList.toggle('placeholder', !select.value);
    guardIcons(btn);
  }
  function setActive(i) {
    const items = menu.children;
    if (!items.length) return;
    active = Math.max(0, Math.min(items.length - 1, i));
    [...items].forEach((li, j) => li.classList.toggle('active-item', j === active));
    items[active].scrollIntoView({ block: 'nearest' });
  }
  function open() {
    menu.innerHTML = [...select.options]
      .map(
        (o, i) =>
          `<li role="option" data-i="${i}" class="${o.value ? '' : 'picker-placeholder'}" aria-selected="${i === select.selectedIndex}">${itemHtml(o)}</li>`,
      )
      .join('');
    guardIcons(menu);
    menu.querySelectorAll('li').forEach((li) => {
      li.onclick = (e) => {
        e.stopPropagation();
        choose(+li.dataset.i);
      };
      li.onmousemove = () => setActive(+li.dataset.i);
    });
    document.querySelectorAll('.picker-menu').forEach((m) => {
      if (m !== menu) m.classList.add('hidden');
    });
    menu.classList.remove('hidden');
    btn.setAttribute('aria-expanded', 'true');
    setActive(select.selectedIndex);
  }
  function close() {
    menu.classList.add('hidden');
    btn.setAttribute('aria-expanded', 'false');
  }
  function choose(i) {
    close();
    btn.focus();
    if (i === select.selectedIndex) {
      refresh();
      return;
    } // already selected: just make sure the button shows it
    select.selectedIndex = i;
    refresh();
    select.dispatchEvent(new Event('change'));
  }
  btn.onclick = (e) => {
    e.stopPropagation();
    menu.classList.contains('hidden') ? open() : close();
  };
  btn.onkeydown = (e) => {
    const isOpen = !menu.classList.contains('hidden');
    if (!isOpen && ['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) {
      e.preventDefault();
      open();
      return;
    }
    if (!isOpen) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActive(active + 1);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive(active - 1);
    } else if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      choose(active);
    } else if (e.key === 'Escape' || e.key === 'Tab') {
      close();
    }
  };
  document.addEventListener('click', close);
  refresh();
  return { refresh };
}
$(`#renderer option[value="${LOCAL_RENDERER_ID}"]`).dataset.icon = ICON_LOCAL; // the initial HTML option
const serverPicker = createDevicePicker($('#server'), ICON_SERVER);
const rendererPicker = createDevicePicker($('#renderer'), ICON_RENDERER);

// ---------- Device chip and menu (status bar) ----------
// The media server and output device are chosen once and remembered, so they don't take a bar of their own: the
// chip at the left of the status bar names them, and a click opens the menu above it with both pickers, the
// output device's own controls (source, pins, standby) and the device search. While nothing is chosen (the first
// start) the chip is highlighted and the menu opens by itself (remember.js).
const CHIP_SVG = (body) => `<svg viewBox="0 0 16 16" aria-hidden="true">${body}</svg>`;
const CHIP_SERVER = CHIP_SVG(
  '<rect x="2" y="2.500" width="12" height="4.500" rx="1" fill="none" stroke="currentColor" stroke-width="1.300"/><rect x="2" y="9" width="12" height="4.500" rx="1" fill="none" stroke="currentColor" stroke-width="1.300"/><circle cx="4.600" cy="4.750" r=".8" fill="currentColor"/><circle cx="4.600" cy="11.250" r=".8" fill="currentColor"/>',
);
const CHIP_RENDERER = CHIP_SVG(
  '<rect x="4" y="1.500" width="8" height="13" rx="1.500" fill="none" stroke="currentColor" stroke-width="1.300"/><circle cx="8" cy="10" r="2.200" fill="none" stroke="currentColor" stroke-width="1.300"/><circle cx="8" cy="4.600" r=".9" fill="currentColor"/>',
);
const CHIP_LOCAL = CHIP_SVG(
  '<rect x="2" y="3" width="12" height="8" rx="1" fill="none" stroke="currentColor" stroke-width="1.300"/><path d="M1 13.500h14" stroke="currentColor" stroke-width="1.300" stroke-linecap="round"/>',
);
const CHIP_CHEVRON =
  '<svg class="chev" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 6.500l4-4 4 4" fill="none" stroke="currentColor" stroke-width="1.500" stroke-linecap="round" stroke-linejoin="round"/></svg>';
// The output device's maker logo (openhome.js), in place of the output device icon: { url, w, h, mask, name }.
let chipLogo = null;
const chipLogoHtml = (l) =>
  `<span class="makerlogo${l.mask ? ' mask' : ''}" role="img" aria-label="${esc(l.name || 'Maker')}" title="${esc(l.name)}"` +
  ` style="${esc(`--logo:url('${cssUrl(l.url)}');width:${l.w}px;height:${l.h}px`)}"></span>`;
// The media server's own icon (from its UPnP description, as in the picker), in place of the media server symbol.
// One that doesn't load gives way to the symbol, and isn't asked for again on the next redraw.
const brokenChipIcons = new Set();
const chipIconHtml = (sel, fallback) => {
  const icon = sel.value ? sel.selectedOptions[0]?.dataset.icon : '';
  return icon && !brokenChipIcons.has(icon) ? `<img class="devicon" alt="" src="${esc(icon)}">` : fallback;
};
function guardChipIcons(chip) {
  chip.querySelectorAll('img.devicon').forEach((img) =>
    img.addEventListener(
      'error',
      () => {
        brokenChipIcons.add(img.getAttribute('src'));
        img.insertAdjacentHTML('afterend', CHIP_SERVER);
        img.remove();
      },
      { once: true },
    ),
  );
}
function drawDevChip() {
  const label = (sel) => (sel.value ? sel.selectedOptions[0]?.textContent.trim() || sel.value : '');
  const srv = label($('#server')),
    ren = label($('#renderer')),
    chip = $('#devChip');
  chip.classList.toggle('unset', !srv && !ren);
  if (!srv && !ren) {
    chip.innerHTML = `${CHIP_RENDERER}<span class="devname">Choose a media server and an output device</span>${CHIP_CHEVRON}`;
    return;
  }
  const power = $('#powerBtn'),
    standby = power.classList.contains('standby'),
    dot =
      ren && !power.classList.contains('hidden')
        ? `<span class="devdot${standby ? ' standby' : ''}" title="${standby ? 'In standby' : 'On'}"></span>`
        : '';
  chip.innerHTML =
    `${chipIconHtml($('#server'), CHIP_SERVER)}<span class="devname">${esc(srv || 'No media server')}</span><span class="sep">›</span>` +
    `${$('#renderer').value === LOCAL_RENDERER_ID ? CHIP_LOCAL : chipLogo ? chipLogoHtml(chipLogo) : CHIP_RENDERER}<span class="devname">${esc(ren || 'No output device')}</span>${dot}${CHIP_CHEVRON}`;
  guardChipIcons(chip);
}
// auto: opened by the app (nothing chosen yet), so it may close itself again once the remembered devices are back
let deviceMenuAuto = false;
function setDeviceMenu(open, auto = false) {
  $('#devMenu').classList.toggle('hidden', !open);
  $('#devChip').setAttribute('aria-expanded', String(open));
  deviceMenuAuto = open && auto;
}
const deviceMenuOpen = () => !$('#devMenu').classList.contains('hidden');
$('#devChip').onclick = () => setDeviceMenu(!deviceMenuOpen());
document.addEventListener('click', (e) => {
  if (e.target.closest('[data-open-devices]')) return setDeviceMenu(true);
  if (deviceMenuOpen() && !e.target.closest('#devMenu, #devChip')) setDeviceMenu(false);
});
// Once you work in the menu yourself it is yours: it no longer closes by itself (a click by the app is not trusted).
$('#devMenu').addEventListener('click', (e) => {
  if (e.isTrusted) deviceMenuAuto = false;
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && deviceMenuOpen()) setDeviceMenu(false);
});
['#server', '#renderer'].forEach((id) => $(id).addEventListener('change', drawDevChip));
drawDevChip();

// While a search runs the button turns into "Cancel": a click gives up the request (the backend limits itself too,
// see DISCOVER_LOAD_SECONDS) so the UI is never stuck "Searching" -- e.g. after a network outage.
let discoverAbort = null;
$('#discover').onclick = async () => {
  const btn = $('#discover');
  if (discoverAbort) {
    discoverAbort.abort();
    return;
  }
  const ctl = (discoverAbort = new AbortController());
  btn._label = btn.textContent;
  btn.style.minWidth = btn.offsetWidth + 'px';
  btn.innerHTML = '<span class="spinner" aria-hidden="true"></span>Cancel search';
  btn.title = 'Stop searching';
  try {
    log('Searching local network ...');
    const x = await api('/api/discover', { signal: ctl.signal });
    state.devices = x.devices;
    populateServerSelect(x.devices.filter((d) => d.server));
    populateRendererSelect(x.devices.filter((d) => d.renderer));
    applySavedDevices();
    for (const k of ['server', 'renderer']) {
      const w = savedDev(k);
      if (w && w !== LOCAL_RENDERER_ID && $('#' + k).value !== w)
        log(`Remembered ${k} (${w}) was not found in this search`, 'warn');
    }
    log(
      `Found ${x.devices.length} device(s): ` +
        x.devices.map((d) => d.name + (d.server ? ' [server]' : '') + (d.renderer ? ' [output]' : '')).join(', '),
    );
    updateReadyState();
    // opened by the app at the start: the remembered devices are back, so it can go again
    if (deviceMenuAuto && $('#server').value && $('#renderer').value) setDeviceMenu(false);
  } catch (e) {
    if (ctl.signal.aborted) log('Device search cancelled');
    else logErr(e.message);
  } finally {
    discoverAbort = null;
    btn.textContent = btn._label;
    btn.style.minWidth = '';
    btn.title = '';
  }
};

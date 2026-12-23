# Development and tests

## Running from source

See [Getting started](getting-started.md#run-from-source-for-development):
`./run.command` creates a virtual environment and starts the app.

## Frontend files

The page has no build step: `index.html` loads these scripts one after the
other (in this order) as plain scripts that share one global scope, so a
function or `const` declared in an earlier file can be used by later ones --
and by code that runs at load time only if it is declared in an *earlier*
file. Keep that order in mind when you move code between files.

| File | Contents |
| --- | --- |
| `core.js` | State, the diagnostics log, the API helper, small helpers (toast, busy button, escaping, ...) |
| `devices.js` | Device search, the media server / output device pickers, and the device chip and menu in the status line |
| `dialogs.js` | Metadata inspector, About, cover size and shape, the artist header option, the position bar option (dot-matrix digits) and the full-size cover |
| `library.js` | The cached library: scan, columns, column browser, type-ahead, album list, search |
| `playback.js` | Local audio, playing a track, jump to the playing track, transport buttons, volume, position bar, position polling |
| `queue.js` | The device queue (OpenHome Playlist) |
| `health.js` | Library health: the checks (`analyzeLibrary`, a pure function) and the Health view |
| `tidal.js` | TIDAL: login, search, albums and artists, playing through the device queue |
| `radio.js` | Radio: station search, favourites, own stream URLs, playing through the device queue |
| `live.js` | Live browsing (with the artist header) and the Live/Library mode switch |
| `openhome.js` | OpenHome device controls: mute, standby, source, pins, stream quality, capabilities, firmware |
| `events.js` | Device events: listens to the output device's events (see `events.py`) and reads what changed at once |
| `remember.js` | Remembering the chosen devices and reconnecting at startup |
| `keyboard.js` | Keyboard shortcuts |
| `vim.js` | Vim keys (an option): the cursor in the lists and the keys |
| `window.js` | The app window: hiding the title bar, starting maximized, dragging the window by the header, window buttons and shortcuts |
| `media.js` | Media keys / panel player controls: reports the current track, carries out commands (see `media.py`) |

## Backend files

The backend is the Python package `app/`. `main.py` only creates the FastAPI
app and includes one router per topic; the rest is split like this:

| File | Contents |
| --- | --- |
| `main.py` | The app, static files, `/` and the About/ping endpoints, build ID and source info; refuses requests that don't come from the app's own window (other web pages, foreign host names) |
| `state.py` | Shared state: the discovered devices (one dict, updated in place), locks, and where the app keeps its files |
| `upnp.py` | Helpers for UPnP devices: finding services (also on a player's sibling devices), icons, device JSON |
| `didl.py` | DIDL-Lite parsing and walking a ContentDirectory |
| `devices.py` | Device search, reconnecting to known devices, services/volume/position readings |
| `openhome.py` | OpenHome features: sources, pins, stream details, capabilities, standby, firmware |
| `control.py` | `POST /api/control`: transport, volume, mute, standby, source, pin |
| `library.py` | Browsing a folder, scanning the whole library, the on-disk cache |
| `transcode.py` | Converting formats the built-in player can't decode, for local playback |
| `playlist.py` | The device queue (OpenHome Playlist) |
| `events.py` | Device events (UPnP GENA): subscribes to the output device's OpenHome services, takes its NOTIFYs on a small LAN server, keeps the values for the readings and tells the page what changed (Server-Sent Events) |
| `tidal.py` | TIDAL: login (tidalapi), search, albums, artists, the device's TIDAL login (OpenHome Credentials) |
| `radio.py` | Radio: station search (radio-browser.info), favourites and own URLs (`radio.json`), DIDL for live items |
| `window.py` | The desktop window's settings "Hide the title bar", "Start maximized" and "Draw with the graphics card" (`window.json`, with the fallback after a crashed start with the graphics card) and the window actions the page asks for (close, minimize, maximize, full screen, move); `desktop.py` hands it the window |
| `media.py` | Media keys: the MPRIS player on the session D-Bus (Linux, off unless switched on), its on/off setting, and the state/command bridge to the page |

Modules share the device list through `app.state.devices`; change it in place
(never rebind it), because other modules hold a reference to the same dict.

## Tests

The tests live in `tests/` and use [pytest](https://pytest.org). Install the
test dependencies once, next to the app's own:

```
pip install -r requirements.txt -r requirements-dev.txt
playwright install chromium      # only needed for the browser tests
```

Run everything with `pytest`, or a part of it:

```
pytest tests/test_backend.py     # fast, no browser
pytest -m ui                     # only the browser tests
pytest -k keyboard               # by name
```

### What is tested

- **Backend** (`tests/test_backend.py`): the FastAPI endpoints against fake
  UPnP devices (`tests/fakes.py`) -- a media server with a folder tree, and a
  Linn-style player with its OpenHome services (Product, Volume, Transport,
  Info, Pins, Update) plus the sibling "UPnP AV" device. Covers device search
  and reconnecting, browsing and scanning, sources, pins, stream details,
  capabilities, standby, mute, firmware and the transport fallback. No network
  and no hardware are involved, and `HOME` is redirected to a temporary
  directory so your real library cache and known devices are never touched.
- **Device events** (`tests/test_events.py`): subscribing to a fake player
  (its SUBSCRIBE answers are faked, its NOTIFYs are sent over real HTTP on
  127.0.0.1), the readings answering from the events, the fallback when no
  event arrives, renewing and cancelling, and the page's event stream against
  the real app on a local port.
- **Browser** (`tests/test_ui.py`): the real page and script in headless
  Chromium with the API mocked (`MockApi` in `tests/conftest.py`). Covers the
  device dropdowns and remembering them, live browsing, Now Playing, the
  cover/Artist column layout, keyboard control, the OpenHome device controls,
  the layout and the About dialog. The tests also fail on any JavaScript
  error in the page.

These tests check that the app does what it is meant to against *fakes*; they
cannot replace trying it on a real Linn device. The fakes follow the OpenHome
service definitions, as the features themselves do.

### Writing a browser test

```python
def test_something(page, api):
    api.routes["/standby"] = {"supported": True, "standby": False}  # URL substring -> JSON
    open_app(page)
    page.click("#powerBtn")
    assert api.actions() == ["standby:1"]  # control requests the page sent
```

Route keys are substrings of the request path after `/api/` (for example
`browse`, `/volume`, `devices/restore`); the first match wins and everything
else answers 404. If Chromium is installed elsewhere, point
`FLOU_TEST_CHROMIUM` at the executable.

The page polls the device in the background (queue, volume, position ...). A
test that counts requests, or calls a poll function itself, must not depend on
when those happen: stop them first with
`page.evaluate("pollers.forEach(p => p.stop())")`, and wait for one that is
still under way (see `test_one_missed_queue_poll_does_not_switch_the_queue_off`).

### Continuous integration

`.github/workflows/tests.yml` checks the layout, runs the linters and then the
whole suite on every pull request and on pushes to `main`.

## Screenshots

The screenshots of the documentation (`docs/screenshot*.png`) are made by a script, so they can be taken again
after the interface has changed:

```
python tools/screenshots/make.py                  # all of them, into docs/
python tools/screenshots/make.py queue concert    # only these
python tools/screenshots/make.py --out /tmp/shots # somewhere else, to compare first
```

Like the browser tests, it opens the real page in headless Chromium and answers its `/api/...` requests itself:
no media server, no Linn device and no network are needed. The library is invented -- artists, albums, covers,
station logos and the TIDAL account are made up (`tools/screenshots/library.py`), and the artwork is drawn
when the script runs (`art.py`). Each screenshot is a small function in `make.py` that opens the view and
clicks where a person would; add one there for a new view. It needs the test dependencies
(`requirements-dev.txt`: Playwright with Chromium, Pillow).

## Code style and lint

The layout of the code is not a matter of taste here: a formatter decides it,
and a linter looks for mistakes. CI refuses code that isn't formatted or has
lint findings, so run these before you commit:

```
ruff format .         # Python: layout
ruff check --fix .    # Python: lint, repairing what it safely can
npm run format        # JavaScript and CSS: layout (Prettier)
npm run lint          # JavaScript: lint (ESLint)
```

- **Python** uses [Ruff](https://docs.astral.sh/ruff/) for both (installed with
  `requirements-dev.txt`). The settings are in `ruff.toml`, with the reason next
  to every rule that is switched off.
- **JavaScript and CSS** use [Prettier](https://prettier.io) and
  [ESLint](https://eslint.org). They need Node.js, once: `npm install`. This is
  for development only -- the app itself still needs no Node and has no build
  step. `index.html` is laid out by hand (`.prettierignore`).
- The scripts share one global scope, and ESLint looks at one file at a time.
  So that it still catches a misspelled name, `eslint.config.js` collects the
  names every file declares at its top level and makes them known to all files.
- The two commits that only changed the layout are listed in
  `.git-blame-ignore-revs`, so `git blame` looks through them. GitHub does that
  by itself; locally, once:
  `git config blame.ignoreRevsFile .git-blame-ignore-revs`.

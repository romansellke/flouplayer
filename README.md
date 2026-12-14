# Flou Player

**An alternative to the Linn app for Linn DSM / Majik / Klimax / Akurate streamers.**
A local, standalone, iTunes-style desktop app for browsing and playing music
from MinimServer (or any UPnP/DLNA media server) through a Linn/OpenHome
output device such as a Majik DSM4. It runs as its own application window --
no browser tab needed.

## Why Flou Player?

Linn builds excellent streamers, but I was never happy with Linn's own app --
it isn't a good way to browse and play a large local music collection. Flou
Player exists because I wanted a proper control point that simply lets me find
my music and play it on my Linn. If you have the same frustrations with the Linn app (also known
from its predecessors Kazoo and Kinsky) and use a Linn DSM/DSMs, Majik,
Akurate, Klimax or Selekt streamer with MinimServer, Flou Player is for you.
It is free, open source and runs on Linux.

*Flou Player is an independent project. It is not affiliated with, endorsed
by or supported by Linn Products Ltd. "Linn" and the names of its products
are trademarks of their respective owner and are used here only to describe
compatibility.*

![Flou Player in Library mode: the column browser above, the albums of one album artist with cover and track table below](docs/screenshot-cached.png)

*Library mode -- the whole scanned library in the column browser, here the albums of one album artist.*

![Flou Player in Live mode: browsing the media server folder by folder](docs/screenshot.png)

*Live mode -- browsing the media server folder by folder.*

*The screenshots show an invented library: the artists, albums and covers are made up.*

Flou Player runs on Linux (tested target: Linux Mint; also works on Arch
Linux and on the KDE Plasma desktop).

## Highlights

- **Live browsing** of the media server folder by folder, like the Linn app --
  or a **cached** full-library scan with an iTunes-style column browser
  (Album Artist / Artist / Album / Year) and instant search
- Playback on **Linn/OpenHome** devices (and other UPnP renderers) with a
  position bar, volume readout (step and dB) and the device's own queue, or on the
  **local speakers** (AAC/ALAC are converted to FLAC on the fly)
- Device controls for Linn/OpenHome: mute, source selection, pins and the
  stream quality the device reports
- Keyboard control (Space, arrows, volume, mute) with a built-in shortcut overview (Ctrl/⌘+/ or F1),
  plus, if you switch them on, the keyboard's **media keys** and the panel's player controls (MPRIS)
- **Radio**: search internet radio stations, keep favourites or add your own
  stream URLs, and play them on the Linn device
- **TIDAL**: search TIDAL and play it on the Linn device, which streams it
  with its own TIDAL login
- A **Health** view (icon in the status line) that checks the library for tag problems (missing Artist or
  Album Artist, missing covers, track numbers, ...)
- **Concert mode** (Ctrl/⌘+K): the playing track full screen, for a TV or a screen across the room
- Album covers, selectable track columns, 19 colour themes, Diagnostics and
  About dialogs

## Screenshots

| | |
| --- | --- |
| ![The device queue: consecutive tracks of an album under one album row](docs/screenshot-queue.png) | ![Concert mode: the playing track full screen with a large cover](docs/screenshot-concert.png) |
| *The device queue, grouped by album* | *Concert mode, for a TV* |
| ![Radio: stations found by a search, with logos and favourites](docs/screenshot-radio.png) | ![TIDAL: an artist page with its albums](docs/screenshot-tidal.png) |
| *Radio: search, favourites and own stream URLs* | *TIDAL: played by the Linn device itself* |
| ![Library health: the checks on the left, the albums without cover art on the right](docs/screenshot-health.png) | ![The Diagnostics log after a library scan](docs/screenshot-diagnostics.png) |
| *Library health: the tag check* | *Diagnostics* |
| ![The theme picker, here with the Rams theme](docs/screenshot-themes.png) | |
| *19 colour themes, here Rams* | |

## Quick start

```
sudo apt install git python3 python3-venv python3-pip      # Ubuntu / Linux Mint, one time
git clone https://github.com/romansellke/flouplayer.git
cd flouplayer
./packaging/install.sh     # builds and adds "Flou Player" to the application menu
```

or, from source: `./run.command`. Computer, media server and output device
must be on the same local network. Then click **Search devices** in the device
menu at the bottom left, pick a media server and an output device, and
double-click a track.

## Documentation

- [Features](docs/features.md) -- the complete feature list, and what is tested
  on real hardware
- [Getting started](docs/getting-started.md) -- requirements, downloading and installing,
  running from source, Arch Linux, first start
- [User guide](docs/user-guide.md) -- live and cached library, playback, the
  queue, local playback, themes, keyboard shortcuts
- [Troubleshooting](docs/troubleshooting.md)
- [How it works](docs/how-it-works.md) -- architecture, stored files, known
  limitations
- [Development and tests](docs/development.md)
- [Versioning and releases](docs/releasing.md) and the [changelog](CHANGELOG.md)

## How this was built

Flou Player was developed with AI assistance: almost all code was written by
Claude Code (Anthropic) under the direction of the author, who tests it on a
Linn Majik DSM with MinimServer. It has an automated test suite (against
simulated devices), but many device features follow the OpenHome
specifications and have not been verified on other hardware. Use at your own
risk; bug reports are welcome.

## License

Flou Player is free software, licensed under the GNU General Public License,
version 3 or (at your option) any later version (GPL-3.0-or-later). See
[LICENSE](LICENSE). This matches the GPL v3 licensing of PyQt5, which the
desktop window uses.

## Open-source dependencies

- FastAPI, MIT
- Uvicorn, BSD-3-Clause
- upnpclient, MIT
- pywebview, BSD-3-Clause
- PyAV (`av`), BSD-3-Clause -- bundles ffmpeg libraries (LGPL)
- PyQt5 / PyQtWebEngine, GPL v3 (or commercial license from Riverbank Computing)
- QtPy, MIT

Dependencies are installed from PyPI on first local setup.

# Changelog

All notable changes to Flou Player are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/) (see [docs/releasing.md](docs/releasing.md)).

## [Unreleased]

### Added
- **Vim keys** (*Keyboard shortcuts → Vim keys*, off by default): a cursor in the lists, moved with j / k / h / l,
  gg / G and Ctrl+D / Ctrl+U, also with a count; Enter opens or plays, / searches, gt / gT changes the view, a adds to
  the queue, dd removes from it, and p, H / L, J / K, < / > and m control playback and volume. The overview lists them.
- **Look an album up on Discogs**: a record icon beside an album's ▶ and + Queue (in the Library and in Live
  browsing), beside an album's row in the queue, and -- while the pointer is on the display -- beside artist · album
  in the header for what is playing. It opens a Discogs search for the album in the browser: album artist and title,
  without edition notes like "(Remastered 2011)" or "[Deluxe Edition]", and without the artist for "Various
  Artists"; the album itself is usually the first hit. Flou Player itself sends nothing to Discogs.

### Fixed
- **A new installation could crash at the start**: PyQt5 5.15.12 crashes as soon as a window is to be opened. That
  version is no longer installed.
- **Albums of several CDs mixed up their tracks**: the Library sorted an album by track number only, so two CDs read
  1, 1, 2, 2, 3, 3. Tracks are now sorted by disc, then number, with a line "CD 1", "CD 2" ... above each disc, in the
  Library and in Live browsing; *Play album* and next / previous follow the same order. MinimServer sends no disc
  number, so it is read from the file name ("2-01 Title.flac") or the folder ("CD 2"). Library health checks the
  track numbers of each disc on its own. A library loaded before must be
  loaded once more (*⋯ → Load library*).
- **Double-clicking a track did nothing on some desktops**: whether two clicks are a double-click was left to the
  system, and one it didn't report was lost without a message. In the Library, Live browsing, TIDAL, Radio and the
  Queue two clicks on the same row now count by themselves (up to 0.6 s apart, the mouse may move a little). In the
  Library and Live browsing the row lights up at once, and the log notes the double-click.
- **A Linn player is named by its room, as in the Linn app**: its UPnP name is "Linn" and the room ("Linn Living
  room"), so next to the Linn logo the device chip read "Linn Linn Living room" -- or "Linn Linn Majik DSM" for a
  room called "Linn Majik DSM". OpenHome players are now named by the room the device reports (*Product* service):
  "Living room · Majik DSM". A room renamed in the Linn app shows after *Search devices* or the next start.
  *Device info* in the Diagnostics dialog also shows the UPnP name.

## [0.26.0] - 2026-12-20

### Added
- **The maker's logo in the device chip**: while a Linn device is the output device, its logo stands in the device
  chip at the bottom left, in place of the output device icon, before the device's name. It is the logo the device
  itself names (OpenHome *Product* service), fetched once; on a clear background it takes the chip's colour, like
  the icons beside it. An upright logo like Linn's (the emblem over the word) is shown 20 px high without making the
  chip taller, a wide one 13 px, and a logo drawn with hairlines gets stronger lines, so it doesn't fade to a faint
  speck. An old http:// address that no longer answers is tried over https://. Where a device names no logo, the
  icon stays. *Device info* in the Diagnostics dialog lists the maker, the logo's address and whether it could be
  fetched; the log says why it is not shown. The media server shows its own icon in the chip too, as in the
  picker (the server symbol where it has none, or it doesn't load).

### Changed
- **The queue apart from the views**: the Queue button stands at the left of the view icons (Live, Library, TIDAL,
  Radio), apart from them by a thin line -- it is what the output device plays next, not a way to look at the
  music. Its number of tracks stands beside the icon, in the button, instead of in a badge over its corner that
  reached into the next icon.
- **Inter everywhere**: the whole window uses the bundled Inter, a grotesque drawn for screens, instead of the
  monospace type -- as the Rams themes did already. It is narrower, so the head of the library fits in one line at
  1440 px and long titles are cut off later; track numbers and times still line up. The Matrix theme keeps the
  monospace type; the metadata inspector and the diagnostics too.
- **A light gloss**: the header and the panels are lit from above, with a light edge at the top and a soft shadow;
  the Play button and the active view icon have a gloss and a faint halo in the theme's colour, the slider knobs
  are small glossy beads, the position line glows a little, and the covers have a hairline of light around them.
  Only static paint -- no blurred backdrop, no animation -- so it costs nothing, also without the graphics card.
  Light themes get a lighter touch; the Rams themes stay flat.
- **Position bar**: the elapsed time is large, in a light weight, with the track's length beside it
  ("2:03 / 5:30"), the remaining time small at the right, and under them a thin line that shows its handle while
  the pointer is on it. The dot-matrix digits and the bar in blocks are still there: *Keyboard shortcuts → Position
  bar → Times as dot-matrix digits*.
- **Volume**: apart from the transport keys now (it stood right behind *Next*, and the speaker looked like one more
  transport key): the mute button, a thin slider filled up to the level whose knob shows while the pointer is on it,
  and at its right the level as a large light figure, like the time, with the dB small under it (with a real minus
  sign, also in Concert mode).
- **A larger cover in the header**: the cover and the title reach down beside the time, into the room between the
  elapsed and the remaining time, instead of sitting in the top row only. The cover is 96 px instead of 54 px and
  the title larger, and the header is still a little lower than before. In a window narrower than about 1060 px
  the cover (72 px) and the title get a row of their own.

### Fixed
- **A device's model is not repeated after its name**: the device chip and the device pickers show "Name · Model",
  and a Linn device, which calls itself "Linn Majik DSM", model "Majik DSM", showed as "Linn Majik DSM · Majik DSM".
  Where the name already holds the model, only the name is shown, as the Linn app does.
- **The header no longer jumps when the track changes**: while the device switches tracks it can report no stream
  details for a moment; the quality line under the title then went and came back, and the header with everything under
  it shrank by a few pixels and grew again. The line now keeps its room while it is empty, and so do the title and
  the artist line (a radio station without artist and album) and the cover's place (a track without a cover).

## [0.25.0] - 2026-12-16

### Added
- **Centered covers** (#125): covers in their original shape sit next to their title -- at the bottom left above it
  in the album grid and in Live browsing, at the top beside it in the album list. *Keyboard shortcuts → Covers →
  Centered* puts them in the middle of their square instead. Only with *Show covers in their original shape*; off
  by default.

### Changed
- **No device bar any more**: the bar with the device search, the device pickers, the Queue button and the search
  field is gone, and the music gets its room (at 1280 px about 115 px of height):
  - the chosen **media server and output device** are named by a chip at the left of the status line; a click opens
    the device menu with both pickers, the output device's Source, Pins and Standby, and *Search devices*. While
    nothing is chosen (the first start) the chip is highlighted and the menu opens by itself;
  - **Queue** is a view icon next to Live and Library, with the number of tracks;
  - the **search field** is in the head of the Live / Library view, next to the title (Ctrl/⌘+F goes there from any
    view);
  - with a library loaded, **Load library** (again), **Clear library** and **Columns** are in a **⋯** menu in that
    head.

### Fixed
- **Several album artists and genres** (#127): a track tagged with more than one Album Artist or Genre showed only the
  first of them in the track list. All of them are now shown, in tag order ("Vladimir Feltsman, album_artist_test"),
  next to the cover and in the Genre column; the column browser lists the album under each of its album artists. A
  library scanned before needs *Load library* once to pick up the others; Live browsing shows them right away.

## [0.24.0] - 2026-12-14

### Added
- **Covers in their original shape** (#125): covers fill their square, which cuts a cover that isn't square off at
  the edges. *Keyboard shortcuts → Covers → Show covers in their original shape* shows it whole instead, with room
  beside or above it, in the album list, Live browsing, the queue, Now Playing and Concert mode. Off by default.
- **Artist header** (#126): in Live browsing, a folder with a picture of its own that holds more folders -- an
  artist from a server with artist pictures, such as kantele -- can show the picture and its name above its albums,
  over a blurred, darkened enlargement of the picture, like the Linn app. *Keyboard shortcuts → Covers → Artist
  header in Live browsing*; off by default.

### Changed
- Docs: Flou Player also runs on the **KDE Plasma** desktop.
- Docs: **AirPlay speakers** -- how to play "This computer" on an AirPlay speaker (AirPort Express, HomePod, ...)
  that PipeWire offers as a sound output, found on the network automatically or added by its address, and what
  to expect (44.1 kHz / 16 bit, about two seconds delay). See the user guide, *AirPlay speakers*.

### Fixed
- **Several artists** (#127): a track tagged with more than one Artist showed only the first of them. All of them are
  now shown, in tag order ("al.so, Moses Yoofee, Robi"), in the track list, Now Playing, the queue and Concert
  mode; the column browser lists the track under each of its artists, and Library health compares their spellings
  one by one. A library scanned before needs *Load library* once to pick up the other artists.

## [0.23.1] - 2026-12-05

### Fixed
- **Start maximized** (#116): with *Start maximized* and *Hide the title bar* both on, clicks at the right edge of
  the window landed on the control next to the one under the mouse (GNOME, XWayland): the window buttons opened
  Radio, Diagnostics, About and Theme opened the keyboard shortcuts, and Concert mode's close button showed the
  format details. The window now opens at its normal size and is maximized once the page has loaded, the same way
  Super+↑ does it.

## [0.23.0] - 2026-12-04

### Added
- **Start maximized** (#116): **Keyboard shortcuts** → **Window** → **Start maximized** opens the window
  maximized from the next start, instead of maximizing it by hand (e.g. Super+↑) each time. Maximizing it again
  brings it back to its normal size. Off by default.

### Changed
- Docs: new screenshots of all main views (Library, Live, the queue by album, Concert mode, Radio, TIDAL, Library
  health, Diagnostics, themes), with an invented library; the README shows them in a screenshot section, Concert
  mode and the queue also in the feature list and the user guide. `tools/screenshots/make.py` takes them all again
  (see docs/development.md).

### Fixed
- **Fixed volume** (#118): a Linn device with *Internal volume control* switched off in its configuration showed
  a volume level (e.g. 45%) that changes nothing. Its slider is now greyed out and the label says *Fixed
  volume*, as in Linn's own apps; the mute button is hidden, and volume and mute commands aren't sent. Flou
  Player sees it from the device's Product attributes, which leave out "Volume" then.
- **F11 full screen stayed black** in a native Wayland window (GNOME, `QT_QPA_PLATFORM=wayland`) while the
  title bar is shown (#116). Qt 5 kept drawing the window into the off-screen picture it uses for its own
  title bar, which nobody shows once the bar is gone in full screen. In full screen the window is now drawn into
  itself again. With *Hide the title bar*, and on X11/XWayland, nothing changes.

## [0.22.0] - 2026-11-28

### Added
- **Queue by album** (#112): consecutive tracks of the same album are shown under one album row -- cover,
  album, album artist (or *Various Artists*), number of tracks and length -- as in the Linn app, with the
  track numbers below. Double-click the album row to play it, its × removes the whole album. The **Albums**
  button switches back to the plain list; the choice is remembered.
- **Device events:** the display follows a Linn/OpenHome output device the moment something changes on it
  (next track, play/pause, seek, volume, mute, source, standby, stream quality), the way the Linn app does:
  Flou Player subscribes to the device's events instead of only asking it every few seconds. While the events
  arrive, the device is no longer asked for these readings at all, which also takes load off slower devices.
  The device sends them to TCP port 8766 on this computer; where a firewall blocks that, everything works as
  before by asking the device (Diagnostics says which way it works, see
  [Troubleshooting](docs/troubleshooting.md#the-display-follows-the-device-only-every-few-seconds)).
- **Hide the title bar** (Keyboard shortcuts → Window, from the next start): more room for the music (#106).
  The header takes over: drag its empty parts or the track title to move the window, double-click to maximize,
  and three small buttons minimize, maximize and close it.
- Window shortcuts in the app window: **Ctrl/⌘+W** closes it, **F11** switches full screen.
- Concert mode **Low power** (the leaf button at the top right, remembered): no blurred backdrop, the time and
  the progress line move on in 10-second steps while playing, and the controls appear and fade without a
  transition. Between two tracks the window then hardly draws anything (#105).
- **Draw with the graphics card** (Keyboard shortcuts → Window, from the next start): takes load off the
  processor, above all in concert mode. Off by default, because some graphics drivers crash the app; if a start
  with it ends unexpectedly, Flou Player switches it off again by itself and says so. `FLOU_GPU=1` or
  `FLOU_GPU=0` still decide over the setting.
- Theme **Rams Dark**: the dark counterpart of Rams -- a black case, light print and the same orange signal
  colour, corners and type.
- Theme **Rams**, after Dieter Rams' Braun devices: a warm light grey case, black print, one orange signal
  colour, tight corners and a sans-serif type (the bundled Inter) instead of the monospace one.

### Fixed
- In the Queue view, Shuffle and Repeat now look pressed while they are on.
- After pressing a button (next, pause, ...) the queue display no longer waits for the next poll when a poll
  was already under way: the read the button asked for now follows right after it.
- Concert mode kept the processor busy (#105), also while paused: the app draws without the graphics card, and
  the blurred cover behind it was blurred again for every frame, while every second the progress line slid on in
  an animation that put the whole window together again. The cover is now blurred once and its faintness painted
  in, the line steps once a second, only what changed is written, and the header's clock behind concert mode
  rests. It looks the same (measured at 1920×1080 without GPU: from about 80 % of one core to about 6 % while
  playing and from 30 % to 4 % while paused, and the second step brought playing down to about a quarter of
  that again).
- The Queue view no longer builds its whole table again every 2 seconds while nothing in it changed.
- The elapsed and remaining time tick evenly. The device reports its position in whole seconds, rounded down,
  and each reading set the running clock back by up to a second, so some seconds stayed longer on the display
  than others. A reading close to the running clock now only confirms it, and with device events the position
  is known to a fraction of a second.

## [0.21.1] - 2026-11-09

### Changed
- Less work in the background, no change in what you see:
  - The check whether the media server changed (every 5 minutes) reads a small `library.meta.json` next to
    the saved library instead of parsing the whole library; the library is sent to the window as the file it is.
  - The queue poll looks the playing track up in the library only when the track or the list shown changes,
    and reads repeat/shuffle from the device every 10 seconds (at once after your own changes).
  - While the queue plays, the stream details and capabilities of the device are asked for when the track or
    source changes (and every 20 seconds), and the source poll rests while the queue poll reports the source.
  - Plain `uvicorn` instead of `uvicorn[standard]`; the packaged app leaves out more unused Qt modules.
- Development: the code is laid out by formatters and checked by linters, also in CI -- Ruff for Python,
  Prettier and ESLint for JavaScript and CSS (see [Development](docs/development.md#code-style-and-lint)).
  No change in what the app does.

### Fixed
- A cover or radio logo address with quotes or brackets in it could add CSS of its own to the page (radio
  logos come from the public station directory). Such characters are now encoded in every cover address.
- Library scan: tracks with the same title and album are no longer taken for the same track when the
  media server reports no length for them (for example two "Intro" on two "Greatest Hits").
- The queue no longer disappears (and the Queue view no longer closes) when the output device fails to answer
  a single poll: it takes three misses in a row, or the device saying it has no playlist.
- Moving the volume slider asks the device half as much: its volume range is no longer read again for every step.
- A new device search keeps the open folder in Live mode and the chosen devices instead of going back to "Home".
- A media key pressed shortly after the window reloaded is no longer lost.
- Browsing or scanning a media server that ignores the paging position and reports no total no longer runs
  for ever, and a server that leaves the counts empty no longer fails to browse.
- Device ids are encoded in every request; a device without a UDN gets an id that works in them.
- Replacing an outdated running instance closes its window properly instead of touching the window toolkit
  from a background thread.

## [0.21.0] - 2026-11-01

### Added
- **Concert mode** (status line icon, Ctrl/⌘+K) for a TV: the playing track full screen with a big
  cover, title, artist, album and year, the stream quality with a Hi-Res / Lossless badge, the position,
  the volume (step and dB) and the next track. The format details (codec, bit rate, genre, track number)
  can be switched on with the "i" button. Set in Inter (bundled, SIL Open Font License). Controls and
  pointer fade away when idle; Esc leaves it.

### Changed
- **Media keys and the panel's player controls (MPRIS) are now off by default.** Switch them on in the
  keyboard shortcuts overview (Ctrl/⌘+/ or F1) under *Media keys*; the choice is kept in
  `~/.cache/flou_player/media.json` and takes effect at once, without a restart. While it is off the app
  doesn't publish a player on D-Bus, report the playing track or wait for key presses.
- New app icon in graphite grey: a light grey ring with a gap where the blue stroke (the
  default theme's highlight) crosses it, instead of the blue background with the gold stroke.
- Lower idle load: about a third of the CPU wakeups with the window open and a seventh while it is
  minimized (measured with a simulated Linn playing its queue). The position display redraws once per second
  instead of four times and not at all while nothing plays; Concert mode only ticks while it is open; the
  media-key state is sent when something changes instead of every second (the panel's position runs on by
  itself); the background polls of the output device wait for a slow answer instead of piling up, and run
  slower while the window is hidden (they catch up at once when it comes back). The queue poll no longer reads
  the device's whole source list every 2 seconds, nor the volume slider its fixed characteristics every 4.
  Changing the queue works exactly as before.
- Docs: new screenshots of Live and Library mode with the new header and
  toolbar, plus new ones of the Radio and TIDAL views, in the README, the
  feature list and the user guide.

## [0.20.0] - 2026-10-24

### Added
- **Radio** (header icon): search internet radio stations by name or genre
  (free directory radio-browser.info, no login), keep favourites and add stream
  URLs of your own, and play or queue them on the Linn/OpenHome output device.
  The device fetches the stream itself, so it plays on with Flou Player
  closed. Playing on "This computer" is not supported yet. The search takes
  several words in any order (also across name, genre and country) and can be
  cleared with a button, Esc or by emptying the box. **Browse** lists the
  directory's countries, genres and languages (with station counts) and
  searches by the one you pick, also combined and with words. Streams can
  be filtered by minimum bit rate and format (FLAC = lossless). The search
  bar can be folded away to leave more room for the list.
- **TIDAL** (header icon): log in to TIDAL (open the link shown, confirm the
  code), search artists, albums and tracks, open albums and artists, and play
  or queue them on the Linn/OpenHome output device. The device streams TIDAL
  itself with the TIDAL account stored on it (Linn app / Linn Account), so
  playback goes on when Flou Player is closed; the view shows whether the
  device has a TIDAL login. Tested on a Linn Majik DSM.

### Changed
- Less used functions (Library health, Keyboard shortcuts, Diagnostics, About,
  themes) moved from the header to the status line at the bottom. The header
  now has icons for **Live**, **Library** (folder icon), **TIDAL** and **Radio**
  (the Live and Library tabs left the toolbar). **Queue** is a button right of
  the output device dropdown, and the standby button sits right of the Pins
  button. **Load library**, **Cancel** and **Clear library** moved from the
  toolbar into the library panel that lists the titles.
- The position bar looks like a pixel LCD: elapsed and remaining time in
  5x7 dot-matrix digits (unlit dots faintly visible), the bar in blocks with a
  square handle. The time grid on the bar is gone.

### Fixed
- The toolbar's content now lines up with the panels below it (same side
  padding) instead of sticking out 8 px on each side.
- **Searching for devices can no longer hang** (e.g. after a network outage, when
  a device still answered the search but not its description): the devices'
  descriptions are read in parallel and given up on after 15 seconds, and
  **Search devices** turns into **Cancel search** while a search runs.
- The label of the active Live/Library/Queue tab was unreadable while the
  mouse was over it (text and background in the same colour).
- Volume on plain UPnP players (Marantz/Denon HEOS, Sonos): reading and setting
  it now sends the `text/xml; charset="utf-8"` content type these players
  require, as playback already did; before, they could answer
  "400 Bad Request".
- An unexpected error in the background service now shows as a readable
  message (status and text) instead of a JSON parse error, and a refused
  request shows the reason instead of "[object Object]".

### Security
- The background service only answers Flou Player's own window (and scripts on
  this computer): requests from other web pages open in a browser -- a form
  post, an embedded image, a foreign host name pointed at 127.0.0.1 -- are
  refused. Before, any web page could e.g. skip tracks, log out of TIDAL or
  quit the app.

### Changed
- Docs: new screenshots of Live and Library mode, plus Library health,
  Diagnostics and the theme picker, in the feature list and the user guide.
  The Library mode screenshot shows the new pixel LCD position bar.

## [0.19.0] - 2026-10-20

### Added
- **Server-wide search in Live mode**: Enter in the search field searches the
  whole media server (ContentDirectory Search, e.g. MinimServer) for albums and
  tracks by title, artist or album. The results open like a folder, with each
  album's tracks in track order; **×** in the search field (or **Esc**) leaves
  the search and returns to the folder you were in. Typing still filters the
  open folder.
- Library mode notices when the music on the media server has changed since
  the scan (the server's SystemUpdateID, raised e.g. after MinimServer rescans)
  and offers **Reload library** above the album list; "×" hides the note
  until the server changes again. Needs one fresh scan with this version.
- Docs: a [feature list](docs/features.md) with everything Flou Player can do
  and what is tested on real hardware.

### Changed
- Header icons: Library health now has a tag icon, Diagnostics the pulse icon.

### Fixed
- In Live mode the search field lined up a few pixels too far right (an empty
  library button box was still taking space); it now aligns with the tabs.

## [0.18.0] - 2026-10-20

### Added
- **Media keys** and the panel's player controls (MPRIS, Linux): play/pause,
  next, previous and stop from the keyboard, the sound menu or player widgets,
  also with the window in the background; the panel shows the current track
  and cover.
- **Clear library** button next to "Load library": deletes the saved library
  from disk and empties the list (the music on the server is not touched).
- **Cancel** button while a library scan is running; a cancelled scan keeps
  nothing.
- The Diagnostics log records every library scan: tracks and folders found,
  duration, what was skipped (same URL, same tags, not audio, looping or too
  deep folders), unreadable folders, and cancel/clear actions.
- Getting-started guide: step-by-step instructions for downloading the code from
  GitHub and installing it, and a troubleshooting section for devices that are
  found but do not play (Marantz/HEOS, Sonos) with a table of UPnP error codes.
- The **Queue** tab has a tooltip explaining that the queue lives on the output device (OpenHome Playlist) and what it does.

### Changed
- Docs: the device queue and Pause are now marked as tested on a Linn Majik DSM.
- Double-click on a Linn/OpenHome device plays through the device's own queue:
  the album replaces the queue and plays from the clicked track, gapless and
  on its own even when Flou Player is closed. Other devices play the single
  track as before; if the queue fails, Flou Player falls back to that too.
- Live mode hides Clear library (and Cancel); the Queue tab is set apart from Live/Library by a divider.
- The Live and Library (cached) modes are now tabs next to Queue; the separate Live/Cached switch is gone.
- Load library, Cancel and Clear library are now one joined button group.

### Fixed
- Pause now also reaches the device when it accepts the OpenHome pause but keeps
  playing, and the Pause button is only greyed out for sources that really cannot pause (e.g. radio), not for the device queue or our own list.
- Active buttons (Live/Library/Queue tab, Library health, mute, the
  selected facet and health check) are now filled with the theme's accent
  colour, so they stand out in every theme. The playing track gets a coloured
  side bar.
- Playing on Marantz/Denon (HEOS) and Sonos failed with "400 Bad Request ...
  /AVTransport/ctrl": the SOAP requests are now sent as
  `text/xml; charset="utf-8"` (upnpclient omits the charset), and the track
  metadata falls back to a minimal rebuilt DIDL before being dropped. HTTP-level
  refusals now name the status, URL and the device's answer in the error. Not
  tried on real hardware.
- Playing on plain UPnP AV renderers (Marantz, Sonos): the player is stopped
  first, a refused DIDL metadata is retried without it, *Play* is retried a few
  times when the device answers "701 Transition not available" while it loads,
  and errors show the UPnP code and description (for example
  `SetAVTransportURI failed: UPnP error 714 (Illegal MIME-type)`) instead of a
  bare tuple. Not tried on real hardware.
- A scan could run away on servers whose folder tree loops (a folder listing
  itself again under a new object id) and report tens of thousands of tracks
  for a library of a thousand. The scan now stops descending when a folder
  title repeats along the path, when the tree gets too deep, or when thousands
  of folders in a row bring no new track (the result then carries a warning).
- Tracks were found many times on servers like Jellyfin, which list the same
  file under several views with different object ids and stream URLs. Tracks
  are now also merged by title, album, artist, track number and duration.
- Without a by-folder view the scan walked every view (Artist, Genre, Composer
  ...) and still counted a library of 1400 files as 13000 tracks, because the
  copies differed in artist, track number or duration format. It now prefers a
  flat "Songs"/"Tracks" view, then the "Albums" view, and merges copies by title,
  album and duration in seconds. The Diagnostics log lists the server's top-level
  folders.
- A server that simply lists every track in several views (Artist, Genre ...)
  no longer gets a scan "error" when the scan ends after thousands of folders
  without a new track: that is now a plain log note, and the error and the toast
  stay for real loops. View names such as "[Folders]" are matched ignoring
  brackets and spaces.
- Videos and photos on servers that mix them into the music tree are no longer
  counted as tracks.
- A "Folders" view one level down (Jellyfin: Music > Folders) is now found and
  scanned alone instead of walking every view.

## [0.17.0] - 2026-10-19

### Added
- **Interface zoom**: Ctrl/⌘+Plus, Ctrl/⌘+Minus and Ctrl/⌘+0 scale the whole
  window from 75 % to 300 % (remembered), for screens where everything looks
  tiny.
- `FLOU_SCALE=1.5` forces a Qt scale factor for the app window.

### Fixed
- On HiDPI screens under GNOME the app window came up far too small: Qt's
  automatic screen scaling is now switched on (unless you set it yourself).
  This could not be tried on a GNOME desktop here, so the zoom is the fallback.

## [0.16.1] - 2026-10-19

### Changed
- The Health view is opened from a pulse icon in the header icon bar instead of
  a third tab next to Library and Queue; the icon is highlighted while it is
  open and toggles back to the library.

## [0.16.0] - 2026-10-19

### Added
- **Library health**: a Health tab that checks the scanned library for
  incomplete or inconsistent tags -- Album Artist without Artist (and the other
  way round), albums with neither, missing album titles, no or partial cover
  art, missing / repeated / skipped track numbers, duplicate titles, an album
  split into versions with and without Album Artist, names that differ only by
  spelling, mixed lossless and lossy tracks, and missing year, genre or format
  information. Click a check for the affected albums, click an album to jump to
  it, *Copy list* copies the findings as tab-separated text.

## [0.15.1] - 2026-10-19

### Added
- A "How this was built" note in the README and in `docs/how-it-works.md`, and
  a line in the About dialog: the app was developed with AI assistance (Claude
  Code (Anthropic)) under the direction of the author, and many device features
  are not verified on hardware other than the author's.

### Added
- Tests for Ctrl+←/→ (next/previous track) in the cached library, with a filter
  active, and in Live mode.

## [0.15.0] - 2026-10-18

### Added
- **Keyboard shortcut overview**: press Ctrl/⌘+/ or F1 (or click the keyboard
  button in the header) for an overlay listing all shortcuts; Esc closes it.
  While it is open the playback keys are ignored.

## [0.14.2] - 2026-10-18

### Changed
- Volume readout: the step number is now bold and larger, with the dB value
  after it in smaller type, instead of "33 · -48.1 dB" in one line.

## [0.14.1] - 2026-10-18

### Changed
- The volume readout now shows the device's volume **step first**, as the Linn
  does, and the dB value after it (`33 · -48.1 dB`), instead of only the dB
  value. The dB part is calculated from the device's own characteristics and
  is an indication, not a measurement. Devices without dB values keep showing a
  percentage.

## [0.14.0] - 2026-10-18

### Added
- **Quality filter** above the album list: show only Hi-Res, CD quality,
  Lossless (both) or Lossy tracks, in the cached library and in Live mode. The
  quality is derived from the format and the sample rate / bit depth the server
  reports.

### Changed
- README: new screenshot of the Cached mode.

## [0.13.0] - 2026-10-18

### Changed
- The albums in the cached library are now ordered by **Album Artist**, then by
  album title, instead of alphabetically by album title. Untagged albums are
  sorted by their artist, albums without any artist last.

## [0.12.3] - 2026-10-18

### Fixed
- **Shuffle** and **Repeat** in the Queue tab: the command failed with
  "'bool' object has no attribute 'lower'" (the UPnP client wants booleans as
  strings, as with Mute). Found while writing tests for the queue.

### Changed
- Internal: the backend `main.py` (900 lines) is split into modules by topic
  (`devices`, `openhome`, `control`, `library`, `transcode`, `playlist`, ...);
  the API is unchanged (same 27 routes). The build ID now also covers all
  backend files. See [docs/development.md](docs/development.md#backend-files).
- More tests: the device queue, the app's ping/page endpoints and transcoding's
  URL check.

## [0.12.2] - 2026-10-18

### Changed
- Internal: the 1450-line `app.js` is split into ten files by topic (`core.js`,
  `devices.js`, `library.js`, `playback.js`, `live.js`, ...); no change in
  behaviour. See [docs/development.md](docs/development.md#frontend-files).

## [0.12.1] - 2026-10-18

### Added
- **Automated tests** (`pytest`): the backend endpoints against fake UPnP
  devices, and the page in headless Chromium with a mocked API, plus a GitHub
  Actions workflow that runs them on every pull request. See
  [docs/development.md](docs/development.md).

### Fixed
- In Live mode, going back (Backspace or the path bar) or opening another
  folder while a folder was still loading left the view stuck on "Loading ..."
  (found by the new tests).

## [0.12.0] - 2026-10-18

### Changed
- The status text (for example "13064 tracks (cached, ...)" or the live
  server's name) moved from the toolbar to a status line at the very bottom of
  the window. The search field now uses the freed space in the toolbar.

## [0.11.0] - 2026-10-18

### Added
- **Keyboard control** of playback: Space for play/pause, Shift+←/→ to seek,
  Ctrl+←/→ for previous/next, Ctrl+↑/↓ for volume, Ctrl+M for mute and Ctrl+.
  for stop. Plain arrow keys and letters stay free for scrolling and the
  column type-ahead; the shortcuts are ignored while typing in a field, while
  a dialog is open and on focused buttons and sliders.

## [0.10.2] - 2026-10-18

### Fixed
- The remembered media server and output device still weren't shown in the
  dropdowns: the actual fix announced for 0.10.1 (redrawing the dropdown after
  the remembered device is applied) had been left out of that release by
  mistake. It is in now.
- If a remembered device doesn't come back at startup (slow, or you changed
  network), the app now searches once automatically, and the Diagnostics log
  says which remembered device was or wasn't found.

## [0.10.1] - 2026-10-18

### Fixed
- Remembering the media server and output device (0.10.0) didn't work: the
  restored choice was set internally but the dropdowns still showed "Select
  media server" / "Select output device", and picking the remembered device was
  ignored because it already counted as selected. The dropdowns now show the
  restored choice.

## [0.10.0] - 2026-10-18

### Added
- The chosen **media server and output device are remembered**. At startup the
  app reconnects to the devices it knew by their description URL (no network
  search) and selects them again; in Live mode the server's top level opens
  right away. If none of them answers, it falls back to one automatic search.
  *Search devices* still refreshes the list.

### Changed
- README: new screenshots of the Live and the Cached mode.

## [0.9.0] - 2026-10-18

### Added
- **Standby / wake** button next to the Source dropdown (OpenHome devices); it
  shows and follows the device's state.
- The transport buttons **grey out what the active source can't do** (pause
  and skip on live radio), based on the device's capabilities.
- **Firmware status** (installed version, update available or not) in the
  Diagnostics *Device info* and in the copied report. Read-only.

## [0.8.0] - 2026-10-18

### Changed
- The **Source** dropdown and the **Pins** button moved from the header into
  the toolbar, right next to the output device they belong to.
- The pins button shows a pushpin instead of a star.

## [0.7.0] - 2026-10-18

### Changed
- In the track list the **Album Artist** now stands next to the cover (for
  albums without that tag, the artist if all tracks share one), and the
  separate Album Artist column is gone. The **Artist** column is hidden by
  default and can be switched on under *Columns*. The column choice starts
  fresh with these defaults.

### Fixed
- The **Now Playing** button did nothing in Live mode once you had left the
  playing track's folder; it now opens that folder and scrolls to the track.
- Tracks started from the device queue (**▶ Play all**, **+ Queue**) now get
  the ▶ marker and enable the Now Playing button too, by matching the queue
  entry to the library track.

## [0.6.0] - 2026-10-18

### Changed
- The **Now Playing panel is gone**: it mostly repeated the title display. The
  library now uses the full window width. The title display in the header
  shows a small cover (click for full size) next to title, artist and album,
  with the stream quality as a third line; the Diagnostics button (with its
  error badge) moved next to the About button.
- The status text ("Now playing", "Not connected") was dropped.

### Fixed
- Play, pause, stop, next and previous failed with "701 Transition not
  available" while the device was on a source other than its Playlist (Radio,
  AirPlay, an input). They now go to the device's own OpenHome Transport
  service, which controls whatever source is active; next/previous also act on
  the device itself in that case instead of stepping through the track list.

## [0.5.1] - 2026-10-18

### Changed
- The Source dropdown and the pins moved from the Now Playing panel into the
  header, next to the volume slider; pins are a star button with a menu.

### Fixed
- **Mute** failed on every click with "'bool' object has no attribute 'lower'":
  the UPnP client wants boolean arguments as strings.
- Switching **source** or playing a **pin** did nothing while the device was in
  standby; the device is now woken first.
- The Source dropdown could snap back to the old source right after a change,
  before the device had switched. Switching a source or playing a pin now also
  shows a short confirmation.
- Device search sometimes missed the media server: the SSDP replies are UDP and
  get lost now and then, so the search now runs two passes at once and merges
  the results.
- The About dialog and the Diagnostics report showed no dependency versions in
  the installed app; the build now bundles the package metadata.

## [0.5.0] - 2026-10-18

### Added
- **Source selection** for Linn/OpenHome devices: a Source dropdown in the Now
  Playing panel switches between the device's inputs (Playlist, Radio, Analog,
  Songcast, HDMI ...) and follows changes made from other controllers.
- **Pins**: the device's pins (favourite radio stations, playlists, inputs) are
  listed in the Now Playing panel; a click plays one.
- **Mute** button next to the volume slider (OpenHome devices); it follows the
  device's mute state.
- **Stream quality from the device** (codec, sample rate, bit depth, bit rate)
  under the title in the Now Playing panel, also for sources that don't come
  from the media server, such as radio.
- Documentation for all of the above.

### Changed
- README: explains why Flou Player exists as an alternative to the Linn app.
- The screenshot is shown only in the README, no longer in the docs pages.

> The new device features follow the OpenHome service definitions (Product,
> Pins, Info, Volume) and are **not verified against real hardware**.

## [0.4.0] - 2026-10-18

### Added
- **Live browsing** of the media server, folder by folder like the Linn app,
  next to the cached full-library scan; a `Live | Cached` switch in the
  toolbar (Live is the default).
- New app icon: a Phi on the blue tile with a champagne-gold stroke.
- Documentation under `docs/` (getting started, user guide, troubleshooting,
  how it works, releasing) and a fresh screenshot.
- Version handling: `CHANGELOG.md`, `packaging/release.sh`, and the About
  dialog now shows the version, build, source commit and a changelog link.

### Changed
- The Library/Queue tabs moved into the toolbar, so the library panel and the
  Now Playing panel start at the same height.
- Long track titles no longer push the track list below the cover; the list
  scrolls sideways instead.
- The README is shorter and points to the documentation.

### Removed
- Unused source-switching code in the backend.

## [0.3.0] and earlier

No changelog was kept before 0.4.0; see the
[git history](https://github.com/romansellke/flouplayer/commits/main). By 0.3.0
Flou Player had: SSDP discovery of media servers and Linn/OpenHome output
devices; a scanned, disk-cached library with an Album Artist/Artist/Album/Year
column browser and search; local playback with on-the-fly FLAC conversion;
the OpenHome queue tab; a position/seek bar and a live dB volume readout; a
Diagnostics log and About dialog; 17 colour themes; installable Linux app
packaging; and the GPL-3.0-or-later license.

[Unreleased]: https://github.com/romansellke/flouplayer/compare/v0.26.0...HEAD
[0.26.0]: https://github.com/romansellke/flouplayer/compare/v0.25.0...v0.26.0
[0.25.0]: https://github.com/romansellke/flouplayer/compare/v0.24.0...v0.25.0
[0.24.0]: https://github.com/romansellke/flouplayer/compare/v0.23.1...v0.24.0
[0.23.1]: https://github.com/romansellke/flouplayer/compare/v0.23.0...v0.23.1
[0.23.0]: https://github.com/romansellke/flouplayer/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/romansellke/flouplayer/compare/v0.21.1...v0.22.0
[0.21.1]: https://github.com/romansellke/flouplayer/compare/v0.21.0...v0.21.1
[0.21.0]: https://github.com/romansellke/flouplayer/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/romansellke/flouplayer/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/romansellke/flouplayer/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/romansellke/flouplayer/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/romansellke/flouplayer/compare/v0.16.1...v0.17.0
[0.16.1]: https://github.com/romansellke/flouplayer/compare/v0.16.0...v0.16.1
[0.16.0]: https://github.com/romansellke/flouplayer/compare/v0.15.1...v0.16.0
[0.15.1]: https://github.com/romansellke/flouplayer/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/romansellke/flouplayer/compare/v0.14.2...v0.15.0
[0.14.2]: https://github.com/romansellke/flouplayer/compare/v0.14.1...v0.14.2
[0.14.1]: https://github.com/romansellke/flouplayer/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/romansellke/flouplayer/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/romansellke/flouplayer/compare/v0.12.3...v0.13.0
[0.12.3]: https://github.com/romansellke/flouplayer/compare/v0.12.2...v0.12.3
[0.12.2]: https://github.com/romansellke/flouplayer/compare/v0.12.1...v0.12.2
[0.12.1]: https://github.com/romansellke/flouplayer/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/romansellke/flouplayer/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/romansellke/flouplayer/compare/v0.10.2...v0.11.0
[0.10.2]: https://github.com/romansellke/flouplayer/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/romansellke/flouplayer/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/romansellke/flouplayer/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/romansellke/flouplayer/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/romansellke/flouplayer/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/romansellke/flouplayer/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/romansellke/flouplayer/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/romansellke/flouplayer/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/romansellke/flouplayer/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/romansellke/flouplayer/releases/tag/v0.4.0

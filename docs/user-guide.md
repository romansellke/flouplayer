# User guide

## The window

- **Header:** at the left the transport buttons (previous, play, pause, stop, next), apart from them the
  volume: the mute button, a thin slider filled up to the level, and the level as a large figure with the dB
  under it; under them the elapsed time, large, with the track's length beside it. At the right the **Queue**
  with its number of tracks beside the icon, then, apart from it by a thin line, the view icons: **Live** (folder
  tree), **Library** (folder), **TIDAL** and **Radio**; under them the remaining time. In the middle, over both rows, the display of the current track: the cover
  (click it to see it full size), the title, artist and album, and the stream quality. In a narrow window the
  cover and the title get a row of their own. Under all of it the **position bar**: a thin seek line that shows
  its handle while the pointer is on it. **Keyboard shortcuts** → **Position
  bar** → **Times as dot-matrix digits** shows the times as dot-matrix digits,
  like a pixel LCD, with a seek bar in blocks between them instead
  (remembered; off by default).
- **Library panel:** at its top, next to the title, the **search field**, and
  the list controls. **Load library** is there until a library is scanned
  (and shows the running scan with **Cancel**); after that, scanning again,
  **Clear library** and **Columns** are in the **⋯** menu.
- **Status line** (very bottom of the window): at its left the **device
  chip** with the chosen media server and output device (a dot shows whether
  the output device is on or in standby). A Linn/OpenHome player is named by
  its room, as in the Linn app ("Living room · Majik DSM"). The media server shows its own
  icon there, as in the picker (the server symbol where it has none, or it
  doesn't load). Where the output device names its
  maker with a logo -- a Linn device does -- the **maker's logo** stands in
  place of the output device icon, before its name: Flou Player fetches it once
  and draws it in the chip's colour where its background is clear (Linn's
  emblem over the word, a little taller than the text). Where the device names
  no logo, or it can't be fetched, the icon stays; the log in the Diagnostics
  dialog says why. A click on the chip opens the **device menu**
  above it: the media server and output device pickers (with each device's own
  icon, taken from its UPnP description), the output device's **Source**
  dropdown, **Pins** and **power** button (OpenHome devices), and **Search
  devices**. Esc or a click elsewhere closes it. While no device is chosen
  (the first start) the chip is highlighted and the menu opens by itself.
  Next to the chip: what is loaded -- in Library mode the number of tracks and
  when the library was scanned. At its right end are the less used functions:
  **Library health**, **Keyboard shortcuts**, **Diagnostics**, **About** and the
  **theme** picker.
- **Main area:** the library (column browser plus album list) or the queue,
  using the full window width. On very narrow windows the header wraps and
  the columns stack.

### Without the title bar

For more room, the window can open without its title bar: **Keyboard
shortcuts** (status line) → **Window** → **Hide the title bar**. It takes
effect the next time Flou Player starts. The header then stands in for the
title bar:

- **Move** the window by dragging an empty part of the header or the track
  title in the middle of it; **double-click** there to maximize it or bring it
  back.
- Three small buttons at the right end of the header **minimize**,
  **maximize** and **close** the window.
- **Ctrl/⌘+W** closes the window, **F11** switches full screen (these work
  with the title bar too).
- A window without a title bar has no edges to resize it by: maximize it, or
  use the desktop's own way (GNOME: Super+middle mouse button drag, or Alt+F8).
  The desktop's window shortcuts keep working as well (GNOME: Super+H
  minimizes, Super+↑ maximizes).

Flou Player moves the window itself while you drag. That works under X11 and
under GNOME on Wayland, where the window runs through XWayland. If you force
Qt onto Wayland directly (`QT_QPA_PLATFORM=wayland`), Wayland doesn't let an
app place its window; move it with Super+drag instead.

In a normal browser tab (when the app window couldn't open) these options are
not shown.

### Starting maximized

**Keyboard shortcuts** → **Window** → **Start maximized** opens the window
maximized from the next start, so it no longer needs Super+↑ (or a
double-click on the title bar) each time. Maximizing it again brings it back
to its normal size. Off by default.

### Drawing with the graphics card

**Keyboard shortcuts** → **Window** → **Draw with the graphics card** lets the
window draw with the graphics card from the next start, which takes load off
the processor (above all in concert mode). It is off by default because some
graphics drivers crash the app; should a start with it end unexpectedly, Flou
Player switches it off again by itself and says so there.

## Live or cached library

The **Live** and **Library** icons in the header choose how the library is shown (Library = the cached scan).
The choice is remembered.

### Live (default)

![Live mode](screenshot.png)

Browses the media server folder by folder, like the Linn app. Whatever
structure the server offers -- Artists, Albums, Genres, Folders, ... -- is
what you see.

- Click a folder card to open it. The path bar above the list shows where
  you are; click any part of it to jump back, or press **Backspace** /
  **Alt+←** to go one folder up.
- A folder that contains tracks is shown as an album block with cover and
  track table.
- Typing in the search field filters the current folder. Press **Enter** to
  search the **whole media server** instead (its own search, e.g. MinimServer):
  the results -- matching albums and tracks, by title, artist or album --
  show up as a folder of their own (*Home › Search "..."*). Albums open as
  usual and the path bar leads back to the results. **×** in the search field
  (or **Esc**) leaves the search and returns to the folder you were in.
  Servers without a search function say so.
- Large folders load in steps of 300 entries; use **Load more** at the end.
- **Artist header** (off by default): with **Keyboard shortcuts** → **Covers**
  → **Artist header in Live browsing** on, a folder that has a picture of its
  own and holds more folders -- an artist from a server with artist pictures,
  such as kantele -- shows the picture and its name above its albums, over a
  blurred, darkened enlargement of the picture (like the Linn app). Click the
  picture to see it full size. Albums and search results get no header, and
  neither does the cached Library, which has no artist pictures.
- Nothing is scanned or stored: the view is always current and starts
  instantly.

Next/Previous step through the folder that is currently open. *Now Playing*
returns to the folder a playing track was started from, as long as you
browsed it in this session.

### Library (cached)

![Library mode](screenshot-cached.png)

Scans the whole library once and keeps it on disk, which allows the
iTunes-style column browser and instant searching across everything.

1. Select the media server and click **Load library**. The scan runs in
   parallel; the number of tracks found so far is shown while it works.
2. The result is saved to `~/.cache/flou_player/library.json` and reloaded
   automatically on the next start. Choose **⋯ → Load library** whenever
   you want to refresh it, for example after adding new music.
   Flou Player also notices by itself when the music on the server has
   changed since the scan (the server's update counter, which MinimServer
   raises after it has rescanned its folders): a note above the album list
   then offers **Reload library**; **×** hides it until the server changes
   again. It is checked when the library is shown and every five minutes.
   Servers that don't report changes get no note; a library scanned with an
   older Flou Player version needs one fresh scan first.
3. **Cancel** (shown while the scan runs) stops it and discards the result.
   **⋯ → Clear library** deletes the saved library and empties the list -- use it
   when a scan went wrong, then load the library again.

## Browsing the cached library

- **Column browser:** Album Artist, Artist, Album and Year. Each column only
  shows values that still match the other selections, with a correct count
  (albums for Album Artist/Artist/Year, tracks for Album). "All ..." resets
  a column. Album Artist shows the tag exactly as the server delivers it --
  tracks without an album-artist tag don't appear under any Album Artist
  entry. A track tagged with several artists or album artists is listed under
  each of them, and the album, the track list and Now Playing show all of
  them, as they show all genres of a track with several.
- **Type-ahead:** click a column and type letters to jump to the first entry
  starting with them; Enter selects it, Escape clears the highlight.
- **Collapse the browser** with the **Browser** button (Ctrl/⌘+B) to give
  the album list the full height. The current selection keeps filtering
  while hidden; the state is remembered.
- **Quality filter:** the dropdown above the album list shows only tracks of
  one audio quality -- *Hi-Res* (lossless above 16 bit or 48 kHz), *CD quality*
  (lossless up to 16 bit and 48 kHz), *Lossless* (both) or *Lossy* (MP3, AAC,
  Ogg, ...). It works in the cached library (the columns and counts follow it)
  and in Live mode (within the open folder), together with the search. The
  quality comes from the file's format and the sample rate / bit depth the
  server reports; tracks where it can't be told appear only under *All
  qualities*.
- **Several CDs:** an album of several CDs is listed disc by disc, under
  "CD 1", "CD 2" ... The disc comes from the server or, as MinimServer sends
  none, from the file name (`2-01 Title.flac`) or folder (`CD 2`).
- **Album order:** albums are sorted by Album Artist (the name shown next to
  the cover; for albums without that tag the artist, if all tracks share one),
  then by album title. Albums with no artist information at all come last.
- **All albums at a glance:** with nothing selected, the whole library is
  listed. The list is built in chunks as you scroll, so very large libraries
  stay responsive. Only the album list scrolls -- header, column browser and
  status line stay fixed.
- **Search** (Ctrl/⌘+F) filters on title, artist, album artist, album, genre
  and year of the loaded library.
- Albums are grouped by album name **and** album artist, so same-named albums
  by different artists stay separate. Duplicates (same playback URL, or same
  title, album and length in another of the server's views) are removed.

## The album list

- **Covers slider:** scales the album covers (remembered). Clicking any cover
  -- in the list or in Now Playing -- opens it full size (click or Esc to
  close).
- **Cover shape:** covers fill their square, so a cover that isn't square is
  cut off at the edges. **Keyboard shortcuts** → **Covers** → **Show covers in
  their original shape** shows such a cover whole instead, with room beside or
  above it (remembered; off by default). This applies to the album list, Live
  browsing, the queue, Now Playing and Concert mode. Such a cover sits next to
  its title: at the bottom left above it in the album grid and in Live
  browsing, at the top beside it in the album list. **Centered**, just below
  the option, puts it in the middle of its square instead (remembered).
- **Album Artist** stands next to the cover, with the album title and year
  (for an album without that tag, the artist if all its tracks share one).
- **⋯ → Columns:** toggles Quality, Bitrate, Time, Artist, Genre and Year
  in the track table (remembered). Quality and Time are on by default; the
  Artist column is hidden by default, since the Album Artist is already shown
  next to the cover. The Quality column shows the sample rate and bit depth,
  where the server supplies them.
- **Now playing:** the playing track shows a ▶ instead of its track number and
  is highlighted. This also works for tracks started from the device queue.
  The **▶ Now Playing** button (Ctrl/⌘+L) scrolls to the track; if the current
  filters or search hide it (cached library), or you have since left its
  folder (Live), it first switches back to its album or folder.
- **Right-click** a track or an album to inspect its raw metadata.
- **Discogs:** the record icon beside an album's **▶** and **+ Queue** (shown
  while the pointer is on the album) opens a Discogs search for it in your
  browser: album artist and title, without edition notes like "(Remastered
  2011)", and without the artist for "Various Artists". The album itself is
  usually the first hit. The same icon is beside an album's row in the queue
  and, while the pointer is on the display, beside artist · album in the
  header, for what is playing. Flou Player itself sends nothing to Discogs.
- Long track titles don't wrap under the cover: the track table scrolls
  sideways instead.

## Playing music

- **Double-click** a track to play it on the selected output device.
  - On **Linn/OpenHome** devices the track's album replaces the device's
    queue and plays from that track. The device then plays on by itself:
    gapless, and also when Flou Player is closed; Previous/Next step through
    the album. If the queue can't be used, the single track is played as
    below (noted in Diagnostics).
  - On other devices (Marantz, Sonos, ...) and "This computer" the single
    track plays; when it ends, the next one from the currently displayed list
    starts automatically (detected by polling the position, so Flou Player has
    to stay open; stopping playback yourself does not trigger this).
- Play, pause, stop, next, previous and the **position bar** work through
  the standard UPnP services. On Linn/OpenHome devices the transport buttons
  use the device's own Transport service, so they also work while another
  source (Radio, AirPlay, an input) is active; then next/previous skip on
  the device rather than in the track list. Seeking works on UPnP renderers, the device
  queue and local playback.
- The position bar shows elapsed, total and remaining time, updated by polling.

### Volume

The slider prefers the OpenHome Volume service (typical for Linn devices). It is
filled up to the level and shows its knob while the pointer is on it. At its right
stands the device's volume **step, as the Linn shows it**, as a large figure, with
the **dB** it works out to in small type under it, for example **33** above
−48.1 dB. The dB value is calculated from the
device's own characteristics (the step where the gain is 0 dB, and the size of
a step) and is an indication, not a measurement. Without that service the
slider falls back to the standard UPnP 0-100% range. Changes are ramped in small steps, so clicks and fast
drags don't cause sudden jumps; the mouse wheel moves one step at a time
(Shift = 5), and the slider follows changes made from other controllers.

If the device's own volume control is switched off (Linn: *Internal volume control* off in its
configuration, the level is then set on an amplifier after it), the slider is greyed out and the label
reads **Fixed volume**, as in Linn's own apps. The mute button is hidden then.

### Local playback

Choose **This computer (local speakers)** as the output device to play
through the computer's own sound output, using the app window's built-in
HTML5 audio. No UPnP renderer is needed, which is handy for testing.

- FLAC (including hi-res), WAV, MP3 and Ogg play directly.
- AAC/ALAC (`.m4a`) and other formats ffmpeg can read are converted to FLAC
  on the fly (PyAV/ffmpeg; lossless for ALAC, hi-res stays hi-res).
  Seeking isn't possible within such converted tracks.
- Raw PCM streams (`audio/L16`) can't be played locally.
- If the server offers several variants of a track, the app picks one it can
  play directly. Auto-advance skips tracks it can't play at all.

### AirPlay speakers

Flou Player has no AirPlay output device of its own, but Linux can offer an
AirPlay speaker (AirPort Express, HomePod, an AirPlay amplifier, ...) as an
ordinary sound output. Choose it in the system's sound settings, and
**This computer (local speakers)** plays there. Flou Player itself does
nothing special for this, so everything from [Local playback](#local-playback)
applies.

With **PipeWire** (Linux Mint 22, Ubuntu 22.10 and later, Arch Linux), the
speakers on the network can be found automatically. Create
`~/.config/pipewire/pipewire.conf.d/raop-discover.conf`:

```
context.modules = [
    { name = libpipewire-module-raop-discover }
]
```

and restart PipeWire (or log out and in again):

```
systemctl --user restart pipewire pipewire-pulse
```

Each AirPlay speaker then shows up as an output in the sound settings
(`pactl list short sinks` lists them as `raop_sink...`). Finding them needs
the `avahi-daemon` running.

If a speaker isn't found, or should always be there under a fixed name, it can
be added by its address instead, in the same file (example for an AirPort
Express; replace the IP address and names with your own):

```
context.modules = [
    { name = libpipewire-module-raop-sink
      args = {
          raop.ip = "192.168.1.50"
          raop.port = 7000
          raop.name = "AirPort Express"
          raop.hostname = "AirPort-Express"
          raop.transport = "udp"
          raop.encryption.type = "auth_setup"
          raop.audio.codec = "PCM"
          node.description = "AirPort Express"
      }
    }
]
```

Give the speaker a fixed IP address in the router, or this entry stops
working when the address changes. With **PulseAudio** instead of PipeWire
(e.g. Linux Mint 21), install `pulseaudio-module-raop` and load
`module-raop-discover` (`pactl load-module module-raop-discover`).

Good to know:

- This is AirPlay 1: the sound reaches the speaker as **44.1 kHz / 16 bit**.
  Hi-res tracks are converted down on the way.
- The speaker plays about **two seconds behind**, so the position bar and
  the time run ahead of what you hear, and pause and seeking take a moment to
  be heard.
- Flou Player's volume slider and the volume of the AirPlay output in the
  system both apply.
- As with all local playback, the next track only starts while Flou Player is
  open, and Radio and TIDAL don't play there.
- If no sound arrives, a firewall on the computer may be blocking it: finding
  the speakers needs mDNS (UDP port 5353), and the speaker answers over UDP.
- A **Linn** device also accepts AirPlay, but choose it directly as the output
  device instead: then it plays the original files, gapless and in full
  quality.

## Concert mode

For a TV or a screen across the room: the **Concert mode** icon (first icon in
the status line, or **Ctrl/⌘+K**) shows only what matters about the playing
track, large and calm:

![Concert mode](screenshot-concert.png)

- the **cover**, big, and the title, artist, album and year next to it, on a
  soft blurred backdrop of the cover;
- the **stream quality** the device reports -- sample rate and bit depth, with a
  **Hi-Res** or **Lossless** badge where it applies. The **i** button at the top
  right adds the format details (codec, bit rate, genre, track number); the
  choice is remembered;
- the elapsed and remaining time with a thin progress line, and **Next** at the
  bottom (the following track of the queue or list), the **volume** (the device's
  step and the dB it works out to, or *Muted*) and the output device;
- previous / play-pause / next buttons. Like the pointer, they fade away after
  a few seconds without movement and come back when you move the mouse.
- **Low power** (the leaf button at the top right; remembered) for a computer
  that should stay cool and quiet: no blurred backdrop, the time and the
  progress line move on in 10-second steps while playing (paused, they show
  exactly where it stopped), and the controls come and go without fading.
  For even less load, let the app draw with the graphics card (Keyboard
  shortcuts → Window → **Draw with the graphics card**, see
  [Troubleshooting](troubleshooting.md#the-app-crashes-segmentation-fault)).

Space, Ctrl/⌘+arrows and the other playback keys work as usual. **Esc** (or ×)
leaves the mode; it also fills the whole screen where the window allows it.

## Library health

![Library health](screenshot-health.png)

The **Health** view (the tag icon in the status line; click it again to go back)
checks the scanned library (Cached mode; load it first) for incomplete or
inconsistent tags. The list on the left shows each check with the
number of albums it found (a ✓ means nothing found; orange = probably wrong,
blue = good to know). Click a check to see the albums, and click a row to jump
to that album in the library. **Re-check** runs the checks again, **Copy list**
copies the selected check as tab-separated text (for a spreadsheet).

| Check | Finds |
| --- | --- |
| Album Artist, but Artist missing | tracks with an Album Artist tag but no Artist |
| Artist, but Album Artist missing | albums with Artists but no Album Artist tag at all |
| Neither Artist nor Album Artist | albums without any artist information |
| Album title missing | tracks without an album title |
| No cover art / Cover art on some tracks only | albums without cover, or with cover on some tracks |
| Track numbers missing, duplicated or with gaps | albums with incomplete or repeated numbering |
| Same title twice in one album | possible duplicate files |
| Same album with and without Album Artist | the album exists twice because only some tracks have the tag |
| Names that differ only by spelling | "The Beatles" / "Beatles", capitalisation, punctuation |
| Lossless and lossy tracks mixed | albums mixing both |
| Year missing / Different years within one album | years not set, or inconsistent |
| Genre missing | albums without a genre |
| Only one track | singles or incomplete albums |
| No format information | tracks without sample rate and bit depth |

Albums are told apart by title *and* Album Artist, as everywhere in the app.
The checks only read the tags the media server delivers; nothing is changed.
Fix the tags at the source (for example with a tag editor), then rescan.

## The queue (OpenHome playlist)

Hover over the **Queue** icon (in the header, at the left of the view icons) for a short explanation. The queue is not kept
by Flou Player: it is the playlist stored **on the output device**, so it
exists only on Linn/OpenHome devices (not on Marantz, Sonos or "This
computer"), keeps playing when the app is closed, and is shared with other
control apps.

On Linn/OpenHome devices the device's own playlist has its own **Queue** view
(Ctrl/⌘+Q toggles it); with another output device the icon is greyed out.

![The device queue](screenshot-queue.png)

- Lists the tracks with cover, artist, album, length and total time, with
  Shuffle, Repeat and Clear. Double-click a track to jump to it; `×` removes
  it.
- **Albums** (on by default, remembered): consecutive tracks of the same album
  are shown under one album row with the cover, album, album artist (or
  *Various Artists*), number of tracks and length, as in the Linn app. The
  tracks below it show their track number, and their artist only where it
  differs. Double-click the album row to play the album from its first track
  in the queue; its `×` removes the whole album. A single track of an album
  stays a plain row. Switch **Albums** off for the plain list.
- Add from the library with **+** on a track, **+ Queue** on an album, **▶**
  on an album (replaces the queue and plays), or **▶ Play all** /
  **+ Queue all** for everything currently shown.
- While the queue is the active source, the transport buttons control it and
  the device advances by itself.

> The queue is tested on a Linn Majik DSM.

## Radio

![Radio](screenshot-radio.png)

The **Radio** icon in the header opens the Radio view (click it again to go
back). Type what you know of the station and press Enter. The default
*everything* looks at name, genre, country and language; *by name* and *by
genre* narrow it down. Several words must all match, in any order, so
`jazz berlin` finds a station you only half remember. **Browse** opens a list
of countries, genres or languages (switch with the three buttons, narrow the
list with the filter box); click one to see its stations, most listened
first. You can combine a country, a genre and a language, and add words in
the search box (matched against the station name). The chosen ones show as
chips above the results; **×** drops one. The two boxes next to *by name*
narrow the streams down by quality: a minimum bit rate (96 to 320 kbit/s) and a
format (MP3, AAC, OGG, or FLAC for lossless); they also work on their own.
**Hide search ▴** in the top right folds the search bar and filters away to give the list more room (the choice is remembered). **Clear** (or Esc) resets
everything and shows the favourites again.
Double-click a station to play it on the output device (it replaces the
queue); **+** adds it to the queue, **☆** keeps it in your favourites, which
are listed below the results. **+ Stream URL** saves a station that isn't in
the directory. Radio needs a Linn/OpenHome output device; the device plays the
stream itself, also when Flou Player is closed.

## TIDAL

![TIDAL](screenshot-tidal.png)

The **TIDAL** icon in the header opens the TIDAL view (click it again to go
back). Flou Player uses TIDAL only to find music; the **output device plays
it itself**, with the TIDAL account stored on the device. So TIDAL needs a
Linn/OpenHome output device that is signed in to TIDAL (add TIDAL in the
Linn app / your Linn Account). The view says whether the device has a TIDAL
login.

- **Log in:** click **Log in to TIDAL**, open the link that appears (or copy
  it), log in to TIDAL in the browser and confirm the code. The view continues
  by itself. The login is kept in `~/.cache/flou_player/tidal.json`;
  **Log out** removes it (the device keeps its own login).
- **Search** for artists, albums and tracks (Enter). Click an album or artist
  to open it, **← Back** returns.
- **▶ Play** on an album replaces the queue and plays it; **+ Queue** adds it.
  Double-click a track in an album to play the album from that track,
  double-click a search result to add and play just that track; **+** adds a
  track. Tracks TIDAL doesn't offer for streaming are greyed out and skipped.

The tracks go into the device's queue like music from the library, so the
**Queue** view, the transport buttons and other control apps work with them as
usual.

> TIDAL is tested on a Linn Majik DSM.

## Device controls: mute, source, pins, stream quality

These work on Linn/OpenHome output devices and appear only where the device
offers them (not for the local speakers or plain UPnP renderers).

- **Mute:** the speaker button next to the volume slider. It shows the
  device's real mute state, also when it was changed from another controller.
- **Source:** the *Source* dropdown in the device menu (the device chip at the
  bottom left), under the output device, lists the device's inputs (for example Playlist, Radio, Analog,
  Songcast, HDMI) and switches to the one you pick. It follows changes made from other
  controllers. Choosing *Playlist* returns to the queue.
- **Pins:** the pushpin button right of the Source dropdown opens the list of pins
  you set up on the device (favourite radio stations, playlists, inputs).
  Click one to play it; the list closes again (Esc or a click elsewhere also
  closes it). The list refreshes about once a minute and whenever you select the
  device.
- **Stream quality:** as a third line in the title display, codec, sample rate, bit depth and bit
  rate as the *device* reports them (for example
  `FLAC · 44.1 kHz · 16 bit · 1011 kbps`). It also works for sources that
  don't come from the media server, such as radio. Hidden while nothing is
  playing.
- **Standby:** the power button right of the Pins button puts the device
  into standby or wakes it up. It is highlighted while the device is on and
  grey in standby (so is the dot on the device chip), and follows changes made elsewhere. Picking a source or a
  pin wakes a sleeping device by itself.
- **What the source allows:** the transport buttons grey out what the active
  source can't do -- for example pause and skip on live radio. Where the device
  doesn't say, buttons stay enabled. Next/previous are only greyed when the
  device does the skipping (a non-Playlist source or the device queue), not
  when the app steps through its own track list.
- **Firmware:** *Device info* in the Diagnostics dialog, and the copied
  report, show the installed firmware version and whether an update is
  available. Flou Player never installs updates. Below it the device's maker
  and the address of its logo (see *Status line*).

> Like the queue, these are written against the OpenHome service definitions
> (Product, Pins, Info, Transport, Update, Volume) and have **not been verified against real
> hardware**. Please report what you see in the Diagnostics dialog (*Device
> info*) if something doesn't show up.

## Themes

![The theme picker](screenshot-themes.png)

The palette button in the status line (bottom right) switches between 19 colour themes (Dracula,
Nord, Catppuccin Mocha, Tokyo Night, ...). The choice is remembered.

**Rams** and **Rams Dark** are the two themes that change more than the colours: after Dieter Rams' Braun
devices they have a warm light grey case with black print (Rams Dark: a black case with light print), a
single orange signal colour, tight corners and no gloss. **Matrix** keeps the monospace type of a terminal;
all the others use Inter.

## Diagnostics and About

![The Diagnostics dialog](screenshot-diagnostics.png)

- **Diagnostics** (pulse icon in the status line, with a badge for unseen errors): a timestamped log of the
  last 300 entries with errors in red and a badge for unseen errors; an
  errors-only filter; **Device info**, which lists the firmware and all
  services of the selected player; and **Copy report** (versions, device services and log)
  for bug reports.
- **About** (info button in the status line): version, build, Python/system and
  dependency versions, and the project link.

## Media keys and the panel's player controls

This is **off by default**. Switch it on in the keyboard shortcuts overview
(Ctrl/⌘+/ or F1, or the keyboard button in the status line), under *Media keys*;
the choice is remembered.

When it is on, Flou Player shows up as a media player in the Linux desktop (MPRIS): the
**media keys** on the keyboard (play/pause, next, previous, stop), the sound
menu or player widget in the panel (Linux Mint, GNOME, KDE) and headset
buttons control it, also while the window is in the background. The panel
shows the current title, artist, album and cover. This works for every
output device, including the device queue and "This computer". While it is
off, the app doesn't report the playing track or wait for key presses at all.

It needs a desktop session (D-Bus); without one the overview says that it is
not available right now, and Flou Player just runs without it.

## Keyboard shortcuts

Press **Ctrl/⌘+/** or **F1** (or click the keyboard button in the status line) for
an overview of all shortcuts inside the app; **Esc** closes it.

**Playback** -- these work anywhere in the window, except while you are typing
in a field, while a dialog is open, or while the focus is on a button or slider
(which keep their own keys):

| Shortcut | Action |
| --- | --- |
| Space | Play / pause (on a source that can't pause, such as live radio: stop) |
| Shift+← / Shift+→ | Seek 10 seconds back / forward |
| Ctrl/⌘+← / Ctrl/⌘+→ | Previous / next track |
| Ctrl/⌘+↑ / Ctrl/⌘+↓ | Volume up / down (add Shift for 5 steps) |
| Ctrl/⌘+M | Mute / unmute |
| Ctrl/⌘+. | Stop |

The plain arrow keys stay free for scrolling the album list, and plain letters
for the column type-ahead.

**Navigation, library and general**

| Shortcut | Action |
| --- | --- |
| Ctrl/⌘+F | Focus the search field |
| Esc in the search field | Clear the search (in Live mode: back to the folder before the server search) |
| Ctrl/⌘+L | Jump to the playing track |
| Ctrl/⌘+B | Show / hide the column browser |
| Ctrl/⌘+Q | Switch between Library and Queue |
| Ctrl/⌘+K | Concert mode: the playing track full screen, for a TV (Esc leaves it) |
| Backspace / Alt+← | One folder up (Live mode) |
| Esc | Close a dialog or the full-size cover |
| A-Z in a column | Type-ahead in the column browser (Enter selects, Esc clears) |
| Ctrl/⌘+Plus / Ctrl/⌘+Minus | Zoom the interface in / out (for tiny or huge screens) |
| Ctrl/⌘+0 | Reset the zoom |
| Ctrl/⌘+/ / F1 | Show the shortcut overview |
| Ctrl/⌘+W | Close the window (quits Flou Player; app window only) |
| F11 | Full screen on / off (app window only) |
| Mouse wheel on the volume slider | One volume step (Shift = 5) |

### Vim keys

If you know Vim or Neovim, switch on **Vim keys** in the keyboard shortcuts
overview (off by default). The lists then have a cursor -- an outlined entry --
and plain letters move it and control playback:

| Shortcut | Action |
| --- | --- |
| j / k | Down / up (with a count: 5j) |
| h / l | Left / right: between covers, or between the columns and the list |
| gg / G | First / last entry (12G: the 12th) |
| Ctrl+D / Ctrl+U | Half a page down / up |
| f and a letter | Next entry that starts with the letter |
| Enter / o | Open the folder or album, select the column entry, play the track |
| - | One folder up (Live mode), back (TIDAL) |
| / | Search (Enter or Esc leads back to the list) |
| gt / gT | Next / previous view (Queue, Live, Library, TIDAL, Radio) |
| gp | Go to the playing track |
| a / A | Add the track / its album to the queue |
| dd | Remove the entry from the queue (3dd: three) |
| p | Play / pause |
| L / H | Next / previous track |
| > / < | Seek 10 seconds forward / back |
| K / J | Volume up / down (5K: five steps) |
| m | Mute / unmute |
| ? | Show this overview |

A number before a key repeats it, as in Vim. A click puts the cursor on the
entry clicked. In a text field the letters are typed as usual: **Esc** leads
back to the list. The shortcuts above keep working, with one exception: letters
no longer start the type-ahead in the column browser; press **f** and a letter
instead. In Concert mode only the keys for playback and volume work.

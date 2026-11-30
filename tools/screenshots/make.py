"""Takes the screenshots of the documentation (docs/screenshot*.png) with an invented library.

The real page in headless Chromium, its /api/... requests answered here, like in the browser tests (tests/conftest.py):
no media server, no Linn device, no network. The artists, albums, covers, station logos and the TIDAL account are made
up (library.py, art.py).

    python tools/screenshots/make.py                    # all of them, into docs/
    python tools/screenshots/make.py queue concert      # only these
    python tools/screenshots/make.py --out /tmp/shots   # somewhere else

Needs Playwright with Chromium and Pillow (requirements-dev.txt). FLOU_TEST_CHROMIUM points at another Chromium, as
for the tests.
"""

import argparse
import functools
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art  # noqa: E402
import library  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
VIEW = {"width": 1600, "height": 900}
SCALE = 1.25  # 2000 x 1125 pixels
THEME = "one-dark"

TRACKS = library.tracks()
BY_ALBUM = {}
for _t in TRACKS:
    BY_ALBUM.setdefault(_t["album"], []).append(_t)


# ---------- the devices and what they answer ----------


def device(id, name, model, server=False, renderer=False):
    return {
        "id": id,
        "name": name,
        "model": model,
        "manufacturer": "Linn" if renderer else "MinimServer",
        "server": server,
        "renderer": renderer,
        "icon": "",
        "services": [],
    }


SERVER = device("srv1", "Music Server", "MinimServer", server=True)
PLAYER = device("ren1", "Living Room", "Majik DSM", renderer=True)


def queue_entry(i, t):
    return {
        "id": i,
        "uri": t["resources"][0]["uri"],
        "title": t["title"],
        "artist": t["artist"],
        "album_artist": t["album_artist"],
        "album": t["album"],
        "track_number": t["track_number"],
        "album_art": t["album_art"],
        "duration": t["resources"][0]["duration"].split(".")[0],
    }


QUEUE = [
    queue_entry(i, t)
    for i, t in enumerate(
        BY_ALBUM["Paper Moons"] + BY_ALBUM["Glass Weather"][:4] + BY_ALBUM["Night Drive Vol. 2"][:3], start=1
    )
]
CURRENT = 3  # "Say It Slow" plays


def queue_answer(req):
    if req.method == "POST":
        return {"ok": True}
    h, m, s = (int(x) for x in QUEUE[CURRENT - 1]["duration"].split(":"))
    return {
        "supported": True,
        "active": True,
        "token": 1,
        "source": 0,
        "entries": QUEUE,
        "current_id": CURRENT,
        "state": "Playing",
        "repeat": False,
        "shuffle": False,
        "seconds": 97,
        "duration": h * 3600 + m * 60 + s,
    }


def live_tree():
    """The media server's folders as MinimServer shows them: the album folder holds one folder per album."""

    def folder(id, title, cover="", artist=""):
        return {"type": "container", "id": id, "title": title, "album_art": cover, "artist": artist}

    albums = sorted(library.albums(), key=lambda a: (a[0] or "Various Artists", a[1]))
    tree = {
        "0": [
            folder("album", "Album"),
            folder("aa", "AlbumArtist"),
            folder("ar", "Artist"),
            folder("ge", "Genre"),
            folder("da", "Date"),
            folder("fo", "[folder view]"),
        ],
        "album": [
            folder(f"alb:{library.slug(a[1])}", a[1], library.cover_url(library.slug(a[1])), a[0] or "Various Artists")
            for a in albums
        ],
    }
    for a in albums:
        tree[f"alb:{library.slug(a[1])}"] = BY_ALBUM[a[1]]
    return tree


TREE = live_tree()


def browse(req):
    items = TREE.get(json.loads(req.post_data)["object_id"], [])
    return {"items": items, "number_returned": len(items), "total_matches": len(items)}


ROUTES = {  # URL substring -> JSON (or a function of the request); the first match wins
    "devices/restore": {"devices": [SERVER, PLAYER]},
    "/volume": {
        "kind": "openhome",
        "raw": 52,
        "max": 100,
        "unity": 80,
        "db_per_step": 0.5,
        "db": -14,
        "percent": 52,
        "muted": False,
    },
    "/standby": {"supported": True, "standby": False},
    "/capabilities": {"supported": True, "can_pause": True, "can_skip_next": True, "can_skip_previous": True},
    "/sources": {
        "current": 0,
        "sources": [
            {"index": 0, "type": "Playlist", "name": "Playlist"},
            {"index": 1, "type": "Radio", "name": "Radio"},
            {"index": 2, "type": "Receiver", "name": "Songcast"},
            {"index": 3, "type": "Analog", "name": "Turntable"},
        ],
    },
    "/pins": {
        "supported": True,
        "pins": [
            {"slot": 0, "title": "Paper Moons", "artwork": ""},
            {"slot": 1, "title": "Harbour Jazz", "artwork": ""},
        ],
    },
    "/stream": {"supported": True, "codec": "FLAC", "sample_rate": 96000, "bit_depth": 24, "bit_rate": 2304000},
    "/firmware": {"supported": True, "status": "current", "version": "4.105.17", "channel": "release"},
    "/services": {"name": "Living Room", "model": "Majik DSM", "peers": []},
    "/queue": queue_answer,
    "/tidal": {"supported": True, "user": "listener", "enabled": True, "status": "", "ready": True},
    "library/cached": {"tracks": TRACKS, "count": len(TRACKS), "scan_root": "Music Server", "scanned_at": 1764500000},
    "library/changed": {"changed": False},
    "browse": browse,
    "control": {"ok": True},
    "media/settings": {"enabled": False, "available": True},
}


# ---------- the page ----------


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve_static():
    """The page's files on a local port, as in the tests (no backend)."""
    handler = functools.partial(QuietHandler, directory=str(REPO / "app"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/static/index.html"


class Shooter:
    def __init__(self, browser, base, art_dir, out):
        self.browser, self.base, self.art_dir, self.out = browser, base, Path(art_dir), Path(out)

    def _api(self, extra, route):
        req = route.request
        url = req.url.split("/api/", 1)[1]
        for table in (extra, ROUTES):
            for needle, answer in table.items():
                if needle in url:
                    return route.fulfill(json=answer(req) if callable(answer) else answer)
        route.fulfill(status=404, json={"detail": "not part of the screenshots"})

    def _art(self, route):
        f = self.art_dir / route.request.url.rsplit("/", 1)[1]
        if f.exists():
            return route.fulfill(path=str(f))
        route.fulfill(status=404, body="")

    def open(self, storage=None, extra=None, theme=THEME):
        """The app with the server and the Linn device chosen, the queue playing."""
        ctx = self.browser.new_context(viewport=VIEW, device_scale_factor=SCALE)
        page = ctx.new_page()
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.route("**/api/**", functools.partial(self._api, extra or {}))
        page.route(library.ART + "**", self._art)
        init = {"flou_server": "srv1", "flou_renderer": "ren1", "theme": theme, **(storage or {})}
        page.add_init_script("".join(f"localStorage.setItem({k!r}, {v!r});" for k, v in init.items()))
        page.goto(self.base)
        page.wait_for_function("queue.supported && queue.active", timeout=15000)
        return page

    def save(self, page, name, move_mouse=True):
        page.wait_for_timeout(500)
        if move_mouse:
            page.mouse.move(VIEW["width"] - 5, VIEW["height"] - 5)  # no hover highlight, no tooltip
            page.wait_for_timeout(300)
        path = self.out / f"{name}.png"
        page.screenshot(path=str(path))
        errors = page.errors
        page.context.close()
        if errors:
            raise RuntimeError(f"{name}: JavaScript errors on the page: {errors}")
        print("saved", path)


# ---------- the screenshots ----------


def shot_library(s):
    page = s.open({"flou_libmode": "cached", "flou_cover_size": "220"})
    page.wait_for_selector(".album")
    page.click("#albumArtists li:has-text('Mira Okafor')")
    s.save(page, "screenshot-cached")


def shot_live(s):
    page = s.open({"flou_libmode": "live", "flou_cover_size": "200"})
    page.wait_for_selector("[data-cid]")
    page.click("[data-cid='album']")
    page.wait_for_selector("[data-cid^='alb:']")
    s.save(page, "screenshot")


def shot_queue(s):
    page = s.open({"flou_libmode": "cached"})
    page.wait_for_selector(".album")
    page.click("#tabQueue")
    page.wait_for_selector("#queueList tr.qgroup")
    s.save(page, "screenshot-queue")


def shot_concert(s):
    page = s.open({"flou_libmode": "cached", "concert_details": "1"})
    page.wait_for_selector(".album")
    page.click("#albumArtists li:has-text('Mira Okafor')")
    page.wait_for_timeout(1500)  # the queue poll finds the playing track in the library
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.wait_for_timeout(1500)  # the blurred backdrop fades in
    s.save(page, "screenshot-concert")


def station(i, country, codec, bitrate, tags):
    url = f"http://stream.radio.test/{i}"
    return {
        "id": f"s{i}",
        "name": library.STATIONS[i][0],
        "url": url,
        "codec": codec,
        "bitrate": bitrate,
        "country": country,
        "tags": tags,
        "logo": f"{library.ART}r{i}.png",
        "uri": url,
        "metadata": "<DIDL-Lite/>",
    }


def shot_radio(s):
    found = [
        station(0, "Netherlands", "MP3", 192, "jazz,bebop"),
        station(1, "Germany", "AAC", 128, "jazz,lounge"),
        station(4, "Germany", "MP3", 320, "soul,jazz"),
        station(5, "France", "AAC", 96, "lounge,jazz"),
        station(8, "United Kingdom", "FLAC", 1411, "jazz,blues"),
        station(9, "United States", "MP3", 256, "jazz,standards"),
        station(6, "Portugal", "MP3", 128, "jazz,bossa nova"),
    ]
    favourites = [
        station(3, "Austria", "FLAC", 1411, "classical"),
        station(2, "Germany", "MP3", 320, "electronic"),
        station(7, "Italy", "AAC", 192, "pop"),
    ]
    page = s.open(
        {"flou_libmode": "cached"}, {"radio/search": {"stations": found}, "radio/favourites": {"stations": favourites}}
    )
    page.click("#radioBtn")
    page.wait_for_selector("#radioSearch:visible")
    page.fill("#radioSearch", "jazz")
    page.press("#radioSearch", "Enter")
    page.wait_for_selector("tr[data-rs='0']")
    s.save(page, "screenshot-radio")


def shot_tidal(s):
    albums = [
        {
            "id": str(i),
            "title": title,
            "artist": library.TIDAL_ARTIST,
            "year": year,
            "tracks": n,
            "quality": quality,
            "album_art": library.cover_url(name),
        }
        for i, (name, title, year, quality, n) in enumerate(library.TIDAL_ALBUMS, start=1)
    ]
    artist = {"id": "77", "name": library.TIDAL_ARTIST, "picture": f"{library.ART}t-artist.jpg"}
    extra = {
        "tidal/status": {"available": True, "logged_in": True, "user": "listener@example.org"},
        "tidal/search": {"artists": [artist], "albums": albums[:4], "tracks": []},
        "tidal/artists/77": {"artist": artist, "albums": albums},
    }
    page = s.open({"flou_libmode": "cached"}, extra)
    page.click("#tidalBtn")
    page.wait_for_selector("#tidalSearch:visible")
    page.fill("#tidalSearch", library.TIDAL_ARTIST)
    page.press("#tidalSearch", "Enter")
    page.click("[data-tartist='77']")
    page.wait_for_selector(f"[data-talbum='{len(albums)}']")
    s.save(page, "screenshot-tidal")


def shot_themes(s):
    page = s.open({"flou_libmode": "live", "flou_cover_size": "200"}, theme="rams")
    page.wait_for_selector("[data-cid]")
    page.click("[data-cid='album']")
    page.wait_for_selector("[data-cid^='alb:']")
    page.click("#themeToggle")
    page.wait_for_selector("#themeMenu:not(.hidden)")
    s.save(page, "screenshot-themes", move_mouse=False)  # moving the mouse away would close the menu


def health_tracks():
    """The library with a few tag problems for the checks to find."""
    ts = library.tracks(skip_cover=("Undertow EP", "Concrete Lullabies"))
    for t in ts:
        if t["album"] == "Signal Fires":
            t["album_artist"] = ""  # an artist but no album artist
        if t["album"] == "Survey":
            t["date"] = ""  # the year missing
        if t["album"] == "Driftwood" and t["track_number"] == "4":
            t["track_number"] = ""  # a gap in the track numbers
        if t["album"] == "Northern Rooms":
            t["album_artist"] = t["artist"] = "Celeste Arnó"  # spelt differently from "Celeste Arno"
        if t["album"] == "Kindling" and t["track_number"] in ("6", "7"):
            t["resources"][0]["protocol"] = "http-get:*:audio/mpeg:*"  # lossless and lossy mixed
        if t["album"] == "Small Hours" and t["track_number"] == "6":
            t["title"] = "Small Hours"  # the same title twice
    return ts


def shot_health(s):
    ts = health_tracks()
    cached = {"tracks": ts, "count": len(ts), "scan_root": "Music Server", "scanned_at": 1764500000}
    page = s.open({"flou_libmode": "cached"}, {"library/cached": cached})
    page.wait_for_selector(".album")
    page.click("#healthBtn")
    page.click(".hcheck[data-check=no_cover]")
    s.save(page, "screenshot-health")


def shot_diagnostics(s):
    stats = {
        "folders": 26,
        "seconds": 3.4,
        "root_folders": ["Album", "AlbumArtist", "Artist", "Genre", "Date", "[folder view]"],
        "duplicates": 339,
        "merged_by_tags": 4,
    }
    scan = {"tracks": TRACKS, "count": len(TRACKS), "scan_root": "Album", "stats": stats}
    page = s.open({"flou_libmode": "cached"}, {"scan/progress": {"running": False}, "scan": scan})
    page.wait_for_selector(".album")
    page.click("#loadLibrary")  # a scan writes its numbers into the log
    page.wait_for_timeout(1500)
    page.click("#diagBtn")
    page.wait_for_selector("#diagModal:not(.hidden)")
    s.save(page, "screenshot-diagnostics")


SHOTS = {
    "library": shot_library,
    "live": shot_live,
    "queue": shot_queue,
    "concert": shot_concert,
    "radio": shot_radio,
    "tidal": shot_tidal,
    "themes": shot_themes,
    "health": shot_health,
    "diagnostics": shot_diagnostics,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("names", nargs="*", metavar="name", help="only these: " + ", ".join(SHOTS))
    ap.add_argument("--out", default=str(REPO / "docs"), help="folder for the PNG files (default: docs/)")
    args = ap.parse_args()
    unknown = [n for n in args.names if n not in SHOTS]
    if unknown:
        ap.error(f"unknown screenshot {', '.join(unknown)} (choose from {', '.join(SHOTS)})")
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="flou-art-") as art_dir, sync_playwright() as p:
        art.draw_all(art_dir)
        exe = os.environ.get("FLOU_TEST_CHROMIUM")
        browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        shooter = Shooter(browser, serve_static(), art_dir, args.out)
        for name in args.names or SHOTS:
            SHOTS[name](shooter)
        browser.close()


if __name__ == "__main__":
    main()

"""Browser tests: the real page and script, with the API mocked (see conftest.MockApi)."""

from urllib.parse import quote

import pytest

from tests.conftest import open_app
from tests.devices import PLAYER, SERVER, SERVER2

pytestmark = pytest.mark.ui


def track(i, album="Album One", album_artist="", artist="Artist X"):
    return {
        "type": "item",
        "id": f"t{i}",
        "title": f"Track {i}",
        "artist": artist,
        "album": album,
        "album_artist": album_artist,
        "date": "2001",
        "track_number": str(i),
        "class": "object.item.audioItem.musicTrack",
        "resources": [{"uri": f"u{i}", "protocol": "http-get:*:audio/flac:*", "duration": "0:03:00"}],
        "metadata": "<x/>",
    }


def browse(tree):
    def answer(req):
        import json

        items = tree.get(json.loads(req.post_data)["object_id"], [])
        return {"items": items, "number_returned": len(items), "total_matches": len(items)}

    return answer


def picker_labels(page):
    return page.evaluate("""[document.querySelector('#server + .picker .picker-btn').textContent.trim(),
                              document.querySelector('#renderer + .picker .picker-btn').textContent.trim()]""")


def open_devices(page):
    """The device pickers, the device search and the device controls are in the menu of the status bar's device chip."""
    if not page.is_visible("#devMenu"):
        page.click("#devChip")


def pick(page, which, nth):
    open_devices(page)
    page.click(f"#{which} + .picker .picker-btn")
    page.click(f"#{which} + .picker .picker-menu li:nth-child({nth})")


def select_renderer(page):
    page.evaluate("""() => { const s = document.querySelector('#renderer'); s.innerHTML += '<option value="ren1">Linn</option>';
                             s.value = 'ren1'; s.dispatchEvent(new Event('change')) }""")


# ---------- devices ----------


def test_the_chosen_devices_are_remembered_and_shown(page, api):
    api.routes.update(
        {
            "devices/restore": lambda r: {"devices": restored[0]},
            "discover": {"devices": [SERVER, SERVER2, PLAYER]},
            "browse": browse({"0": [{"type": "container", "id": "a", "title": "Albums"}]}),
        }
    )
    restored = [[]]
    open_app(page)
    open_devices(page)
    page.click("#discover")
    page.wait_for_function("document.querySelectorAll('#server option').length > 1")
    pick(page, "server", 2)
    pick(page, "renderer", 3)
    assert picker_labels(page) == ["Music Server · MinimServer", "Linn · Majik"]

    open_devices(page)
    page.click("#discover")  # searching again must not reset the choice
    page.wait_for_timeout(300)
    assert picker_labels(page) == ["Music Server · MinimServer", "Linn · Majik"]

    pick(page, "server", 3)  # ... and another device can be picked
    assert picker_labels(page)[0] == "Other Server · X"

    restored[0] = [SERVER, SERVER2, PLAYER]  # next start: devices come back without a search
    api.requests.clear()
    page.reload()
    page.wait_for_selector("[data-cid=a]")
    assert picker_labels(page) == ["Other Server · X", "Linn · Majik"]
    assert not any("discover" in r for r in api.requests)
    pick(page, "server", 2)
    assert picker_labels(page)[0] == "Music Server · MinimServer"


def test_a_model_already_in_the_name_is_not_repeated(page, api):
    # A Linn device calls itself "Linn Majik DSM", model "Majik DSM": shown as the Linn app does.
    majik = dict(PLAYER, id="majik", name="Linn Majik DSM", model="Majik DSM")
    api.routes.update({"discover": {"devices": [SERVER, majik]}})
    open_app(page)
    open_devices(page)
    page.click("#discover")
    page.wait_for_function("document.querySelectorAll('#renderer option').length > 2")
    pick(page, "server", 2)
    pick(page, "renderer", 3)
    assert picker_labels(page) == ["Music Server · MinimServer", "Linn Majik DSM"]
    chip = page.inner_text("#devChip")
    assert "Linn Majik DSM" in chip and "Majik DSM ·" not in chip and "· Majik DSM" not in chip


def test_the_devices_are_chosen_in_the_menu_of_the_status_bar(page, api):
    # first start: nothing chosen, so the chip is highlighted and its menu is open
    api.routes.update({"discover": {"devices": [SERVER, PLAYER]}, "browse": browse({"0": []})})
    open_app(page)
    page.wait_for_selector("#devMenu:not(.hidden)")
    assert "unset" in page.get_attribute("#devChip", "class")
    assert page.inner_text("#devChip") == "Choose a media server and an output device"
    page.keyboard.press("Escape")  # Esc closes it, the chip opens it again
    assert not page.is_visible("#devMenu") and page.get_attribute("#devChip", "aria-expanded") == "false"
    page.click("#devChip")
    page.click("#discover")
    pick(page, "server", 2)
    pick(page, "renderer", 3)
    assert page.is_visible("#devMenu")  # stays open while you work in it
    chip = page.inner_text("#devChip")
    assert "Music Server · MinimServer" in chip and "Linn · Majik" in chip
    assert "unset" not in page.get_attribute("#devChip", "class")
    page.click("#content")  # a click elsewhere closes it
    assert not page.is_visible("#devMenu")


def test_with_the_remembered_devices_back_the_device_menu_stays_closed(page, api):
    start_live(page, api, TREE)
    assert not page.is_visible("#devMenu")
    assert page.inner_text("#devChip").startswith("Music Server · MinimServer")
    assert page.inner_text("#breadcrumb") == "Live browsing"  # the server is named by the chip, not twice


def test_search_queue_and_library_buttons_have_their_own_places(page, api):
    tracks = [htrack(1, album="One", album_artist="AA", artist="X")]
    api.routes["library/cached"] = {"tracks": tracks, "count": 1, "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    page.keyboard.press("Escape")  # the device menu (nothing chosen)
    # the search in the head of the Library, the queue at the left of the view icons, apart from them
    assert page.evaluate("!!document.querySelector('#search').closest('.sectionhead')")
    assert page.evaluate("document.querySelector('#tabQueue').parentElement.className") == "modes"
    assert page.evaluate("document.querySelector('.modes').firstElementChild.id") == "tabQueue"
    assert page.evaluate("document.querySelector('#tabQueue').nextElementSibling.className") == "modesep"
    # with a library loaded, Load library (again) and Clear library are in the ⋯ menu
    assert not page.is_visible("#loadLibrary") and not page.is_visible("#clearLibrary")
    page.click("#libMore")
    assert page.is_visible("#libReload") and page.is_visible("#clearLibrary") and page.is_visible("#colToggle")
    page.click("#colToggle")  # Columns opens its own menu in place of the ⋯ menu
    assert page.is_visible("#colMenu") and not page.is_visible("#libMoreMenu")
    # Ctrl+F from another view goes back to the search
    page.click("#healthBtn")
    page.keyboard.press("Control+f")
    assert page.evaluate("document.activeElement.id") == "search" and page.is_visible("#search")
    # in Live mode the ⋯ menu has only Columns
    page.click("#tabLive")
    page.click("#libMore")
    assert page.is_visible("#colToggle") and not page.is_visible("#clearLibrary")


def test_if_remembered_devices_dont_come_back_the_app_searches_once(page, api):
    api.routes.update(
        {"devices/restore": {"devices": []}, "discover": {"devices": [SERVER, PLAYER]}, "browse": browse({"0": []})}
    )
    page.add_init_script("localStorage.setItem('flou_server','srv1'); localStorage.setItem('flou_renderer','ren1')")
    open_app(page)
    page.wait_for_function("document.querySelector('#server').value === 'srv1'")
    assert picker_labels(page) == ["Music Server · MinimServer", "Linn · Majik"]
    assert sum("discover" in r for r in api.requests) == 1


# ---------- live browsing ----------


def start_live(page, api, tree):
    api.routes.update({"browse": browse(tree), "devices/restore": {"devices": [SERVER, PLAYER]}})
    page.add_init_script("localStorage.setItem('flou_server','srv1'); localStorage.setItem('flou_renderer','ren1')")
    open_app(page)
    page.wait_for_selector("[data-cid]")


TREE = {
    "0": [{"type": "container", "id": "a", "title": "Albums"}, {"type": "container", "id": "z", "title": "Other"}],
    "a": [{"type": "container", "id": "alb1", "title": "Album One"}],
    "alb1": [track(1), track(2), track(3)],
    "z": [],
}


def test_live_browsing_navigation(page, api):
    start_live(page, api, TREE)
    assert page.inner_text(".crumbs").strip() == "Home"
    page.click("[data-cid=a]")
    page.click("[data-cid=alb1]")
    page.wait_for_selector("[data-item=t2]")
    assert page.inner_text(".crumbs").replace("\n", "") == "Home›Albums›Album One"
    page.click(".crumb[data-depth='0']")
    page.wait_for_selector("[data-cid=a]")
    page.click("[data-cid=a]")
    page.keyboard.press("Backspace")  # Backspace goes one folder up, even before the folder has finished loading
    page.wait_for_selector("[data-cid=a]")


def test_enter_searches_the_whole_server_and_results_open_like_folders(page, api):
    import json

    queries = []

    def search(req):
        queries.append(json.loads(req.post_data)["query"])
        items = [
            {"type": "container", "id": "alb1", "title": "Album One"},
            track(7, album="Elsewhere"),
            track(5, album="Elsewhere"),
        ]
        return {"items": items, "number_returned": 1, "total_matches": 1}

    api.routes["search"] = search
    start_live(page, api, TREE)
    page.fill("#search", "Trac")  # typing alone only filters the open folder
    page.wait_for_timeout(200)
    assert queries == []
    page.press("#search", "Enter")
    page.wait_for_selector("[data-item=t7]")
    assert queries == ["Trac"] and page.input_value("#search") == ""
    assert page.eval_on_selector_all("[data-item]", "rs => rs.map(r => r.dataset.item)") == [
        "t5",
        "t7",
    ]  # back in track order
    assert page.inner_text(".crumbs").replace("\n", "") == "Home›Search “Trac”"
    page.click("[data-cid=alb1]")  # an album found by the search opens like a folder
    page.wait_for_selector("[data-item=t1]")
    assert page.inner_text(".crumbs").replace("\n", "") == "Home›Search “Trac”›Album One"
    page.click(".crumb[data-depth='1']")  # and back to the results
    page.wait_for_selector("[data-item=t7]")
    assert queries == ["Trac", "Trac"]


def test_the_search_can_be_reset_back_to_the_folder_before_it(page, api):
    api.routes["search"] = {"items": [track(7, album="Elsewhere")], "number_returned": 1, "total_matches": 1}
    start_live(page, api, TREE)
    page.click("[data-cid=a]")
    page.wait_for_selector("[data-cid=alb1]")
    assert not page.is_visible("#searchClear")
    page.fill("#search", "x")
    assert page.is_visible("#searchClear")  # × appears with text
    page.press("#search", "Enter")
    page.wait_for_selector("[data-item=t7]")
    assert page.is_visible("#searchClear")  # ... and stays while in the search
    page.click("#searchClear")
    page.wait_for_selector("[data-cid=alb1]")  # back in "Albums", where the search started
    assert page.inner_text(".crumbs").replace("\n", "") == "Home›Albums"
    assert not page.is_visible("#searchClear")
    page.fill("#search", "zzz")
    page.press("#search", "Escape")  # Esc clears a typed filter
    assert page.input_value("#search") == "" and page.is_visible("[data-cid=alb1]")


def test_the_cover_shows_the_album_artist_and_the_artist_column_is_optional(page, api):
    tree = dict(TREE, alb1=[track(1, album_artist="The Band"), track(2, album_artist="The Band")])
    start_live(page, api, tree)
    page.click("[data-cid=a]")
    page.click("[data-cid=alb1]")
    page.wait_for_selector("[data-item=t1]")
    assert page.text_content(
        ".albuminfo .albumartist"
    )  # not inner_text: .album uses content-visibility, so it is empty until first painted == "The Band"
    assert page.query_selector("td.artist") is None  # hidden by default
    page.click("#libMore")
    page.click("#colToggle")
    labels = page.eval_on_selector_all(
        "#colMenu label", "ls => ls.map(l => l.textContent.trim() + ':' + l.querySelector('input').checked)"
    )
    assert "Artist:false" in labels and not any(label.startswith("Album Artist") for label in labels)
    page.check("#colMenu input[data-col=artist]")
    assert page.query_selector("td.artist") is not None


def test_an_untagged_album_shows_the_shared_artist_next_to_the_cover(page, api):
    start_live(page, api, TREE)
    page.click("[data-cid=a]")
    page.click("[data-cid=alb1]")
    page.wait_for_selector("[data-item=t1]")
    assert page.text_content(
        ".albuminfo .albumartist"
    )  # not inner_text: .album uses content-visibility, so it is empty until first painted == "Artist X"


ARTIST_TREE = {
    "0": [{"type": "container", "id": "ars", "title": "Artists"}],
    "ars": [
        {
            "type": "container",
            "id": "ar1",
            "title": "al.so",
            "album_art": "http://x/also.jpg",
            "class": "object.container.person.musicArtist",
        },
        {"type": "container", "id": "ar2", "title": "No Picture"},
    ],
    "ar1": [
        {
            "type": "container",
            "id": "alb1",
            "title": "Album One",
            "album_art": "http://x/a1.jpg",
            "class": "object.container.album.musicAlbum",
        },
    ],
    "ar2": [{"type": "container", "id": "alb1", "title": "Album One"}],
    "alb1": [track(1), track(2)],
}


def test_an_artist_with_a_picture_gets_a_header_when_switched_on(page, api):
    # #126: off by default; switched on, an artist with a picture shows it and the name above the albums
    start_live(page, api, ARTIST_TREE)
    page.click("[data-cid=ars]")
    page.click("[data-cid=ar1]")
    page.wait_for_selector("[data-cid=alb1]")
    assert page.query_selector(".livehead") is None
    page.click("#keysBtn")
    page.check("#artistHeaderToggle")
    page.click("#keysClose")
    assert page.inner_text(".livehead-name") == "al.so" and page.is_visible(".livehead .cover.round")
    assert page.evaluate("localStorage.getItem('flou_artist_header')") == "1"
    page.click(".livehead .cover")  # the picture opens full size, with the name
    assert page.is_visible("#lightbox") and page.inner_text("#lightbox span") == "al.so"
    page.click("#lightbox")
    page.click("[data-cid=alb1]")  # an album: its cover is with the tracks, no header
    page.wait_for_selector("[data-item=t1]")
    assert page.query_selector(".livehead") is None
    page.click(".crumb[data-depth='1']")
    page.click("[data-cid=ar2]")  # an artist without a picture: no header
    page.wait_for_selector("[data-cid=alb1]")
    assert page.query_selector(".livehead") is None


def test_now_playing_returns_to_the_folder_of_the_playing_track(page, api):
    start_live(page, api, TREE)
    api.routes["control"] = {"ok": True}
    page.click("[data-cid=a]")
    page.click("[data-cid=alb1]")
    page.dblclick("[data-item=t2]")
    page.wait_for_function("!document.querySelector('#jumpNowPlaying').disabled")
    page.click(".crumb[data-depth='0']")  # leave the folder
    page.wait_for_selector("[data-cid=a]")
    page.click("#jumpNowPlaying")
    page.wait_for_selector("[data-item=t2]")
    assert page.get_attribute("tr.playing", "data-item") == "t2"
    assert api.actions() == ["set_uri"]


def test_switching_between_live_and_library(page, api):
    start_live(page, api, TREE)
    page.click("#tabLibrary")
    assert page.evaluate("document.documentElement.dataset.libmode") == "cached"
    assert page.is_visible("#loadLibrary") and page.is_visible(".facets")
    assert "active" in page.get_attribute("#tabLibrary", "class") and "active" not in page.get_attribute(
        "#tabLive", "class"
    )
    page.click("#tabLive")
    page.wait_for_selector("[data-cid]")
    assert not page.is_visible("#loadLibrary") and not page.is_visible("#clearLibrary")
    assert "active" in page.get_attribute("#tabLive", "class")


# ---------- keyboard ----------


def test_keyboard_control_of_playback(page, api):
    api.routes.update(
        {
            "/volume": {
                "kind": "openhome",
                "raw": 40,
                "max": 100,
                "unity": 80,
                "db_per_step": 0.5,
                "db": -20,
                "percent": 40,
                "muted": False,
            },
            "control": {"ok": True},
        }
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_selector("#muteBtn:not(.hidden)")
    api.actions()

    def press(key, expect):
        page.keyboard.press(key)
        page.wait_for_timeout(250)
        assert api.actions() == expect, key

    press("Space", ["play"])  # nothing is playing -> play
    page.evaluate("setProgress(30, 200, true, true)")
    press("Space", ["pause"])  # playing -> pause
    press("Shift+ArrowRight", ["seek:40"])
    press("Shift+ArrowLeft", ["seek:30"])
    press("Control+.", ["stop"])
    press("Control+m", ["mute:1"])
    page.keyboard.press("Control+ArrowUp")
    page.wait_for_timeout(500)
    assert api.actions() == ["volume:41"]


def test_keys_are_ignored_while_typing_or_in_a_dialog(page, api):
    api.routes["control"] = {"ok": True}
    open_app(page)
    select_renderer(page)
    api.actions()
    page.click("#search")
    page.keyboard.type("a b")
    page.keyboard.press("Space")
    assert page.input_value("#search") == "a b " and api.actions() == []  # the space is typed, not a shortcut
    page.evaluate("document.activeElement.blur()")
    page.click("#aboutBtn")
    page.keyboard.press("Space")
    page.wait_for_timeout(200)
    assert api.actions() == []


# ---------- OpenHome device controls ----------


def device_routes(api, **over):
    api.routes.update(
        {
            "/volume": {
                "kind": "openhome",
                "raw": 40,
                "max": 100,
                "unity": 80,
                "db_per_step": 0.5,
                "db": -20,
                "percent": 40,
                "muted": False,
            },
            "/standby": {"supported": True, "standby": True},
            "/capabilities": {"supported": True, "can_pause": False, "can_skip_next": False, "can_skip_previous": True},
            "/sources": {
                "current": 1,
                "sources": [
                    {"index": 0, "type": "Playlist", "name": "Playlist"},
                    {"index": 1, "type": "Radio", "name": "Radio"},
                ],
            },
            "/pins": {
                "supported": True,
                "pins": [
                    {"slot": 0, "title": "Classic FM", "artwork": ""},
                    {"slot": 3, "title": "Chill", "artwork": ""},
                ],
            },
            "/stream": {"supported": True, "codec": "FLAC", "sample_rate": 44100, "bit_depth": 16, "bit_rate": 1011000},
            "/firmware": {
                "supported": True,
                "status": "update_available",
                "version": "4.99.491",
                "channel": "release",
                "update": {"version": "4.100.502", "date": "d"},
            },
            "/services": {"name": "Linn", "model": "Majik", "peers": []},
            "control": {"ok": True},
        }
    )
    api.routes.update(over)


def test_device_controls_appear_only_for_an_openhome_device(page, api):
    device_routes(api)
    open_app(page)
    assert not page.is_visible("#devTools")
    select_renderer(page)
    page.wait_for_selector("#pinsBox:not(.hidden)")
    # under the output device in the device menu, not in the header
    assert page.evaluate("document.querySelector('#devTools').parentElement.id") == "devMenu"
    open_devices(page)
    assert page.is_visible("#sourceSel") and page.is_visible("#powerBtn") and page.is_visible("#muteBtn")
    assert page.input_value("#sourceSel") == "1"
    assert page.inner_text("#npQuality") == "FLAC · 44.1 kHz · 16 bit · 1011 kbps"


def test_the_header_keeps_its_height_when_the_track_changes(page, api):
    # A track change: the device reports no stream details until the next track plays, the next track may have no
    # cover, no artist and album. The quality line keeps its room meanwhile, so the header doesn't shrink and grow.
    device_routes(api)
    open_app(page)
    select_renderer(page)
    page.wait_for_selector("#npQuality:not(.hidden)")
    height = "() => document.querySelector('header').getBoundingClientRect().height"
    playing = page.evaluate(height)
    api.routes["/stream"] = {"supported": True, "codec": "", "sample_rate": 0, "bit_depth": 0, "bit_rate": 0}
    page.evaluate("pollStream()")
    page.wait_for_selector("#npQuality.hidden", state="attached")
    page.evaluate("$('#playingSub').textContent = ''; setNowCover('')")
    assert page.evaluate(height) == playing and page.is_hidden("#npQuality")
    api.routes["/stream"] = {"supported": False}  # an output device without stream details: the line goes
    page.evaluate("pollStream()")
    page.wait_for_selector("#npQuality.none", state="attached")
    assert page.evaluate("getComputedStyle(document.querySelector('#npQuality')).display") == "none"


def test_standby_source_pins_and_mute_send_the_right_requests(page, api):
    device_routes(api)
    open_app(page)
    select_renderer(page)
    page.wait_for_selector("#pinsBox:not(.hidden)")
    api.actions()
    assert "standby" in page.get_attribute("#powerBtn", "class")  # device is in standby
    page.click("#powerBtn")
    page.select_option("#sourceSel", "0")
    page.click("#pinsBtn")
    page.click(".pin[data-slot='3']")
    assert not page.is_visible("#pinList")  # the menu closes after a click
    page.click("#muteBtn")
    page.wait_for_timeout(300)
    assert api.actions() == ["standby:0", "set_source:0", "invoke_pin:3", "mute:1"]


MAKER = {"supported": True, "name": "Linn Products Ltd", "url": "http://www.linn.co.uk", "image": "x", "logo": True}


def serve_logo(page, svg):
    page.route("**/maker/logo", lambda r: r.fulfill(body=svg, content_type="image/svg+xml"))


LOGO = "#devChip .makerlogo"


def test_the_makers_logo_stands_for_the_output_device_in_the_device_chip(page, api):
    # In place of the output device icon, before its name; on a clear background in the chip's colour (a mask).
    device_routes(api, **{"/maker": MAKER})
    serve_logo(
        page,
        '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="30"><rect x="10" y="6" width="100" height="18"/></svg>',
    )
    open_app(page)
    select_renderer(page)
    chip_height = page.evaluate("document.querySelector('#devChip').getBoundingClientRect().height")
    page.wait_for_selector(LOGO)
    logo = page.evaluate("""() => { const e = document.querySelector('#devChip .makerlogo'), r = e.getBoundingClientRect();
        return { w: r.width, h: r.height, mask: e.classList.contains('mask'), title: e.title,
                 next: e.nextElementSibling.textContent, prev: e.previousElementSibling.className,
                 icons: document.querySelectorAll('#devChip svg').length,
                 bg: getComputedStyle(e).backgroundColor, text: getComputedStyle(e.parentElement).color } }""")
    assert (logo["w"], logo["h"], logo["title"]) == (52, 13, "Linn Products Ltd")  # 13px high, its shape kept
    assert logo["mask"] and logo["bg"] == logo["text"]  # in the chip's colour
    assert logo["next"] == "Linn" and logo["prev"] == "sep"  # media server › logo output device
    assert logo["icons"] == 2  # the media server icon and the chevron: the output device icon gave way
    assert page.evaluate("document.querySelector('#devChip').getBoundingClientRect().height") == chip_height
    page.evaluate("""() => { const s = document.querySelector('#renderer'); s.value = '__local__';
                             s.dispatchEvent(new Event('change')) }""")
    page.wait_for_selector(LOGO, state="detached")  # this computer: its own icon again


def test_a_logo_on_a_solid_background_is_shown_as_it_is(page, api):
    device_routes(api, **{"/maker": MAKER})
    serve_logo(
        page,
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="#fff"/></svg>',
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_selector(LOGO)
    assert not page.evaluate(f"document.querySelector('{LOGO}').classList.contains('mask')")
    assert page.evaluate(f"document.querySelector('{LOGO}').getBoundingClientRect().width") == 20  # square: 20px


def test_an_upright_logo_is_taller_with_its_lines_made_stronger(page, api):
    # Linn's logo: an emblem over the word, 50x70 px, drawn with 1px lines. 13px high it was a faint speck.
    device_routes(api, **{"/maker": MAKER})
    serve_logo(
        page,
        '<svg xmlns="http://www.w3.org/2000/svg" width="50" height="70"><rect x="10" y="10" width="30" height="50"'
        ' fill-opacity=".4"/></svg>',
    )
    open_app(page)
    select_renderer(page)
    chip_height = page.evaluate("document.querySelector('#devChip').getBoundingClientRect().height")
    page.wait_for_selector(LOGO)
    logo = page.evaluate("""() => { const e = document.querySelector('#devChip .makerlogo'), r = e.getBoundingClientRect();
        return { w: r.width, h: r.height, mask: getComputedStyle(e).maskImage } }""")
    assert (logo["w"], logo["h"]) == (14, 20)
    assert page.evaluate("document.querySelector('#devChip').getBoundingClientRect().height") == chip_height
    assert logo["mask"].startswith('url("data:image/png')  # drawn again at its size, the lines stronger
    alpha = page.evaluate("""async () => { const img = new Image();
        img.src = getComputedStyle(document.querySelector('#devChip .makerlogo')).maskImage.slice(5, -2);
        await img.decode(); const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
        const g = c.getContext('2d'); g.drawImage(img, 0, 0);
        return Math.max(...g.getImageData(0, 0, c.width, c.height).data.filter((_, i) => i % 4 === 3)) }""")
    assert alpha > 0.4 * 255 * 2  # 40% drawn at about 90%


def test_the_media_server_shows_its_own_icon_in_the_device_chip(page, api):
    # The icon from its UPnP description, as in the picker; one that doesn't load gives way to the symbol.
    page.route(
        "**/ms-icon.svg",
        lambda r: r.fulfill(
            body='<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48"><rect width="48" height="48" fill="#c33"/></svg>',
            content_type="image/svg+xml",
        ),
    )
    page.route("**/broken-icon.png", lambda r: r.fulfill(status=404, body=""))
    open_app(page)
    select_renderer(page)
    height = "document.querySelector('#devChip').getBoundingClientRect().height"
    before = page.evaluate(height)
    page.evaluate("""() => { const s = document.querySelector('#server');
        s.innerHTML += `<option value="ms1" data-icon="${location.origin}/ms-icon.svg">MinimServer</option>
                        <option value="ms2" data-icon="${location.origin}/broken-icon.png">Other</option>`;
        s.value = 'ms1'; drawDevChip() }""")
    page.wait_for_function("document.querySelector('#devChip img.devicon')?.complete")
    icon = page.evaluate("""() => { const i = document.querySelector('#devChip img.devicon'), r = i.getBoundingClientRect();
        return { src: i.getAttribute('src'), w: r.width, h: r.height, next: i.nextElementSibling.textContent } }""")
    assert icon["src"].endswith("/ms-icon.svg") and icon["next"] == "MinimServer"
    assert (icon["w"], icon["h"]) == (18, 18) and page.evaluate(height) == before  # the chip keeps its height
    page.evaluate("document.querySelector('#server').value = 'ms2'; drawDevChip()")
    page.wait_for_function("!document.querySelector('#devChip img.devicon')")
    assert page.evaluate("document.querySelectorAll('#devChip svg').length") == 3  # the server symbol again
    requests = []
    page.on("request", lambda r: requests.append(r.url))
    page.evaluate("drawDevChip()")
    page.wait_for_timeout(200)
    assert not any("broken-icon" in u for u in requests)  # not asked for again


def test_no_logo_where_the_device_names_none(page, api):
    device_routes(api, **{"/maker": dict(MAKER, image="", logo=False)})
    open_app(page)
    select_renderer(page)
    page.wait_for_selector("#pinsBox:not(.hidden)")
    page.wait_for_timeout(200)
    assert page.query_selector(LOGO) is None
    assert page.evaluate("document.querySelectorAll('#devChip svg').length") == 3  # the output device icon stays
    assert not any("maker/logo" in r for r in api.requests)


def test_buttons_the_source_cant_do_are_greyed_out(page, api):
    device_routes(api)
    open_app(page)
    select_renderer(page)
    page.wait_for_function("document.querySelector('.transport [data-action=pause]').classList.contains('nocap')")
    nocap = page.eval_on_selector_all(
        ".transport [data-action]", "bs => bs.filter(b => b.classList.contains('nocap')).map(b => b.dataset.action)"
    )
    assert sorted(nocap) == ["next", "pause"]  # next: the device (Radio) does the skipping and can't; previous can


def test_firmware_shows_in_device_info(page, api):
    device_routes(api)
    open_app(page)
    select_renderer(page)
    page.click("#diagBtn")
    page.click("#diagDevice")
    page.wait_for_function("document.querySelector('#diagList').textContent.includes('Firmware')")
    assert "4.99.491 (release) -- update available: 4.100.502" in page.inner_text("#diagList")


# ---------- layout ----------


def test_layout(page, api):
    open_app(page)
    assert page.query_selector("aside, .now") is None  # no Now Playing panel any more
    assert page.evaluate("document.querySelector('.statusbar').parentElement.className") == "app"
    # the last element in the flow (the dialogs after it are fixed overlays)
    assert (
        page.evaluate(
            "[...document.querySelector('.app').children].filter(e => { const c = getComputedStyle(e); return c.position !== 'fixed' && c.display !== 'none' }).pop().className"
        )
        == "statusbar"
    )
    assert page.evaluate("document.documentElement.scrollHeight <= innerHeight")
    page.evaluate("setNowCover('data:image/gif;base64,R0lGODlhAQABAAAAACw=')")
    assert page.is_visible("#npCover")  # cover thumbnail in the title display
    page.evaluate("logErr('x')")
    assert page.inner_text("#diagBadge") == "1"


def test_about_dialog_shows_version_and_source(page, api):
    api.routes["app/about"] = {
        "name": "Flou Player",
        "version": "1.2.3",
        "build": "abc",
        "source": {"describe": "v1.2.3-4-gabc", "commit": "abc", "date": "2026-01-01"},
        "license": "GPL",
        "python": "3",
        "platform": "x",
        "repo": "https://example.org/r",
        "changelog": "https://example.org/c",
        "dependencies": {},
    }
    open_app(page)
    page.click("#aboutBtn")
    page.wait_for_function("document.querySelector('#aboutVersion').textContent.includes('1.2.3')")
    assert "v1.2.3-4-gabc" in page.inner_text("#aboutTable")
    assert "developed with ai assistance" in page.inner_text("#aboutModal").lower()


def test_backend_errors_read_as_messages_not_json_parse_errors(page, api):
    api.routes["invalid"] = (422, {"detail": [{"loc": ["body", "value"], "msg": "Input should be a valid integer"}]})
    api.routes["refused"] = (400, {"detail": "No volume service on this device"})
    page.route(
        "**/api/crash", lambda route: route.fulfill(status=500, body="Internal Server Error", content_type="text/plain")
    )
    open_app(page)

    def msg(url):
        return page.evaluate("u => api(u).then(() => 'ok', e => e.message)", url)

    assert (
        msg("/api/crash")
        == "The background service answered 500 Internal Server Error: Internal Server Error (/api/crash)"
    )
    assert msg("/api/invalid") == "Input should be a valid integer"
    assert msg("/api/refused") == "No volume service on this device"


# ---------- album order ----------


def test_albums_are_ordered_by_album_artist_then_album(page, api):
    def t(i, album, album_artist="", artist="Someone"):
        return dict(track(i, album=album, album_artist=album_artist, artist=artist), id=f"x{i}")

    tracks = [
        t(1, "Zed", "Apple Band"),
        t(2, "Alpha", "Zebra Band"),
        t(3, "Beta", "Apple Band"),
        t(4, "Loner", artist="Mid Artist"),  # untagged: sorted by its artist
        t(5, "Nobody", artist=""),
    ]  # no artist at all: last
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    albums = page.eval_on_selector_all(
        ".album .albumtitle", "ts => ts.map(t => t.textContent.replace(/ \\(\\d+\\)$/, ''))"
    )
    assert albums == ["Beta", "Zed", "Loner", "Alpha", "Nobody"]


def test_a_track_with_several_artists_is_listed_under_each_of_them(page, api):
    # #127: the Artist column lists every artist of a track, and choosing one shows its albums
    def t(i, album, artists, album_artist="al.so"):
        x = dict(track(i, album=album, album_artist=album_artist, artist=", ".join(artists)), id=f"m{i}")
        x["artists"] = artists
        return x

    tracks = [
        t(1, "portunes", ["al.so", "Moses Yoofee", "Robi"]),
        t(2, "portunes", ["al.so"]),
        t(3, "Other", ["Robi"], album_artist="Robi"),
        dict(track(4, album="Old scan", album_artist="X", artist="Solo"), id="m4"),  # cached before: no "artists"
    ]
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    entries = page.eval_on_selector_all("#artists li", "ls => ls.map(l => l.textContent)")
    assert entries == ["All Artists (4)", "al.so (1)", "Moses Yoofee (1)", "Robi (2)", "Solo (1)"]
    page.click("#artists li[data-v='Robi']")
    albums = page.eval_on_selector_all(".album .albumtitle", "ts => ts.map(t => t.textContent)")
    assert albums == ["portunes (1)", "Other (1)"]  # only the track with Robi, not the whole album
    page.click("#libMore")
    page.click("#colToggle")
    page.check("#colMenu input[data-col=artist]")
    assert page.text_content("[data-item=m1] td.artist") == "al.so, Moses Yoofee, Robi"


def test_a_track_with_several_album_artists_and_genres_shows_them_all(page, api):
    # #127: the album shows every album artist next to its cover, the Genre column every genre, and the Album
    # Artist column of the browser lists the album under each album artist
    def t(i, album, album_artists, genres):
        x = dict(track(i, album=album, album_artist=", ".join(album_artists)), id=f"g{i}", genre=", ".join(genres))
        x["album_artists"], x["genres"] = album_artists, genres
        return x

    tracks = [
        t(1, "Mazurkas", ["Vladimir Feltsman", "album_artist_test"], ["Classics", "genre_test"]),
        t(2, "Mazurkas", ["Vladimir Feltsman", "album_artist_test"], ["Classics"]),
        t(3, "Solo", ["Vladimir Feltsman"], ["Classics"]),
        dict(track(4, album="Old scan", album_artist="X"), id="g4"),  # cached before: no "album_artists"
    ]
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    entries = page.eval_on_selector_all("#albumArtists li", "ls => ls.map(l => l.textContent)")
    assert entries == ["All Album Artists (3)", "album_artist_test (1)", "Vladimir Feltsman (2)", "X (1)"]
    assert page.text_content("[data-album^='Mazurkas'] .albumartist") == "Vladimir Feltsman, album_artist_test"
    page.click("#albumArtists li[data-v='album_artist_test']")
    albums = page.eval_on_selector_all(".album .albumtitle", "ts => ts.map(t => t.textContent)")
    assert albums == ["Mazurkas (2)"]
    page.click("#libMore")
    page.click("#colToggle")
    page.check("#colMenu input[data-col=genre]")
    assert page.text_content("[data-item=g1] td.genre") == "Classics, genre_test"


def test_covers_can_be_shown_in_their_original_shape(page, api):
    # #125: off by default (the square is filled); the option shows the whole picture and is remembered
    tracks = [
        dict(track(1, album="Wide", album_artist="Band"), id="c1", album_art="http://x/wide.jpg"),
        dict(track(2, album="Bare", album_artist="Band"), id="c2"),  # no cover: keeps its placeholder
    ]
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    size = "sel => getComputedStyle(document.querySelector(sel)).backgroundSize"
    wide, bare = "[data-album^='Wide'] .cover", "[data-album^='Bare'] .cover"
    assert page.evaluate(size, wide) == "cover" and not page.is_checked("#coverShapeToggle")
    page.click("#keysBtn")
    page.check("#coverShapeToggle")
    assert page.evaluate(size, wide) == "contain" and page.evaluate(size, bare) == "cover"
    assert page.evaluate("localStorage.getItem('flou_cover_shape')") == "original"
    page.reload()
    page.wait_for_selector(".album")
    assert page.evaluate(size, wide) == "contain" and page.is_checked("#coverShapeToggle")
    page.click("#keysBtn")
    page.uncheck("#coverShapeToggle")
    assert page.evaluate(size, wide) == "cover" and page.evaluate("localStorage.getItem('flou_cover_shape')") is None


def test_covers_in_their_original_shape_can_be_centered(page, api):
    # #125: in their original shape, covers sit next to their title (in the album list at the top, level with it);
    # "Centered" puts them in the middle of their square. It needs the original shape and is remembered.
    tracks = [dict(track(1, album="Wide", album_artist="Band"), id="c1", album_art="http://x/wide.jpg")]
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    pos = "sel => getComputedStyle(document.querySelector(sel)).backgroundPosition"
    wide = "[data-album^='Wide'] .cover"
    page.click("#keysBtn")
    assert page.is_disabled("#coverCenterToggle") and not page.is_checked("#coverCenterToggle")
    page.check("#coverShapeToggle")
    assert page.is_enabled("#coverCenterToggle")
    assert page.evaluate(pos, wide) == "50% 0%"  # at the top, level with the title beside it
    page.check("#coverCenterToggle")
    assert page.evaluate(pos, wide) == "50% 50%"
    assert page.evaluate("localStorage.getItem('flou_cover_align')") == "center"
    page.reload()
    page.wait_for_selector(".album")
    assert page.evaluate(pos, wide) == "50% 50%" and page.is_checked("#coverCenterToggle")
    page.click("#keysBtn")
    page.uncheck("#coverCenterToggle")
    assert page.evaluate(pos, wide) == "50% 0%" and page.evaluate("localStorage.getItem('flou_cover_align')") is None


# ---------- quality filter ----------


def audio_track(i, mime, rate="", bits="", album="A"):
    t = track(i, album=album, album_artist="Band")
    t["id"] = f"q{i}"
    t["resources"] = [
        {
            "uri": f"u{i}",
            "protocol": f"http-get:*:{mime}:*",
            "duration": "0:03:00",
            "sample_rate": rate,
            "bits_per_sample": bits,
        }
    ]
    return t


QUALITY_TRACKS = [
    audio_track(1, "audio/flac", "44100", "16"),  # cd
    audio_track(2, "audio/flac", "96000", "24"),  # hires
    audio_track(3, "audio/flac", "48000", "16"),  # cd (48 kHz is still CD-class)
    audio_track(4, "audio/mpeg", "44100"),  # lossy
    audio_track(5, "audio/mp4", "44100"),  # AAC (no bit depth) -> lossy
    audio_track(6, "audio/mp4", "44100", "16"),  # ALAC states its bit depth -> lossless
    audio_track(7, "audio/flac", "192000", "24"),  # hires
    audio_track(8, "application/x-unknown"),  # can't tell
]


def test_tracks_are_classified_by_audio_quality(page, api):
    open_app(page)
    got = page.evaluate("ts => ts.map(t => qualityClass(t))", QUALITY_TRACKS)
    assert got == ["cd", "hires", "cd", "lossy", "lossy", "cd", "hires", ""]


def test_the_quality_filter_narrows_the_track_list(page, api):
    api.routes["library/cached"] = {
        "tracks": QUALITY_TRACKS,
        "count": len(QUALITY_TRACKS),
        "scan_root": "root",
        "scanned_at": 1,
    }
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")

    def shown(value):
        page.select_option("#qualityFilter", value)
        page.wait_for_timeout(150)
        return page.eval_on_selector_all("[data-item]", "rs => rs.map(r => r.dataset.item).sort()")

    assert len(shown("")) == 8  # all, incl. the one we can't classify
    assert shown("hires") == ["q2", "q7"]
    assert shown("cd") == ["q1", "q3", "q6"]
    assert shown("lossless") == ["q1", "q2", "q3", "q6", "q7"]
    assert shown("lossy") == ["q4", "q5"]
    assert "2 tracks" in page.inner_text("#count")  # the counter follows the filter
    page.select_option("#qualityFilter", "")
    assert len(page.eval_on_selector_all("[data-item]", "rs => rs")) == 8


def test_the_quality_filter_also_works_in_live_mode(page, api):
    tree = {"0": [{"type": "container", "id": "a", "title": "Albums"}], "a": QUALITY_TRACKS}
    start_live(page, api, tree)
    page.click("[data-cid=a]")
    page.wait_for_selector("[data-item=q1]")
    page.select_option("#qualityFilter", "lossy")
    page.wait_for_timeout(150)
    assert page.eval_on_selector_all("[data-item]", "rs => rs.map(r => r.dataset.item).sort()") == ["q4", "q5"]


# ---------- volume display ----------


def test_the_volume_shows_the_device_step_and_the_db(page, api):
    api.routes.update(
        {
            "/volume": {
                "kind": "openhome",
                "raw": 33,
                "max": 100,
                "unity": 100,
                "db_per_step": 0.7179,
                "db": -48.1,
                "percent": 33,
                "muted": False,
            },
            "control": {"ok": True},
        }
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_function("document.querySelector('#volumeLabel').textContent.includes('33')")
    assert page.inner_text("#volumeLabel .volstep") == "33"  # the step as the Linn shows it (large, light) ...
    assert page.inner_text("#volumeLabel .voldb") == "\u221248.1 dB"  # ... then the dB, with a real minus sign
    assert page.evaluate("getComputedStyle(document.querySelector('#volumeLabel .volstep')).fontWeight") == "200"
    fill = "document.querySelector('#volume').style.getPropertyValue('--vol')"
    assert page.evaluate(fill) == "33%"  # the slider is filled up to the level
    page.evaluate(
        "() => { const v = document.querySelector('#volume'); v.value = 34; v.dispatchEvent(new Event('input')) }"
    )
    assert (page.inner_text("#volumeLabel .volstep"), page.inner_text("#volumeLabel .voldb")) == (
        "34",
        "\u221247.4 dB",
    )  # live while dragging
    assert page.evaluate(fill) == "34%"


def test_a_device_without_db_values_shows_a_percentage(page, api):
    api.routes["/volume"] = {"kind": "renderingcontrol", "raw": 33, "max": 100, "db": None, "percent": 33}
    open_app(page)
    select_renderer(page)
    page.wait_for_function("document.querySelector('#volumeLabel').textContent.includes('33')")
    assert page.inner_text("#volumeLabel") == "33%" and page.query_selector("#volumeLabel .voldb") is None


def test_a_fixed_volume_greys_out_the_slider_and_says_so(page, api):
    """The device's own volume control is switched off (issue #118): no level, no mute, no volume commands."""
    api.routes.update(
        {
            "/volume": {"kind": "fixed", "fixed": True, "raw": None, "max": None, "db": None, "percent": None},
            "control": {"ok": True},
        }
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_function("document.querySelector('#volumeLabel').textContent === 'Fixed volume'")
    assert page.is_disabled("#volume") and "fixed" in page.get_attribute("#volume", "class")
    assert "switched off" in page.get_attribute("#volume", "title")
    assert not page.is_visible("#muteBtn")
    api.actions()
    page.evaluate("document.activeElement.blur()")
    page.keyboard.press("Control+ArrowUp")
    page.keyboard.press("Control+m")
    page.dispatch_event("#volume", "wheel", {"deltaY": -100})
    page.wait_for_timeout(300)
    assert api.actions() == []


# ---------- shortcut overview ----------


def test_the_shortcut_overview_opens_and_closes(page, api):
    api.routes["control"] = {"ok": True}
    open_app(page)
    select_renderer(page)
    api.actions()
    assert not page.is_visible("#keysModal")
    page.keyboard.press("Control+/")
    assert page.is_visible("#keysModal")
    text = page.inner_text("#keysBody")
    assert "Play / pause" in text and "Jump to the playing track" in text and "Show this overview" in text
    page.keyboard.press("Space")
    page.wait_for_timeout(200)
    assert api.actions() == []  # playback keys are off while it is open
    page.keyboard.press("Escape")
    assert not page.is_visible("#keysModal")
    page.keyboard.press("F1")
    assert page.is_visible("#keysModal")
    page.keyboard.press("F1")  # toggles
    assert not page.is_visible("#keysModal")
    page.click("#keysBtn")
    assert page.is_visible("#keysModal")
    page.click("#keysModal", position={"x": 5, "y": 5})  # a click on the backdrop closes it
    assert not page.is_visible("#keysModal")


def test_the_overview_lists_what_the_user_guide_documents(page, api):
    """The overview and docs/user-guide.md must not drift apart."""
    import pathlib

    open_app(page)
    shortcuts = page.evaluate("SHORTCUTS.flatMap(([, rows]) => rows)")
    guide = (pathlib.Path(__file__).resolve().parent.parent / "docs" / "user-guide.md").read_text(encoding="utf-8")
    missing = [keys for keys, _ in shortcuts if f"| {keys} |" not in guide]
    assert not missing, f"shortcuts in the overview but not in docs/user-guide.md: {missing}"


# ---------- next / previous with the keyboard ----------


def start_cached_with_player(page, api, tracks):
    api.routes.update(
        {
            "library/cached": {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1},
            "control": {"ok": True},
        }
    )
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    select_renderer(page)
    page.wait_for_selector(".album")


def test_the_discogs_search_names_the_album_without_its_edition_notes(page, api):
    open_app(page)
    url = "(a) => discogsUrl(...a)"
    base = "https://www.discogs.com/search/?type=all&q="
    assert page.evaluate(url, ["Kind of Blue", "Miles Davis"]) == base + "Miles%20Davis%20Kind%20of%20Blue"
    assert page.evaluate(url, ["Abbey Road (Remastered 2009)", "The Beatles"]) == base + "The%20Beatles%20Abbey%20Road"
    assert page.evaluate(url, ["Blue [Deluxe Edition]", "Joni Mitchell"]) == base + "Joni%20Mitchell%20Blue"
    assert page.evaluate(url, ["Pure Jazz Moods", "Various Artists"]) == base + "Pure%20Jazz%20Moods"  # a compilation
    assert page.evaluate(url, ["Unknown Album", "X"]) == "" and page.evaluate(url, ["", "X"]) == ""
    assert page.evaluate(url, ["Rock & Roll?", "AC/DC"]) == base + "AC%2FDC%20Rock%20%26%20Roll%3F"


def test_an_album_and_the_playing_track_can_be_looked_up_on_discogs(page, api):
    start_cached_with_player(page, api, [dict(track(1, album="Kind of Blue", album_artist="Miles Davis"), id="c1")])
    link = page.locator(".album .albumqueue a.discogs")
    assert link.get_attribute("href").endswith("q=Miles%20Davis%20Kind%20of%20Blue")
    assert link.get_attribute("target") == "_blank" and "noopener" in link.get_attribute("rel")
    assert page.evaluate("getComputedStyle(document.querySelector('.albumqueue a.discogs')).visibility") == "hidden"
    page.hover(".album .albuminfo")
    assert link.is_visible()  # beside ▶ and + Queue, while the pointer is on the album

    height = "document.querySelector('header').getBoundingClientRect().height"
    before = page.evaluate(height)
    assert page.is_hidden("#npDiscogs")  # nothing playing: nothing to look up
    page.dblclick("[data-item=c1]")
    page.wait_for_selector(".npsub.haslink")
    assert page.get_attribute("#npDiscogs", "href").endswith("q=Miles%20Davis%20Kind%20of%20Blue")
    assert page.evaluate(height) == before  # the header keeps its height
    sub = page.evaluate("""() => { const r = (s) => document.querySelector(s).getBoundingClientRect();
        const lcd = r('.lcdtext'), t = r('#playingSub'); return [lcd.left + lcd.width / 2, t.left + t.width / 2] }""")
    assert abs(sub[0] - sub[1]) < 1  # the line stays centred
    page.hover(".lcd")
    page.wait_for_function("getComputedStyle(document.querySelector('#npDiscogs')).opacity === '1'")
    page.evaluate("setNowSub('Radio Paradise', '')")  # a station: no album
    assert page.is_hidden("#npDiscogs")


def test_an_album_in_the_queue_can_be_looked_up_on_discogs(page, api):
    entries = [
        {
            "id": i,
            "uri": f"u{i}",
            "title": f"T{i}",
            "artist": "Miles Davis",
            "album_artist": "Miles Davis",
            "album": "Kind of Blue",
            "album_art": "",
            "duration": "0:03:00",
        }
        for i in (1, 2)
    ]
    api.routes["/queue"] = {"active": True, "token": 1, "entries": entries, "current_id": 1, "state": "Playing"}
    start_cached_with_player(page, api, [dict(track(1, album_artist="Band"), id="c1")])
    page.wait_for_function("queue.supported")
    page.click("#tabQueue")
    page.wait_for_selector("tr.qgroup a.discogs", state="attached")
    assert page.get_attribute("tr.qgroup a.discogs", "href").endswith("q=Miles%20Davis%20Kind%20of%20Blue")
    page.hover("tr.qgroup .qalbum")
    assert page.is_visible("tr.qgroup a.discogs")
    assert page.get_attribute("#npDiscogs", "href").endswith("q=Miles%20Davis%20Kind%20of%20Blue")  # what plays


def test_ctrl_arrows_step_through_the_displayed_tracks_in_the_cached_library(page, api):
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2, 3)])
    page.dblclick("[data-item=c1]")
    page.wait_for_timeout(150)

    def uris():
        return [p["uri"] for p in api.posts if p.get("action") == "set_uri"]

    assert uris() == ["u1"]
    page.keyboard.press("Control+ArrowRight")
    page.wait_for_timeout(200)
    assert uris() == ["u1", "u2"]  # next
    assert page.get_attribute("tr.playing", "data-item") == "c2"
    page.keyboard.press("Control+ArrowLeft")
    page.wait_for_timeout(200)
    assert uris() == ["u1", "u2", "u1"]  # previous
    page.keyboard.press("Control+ArrowLeft")
    page.wait_for_timeout(200)
    assert len(uris()) == 3  # nothing before the first track
    page.dblclick("[data-item=c3]")
    page.wait_for_timeout(150)
    page.keyboard.press("Control+ArrowRight")
    page.wait_for_timeout(200)
    assert uris()[-1] == "u3"  # nothing after the last track


def queue_api(fail=False):
    """A renderer with an OpenHome playlist: GET reads it, POST changes it (or fails)."""

    def answer(req):
        if req.method == "POST" and fail:
            return 502, {"detail": "Playlist action failed"}
        return (
            {"ok": True}
            if req.method == "POST"
            else {"active": False, "token": 1, "entries": [], "current_id": 0, "state": "Stopped"}
        )

    return answer


def test_double_click_on_an_openhome_device_plays_the_album_through_the_device_queue(page, api):
    api.routes["/queue"] = queue_api()
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2, 3)])
    page.wait_for_function("queue.supported")
    page.dblclick("[data-item=c2]")
    page.wait_for_timeout(200)
    replace = [p for p in api.posts if p.get("action") == "replace"]
    assert [i["uri"] for i in replace[0]["items"]] == ["u1", "u2", "u3"] and replace[0][
        "start"
    ] == 1  # whole album, from track 2
    assert not [p for p in api.posts if p.get("action") == "set_uri"]


def test_two_clicks_the_system_does_not_report_as_a_double_click_still_play_the_track(page, api):
    api.routes["/queue"] = queue_api()
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2, 3)])
    page.wait_for_function("queue.supported")
    replaced = lambda: [p["start"] for p in api.posts if p.get("action") == "replace"]  # noqa: E731
    page.click("[data-item=c1]")  # one click, or one each on two rows: nothing
    page.click("[data-item=c3]")
    page.wait_for_timeout(700)
    assert replaced() == []
    page.click("[data-item=c2]", position={"x": 60, "y": 8})  # too far apart for the browser's own dblclick
    page.click("[data-item=c2]", position={"x": 90, "y": 8})
    page.wait_for_timeout(700)
    assert replaced() == [1]
    page.dblclick("[data-item=c3]")  # one the browser does report plays once, not twice
    page.wait_for_timeout(200)
    assert replaced() == [1, 2]


def test_if_the_device_queue_fails_double_click_falls_back_to_the_single_track(page, api):
    api.routes["/queue"] = queue_api(fail=True)
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2)])
    page.wait_for_function("queue.supported")
    page.dblclick("[data-item=c2]")
    page.wait_for_timeout(300)
    assert [p["uri"] for p in api.posts if p.get("action") == "set_uri"] == ["u2"]


def test_media_keys_control_playback_and_the_panel_sees_the_track(page, api):
    reported, keys = [], []
    api.routes["media/state"] = lambda req: reported.append(__import__("json").loads(req.post_data)) or {"ok": True}
    api.routes["media/command"] = lambda req: {"command": keys.pop(0) if keys else None}
    api.routes["media/settings"] = {"mpris": True, "active": True, "available": True, "error": ""}
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2)])
    page.dblclick("[data-item=c1]")
    page.wait_for_timeout(200)
    keys.append("next")  # media key "next"
    page.wait_for_function(
        "document.querySelector('tr.playing')?.dataset.item === 'c2'", timeout=8000
    )  # the "next" key
    assert [p["uri"] for p in api.posts if p.get("action") == "set_uri"] == ["u1", "u2"]
    page.wait_for_timeout(1300)
    assert (
        reported[-1]["title"] == "Track 2"
        and reported[-1]["artist"] == "Artist X"
        and reported[-1]["album"] == "Album One"
    )


def test_without_a_device_queue_double_click_plays_the_single_track(page, api):
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2)])
    page.dblclick("[data-item=c2]")
    page.wait_for_timeout(200)
    assert [p["uri"] for p in api.posts if p.get("action") == "set_uri"] == ["u2"]
    assert not [p for p in api.posts if p.get("action") == "replace"]


def test_next_follows_the_filtered_list_and_does_nothing_when_the_playing_track_is_hidden(page, api):
    tracks = [
        audio_track(1, "audio/flac", "44100", "16"),
        audio_track(2, "audio/mpeg", "44100"),
        audio_track(3, "audio/flac", "96000", "24"),
    ]
    start_cached_with_player(page, api, tracks)
    page.select_option("#qualityFilter", "lossless")
    page.wait_for_timeout(150)  # q1 and q3 remain
    page.dblclick("[data-item=q1]")
    page.wait_for_timeout(150)
    page.keyboard.press("Control+ArrowRight")
    page.wait_for_timeout(200)
    assert [p["uri"] for p in api.posts if p.get("action") == "set_uri"] == ["u1", "u3"]  # skips the hidden MP3
    page.select_option("#qualityFilter", "lossy")
    page.wait_for_timeout(150)  # the playing track (q3) is now hidden
    api.posts.clear()
    page.keyboard.press("Control+ArrowRight")
    page.wait_for_timeout(200)
    assert api.posts == []


def test_ctrl_arrows_step_through_the_open_folder_in_live_mode(page, api):
    tree = {"0": [{"type": "container", "id": "a", "title": "Albums"}], "a": [track(1), track(2), track(3)]}
    start_live(page, api, tree)
    api.routes["control"] = {"ok": True}
    page.click("[data-cid=a]")
    page.dblclick("[data-item=t2]")
    page.wait_for_timeout(150)
    page.keyboard.press("Control+ArrowRight")
    page.wait_for_timeout(200)
    page.keyboard.press("Control+ArrowLeft")
    page.wait_for_timeout(200)
    page.keyboard.press("Control+ArrowLeft")
    page.wait_for_timeout(200)
    assert [p["uri"] for p in api.posts if p.get("action") == "set_uri"] == ["u2", "u3", "u2", "u1"]


# ---------- library health ----------


def htrack(
    i,
    album="A",
    album_artist="",
    artist="",
    art="x.jpg",
    year="2001",
    genre="Rock",
    number=None,
    title=None,
    quality_mime="audio/flac",
    rate="44100",
    bits="16",
):
    return {
        "type": "item",
        "id": f"h{i}",
        "title": title or f"Song {i}",
        "artist": artist,
        "album": album,
        "album_artist": album_artist,
        "album_art": art,
        "date": year,
        "genre": genre,
        "track_number": str(number if number is not None else i),
        "class": "object.item.audioItem.musicTrack",
        "resources": [
            {
                "uri": f"u{i}",
                "protocol": f"http-get:*:{quality_mime}:*",
                "duration": "0:03:00",
                "sample_rate": rate,
                "bits_per_sample": bits,
            }
        ],
    }


def analyze(page, tracks):
    return page.evaluate(
        """ts => { enrichTracks(ts); const r = analyzeLibrary(ts);
        return Object.fromEntries(r.checks.map(c => [c.id, c.items.map(i => [i.albumArtist, i.artist, i.album, i.note])])) }""",
        tracks,
    )


def test_health_finds_artist_tag_problems(page, api):
    open_app(page)
    r = analyze(
        page,
        [
            htrack(1, album="Only AA", album_artist="AA", artist=""),  # Album Artist but no Artist
            htrack(2, album="Only Artist", album_artist="", artist="Solo"),  # Artist but no Album Artist
            htrack(3, album="Nobody", album_artist="", artist=""),  # neither
            htrack(4, album="Fine", album_artist="AA", artist="AA"),
        ],
    )
    assert [x[2] for x in r["aa_no_artist"]] == ["Only AA"] and "1 of 1 track" in r["aa_no_artist"][0][3]
    assert [x[2] for x in r["artist_no_aa"]] == ["Only Artist"]
    assert [x[2] for x in r["no_artist"]] == ["Nobody"]


def test_health_finds_missing_cover_year_genre_and_title(page, api):
    open_app(page)
    r = analyze(
        page,
        [
            htrack(1, album="No cover", album_artist="B", artist="B", art=""),
            htrack(2, album="Part cover", album_artist="B", artist="B", art=""),
            htrack(3, album="Part cover", album_artist="B", artist="B"),
            htrack(4, album="Bare", album_artist="B", artist="B", year="", genre=""),
            htrack(5, album="", album_artist="B", artist="B"),
        ],
    )
    assert [x[2] for x in r["no_cover"]] == ["No cover"]
    assert [x[2] for x in r["partial_cover"]] == ["Part cover"]
    assert [x[2] for x in r["no_year"]] == ["Bare"] and [x[2] for x in r["no_genre"]] == ["Bare"]
    assert len(r["no_album"]) == 1


def test_health_checks_track_numbers_duplicates_and_mixed_quality(page, api):
    open_app(page)
    r = analyze(
        page,
        [
            htrack(1, album="Gaps", album_artist="C", artist="C", number=1),
            htrack(2, album="Gaps", album_artist="C", artist="C", number=3),
            htrack(3, album="Repeat", album_artist="C", artist="C", number=1),
            htrack(4, album="Repeat", album_artist="C", artist="C", number=1),
            htrack(5, album="Nums", album_artist="C", artist="C", number=0),
            htrack(6, album="Nums", album_artist="C", artist="C", number=1),
            htrack(7, album="Dup", album_artist="C", artist="C", title="Same"),
            htrack(8, album="Dup", album_artist="C", artist="C", title="same!"),
            htrack(9, album="Mixed", album_artist="C", artist="C", number=1),
            htrack(
                10, album="Mixed", album_artist="C", artist="C", number=2, quality_mime="audio/mpeg", rate="", bits=""
            ),
            htrack(11, album="Single", album_artist="C", artist="C"),
        ],
    )
    notes = {x[2]: x[3] for x in r["track_numbers"]}
    assert "missing: 2" in notes["Gaps"] and "repeated: 1" in notes["Repeat"] and "1 without number" in notes["Nums"]
    assert [x[2] for x in r["dup_titles"]] == ["Dup"]
    assert [x[2] for x in r["mixed_quality"]] == ["Mixed"]
    assert [x[2] for x in r["single_track"]] == ["Single"]
    assert "Song 11" not in str(r["track_numbers"])  # a one-track album has no numbering to check


def test_health_finds_split_albums_and_spelling_variants(page, api):
    open_app(page)
    r = analyze(
        page,
        [
            htrack(1, album="Hits", album_artist="The Band", artist="The Band"),
            htrack(2, album="Hits", album_artist="", artist="The Band"),
            htrack(3, album="Other", album_artist="Beatles", artist="Beatles"),
            htrack(4, album="Other 2", album_artist="The Beatles", artist="The Beatles"),
            htrack(5, album="Third", album_artist="beatles", artist="Beatles"),
        ],
    )
    assert [(x[2], x[3]) for x in r["split_aa"]] == [("Hits", 'also exists with Album Artist "The Band"')]
    names = [x[0] or x[1] for x in r["variant_names"]]
    assert any("Beatles" in n and "The Beatles" in n for n in names)


def test_health_compares_each_artist_of_a_track_on_its_own(page, api):
    open_app(page)
    a = htrack(1, album="One", album_artist="AA", artist="al.so, Robi")
    a["artists"] = ["al.so", "Robi"]
    b = htrack(2, album="Two", album_artist="AA", artist="ROBI")
    c = htrack(3, album="Three", album_artist="AA", artist="Robi, al.so")
    c["artists"] = ["Robi", "al.so"]
    r = analyze(page, [a, b, c])
    # "ROBI" is a spelling of "Robi"; the two lines of the same artists in another order are not
    assert [x[1] for x in r["variant_names"]] == ["ROBI  |  Robi"]


def test_the_health_view_lists_the_findings_and_jumps_to_the_album(page, api):
    tracks = [
        htrack(1, album="Needs love", album_artist="AA", artist="", art=""),
        htrack(2, album="Fine", album_artist="X", artist="X"),
    ]
    api.routes["library/cached"] = {"tracks": tracks, "count": 2, "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    page.click("#healthBtn")
    assert page.is_visible("#healthView") and not page.is_visible(".facets")
    assert "2 albums" in page.inner_text("#healthInfo") and "with findings" in page.inner_text("#healthInfo")
    counts = page.eval_on_selector_all(
        ".hcheck", "bs => Object.fromEntries(bs.map(b => [b.dataset.check, b.querySelector('.hcount').textContent]))"
    )
    assert counts["aa_no_artist"] == "1" and counts["no_cover"] == "1" and counts["no_artist"] == "✓"
    assert "Needs love" in page.inner_text("#healthDetail")  # the first check is selected
    page.click(".hcheck[data-check=no_cover]")
    assert "Needs love" in page.inner_text("#healthDetail")
    page.click("#healthDetail tr[data-row='0']")  # jump to the album in the library
    assert page.evaluate("document.querySelector('main').dataset.tab") == "library"
    assert page.input_value("#search") == "Needs love"
    assert page.eval_on_selector_all(".albumtitle", "ts => ts.map(t => t.textContent)") == ["Needs love (1)"]


def test_clear_library_empties_the_list_and_deletes_the_cache(page, api):
    tracks = [htrack(1, album="Needs love", album_artist="AA", artist="X")]
    api.routes["library/cached"] = {"tracks": tracks, "count": 1, "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    page.on("dialog", lambda d: d.accept())
    page.click("#libMore")
    page.click("#clearLibrary")
    page.wait_for_function("!document.querySelector('.album')")
    assert "cleared" in page.inner_text("#breadcrumb").lower()
    assert "DELETE library/cached" in api.requests


def test_the_health_view_explains_when_there_is_no_scanned_library(page, api):
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.click("#healthBtn")
    assert page.is_visible("#healthEmpty") and not page.is_visible("#healthBody")


def test_the_health_icon_toggles_the_view_and_is_highlighted_while_open(page, api):
    open_app(page)
    assert page.query_selector("#tabHealth") is None  # it is an icon in the header, not a tab
    page.click("#healthBtn")
    assert page.evaluate("document.querySelector('main').dataset.tab") == "health"
    assert (
        "active" in page.get_attribute("#healthBtn", "class")
        and page.get_attribute("#healthBtn", "aria-pressed") == "true"
    )
    page.click("#healthBtn")  # again: back to the library
    assert page.evaluate("document.querySelector('main').dataset.tab") == "library"
    assert "active" not in page.get_attribute("#healthBtn", "class")
    page.click("#healthBtn")
    page.click("#tabLibrary")  # the Library tab also leaves it
    assert page.evaluate("document.querySelector('main').dataset.tab") == "library" and not page.is_visible(
        "#healthView"
    )


# ---------- interface zoom ----------


def test_zoom_keys_scale_the_interface_and_the_level_is_remembered(page, api):
    open_app(page)

    def zoom():
        return page.evaluate("uiZoom")

    assert zoom() == 1
    page.keyboard.press("Control+=")
    assert zoom() == 1.1
    page.keyboard.press("Control+Equal")
    page.keyboard.press("Control+Equal")
    assert zoom() == 1.5
    assert page.evaluate("document.documentElement.style.zoom") == "1.5"
    assert "150%" in page.inner_text("#toast")
    page.reload()
    assert page.evaluate("uiZoom") == 1.5  # remembered
    page.keyboard.press("Control+-")
    assert zoom() == 1.25
    page.keyboard.press("Control+0")
    assert zoom() == 1
    assert page.evaluate("document.documentElement.style.zoom") == ""


def test_the_layout_still_fits_when_zoomed(page, api):
    open_app(page)
    for z in (0.75, 1.5, 2, 3):
        page.set_viewport_size(
            {"width": int(1100 * z), "height": int(650 * z)}
        )  # a screen that is 1100x650 at this zoom
        page.evaluate("z => setZoom(z)", z)
        page.wait_for_timeout(50)
        fits = page.evaluate("""() => { const f = document.querySelector('.statusbar').getBoundingClientRect();
            return [document.documentElement.scrollHeight <= innerHeight + 1, f.bottom <= innerHeight + 1, f.top > 0] }""")
        assert fits == [True, True, True], f"zoom {z}: {fits}"
        page.click("#aboutBtn")
        box = page.evaluate(
            "(() => { const r = document.querySelector('#aboutModal .modal-content').getBoundingClientRect(); return [r.left >= 0, r.top >= 0, r.right <= innerWidth + 1, r.bottom <= innerHeight + 1] })()"
        )
        assert box == [True, True, True, True], f"zoom {z}: about dialog {box}"
        page.keyboard.press("Escape")


def test_the_overview_lists_the_zoom_shortcuts(page, api):
    open_app(page)
    page.keyboard.press("F1")
    text = page.inner_text("#keysBody")
    assert "Zoom the interface" in text and "Reset the zoom" in text


# ---------- "the library on the server has changed" ----------


def test_a_changed_server_library_is_pointed_out_until_reloaded_or_dismissed(page, api):
    tracks = [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2)]
    state = {"changed": True, "update_id": 8}
    api.routes.update(
        {
            "library/cached": {"tracks": tracks, "count": 2, "scan_root": "root", "scanned_at": 1},
            "library/changed": lambda req: {"known": True, **state},
            "devices/restore": {"devices": [SERVER, PLAYER]},
            "scan/progress": {"running": False},
            "scan": {"tracks": tracks, "count": 2, "scan_root": "root", "stats": {}},
        }
    )
    page.add_init_script("localStorage.setItem('flou_libmode','cached'); localStorage.setItem('flou_server','srv1')")
    open_app(page)
    page.wait_for_selector("#libChanged:not(.hidden)")
    page.click("#libChangedDismiss")  # "Not now" ...
    assert page.is_hidden("#libChanged")
    page.reload()
    page.wait_for_selector(".album")
    page.wait_for_timeout(300)
    assert page.is_hidden("#libChanged")  # ... stays quiet for this change
    state["update_id"] = 9  # the server changes again
    page.reload()
    page.wait_for_selector("#libChanged:not(.hidden)")
    page.click("#libChangedReload")  # Reload library = a fresh scan
    page.wait_for_function("document.querySelector('#loadLibrary:not(.busy)')")
    assert "POST scan" in api.requests and page.is_hidden("#libChanged")
    page.click("#tabLive")
    assert page.is_hidden("#libChanged")  # never in Live mode


# ---------- TIDAL ----------


def ttrack(i, available=True):
    return {
        "id": str(i),
        "title": f"Tidal {i}",
        "artist": "Miles",
        "album": "Kind of Blue",
        "album_id": "5",
        "track_number": i,
        "duration": 185,
        "quality": "LOSSLESS",
        "album_art": "",
        "available": available,
        "uri": f"tidal://track?version=1&trackId={i}",
        "metadata": f"<m{i}/>",
    }


def tidal_routes(api, logged_in=True):
    api.routes.update(
        {
            "tidal/status": {"available": True, "logged_in": logged_in, "user": "miles@example.org"},
            "tidal/search": {
                "artists": [{"id": "7", "name": "Miles", "picture": ""}],
                "albums": [
                    {
                        "id": "5",
                        "title": "Kind of Blue",
                        "artist": "Miles",
                        "year": 1959,
                        "tracks": 3,
                        "quality": "LOSSLESS",
                        "album_art": "",
                    }
                ],
                "tracks": [ttrack(9)],
            },
            "tidal/albums/5": {
                "album": {
                    "id": "5",
                    "title": "Kind of Blue",
                    "artist": "Miles",
                    "year": 1959,
                    "tracks": 3,
                    "quality": "LOSSLESS",
                    "album_art": "",
                },
                "tracks": [ttrack(1), ttrack(2, available=False), ttrack(3)],
            },
            "/tidal": {"supported": True, "user": "miles", "enabled": True, "status": "", "ready": True},
            "/queue": queue_api(),
        }
    )


def test_tidal_search_album_and_play_through_the_device_queue(page, api):
    tidal_routes(api)
    open_app(page)
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.click("#tidalBtn")
    page.wait_for_selector("#tidalSearch:visible")
    assert page.inner_text("#tidalDevice") == "Device plays TIDAL as miles"
    page.fill("#tidalSearch", "miles")
    page.press("#tidalSearch", "Enter")
    page.wait_for_selector("[data-talbum='5']")
    assert page.inner_text(".ttable .title") == "Tidal 9"
    page.click("[data-talbum='5']")
    page.wait_for_selector("[data-tplay]")
    page.click("[data-tplay]")
    page.wait_for_timeout(200)
    replace = [p for p in api.posts if p.get("action") == "replace"]
    assert [i["uri"] for i in replace[0]["items"]] == [
        "tidal://track?version=1&trackId=1",
        "tidal://track?version=1&trackId=3",
    ]  # unavailable left out
    api.posts.clear()
    page.dblclick("tr[data-ti='2']")
    page.wait_for_timeout(200)  # track 3: the album from there
    replace = [p for p in api.posts if p.get("action") == "replace"]
    assert replace[0]["start"] == 1 and len(replace[0]["items"]) == 2
    page.click("[data-tback]")
    page.wait_for_selector("[data-talbum='5']")
    # the header icon toggles back to the library, and its active state stays readable
    assert page.get_attribute("#tidalBtn", "aria-pressed") == "true"
    page.click("#tidalBtn")
    assert page.evaluate("currentTab()") == "library"


def test_tidal_needs_a_linn_output_device(page, api):
    tidal_routes(api)
    open_app(page)
    page.click("#tidalBtn")
    page.wait_for_selector("#tidalSearch:visible")
    assert "Select a Linn/OpenHome output device" in page.inner_text("#tidalDevice")
    page.fill("#tidalSearch", "miles")
    page.press("#tidalSearch", "Enter")
    page.wait_for_selector(".ttable tr[data-ti='0']")
    page.dblclick(".ttable tr[data-ti='0']")
    page.wait_for_timeout(200)
    assert not [p for p in api.posts if p.get("action") in ("insert", "replace")]
    assert "output device" in page.inner_text("#toast")


def test_tidal_login_shows_link_and_code(page, api):
    state = {"started": False}

    def status(req):
        if not state["started"]:
            return {"available": True, "logged_in": False}
        return {
            "available": True,
            "logged_in": False,
            "login": {"url": "https://link.tidal.com/ABCDE", "code": "ABCDE", "expires_in": 300},
        }

    def login(req):
        state["started"] = True
        return status(req)

    api.routes.update({"tidal/status": status, "tidal/login": login})
    open_app(page)
    page.click("#tidalBtn")
    page.wait_for_selector("#tidalLoginStart:visible")
    assert not page.is_visible("#tidalSearch")
    page.click("#tidalLoginStart")
    page.wait_for_selector("#tidalLoginLink:visible")
    assert (
        page.inner_text("#tidalLoginCode") == "ABCDE"
        and page.get_attribute("#tidalLoginUrl", "href") == "https://link.tidal.com/ABCDE"
    )
    api.routes["tidal/status"] = {"available": True, "logged_in": True, "user": "miles@example.org"}
    page.wait_for_selector("#tidalSearch:visible", timeout=5000)  # the page notices the login by itself
    assert page.inner_text("#tidalAccount") == "Logged in as miles@example.org"


def test_tidal_explains_when_the_selected_device_has_no_usable_playlist(page, api):
    tidal_routes(api)
    api.routes["/queue"] = lambda req: (502, {"detail": "no playlist"})
    open_app(page)
    select_renderer(page)
    page.click("#tidalBtn")
    page.fill("#tidalSearch", "miles")
    page.press("#tidalSearch", "Enter")
    page.wait_for_selector(".ttable tr[data-ti='0']")
    page.dblclick(".ttable tr[data-ti='0']")
    page.wait_for_timeout(300)
    assert "no usable playlist" in page.inner_text("#toast")  # not "select an output device": one is selected
    assert not [p for p in api.posts if p.get("action") in ("insert", "replace")]


def test_a_device_search_that_hangs_can_be_cancelled(page, api):
    api.routes.update({"devices/restore": {"devices": []}, "discover": {"devices": [SERVER, PLAYER]}})
    open_app(page)
    page.evaluate("""() => { const real = window.fetch; window.hang = true;
        window.fetch = (url, opt) => !(window.hang && String(url).includes('/api/discover')) ? real(url, opt)
          : new Promise((_, rej) => opt.signal.addEventListener('abort', () => rej(new DOMException('aborted', 'AbortError')))) }""")
    open_devices(page)
    page.click("#discover")
    assert "Cancel search" in page.inner_text("#discover")
    open_devices(page)
    page.click("#discover")  # the same button cancels
    page.wait_for_function("document.querySelector('#discover').textContent === 'Search devices'")
    assert page.evaluate("logEntries.some(e => e.msg === 'Device search cancelled' && e.level === 'info')")
    assert not page.evaluate("logEntries.some(e => e.level === 'error')")  # a cancel is not an error
    page.evaluate("window.hang = false")
    open_devices(page)
    page.click("#discover")  # and searching works again afterwards
    page.wait_for_function("document.querySelectorAll('#server option').length > 1")


# ---------- Radio ----------


def radio_station(i, name=None):
    return {
        "id": f"s{i}",
        "name": name or f"Station {i}",
        "url": f"http://radio/{i}",
        "codec": "MP3",
        "bitrate": 128,
        "country": "Germany",
        "tags": "jazz",
        "logo": "",
        "uri": f"http://radio/{i}",
        "metadata": f"<m{i}/>",
    }


def test_radio_search_play_and_favourite(page, api):
    favs = {"stations": []}
    api.routes.update(
        {
            "radio/search": {"stations": [radio_station(1), radio_station(2)]},
            "radio/favourites": lambda r: favs,
            "/queue": queue_api(),
        }
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.click("#radioBtn")
    page.wait_for_selector("#radioSearch:visible")
    assert page.get_attribute("#radioBtn", "aria-pressed") == "true"
    page.fill("#radioSearch", "jazz")
    page.press("#radioSearch", "Enter")
    page.wait_for_selector("tr[data-rs='1']")
    api.posts.clear()
    page.dblclick("tr[data-rs='1']")
    page.wait_for_timeout(200)
    replace = [p for p in api.posts if p.get("action") == "replace"]
    assert replace[0]["items"] == [{"uri": "http://radio/2", "metadata": "<m2/>"}] and replace[0]["play"] is True
    page.hover("tr[data-rs='0']")
    page.click("[data-radd='rs:0']")
    page.wait_for_timeout(200)
    assert [p for p in api.posts if p.get("action") == "insert"][0]["items"][0]["uri"] == "http://radio/1"
    page.click("#radioBtn")
    assert page.evaluate("currentTab()") == "library"


def test_radio_browse_by_country_and_reset(page, api):
    seen = []
    api.routes.update(
        {
            "radio/facets": {"items": [{"name": "Germany", "count": 900}, {"name": "France", "count": 700}]},
            "radio/search": lambda r: seen.append(r.url) or {"stations": [radio_station(1)]},
            "radio/favourites": {"stations": []},
            "/queue": queue_api(),
        }
    )
    open_app(page)
    page.click("#radioBtn")
    page.click("#radioBrowse")
    page.wait_for_selector(".rfacet")
    page.fill("#radioFacetFilter", "fra")
    assert page.locator(".rfacet").count() == 1
    page.click(".rfacet")
    page.wait_for_selector("tr[data-rs='0']")
    assert page.is_hidden("#radioBrowser") and "Country: France" in page.inner_text("#radioChips")
    assert "country=France" in seen[-1]
    page.click("#radioClear")  # resets the words and the chosen country
    page.wait_for_selector("#radioChips.hidden", state="attached")
    assert page.locator("tr[data-rs]").count() == 0 and page.is_hidden("#radioClear")


def test_radio_search_bar_can_be_folded_away(page, api):
    api.routes.update({"radio/favourites": {"stations": []}, "/queue": queue_api()})
    open_app(page)
    page.click("#radioBtn")
    page.wait_for_selector("#radioSearch:visible")
    page.click("#radioCollapse")
    assert page.is_hidden("#radioSearch") and page.get_attribute("#radioCollapse", "aria-expanded") == "false"
    page.click("#radioCollapse")
    assert page.is_visible("#radioSearch")


def test_radio_needs_a_linn_output_device(page, api):
    api.routes.update(
        {"radio/search": {"stations": [radio_station(1)]}, "radio/favourites": {"stations": []}, "/queue": queue_api()}
    )
    open_app(page)
    page.click("#radioBtn")
    page.wait_for_selector("#radioSearch:visible")
    assert "Select a Linn/OpenHome output device" in page.inner_text("#radioDevice")
    page.fill("#radioSearch", "jazz")
    page.press("#radioSearch", "Enter")
    page.wait_for_selector("tr[data-rs='0']")
    page.dblclick("tr[data-rs='0']")
    page.wait_for_selector("#toast:not(.hidden)")
    assert not [p for p in api.posts if p.get("action")]


def test_concert_mode_shows_the_playing_track_and_closes_with_escape(page, api):
    api.routes.update(
        {
            "control": {"ok": True},
            "/stream": {"supported": True, "codec": "FLAC", "sample_rate": 96000, "bit_depth": 24, "bit_rate": 2304000},
        }
    )
    open_app(page)
    select_renderer(page)
    page.wait_for_selector("#npQuality:not(.hidden)")  # the quality comes from the device, as in real use
    page.evaluate("""() => { const t = {id: 'c1', title: 'Blue in Green', artist: 'Miles Davis', album: 'Kind of Blue', date: '1959-08-17', album_art: '', resources: []};
                            state.tracks.push(t); state.nowPlayingId = 'c1';
                            setVolumeLabel(42, -19.5); setProgress(30, 120, true, true) }""")
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.wait_for_timeout(400)
    assert page.inner_text("#concertTitle") == "Blue in Green"
    assert page.inner_text("#concertArtist") == "Miles Davis"
    assert page.inner_text("#concertAlbum") == "Kind of Blue · 1959"
    assert page.text_content("#concertGrade") == "Hi-Res"
    assert page.inner_text("#concertFormat") == "96 kHz · 24 bit"  # compact by default
    assert page.inner_text("#concertVolStep") == "42" and page.inner_text("#concertVolDb") == "\u221219.5 dB"
    page.click("#concertDetails")
    page.wait_for_timeout(100)
    assert page.inner_text("#concertFormat") == "FLAC · 96 kHz · 24 bit · 2304 kbps"
    page.keyboard.press("Escape")
    page.wait_for_selector("#concert", state="hidden")


def test_concert_mode_shows_the_cover_of_the_header_display(page, api):
    """Also when the playing track isn't one the library knows (radio, TIDAL, started on the device)."""
    open_app(page)
    art = "data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2210%22 height=%2210%22><rect width=%2210%22 height=%2210%22 fill=%22red%22/></svg>"
    page.evaluate(
        """art => { $('#playing').textContent = 'Some Station'; $('#playingSub').textContent = 'Live'; setNowCover(art) }""",
        art,
    )
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.wait_for_timeout(400)
    assert page.inner_text("#concertTitle") == "Some Station"
    assert "svg+xml" in page.evaluate("getComputedStyle($('#concertCover')).backgroundImage")
    assert page.evaluate("$('#concertCover').classList.contains('nocover')") is False
    box = page.evaluate(
        "(() => { const r = $('#concertCover').getBoundingClientRect(); return [r.width, r.height] })()"
    )
    assert (
        box[0] > 100 and box[0] == box[1]
    )  # a square with a real height of its own (older Qt WebEngine has no aspect-ratio)


# ---------- idle load (fewer CPU wakeups) ----------


def set_hidden(page, hidden):
    page.evaluate(
        """h => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => h});
                            document.dispatchEvent(new Event('visibilitychange')) }""",
        hidden,
    )


def test_background_polls_slow_down_while_hidden_and_are_never_doubled(page, api):
    api.routes.update({"/capabilities": {"supported": False}})
    open_app(page)
    select_renderer(page)
    page.wait_for_timeout(300)
    page.evaluate("""() => { for (let i = 0; i < 5; i++) for (const h of [true, false]) {   // minimize / restore while the polls run:
                               Object.defineProperty(document, 'hidden', {configurable: true, get: () => h});   // each runs at once, but only once
                               document.dispatchEvent(new Event('visibilitychange')) } }""")
    page.wait_for_timeout(100)
    api.requests.clear()
    page.wait_for_timeout(3400)
    assert sum("/capabilities" in r for r in api.requests) == 1  # every 3 s, not 6 loops side by side
    set_hidden(page, True)
    page.wait_for_timeout(100)
    api.requests.clear()
    page.wait_for_timeout(7000)
    assert sum("/capabilities" in r for r in api.requests) <= 1  # 12 s while hidden (one may still have been due)
    api.requests.clear()
    set_hidden(page, False)
    page.wait_for_timeout(200)
    assert sum("/capabilities" in r for r in api.requests) == 1  # back: brought up to date at once


def test_concert_mode_and_the_clock_only_tick_when_someone_can_see_them(page, api):
    open_app(page)
    page.evaluate("""() => { window.__ticks = {concert: 0, clock: 0};
                            const c = drawConcert; drawConcert = () => { __ticks.concert++; c() };
                            const d = drawProgress; drawProgress = () => { __ticks.clock++; d() } }""")
    page.wait_for_timeout(1200)
    assert page.evaluate("__ticks") == {"concert": 0, "clock": 0}  # closed, nothing playing: no wakeups at all
    page.evaluate("setProgress(30, 120, true, true)")
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.evaluate("__ticks = {concert: 0, clock: 0}")
    page.wait_for_timeout(2100)
    t = page.evaluate("__ticks")
    assert 1 <= t["concert"] <= 3 and t["clock"] == 0  # once a second; the covered header clock rests
    assert page.text_content("#concertPos") in ("0:32", "0:33")
    page.keyboard.press("Escape")
    page.wait_for_selector("#concert", state="hidden")
    assert page.text_content("#elapsedL") in ("0:32", "0:33")  # brought up to date at once
    page.evaluate("setProgress(30, 120, false, true); __ticks = {concert: 0, clock: 0}")  # paused
    page.wait_for_timeout(1200)
    assert page.evaluate("__ticks") == {"concert": 0, "clock": 0}


def test_media_keys_are_off_by_default_and_cost_nothing_then(page, api):
    api.routes["media/settings"] = {"mpris": False, "active": False, "available": True, "error": ""}
    start_cached_with_player(page, api, [dict(track(i, album_artist="Band"), id=f"c{i}") for i in (1, 2)])
    page.dblclick("[data-item=c1]")
    page.wait_for_timeout(1500)
    assert not [r for r in api.requests if "media/state" in r or "media/command" in r]
    page.keyboard.press("F1")
    assert page.is_checked("#mprisToggle") is False


def test_media_keys_can_be_switched_on_and_off_in_the_shortcuts_dialog(page, api):
    settings = {"mpris": False, "active": False, "available": True, "error": ""}

    def answer(req):
        if req.method == "POST":
            on = __import__("json").loads(req.post_data)["mpris"]
            settings.update(mpris=on, active=on)
        return settings

    api.routes.update({"media/settings": answer, "media/command": {"command": None}})
    open_app(page)
    page.wait_for_timeout(300)
    page.keyboard.press("F1")
    page.check("#mprisToggle")
    page.wait_for_function("mediaOn")
    assert settings["mpris"] is True  # saved in the backend
    page.wait_for_timeout(400)
    assert any("media/command" in r for r in api.requests)  # asks for commands now
    page.uncheck("#mprisToggle")
    page.wait_for_function("!mediaOn")
    assert settings["mpris"] is False
    page.wait_for_timeout(700)
    api.requests.clear()
    page.wait_for_timeout(1500)
    assert not [r for r in api.requests if r.startswith("GET media/command")]  # and stops again


def test_the_media_key_setting_says_when_the_desktop_has_no_player_service(page, api):
    api.routes["media/settings"] = {"mpris": True, "active": False, "available": True, "error": "no session bus"}
    open_app(page)
    page.keyboard.press("F1")
    page.wait_for_function("document.querySelector('#mprisNote').textContent.includes('no session bus')")
    assert page.is_checked("#mprisToggle")


def test_a_cover_address_cannot_add_css_of_its_own(page, api):
    """Radio logos come from a public directory: quotes and brackets in the address must stay part of the address."""
    evil = "http://img/a.png');position:fixed;inset:0;z-index:9999;background:url('http://img/b"
    api.routes.update(
        {
            "radio/search": {"stations": [dict(radio_station(1), logo=evil)]},
            "radio/favourites": {"stations": []},
            "/queue": queue_api(),
        }
    )
    open_app(page)
    page.click("#radioBtn")
    page.fill("#radioSearch", "jazz")
    page.press("#radioSearch", "Enter")
    page.wait_for_selector("tr[data-rs='0']")
    position, z, image = (
        page.evaluate("""() => { const s = getComputedStyle(document.querySelector("tr[data-rs='0'] .rlogo div"));
                                                  return [s.position, s.zIndex, s.backgroundImage] }""")
    )
    assert position != "fixed" and z != "9999"
    assert image == 'url("http://img/a.png%27%29;position:fixed;inset:0;z-index:9999;background:url%28%27http://img/b")'
    assert page.evaluate("cssUrl(`a b'\"\\\\(c)\n`)") == "a%20b%27%22%5c%28c%29%0a"
    page.evaluate(f"setNowCover({evil!r})")
    assert page.evaluate("getComputedStyle(document.querySelector('#npCover')).position") != "fixed"
    assert "a.png%27%29" in page.evaluate("document.querySelector('#npCover').style.backgroundImage")


def test_the_queue_count_stands_beside_its_icon_apart_from_the_views(page, api):
    # The number of tracks is in the button, beside the icon, and never reaches into the view icons next to it.
    entries = [
        {"id": i, "uri": f"u{i}", "title": f"T{i}", "artist": "", "album": "", "album_art": "", "duration": "0:03:00"}
        for i in range(1, 1235)
    ]
    api.routes["/queue"] = {"active": True, "token": 1, "entries": entries, "current_id": 1, "state": "Playing"}
    start_cached_with_player(page, api, [dict(track(1, album_artist="Band"), id="c1")])
    page.wait_for_selector("#queueCount:not(.hidden)")
    box = page.evaluate("""() => { const r = (s) => document.querySelector(s).getBoundingClientRect().toJSON();
        return { q: r('#tabQueue'), n: r('#queueCount'), icon: r('#tabQueue svg'), sep: r('.modesep'), live: r('#tabLive') } }""")
    assert page.inner_text("#queueCount") == "1234"
    assert box["q"]["left"] <= box["icon"]["left"] < box["n"]["left"] and box["n"]["right"] <= box["q"]["right"]
    assert box["q"]["top"] <= box["n"]["top"] and box["n"]["bottom"] <= box["q"]["bottom"]  # inside the button
    assert box["q"]["right"] < box["sep"]["left"] < box["live"]["left"]  # then the hairline, then the views


def test_one_missed_queue_poll_does_not_switch_the_queue_off(page, api):
    """A device that doesn't answer once still has its queue; only several misses in a row, or its "no", end it."""
    answer = {"status": 200}
    entries = [
        {"id": 1, "uri": "u1", "title": "One", "artist": "", "album": "", "album_art": "", "duration": "0:03:00"}
    ]

    def queue_route(req):
        if answer["status"] != 200:
            return answer["status"], {"detail": "Could not read playlist"}
        return {"active": True, "token": 1, "entries": entries, "current_id": 1, "state": "Playing"}

    api.routes["/queue"] = queue_route
    start_cached_with_player(page, api, [dict(track(1, album_artist="Band"), id="c1")])
    page.wait_for_function("queue.supported")
    page.click("#tabQueue")
    page.wait_for_selector("#queueList tr")

    # Only the polls of this test may count: the background polls stop, and one still under way is waited for
    # (pollQueue does nothing while another poll runs).
    page.evaluate("pollers.forEach(p => p.stop())")

    def poll_now():
        page.evaluate("""async () => { while (queueBusy) await new Promise(r => setTimeout(r, 10));
                                       await pollQueue(true) }""")

    answer["status"] = 502
    poll_now()
    poll_now()
    assert page.evaluate("[queue.supported, queue.entries.length, currentTab()]") == [True, 1, "queue"]
    answer["status"] = 200
    poll_now()  # an answer in between: the count starts again
    answer["status"] = 502
    poll_now()
    poll_now()
    assert page.evaluate("queue.supported") is True
    poll_now()  # the third miss in a row
    assert page.evaluate("[queue.supported, queue.entries.length, currentTab()]") == [False, 0, "library"]

    answer["status"] = 200
    poll_now()
    assert page.evaluate("queue.supported") is True
    answer["status"] = 400  # "No OpenHome Playlist service on this device": no need to ask three times
    poll_now()
    assert page.evaluate("queue.supported") is False


def test_a_new_device_search_keeps_the_open_folder_and_the_chosen_devices(page, api):
    start_live(page, api, TREE)
    page.click("[data-cid=a]")
    page.wait_for_selector("[data-cid=alb1]")
    api.routes["discover"] = {"devices": [SERVER, SERVER2, PLAYER]}
    before = len([r for r in api.requests if "browse" in r])
    open_devices(page)
    page.click("#discover")
    page.wait_for_function("document.querySelector('#server').options.length === 3")
    page.wait_for_timeout(200)
    assert page.inner_text(".crumbs").replace("\n", "") == "Home›Albums"
    assert len([r for r in api.requests if "browse" in r]) == before  # nothing was loaded again
    assert page.evaluate("[document.querySelector('#server').value, document.querySelector('#renderer').value]") == [
        "srv1",
        "ren1",
    ]
    assert picker_labels(page) == ["Music Server · MinimServer", "Linn · Majik"]


def test_device_ids_are_encoded_in_the_api_addresses(page, api):
    api.routes["/queue"] = queue_api()
    open_app(page)
    page.evaluate("""() => { const s = document.querySelector('#renderer');
                             s.innerHTML += '<option value="uuid:a b/c?d">Odd</option>';
                             s.value = 'uuid:a b/c?d'; s.dispatchEvent(new Event('change')) }""")
    page.wait_for_function("queue.supported")
    page.evaluate("Promise.all([refreshVolume(), pollTransport(), tidalDeviceCheck(), queueApi({action: 'play'})])")
    odd = "devices/uuid%3Aa%20b%2Fc%3Fd/"
    for part in ("queue", "volume", "tidal"):
        assert any(r.endswith(odd + part) or (odd + part + "?") in r for r in api.requests), part
    assert f"POST {odd}queue" in api.requests
    assert not [r for r in api.requests if "devices/uuid:a" in r]


# ---------- themes ----------


def test_the_rams_theme_is_picked_and_remembered(page, api):
    open_app(page)
    default_font = page.evaluate("getComputedStyle(document.body).fontFamily")
    assert default_font.startswith('"Inter Variable"') and "mono" not in default_font  # Inter in every theme
    page.click("#themeToggle")
    page.click("#themeMenu li[data-t=rams]")
    assert not page.is_visible("#themeMenu")
    assert page.evaluate("[document.documentElement.dataset.theme, localStorage.getItem('theme')]") == ["rams", "rams"]
    look = "(() => { const s = getComputedStyle(document.body); return [s.fontFamily, s.backgroundColor] })()"
    font, background = page.evaluate(look)
    assert font.startswith('"Inter Variable"') and "mono" not in font
    assert background == "rgb(230, 228, 220)"

    page.reload()  # the choice is kept
    page.wait_for_load_state("domcontentloaded")
    assert page.evaluate(look) == [font, background]
    assert page.evaluate("document.querySelector('#themeMenu li.sel').dataset.t") == "rams"

    page.click("#themeToggle")  # the dark counterpart: same type, black case
    page.click("#themeMenu li[data-t=rams-dark]")
    assert page.evaluate(look) == [font, "rgb(27, 27, 25)"]
    assert page.evaluate("getComputedStyle(document.documentElement).colorScheme") == "dark"

    page.click("#themeToggle")  # Matrix keeps the monospace type of a terminal
    page.click("#themeMenu li[data-t=matrix]")
    assert "monospace" in page.evaluate("getComputedStyle(document.body).fontFamily")


# ---------- device events ----------


def test_the_page_listens_to_the_events_of_the_chosen_output_device(page, api):
    opened = []

    def events_route(route):
        opened.append(route.request.url.split("/api/", 1)[1])
        route.fulfill(
            status=200,
            headers={"Content-Type": "text/event-stream"},
            body='data: {"status": "live", "live": ["Playlist", "Volume"], "reason": "", "changed": []}\n\n',
        )

    open_app(page)
    page.route("**/api/devices/*/events", events_route)
    select_renderer(page)
    page.wait_for_function("devEventsStatus === 'live'")
    assert opened[0] == "devices/ren1/events"
    page.click("#diagBtn")  # the log names all services once their first events are in
    page.wait_for_function("$('#diagList').textContent.includes('Device events: on (Playlist, Volume)')")


def test_a_device_event_makes_the_page_read_what_changed_at_once(page, api):
    api.routes["/volume"] = {"kind": "openhome", "raw": 57, "max": 100, "db": -11.5, "unity": 80, "db_per_step": 0.5}
    api.routes["/queue"] = {"active": True, "token": 1, "entries": [], "current_id": 0, "state": "Stopped"}
    open_app(page)
    select_renderer(page)
    page.evaluate("pollers.forEach(p => p.stop())")
    page.wait_for_timeout(300)  # the reads the device change started
    api.requests.clear()

    page.evaluate("onDeviceEvent({status: 'live', live: ['Volume'], changed: []})")
    page.wait_for_timeout(200)
    assert api.requests == []  # nothing changed: nothing to read
    page.evaluate("onDeviceEvent({status: 'live', live: ['Volume'], changed: ['Volume']})")
    page.wait_for_function("document.querySelector('#volume').value === '57'")
    assert api.requests == ["GET devices/ren1/volume"]
    api.requests.clear()
    page.evaluate("onDeviceEvent({status: 'live', live: ['Playlist'], changed: ['Playlist']})")
    page.wait_for_timeout(300)
    assert [r for r in api.requests if "/queue" in r] == ["GET devices/ren1/queue?token=1"]  # the entries only if new


def test_a_queue_read_asked_for_while_one_runs_follows_it(page, api):
    """After a button press the page reads the queue again; a poll under way must not swallow that read."""
    api.routes["/queue"] = {"active": True, "token": 5, "entries": [], "current_id": 0, "state": "Stopped"}
    open_app(page)
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.evaluate("pollers.forEach(p => p.stop())")
    page.evaluate("async () => { while (queueBusy) await new Promise(r => setTimeout(r, 10)) }")
    api.requests.clear()
    page.evaluate(
        "async () => { pollQueue(); pollQueue(true); while (queueBusy) await new Promise(r => setTimeout(r, 10)) }"
    )
    page.wait_for_function("!queueBusy && !queueAgain")
    queue_reads = [r for r in api.requests if "/queue" in r]
    assert queue_reads == ["GET devices/ren1/queue?token=5", "GET devices/ren1/queue"]  # the second one in full


# ---------- the app window without a title bar ----------


def frameless_window(page, api, frameless=True):
    api.routes["app/window/"] = {"ok": True}  # actions and moves
    api.routes["app/window"] = {"available": True, "hide_title_bar": frameless, "frameless": frameless}
    open_app(page)
    page.wait_for_function("appWindow.available")


def test_without_a_title_bar_the_window_buttons_and_shortcuts_stand_in_for_it(page, api):
    frameless_window(page, api)
    page.click("[data-win=minimize]")
    page.click("[data-win=maximize]")
    page.click("[data-win=close]")
    page.keyboard.press("Control+w")
    page.keyboard.press("F11")
    page.dblclick("header", position={"x": 3, "y": 3})  # the empty edge of the top bar
    page.wait_for_timeout(200)
    assert api.actions() == ["minimize", "maximize", "close", "close", "fullscreen", "maximize"]


def test_the_window_is_dragged_by_the_top_bar_but_not_by_its_controls(page, api):
    frameless_window(page, api)

    def moves():
        return [(p["x"], p["y"]) for p in api.posts if "x" in p]

    wx, wy = page.evaluate("[window.screenX, window.screenY]")
    box = page.locator("header").bounding_box()
    page.mouse.move(box["x"] + 3, box["y"] + 3)
    page.mouse.down()
    page.mouse.move(box["x"] + 43, box["y"] + 23)
    page.mouse.up()
    page.wait_for_timeout(200)
    assert moves()[-1] == (wx + 40, wy + 20)  # the window follows the pointer

    api.posts.clear()
    vol = page.locator("#volume").bounding_box()
    page.mouse.move(vol["x"] + 5, vol["y"] + vol["height"] / 2)
    page.mouse.down()
    page.mouse.move(vol["x"] + 60, vol["y"] + vol["height"] / 2)
    page.mouse.up()
    page.wait_for_timeout(200)
    assert moves() == []  # the slider is a slider


def test_the_title_bar_setting_is_offered_only_in_the_app_window(page, api):
    frameless_window(page, api, frameless=False)
    assert page.is_hidden("#winCtl")
    page.keyboard.press("F1")
    assert page.is_visible("#windowOpts") and "Close the window" in page.inner_text("#keysBody")
    api.routes["app/window"] = {"available": True, "hide_title_bar": True, "frameless": False}
    page.check("#titleBarToggle")
    page.wait_for_function("$('#titleBarNote').textContent.includes('next time')")
    assert {"hide_title_bar": True} in api.posts


def test_the_start_maximized_setting_says_when_it_takes_effect(page, api):
    win = {"available": True, "hide_title_bar": False, "frameless": False, "start_maximized": True}
    api.routes["app/window"] = lambda r: {**win, "opened_maximized": True}
    open_app(page)
    page.wait_for_function("appWindow.available")
    page.keyboard.press("F1")
    assert page.is_checked("#maximizedToggle")
    assert page.text_content("#maximizedNote") == ""  # this window opened maximized already
    win["start_maximized"] = False
    page.uncheck("#maximizedToggle")
    page.wait_for_function("$('#maximizedNote').textContent.includes('next time')")
    assert {"start_maximized": False} in api.posts


def test_the_graphics_card_setting_says_when_it_takes_effect(page, api):
    gpu = {"use_gpu": False, "gpu": False, "gpu_fell_back": True, "gpu_forced": False}
    api.routes["app/window"] = lambda r: {"available": True, "hide_title_bar": False, "frameless": False, **gpu}
    open_app(page)
    page.wait_for_function("appWindow.available")
    page.keyboard.press("F1")
    assert "ended unexpectedly" in page.text_content("#gpuNote")  # switched off again after a crash
    assert not page.is_checked("#gpuToggle")
    gpu.update(use_gpu=True, gpu_fell_back=False)
    page.check("#gpuToggle")
    page.wait_for_function("$('#gpuNote').textContent.includes('next time')")
    assert {"use_gpu": True} in api.posts


def test_the_graphics_card_setting_gives_way_to_flou_gpu(page, api):
    api.routes["app/window"] = {
        "available": True,
        "hide_title_bar": False,
        "frameless": False,
        "use_gpu": False,
        "gpu": True,
        "gpu_fell_back": False,
        "gpu_forced": True,
    }
    open_app(page)
    page.wait_for_function("appWindow.available")
    page.keyboard.press("F1")
    assert page.is_disabled("#gpuToggle") and "FLOU_GPU" in page.text_content("#gpuNote")


def test_in_a_normal_browser_tab_the_window_controls_stay_away(page, api):
    api.routes["control"] = {"ok": True}
    open_app(page)  # /api/app/window is not mocked: 404, like the browser fallback without the app window
    page.wait_for_timeout(300)
    page.keyboard.press("Control+w")
    page.keyboard.press("F1")
    assert page.is_hidden("#windowOpts") and page.is_hidden("#winCtl")
    assert "Close the window" not in page.inner_text("#keysBody")
    assert api.actions() == []


def test_concert_mode_blurs_the_cover_once_instead_of_on_every_frame(page, api):
    """A CSS blur over the whole window is computed again for every frame without a GPU (#105): the backdrop is
    a canvas painted once per cover, with no filter left on the page."""
    art = "data:image/svg+xml," + quote(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="#c03"/></svg>'
    )
    open_app(page)
    page.evaluate(f"""() => {{ const t = {{id: 'c1', title: 'Song', artist: 'A', album: 'B', album_art: '{art}', resources: []}};
                              state.tracks.push(t); state.nowPlayingId = 'c1'; setProgress(30, 120, true, true) }}""")
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.wait_for_function("ambientImg !== null")
    assert page.evaluate("getComputedStyle($('#concertAmbient')).filter") == "none"
    red = page.evaluate("""() => { const c = $('#concertAmbient');
                                   return [...c.getContext('2d').getImageData(c.width >> 1, c.height >> 1, 1, 1).data] }""")
    assert red[0] > 150 and red[1] < 60 and 80 <= red[3] <= 100  # the cover's colour, painted faintly (35 %)
    painted = page.evaluate(
        "(() => { let n = 0; const p = paintAmbient; paintAmbient = () => { n++; p() }; window.__n = () => n })()"
    )
    assert painted is None
    page.wait_for_timeout(2300)  # two concert ticks, same track
    assert page.evaluate("__n()") == 0
    moved = page.evaluate("$('#concertBar').style.transform")  # about 33 of 120 s: moved, not resized
    assert moved.startswith("translateX(-7") and not page.evaluate("$('#concertBar').style.width")
    # Nothing that would be put together again for every frame without a GPU: no transition, no blended layer.
    assert page.evaluate("getComputedStyle($('#concertBar')).transitionDuration") == "0s"
    ambient = page.evaluate("""(() => { const c = getComputedStyle($('#concertAmbient'));
                                        return [c.opacity, c.transform, c.willChange] })()""")
    assert ambient == ["1", "none", "auto"]


def test_concert_mode_writes_only_what_changed(page, api):
    open_app(page)
    page.evaluate("setProgress(30, 120, false, true)")  # paused: nothing changes from one tick to the next
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.evaluate("""() => { window.__writes = 0;
                            new MutationObserver(ms => { __writes += ms.length })
                              .observe($('#concert'), {subtree: true, childList: true, characterData: true, attributes: true,
                                                       attributeFilter: ['style'] }) }""")
    page.wait_for_timeout(2300)  # two ticks
    assert page.evaluate("__writes") == 0


def test_low_power_concert_mode_moves_the_time_in_10_second_steps(page, api):
    art = "data:image/svg+xml," + quote(
        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="#c03"/></svg>'
    )
    open_app(page)
    page.evaluate(f"""() => {{ const t = {{id: 'c1', title: 'Song', artist: 'A', album: 'B', album_art: '{art}', resources: []}};
                              state.tracks.push(t); state.nowPlayingId = 'c1'; setProgress(37, 120, true, true) }}""")
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    page.wait_for_function("ambientImg !== null")
    assert page.text_content("#concertPos") == "0:37"
    page.click("#concertLowPower")
    assert page.get_attribute("#concertLowPower", "aria-pressed") == "true"
    assert page.is_hidden("#concertAmbient")  # no blurred backdrop
    assert page.text_content("#concertPos") == "0:30" and page.text_content("#concertRem") == "-1:30"
    assert page.evaluate("$('#concertBar').style.transform") == "translateX(-75%)"
    assert page.evaluate("getComputedStyle($('.c-ctl')).transitionDuration") == "0s"  # no fading
    page.evaluate("setProgress(44, 120, false, true)")  # paused: where it stopped
    page.wait_for_function("$('#concertPos').textContent === '0:44'")
    page.evaluate("setProgress(44, 120, true, true)")  # playing again: the step
    page.wait_for_function("$('#concertPos').textContent === '0:40'")
    page.reload()  # remembered
    page.wait_for_load_state("domcontentloaded")
    page.keyboard.press("Control+k")
    page.wait_for_selector("#concert:not(.hidden)")
    assert page.get_attribute("#concertLowPower", "aria-pressed") == "true"
    page.click("#concertLowPower")
    assert page.is_visible("#concertAmbient")


def test_the_queue_table_is_built_again_only_when_it_changed(page, api):
    entries = [
        {"id": i, "uri": f"u{i}", "title": f"T{i}", "artist": "", "album": "", "album_art": "", "duration": "0:03:00"}
        for i in (1, 2)
    ]
    current = {"id": 1}
    api.routes["/queue"] = lambda r: {
        "active": True,
        "token": 1,
        "entries": entries,
        "current_id": current["id"],
        "state": "Playing",
    }
    open_app(page)
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.click("#tabQueue")
    page.wait_for_selector("#queueList tr.playing[data-id='1']")
    page.evaluate("pollers.forEach(p => p.stop())")
    page.evaluate("$('#queueList tr').dataset.mark = 'x'")  # a rebuilt table would lose this
    page.evaluate("async () => { while (queueBusy) await new Promise(r => setTimeout(r, 10)); await pollQueue(true) }")
    assert page.evaluate("$('#queueList tr').dataset.mark") == "x"
    current["id"] = 2
    page.evaluate("async () => { await pollQueue(true) }")
    page.wait_for_selector("#queueList tr.playing[data-id='2']")  # the next track: built again


def test_the_clock_ticks_evenly_although_the_device_reports_whole_seconds(page, api):
    """The device reports its position in whole seconds, rounded down, and the page asks every 2 seconds. Taking
    each reading as it is set the clock back by up to a second every time: some seconds stayed for 1.7 s, others
    for 0.3 s. Readings that close to the running clock only confirm it."""
    open_app(page)
    page.evaluate("pollers.forEach(p => p.stop())")
    shown = page.evaluate("""async () => {
        const t0 = performance.now(), truePos = () => 100.3 + (performance.now() - t0) / 1000;
        // like poll(): the next reading 2 s after the answer, which takes a varying while
        const lat = [130, 420, 60, 310, 250, 20, 380];
        let n = 0, timer = null, on = true;
        const poll = () => { if (!on) return; setProgress(Math.floor(truePos()), 240, true);
                             timer = setTimeout(poll, 2000 + lat[n++ % lat.length]) };
        poll();
        const seen = [];
        while (performance.now() - t0 < 11000) {
          seen.push([performance.now(), $('#elapsedL').textContent, $('#elapsedR').textContent]);
          await new Promise(r => setTimeout(r, 20));
        }
        on = false; clearTimeout(timer);
        return seen;
    }""")
    changes = [(t, left, right) for i, (t, left, right) in enumerate(shown) if i == 0 or left != shown[i - 1][1]]
    secs = [int(left.split(":")[1]) for _, left, _ in changes]
    assert secs == sorted(secs), f"the clock went back: {secs}"
    lasted = [b[0] - a[0] for a, b in zip(changes[1:], changes[2:])]  # the first one began before we looked
    assert lasted and all(800 < ms < 1200 for ms in lasted), [round(ms) for ms in lasted]
    assert all(int(left.split(":")[1]) + int(right.split(":")[1]) in (0, 60) for _, left, right in changes[1:])


def test_the_cover_and_the_title_reach_down_beside_the_time(page, api):
    # The header is a grid: the cover and the title take the middle over both rows, beside the transport keys and
    # beside the time under them. In a narrow window they get a row of their own, with a smaller cover.
    open_app(page)
    page.evaluate("pollers.forEach(p => p.stop()); setProgress(98, 400, false, true)")
    page.evaluate("setNowCover('data:image/gif;base64,R0lGODlhAQABAAAAACw=')")
    box = "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom, r.width] }"
    cover, transport, time = (page.evaluate(box, s) for s in ("#npCover", ".transport", ".progress .timepair"))
    assert cover[2] == 96
    assert cover[0] < transport[1] and cover[1] > time[0]  # beside the transport keys and beside the time
    page.set_viewport_size({"width": 1000, "height": 700})
    cover, transport, time = (page.evaluate(box, s) for s in ("#npCover", ".transport", ".progress .timepair"))
    assert cover[2] == 72 and transport[1] <= cover[0] and cover[1] <= time[0]  # a row of its own


def test_the_times_are_plain_figures_and_can_be_dot_matrix_digits(page, api):
    # By default: the elapsed time, the length beside it and the remaining time as text; the option draws them as
    # dot-matrix digits (no length then) and is remembered. The header keeps its height while nothing plays.
    open_app(page)
    page.evaluate("pollers.forEach(p => p.stop())")
    height = "() => document.querySelector('header').getBoundingClientRect().height"
    idle = page.evaluate(height)
    page.evaluate("setProgress(123, 330, false, true)")
    assert page.evaluate(height) == idle
    assert page.text_content("#elapsedL") == "2:03" and page.text_content("#durTotal") == "/ 5:30"
    assert page.text_content("#elapsedR") == "\u22123:27"
    assert page.locator(".progress .pix").count() == 0 and not page.is_checked("#pixelClockToggle")
    page.evaluate("setProgress(40, 0, false, false)")  # a radio stream: no length, nothing remaining
    assert page.text_content("#elapsedL") == "0:40" and page.text_content("#durTotal") == ""
    assert page.text_content("#elapsedR") == ""
    page.evaluate("setProgress(123, 330, false, true)")
    page.click("#keysBtn")
    page.check("#pixelClockToggle")
    assert page.locator("#elapsedL .pix").count() == 1 and page.text_content("#elapsedL .sr") == "2:03"
    assert page.text_content("#elapsedR .sr") == "-3:27" and page.is_hidden("#durTotal")
    assert page.evaluate("localStorage.getItem('flou_clock')") == "pixel"
    page.reload()
    page.evaluate("pollers.forEach(p => p.stop()); setProgress(123, 330, false, true)")
    assert page.locator("#elapsedL .pix").count() == 1 and page.is_checked("#pixelClockToggle")
    page.click("#keysBtn")
    page.uncheck("#pixelClockToggle")
    assert page.text_content("#elapsedL") == "2:03" and page.text_content("#durTotal") == "/ 5:30"
    assert page.evaluate("localStorage.getItem('flou_clock')") is None


# ---------- Queue: albums (#112) ----------


def queue_entry(i, title, album="", album_artist="", artist="", track_number="", art="", duration="0:03:00"):
    return {
        "id": i,
        "uri": f"u{i}",
        "title": title,
        "artist": artist or album_artist,
        "album_artist": album_artist,
        "album": album,
        "track_number": track_number,
        "album_art": art,
        "duration": duration,
    }


ALBUM_QUEUE = [
    queue_entry(1, "So What", "Kind of Blue", "Miles Davis", track_number="1", duration="0:09:22"),
    queue_entry(2, "Freddie Freeloader", "Kind of Blue", "Miles Davis", track_number="2", duration="0:09:46"),
    queue_entry(3, "Single", "Other Album", "Someone", track_number="5"),
    queue_entry(4, "One", "Jazz Hits", artist="A", art="http://x/hits.jpg"),
    queue_entry(5, "Two", "Jazz Hits", artist="B", art="http://x/hits.jpg"),
    queue_entry(6, "Intro", "Greatest Hits", "Band X"),
    queue_entry(7, "Intro", "Greatest Hits", "Band Y"),
]


def open_queue(page, api, entries, current=2):
    api.routes["/queue"] = lambda r: {
        "active": True,
        "token": 1,
        "entries": entries,
        "current_id": current,
        "state": "Playing",
    }
    open_app(page)
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.click("#tabQueue")
    page.wait_for_selector("#queueList tr")


def queue_rows(page):  # the remove button only shows on hover, so its cell reads empty
    return page.evaluate("""[...document.querySelectorAll('#queueList tr')].map(tr =>
        [tr.classList.contains('qgroup') ? 'album' : 'track', ...[...tr.cells].map(td => td.innerText.trim())])""")


def test_the_queue_shows_consecutive_tracks_of_an_album_under_one_album_row(page, api):
    open_queue(page, api, ALBUM_QUEUE)
    rows = queue_rows(page)
    assert rows[0][:2] == ["album", ""] and "Kind of Blue" in rows[0][3] and "Miles Davis · 2 tracks" in rows[0][3]
    assert rows[0][4] == "19:08"  # the album's length in the queue
    assert rows[1] == ["track", "1", "", "So What", "", "", "9:22", ""]  # track number, no cover, no repeated artist
    assert rows[2][1] == "▶" and rows[2][3] == "Freddie Freeloader"
    assert rows[3] == ["track", "3", "", "Single", "Someone", "Other Album", "3:00", ""]  # one track: a plain row
    assert page.evaluate("!!document.querySelectorAll('#queueList tr')[3].querySelector('.qcover div')")
    # a compilation: one cover, no album artist -- "Various Artists", and each track names its artist
    assert "Jazz Hits" in rows[4][3] and "Various Artists · 2 tracks" in rows[4][3]
    assert rows[5][3:5] == ["One", "A"] and rows[6][3:5] == ["Two", "B"]
    # the same name by two album artists: two albums, each a single track
    assert [r[0] for r in rows[7:]] == ["track", "track"]
    assert page.evaluate("$('#queueList tr.qgroup').classList.contains('current')")  # the album playing now


def test_the_albums_can_be_switched_off_and_that_is_remembered(page, api):
    open_queue(page, api, ALBUM_QUEUE)
    assert page.get_attribute("#qGroup", "aria-pressed") == "true"
    page.click("#qGroup")
    assert page.evaluate("document.querySelectorAll('#queueList tr.qgroup').length") == 0
    rows = queue_rows(page)
    assert len(rows) == 7 and rows[0] == ["track", "1", "", "So What", "Miles Davis", "Kind of Blue", "9:22", ""]
    page.reload()
    page.wait_for_load_state("domcontentloaded")
    select_renderer(page)
    page.wait_for_function("queue.supported")
    page.click("#tabQueue")
    page.wait_for_selector("#queueList tr")
    assert page.get_attribute("#qGroup", "aria-pressed") == "false"
    assert page.evaluate("document.querySelectorAll('#queueList tr.qgroup').length") == 0


def test_an_album_row_plays_and_removes_the_whole_album(page, api):
    open_queue(page, api, ALBUM_QUEUE)
    api.routes["/queue"] = {"ok": True}  # the actions; the poll answer doesn't matter any more
    page.dblclick("#queueList tr.qgroup >> nth=1", position={"x": 300, "y": 10})
    page.wait_for_timeout(200)
    assert {"action": "seek", "id": 4} in api.posts  # from the album's first track
    api.posts.clear()
    page.hover("#queueList tr.qgroup >> nth=0")
    page.click("#queueList tr.qgroup >> nth=0 >> [data-qdel-group]")
    page.wait_for_timeout(300)
    assert [p for p in api.posts if p.get("action") == "delete"] == [
        {"action": "delete", "id": 1},
        {"action": "delete", "id": 2},
    ]


def disc_tracks():
    def t(disc, n):
        x = track(n, album="Two discs", album_artist="A")
        return dict(x, id=f"d{disc}-{n}", title=f"T{disc}-{n}", disc_number=str(disc))

    return [t(d, n) for n in (1, 2, 3) for d in (2, 1)] + [dict(track(9, album="Plain", album_artist="A"), id="p9")]


def album_rows(page, nth=0):
    return page.evaluate(
        "n => [...document.querySelectorAll('.album')[n].querySelectorAll('.tracks tr')]"
        ".map(r => r.className.includes('disc') ? r.textContent : r.querySelector('.title').textContent)",
        nth,
    )


def test_an_album_of_two_discs_is_listed_disc_by_disc(page, api):
    tracks = disc_tracks()
    api.routes["library/cached"] = {"tracks": tracks, "count": len(tracks), "scan_root": "root", "scanned_at": 1}
    page.add_init_script("localStorage.setItem('flou_libmode','cached')")
    open_app(page)
    page.wait_for_selector(".album")
    assert album_rows(page, 0) == ["Track 9"]  # one disc: no heading
    in_order = ["T1-1", "T1-2", "T1-3", "T2-1", "T2-2", "T2-3"]
    assert album_rows(page, 1) == ["CD 1", *in_order[:3], "CD 2", *in_order[3:]]
    # Next, Previous and "Play album" follow the same order
    assert page.evaluate("state.currentPlaylist.map(t => t.title)") == ["Track 9", *in_order]
    assert page.evaluate("Object.values(state.view.groups).find(g => g.length > 1).map(t => t.title)") == in_order


def test_live_browsing_keeps_the_discs_of_a_folder_together(page, api):
    open_app(page)
    page.evaluate(
        "ts => { live.stack = [{id: '1', title: 'x'}]; live.containers = []; live.tracks = ts;"
        " live.loaded = live.total = ts.length; renderLive() }",
        disc_tracks()[:6],
    )
    assert album_rows(page) == ["CD 1", "T1-1", "T1-2", "T1-3", "CD 2", "T2-1", "T2-2", "T2-3"]


def test_health_checks_the_track_numbers_of_each_disc(page, api):
    open_app(page)

    def t(i, album, disc, number):
        return dict(htrack(i, album=album, album_artist="C", artist="C", number=number), disc_number=str(disc))

    r = analyze(
        page,
        [t(1, "Good", 1, 1), t(2, "Good", 1, 2), t(3, "Good", 2, 1), t(4, "Good", 2, 2)]
        + [t(5, "Through", 1, 1), t(6, "Through", 1, 2), t(7, "Through", 2, 3)]
        + [t(8, "Gap", 1, 1), t(9, "Gap", 2, 1), t(10, "Gap", 2, 3)],
    )
    assert {x[2]: x[3] for x in r["track_numbers"]} == {"Gap": "CD 2: missing: 2"}


# ---------- Vim keys (an option) ----------


def vim_on(page):
    page.add_init_script("localStorage.setItem('flou_vim','1')")


def cursor(page):
    return page.evaluate("""(() => { const all = document.querySelectorAll('.vimcursor'), el = all[0];
                              return all.length === 1 ? Object.values(el.dataset)[0] : all.length })()""")


def press(page, keys):
    for k in keys.split():
        page.keyboard.press(k)


def vim_library(page, api, albums=3):
    vim_on(page)
    api.routes["/queue"] = queue_api()
    tracks = [
        dict(track(i, album=f"Album {a:03}", album_artist=f"{'ABC'[a % 3]} Band"), id=f"c{a}-{i}")
        for a in range(albums)
        for i in (1, 2, 3)
    ]
    start_cached_with_player(page, api, tracks)
    page.wait_for_function("queue.supported")


def test_vim_keys_are_off_until_switched_on_in_the_shortcuts_dialog(page, api):
    start_cached_with_player(page, api, [dict(track(i), id=f"c{i}") for i in (1, 2)])
    press(page, "j")
    assert cursor(page) == 0
    page.keyboard.press("F1")
    assert "Half a page" not in page.inner_text("#keysBody")
    page.check("#vimToggle")
    assert "Half a page" in page.inner_text("#keysBody")
    press(page, "j")  # nothing moves behind the dialog
    page.keyboard.press("?")
    assert not page.is_visible("#keysModal") and cursor(page) == "c1"
    press(page, "j")
    assert cursor(page) == "c2"
    page.reload()  # remembered
    page.wait_for_selector(".vimcursor")
    page.keyboard.press("?")
    page.uncheck("#vimToggle")
    page.keyboard.press("Escape")
    assert cursor(page) == 0


def test_the_vim_keys_are_all_in_the_user_guide(page, api):
    import pathlib

    open_app(page)
    guide = (pathlib.Path(__file__).resolve().parent.parent / "docs" / "user-guide.md").read_text(encoding="utf-8")
    for keys, what in page.evaluate("VIM_SHORTCUTS"):
        assert f"| {keys} | {what} |" in guide


def test_vim_keys_move_through_the_album_list_and_play(page, api):
    vim_library(page, api)
    assert cursor(page) == "c0-1"
    press(page, "3 j")
    assert cursor(page) == "c1-1"
    press(page, "k")
    assert cursor(page) == "c0-3"
    press(page, "G")
    assert cursor(page) == "c2-3"
    press(page, "g g")
    assert cursor(page) == "c0-1"
    press(page, "5 G")
    assert cursor(page) == "c1-2"
    press(page, "Enter")
    page.wait_for_timeout(200)
    replace = [p for p in api.posts if p.get("action") == "replace"]
    assert len(replace) == 1 and replace[0]["start"] == 1 and len(replace[0]["items"]) == 3
    press(page, "a")
    press(page, "A")
    page.wait_for_timeout(200)
    assert [len(p["items"]) for p in api.posts if p.get("action") == "insert"] == [1, 3]


def test_vim_keys_reach_albums_that_are_not_drawn_yet(page, api):
    vim_library(page, api, albums=200)
    assert page.evaluate("state.view.rendered < 200")
    press(page, "4 5 0 G")
    assert (
        page.evaluate(
            "[...document.querySelectorAll('#content tr[data-item]')].findIndex(e => e.matches('.vimcursor'))"
        )
        == 449
    )
    press(page, "g g Control+d")
    moved = page.evaluate(
        "[...document.querySelectorAll('#content tr[data-item]')].findIndex(e => e.matches('.vimcursor'))"
    )
    assert moved > 2
    press(page, "Control+u")
    first = page.evaluate("state.currentPlaylist[0].id")
    assert cursor(page) == first
    press(page, "G")
    assert cursor(page) == page.evaluate("state.currentPlaylist[599].id")
    box = page.evaluate("""(() => { const r = document.querySelector('.vimcursor').getBoundingClientRect(),
        c = document.querySelector('#content').getBoundingClientRect(); return r.top >= c.top && r.bottom <= c.bottom + 1 })()""")
    assert box


def test_vim_keys_in_the_column_browser(page, api):
    vim_library(page, api)
    press(page, "4 h")  # from the list to the first column
    assert page.evaluate("document.querySelector('.vimcursor').closest('ul').id") == "albumArtists"
    press(page, "f b")
    assert cursor(page) == "B Band"
    assert page.query_selector(".typehit") is None  # not the type-ahead
    press(page, "Enter")
    assert page.evaluate("state.filters.album_artist") == "B Band" and cursor(page) == "B Band"
    press(page, "l l l l")
    assert cursor(page) == "c1-1"


def test_vim_keys_in_live_browsing(page, api):
    start = {
        **TREE,
        "0": [{"type": "container", "id": f"f{i}", "title": f"Folder {i}"} for i in range(30)],
        "f8": TREE["alb1"],
    }
    vim_on(page)
    start_live(page, api, start)
    per_line = page.evaluate("""(() => { const c = [...document.querySelectorAll('.livecard')];
        return c.filter(e => e.offsetTop === c[0].offsetTop).length })()""")
    assert cursor(page) == "f0"
    press(page, "l j")
    assert cursor(page) == f"f{per_line + 1}"
    press(page, "k h")
    assert cursor(page) == "f0"
    press(page, "8 l Enter")
    page.wait_for_selector("[data-item=t1]")
    assert cursor(page) == "t1"
    press(page, "j -")
    page.wait_for_selector("[data-cid=f8]")
    assert cursor(page) == "f8"  # up: on the folder it came from


def test_vim_search_and_back_to_the_list(page, api):
    vim_library(page, api)
    press(page, "/")
    page.keyboard.type("Album 001 j")
    assert page.input_value("#search") == "Album 001 j"
    page.keyboard.press("Backspace")
    page.keyboard.press("Backspace")
    page.keyboard.press("Enter")
    press(page, "j")
    assert page.input_value("#search") == "Album 001" and cursor(page) == "c1-2"
    press(page, "/ Escape j")
    assert page.input_value("#search") == ""


def test_vim_keys_in_the_queue_and_between_the_views(page, api):
    entries = [
        {"id": i, "title": f"T{i}", "artist": "X", "album": "", "album_artist": "", "duration": "0:03:00"}
        for i in range(1, 7)
    ]

    def queue_route(req):
        import json

        if req.method == "POST":
            body = json.loads(req.post_data)
            if body["action"] == "delete":
                entries[:] = [e for e in entries if e["id"] != body["id"]]
            return {"ok": True}
        return {"active": True, "token": len(entries), "entries": entries, "current_id": 6, "state": "Playing"}

    vim_library(page, api)
    api.routes["/queue"] = queue_route
    page.wait_for_function("queue.entries.length === 6")
    press(page, "g T g T")
    assert page.evaluate("currentTab()") == "queue"
    press(page, "j d")
    page.wait_for_timeout(200)
    assert len(entries) == 6  # one d does nothing yet
    press(page, "d d d")
    page.wait_for_function("queue.entries.length === 4")
    assert [e["id"] for e in entries] == [1, 4, 5, 6] and cursor(page) == "4"
    press(page, "2 d d")
    page.wait_for_function("queue.entries.length === 2")
    assert [e["id"] for e in entries] == [1, 6] and cursor(page) == "6"
    press(page, "g g g p")
    assert cursor(page) == "6"
    press(page, "g t")
    assert page.evaluate("currentTab()") == "library" and page.evaluate("isLive()")


def test_vim_keys_control_playback(page, api):
    vim_on(page)
    api.routes["control"] = {"ok": True}
    api.routes["/volume"] = {"raw": 40, "max": 100, "percent": 40, "db": None, "muted": False}
    open_app(page)
    select_renderer(page)
    page.wait_for_function("volCur === 40")
    api.actions()
    press(page, "3 K")
    page.wait_for_timeout(400)
    assert 43 in [p.get("value") for p in api.posts if p.get("action") == "volume"]
    api.actions()
    press(page, "p")
    page.wait_for_timeout(200)
    assert api.actions() == ["play"]
    page.keyboard.press("Control+k")  # Concert mode: playback only
    press(page, "/ p")
    page.wait_for_timeout(200)
    assert api.actions() == ["play"] and page.evaluate("document.activeElement.id") != "search"

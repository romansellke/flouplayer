"""Backend tests: the FastAPI endpoints against fake UPnP devices (no network, no hardware)."""

import json

import pytest
import upnpclient
from fastapi.testclient import TestClient

import app as app_pkg
import app.main as m
from app import devices as devices_api
from app import state as app_state
from tests.fakes import linn_player, media_server

client = TestClient(m.app, base_url="http://127.0.0.1:8765")  # the backend only answers local requests

TRACK = (
    '<item id="t1" parentID="a1"><dc:title>Song</dc:title><upnp:artist>Artist</upnp:artist><upnp:album>Album</upnp:album>'
    "<upnp:class>object.item.audioItem.musicTrack</upnp:class>"
    '<res protocolInfo="http-get:*:audio/flac:*" duration="0:03:00">http://x/t1.flac</res></item>'
)
FOLDER = '<container id="a1" parentID="0" childCount="1"><dc:title>Albums</dc:title><upnp:class>object.container</upnp:class></container>'


@pytest.fixture
def player():
    oh, av, state = linn_player()
    devices_api._publish_devices({oh.udn: oh, av.udn: av})
    yield oh, state
    app_state.devices.clear()


def get(path):
    return client.get(path)


def control(device, action, value=None):
    return client.post("/api/control", json={"device_id": device.udn, "action": action, "value": value})


# ---------- discovery ----------


def test_discover_presents_a_linn_player_once_and_remembers_it(monkeypatch):
    oh, av, _ = linn_player()
    srv = media_server()
    monkeypatch.setattr(devices_api, "_find", lambda timeout: [oh, av, srv])
    r = client.get("/api/discover").json()["devices"]
    names = sorted(d["name"] for d in r)
    assert names == ["Linn Majik DSM", "Music Server"]  # the sibling "UPnP AV" device is hidden
    by_name = {d["name"]: d for d in r}
    assert by_name["Music Server"]["server"] and not by_name["Music Server"]["renderer"]
    assert by_name["Linn Majik DSM"]["renderer"]
    known = json.loads(app_state.KNOWN_DEVICES_FILE.read_text())
    assert set(known) == {oh.udn, av.udn, srv.udn}  # incl. the sibling, needed later for the OpenHome services


def test_a_player_is_named_by_its_room_as_in_the_linn_app(monkeypatch):
    # A Linn player's UPnP name is "Linn <room>"; the Linn app shows the room the user gave it.
    oh, av, state = linn_player(room="Living room")
    srv = media_server()
    monkeypatch.setattr(devices_api, "_find", lambda timeout: [oh, av, srv])
    r = {d["name"]: d for d in client.get("/api/discover").json()["devices"]}
    assert set(r) == {"Living room", "Music Server"}  # the media server keeps its UPnP name
    assert r["Living room"]["friendly_name"] == "Linn Majik DSM"
    assert get(f"/api/devices/{oh.udn}/services").json()["name"] == "Living room"
    state["room"] = "Kitchen"  # renamed in the Linn app: a new search picks it up
    assert "Kitchen" in [d["name"] for d in client.get("/api/discover").json()["devices"]]
    oh.service("Product").actions["Product"] = lambda: (_ for _ in ()).throw(RuntimeError("no answer"))
    assert "Linn Majik DSM" in [d["name"] for d in client.get("/api/discover").json()["devices"]]
    app_state.devices.clear()


def test_restore_reconnects_by_url_and_skips_dead_devices(monkeypatch):
    oh, av, _ = linn_player()
    srv = media_server()
    gone = "http://192.168.1.99:1/gone.xml"
    app_state.KNOWN_DEVICES_FILE.write_text(
        json.dumps({oh.udn: oh.location, av.udn: av.location, srv.udn: srv.location, "uuid:gone": gone})
    )
    by_url = {d.location: d for d in (oh, av, srv)}

    def fake_device(location):
        if location not in by_url:
            raise OSError("unreachable")
        return by_url[location]

    monkeypatch.setattr(upnpclient, "Device", fake_device)
    r = client.post("/api/devices/restore").json()["devices"]
    assert sorted(d["name"] for d in r) == ["Linn Majik DSM", "Music Server"]
    assert set(app_state.devices) == {oh.udn, av.udn, srv.udn}


def test_discover_does_not_wait_for_a_device_that_answers_ssdp_but_not_http(monkeypatch):
    """After a network outage a device can still answer the SSDP search while its description never
    arrives; the search must return the others in time instead of hanging for minutes."""
    import threading
    import time
    from types import SimpleNamespace

    oh, av, _ = linn_player()
    release = threading.Event()
    by_url = {oh.location: oh, av.location: av}

    def fake_device(location):
        if location == "http://192.168.1.77/stuck.xml":
            release.wait(30)
        return by_url[location]

    monkeypatch.setattr(
        upnpclient.ssdp,
        "scan",
        lambda timeout=5: [
            SimpleNamespace(location=loc) for loc in (oh.location, "http://192.168.1.77/stuck.xml", av.location)
        ],
    )
    monkeypatch.setattr(upnpclient, "Device", fake_device)
    monkeypatch.setattr(devices_api, "DISCOVER_LOAD_SECONDS", 0.5)
    t0 = time.time()
    try:
        r = client.get("/api/discover").json()["devices"]
    finally:
        release.set()
        app_state.devices.clear()
    assert time.time() - t0 < 5 and [d["name"] for d in r] == ["Linn Majik DSM"]


def test_a_device_without_a_udn_gets_an_id_that_fits_into_the_api_addresses(monkeypatch):
    srv = media_server()
    srv.udn = None
    monkeypatch.setattr(devices_api, "_find", lambda timeout: [srv])
    (found,) = client.get("/api/discover").json()["devices"]
    assert found["id"].startswith("location-") and "/" not in found["id"]
    assert client.get(f"/api/devices/{found['id']}/services").json()["name"] == srv.friendly_name
    assert client.get("/api/discover").json()["devices"][0]["id"] == found["id"]  # the same id on every search


def test_restore_without_saved_devices_is_empty():
    app_state.KNOWN_DEVICES_FILE.unlink(missing_ok=True)
    assert client.post("/api/devices/restore").json() == {"devices": []}


def test_unknown_device_is_404():
    assert get("/api/devices/nope/sources").status_code == 404
    assert client.post("/api/control", json={"device_id": "nope", "action": "play"}).status_code == 404


# ---------- OpenHome extras ----------


def test_sources_lists_visible_sources_and_the_current_one(player):
    oh, state = player
    r = get(f"/api/devices/{oh.udn}/sources").json()
    assert [s["name"] for s in r["sources"]] == ["Playlist", "Radio"]  # the hidden one is left out
    assert r["current"] == 0
    state["source"] = 1
    assert get(f"/api/devices/{oh.udn}/sources?light=true").json() == {"current": 1}


def test_pins_skip_empty_slots_and_keep_the_slot_number(player):
    oh, _ = player
    r = get(f"/api/devices/{oh.udn}/pins").json()
    assert r["supported"] is True
    assert [(p["slot"], p["title"]) for p in r["pins"]] == [(0, "Classic FM"), (2, "Playlist 1")]


def test_stream_details_from_the_info_service(player):
    oh, _ = player
    r = get(f"/api/devices/{oh.udn}/stream").json()
    assert (r["codec"], r["sample_rate"], r["bit_depth"], r["bit_rate"]) == ("FLAC", 44100, 16, 1011000)


def test_capabilities_unknown_stays_none_and_false_is_reported(player):
    oh, _ = player
    r = get(f"/api/devices/{oh.udn}/capabilities").json()
    assert (r["can_pause"], r["can_skip_next"], r["can_skip_previous"]) == (False, False, True)


def test_firmware_reports_an_available_update(player):
    oh, _ = player
    r = get(f"/api/devices/{oh.udn}/firmware").json()
    assert r["version"] == "4.99.491" and r["update"]["version"] == "4.100.502"


class _LogoAnswer:
    """What requests.get answers for the maker's logo (used as a context manager, read from .raw)."""

    def __init__(self, body, kind, status=200):
        self.body, self.headers, self.status_code = body, {"Content-Type": kind}, status
        self.raw = self

    def read(self, n, decode_content=False):
        return self.body[:n]

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def logo_fetch(monkeypatch):
    """Fresh maker caches, and the logo's address answered without a network: {url: (body, kind)}."""
    from app import openhome

    monkeypatch.setattr(openhome, "_makers", {})
    monkeypatch.setattr(openhome, "_logos", {})
    answers, fetched = {}, []

    def fake_get(url, **kw):
        fetched.append(url)
        if url not in answers:
            return _LogoAnswer(b"", "text/html", 404)
        return _LogoAnswer(*answers[url])

    monkeypatch.setattr(openhome.requests, "get", fake_get)
    return answers, fetched


def test_the_maker_and_its_logo_come_from_the_device(player, logo_fetch):
    oh, _ = player
    answers, fetched = logo_fetch
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 10"><rect width="40" height="10"/></svg>'
    answers["http://192.168.1.21:55178/images/linn.png"] = (svg, "image/svg+xml")  # relative to the device
    r = get(f"/api/devices/{oh.udn}/maker").json()
    assert r == {
        "supported": True,
        "name": "Linn Products Ltd",
        "url": "http://www.linn.co.uk",
        "image": "http://192.168.1.21:55178/images/linn.png",
        "logo": True,
    }
    logo = get(f"/api/devices/{oh.udn}/maker/logo")
    assert logo.status_code == 200 and logo.content == svg
    assert logo.headers["content-type"].startswith("image/svg+xml")
    assert "sandbox" in logo.headers["content-security-policy"]  # an SVG's scripts never run
    get(f"/api/devices/{oh.udn}/maker/logo")
    assert fetched == ["http://192.168.1.21:55178/images/linn.png"]  # fetched once, then kept
    assert oh.service("Product").calls.count(("Manufacturer", {})) == 1


def test_no_logo_when_the_device_names_none_or_it_is_no_image(logo_fetch):
    answers, _ = logo_fetch
    oh, av, _ = linn_player(maker_image="")
    devices_api._publish_devices({oh.udn: oh, av.udn: av})
    try:
        assert get(f"/api/devices/{oh.udn}/maker").json()["logo"] is False
        assert get(f"/api/devices/{oh.udn}/maker/logo").status_code == 404
        oh2, av2, _ = linn_player(host="192.168.1.22", maker_image="http://maker.example/logo")
        devices_api._publish_devices({oh2.udn: oh2, av2.udn: av2})
        answers["http://maker.example/logo"] = (b"<html>moved</html>", "text/html")
        assert get(f"/api/devices/{oh2.udn}/maker/logo").status_code == 502
    finally:
        app_state.devices.clear()


def test_an_old_http_logo_address_is_tried_over_https(logo_fetch):
    # Linn devices name http://small.linncdn.com/...; where http no longer answers, https may.
    answers, fetched = logo_fetch
    oh, av, _ = linn_player(maker_image="http://cdn.example/logo.png")
    devices_api._publish_devices({oh.udn: oh, av.udn: av})
    try:
        answers["https://cdn.example/logo.png"] = (b"\x89PNG", "image/png")
        r = get(f"/api/devices/{oh.udn}/maker/logo")
        assert r.status_code == 200 and r.content == b"\x89PNG"
        assert fetched == ["http://cdn.example/logo.png", "https://cdn.example/logo.png"]
        del answers["https://cdn.example/logo.png"]
        from app import openhome

        openhome._logos.clear()
        r = get(f"/api/devices/{oh.udn}/maker/logo")  # neither answers: the reason for the address the device names
        assert r.status_code == 502 and "HTTP 404 (http://cdn.example/logo.png)" in r.json()["detail"]
    finally:
        app_state.devices.clear()


def test_a_device_without_openhome_has_no_maker(logo_fetch):
    srv = media_server()
    devices_api._publish_devices({srv.udn: srv})
    try:
        assert get(f"/api/devices/{srv.udn}/maker").json() == {"supported": False}
    finally:
        app_state.devices.clear()


def test_standby_state_and_toggle(player):
    oh, state = player
    assert get(f"/api/devices/{oh.udn}/standby").json() == {"supported": True, "standby": False}
    assert control(oh, "standby", 1).status_code == 200
    assert state["standby"] is True
    assert get(f"/api/devices/{oh.udn}/standby").json()["standby"] is True
    control(oh, "standby", 0)
    assert state["standby"] is False


def test_mute_sends_a_string_not_a_bool(player):
    """upnpclient validates boolean arguments as strings: a real bool fails with
    "'bool' object has no attribute 'lower'" (this was a real bug)."""
    oh, state = player
    assert control(oh, "mute", 1).status_code == 200
    assert state["muted"] is True
    sent = oh.service("Volume").calls[-1][1]["Value"]
    assert isinstance(sent, str)
    assert get(f"/api/devices/{oh.udn}/volume").json()["muted"] is True


def test_source_and_pin_wake_a_sleeping_device(player):
    oh, state = player
    state["standby"] = True
    assert control(oh, "set_source", 1).status_code == 200
    assert state["standby"] is False and state["source"] == 1
    state["standby"] = True
    assert control(oh, "invoke_pin", 2).status_code == 200
    assert state["standby"] is False and state["pin_calls"] == [2]


# ---------- transport ----------


def test_transport_buttons_use_the_openhome_transport_service(player):
    oh, _ = player
    for action, expected in (
        ("play", "Play"),
        ("pause", "Pause"),
        ("stop", "Stop"),
        ("next", "SkipNext"),
        ("previous", "SkipPrevious"),
    ):
        assert control(oh, action).status_code == 200
        assert oh.service("Transport").calls[-1][0] == expected


def test_transport_falls_back_to_avtransport(player, monkeypatch):
    oh, _ = player
    monkeypatch.setitem(oh.service("Transport").actions, "Play", lambda: (_ for _ in ()).throw(OSError("701")))
    assert control(oh, "play").status_code == 200
    av = app_state.devices[oh.udn.replace("-oh", "-av")].services[0]
    assert av.calls[-1][0] == "Play"


# ---------- plain UPnP AV renderers (Marantz/HEOS, Sonos) ----------


def av_only_renderer(actions):
    from tests.fakes import FakeDevice, FakeService

    av = FakeService("urn:upnp-org:serviceId:AVTransport", "urn:schemas-upnp-org:service:AVTransport:1", actions)
    dev = FakeDevice("uuid:sonos", "http://192.168.1.60:1400/xml/device_description.xml", "Sonos Arc", [av])
    devices_api._publish_devices({dev.udn: dev})
    return dev, av


def play(dev, uri="http://x/t.flac", metadata="<DIDL-Lite/>"):
    return client.post(
        "/api/control", json={"device_id": dev.udn, "action": "set_uri", "uri": uri, "metadata": metadata}
    )


def test_set_uri_retries_without_metadata_when_the_renderer_refuses_it():
    def set_uri(InstanceID, CurrentURI, CurrentURIMetaData):
        if CurrentURIMetaData:
            raise upnpclient.UPNPError(712, "Format of metadata invalid", None)
        return {}

    dev, av = av_only_renderer({"Stop": {}, "SetAVTransportURI": set_uri, "Play": {}})
    assert play(dev).status_code == 200
    assert [c[0] for c in av.calls] == ["Stop", "SetAVTransportURI", "SetAVTransportURI", "Play"]
    assert av.calls[2][1]["CurrentURIMetaData"] == ""


def test_av_calls_send_a_utf8_charset_content_type():
    """HEOS/Sonos answer upnpclient's bare text/xml with 400 Bad Request."""
    dev, av = av_only_renderer({"Stop": {}, "SetAVTransportURI": {}, "Play": {}})
    assert play(dev).status_code == 200
    assert av.headers == {"Content-Type": 'text/xml; charset="utf-8"'}


def test_rendering_control_volume_sends_a_utf8_charset_content_type():
    """The volume of a HEOS/Sonos player goes through RenderingControl, which needs the same header."""
    from tests.fakes import FakeService

    level = {"v": 20}
    rc = FakeService(
        "urn:upnp-org:serviceId:RenderingControl",
        "urn:schemas-upnp-org:service:RenderingControl:1",
        {
            "GetVolume": lambda InstanceID, Channel: {"CurrentVolume": level["v"]},
            "SetVolume": lambda InstanceID, Channel, DesiredVolume: level.update(v=DesiredVolume) or {},
        },
    )
    dev, _ = av_only_renderer({})
    dev.services.append(rc)
    assert client.get(f"/api/devices/{dev.udn}/volume").json()["percent"] == 20
    assert rc.headers == {"Content-Type": 'text/xml; charset="utf-8"'}
    rc.headers = None
    assert control(dev, "volume", 35).status_code == 200
    assert level["v"] == 35 and rc.headers == {"Content-Type": 'text/xml; charset="utf-8"'}


def test_set_uri_falls_back_to_a_minimal_didl_before_no_metadata():
    seen = []

    def set_uri(InstanceID, CurrentURI, CurrentURIMetaData):
        seen.append(CurrentURIMetaData)
        if len(seen) < 2:
            raise upnpclient.UPNPError(712, "Format of metadata invalid", None)
        return {}

    dev, av = av_only_renderer({"SetAVTransportURI": set_uri, "Play": {}})
    full = (
        '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="9" parentID="3"><dc:title>A &amp; B</dc:title>'
        '<upnp:class>object.item.audioItem.musicTrack</upnp:class><res protocolInfo="http-get:*:audio/flac:*">http://x/t.flac</res></item></DIDL-Lite>'
    )
    assert play(dev, metadata=full).status_code == 200
    assert len(seen) == 2 and seen[0] == full
    assert 'parentID="-1"' in seen[1] and "A &amp; B" in seen[1] and "http-get:*:audio/flac:*" in seen[1]


def test_set_uri_names_the_http_refusal(monkeypatch):
    import requests

    monkeypatch.setattr("app.control.time.sleep", lambda s: None)
    resp = requests.Response()
    resp.status_code = 400
    resp.reason = "Bad Request"
    resp.url = "http://192.168.2.111:8080/AVTransport/ctrl"
    resp._content = b"<html>bad</html>"

    def bad(**kw):
        raise requests.exceptions.HTTPError("400 Client Error", response=resp)

    dev, av = av_only_renderer({"SetAVTransportURI": bad, "Play": {}})
    detail = play(dev).json()["detail"]
    assert "HTTP 400 Bad Request from http://192.168.2.111:8080/AVTransport/ctrl" in detail and "bad" in detail


def test_set_uri_retries_play_while_the_renderer_loads(monkeypatch):
    monkeypatch.setattr("app.control.time.sleep", lambda s: None)
    tries = []

    def pl(InstanceID, Speed):
        tries.append(1)
        if len(tries) < 3:
            raise upnpclient.UPNPError(701, "Transition not available", None)
        return {}

    dev, av = av_only_renderer({"SetAVTransportURI": {}, "Play": pl})  # no Stop action: ignored
    assert play(dev).status_code == 200 and len(tries) == 3


def test_set_uri_reports_the_upnp_error_code(monkeypatch):
    monkeypatch.setattr("app.control.time.sleep", lambda s: None)

    def bad(**kw):
        raise upnpclient.UPNPError(714, "Illegal MIME-type", None)

    dev, av = av_only_renderer({"SetAVTransportURI": bad, "Play": {}})
    r = play(dev)
    assert r.status_code == 502 and "SetAVTransportURI failed" in r.json()["detail"] and "714" in r.json()["detail"]


# ---------- library ----------


def test_browse_pages_through_a_folder():
    srv = media_server(tree={"0": [FOLDER], "a1": [TRACK]})
    devices_api._publish_devices({srv.udn: srv})
    root = client.post("/api/browse", json={"device_id": srv.udn, "object_id": "0"}).json()
    assert [(i["type"], i["title"]) for i in root["items"]] == [("container", "Albums")]
    tracks = client.post("/api/browse", json={"device_id": srv.udn, "object_id": "a1"}).json()
    t = tracks["items"][0]
    assert (t["title"], t["artist"], t["album"]) == ("Song", "Artist", "Album")
    assert t["resources"][0]["uri"] == "http://x/t1.flac"


def test_every_artist_of_a_track_is_kept():
    # a file tagged with ARTIST five times (#127): one upnp:artist per name, next to the album artist
    from app.didl import parse_didl

    names = ["al.so", "Moses Yoofee", "Robi", "MARIUS MAX", "Miriam Adefris"]
    xml = (
        '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/"'
        ' xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="t1" parentID="a"><dc:title>radial</dc:title>'
        + "".join(f"<upnp:artist>{n}</upnp:artist>" for n in names)
        + '<upnp:artist role="AlbumArtist">al.so</upnp:artist><upnp:artist> Robi </upnp:artist><upnp:artist/>'
        "<upnp:album>portunes</upnp:album></item></DIDL-Lite>"
    )
    t = parse_didl(xml)[0]
    assert t["artists"] == names  # in tag order, the repeated "Robi" and the empty one left out
    assert t["artist"] == "al.so, Moses Yoofee, Robi, MARIUS MAX, Miriam Adefris"
    assert t["album_artist"] == "al.so"


def test_every_album_artist_and_genre_of_a_track_is_kept():
    # ALBUMARTIST and GENRE tagged twice (#127), as kantele sends them: one element per value. A composer is no
    # album artist. Servers with upnp:albumArtist elements are read the same way.
    from app.didl import parse_didl

    ns = (
        '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/"'
        ' xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
    )
    xml = (
        ns + '<item id="t1" parentID="a"><dc:title>Op. 3: No. 9</dc:title>'
        "<upnp:genre>Classics</upnp:genre><upnp:genre>genre_test</upnp:genre><upnp:genre> Classics </upnp:genre>"
        "<upnp:artist>Vladimir Feltsman</upnp:artist>"
        '<upnp:artist role="AlbumArtist">Vladimir Feltsman</upnp:artist>'
        '<upnp:artist role="AlbumArtist">album_artist_test</upnp:artist>'
        '<upnp:artist role="AlbumArtist"/></item>'
        '<item id="t2" parentID="a"><dc:title>Other</dc:title><upnp:albumArtist>A</upnp:albumArtist>'
        "<upnp:albumArtist>B</upnp:albumArtist></item></DIDL-Lite>"
    )
    t, u = parse_didl(xml)
    assert t["album_artists"] == ["Vladimir Feltsman", "album_artist_test"]  # in tag order, the empty one left out
    assert t["album_artist"] == "Vladimir Feltsman, album_artist_test"
    assert t["genres"] == ["Classics", "genre_test"]  # the repeated "Classics" only once
    assert t["genre"] == "Classics, genre_test"
    assert t["artists"] == ["Vladimir Feltsman"]
    assert u["album_artists"] == ["A", "B"] and u["genre"] == "" and u["genres"] == []


def test_browsing_a_folder_ends_when_the_server_ignores_the_starting_index():
    """No TotalMatches and the same page whatever the start: without a guard the scan would page for ever."""
    from types import SimpleNamespace

    from app.didl import browse_all

    xml = (
        '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
        + audio("t1")
        + audio("t2", title="Other")
        + "</DIDL-Lite>"
    )
    calls = []

    def browse(**kw):
        calls.append(kw["StartingIndex"])
        assert len(calls) < 10, "browse_all keeps asking"
        return {"Result": xml, "NumberReturned": 2, "TotalMatches": 0}

    assert [i["id"] for i in browse_all(SimpleNamespace(Browse=browse), "0")] == ["t1", "t2"]
    assert calls == [0, 2]


def test_browse_accepts_a_server_that_leaves_the_counts_empty():
    srv = media_server(tree={"0": [audio("t1")]})
    cd = srv.services[0]
    full = cd.actions["Browse"]
    cd.actions["Browse"] = lambda **kw: dict(full(**kw), NumberReturned=None, TotalMatches=None)
    devices_api._publish_devices({srv.udn: srv})
    r = client.post("/api/browse", json={"device_id": srv.udn, "object_id": "0"})
    assert r.status_code == 200 and (r.json()["number_returned"], r.json()["total_matches"]) == (0, 0)
    assert [i["id"] for i in r.json()["items"]] == ["t1"]


def test_scan_collects_all_tracks_and_caches_them():
    srv = media_server(tree={"0": [FOLDER], "a1": [TRACK]})
    devices_api._publish_devices({srv.udn: srv})
    r = client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"}).json()
    assert r["count"] == 1 and r["tracks"][0]["title"] == "Song"
    assert client.get("/api/library/cached").json()["count"] == 1
    assert client.delete("/api/library/cached").status_code == 200
    assert client.get("/api/library/cached").status_code == 404


def audio(i, title="Song", album="Album", uri=None, cls="object.item.audioItem.musicTrack", duration="0:03:00"):
    return (
        f'<item id="{i}" parentID="x"><dc:title>{title}</dc:title><upnp:artist>Artist</upnp:artist><upnp:album>{album}</upnp:album>'
        f'<upnp:class>{cls}</upnp:class><res protocolInfo="http-get:*:audio/flac:*" duration="{duration}">{uri or "http://x/" + i}</res></item>'
    )


def folder(i, title):
    return f'<container id="{i}" parentID="0"><dc:title>{title}</dc:title><upnp:class>object.container</upnp:class></container>'


def scan(srv):
    devices_api._publish_devices({srv.udn: srv})
    return client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"})


def test_scan_merges_the_same_track_listed_under_different_ids_and_urls():
    """Jellyfin-style: every view lists the track again with its own object id and stream URL."""
    srv = media_server(
        tree={
            "0": [folder("a", "Genres"), folder("b", "Artists")],
            "a": [audio("t1", uri="http://x/a/1"), audio("t2", title="Other", uri="http://x/a/2")],
            "b": [audio("t1b", uri="http://x/b/1"), audio("t2b", title="Other", uri="http://x/b/2")],
        }
    )
    r = scan(srv).json()
    assert r["count"] == 2 and r["stats"]["merged_by_tags"] == 2 and r["stats"]["folders"] == 3


def test_scan_merges_a_track_whose_views_differ_in_artist_number_and_duration_format():
    def t(i, artist, number, duration):
        return (
            f'<item id="{i}" parentID="x"><dc:title>Song</dc:title><upnp:artist>{artist}</upnp:artist><upnp:album>Album</upnp:album>'
            f"<upnp:originalTrackNumber>{number}</upnp:originalTrackNumber><upnp:class>object.item.audioItem.musicTrack</upnp:class>"
            f'<res protocolInfo="http-get:*:audio/flac:*" duration="{duration}">http://x/{i}</res></item>'
        )

    srv = media_server(
        tree={
            "0": [folder("a", "Genres"), folder("b", "Composers")],
            "a": [t("1", "Band", "1", "0:03:00")],
            "b": [t("2", "Band feat. X", "", "0:03:00.000")],
        }
    )
    assert scan(srv).json()["count"] == 1


def test_scan_keeps_same_named_tracks_when_the_server_gives_no_length():
    """Title and album alone don't make two tracks the same one: without a length nothing is merged by tags."""
    srv = media_server(
        tree={
            "0": [folder("a", "Folders")],
            "a": [
                audio("t1", title="Intro", album="Greatest Hits", duration="", uri="u1"),
                audio("t2", title="Intro", album="Greatest Hits", duration="", uri="u2"),
                audio("t3", title="Intro", album="Greatest Hits", duration="", uri="u1"),
            ],
        }
    )  # the same file again
    r = scan(srv).json()
    assert r["count"] == 2 and r["stats"]["merged_by_tags"] == 0 and r["stats"]["duplicates"] == 1


def test_scan_prefers_a_flat_songs_view_or_the_album_view_over_walking_every_view():
    srv = media_server(
        tree={
            "0": [folder("g", "Genres"), folder("s", "Songs"), folder("r", "Artists")],
            "g": [audio("g1", title="Only in genre", uri="g")],
            "r": [audio("r1", title="Only in artist", uri="r")],
            "s": [audio("t1", uri="u1")],
        }
    )
    r = scan(srv).json()
    assert r["count"] == 1 and r["scan_root"] == "Songs" and "Genres" in r["stats"]["root_folders"]
    srv = media_server(
        tree={
            "0": [folder("g", "Genres"), folder("al", "Albums")],
            "g": [audio("g1", title="Genre only", uri="g")],
            "al": [audio("t1", uri="u1")],
        }
    )
    assert scan(srv).json()["scan_root"] == "Albums"


def test_scan_keeps_tracks_that_only_differ_in_number_or_album():
    srv = media_server(
        tree={
            "0": [folder("a", "Albums")],
            "a": [
                audio("t1", uri="u1"),
                audio("t2", album="Other", uri="u2"),
                audio("t3", duration="0:04:00", uri="u3"),
            ],
        }
    )
    assert scan(srv).json()["count"] == 3


def test_scan_recognises_a_bracketed_folder_view_name():
    srv = media_server(
        tree={
            "0": [folder("a", "[Folders]"), folder("g", "Genres")],
            "a": [audio("t1")],
            "g": [audio("g1", title="Genre only", uri="g")],
        }
    )
    r = scan(srv).json()
    assert r["count"] == 1 and r["scan_root"] == "[Folders]"


def test_scan_skips_videos():
    srv = media_server(
        tree={"0": [folder("a", "Folders")], "a": [audio("v", cls="object.item.videoItem.movie"), audio("t1")]}
    )
    assert scan(srv).json()["count"] == 1


def test_scan_finds_a_folder_view_one_level_down():
    srv = media_server(
        tree={
            "0": [folder("m", "Music"), folder("v", "Movies")],
            "m": [folder("ma", "Albums"), folder("mf", "Folders")],
            "mf": [audio("t1")],
            "ma": [audio("t1x", uri="other"), audio("t9", title="Never")],
        }
    )
    r = scan(srv).json()
    assert r["count"] == 1 and r["scan_root"] == "Music / Folders"


def test_scan_stops_in_a_tree_that_loops_with_new_ids():
    """A container that lists itself again under a fresh object id must not run away."""
    tree = {"0": [folder("n0", "Loop")], "n0": [audio("t1")]}
    for n in range(60):
        tree[f"n{n}"] = tree.get(f"n{n}", []) + [folder(f"n{n + 1}", "Loop")]
    r = scan(media_server(tree=tree)).json()
    assert r["count"] == 1 and r["stats"]["loops_skipped"] >= 1


def test_a_running_scan_can_be_cancelled(monkeypatch):
    import threading

    srv = media_server(tree={"0": [folder("a", "Albums")], "a": [audio("t1")]})
    devices_api._publish_devices({srv.udn: srv})
    gate = threading.Event()
    client.delete("/api/library/cached")
    from app import library

    orig = library.browse_all

    def slow(s, oid):
        if oid == "a":
            gate.wait(5)
        return orig(s, oid)

    monkeypatch.setattr(library, "browse_all", slow)
    result = {}
    th = threading.Thread(
        target=lambda: result.update(r=client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"}))
    )
    th.start()
    for _ in range(100):
        if app_state.scan_state["running"]:
            break
        threading.Event().wait(0.02)
    assert client.post("/api/scan/cancel").json()["was_running"] is True
    gate.set()
    th.join(10)
    assert result["r"].status_code == 409 and not app_state.scan_state["running"]
    assert client.get("/api/library/cached").status_code == 404


# ---------- misc ----------


def test_about_reports_the_package_version():
    r = client.get("/api/app/about").json()
    assert r["version"] == app_pkg.__version__
    assert r["name"] == "Flou Player"
    assert "changelog" in r and "source" in r


# ---------- the device queue (OpenHome Playlist) ----------


def queue(device, **kw):
    return client.post(f"/api/devices/{device.udn}/queue", json=kw)


def test_queue_lists_the_entries_and_the_state(player):
    oh, _ = player
    r = get(f"/api/devices/{oh.udn}/queue").json()
    assert [e["id"] for e in r["entries"]] == [5, 6]
    assert r["state"] == "Playing" and r["current_id"] == 5 and r["active"] is True
    assert (r["seconds"], r["duration"]) == (42, 180)
    six = r["entries"][1]  # what the Queue view groups by album
    assert (six["title"], six["album"], six["album_artist"], six["track_number"]) == (
        "So What",
        "Kind of Blue",
        "Miles Davis",
        "1",
    )
    # with the current token the slow entry list is left out
    assert "entries" not in get(f"/api/devices/{oh.udn}/queue?token={r['token']}").json()


def test_queue_shuffle_and_repeat_send_strings_not_bools(player):
    """Same upnpclient quirk as mute: booleans must go out as strings."""
    oh, state = player
    assert queue(oh, action="shuffle", value=True).status_code == 200
    assert queue(oh, action="repeat", value=True).status_code == 200
    assert state["shuffle"] is True and state["repeat"] is True
    pl = oh.service("Playlist")
    assert all(isinstance(kw["Value"], str) for name, kw in pl.calls if name in ("SetShuffle", "SetRepeat"))


def test_queue_replace_clears_inserts_in_order_and_plays_the_first(player):
    oh, state = player
    items = [{"uri": "http://x/a.flac", "metadata": ""}, {"uri": "http://x/b.flac", "metadata": ""}]
    assert queue(oh, action="replace", items=items, play=True).status_code == 200
    assert [uri for _, uri in state["inserted"]] == ["http://x/a.flac", "http://x/b.flac"]
    assert len(state["queue"]) == 2 and state["seeked"] == [state["queue"][0]]


def test_queue_replace_can_start_at_a_later_track(player):
    oh, state = player
    items = [{"uri": f"http://x/{n}.flac", "metadata": ""} for n in "abc"]
    assert queue(oh, action="replace", items=items, start=1).status_code == 200
    assert len(state["queue"]) == 3 and state["seeked"] == [state["queue"][1]]  # all three in, plays the second


def test_queue_switches_the_device_to_its_playlist_source_first(player):
    oh, state = player
    state["source"] = 1  # Radio is active
    assert queue(oh, action="insert", items=[{"uri": "http://x/a.flac", "metadata": ""}]).status_code == 200
    assert state["source"] == 0


def test_the_queue_poll_remembers_which_source_is_the_playlist_but_changes_read_it_afresh(player):
    """The 2 s poll only needs "is the Playlist active?"; reading the source list each time cost a call per source."""
    oh, state = player
    prod = oh.service("Product")
    for _ in range(3):
        assert get(f"/api/devices/{oh.udn}/queue").json()["active"] is True
    assert sum(name == "SourceCount" for name, _ in prod.calls) == 1
    state["source"] = 1  # another controller switched to Radio
    assert get(f"/api/devices/{oh.udn}/queue").json()["active"] is False
    prod.calls.clear()
    assert queue(oh, action="insert", items=[{"uri": "http://x/a.flac", "metadata": ""}]).status_code == 200
    assert any(name == "SourceCount" for name, _ in prod.calls) and state["source"] == 0


def test_the_queue_poll_reads_repeat_and_shuffle_only_now_and_then(player):
    oh, state = player
    pl = oh.service("Playlist")

    def reads():
        return sum(name == "Repeat" for name, _ in pl.calls)

    first = get(f"/api/devices/{oh.udn}/queue").json()  # no token: asks the device
    assert (first["repeat"], first["shuffle"], reads()) == (False, False, 1)
    state["repeat"] = True  # somebody pressed Repeat elsewhere
    assert get(f"/api/devices/{oh.udn}/queue?token={first['token']}").json()["repeat"] is False and reads() == 1
    assert (
        get(f"/api/devices/{oh.udn}/queue").json()["repeat"] is True and reads() == 2
    )  # the app's own reads are fresh


def test_the_queue_answer_carries_the_current_source(player):
    oh, state = player
    assert get(f"/api/devices/{oh.udn}/queue").json()["source"] == 0
    state["source"] = 1
    r = get(f"/api/devices/{oh.udn}/queue").json()
    assert (r["source"], r["active"]) == (1, False)


def test_the_volume_poll_reads_the_fixed_characteristics_only_once(player):
    oh, state = player
    vol = oh.service("Volume")
    state["volume"] = 70
    assert [get(f"/api/devices/{oh.udn}/volume").json()["db"] for _ in range(3)] == [-5.0] * 3
    assert sum(name == "Characteristics" for name, _ in vol.calls) == 1
    assert sum(name == "Volume" for name, _ in vol.calls) == 3  # the volume itself is read every time


def test_a_switched_off_volume_control_is_reported_as_fixed_and_not_changed(player):
    """Linn "Internal volume control" off (issue #118): the device leaves "Volume" out of its Product
    Attributes and still reports a level that does nothing. That level isn't shown, and volume and mute
    commands are refused instead of sent."""
    oh, state = player
    state["attributes"] = "Info Time Sender"
    v = get(f"/api/devices/{oh.udn}/volume").json()
    assert v["kind"] == "fixed" and v["fixed"] is True and v["raw"] is None and v["muted"] is None
    r = control(oh, "volume", 50)
    assert r.status_code == 400 and "fixed" in r.json()["detail"]
    assert control(oh, "mute", 1).status_code == 400
    assert state["volume"] == 40 and state["muted"] is False
    assert not any(name in ("SetVolume", "SetMute") for name, _ in oh.service("Volume").calls)


def test_the_volume_poll_reads_the_attributes_only_once_in_a_while(player):
    oh, _ = player
    for _ in range(3):
        assert get(f"/api/devices/{oh.udn}/volume").json()["kind"] == "openhome"
    assert sum(name == "Attributes" for name, _ in oh.service("Product").calls) == 1


def test_a_device_without_the_attributes_action_keeps_its_volume_control(player):
    oh, _ = player
    del oh.service("Product").actions["Attributes"]
    assert get(f"/api/devices/{oh.udn}/volume").json()["raw"] == 40
    assert control(oh, "volume", 45).status_code == 200


def test_setting_the_volume_reads_the_fixed_characteristics_only_once(player):
    """The slider sends a step every 80 ms while it moves: the device's maximum is not asked for each time."""
    oh, state = player
    vol = oh.service("Volume")
    for value in (40, 42, 44):
        assert control(oh, "volume", value).status_code == 200
    assert state["volume"] == 44
    assert sum(name == "Characteristics" for name, _ in vol.calls) == 1
    assert sum(name == "SetVolume" for name, _ in vol.calls) == 3


def test_queue_unknown_action_and_missing_service(player):
    oh, _ = player
    assert queue(oh, action="nope").status_code == 400
    srv = media_server()
    devices_api._publish_devices({srv.udn: srv})
    assert client.get(f"/api/devices/{srv.udn}/queue").status_code == 400


# ---------- the app itself ----------


def test_ping_identifies_the_app_and_the_page_is_not_cached():
    r = client.get("/api/app/ping").json()
    assert r["app"] == m.APP_ID and r["build"] == m.BUILD_ID
    page = client.get("/")
    assert page.status_code == 200 and "Flou Player" in page.text
    assert page.headers["cache-control"] == "no-cache"
    assert client.get("/static/core.js").headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(
    "headers",
    [
        {"Host": "attacker.example:8765"},  # DNS rebinding: a foreign name on 127.0.0.1
        {"Origin": "https://evil.example"},  # a form post / fetch from another site
        {"Origin": "null"},  # sandboxed frame, file:// page
        {"Origin": "http://127.0.0.1:3000"},  # another local web app
        {"Sec-Fetch-Site": "cross-site"},  # <img>/<audio> from another site (no Origin)
        {"Sec-Fetch-Site": "same-site"},
    ],
)
def test_requests_from_other_sites_are_refused(headers):
    for r in (client.post("/api/media/command/next", headers=headers), client.get("/api/app/ping", headers=headers)):
        assert r.status_code == 403 and "detail" in r.json()


@pytest.mark.parametrize(
    "headers",
    [
        {},  # scripts, a second launch (desktop.py)
        {"Origin": "http://127.0.0.1:8765", "Sec-Fetch-Site": "same-origin"},  # the app's own page
        {"Sec-Fetch-Site": "none"},  # the address typed into a browser
        {"Host": "localhost:8765", "Origin": "http://localhost:8765"},
    ],
)
def test_the_apps_own_requests_are_answered(headers):
    assert client.post("/api/media/command/bogus", headers=headers).json() == {"ok": False}


def test_transcode_only_accepts_http_urls():
    assert client.get("/api/transcode", params={"url": "file:///etc/passwd"}).status_code == 400


# ---------- media keys (MPRIS) ----------

from app import media  # noqa: E402


def test_media_commands_wait_in_line_for_the_page():
    assert client.get("/api/media/command?wait=0").json() == {"command": None}
    assert client.post("/api/media/command/next").json() == {"ok": True}
    assert client.post("/api/media/command/rm -rf").json() == {"ok": False}  # unknown commands are dropped
    assert client.get("/api/media/command?wait=0").json() == {"command": "next"}
    assert client.get("/api/media/command?wait=0").json() == {"command": None}


def test_a_media_key_goes_to_the_page_that_asked_last():
    """After a reload the old page's long poll is still open for a while; the command must reach the new page."""
    import asyncio

    async def run():
        b = media.Bridge()
        old = asyncio.ensure_future(b.next_command(5))
        await asyncio.sleep(0)
        new = asyncio.ensure_future(b.next_command(5))
        await asyncio.sleep(0)
        b.send("next")
        assert await asyncio.wait_for(new, 1) == "next"
        assert not old.done()
        b.send("pause")  # with the new page busy, the next one still reaches a page that waits
        assert await asyncio.wait_for(old, 1) == "pause"

    asyncio.run(run())


def test_mpris_player_forwards_keys_and_shows_the_current_track():
    pytest.importorskip("dbus_fast")
    b = media.Bridge()
    _, player = media.build_interfaces(b)
    emitted = []
    player.emit_properties_changed = lambda props: emitted.append(props)
    player.PlayPause()
    player.Next()
    assert list(b.commands) == ["play_pause", "next"]

    b.update(
        media.MediaState(
            status="Playing", title="Song", artist="Artist", album="Album", length=180, track_id="t/1", can_next=False
        )
    )
    assert player.PlaybackStatus == "Playing" and player.CanGoNext is False
    meta = {k: v.value for k, v in player.Metadata.items()}
    assert meta == {
        "mpris:trackid": "/org/flouplayer/track/t_1",
        "xesam:title": "Song",
        "xesam:artist": ["Artist"],
        "xesam:album": "Album",
        "mpris:length": 180_000_000,
    }
    assert set(emitted[-1]) == {"PlaybackStatus", "Metadata", "CanGoNext"}  # the panel is told what changed

    emitted.clear()
    b.update(
        media.MediaState(
            status="Playing",
            title="Song",
            artist="Artist",
            album="Album",
            length=180,
            track_id="t/1",
            can_next=False,
            position=42,
        )
    )
    assert emitted == []  # the position alone is polled, not signalled


@pytest.fixture
def media_settings(monkeypatch, tmp_path):
    calls = []

    async def start():
        calls.append("start")

    async def stop():
        calls.append("stop")

    monkeypatch.setattr(media, "SETTINGS_FILE", tmp_path / "media.json")
    monkeypatch.setattr(media, "start_mpris", start)
    monkeypatch.setattr(media, "stop_mpris", stop)
    return calls


def test_mpris_is_off_by_default_and_not_started_with_the_app(media_settings):
    assert media.mpris_enabled() is False
    assert client.get("/api/media/settings").json()["mpris"] is False
    with TestClient(m.app, base_url="http://127.0.0.1:8765"):  # runs the app's startup and shutdown
        pass
    assert "start" not in media_settings  # (stopping at the end is a no-op)


def test_mpris_can_be_switched_on_and_off_and_the_choice_is_kept(media_settings, tmp_path):
    assert client.post("/api/media/settings", json={"mpris": True}).json()["mpris"] is True
    assert media_settings == ["start"] and media.mpris_enabled() is True
    media_settings.clear()
    with TestClient(m.app, base_url="http://127.0.0.1:8765"):  # next start: published right away
        assert media_settings == ["start"]
    assert client.post("/api/media/settings", json={"mpris": False}).json()["mpris"] is False
    assert media_settings[-1] == "stop" and media.mpris_enabled() is False
    (tmp_path / "media.json").write_text("{broken")
    assert media.mpris_enabled() is False  # a broken file means off


def test_the_mpris_position_runs_on_between_the_pages_reports(monkeypatch):
    """The page reports every few seconds; a panel asking in between gets the position as it is now."""
    now = [1000.0]
    monkeypatch.setattr(media.time, "monotonic", lambda: now[0])
    b = media.Bridge()
    b.update(media.MediaState(status="Playing", length=180, position=42))
    now[0] += 3.5
    assert b.position() == 45.5
    now[0] += 500
    assert b.position() == 180  # never past the end
    b.update(media.MediaState(status="Paused", length=180, position=60))
    now[0] += 10
    assert b.position() == 60  # paused: stands still


# ---------- server-wide search (Live mode) ----------

ALBUM = (
    '<container id="alb1" parentID="x" childCount="2"><dc:title>Blue Album</dc:title><upnp:artist>Artist</upnp:artist>'
    "<upnp:class>object.container.album.musicAlbum</upnp:class></container>"
)


def search_server(caps="dc:title,upnp:artist,upnp:album,upnp:class"):
    def answer(criteria):
        return [ALBUM] if "object.container.album" in criteria else [TRACK]

    srv = media_server(search=answer, search_caps=caps)
    devices_api._publish_devices({srv.udn: srv})
    return srv


def test_search_returns_matching_albums_then_tracks_and_escapes_the_query():
    srv = search_server()
    r = client.post("/api/search", json={"device_id": srv.udn, "query": 'Blue "Moon"'})
    assert r.status_code == 200
    body = r.json()
    assert [i["type"] for i in body["items"]] == ["container", "item"] and body["items"][0]["title"] == "Blue Album"
    assert body["number_returned"] == 1 and body["total_matches"] == 1  # the counts are the tracks'
    tracks_query = srv.searches[-1]
    assert 'upnp:class derivedfrom "object.item.audioItem"' in tracks_query
    assert (
        'dc:title contains "Blue \\"Moon\\""' in tracks_query and "dc:creator" not in tracks_query
    )  # only what the server can search
    app_state.devices.clear()


def test_search_pages_through_tracks_without_repeating_the_albums():
    srv = search_server()
    body = client.post("/api/search", json={"device_id": srv.udn, "query": "x", "start": 200}).json()
    assert all(i["type"] == "item" for i in body["items"])
    assert not any("object.container.album" in c for c in srv.searches)
    app_state.devices.clear()


def test_search_on_a_server_without_search_says_so():
    srv = search_server(caps="")
    r = client.post("/api/search", json={"device_id": srv.udn, "query": "x"})
    assert r.status_code == 400 and "doesn't support searching" in r.json()["detail"]
    app_state.devices.clear()


# ---------- has the library on the server changed since the scan? ----------


def test_the_app_notices_when_the_server_content_changed_since_the_scan():
    update_id = [7]
    srv = media_server(tree={"0": [TRACK]}, update_id=update_id)
    devices_api._publish_devices({srv.udn: srv})
    assert client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"}).json()["system_update_id"] == 7

    def changed():
        return client.get(f"/api/library/changed?device_id={srv.udn}").json()

    assert changed() == {"known": True, "changed": False, "update_id": 7}
    update_id[0] = 8  # e.g. MinimServer rescanned new music
    assert changed() == {"known": True, "changed": True, "update_id": 8}
    assert client.get("/api/library/changed?device_id=uuid:other").json() == {
        "known": False
    }  # another server: can't tell
    app_state.devices.clear()


def test_the_changed_check_reads_the_small_meta_file_not_the_whole_library(monkeypatch):
    from app import library

    srv = media_server(tree={"0": [TRACK]}, update_id=[7])
    devices_api._publish_devices({srv.udn: srv})
    client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"})
    assert json.loads(library._meta_file().read_text())["system_update_id"] == 7
    monkeypatch.setattr(library, "load_cached_library", lambda: pytest.fail("the whole library was parsed"))
    assert client.get(f"/api/library/changed?device_id={srv.udn}").json() == {
        "known": True,
        "changed": False,
        "update_id": 7,
    }
    client.delete("/api/library/cached")
    assert not library._meta_file().exists()
    app_state.devices.clear()


def test_a_missing_or_outdated_meta_file_is_rebuilt_from_the_library():
    from app import library

    srv = media_server(tree={"0": [TRACK]}, update_id=[7])
    devices_api._publish_devices({srv.udn: srv})
    client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"})
    url = f"/api/library/changed?device_id={srv.udn}"
    library._meta_file().unlink()  # a cache written before the meta file existed
    assert client.get(url).json()["known"] is True and library._meta_file().exists()
    library._meta_file().write_text(
        json.dumps({"device_id": srv.udn, "system_update_id": 1, "mtime_ns": 0})
    )  # doesn't match the library file
    assert client.get(url).json() == {"known": True, "changed": False, "update_id": 7}
    client.delete("/api/library/cached")
    app_state.devices.clear()


def test_without_an_update_id_nothing_is_claimed():
    srv = media_server(tree={"0": [TRACK]})  # server doesn't offer GetSystemUpdateID
    devices_api._publish_devices({srv.udn: srv})
    client.post("/api/scan", json={"device_id": srv.udn, "object_id": "0"})
    assert client.get(f"/api/library/changed?device_id={srv.udn}").json() == {"known": False}
    app_state.devices.clear()


@pytest.mark.parametrize(
    "tag, uri, disc",
    [
        ("", "http://h:9790/minimserver/*/music/David*20Sylvian/A*20Victim/2-01*20Jean*20the*20Birdman.mp3", "2"),
        ("", "http://h:9790/minimserver/*/music/A/B/2-01*20Jean.flac/$!transcode-24.wav", "2"),
        ("", "http://h/music/A%20Victim/1-16%20Heartbeat.mp3", "1"),
        ("", "http://h:9790/minimserver/*/music/A/CD02/01.01.flac", "2"),
        ("2/3", "http://h/1-01 x.mp3", "2"),  # the tag wins
        ("", "http://h:9790/minimserver/*/music/A/B/01*20Title.mp3", ""),
        ("", "http://h:9790/minimserver/*/music/A/2016-02-19*20Cologne/01*20Title.mp3", ""),
        ("", "http://h:9790/minimserver/*/music/A/CDs/2010-12*20Title.mp3", ""),
        ("", "http://h/stream/8231", ""),
    ],
)
def test_disc_number_from_the_tag_or_the_file_path(tag, uri, disc):
    from app.didl import parse_didl

    extra = f"<upnp:originalDiscNumber>{tag}</upnp:originalDiscNumber>" if tag else ""
    xml = (
        '<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/"'
        ' xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="1"><dc:title>T</dc:title>'
        f'{extra}<res protocolInfo="http-get:*:audio/mpeg:*">{uri}</res></item></DIDL-Lite>'
    )
    assert parse_didl(xml)[0]["disc_number"] == disc

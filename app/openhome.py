"""OpenHome device features: sources, pins, stream details, capabilities, standby and firmware."""

from __future__ import annotations

import json
from urllib.parse import urljoin, urlparse

import requests
from fastapi import APIRouter, HTTPException, Response

from app import events
from app.didl import parse_didl
from app.state import devices
from app.upnp import _openhome_service, peer_service

router = APIRouter()

# ---------- OpenHome extras: sources, pins, what the device is really playing ----------
# Written against the public OpenHome Product/Pins/Info service definitions
# (cross-checked with the openhomedevice library); not verified against
# real hardware.


@router.get("/api/devices/{device_id}/sources")
def list_sources(device_id: str, light: bool = False):
    """The device's selectable sources (Playlist, Radio, Analog, Songcast,
    HDMI ...) and the current one -- OpenHome Product service. With
    light=true only the current index is read (cheap enough to poll)."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    prod = _openhome_service(d, "Product")
    if not prod:
        raise HTTPException(400, "No OpenHome Product service on this device -- source switching not possible")
    try:
        live = events.live_values(device_id, "Product", "SourceIndex")  # the device's events, see app/events.py
        current = events.as_int(live["SourceIndex"], -1) if live else int(prod.SourceIndex().get("Value", -1))
        if light:
            return {"current": current}
        count = int(prod.SourceCount().get("Value", 0))
    except Exception as e:
        raise HTTPException(502, f"Could not read sources: {e}")
    out = []
    for i in range(count):
        try:
            r = prod.Source(Index=i)
            if r.get("Visible", True):
                out.append({"index": i, "type": r.get("Type", ""), "name": r.get("Name", "")})
        except Exception:
            continue
    return {"current": current, "sources": out}


@router.get("/api/devices/{device_id}/pins")
def list_pins(device_id: str):
    """The device's pins (favourites: radio stations, playlists, inputs)
    -- OpenHome Pins service. supported=false where there is none."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    pins = _openhome_service(d, "Pins")
    if not pins:
        return {"supported": False, "pins": []}
    try:
        slots = int(pins.GetDeviceMax().get("DeviceMax", 0))
        ids = json.loads(pins.GetIdArray().get("IdArray") or "[]")
        meta = json.loads(pins.ReadList(Ids=json.dumps(ids)).get("List") or "[]") if ids else []
    except Exception as e:
        raise HTTPException(502, f"Could not read pins: {e}")
    out = []
    for i, p in enumerate(meta[:slots] if slots else meta):
        if isinstance(p, dict) and (p.get("id") or 0) > 0:
            out.append({"slot": i, "title": p.get("title") or "", "artwork": p.get("artworkUri") or ""})
    return {"supported": True, "pins": out}


def _now_playing(info, live=None):
    """Title/artist/cover of what the device plays right now (Info.Track), e.g. a radio
    station started from a pin. Live radio's current song (Info.Metatext) wins when present.
    None when the device reports nothing. `live`: the Info service's evented values, if any."""
    try:
        metadata = live["Metadata"] if live and "Metadata" in live else info.Track().get("Metadata")
        item = (parse_didl(metadata) or [{}])[0]
    except Exception:
        return None
    title, artist = item.get("title") or "", item.get("artist") or ""
    try:
        metatext = live["Metatext"] if live and "Metatext" in live else info.Metatext().get("Value")
        meta = (parse_didl(metatext) or [{}])[0]
        if meta.get("title"):
            artist, title = (meta.get("artist") or item.get("title") or ""), meta["title"]
    except Exception:
        pass
    if not title:
        return None
    return {"title": title, "artist": artist, "album": item.get("album") or "", "art": item.get("album_art") or ""}


@router.get("/api/devices/{device_id}/stream")
def stream_details(device_id: str):
    """What the device itself reports about the stream it is playing
    (OpenHome Info service): codec, sample rate, bit depth, bit rate.
    All fields are empty/zero when nothing is playing."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    info = _openhome_service(d, "Info")
    if not info:
        return {"supported": False}
    live = events.live_values(device_id, "Info", "CodecName", "SampleRate", "BitDepth", "BitRate", "Lossless")
    try:
        r = live or info.Details()  # the device's events, see app/events.py
    except Exception as e:
        raise HTTPException(502, f"Could not read stream details: {e}")

    def num(k):
        return events.as_int(r.get(k) or 0)

    now = _now_playing(info, live)
    return {
        "supported": True,
        "now": now,
        "codec": (r.get("CodecName") or "").strip(),
        "sample_rate": num("SampleRate"),
        "bit_depth": num("BitDepth"),
        "bit_rate": num("BitRate"),
        "lossless": events.as_bool(r.get("Lossless")) if live else bool(r.get("Lossless")),
    }


@router.get("/api/devices/{device_id}/capabilities")
def capabilities(device_id: str):
    """What the active source allows (OpenHome Transport service): pause and
    skipping are unavailable on e.g. live radio. Each value is None when the
    device doesn't say."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    ts = _openhome_service(d, "Transport")
    if not ts:
        return {"supported": False}
    out = {"supported": True, "can_pause": None, "can_skip_next": None, "can_skip_previous": None}
    try:
        v = ts.StreamInfo().get("CanPause")
        if v is not None:
            out["can_pause"] = bool(v)
        m = ts.ModeInfo()
        for k, key in (("can_skip_next", "CanSkipNext"), ("can_skip_previous", "CanSkipPrevious")):
            if m.get(key) is not None:
                out[k] = bool(m.get(key))
    except Exception as e:
        raise HTTPException(502, f"Could not read capabilities: {e}")
    return out


@router.get("/api/devices/{device_id}/standby")
def get_standby(device_id: str):
    """Whether the device is in standby (OpenHome Product service)."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    prod = _openhome_service(d, "Product")
    if not prod:
        return {"supported": False}
    live = events.live_values(device_id, "Product", "Standby")  # the device's events, see app/events.py
    try:
        return {
            "supported": True,
            "standby": events.as_bool(live["Standby"]) if live else bool(prod.Standby().get("Value")),
        }
    except Exception as e:
        raise HTTPException(502, f"Could not read standby state: {e}")


@router.get("/api/devices/{device_id}/firmware")
def firmware(device_id: str):
    """Installed firmware and whether an update is available (Linn Update
    service). Read-only: updates are never started from here."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    up = peer_service(d, ["linn-co-uk:service:update"]) or peer_service(d, ["linn-co-uk:serviceId:update"])
    if not up:
        return {"supported": False}
    try:
        st = json.loads(up.GetSoftwareStatus().get("SoftwareStatus") or "{}")
    except Exception as e:
        raise HTTPException(502, f"Could not read firmware status: {e}")
    cur = st.get("current_software") or {}
    ups = (st.get("update_info") or {}).get("updates") or []
    new = ups[0] if ups and isinstance(ups[0], dict) else None
    return {
        "supported": True,
        "status": st.get("status") or "",
        "version": cur.get("version") or "",
        "channel": cur.get("channel") or "",
        "update": (
            {
                "version": new.get("version") or "",
                "date": new.get("date") or "",
                "description": new.get("description") or "",
            }
            if new
            else None
        ),
    }


# ---------- The maker's logo (OpenHome Product.Manufacturer) ----------
# A Linn device names its maker with an image (ImageUri), shown at the bottom of the window while it is the output
# device. The image is fetched here, not by the page: the page draws it as a mask in the theme's colour, and a mask
# from another origin needs CORS headers the maker's server doesn't send. Both are kept per device: they don't
# change while the app runs.
_makers: dict = {}
_logos: dict = {}
LOGO_MAX_BYTES = 512 * 1024


def _maker(device_id):
    if device_id in _makers:
        return _makers[device_id]
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    prod = _openhome_service(d, "Product")
    if not prod:
        out = {"supported": False}
    else:
        try:
            r = prod.Manufacturer()
        except Exception as e:
            raise HTTPException(502, f"Could not read the manufacturer: {e}")  # not kept: may work next time
        image = (r.get("ImageUri") or "").strip()
        base = getattr(d, "_url_base", "") or getattr(d, "location", "")  # for an address relative to the device
        image = urljoin(base, image) if image else ""
        out = {
            "supported": True,
            "name": (r.get("Name") or "").strip(),
            "url": (r.get("Url") or "").strip(),
            "image": image if urlparse(image).scheme in ("http", "https") else "",
        }
    _makers[device_id] = out
    return out


@router.get("/api/devices/{device_id}/maker")
def maker(device_id: str):
    """The device's maker: name, web address and whether there is a logo (/maker/logo)."""
    m = _maker(device_id)
    if not m["supported"]:
        return m
    return {"supported": True, "name": m["name"], "url": m["url"], "image": m["image"], "logo": bool(m["image"])}


def _fetch_logo(url):
    """(body, content type) of an image at url; HTTPException(502) with the reason when it is none."""
    try:
        with requests.get(url, timeout=8, stream=True) as r:
            if r.status_code >= 400:
                raise HTTPException(502, f"The logo's address answered HTTP {r.status_code} ({url})")
            kind = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            body = r.raw.read(LOGO_MAX_BYTES + 1, decode_content=True)
            final = getattr(r, "url", url) or url  # after redirects
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Could not fetch the logo: {e}")
    if not kind.startswith("image/"):
        raise HTTPException(502, f"The logo's address answered {kind or 'no type'}, not an image ({final})")
    if len(body) > LOGO_MAX_BYTES:
        raise HTTPException(502, f"The logo is larger than {LOGO_MAX_BYTES // 1024} KB ({final})")
    return body, kind


@router.get("/api/devices/{device_id}/maker/logo")
def maker_logo(device_id: str):
    """The maker's logo, fetched once from the address the device names. A device names an address of the time it
    was made: where http:// no longer answers with the image, the same address over https:// is tried."""
    if device_id not in _logos:
        url = _maker(device_id).get("image")
        if not url:
            raise HTTPException(404, "The device names no logo")
        try:
            _logos[device_id] = _fetch_logo(url)
        except HTTPException as first:  # not kept: may work next time
            if not url.lower().startswith("http://"):
                raise
            try:
                _logos[device_id] = _fetch_logo("https://" + url[len("http://") :])
            except HTTPException:
                raise first from None
    body, kind = _logos[device_id]
    # An SVG from the network may carry scripts: they never run here, even when the address is opened on its own.
    return Response(
        body,
        media_type=kind,
        headers={
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "max-age=86400",
        },
    )

"""Device discovery, reconnecting to known devices, and per-device readings (services, volume, transport position)."""

from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import time

import upnpclient
from fastapi import APIRouter, HTTPException

from app import events
from app.state import CACHE_DIR, KNOWN_DEVICES_FILE, _merged_primary, devices, lock
from app.upnp import (
    _has_openhome_product,
    _host,
    _openhome_service,
    av_transport,
    device_json,
    find_volume_service,
    peer_devices,
)

router = APIRouter()

# upnpclient.discover() reads each device's description (and every service's) one after the other, each
# request with a 10 s timeout: after a network outage one device that answers SSDP but not HTTP made a search
# take minutes. So the descriptions are read in parallel and the search gives up on stragglers after this long.
DISCOVER_LOAD_SECONDS = 15


def _find(timeout: int):
    """SSDP search (two passes at once, answers are UDP and get lost now and then), then the devices'
    descriptions in parallel. Devices that don't answer within DISCOVER_LOAD_SECONDS are left out."""
    locations = {}
    error = None
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        for fut in [ex.submit(lambda: list(upnpclient.ssdp.scan(timeout))) for _ in range(2)]:
            try:
                for entry in fut.result():
                    locations.setdefault(entry.location, None)
            except Exception as e:
                error = e
    if not locations and error:
        raise error
    pool = cf.ThreadPoolExecutor(max_workers=8)
    futs = [pool.submit(upnpclient.Device, loc) for loc in locations]
    done, _ = cf.wait(futs, timeout=DISCOVER_LOAD_SECONDS)
    pool.shutdown(wait=False, cancel_futures=True)  # don't wait for devices that are gone
    found = []
    for f in futs:
        if f in done and not f.exception():
            found.append(f.result())
    return found


def _device_key(d):
    """The id the page uses for a device: its UDN. A device without one gets an id made from its description
    URL -- not the URL itself, whose slashes can't be part of the /api/devices/{id}/... addresses."""
    udn = getattr(d, "udn", None)
    if udn:
        return udn
    return "location-" + hashlib.sha1((getattr(d, "location", None) or str(id(d))).encode()).hexdigest()[:16]


@router.get("/api/discover")
def discover(timeout: int = 4):
    try:
        found = _find(timeout)
    except Exception as e:
        raise HTTPException(502, f"SSDP discovery failed: {e}")
    fresh = {}
    for d in found:
        fresh[_device_key(d)] = d
    result = _publish_devices(fresh)
    _save_known_devices(fresh)
    return result


def _publish_devices(fresh):
    """Makes `fresh` the current device list and returns it as JSON."""
    # Update the shared dict in place (other modules hold a reference to it): new entries first, then drop
    # the ones that are gone, so a concurrent request never sees an empty list.
    with lock:
        devices.update(fresh)
        for k in [k for k in devices if k not in fresh]:
            devices.pop(k, None)
    # Linn/OpenHome players show up as several UPnP devices on one IP (the
    # OpenHome one and a separate "UPnP AV" MediaRenderer). Present each
    # player once -- as the OpenHome device -- and let the lookups reach
    # the sibling devices' services through peer_devices().
    hidden = set()
    primaries = set()
    by_host = {}
    for k, d in fresh.items():
        by_host.setdefault(_host(d), []).append((k, d))
    for h, group in by_host.items():
        if not h or len(group) < 2:
            continue
        prim = next(((k, d) for k, d in group if _has_openhome_product(d)), None)
        if not prim:
            continue
        primaries.add(prim[0])
        for k, d in group:
            if k != prim[0] and not any(
                "contentdirectory" in getattr(sv, "service_id", "").lower() for sv in d.services
            ):
                hidden.add(k)
    _merged_primary.clear()
    _merged_primary.update(primaries)
    return {"devices": [device_json(k, d) for k, d in fresh.items() if k not in hidden]}


def _is_relevant(d):
    probe = " ".join((getattr(s, "service_id", "") + " " + getattr(s, "service_type", "")).lower() for s in d.services)
    return any(x in probe for x in ("contentdirectory", "avtransport", "openhome"))


def _save_known_devices(fresh):
    # Like the library cache: a convenience, never a reason to fail the request.
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            k: getattr(d, "location", "") for k, d in fresh.items() if getattr(d, "location", "") and _is_relevant(d)
        }
        tmp = KNOWN_DEVICES_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        os.replace(tmp, KNOWN_DEVICES_FILE)
    except Exception:
        pass


@router.post("/api/devices/restore")
def restore_devices():
    """Reconnects to the devices found last time by their description URL --
    fast, and no search needed. Devices that don't answer are skipped;
    returns an empty list when nothing is known or nothing answers."""
    try:
        known = json.loads(KNOWN_DEVICES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"devices": []}
    if not isinstance(known, dict) or not known:
        return {"devices": []}
    ex = cf.ThreadPoolExecutor(max_workers=6)
    futs = {ex.submit(upnpclient.Device, loc): k for k, loc in known.items() if isinstance(loc, str)}
    done, _ = cf.wait(futs, timeout=8)
    ex.shutdown(wait=False)  # don't wait for devices that are gone
    fresh = {}
    for f in done:
        try:
            d = f.result()
            fresh[getattr(d, "udn", None) or futs[f]] = d
        except Exception:
            pass
    if not fresh:
        return {"devices": []}
    return _publish_devices(fresh)


@router.get("/api/devices/{device_id}/services")
def services(device_id: str):
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found. Please search again.")
    out = device_json(device_id, d)
    out["peers"] = [
        {
            "name": getattr(x, "friendly_name", ""),
            "location": getattr(x, "location", ""),
            "service_types": sorted(getattr(sv, "service_type", "") for sv in x.services),
        }
        for x in peer_devices(d)
    ]
    return out


# The OpenHome volume characteristics (maximum, unity, dB per step) are fixed for a device; the slider's poll
# (every 4 s) reads them from the service object for a while instead of asking each time.
CHARACTERISTICS_TTL = 600


def _characteristics(vol):
    hit = getattr(vol, "_flou_characteristics", None)
    if hit and time.monotonic() - hit[0] < CHARACTERISTICS_TTL:
        return hit[1]
    ch = vol.Characteristics()
    try:
        vol._flou_characteristics = (time.monotonic(), ch)
    except Exception:
        pass
    return ch


# Whether the device's own volume control is switched on changes only in its configuration (Linn: "Internal
# volume control" in Konfig / DS Configuration); the slider's poll reads it from the Product service for a while.
ATTRIBUTES_TTL = 60


def volume_fixed(device_id, d):
    """True when an OpenHome device has its own volume control switched off (fixed volume: an amplifier after
    it sets the level). The device then leaves "Volume" out of its Product service's Attributes -- how Linn's
    apps decide to grey out their volume control. False when it is on, or can't be told (no OpenHome Product
    service, a device without the Attributes action): then the volume works as before."""
    live = events.live_values(device_id, "Product", "Attributes")  # the device's events, see app/events.py
    if live:
        return "Volume" not in str(live["Attributes"]).split()
    prod = _openhome_service(d, "Product")
    if not prod:
        return False
    hit = getattr(prod, "_flou_attributes", None)
    if hit and time.monotonic() - hit[0] < ATTRIBUTES_TTL:
        attrs = hit[1]
    else:
        try:
            attrs = str(prod.Attributes().get("Value") or "")
        except Exception:
            attrs = None  # no such action, or no answer: unknown
        try:
            prod._flou_attributes = (time.monotonic(), attrs)
        except Exception:
            pass
    return attrs is not None and "Volume" not in attrs.split()


@router.get("/api/devices/{device_id}/volume")
def get_volume(device_id: str):
    """Read current volume. For Linn/OpenHome devices (kind 'openhome')
    this returns a real dB reading via the Volume service, otherwise
    (kind 'renderingcontrol') only the standard UPnP 0-100 percentage.
    Kind 'fixed' (no values): the device's own volume control is switched off.
    NOTE: the exact scaling (VolumeMilliDbPerStep) has not been verified
    against real hardware -- if the dB values look obviously wrong,
    please report it."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    if volume_fixed(device_id, d):
        # the volume the device still reports (or a sibling's RenderingControl) does nothing: say so instead
        return {"kind": "fixed", "fixed": True, "raw": None, "max": None, "db": None, "percent": None, "muted": None}
    vol, kind = find_volume_service(d)
    if not vol:
        raise HTTPException(400, "No volume service on this device")
    try:
        if kind == "openhome":
            ch = _characteristics(vol)
            live = events.live_values(device_id, "Volume", "Volume")  # the device's events, see app/events.py
            raw = events.as_int(live["Volume"]) if live else int(vol.Volume().get("Value", 0))
            vmax = int(ch.get("VolumeMax", 100)) or 100
            unity = int(ch.get("VolumeUnity", 0))
            milli_db_per_step = int(ch.get("VolumeMilliDbPerStep", 100))
            db = (raw - unity) * milli_db_per_step / 1000.0
            try:
                muted = events.as_bool(live["Mute"]) if live and "Mute" in live else bool(vol.Mute().get("Value"))
            except Exception:
                muted = None  # not every device exposes Mute
            return {
                "kind": "openhome",
                "raw": raw,
                "max": vmax,
                "unity": unity,
                "db_per_step": milli_db_per_step / 1000.0,
                "db": round(db, 1),
                "percent": round(100 * raw / vmax),
                "muted": muted,
            }
        v = vol.GetVolume(InstanceID=0, Channel="Master")
        raw = int(v.get("CurrentVolume", 0))
        return {"kind": "renderingcontrol", "raw": raw, "max": 100, "db": None, "percent": raw}
    except Exception as e:
        raise HTTPException(502, f"Could not read volume: {e}")


@router.get("/api/devices/{device_id}/transport")
def get_transport(device_id: str):
    """Playback state + position (used for the elapsed-time display and
    for automatically advancing to the next track once one has finished)."""
    d = devices.get(device_id)
    if not d:
        raise HTTPException(404, "Device not found")
    av = av_transport(d)
    if not av:
        raise HTTPException(400, "No AVTransport service on this device")
    try:
        pos = av.GetPositionInfo(InstanceID=0)
    except Exception as e:
        raise HTTPException(502, f"Position query failed: {e}")
    try:
        info = av.GetTransportInfo(InstanceID=0)
        state_str = info.get("CurrentTransportState", "")
    except Exception:
        state_str = ""
    return {"state": state_str, "rel_time": pos.get("RelTime", ""), "duration": pos.get("TrackDuration", "")}

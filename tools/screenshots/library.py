"""The invented music library of the screenshots: albums, tracks (as /api/library/cached returns them), TIDAL
albums and radio stations. All names are made up."""

import random

ART = "http://art.flou.test/"  # the covers and logos of art.py, answered by make.py

ALBUMS = [
    # album artist ("" = untagged compilation), album, year, genre, quality, track titles
    ("Celeste Arno", "Glass Weather", 2019, "Jazz", "hires", ["Low Tide Lanterns", "Glass Weather", "Saltwater Hymn", "Nine Hours North", "The Quiet Engine", "Ferry Lights", "Ashes in April", "Coda for a Harbour"]),
    ("Celeste Arno", "Northern Rooms", 2016, "Jazz", "cd", ["Room One", "A Lamp Left On", "Snowline", "Old Stairs", "Window Song", "Room Seven"]),
    ("Ember & Field", "Kindling", 2021, "Folk", "cd", ["Kindling", "Hayloft", "Wild Garlic", "The Long Field", "Smoke Signal", "Barn Owl", "Homeward"]),
    ("Grey Atlas", "Cartography", 2018, "Electronic", "hires", ["Meridian", "Contour Lines", "Isobar", "Legend", "Scale 1:50000", "Terra Incognita", "Compass Rose"]),
    ("Grey Atlas", "Survey", 2022, "Electronic", "hires", ["Baseline", "Triangulation", "Elevation", "Datum", "Field Notes"]),
    ("Halden Quartet", "Four Winters", 2014, "Classical", "hires", ["I. Allegro ma non troppo", "II. Adagio", "III. Scherzo", "IV. Finale: Presto"]),
    ("Halden Quartet", "Night Studies", 2020, "Classical", "hires", ["Study No. 1", "Study No. 2", "Study No. 3", "Study No. 4", "Study No. 5", "Study No. 6"]),
    ("Juno Vessel", "Signal Fires", 2017, "Rock", "cd", ["Signal Fires", "Static Bloom", "Overpass", "Neon Psalm", "Carry the Weight", "Daylight Robbery", "Last Train Out"]),
    ("Kettle Bay Orchestra", "Tidewater Suite", 2015, "Classical", "hires", ["Prelude: Fog", "Mooring", "The Harbour Master", "Gulls", "Night Crossing", "Postlude"]),
    ("Lio Marchetti", "Via Lattea", 2019, "Jazz", "cd", ["Via Lattea", "Piazza di Notte", "Lento", "Caffè Nero", "L'ultimo Tram", "Stelle Fisse"]),
    ("Mira Okafor", "Paper Moons", 2020, "Soul", "hires", ["Paper Moons", "Honey & Smoke", "Say It Slow", "Velvet Hours", "Undertow", "Gold Teeth", "Sunday Light", "Paper Moons (Reprise)"]),
    ("Mira Okafor", "Undertow EP", 2018, "Soul", "lossy", ["Undertow", "Brass Rails", "Halfway Home"]),
    ("Nils Adebayo Trio", "Blue Hour Sessions", 2016, "Jazz", "hires", ["Blue Hour", "Walking Bass for Ines", "Slow Burn", "Twelve Bars in Lagos", "After Midnight", "Rainy Day in Malmö"]),
    ("Ostrava Tapes", "Concrete Lullabies", 2013, "Electronic", "lossy", ["Concrete Lullaby", "Tram 4", "Steelworks", "Pale Neon", "Panel House"]),
    ("Paper Harbour", "Driftwood", 2022, "Indie", "cd", ["Driftwood", "Boathouse", "Pier 9", "Rope Burn", "Lighthouse Keeper", "Sea Glass", "Undertow (Live)"]),
    ("Sora Lindqvist", "Ice Flowers", 2021, "Ambient", "hires", ["Frost Pattern", "Ice Flowers", "Hoarfrost", "White Noon", "Thaw"]),
    ("The Lantern Coast", "Small Hours", 2012, "Indie", "cd", ["Small Hours", "Coastline", "Bonfire Night", "Telegraph", "Kite Season", "Small Hours (Demo)"]),
    ("Velvet Meridian", "Slow Orbit", 2023, "Electronic", "hires", ["Launch Window", "Perigee", "Slow Orbit", "Apogee", "Re-entry"]),
    ("", "Night Drive Vol. 2", 2021, "Electronic", "cd", ["Highway Static", "Tail Lights", "Motorway Hymn", "4 a.m. Services", "Ring Road", "Exit 23"]),
]  # fmt: skip
COMPILATION_ARTISTS = [
    "Grey Atlas",
    "Velvet Meridian",
    "Ostrava Tapes",
    "Sora Lindqvist",
    "Paper Harbour",
    "Juno Vessel",
]

QUALITY = {  # mime type, sample rate, bit depth, bit rate
    "hires": ("audio/flac", "96000", "24", 2300000),
    "cd": ("audio/flac", "44100", "16", 900000),
    "lossy": ("audio/mpeg", "44100", "16", 320000),
}

TIDAL_ARTIST = "Mira Okafor"
TIDAL_ALBUMS = [  # cover name, title, year, quality, tracks (two of them are also in the library above)
    ("paper-moons", "Paper Moons", 2020, "HI_RES_LOSSLESS", 8),
    ("t-paper-moons-deluxe", "Paper Moons (Deluxe)", 2021, "HI_RES_LOSSLESS", 14),
    ("t-live-roundhouse", "Live at the Roundhouse", 2022, "LOSSLESS", 12),
    ("t-velvet-hours", "Velvet Hours", 2023, "HI_RES_LOSSLESS", 9),
    ("t-brass-rails", "Brass Rails (Remixes)", 2019, "LOSSLESS", 6),
    ("undertow-ep", "Undertow EP", 2018, "LOSSLESS", 3),
    ("t-duets", "Duets", 2024, "HI_RES_LOSSLESS", 10),
    ("t-acoustic", "Acoustic Sessions", 2024, "LOSSLESS", 7),
    ("t-winter-song", "Winter Song", 2023, "LOSSLESS", 1),
    ("t-early", "Early Recordings", 2016, "LOSSLESS", 11),
]

STATIONS = [  # name, logo colour, logo letters
    ("Harbour Jazz", "#1f4e79", "HJ"),
    ("Blue Hour Radio", "#03045e", "BH"),
    ("Nachtfahrt FM", "#101010", "NF"),
    ("Lantern Classical", "#c9b79c", "LC"),
    ("Kanal Sieben Soul", "#e63946", "K7"),
    ("Velvet Lounge", "#3d1e6d", "VL"),
    ("Coastline Radio", "#2a9d8f", "CR"),
    ("Radio Meridian", "#ef233c", "RM"),
    ("Smoke & Brass", "#606c38", "SB"),
    ("Late Night Standards", "#22223b", "LN"),
]


def slug(s):
    return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-")


def cover_url(name):
    return f"{ART}{name}.jpg"


def albums():
    """[(album_artist, album, year, genre, quality, [(title, artist)])]"""
    out = []
    for aa, album, year, genre, q, titles in ALBUMS:
        artists = COMPILATION_ARTISTS if not aa else [aa] * len(titles)
        out.append((aa, album, year, genre, q, list(zip(titles, artists))))
    return out


def covers():
    """[(file name, artist, title)] of every cover art.py draws."""
    lib = [(slug(a[1]), a[0] or "Various Artists", a[1]) for a in ALBUMS]
    names = {c[0] for c in lib}
    return lib + [(c[0], TIDAL_ARTIST, c[1]) for c in TIDAL_ALBUMS if c[0] not in names]


def tracks(skip_cover=()):
    r = random.Random(7)  # the same lengths every time
    out = []
    n = 0
    for aa, album, year, genre, q, pairs in albums():
        mime, rate, bits, br = QUALITY[q]
        art = "" if album in skip_cover else cover_url(slug(album))
        for i, (title, artist) in enumerate(pairs, 1):
            n += 1
            sec = r.randint(150, 420)
            out.append(
                {
                    "type": "item",
                    "id": f"t{n}",
                    "title": title,
                    "artist": artist,
                    "album": album,
                    "album_artist": aa,
                    "album_art": art,
                    "date": str(year),
                    "genre": genre,
                    "track_number": str(i),
                    "class": "object.item.audioItem.musicTrack",
                    "resources": [
                        {
                            "uri": f"http://192.168.1.10:9790/minimserver/*/{slug(album)}/{i:02d}.flac",
                            "protocol": f"http-get:*:{mime}:*",
                            "duration": f"0:{sec // 60:02d}:{sec % 60:02d}.000",
                            "sample_rate": rate,
                            "bits_per_sample": bits,
                            "bitrate": str(br // 8),
                            "size": str(sec * br // 8),
                        }
                    ],
                    "metadata": "<DIDL-Lite/>",
                }
            )
    return out

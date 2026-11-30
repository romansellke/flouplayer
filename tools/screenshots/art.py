"""Draws the invented artwork of the screenshots: abstract album covers, a TIDAL artist picture and radio station
logos. Nothing here is real artwork; the same names always give the same pictures."""

import math
import random
from pathlib import Path

import library
from PIL import Image, ImageDraw, ImageFilter, ImageFont

N = 600  # cover size in pixels

PALETTES = [
    ["#0f1c2e", "#1f4e79", "#e8b04b", "#f4efe6"],
    ["#f2e9dc", "#d9480f", "#1b1b1b", "#c9b79c"],
    ["#101010", "#e63946", "#f1faee", "#a8dadc"],
    ["#2b2d42", "#8d99ae", "#edf2f4", "#ef233c"],
    ["#fefae0", "#606c38", "#283618", "#dda15e"],
    ["#03045e", "#0077b6", "#00b4d8", "#caf0f8"],
    ["#22223b", "#4a4e69", "#9a8c98", "#f2e9e4"],
    ["#1a1423", "#3d1e6d", "#8661c1", "#f5d0c5"],
    ["#f8f9fa", "#212529", "#adb5bd", "#e9c46a"],
    ["#264653", "#2a9d8f", "#e9c46a", "#f4a261"],
    ["#0b090a", "#660708", "#ba181b", "#f5f3f4"],
    ["#e0e1dd", "#778da9", "#415a77", "#0d1b2a"],
]


def font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf", "Arial Bold.ttf"] if bold else ["DejaVuSans.ttf", "Arial.ttf"]
    for name in names:
        for folder in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF", "/Library/Fonts", ""):
            try:
                return ImageFont.truetype(str(Path(folder) / name) if folder else name, size)
            except OSError:
                pass
    return ImageFont.load_default(size)


def rgb(color):
    return Image.new("RGB", (1, 1), color).getpixel((0, 0))


def gradient(a, b):
    img = Image.new("RGB", (N, N))
    ca, cb = rgb(a), rgb(b)
    d = ImageDraw.Draw(img)
    for i in range(N):
        t = i / (N - 1)
        d.line([(0, i), (N, i)], fill=tuple(int(ca[k] + (cb[k] - ca[k]) * t) for k in range(3)))
    return img


def sun(p, r):
    img = gradient(p[0], p[1])
    d = ImageDraw.Draw(img)
    cx, cy, rad = r.randint(180, 420), r.randint(160, 330), r.randint(90, 170)
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=p[2])
    for k in range(6):
        y = 380 + k * 34
        d.rectangle([0, y, N, y + 14 - k], fill=p[0])
    return img


def shapes(p, r):
    img = Image.new("RGB", (N, N), p[3])
    d = ImageDraw.Draw(img)
    s = 100
    for i in range(6):
        for j in range(6):
            c, x, y = r.choice(p[:3]), i * s, j * s
            kind = r.randint(0, 3)
            if kind == 0:
                d.ellipse([x + 12, y + 12, x + s - 12, y + s - 12], fill=c)
            elif kind == 1:
                d.rectangle([x + 18, y + 18, x + s - 18, y + s - 18], fill=c)
            elif kind == 2:
                d.polygon([(x + s / 2, y + 12), (x + s - 12, y + s - 12), (x + 12, y + s - 12)], fill=c)
            else:
                d.pieslice([x + 8, y + 8, x + s - 8, y + s - 8], 0, 180, fill=c)
    return img


def waves(p, r):
    img = Image.new("RGB", (N, N), p[0])
    d = ImageDraw.Draw(img)
    amp, f = r.randint(10, 30), r.uniform(0.01, 0.025)
    for k in range(18):
        y0 = 40 + k * 32
        d.line([(x, y0 + amp * math.sin(f * x + k * 0.6)) for x in range(0, N + 10, 10)], fill=p[1 + k % 3], width=8)
    return img


def blur(p, r):
    img = Image.new("RGB", (N, N), p[0])
    d = ImageDraw.Draw(img)
    for _ in range(7):
        rad, cx, cy = r.randint(80, 220), r.randint(0, N), r.randint(0, N)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=r.choice(p[1:]))
    return img.filter(ImageFilter.GaussianBlur(60))


def stripes(p, r):
    img = Image.new("RGB", (N, N), p[3])
    d = ImageDraw.Draw(img)
    x = 0
    while x < N:
        w = r.choice([12, 24, 40, 64, 90])
        d.rectangle([x, 0, x + w, N], fill=r.choice(p[:3]))
        x += w + r.choice([0, 8, 16])
    return img.rotate(r.choice([0, 45, 90, 30]), fillcolor=p[3])


def rings(p, r):
    img = Image.new("RGB", (N, N), p[0])
    d = ImageDraw.Draw(img)
    cx, cy = r.randint(200, 400), r.randint(200, 400)
    for k in range(14, 0, -1):
        d.ellipse([cx - k * 28, cy - k * 28, cx + k * 28, cy + k * 28], fill=p[1 + k % 3])
    return img


STYLES = [sun, shapes, waves, blur, stripes, rings]


def cover(path, artist, title, seed):
    """A cover with a quiet band for artist and title, like a sleeve's label strip."""
    r = random.Random(seed)
    p = PALETTES[(seed * 5 + 3 + seed // 12) % len(PALETTES)]
    img = STYLES[(seed + seed // 6) % len(STYLES)](p, r)
    d = ImageDraw.Draw(img)
    band = p[3] if seed % 2 else p[0]
    ink = "#141414" if sum(rgb(band)) > 380 else "#f5f5f5"
    y0 = 0 if seed % 3 == 0 else N - 112
    d.rectangle([0, y0, N, y0 + 112], fill=band)
    d.text((32, y0 + 18), artist.upper(), font=font(22), fill=ink)
    d.text((32, y0 + 54), title, font=font(30), fill=ink)
    img.save(path, quality=88)


def artist_picture(path):
    """A soft, abstract figure: no real person."""
    img = gradient("#3b2a4a", "#e9a46a")
    d = ImageDraw.Draw(img)
    d.ellipse([210, 120, 390, 330], fill="#2a1d33")
    d.ellipse([130, 300, 470, 700], fill="#2a1d33")
    img.filter(ImageFilter.GaussianBlur(6)).save(path, quality=88)


def logo(path, color, letters, round_):
    img = Image.new("RGB", (200, 200), "white")
    d = ImageDraw.Draw(img)
    if round_:
        d.ellipse([12, 12, 188, 188], fill=color)
    else:
        d.rounded_rectangle([12, 12, 188, 188], radius=36, fill=color)
    f = font(72, bold=True)
    d.text(
        ((200 - d.textlength(letters, font=f)) / 2, 54),
        letters,
        font=f,
        fill="#1b1b1b" if sum(rgb(color)) > 500 else "#ffffff",
    )
    img.save(path)


def draw_all(folder):
    """Draws every picture the screenshots use into `folder`."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for seed, (name, artist, title) in enumerate(library.covers()):
        cover(folder / f"{name}.jpg", artist, title, seed if seed < len(library.ALBUMS) else 40 + seed * 7)
    artist_picture(folder / "t-artist.jpg")
    for i, (_, color, letters) in enumerate(library.STATIONS):
        logo(folder / f"r{i}.png", color, letters, i % 2)

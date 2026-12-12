# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Draw the animated scenes of the right half's gallery: looping 68 x 126 px, 1-bit GIFs in art/.

A scene is 120 px high, and its title is in the 6 px below it.

Usage: uv run --locked tools/gen_scenes.py [--preview page.html] [--gallery] [scene ...]

Without names it draws every scene. --preview also writes a page that plays
the drawn scenes inside a mock of the right screen. --gallery writes the
pictures of the main README to docs/gallery/ instead, from the GIFs in art/
and the previews in docs/themes/martin/.
"""

import argparse
import base64
import io
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "art"
MASKS = Path(__file__).resolve().parent / "scene_masks"
W, H = 68, 120
SS = 8  # supersampling of the shapes
YY, XX = np.mgrid[0:H, 0:W].astype(float)

BAYER = np.array([[0]])
for _ in range(2):
    BAYER = np.block([[4 * BAYER, 4 * BAYER + 2], [4 * BAYER + 3, 4 * BAYER + 1]])
THRESHOLD = (np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W] + 0.5) / 16

TITLE_H = 6  # an empty row, then letters of 5 px
SCENES = {}
TITLES = {
    "ainulindale": "AINULINDALE",
    "alqualonde": "ALQUALONDE",
    "anduril": "ANDURIL",
    "argonath": "THE ARGONATH",
    "arrakis": "ARRAKIS",
    "ash_nazg": "ASH NAZG",
    "bag_end": "BAG END",
    "balrog": "DURIN'S BANE",
    "barad_dur": "BARAD-DUR",
    "bombadil": "TOM BOMBADIL",
    "cintra": "CINTRA",
    "coronation": "YOU BOW TO NO ONE",
    "cuivienen": "CUIVIENEN",
    "doriath": "DORIATH",
    "dragon_moon": "DRAGONSTONE",
    "durin_doors": "DOORS OF DURIN",
    "earendil": "EARENDIL",
    "edoras": "EDORAS",
    "erebor": "EREBOR",
    "esgaroth": "ESGAROTH",
    "feanor": "OATH OF FEANOR",
    "fellowship": "THE FELLOWSHIP",
    "fremen_rider": "SHAI-HULUD",
    "god_emperor": "GOD EMPEROR",
    "gondolin": "GONDOLIN",
    "harrenhal": "HARRENHAL",
    "helms_deep": "HELM'S DEEP",
    "imladris": "IMLADRIS",
    "iron_throne": "IRON THRONE",
    "kaer_morhen": "KAER MORHEN",
    "kings_landing": "KING'S LANDING",
    "kinslaying": "THE KINSLAYING",
    "lothlorien": "LOTHLORIEN",
    "mandos": "DOOM OF MANDOS",
    "minas_tirith": "MINAS TIRITH",
    "moria_halls": "KHAZAD-DUM",
    "nargothrond": "NARGOTHROND",
    "narsil": "NARSIL",
    "nazgul": "NAZGUL",
    "nimloth": "NIMLOTH",
    "numenor": "NUMENOR",
    "one_ring": "THE ONE RING",
    "orthanc": "ORTHANC",
    "palantir": "PALANTIR",
    "sandworm": "THE MAKER",
    "sauron_crown": "SAURON",
    "sigil_arryn": "ARRYN",
    "sigil_baratheon": "BARATHEON",
    "sigil_greyjoy": "GREYJOY",
    "sigil_lannister": "LANNISTER",
    "sigil_martell": "MARTELL",
    "sigil_stark": "STARK",
    "sigil_targaryen": "TARGARYEN",
    "sigil_tully": "TULLY",
    "silmarils": "SILMARILLI",
    "smaug": "SMAUG",
    "thangorodrim": "THANGORODRIM",
    "the_wall": "THE WALL",
    "trolls": "THE TROLLS",
    "two_trees": "THE TWO TREES",
    "valinor": "VALINOR",
    "weirwood": "WEIRWOOD",
    "witcher": "THE WITCHER",
}
WORLDS = {  # the pictures of the main README
    "elder-days": [
        "ainulindale", "two_trees", "valinor", "cuivienen", "silmarils", "feanor", "alqualonde", "mandos",
        "thangorodrim", "doriath", "nargothrond", "gondolin", "earendil", "numenor", "nimloth", "narsil",
    ],
    "third-age": [
        "bag_end", "trolls", "erebor", "esgaroth", "smaug", "bombadil", "imladris", "fellowship",
        "durin_doors", "moria_halls", "balrog", "lothlorien", "argonath", "edoras", "helms_deep", "orthanc",
        "palantir", "anduril", "minas_tirith", "barad_dur", "one_ring", "ash_nazg", "sauron_crown", "nazgul",
        "coronation",
    ],
    "westeros": [
        "the_wall", "weirwood", "dragon_moon", "harrenhal", "iron_throne", "kings_landing", "sigil_stark",
        "sigil_lannister", "sigil_targaryen", "sigil_greyjoy", "sigil_martell", "sigil_baratheon",
        "sigil_arryn", "sigil_tully",
    ],
    "dune-and-the-witcher": [
        "arrakis", "sandworm", "fremen_rider", "god_emperor", "witcher", "kaer_morhen", "cintra",
    ],
}  # fmt: skip
LETTERS = {
    "A": ".#./#.#/###/#.#/#.#", "B": "##./#.#/##./#.#/##.", "C": ".##/#../#../#../.##", "D": "##./#.#/#.#/#.#/##.",
    "E": "###/#../##./#../###", "F": "###/#../##./#../#..", "G": ".##/#../#.#/#.#/.##", "H": "#.#/#.#/###/#.#/#.#",
    "I": "#/#/#/#/#", "J": "..#/..#/..#/#.#/.#.", "K": "#.#/#.#/##./#.#/#.#", "L": "#../#../#../#../###",
    "M": "#...#/##.##/#.#.#/#...#/#...#", "N": "##./#.#/#.#/#.#/#.#", "O": ".#./#.#/#.#/#.#/.#.", "P": "##./#.#/##./#../#..",
    "Q": ".#./#.#/#.#/.#./..#", "R": "##./#.#/##./#.#/#.#", "S": ".##/#../.#./..#/##.", "T": "###/.#./.#./.#./.#.", "U": "#.#/#.#/#.#/#.#/###",
    "V": "#.#/#.#/#.#/#.#/.#.", "W": "#...#/#...#/#.#.#/##.##/#...#", "Y": "#.#/#.#/.#./.#./.#.", "Z": "###/..#/.#./#../###",
    "-": "../../##/../..", "'": "#/#/./././.", " ": "../../../../..",
}  # fmt: skip


def scene(ms):
    def register(fn):
        SCENES[fn.__name__] = (fn, ms)
        return fn

    return register


# --- Drawing ---------------------------------------------------------------


def dither(gray, levels=8):
    """The pattern does not move between frames, so still areas do not shimmer.

    Few levels give clean, regular patterns instead of scattered pixels.
    """
    return np.round(np.asarray(gray) * levels) / levels > THRESHOLD


def shape(draw_fn):
    """draw_fn(draw, s) draws with coordinates times s; the result is a crisp W x H mask."""
    img = Image.new("L", (W * SS, H * SS), 0)
    draw_fn(ImageDraw.Draw(img), SS)
    return np.asarray(img.resize((W, H), Image.Resampling.BOX)) >= 128


def poly(*points):
    return shape(lambda d, s: d.polygon([(x * s, y * s) for x, y in points], fill=255))


def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1


def rect(x0, y0, x1, y1):
    """x1 and y1 are outside the rectangle."""
    return (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = mask[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)
    ]
    return out


def grow(mask):
    return mask | shift(mask, 1, 0) | shift(mask, -1, 0) | shift(mask, 0, 1) | shift(mask, 0, -1)


def put(img, x, y, value=True):
    if 0 <= x < W and 0 <= y < H:
        img[int(y), int(x)] = value


def sprite(img, rows, x, y, ink=True):
    """'#' draws ink, 'o' the opposite, anything else is transparent."""
    for dy, row in enumerate(rows):
        for dx, c in enumerate(row):
            if c in "#o":
                put(img, x + dx, y + dy, ink if c == "#" else not ink)


def title_strip(text):
    """The title in letters of 5 px, centered, as a W x TITLE_H image."""
    letters = [LETTERS[c].split("/")[:5] for c in text]
    width = sum(len(rows[0]) + 1 for rows in letters) - 1
    if width > W:
        raise SystemExit(f"the title {text!r} is {width} px wide, more than {W} px")
    strip = np.zeros((TITLE_H, W), bool)
    x = (W - width) // 2
    for rows in letters:
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                strip[TITLE_H - 5 + dy, x + dx] = c == "#"
        x += len(rows[0]) + 1
    return strip


def wave(x, *terms):
    return sum(a * np.sin(x * f + p) for a, f, p in terms)


def pen(*lines, width=1):
    """Crisp open lines at native size, each a list of points."""
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    for pts in lines:
        d.line([(round(x), round(y)) for x, y in pts], fill=255, width=width)
    return np.asarray(img) > 0


def spline(points, steps=10):
    """A Catmull-Rom curve through the points."""
    p = [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            u = i / steps
            out.append(tuple(
                0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u**2
                       + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u**3)
                for k in (0, 1)
            ))  # fmt: skip
    return [*out, points[-1]]


def brush(points, *widths):
    """A curve through the points whose width goes through widths."""
    curve = spline(points, steps=40)

    def draw(d, s):
        for i, (x, y) in enumerate(curve):
            r = np.interp(i / (len(curve) - 1), np.linspace(0, 1, len(widths)), widths) / 2
            d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=255)

    return shape(draw)


def blob(*points):
    """A filled closed outline with smooth corners."""
    n = len(points)
    looped = spline([*points, *points[:3]])
    return poly(*looped[10 : 10 * (n + 1)])


def mirrored(*points, cx=33.5):
    """The filled outline of points (the right half, as distance from the axis and y) and its mirror image."""
    return poly(*[(cx + 0.5 + d, y) for d, y in points], *[(cx + 0.5 - d, y) for d, y in reversed(points)])


def flip(mask):
    return mask[:, ::-1]


def pair(*points, cx=33.5):
    """The filled outline of points (as for mirrored) and a separate mirror image."""
    return poly(*[(cx + 0.5 + d, y) for d, y in points]) | poly(*[(cx + 0.5 - d, y) for d, y in points])


def outline(mask):
    return mask & ~(shift(mask, 1, 0) & shift(mask, -1, 0) & shift(mask, 0, 1) & shift(mask, 0, -1))


def noise(seed, cell_x, cell_y, dy=0.0, rows=8):
    """Smooth noise from 0 to 1. It repeats after rows cells of y, so dy can scroll it in a loop."""
    grid = np.random.default_rng(seed).random((rows, int(W / cell_x) + 3))
    gx, gy = XX / cell_x, ((YY + dy) / cell_y) % rows
    x0, y0 = gx.astype(int), gy.astype(int)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    y1 = (y0 + 1) % rows
    a = grid[y0, x0] * (1 - fx) + grid[y0, x0 + 1] * fx
    b = grid[y1, x0] * (1 - fx) + grid[y1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def fire(seed, u, base, height):
    """Flames that rise from y = base; u from 0 to 1 is one loop. The result is a brightness."""
    big = noise(seed, 7, 12, 48 * u, rows=4)
    small = noise(seed + 1, 3.5, 6, 48 * u, rows=8)
    return 0.65 * big + 0.35 * small + 0.55 - (base - YY) / height


def star(img, x, y, size):
    put(img, x, y)
    for k in range(1, size + 1):
        for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            put(img, x + dx, y + dy)


# --- Scenes ----------------------------------------------------------------


@scene(170)
def barad_dur():
    n = 12
    ex, ey = 33.5, 23
    rng = random.Random(7)
    outline = [  # the right half: (distance from the axis, y)
        (0, 35), (3, 34), (6, 30), (8.5, 23), (8.5, 14), (10, 6), (11.5, 15), (12.5, 24), (10.5, 32), (7, 38),
        (7, 46), (9, 42), (9.5, 49), (8, 51), (8, 62), (12, 56), (12.5, 65), (10.5, 68),
        (11, 80), (16, 73), (16.5, 84), (14, 87), (15, 99), (21, 91), (22, 120), (0, 120),
    ]  # fmt: skip
    tower = poly(*[(ex + 0.5 + d, y) for d, y in outline], *[(ex + 0.5 - d, y) for d, y in reversed(outline)])
    far = poly((0, 120), (0, 96), (5, 89), (9, 96), (14, 92), (20, 101), (48, 101), (53, 93), (57, 97), (63, 86), (68, 94), (68, 120))
    near = poly((0, 120), (0, 109), (7, 104), (13, 111), (22, 107), (31, 114), (40, 108), (49, 112), (58, 105), (68, 110), (68, 120))

    windows = [(34, 44), (32, 49), (35, 55), (33, 60), (30, 66), (37, 68), (33, 73), (28, 78), (39, 80), (34, 84)]
    windows += [(25, 90), (31, 92), (41, 91), (36, 97), (22, 99), (45, 99), (28, 102), (39, 104)]
    windows = [(x, y, rng.random()) for x, y in windows]
    embers = [(rng.choice([rng.uniform(2, 16), rng.uniform(51, 66)]), rng.random(), rng.choice([1, 1, 2])) for _ in range(10)]
    frames = []
    for f in range(n):
        t = f / n * math.tau
        flick = 0.5 + 0.3 * math.sin(t) + 0.2 * math.sin(3 * t + 1)
        dist = np.hypot(XX - ex, (YY - ey) * 0.95)
        glow = 0.8 + 0.08 * flick - dist / 52
        horizon = (YY - 40) / 85 + 0.04 * math.sin(2 * t)
        sky = np.clip(np.maximum(glow, horizon), 0.0, 0.75)
        # Long flat clouds drift through the glow.
        for cx, cy, rx, ry, d in ((10, 47, 17, 2.6, 2), (60, 39, 15, 2.2, -2), (56, 62, 18, 2.8, 2), (6, 70, 14, 2.2, -1.5)):
            x = cx + d * math.sin(t)
            sky[ellipse(x, cy, rx, ry) | ellipse(x + 5, cy - 2, rx * 0.5, ry)] = 0
        img = dither(sky)

        for x, start, speed in embers:
            y = 96 - ((start + speed * f / n) % 1) * 64
            xi = round(x + 1.5 * math.sin(y / 6))
            img[rect(xi - 1, int(y) - 1, xi + 2, int(y) + 2)] = False
            put(img, xi, y)
        img[grow(far)] = False
        img[far & ~shift(far, 0, 1)] = True
        img[grow(tower)] = False
        for x, y, phase in windows:
            if math.sin(t + phase * math.tau) > -0.7:
                put(img, x, y)
                put(img, x, y + 1)
        img[grow(near)] = False
        img[near & ~shift(near, 0, 1)] = True
        # Lava in the plain.
        lava = np.abs(XX - 31 - (YY - 114) * 1.6 - 2 * np.sin(YY / 2)) < (YY - 112) * 0.45
        img[lava & near & (np.sin(XX * 1.3 + YY * 2.1 - 2 * t) > -0.5)] = True

        eye = (np.abs(XX - ex) / 8.2) ** 1.35 + (np.abs(YY - ey) / (5.2 + 0.7 * flick)) ** 1.35 <= 1
        img[grow(eye)] = False
        img[eye] = True
        look = round(1.5 * math.sin(t))
        img[(np.abs(XX - ex - look) / 1.6 + np.abs(YY - ey) / 5.5) <= 1] = False
        frames.append(img)
    return frames


WATCH_WALK = [
    [".##..", ".###.", "####.", "####.", "####.", ".#.#."],
    [".##..", ".###.", "####.", "####.", "####.", "..#.."],
]


GANDALF = [
    "...#...",
    "..##...",
    "..###..",
    "#######",
    "..###..",
    ".#####.",
    ".#####.",
    "..####.",
    ".#####.",
    ".#####.",
    "#######",
]


@scene(180)
def durin_doors():
    n = 16
    cx, cy = 33.5, 40

    def arch(r, foot):
        return [(cx - r, foot)] + [(cx - r * math.cos(a), cy - r * 1.12 * math.sin(a)) for a in np.linspace(0, math.pi, 40)] + [(cx + r, foot)]

    lines = pen(arch(31, 100), arch(25, 100))
    # Runes between the two lines of the arch.
    rng = random.Random(4)
    runes = np.zeros((H, W), bool)
    glyphs = [["#.#", "###", "..#"], ["##.", "#.#", "#.."], [".#.", "#.#", ".##"], ["#..", "###", "#.#"], ["###", ".#.", ".##"]]
    for a in np.linspace(0.22, math.pi - 0.22, 17):
        x, y = cx - 28 * math.cos(a), cy - 28 * 1.12 * math.sin(a)
        sprite(runes, rng.choice(glyphs), round(x - 1), round(y - 1))
    half = pen([(6, 46), (6, 99)], [(4, 44), (7, 44)], [(4, 99), (7, 99)])
    for y in range(50, 97, 6):
        half |= pen([(4, y), (6, y + 3)])
    # One tree: a trunk with boughs that end in crescents.
    tree = brush([(17, 100), (16, 88), (18, 76), (16, 64), (18, 54)], 3, 2, 1.6, 1.4, 1)
    tree |= pen([(12, 100), (17, 95), (22, 100)])
    boughs = [
        [(16, 86), (12, 80), (11, 74), (14, 72)], [(17, 82), (22, 78), (25, 72), (22, 69)],
        [(17, 72), (12, 68), (11, 61), (14, 59)], [(17, 70), (23, 66), (26, 59), (23, 56)],
        [(17, 58), (12, 54), (12, 48), (16, 47)], [(18, 56), (23, 52), (25, 46), (21, 44)],
        [(18, 54), (18, 47), (19, 42)],
    ]  # fmt: skip
    for b in boughs:
        tree |= brush(b, 1.1, 1.1)
        x, y = b[-1]
        tree |= ellipse(x, y, 1.6, 1.6)
    half |= tree
    glow = lines | runes | half | flip(half)
    # Crown, hammer and anvil, and the star of the House of Feanor.
    glow |= pen([(29, 34), (28, 27), (31, 30), (33, 26), (34, 26), (36, 30), (39, 27), (38, 34), (29, 34)])
    glow |= rect(29, 49, 39, 51) | rect(32, 51, 36, 54) | rect(30, 54, 38, 56)
    glow |= rect(33, 41, 35, 47) | rect(31, 40, 37, 43)
    glow |= pen([(cx - 0.5, 60), (cx - 0.5, 100)]) & (YY > 84)
    crown_stars = [(22, 22), (26, 18), (30, 15), (34, 14), (38, 15), (42, 18), (46, 22)]

    rock = noise(5, 9, 7) * 0.6 + noise(6, 4, 3) * 0.4
    cracks = np.abs(rock - 0.5) < 0.012
    frames = []
    for f in range(n):
        t = f / n * math.tau
        img = np.zeros((H, W), bool)
        outside = np.hypot(XX - cx, (np.minimum(YY, cy) - cy) / 1.12) > 33.5
        img[outside & (YY < 101)] = (dither(0.1 + 0.28 * rock) & ~cracks)[outside & (YY < 101)]
        # A band of moonlight moves over the silver lines.
        band = (XX * 0.5 + YY - f / n * 150) % 150
        img[glow & (YY < 101)] = True
        img[glow & (band < 12) & ((XX + YY) % 2 == 0)] = False
        size = 4 + (f % 8 < 4)
        star(img, 33, 72, size)
        star(img, 34, 72, size)
        for d in (1, 2, 3):
            for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                put(img, 33.5 + sx * (d + 0.5), 72 + sy * d)
        for i, (x, y) in enumerate(crown_stars):
            star(img, x, y, 1 if math.sin(t + i * 2.4) > -0.2 else 0)

        # The doors reflect in the pool, and a wizard waits before them.
        img[(YY >= 101) & (YY < 103)] = True
        for y in range(105, H):
            src = 101 - round((y - 103) * 2.2)
            row = np.roll(img[src], round(1.8 * math.sin(y * 1.1 + t)))
            img[y] = row if y % 2 else False
        img[rect(38, 86, 48, 101)] = False
        sprite(img, GANDALF, 39, 90, True)
        for y in range(88, 101):
            put(img, 47, y)
        star(img, 47, 86, 1 + (f % 4 < 2))
        frames.append(img)
    return frames


SCRIPT = [  # a band of flowing letters, 48 steps long
    "..#.......##......#........##.....#.........#...",
    ".#..##.#.#..#..#.##..##.#.#...##.#..#.##.#..#.#.",
    ".#.#..##.#..#.##.#..#..##.#..#..##.#.#..##.##.##",
    "..#...#...##.#..##...#..#..##...#...#...#..#..#.",
    "..#..#......#...#....#.....#...#....#..#...#.#..",
]


@scene(150)
def one_ring():
    """A golden ring that turns in the fire: its surface is sampled, projected and lit."""
    n = 16
    tilt = math.radians(62)
    u, v = np.meshgrid(np.linspace(0, math.tau, 2400, endpoint=False), np.linspace(0, math.tau, 360, endpoint=False))
    thick, wide = 0.09, 0.27
    r = 1 + thick * np.cos(v)
    x, y, z = r * np.cos(u), r * np.sin(u), wide * np.sin(v)
    nx, ny, nz = np.cos(v) / thick * np.cos(u), np.cos(v) / thick * np.sin(u), np.sin(v) / wide
    norm = np.sqrt(nx**2 + ny**2 + nz**2)
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    c, s = math.cos(tilt), math.sin(tilt)
    depth = y * s - z * c
    sx, sy = 33.5 + 29.5 * x, 45 - 29.5 * (z * s + y * c)
    ly, lz = ny * s - nz * c, nz * s + ny * c
    light = np.clip(0.5 - 0.45 * nx * 0.9 + 0.55 * lz, 0, 1)
    spark = np.clip(-0.55 * nx + 0.65 * lz - 0.55 * ly, 0, 1) ** 8
    px, py = np.round(sx).astype(int), np.round(sy).astype(int)
    order = np.argsort(-depth, axis=None)
    flat = (py * W + px).ravel()[order]
    shade = np.full(H * W, -1.0)
    shade[flat] = (0.22 + 0.5 * light + 0.5 * spark).ravel()[order]
    shade = shade.reshape(H, W)
    ring = shade >= 0
    ring_u, ring_z = np.zeros(H * W), np.zeros(H * W)
    ring_u[flat], ring_z[flat] = u.ravel()[order], (z / wide).ravel()[order]
    outer = np.zeros(H * W, bool)
    outer[flat] = (np.cos(v) > 0).ravel()[order]
    ring_u, ring_z, outer = (a.reshape(H, W) for a in (ring_u, ring_z, outer))

    script = np.array([[ch == "#" for ch in row] for row in SCRIPT])
    sparks = [(random.Random(i).uniform(4, 64), random.Random(i + 50).random(), 1 + i % 2) for i in range(12)]
    frames = []
    for f in range(n):
        q = f / n
        flames = np.clip(fire(21, q, 119, 46), 0, 1)
        img = dither(np.clip((flames - 0.52) * 2.6, 0, 1))
        for x0, start, speed in sparks:
            yy = 108 - ((start + speed * q) % 1) * 100
            put(img, x0 + 2 * math.sin(yy / 8), yy)
        img[grow(ring)] = False
        glow = 0.1 * math.sin(q * math.tau)
        img[ring] = dither(np.clip(shade + glow * 0.5, 0, 1))[ring]
        col = ((ring_u / math.tau * 96 + q * 48).astype(int)) % 48
        row = np.clip(((0.62 - ring_z) / 1.24 * 5).astype(int), 0, 4)
        letters = ring & outer & (np.abs(ring_z) < 0.62) & (YY > 47)
        img[letters] = True
        img[letters & script[row, col]] = False
        frames.append(img)
    return frames


@scene(200)
def minas_tirith():
    n = 16
    cx = 33.5
    rng = random.Random(3)
    stars = [(rng.randrange(W), rng.randrange(0, 34), rng.random()) for _ in range(16)]
    mountain = poly((0, 62), (7, 50), (13, 53), (22, 33), (27, 37), (35, 18), (42, 30), (47, 27), (56, 44), (61, 41), (68, 54), (68, 104), (0, 104))
    snow_line = 1 + noise(8, 5, 5)
    # Seven walls, from the lowest and widest to the citadel.
    tiers = [(33, 93, 10), (28.5, 84, 9), (24, 76, 8), (19.5, 69, 7), (15, 62, 7), (10.5, 56, 6), (6.5, 50, 6)]
    masks = []
    for rx, y, h in tiers:
        bow = np.sqrt(np.clip(1 - ((XX - cx) / rx) ** 2, 0, 1)) * rx * 0.13
        crenel = (XX.astype(int) % 4 < 2) * 1.0
        masks.append((np.abs(XX - cx) <= rx) & (YY >= y + bow - crenel) & (YY < y + h + 6 + bow))
    windows = []
    for i, (rx, y, h) in enumerate(tiers):
        for x in range(round(cx - rx) + 3, round(cx + rx) - 2, 4):
            if abs(x - cx) > 4 - i * 0.3 and rng.random() < 0.72:
                bow = math.sqrt(max(0, 1 - ((x - cx) / rx) ** 2)) * rx * 0.13
                windows.append((x, round(y + bow + 3 + rng.choice([0, 1])), rng.random()))
    prow = poly((cx + 0.5, 50), (cx + 3, 58), (cx + 5.5, 104), (cx - 4.5, 104), (cx - 2, 58))
    tower = mirrored((0, 14), (0.8, 22), (1.6, 23), (1.6, 27), (2.6, 28), (2.6, 34), (2, 35), (2.2, 50), (0, 50))
    field = YY >= 103 + np.round(wave(XX, (0.8, 0.12, 0)))
    horse = [
        ["....#..", "...##.#", ".#####.", "#.###..", ".#...#."],
        ["....#..", "...##.#", "######.", "..###..", "..#.#.."],
    ]
    frames = []
    for f in range(n):
        t = f / n * math.tau
        img = np.zeros((H, W), bool)
        for x, y, p in stars:
            if math.sin(t + p * 50) > -0.8:
                put(img, x, y)
        # The beacon, and its glow on the ridge.
        flare = 5 + 1.2 * math.sin(3 * t)
        beacon = np.hypot(XX - 60, YY - 39)
        img |= dither(np.clip(0.75 - beacon / (2.4 * flare), 0, 0.75))
        depth = YY - 18 - np.abs(XX - 35) * 0.7
        face = np.where(XX + 3 * np.sin(YY / 5) < 35, 0.3, 0.14) - depth / 300
        face = np.where(depth < 8 * snow_line, face + 0.3, face)
        img[grow(mountain)] = False
        img[mountain] = dither(np.clip(face, 0.08, 1))[mountain]
        img[ellipse(60, 39, 1.6, 2.2 + 0.6 * math.sin(3 * t))] = True

        for i in range(len(masks)):
            m = masks[i]
            img[grow(m)] = False
            img[m] = True
            # The right side lies in shadow, and the foot of each wall too.
            shade = m & (XX > cx + tiers[i][0] * 0.45) & shift(m, 0, 2) & shift(m, -1, 0)
            img[shade] = dither(np.full((H, W), 0.8))[shade]
        for x, y, p in windows:
            dark = math.sin(t + p * 60) > -0.85
            put(img, x, y, not dark)
            put(img, x, y + 1, not dark)
        img[grow(prow) & (YY > 55)] = False
        img[prow & (YY > 55)] = dither(np.where(XX < cx + 1.5, 1.0, 0.4))[prow & (YY > 55)]
        img[grow(tower)] = False
        img[tower] = True
        img[tower & (XX > cx + 1.5) & (YY.astype(int) % 2 == 0)] = False
        for k in range(9):
            y = 15 + 1.3 * math.sin(k * 0.8 - 2 * t) * k / 8
            for dy in range(4 if k < 6 else 2):
                put(img, 35 + k, round(y) + dy)

        img[field] = dither(np.full((H, W), 0.125))[field]
        img[field & ~shift(field, 0, 1)] = True
        road = np.abs(XX - cx - 5 * np.sin((YY - 103) / 7)) < 1 + (YY - 103) * 0.22
        img[field & road] = True
        x = -8 + round((f / n) * 76)
        box = rect(x - 1, 109, x + 8, 117)
        img[box] = False
        sprite(img, horse[f % 2], x, 111)
        frames.append(img)
    return frames


@scene(190)
def numenor():
    n = 16
    rng = random.Random(9)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        heave = 1.3 * math.sin(t)
        flash = f in (4, 6)
        img = dither(np.clip(0.36 - YY / 120 + 0.25 * (noise(31, 12, 7, 0) - 0.5), 0, 0.3)) if not flash else dither(np.clip(0.7 - YY / 160, 0, 1))
        if f in (4, 5, 6):
            bolt = pen([(10, 0), (14, 9), (9, 17), (15, 27), (11, 36), (14, 46)], [(15, 27), (20, 33), (19, 39)])
            img[grow(bolt)] = False
            img[bolt] = True

        # Meneltarma, with the hallow on its top, and the city of the kings.
        land = poly((0, 78), (5, 70), (9, 56), (12, 51), (17, 51), (20, 57), (24, 71), (32, 82), (38, 92), (44, 120), (0, 120))
        img[grow(land)] = False
        img[land] = dither(np.where(XX < 14 + 2 * np.sin(YY / 4), 0.5, 0.2))[land]
        img[land & ~shift(land, 0, 1)] = True
        for x in (12, 14, 16):
            img[rect(x, 47, x + 1, 51)] = True
        img[rect(11, 46, 18, 47)] = True
        city = rect(2, 88, 8, 106) | rect(8, 82, 12, 106) | rect(13, 90, 21, 106) | rect(22, 85, 25, 106) | rect(26, 94, 33, 106)
        city |= ellipse(17, 90, 4, 4.5) | poly((7, 82), (10, 74), (13, 82)) | poly((21, 85), (23.5, 78), (26, 85)) | ellipse(29.5, 94, 3.5, 3)
        img[grow(city)] = False
        img[city] = True
        for x, y in ((4, 92), (4, 97), (9, 86), (10, 93), (15, 94), (18, 94), (16, 100), (23, 89), (23, 96), (28, 98), (31, 98), (5, 102)):
            img[rect(x, y, x + 1, y + 2)] = False

        # The wave: contour lines follow its face and run up into the crest.
        face = [(30, 121), (41, 106), (48, 90), (51, 72), (49, 54), (42, 40), (32, 31 + heave), (20, 30 + heave), (14, 36 + heave)]
        back = [(12, 33 + heave), (13, 24 + heave), (22, 14 + heave), (36, 7 + heave), (52, 5 + heave), (70, 9 + heave)]
        body = poly(*spline(face), *spline(back), (70, 121))
        img[grow(grow(body))] = False
        img[body] = True
        for k in range(1, 8):
            d = k * 4.2
            line = [(x + d * (1.0 if y > 45 else 0.55), y - d * (0.15 if y > 60 else 0.62)) for x, y in spline(face)]
            for i, (x, y) in enumerate(line[: -6 - 2 * k]):
                x2, y2 = line[i + 1]
                if (i + k * 5 + round(q * 24)) % 24 < 18:
                    img[pen([(x, y), (x2, y2)]) & body] = False
        shadow = body & (YY > 34 + heave) & ~shift(body, 3, 0) & (XX > 30)
        img[shadow] = dither(np.full((H, W), 0.5))[shadow]
        # Foam: fingers at the lip, and spray that falls from it.
        for i, (x, y) in enumerate(spline(face)[-28:] + spline(back)[:14]):
            if i % 4 == 0:
                r = 1.7 + 0.8 * math.sin(t + i * 1.7)
                img[ellipse(x - 0.5, y + 1, r + 1, r + 1)] = False
                img[ellipse(x - 0.5, y + 1, r, r)] = True
        for i in range(16):
            r0 = random.Random(i)
            fall = (r0.random() + q * r0.choice([1, 2])) % 1
            x = 14 + r0.uniform(-10, 26) - 5 * fall
            y = 36 + heave + fall * 34
            if not body[min(int(y), H - 1), int(min(max(x, 0), W - 1))]:
                put(img, x, y)

        sea = YY > 106 + 1.4 * np.sin(XX / 4 + t) + 0.02 * XX
        img[grow(sea)] = False
        img[sea] = (np.sin(XX * 0.55 + YY * 1.9 + 2 * t) > 0.1)[sea]
        img[sea & ~shift(sea, 0, 1)] = True
        frames.append(img)
    return frames


HOBBIT = [
    [".###.", ".###.", "..#..", ".###.", "#####", ".###.", ".#.#.", "##.##"],
    [".###.", ".###.", "..#..", ".###.", "#####", ".###.", "..##.", ".###."],
]


@scene(200)
def bag_end():
    n = 24
    rng = random.Random(2)
    stars = [(rng.randrange(W), rng.randrange(0, 30), rng.random()) for _ in range(22)]
    hill = YY >= 47 + ((XX - 31) / 33) ** 2 * 17 + wave(XX, (0.5, 0.9, 0))
    grass = [(rng.randrange(W), rng.randrange(52, 118)) for _ in range(120)]
    flowers = [(rng.randrange(W), rng.randrange(101, 117)) for _ in range(9)]
    dx, dy = 33.5, 80.5
    path = (YY > 95) & (np.abs(XX - dx - 5 * np.sin((YY - 96) / 8)) < 5 + (YY - 96) * 0.28)
    crown = np.zeros((H, W), bool)
    for x, y, r in ((55, 27, 8), (48, 32, 6), (61, 33, 7), (54, 35, 8), (58, 22, 5), (50, 25, 5)):
        crown |= ellipse(x, y, r, r * 0.85)
    trunk = brush([(55, 55), (54.5, 44), (56, 36)], 4.5, 3, 3) | brush([(55, 44), (50, 38)], 1.6, 1) | brush([(55, 43), (60, 37)], 1.6, 1)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        for x, y, p in stars:
            if math.sin(t + p * 50) > -0.75:
                put(img, x, y)
        img[ellipse(14, 14, 7, 7)] = True
        img[ellipse(12, 12, 1.6, 1.4) | ellipse(16.5, 16, 2, 1.6) | ellipse(17, 10.5, 1, 1)] = False

        # The party tree, with lanterns.
        img[grow(trunk | crown)] = False
        img[trunk] = True
        leaves = dither(np.clip(0.62 - (XX + YY - 72) / 42 + 0.3 * (noise(12, 4, 4) - 0.5), 0.12, 0.9))
        img[crown] = leaves[crown]
        img[outline(crown) & (XX + YY < 88)] = True
        for i, (x, y) in enumerate(((47, 39), (52, 43), (59, 42), (64, 39))):
            sway = round(0.7 * math.sin(t + i))
            img[rect(x + sway - 1, y - 1, x + sway + 3, y + 4)] = False
            img[rect(x + sway, y, x + sway + 2, y + 2 + (f + i) % 5 // 2)] = True

        # Smoke rings from the chimney.
        for k in range(4):
            age = (k + q) / 4
            x, y = 22 + 5 * math.sin(age * 5) - 5 * age, 42 - age * 38
            r = 1.2 + 3.2 * age
            puff = ellipse(x, y, r, r * 0.75)
            img[grow(puff)] = False
            img[puff] = dither(np.full((H, W), 0.85 - 0.6 * age))[puff]
        chimney = rect(20, 43, 25, 54)
        img[grow(chimney)] = False
        img[chimney] = (YY.astype(int) % 3 != 0)[chimney]
        img[rect(19, 42, 26, 44)] = True

        img[grow(hill)] = False
        img[hill & ~shift(hill, 0, 1)] = True
        for x, y in grass:
            if hill[y, x]:
                put(img, x, y)
                put(img, x + 1, y - 1)
        img[path] = dither(np.full((H, W), 0.75))[path]
        img[outline(path)] = True
        for i, (x, y) in enumerate(flowers):
            if not path[y, x]:
                star(img, x, y - (math.sin(t + i) > 0), 1)

        # The round door, two round windows, and their light.
        r = np.hypot(XX - dx, YY - dy)
        img[r < 19.5] = False
        img[(r < 18.2) & (np.floor(np.degrees(np.arctan2(YY - dy, XX - dx)) / 15) % 2 == 0) & (r > 15.6)] = True
        img[(r < 18.2) & (r > 17.2)] = True
        img[r < 13.8] = True
        img[(r < 12.6) & ((XX.astype(int) - 33) % 5 == 3)] = False
        img[(r < 12.6) & (r > 11.4)] = False
        img[ellipse(dx, dy, 2.3, 2.3)] = False
        img[ellipse(dx, dy, 1, 1)] = True
        for wx in (7, 60):
            rw = np.hypot(XX - wx, YY - 81)
            img[rw < 8] = False
            img[(rw < 7.2) & (rw > 5.9)] = True
            lamp = 0.82 + 0.16 * math.sin(t * 2 + wx)
            img[rw < 4.9] = dither(np.full((H, W), lamp))[rw < 4.9]
            img[(rw < 5) & ((XX == wx) | (YY == 81))] = False
        img[rect(23, 97, 45, 99)] = False
        img[rect(24, 98, 44, 100)] = True

        # A hobbit carries a lantern along the fence.
        right = q < 0.5
        x = round(9 + 44 * (2 * q if right else 2 - 2 * q))
        for xf in range(0, W, 6):
            img[rect(xf - 1, 108, xf + 2, 117) & ~path] = False
            img[rect(xf, 109, xf + 1, 117) & ~path] = True
        img[rect(0, 111, W, 112) & ~path] = True
        rows = HOBBIT[f % 2]
        body = np.zeros((H, W), bool)
        sprite(body, rows if right else [r[::-1] for r in rows], x, 107)
        lx = x + (6 if right else -2)
        body |= rect(lx, 111, lx + 2, 113)
        img[grow(grow(body))] = False
        img[body] = True
        frames.append(img)
    return frames


@scene(170)
def sauron_crown():
    """Sauron in his armour, black against the fire of Orodruin."""
    n = 16
    cx = 33.5
    spikes = [  # from the outermost to the middle
        pair((25, 33), (20.5, 48), (12, 64), (11, 57), (17.5, 45)),
        pair((19.5, 17), (16.6, 33), (11.8, 51), (9, 46), (14.2, 31)),
        pair((12.5, 7), (11.4, 24), (8.6, 43), (5.8, 41), (8.9, 23)),
        pair((6, 2), (6, 20), (4.8, 41), (2.4, 40), (3.8, 19)),
        mirrored((0, -4), (1, 12), (1.5, 40), (0, 43)),
    ]
    helm = mirrored((0, 37), (5, 38), (9.5, 43), (12, 51), (12.4, 60), (11, 70), (9, 79), (7.5, 92), (5, 85), (3.4, 98), (1.6, 90), (0, 102))
    socket = poly((cx + 2.5, 65), (cx + 4.5, 60), (cx + 11.5, 53), (cx + 11.5, 58), (cx + 7.5, 64), (cx + 4, 67))
    socket |= flip(socket)
    ridge = mirrored((0, 43), (0.9, 56), (1.7, 68), (0, 76))
    grooves = pen([(37, 46), (41, 50), (43, 54)], [(44, 66), (41, 71), (40, 80)], [(37, 72), (37, 88)], [(34, 79), (34, 94)])
    grooves |= flip(grooves)
    gorget = mirrored((0, 92), (7, 84), (12, 88), (15, 97), (9, 104), (0, 110))
    shoulder = pair((5, 104), (13, 93), (21, 89), (29, 92), (35, 101), (35, 121), (3, 121))
    thorns = pair((16, 93), (19.5, 74), (22.5, 91)) | pair((24.5, 92), (30.5, 79), (31, 96))
    plates = np.zeros((H, W), bool)
    side = np.abs(XX - cx)
    for r in (15, 21, 27):
        plates |= np.abs(np.hypot(side - 27, (YY - 116) * 1.05) - r) < 0.55
    embers = [(random.Random(i).uniform(2, 66), random.Random(i + 9).random(), 1 + i % 2) for i in range(16)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # The glow is brightest behind the helm, so every blade stands out.
        glow = 0.92 + 0.04 * math.sin(t) - np.hypot(XX - cx, (YY - 40) * 0.7) / 58
        heat = (fire(41, q, 122, 74) - 0.42) * 1.5
        img = dither(np.clip(np.maximum(glow, heat), 0, 0.9), levels=4)
        for x, start, speed in embers:
            y = 104 - ((start + speed * q) % 1) * 104
            x += 2 * math.sin(y / 9)
            img[rect(round(x) - 1, round(y) - 1, round(x) + 2, round(y) + 2)] = False
            put(img, round(x), round(y))

        for m in (thorns, shoulder):
            img[grow(m)] = False
            img[m & ~shift(m, 0, 1)] = True
        img[thorns] = False
        img[thorns & ~shift(thorns, 1, 0) & (XX < cx) | thorns & ~shift(thorns, -1, 0) & (XX > cx)] = True
        sheen = np.clip(0.42 - (side - 12) / 70 - (YY - 92) / 90, 0, 0.4)
        img[shoulder] = dither(sheen)[shoulder]
        img[shoulder & plates] = True
        img[shoulder & shift(plates, 0, 1) & ~plates] = False
        img[grow(gorget)] = False
        img[gorget & ((YY + side * 0.5).astype(int) % 5 == 0)] = True
        img[outline(gorget)] = True

        # The blades stay plain black, with fire between them.
        for m in spikes:
            img[m] = False
        img[grow(helm)] = False
        steel = np.clip(0.5 - side / 17 + 0.1 * math.sin(t), 0, 0.5)
        img[helm] = dither(steel)[helm]
        img[grow(grooves) & helm] = False
        img[grooves & helm] = True
        img[outline(helm)] = True
        img[grow(socket)] = False
        img[grow(ridge)] = False
        img[ridge] = True
        # Fire behind the eyes.
        wide = 0.9 + 0.9 * (0.5 + 0.5 * math.sin(t))
        slit = socket & (np.abs(YY - (66.5 - side * 0.95)) < wide) & (side > 3.6) & (side < 10.6)
        img[slit] = True
        frames.append(img)
    return frames


@scene(190)
def moria_halls():
    """The Dwarrowdelf: pillars in one-point perspective, lit by a single staff."""
    n = 16
    vx, vy = 33.5, 74
    ks = [0.16, 0.22, 0.31, 0.45, 0.68, 1.0]
    walkers = [(20, 0), (27, 1), (33, 2), (42, 3), (49, 4)]
    eyes = [(5, 88, 2), (61, 70, 7), (63, 92, 12)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        glow = 1 + 0.07 * math.sin(2 * t)
        light = np.clip(1.02 * glow - np.hypot((XX - 37) * 0.9, (YY - 98) * 0.62) / 52, 0, 1)
        # Floor: slabs that run to the vanishing point.
        img = np.zeros((H, W), bool)
        floor = YY > vy + 5
        with np.errstate(divide="ignore", invalid="ignore"):
            z = 46 / np.maximum(YY - vy, 0.1)
            across = (XX - vx) * z / 13
        slabs = ((np.abs(across - np.round(across)) < 0.06 * z) | (np.abs(np.log(z) * 3.1 % 1) < 0.14)) & floor
        img[floor] = dither(light * 0.8)[floor]
        img[slabs] = False
        for k in ks:
            for side in (-1, 1):
                px = vx + 0.5 + side * 29 * k
                w = 7.5 * k
                top, base = vy - 78 * k, vy + 38 * k
                shaft = (np.abs(XX + 0.5 - px) < w) & (YY > top) & (YY < base)
                flare = np.clip((top + 16 * k - YY) / (16 * k), 0, 1) ** 2 * 10 * k
                foot = np.clip((YY - base + 6 * k) / (6 * k), 0, 1) * 3 * k
                pillar = (np.abs(XX + 0.5 - px) < w + flare + foot) & (YY > top) & (YY < base)
                img[grow(pillar)] = False
                face = np.clip(0.55 - side * (XX + 0.5 - px) / w * 0.45, 0, 1)
                tone = np.clip(light * (0.5 + 0.8 * face) * (0.55 + 0.45 * k), 0, 1)
                tone = np.where((np.abs(YY - base + 7 * k) < 0.8) | (np.abs(YY - top - 18 * k) < 0.8), 0, tone)
                img[pillar] = dither(tone)[pillar]
                inner = shaft & ~shift(shaft, side, 0)
                img[inner & (light > 0.22)] = True
            # A beam of the vault joins each pair.
            if k >= 0.3:
                arch = np.abs(np.hypot((XX - vx) / (22 * k), (YY - (vy - 64 * k)) / (14 * k)) - 1) < 0.9 / (14 * k)
                img[arch & (YY < vy - 64 * k) & ((XX + YY) % 2 == 0)] = True
        # The Fellowship, small in the dark.
        for x, i in walkers:
            rows = WATCH_WALK[(f + i) % 2]
            body = np.zeros((H, W), bool)
            sprite(body, rows if i not in (1, 4) else rows[2:], x, 98 + (2 if i in (1, 4) else 0))
            img[grow(body)] = False
            img[body] = True
        img[rect(37, 92, 40, 106)] = False
        img[rect(38, 93, 39, 105)] = True
        star(img, 38, 91, 2 + (f % 4 < 2))
        put(img, 37, 90), put(img, 39, 90), put(img, 37, 92), put(img, 39, 92)
        for x, y, p in eyes:
            if (f + p) % 16 < 9:
                img[rect(x - 2, y - 1, x + 5, y + 2)] = False
                put(img, x, y), put(img, x + 2, y)
        frames.append(img)
    return frames


def spire(x, base, w, body, roof):
    """A slim tower with a pointed roof: (mask, roof mask)."""
    top = poly((x - w / 2 - 1, base - body), (x + 0.5, base - body - roof), (x + w / 2 + 1.5, base - body))
    return rect(x - w / 2 + 0.5, base - body, x + w / 2 + 0.5, base) | top, top


@scene(190)
def gondolin():
    n = 16
    ring = poly((0, 50), (6, 38), (11, 45), (19, 28), (26, 40), (33, 34), (41, 43), (50, 25), (57, 39), (62, 33), (68, 44), (68, 92), (0, 92))
    hill = (YY >= 84 + ((XX - 33.5) / 34) ** 2 * 22)
    towers = [  # x, base, width, body, roof
        (8, 94, 5, 15, 9), (59, 94, 5, 16, 10), (15, 90, 6, 24, 11), (52, 90, 6, 22, 12),
        (22, 88, 5, 33, 13), (45, 88, 5, 34, 14), (33, 86, 8, 50, 18),
    ]  # fmt: skip
    halls = rect(11, 81, 57, 94) | ellipse(27.5, 80, 5, 6) | ellipse(40, 80, 5, 6) | rect(4, 88, 64, 99)
    wall = (YY >= 95 + ((XX - 33.5) / 34) ** 2 * 6 - (XX.astype(int) % 4 < 2)) & (YY < 103 + ((XX - 33.5) / 34) ** 2 * 9)
    eagle = [
        ["#.........#", ".##.....##.", "..###.###..", "....###....", ".....#....."],
        ["...........", "###.....###", "..#######..", "....###....", ".....#....."],
        ["...........", "...........", "..#######..", "##..###..##", "#....#....#"],
        ["...........", "###.....###", "..#######..", "....###....", ".....#....."],
    ]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # The sun rises behind the city, with slow rays.
        a = np.arctan2(YY - 46, XX - 33.5)
        d = np.hypot(XX - 33.5, YY - 46)
        rays = np.sin(a * 14 + t) > 0.1
        img = dither(np.clip(np.where(rays, 0.62, 0.3) - d / 130, 0, 0.8))
        img[d < 19] = True
        img[grow(ring)] = False
        shade = np.where(np.sin(XX / 3.4 + YY / 7) > 0, 0.32, 0.14)
        img[ring] = dither(shade)[ring]
        img[ring & ~shift(ring, 0, 2)] = True
        img[grow(hill)] = False
        img[hill] = dither(np.full((H, W), 0.2))[hill]
        city = halls.copy()
        img[grow(halls)] = False
        img[halls] = True
        for i, spec in enumerate(towers):
            m, roof = spire(*spec)
            x, base, w, body, _ = spec
            img[grow(m)] = False
            img[m] = True
            img[m & (XX > x + w / 4) & ~roof] = dither(np.full((H, W), 0.5))[m & (XX > x + w / 4) & ~roof]
            img[roof & (XX > x)] = dither(np.full((H, W), 0.375))[roof & (XX > x)]
            img[rect(x - w / 2 - 0.5, base - body, x + w / 2 + 1.5, base - body + 1)] = False
            for j, y in enumerate(range(base - body + 4, 84, 7)):
                if (f + i * 3 + j * 5) % 16 > 1:
                    img[rect(x - (w > 5), y, x + 1 - (w > 5), y + 3)] = False
            city |= m
        for x in range(13, 56, 4):
            img[rect(x, 88, x + 1, 91)] = False
        # A pennant on the King's tower.
        for k in range(7):
            y = 18 + 1.2 * math.sin(k - 2 * t) * k / 6
            img[rect(34 + k, round(y), 35 + k, round(y) + 3)] = False
            put(img, 34 + k, y), put(img, 34 + k, y + 1)
        img[grow(wall)] = False
        img[wall] = True
        img[rect(30, 98, 38, 104) | ellipse(33.5, 98, 3.6, 4)] = False
        img[rect(33, 95, 35, 104)] = True
        # The fountain runs down from the gate.
        stream = np.abs(XX - 33.5 - 4 * np.sin((YY - 104) / 6)) < 2 + (YY - 104) * 0.25
        img[stream & (YY > 103)] = (np.sin(YY * 1.5 + XX * 0.7 - 2 * t) > -0.3)[stream & (YY > 103)]
        x = round(-11 + q * 80)
        y = round(9 + 3 * math.sin(t))
        body = np.zeros((H, W), bool)
        sprite(body, eagle[f % 4], x, y)
        img[grow(body)] = False
        img[body] = True
        frames.append(img)
    return frames


@scene(190)
def imladris():
    n = 16
    rng = random.Random(13)
    peaks = poly((0, 34), (8, 20), (14, 27), (25, 7), (33, 20), (39, 14), (52, 30), (58, 22), (68, 36), (68, 70), (0, 70))
    left = blob((-6, 30), (7, 38), (13, 52), (12, 70), (17, 86), (13, 104), (16, 124), (-8, 124))
    right = blob((74, 34), (60, 42), (55, 56), (57, 70), (51, 84), (56, 100), (52, 124), (76, 124))
    terrace = (YY >= 84 + ((XX - 33.5) / 22) ** 2 * 3) & (YY < 92) & (XX > 12) & (XX < 55)
    pines = [(rng.choice([rng.randrange(0, 12), rng.randrange(57, 68)]), rng.randrange(48, 100)) for _ in range(16)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.3 - YY / 130, 0, 0.3))
        img[grow(peaks)] = False
        img[peaks] = dither(np.where(np.sin(XX / 4.2 + YY / 9) > 0.1, 0.5, 0.2) * np.clip(1.5 - YY / 60, 0.3, 1))[peaks]
        snow = peaks & ~shift(peaks, 0, 5) & (YY < 34)
        img[snow] = True
        img[(YY > 60) & ~left & ~right] = dither(np.full((H, W), 0.12))[(YY > 60) & ~left & ~right]
        for cliff in (left, right):
            img[grow(cliff)] = False
            img[cliff] = dither(0.16 + 0.35 * (noise(14, 3, 9) > 0.6))[cliff]
            img[outline(cliff)] = True
        for x, y in pines:
            tree = poly((x - 3, y + 8), (x + 0.5, y), (x + 4, y + 8))
            if (tree & (left | right)).sum() > 12:
                img[grow(tree)] = False
                img[tree & (XX <= x)] = True
        # Waterfalls on both sides of the valley.
        for wx, y0, y1 in ((15, 52, 106), (52, 58, 106), (8, 40, 60)):
            sway = np.sin(YY / 9) * 1.2
            fall = (np.abs(XX - wx - sway) < 2.2) & (YY >= y0) & (YY < y1)
            img[grow(fall)] = False
            img[fall] = (((YY * 1.0 - q * 24 + XX.astype(int) * 5) % 12) > 2.5)[fall]

        # The Last Homely House: halls with steep roofs, arches and a slim tower.
        parts = [(25, 84, 9, 12, 10), (43, 84, 9, 11, 10), (34, 84, 13, 19, 15), (20, 84, 3, 22, 10), (48, 84, 3, 25, 11)]
        for i in (3, 4, 0, 1, 2):
            m, roof = spire(*parts[i])
            x, base, w, body, _ = parts[i]
            img[grow(m)] = False
            img[m] = True
            tiles = roof & ((YY.astype(int) % 2 == 0) | (XX < x - w * 0.12))
            img[roof] = tiles[roof]
            img[rect(x - w / 2 - 1, base - body, x + w / 2 + 2, base - body + 1)] = False
            if w > 5:
                for ax in range(round(x - w / 2) + 2, round(x + w / 2), 3):
                    img[rect(ax, base - body + 4, ax + 2, base - body + 9) | rect(ax, base - 6, ax + 2, base)] = False
                    if (f + ax) % 8 < 6:
                        put(img, ax, base - body + 7), put(img, ax + 1, base - body + 7)
            else:
                img[rect(x, base - body + 3, x + 1, base - body + 6)] = False
        img[grow(terrace)] = False
        img[terrace] = (YY < 87)[terrace] | (XX.astype(int) % 3 == 0)[terrace]

        # The bridge over the Bruinen, and a rider's lantern on it.
        arc = ((XX - 33.5) / 26) ** 2
        water = YY > 104
        img[water & ~left & ~right] = (np.sin(XX * 0.5 + YY * 1.7 - 2 * t) > 0.2)[water & ~left & ~right]
        span = (YY >= 97 + arc * 5) & (YY < 100 + arc * 18) & (XX > 8) & (XX < 60)
        img[grow(span)] = False
        img[span] = True
        img[span & (YY > 99 + arc * 6) & (XX.astype(int) % 4 == 1)] = False
        u = 2 * q if q < 0.5 else 2 - 2 * q
        x = round(14 + 34 * u)
        y = round(97 + ((x - 32) / 26) ** 2 * 5) - 6
        elf = np.zeros((H, W), bool)
        rows = WATCH_WALK[f % 2]
        sprite(elf, rows if q < 0.5 else [r[::-1] for r in rows], x, y)
        img[grow(elf)] = False
        img[elf] = True
        for i in range(7):
            r0 = random.Random(i + 70)
            a = (r0.random() + q) % 1
            put(img, 20 + r0.uniform(0, 28) + 4 * math.sin(a * 9), 40 + a * 52, (f + i) % 4 != 0)
        frames.append(img)
    return frames


@scene(170)
def nargothrond():
    """The doors above the Narog, and Glaurung before them."""
    n = 16
    rock = noise(71, 6, 10) * 0.65 + noise(72, 3, 4) * 0.35
    ravine = np.abs(rock - 0.48) < 0.02
    doors = [(13, 11, 34, 72), (33.5, 15, 22, 72), (54, 11, 34, 72)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.06 + 0.4 * rock - np.abs(YY - 40) / 260, 0, 0.5)) & ~ravine
        sky = YY < 9 + wave(XX, (2.5, 0.2, 0), (1.2, 0.7, 1))
        img[grow(sky)] = False
        img[~sky & shift(sky, 0, 1)] = True
        for i, (x, y) in enumerate(((6, 3), (17, 5), (28, 2), (41, 4), (55, 2), (63, 6))):
            put(img, x, y, math.sin(t + i * 2) > -0.6)
        for i, (x, w, top, foot) in enumerate(doors):
            def gate(g):
                return (np.abs(XX - x) < w / 2 + g) & (YY < foot) & (YY > top - g + ((np.abs(XX - x) / (w / 2 + g)) ** 1.6) * w * 0.8)

            img[gate(4.2)] = False
            img[gate(3.2)] = True
            img[gate(2.1)] = False
            img[gate(1.2) & ~gate(0.3)] = True
            # Firelight within, over a floor that runs back into the hill.
            inner = gate(0.3)
            img[inner] = dither(np.clip((YY - top) / (foot - top) * 0.95 - 0.12 + 0.1 * math.sin(t * 2 + i * 2), 0, 0.9))[inner]
            for px in (x - w * 0.23, x + w * 0.23):
                img[inner & (np.abs(XX - px) < 0.8) & (YY > top + 9)] = False
        # Carved guardians between the doors.
        for gx in (23, 44):
            body = rect(gx - 1, 42, gx + 3, 72) | ellipse(gx + 0.5, 39, 1.8, 2.2) | poly((gx - 2, 46), (gx + 4, 46), (gx + 3, 72), (gx - 1, 72))
            img[grow(body)] = False
            img[body] = True
            img[rect(gx, 48, gx + 2, 70)] = False
            img[rect(gx, 46, gx + 1, 70)] = True
        img[(YY >= 72) & (YY < 120)] = False
        img[(YY >= 72) & (YY < 74)] = True
        ledge = (YY >= 75) & (YY < 99)
        img[ledge] = dither(np.full((H, W), 0.12))[ledge]
        river = YY > 101 + np.sin(XX / 7)
        img[river] = (np.sin(XX * 0.45 + YY * 1.8 - 2 * t) > 0.25)[river]

        # Glaurung, the father of dragons: long, low and wingless.
        pts = [(70, 80), (62, 92 + math.sin(t)), (50, 88), (40, 83 - math.sin(t)), (28, 89), (20, 92), (13, 86 + math.sin(t))]
        worm = brush(pts, 2, 7, 11, 12, 10, 7, 6)
        hy = 85 + math.sin(t)
        head = blob((17, hy - 4), (11, hy - 5), (4, hy - 1), (1, hy + 2), (5, hy + 3.5), (12, hy + 5), (17, hy + 4))
        jaw = poly((12, hy + 4), (3, hy + 6.5), (12, hy + 7.5))
        legs = brush([(27, 92), (24, 97), (20, 100)], 5, 3, 2) | brush([(50, 92), (54, 97), (50, 100)], 6, 4, 2) | brush([(32, 93), (34, 97), (31, 100)], 4, 3, 2)
        spines = np.zeros((H, W), bool)
        curve = spline(pts)
        for i in range(8, len(curve) - 4, 5):
            x, y = curve[i]
            r = np.interp(i / (len(curve) - 1), np.linspace(0, 1, 7), [2, 7, 11, 12, 10, 7, 6]) / 2
            spines |= poly((x - 2, y - r + 1), (x + 1.5, y - r - 3), (x + 2.5, y - r + 1))
        horns = brush([(14, hy - 4), (19, hy - 8)], 2, 0.8)
        beast = worm | head | jaw | legs | spines | horns
        img[grow(grow(beast))] = False
        img[beast] = True
        belly = worm & ~shift(worm, 0, -3) & worm
        scales = worm & shift(worm, 0, 2) & ((XX + 2 * YY).astype(int) % 5 == 0) & ((XX.astype(int) - YY.astype(int)) % 3 != 0)
        img[scales] = False
        img[belly & ((XX + YY) % 2 == 0)] = False
        img[rect(9, hy - 2, 11, hy - 1)] = False
        img[grow(jaw) & ~jaw & ~head & (XX < 13)] = False
        # Smoke from the nostrils.
        for k in range(4):
            age = (k + q) / 4
            x, y = 3 + 5 * math.sin(age * 4 + k) * age, hy - 2 - age * 24
            img[ellipse(x, y, 0.8 + 2.4 * age, 0.8 + 1.8 * age) & dither(np.full((H, W), 0.9 - 0.7 * age))] = True
        frames.append(img)
    return frames


@scene(170)
def doriath():
    """Luthien dances in the forest of Neldoreth."""
    n = 16
    trunk_l = blob((-6, 8), (8, 14), (11, 40), (10, 70), (14, 96), (24, 108), (-8, 110))
    trunk_r = blob((74, 4), (61, 16), (58, 44), (60, 72), (55, 96), (46, 107), (76, 110))
    boughs = brush([(6, 30), (14, 20), (24, 14), (33, 13)], 5, 3, 2, 1) | brush([(62, 34), (54, 22), (45, 17), (38, 18)], 5, 3, 2, 1)
    boughs |= brush([(9, 46), (16, 38), (22, 37)], 3, 1.5, 0.8) | brush([(59, 50), (52, 41), (46, 41)], 3, 1.5, 0.8)
    canopy = YY < 19 + 9 * noise(81, 6, 6) + ((XX - 33.5) / 34) ** 2 * 12 - 10 * np.exp(-(((XX - 34) / 11) ** 2))
    flowers = [(random.Random(i).randrange(12, 57), random.Random(i + 40).randrange(101, 117)) for i in range(16)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        # The moon, and its light on the glade.
        beam = np.abs(XX - 33.5) < 7 + (YY - 28) * 0.2
        img[beam & (YY > 28)] = dither(np.clip(0.3 - np.abs(YY - 60) / 300, 0, 0.4))[beam & (YY > 28)]
        for x, w, y0 in ((19, 2, 30), (26, 1, 34), (42, 1, 33), (49, 2, 30)):
            img[rect(x - 1, y0, x + w + 1, 98)] = False
            img[rect(x, y0, x + 1, 98) & ((YY.astype(int) + x) % 7 != 0)] = True
        img[ellipse(34, 26, 9, 9)] = True
        img[ellipse(31, 23, 1.8, 1.5) | ellipse(37, 28, 2.4, 1.8) | ellipse(36, 21, 1, 1)] = False
        glade = YY > 98 + ((XX - 33.5) / 34) ** 2 * 4
        img[glade] = dither(np.clip(0.7 - np.hypot((XX - 33.5) / 30, (YY - 104) / 13) * 0.6, 0.06, 0.7))[glade]
        leaves = dither(0.14 + 0.45 * (noise(82, 3, 3) > 0.52))
        img[grow(canopy) & ~ellipse(34, 26, 9, 9)] = False
        img[canopy] = leaves[canopy]
        for m in (boughs, trunk_l, trunk_r):
            img[grow(m)] = False
        # Moonlight catches the inner side of each trunk.
        for m, sx in ((trunk_l, -1), (trunk_r, 1)):
            lit = m & ~shift(m, 2 * sx, 0)
            bark = m & (np.sin(XX * 1.4 + 1.6 * np.sin(YY / 8)) > 0.86)
            img[lit | (bark & (YY.astype(int) % 9 < 6))] = True
        img[boughs & ~shift(boughs, 0, 1)] = True

        # The dancer: a turn takes one loop.
        turn, bob = math.sin(t), abs(math.sin(t)) * 2
        x, y = 34 + 3.5 * math.sin(t), 63 - bob
        swirl = 7 + 3 * abs(math.cos(t))
        skirt = blob(
            (x - 1.5, y + 14), (x + 2, y + 14), (x + 4 + turn, y + 22), (x + swirl, y + 31 + 2 * turn), (x + swirl * 0.5, y + 34),
            (x, y + 33 - turn), (x - swirl * 0.5, y + 35), (x - swirl, y + 32 - 2 * turn), (x - 4 + turn, y + 22),
        )  # fmt: skip
        figure = skirt | poly((x - 2.4, y + 6.5), (x + 3, y + 6.5), (x + 2, y + 14.5), (x - 1.4, y + 14.5)) | ellipse(x, y + 2.5, 2, 2.4) | rect(x, y + 4, x + 1.5, y + 7)
        figure |= brush([(x + 2, y + 7.5), (x + 7, y + 4 - 3 * turn), (x + 10 * abs(math.cos(t / 2)) + 3, y - 2 - 3 * turn)], 1.7, 1.2)
        figure |= brush([(x - 2, y + 7.5), (x - 7, y + 5 + 3 * turn), (x - 10 * abs(math.sin(t / 2)) - 3, y + 1 + 4 * turn)], 1.7, 1.2)
        hair = brush([(x, y - 0.5), (x - 2 - 3 * turn, y + 3), (x - 4 - 6 * turn, y + 8), (x - 4 - 9 * turn, y + 13)], 4.5, 4, 3, 1)
        img[grow(grow(figure | hair))] = False
        img[outline(hair) & ~figure] = True
        img[figure] = True
        img[skirt & (YY > y + 18) & (np.sin((XX - x) * 1.5 / np.clip(0.4 + (YY - y) / 40, 0.4, None) + 2 * turn) > 0.75)] = False
        img[ellipse(x, y + 0.6, 2.4, 1.3) & (YY < y + 1.2)] = False

        for i, (fx, fy) in enumerate(flowers):
            img[rect(fx - 1, fy - 1, fx + 2, fy + 2)] = False
            star(img, fx, fy, 1 if math.sin(t + i * 1.9) > 0 else 0)
        for i in range(9):
            r0 = random.Random(i + 7)
            a = (r0.random() + q) % 1
            px, py = 15 + r0.uniform(0, 38) + 3 * math.sin(a * 8 + i), 92 - a * 50
            if (f + i) % 5:
                put(img, px, py)
        frames.append(img)
    return frames


def valinor_tree(cx, lean):
    """A tree of Valinor: (trunk and boughs, places of the blossoms)."""
    tree = brush([(cx - lean, 112), (cx, 92), (cx + lean * 0.6, 72), (cx, 56)], 9, 5.5, 4.5, 3.5)
    tips = []
    for k, (dx, dy, bend) in enumerate(((-13, 44, 4), (13, 42, 4), (-9, 28, 3), (9, 26, 3), (0, 18, 1), (-15, 58, 2), (15, 57, 2))):
        tree |= brush([(cx, 74 - k * 2.5), (cx + dx * 0.55, 60 - k * 2.5 + bend), (cx + dx, dy)], 3, 2, 1)
        tips.append((cx + dx, dy))
    for d in (-11, -6, 6, 11):
        tree |= brush([(cx - lean, 105), (cx - lean + d * 0.5, 110), (cx - lean + d, 114)], 4, 2.6, 1)
    return tree, tips


@scene(200)
def two_trees():
    """Telperion and Laurelin: one wakes as the other sleeps."""
    n = 20
    trees = [valinor_tree(17, 2), valinor_tree(51, -2)]
    ground = YY > 110 + ((XX - 33.5) / 34) ** 2 * 3
    crowns = []
    for (_, tips), seed in zip(trees, (61, 67)):
        crown = np.zeros((H, W))
        for x, y in tips:
            crown = np.maximum(crown, 1 - np.hypot((XX - x) / 9.5, (YY - y) / 8.5))
        crowns.append((crown > 0) & (noise(seed, 2.2, 2.2) + crown * 0.45 > 0.6))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        power = [0.5 + 0.5 * math.cos(t), 0.5 - 0.5 * math.cos(t)]
        sky = np.zeros((H, W))
        for (_, tips), p, cx in zip(trees, power, (17, 51)):
            a = np.arctan2(YY - 42, XX - cx)
            sky = np.maximum(sky, p * (0.74 - np.hypot(XX - cx, (YY - 42) * 0.8) / 48 + 0.06 * np.sin(a * 11)))
        img = dither(np.clip(sky, 0, 0.75))
        for i in range(24):
            r0 = random.Random(i + 300)
            x, y = r0.randrange(W), r0.randrange(0, 100)
            if sky[y, x] < 0.04 and (f + i) % 10:
                put(img, x, y)
        img[ground] = dither(np.clip(0.12 + sky * 0.9, 0, 1))[ground]
        img[ground & ~shift(ground, 0, 1)] = True
        for (tree, tips), crown, p in zip(trees, crowns, power):
            img[grow(tree | crown)] = False
            img[crown] = dither(np.clip(0.3 + 0.75 * p + 0 * XX, 0, 1))[crown]
            img[tree] = dither(np.full((H, W), 0.45 + 0.6 * p))[tree]
            img[tree & ~shift(tree, 1, 0)] = True
            for k, (x, y) in enumerate(tips):
                if p > 0.35:
                    star(img, x, y, 1 + (p > 0.75 and (f + k) % 3 == 0))
        # Dew of light falls from the tree that is awake.
        for i in range(14):
            r0 = random.Random(i + 77)
            side = i % 2
            a = (r0.random() + q * 2) % 1
            if power[side] > 0.45:
                put(img, (17, 51)[side] + r0.uniform(-15, 15), 50 + a * 60)
        # Ungoliant has not come yet: two of the Vanyar watch from the mound.
        for x in (31, 35):
            img[rect(x - 1, 103, x + 3, 112)] = False
            img[rect(x, 106, x + 2, 112) | rect(x, 104, x + 1, 106)] = True
        frames.append(img)
    return frames


@scene(160)
def thangorodrim():
    """Three towers of slag and smoke above the gates of Angband."""
    n = 16
    mid = poly((10, 112), (19, 78), (25, 60), (28, 40), (31, 34), (37, 34), (40, 41), (43, 58), (50, 80), (58, 112))
    left = poly((-8, 112), (0, 84), (6, 66), (9, 55), (14, 55), (18, 68), (25, 90), (32, 112))
    right = poly((36, 112), (44, 88), (50, 66), (53, 50), (58, 50), (62, 62), (68, 78), (78, 112))
    peaks = [(left, 11.5, 55, 0.35), (right, 55.5, 50, 0.3), (mid, 34, 34, 0.45)]
    crag = noise(111, 3, 8)
    plain = YY > 106 + wave(XX, (1, 0.3, 0), (0.8, 0.9, 1))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        flash = f in (5, 7)
        smoke = noise(112, 9, 9, 36 * q, rows=4)
        img = dither(np.clip(0.12 + YY / 210 + (0.3 if flash else 0) + 0.5 * (smoke - 0.5), 0.06, 0.8))
        # Each peak pours out a column of smoke, lit from below.
        for k, (_, x, y, _) in enumerate(peaks):
            up = np.clip((y - YY) / y, 0, 1)
            axis = x + 7 * up**1.5 * math.sin(k * 2 + 1) + 2 * np.sin(YY / 6 + t + k) * up
            column = (np.abs(XX - axis) < 2 + 13 * up + (0.5 + 2 * up) * np.sin(YY / 3.5 + 2 * t + k)) & (YY < y + 2)
            img[column] = dither(np.clip(1.0 - up * 1.3 + 0.5 * (smoke - 0.5), 0, 1))[column]
        if f in (5, 6, 7):
            bolt = pen([(50, 0), (45, 9), (50, 16), (44, 26), (48, 34), (41, 44)], [(44, 26), (38, 31)])
            img[grow(bolt)] = False
            img[bolt] = True
        for m, x, y, tone in peaks:
            img[grow(m)] = False
            lit = np.where((XX < x + 3 * np.sin(YY / 6) - (YY - y) * 0.16) & (crag > 0.4), tone, 0)
            img[m] = dither(np.clip(lit - (YY - y) / 400, 0, 1))[m]
            img[outline(m)] = True
            vent = m & (YY < y + 2)
            img[vent] = True
            lava = (np.abs(XX - x - 2.5 * np.sin((YY - y) / 5)) < 0.9) & (YY >= y) & (YY < y + 24 + 4 * math.sin(t + x)) & m
            img[grow(lava) & m] = False
            img[lava] = True
        # The gate, and Fingolfin alone before it.
        gate = poly((24, 108), (25, 92), (34, 83), (43, 92), (44, 108))
        img[grow(gate)] = False
        img[outline(gate)] = True
        inner = poly((27, 108), (28, 94), (34, 87), (40, 94), (41, 108))
        img[inner] = dither(np.clip((YY - 84) / 26 + 0.12 * math.sin(2 * t), 0, 1))[inner]
        for x in range(28, 42, 3):
            img[rect(x, 88, x + 1, 108) & inner] = False
        img[plain] = dither(np.full((H, W), 0.12))[plain]
        img[plain & ~shift(plain, 0, 1)] = True
        king = np.zeros((H, W), bool)
        sprite(king, [".#...", ".##..", "###..", "####.", ".##..", "####.", "#..#."], 13, 108)
        king |= rect(18, 103, 19, 112)
        img[grow(king)] = False
        img[king] = True
        star(img, 18, 102, 1 + (f % 4 < 2))
        frames.append(img)
    return frames


@scene(220)
def cuivienen():
    """The elves wake beside the water, under the first stars."""
    n = 16
    rng = random.Random(51)
    stars = [(rng.randrange(W), int(rng.random() ** 1.3 * 62), rng.random(), rng.choice([0, 0, 0, 1, 1, 2])) for _ in range(64)]
    hills = YY > 62 + wave(XX, (4, 0.1, 1.4), (1.5, 0.27, 0))
    shore = YY > 102 + wave(XX, (2.5, 0.12, 0.3), (1, 0.4, 1))
    pines = [(2, 46), (8, 52), (14, 55), (55, 54), (61, 49), (66, 44)]
    pose_up = ["..#..", ".###.", "..#..", "#.#.#", ".###.", "..#..", ".###.", ".###.", ".###.", "#####"]
    pose_sit = ["..#..", ".###.", "..#..", ".##..", ".###.", "#####", "#####"]
    pose_point = ["....#", ".#..#", "###.#", ".#.#.", ".##..", ".#...", "###..", "###..", "###..", "####."]
    folk = [(8, 99, pose_sit), (19, 94, pose_point), (30, 95, pose_up), (41, 98, pose_sit), (52, 95, pose_up)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        # The band of the sky.
        band = np.exp(-(((XX * 0.8 + YY - 58) / 13) ** 2))
        img |= dither(np.clip(band * 0.42 * (0.5 + noise(52, 5, 5)), 0, 0.5)) & (YY < 70)
        sky = np.zeros((H, W), bool)
        for x, y, p, size in stars:
            put(sky, x, y, size > 0 or p > 0.4)
            bright = math.sin(t * (1 + int(p * 2)) + p * 60)
            img[ellipse(x, y, size + 1.5, size + 1.5)] = False
            star(img, x, y, max(0, size + (bright > 0.5) - (bright < -0.6)))
        lake = (YY > 68) & ~shore
        img[hills & (YY < 69)] = False
        img[hills & ~shift(hills, 0, 1) & (YY < 69)] = True
        for x, y in pines:
            for k in range(4):
                tier = poly((x - 2 - k * 1.3, y + 5 + k * 5), (x + 0.5, y - 1 + k * 4.5), (x + 3 + k * 1.3, y + 5 + k * 5))
                img[tier] = False
                img[tier & ~shift(tier, 1, 0) & (YY < 69)] = True
        # The lake holds the same stars, drawn out by the ripples.
        img[lake] = False
        for y in range(69, H):
            src = round(68 - (y - 68) * 1.5)
            if src >= 0:
                row = np.roll(sky[src], round(1.3 * math.sin(y * 0.9 + t)))
                row = (row | np.roll(row, 1) | np.roll(row, -1)) if y % 2 else np.zeros(W, bool)
                img[y] = np.where(lake[y], row, img[y])
        ripple = lake & (np.sin(YY * 1.9 + np.sin(XX / 6 + t) * 1.5) > 0.93) & (np.sin(XX * 0.31 + YY) > 0)
        img[ripple] = True
        img[(YY == 69) & lake] = True
        img[grow(shore)] = False
        img[shore] = dither(np.full((H, W), 0.14))[shore]
        img[shore & ~shift(shore, 0, 1)] = True
        for i, (x, y, rows) in enumerate(folk):
            body = np.zeros((H, W), bool)
            lift = 1 if rows is pose_up and (f + i * 3) % 16 < 8 else 0
            sprite(body, rows, x, y + 4 - lift)
            img[grow(grow(body))] = False
            img[body] = True
        frames.append(img)
    return frames


@scene(200)
def lothlorien():
    """Mallorn trees, with lamps on the flets of Caras Galadhon."""
    n = 16
    trunks = [(52, 13, 0.75), (30, 6, 0.45), (41, 4, 0.3), (12, 17, 1.0)]
    crown = YY < 25 + 12 * noise(121, 7, 7) - 5 * np.cos((XX - 34) / 12)
    ground = YY > 106 + wave(XX, (1.5, 0.13, 0))
    leaf = noise(122, 2.8, 2.8)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.4 - np.hypot(XX - 33, (YY - 62) * 0.6) / 80 + 0.04 * math.sin(t), 0, 0.4))
        for cx, w, k in sorted(trunks, key=lambda a: a[2]):
            root = np.clip((YY - 92) / 16, 0, 1) ** 2 * w * 0.5
            top = np.clip((30 - YY) / 30, 0, 1) * w * 0.3
            d = (XX + 0.5 - cx) / (w / 2 + root + top)
            m = (np.abs(d) < 1) & (YY < 108)
            img[grow(m)] = False
            bark = np.sin(XX * 1.7 + 1.2 * np.sin(YY / 6)) > 0.84
            img[m] = (dither(np.clip(k * (0.75 - 0.75 * d), 0, 1)) & ~bark)[m]
            img[m & ~shift(m, 1, 0)] = True
        # A stair winds around the great tree.
        for k in range(44):
            a = k * 0.36
            x, y = 12 + 11 * math.cos(a), 104 - k * 1.55
            if math.sin(a) > -0.15:
                step = rect(x - 2, y, x + 2, y + 1)
                img[grow(step)] = False
                img[step] = True
        for cx, y, w in ((12, 37, 26), (52, 46, 24), (30, 60, 14), (52, 76, 20)):
            flet = rect(cx - w / 2, y, cx + w / 2 + 1, y + 2)
            house = poly((cx - w * 0.28, y), (cx - w * 0.28, y - 6), (cx + 0.5, y - 12), (cx + w * 0.28 + 1, y - 6), (cx + w * 0.28 + 1, y))
            img[grow(flet | house)] = False
            img[flet | outline(house)] = True
            door = ellipse(cx, y - 3, 1.7, 3.2) & (YY < y)
            img[door] = True
            for x in np.arange(cx - w / 2 + 1, cx + w / 2, 5):
                put(img, x, y + 2 + (1 if math.sin(t + x) > 0 else 0))
                put(img, x, y + 3 + (1 if math.sin(t + x) > 0 else 0))
        img[grow(crown)] = False
        img[crown] = dither(np.clip(0.2 + 1.1 * (leaf - 0.3), 0.1, 0.95))[crown]
        img[ground] = dither(np.full((H, W), 0.3))[ground]
        img[ground & ~shift(ground, 0, 1)] = True
        for i in range(12):
            r0 = random.Random(i + 6)
            x, y = r0.randrange(3, 65), r0.randrange(110, 119)
            img[rect(x - 1, y - 1, x + 2, y + 2)] = False
            star(img, x, y, 1 if (f + i * 3) % 16 < 10 else 0)
        # The Lady, and leaves of gold.
        lady = np.zeros((H, W), bool)
        sprite(lady, ["..#..", ".###.", ".###.", "..#..", ".###.", "#.#.#", ".###.", ".###.", ".###.", "#####", "#####", "#####"], 31, 97)
        img[ellipse(33, 102, 7, 9)] = False
        glow = np.hypot(XX - 33, (YY - 102) * 0.8)
        halo = (np.abs(glow - 6.2 - 0.6 * math.sin(t)) < 0.6) & ((XX + YY) % 2 == 0)
        img[halo] = True
        img[lady] = True
        for i in range(15):
            r0 = random.Random(i + 19)
            a = (r0.random() + q) % 1
            x, y = r0.uniform(0, W) + 5 * math.sin(a * 7 + i), 26 + a * 82
            for dx, dy in ((0, 0), (1, 0)) if (f + i) % 4 < 2 else ((0, 0), (1, 1)):
                img[rect(x + dx - 1, y + dy, x + dx + 2, y + dy + 1)] = False
            for dx, dy in ((0, 0), (1, 0)) if (f + i) % 4 < 2 else ((0, 0), (1, 1)):
                put(img, x + dx, y + dy)
        frames.append(img)
    return frames


@scene(160)
def ainulindale():
    """The Music of the Ainur: themes meet in the Void, and the world takes shape."""
    n = 20
    cx, cy = 33.5, 60
    d = np.hypot(XX - cx, YY - cy)
    a = np.arctan2(YY - cy, XX - cx)
    lands = noise(131, 5, 5) > 0.52
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # Rings of song, bent by three themes that turn at different speeds.
        bend = 1.5 * np.sin(5 * a + t) + 1.1 * np.sin(8 * a - 2 * t) + 0.7 * np.sin(3 * a + 3 * t)
        phase = (d + bend * np.clip((d - 14) / 14, 0, 1.4) - q * 9) / 9
        strength = np.clip(1.15 - d / 78, 0, 1)
        line = np.abs((phase % 1) - 0.5) < 0.07 + 0.05 * strength
        dotted = np.sin(a * 6 + 3 * np.floor(phase) + t) > -0.8
        img = line & dotted & (d > 17)
        img |= dither(np.clip(0.26 * np.sin(3 * a - t) * np.clip((d - 18) / 12, 0, 1), 0, 0.25)) & (d > 18) & ~grow(line)
        # The Ainur: a flame for each, in a circle.
        for k in range(12):
            b = k * math.tau / 12 + math.tau / 24
            r = 27 + 1.2 * math.sin(t + k * 1.7)
            x, y = cx + r * math.cos(b) * 1.0, cy + r * math.sin(b) * 1.55
            flame = ellipse(x, y + 1, 1.6, 2) | poly((x - 1.2, y + 0.5), (x + 0.5 + 0.8 * math.sin(2 * t + k), y - 4.5), (x + 2.2, y + 0.5))
            img[grow(grow(flame))] = False
            img[flame] = True
        # Arda in the middle, round and turning, with the Flame at its heart.
        globe = d < 12.5
        img[d < 16] = False
        z = np.sqrt(np.clip(12.5**2 - d**2, 0, None))
        lon = np.arctan2(XX - cx, z) / math.tau * 60
        shift_x = ((lon + q * 60) % 60) / 5
        lat = (YY - cy) / 5 + 3
        grid = np.random.default_rng(132).random((9, 12))
        gx0, gy0 = shift_x.astype(int) % 12, np.clip(lat.astype(int), 0, 7)
        fx, fy = shift_x - shift_x.astype(int), lat - lat.astype(int)
        height = (grid[gy0, gx0] * (1 - fx) + grid[gy0, (gx0 + 1) % 12] * fx) * (1 - fy)
        height += (grid[gy0 + 1, gx0] * (1 - fx) + grid[gy0 + 1, (gx0 + 1) % 12] * fx) * fy
        light = np.clip(0.75 - (XX - cx) / 22 - (YY - cy) / 34, 0, 1)
        img[globe] = dither(np.where(height > 0.5, light + 0.15, light * 0.3))[globe]
        img[(np.abs(d - 12.5) < 0.6)] = True
        halo = (np.abs(d - 15 - 0.5 * math.sin(t)) < 0.5) & (np.sin(a * 20 - 2 * t) > 0)
        img[halo] = True
        frames.append(img)
    return frames


@scene(200)
def argonath():
    """The Pillars of the Kings, and a small boat between them."""
    n = 20
    c = 33.5
    robe = pair((33, 34), (12, 36), (11, 46), (12.5, 60), (11, 80), (9, 98), (34, 100))
    torso = pair((30, 20), (15, 23), (12, 30), (12, 38), (34, 38))
    head = blob((c + 19, 8), (c + 23, 5.5), (c + 27, 8), (c + 27.5, 14), (c + 25, 20), (c + 21, 20), (c + 18.5, 15))
    beard = poly((c + 18.5, 15), (c + 27.5, 15), (c + 25, 26), (c + 22, 28), (c + 19.5, 25))
    crown = poly((c + 18, 9), (c + 17.5, 2), (c + 20, 5), (c + 23, 0), (c + 26, 5), (c + 28.5, 2), (c + 28, 9))
    arm = brush([(c + 15, 26), (c + 8.5, 27), (c + 6.5, 20)], 7, 5.5, 4) | brush([(c + 6.5, 20), (c + 6, 12)], 4.5, 4.5)
    hand = rect(38, 9, 43, 15) | rect(38, 6, 39, 10) | rect(40, 5, 41, 10) | rect(42, 6, 43, 10) | rect(36, 12, 38, 13)
    half_king = torso | robe | head | beard | crown | arm | hand
    king = (half_king & (XX > c)) | flip(half_king & (XX > c))
    folds = pen([(51, 42), (49, 70), (48, 96)], [(57, 40), (56, 66), (56, 98)], [(63, 40), (63, 98)], [(46, 48), (47, 60)], [(47, 37), (67, 39)], [(54, 24), (54, 35)], [(60, 24), (61, 36)])
    folds |= pen([(53, 11), (54, 11)], [(58, 11), (59, 11)], [(56, 12), (56, 15)], [(54, 17), (58, 17)], [(52, 9), (61, 9)])
    folds |= pen([(54, 20), (55, 25)], [(58, 20), (57, 25)])
    folds |= flip(folds)
    plinth = pair((34, 98), (7, 98), (5.5, 103), (5, 112), (34, 112))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # A pale evening sky in the gap, and cliffs behind the kings.
        img = dither(np.clip(0.62 - YY / 190 + 0.05 * np.sin(YY / 5), 0, 0.62))
        cliffs = np.abs(XX - c) > 13 + 3 * np.sin(YY / 9) + 2 * np.sin(YY / 3.3) - YY * 0.03
        img[grow(cliffs)] = False
        img[cliffs] = dither(0.08 + 0.18 * (noise(141, 3, 8) > 0.55))[cliffs]
        for i in range(3):
            x = 33 + 5 * math.sin(t + i * 2.1)
            y = 20 + i * 9 + 2 * math.cos(t + i)
            up = (f + i) % 4 < 2
            img[pen([(x - 3, y - up), (x - 1, y + 1 - up), (x, y + 1), (x + 1, y + 1 - up), (x + 3, y - up)])] = False
        for m in (king, plinth):
            img[grow(m)] = False
        light = np.where(XX < c, np.clip((XX + 6) / 26, 0.35, 1), np.clip(1.15 - (XX - 40) / 34, 0.3, 1))
        img[king] = dither(light)[king]
        img[outline(king)] = True
        img[folds & king] = False
        img[plinth] = dither(np.full((H, W), 0.5))[plinth]
        img[plinth & (YY < 100)] = True
        img[plinth & ((YY.astype(int) % 5 == 2) | ((XX.astype(int) + 4 * (YY.astype(int) // 5)) % 9 == 0)) & (YY > 100)] = False
        river = (YY > 111) | ((np.abs(XX - c) < 5 + (YY - 98) * 0.3) & (YY > 93))
        img[grow(river)] = False
        img[river] = (np.sin(YY * 1.7 + 0.5 * np.abs(XX - c) - 2 * t) > 0.45)[river]
        bob = round(0.6 * math.sin(2 * t))
        boat = np.zeros((H, W), bool)
        sprite(boat, ["...#...#...", "..###.###..", "...#...#...", "#.###.###.#", "###########", ".#########.", "..#######.."], 28, 103 + bob)
        img[grow(grow(boat))] = False
        img[boat] = True
        paddle = pen([(31, 107 + bob), (27 - (f % 4 < 2) * 2, 112 + bob)], [(37, 107 + bob), (41 + (f % 4 < 2) * 2, 112 + bob)])
        img[paddle] = True
        frames.append(img)
    return frames


@scene(170)
def earendil():
    """Vingilot sails the sky, with the Silmaril at its prow."""
    n = 16
    rng = random.Random(71)
    stars = [(rng.randrange(W), rng.randrange(0, 106), rng.random(), rng.choice([0, 0, 0, 1])) for _ in range(54)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        bob = 1.6 * math.sin(t)
        img = np.zeros((H, W), bool)
        band = np.exp(-(((XX * 0.9 - YY + 36) / 15) ** 2))
        img |= dither(np.clip(band * 0.5 * (0.3 + noise(142, 5, 5)), 0, 0.5))
        for x, y, p, size in stars:
            if math.sin(t + p * 60) > -0.75:
                img[rect(x - 1, y - 1, x + 2, y + 2)] = False
                star(img, x, y, size)

        # The light of the Silmaril.
        sx, sy = 13, 46 + bob
        d = np.hypot(XX - sx, YY - sy)
        a = np.arctan2(YY - sy, XX - sx)
        pulse = 1 + 0.12 * math.sin(2 * t)
        halo = np.clip(0.95 * pulse - d / 24 + 0.12 * np.sin(a * 8 + t), 0, 1)
        img |= dither(halo)

        # Ship: a swan's neck at the prow, a high stern, two sails.
        y = 74 + bob
        hull = blob((12, y - 8), (17, y + 2), (26, y + 7), (42, y + 8), (54, y + 3), (62, y - 9), (58, y - 2), (48, y - 1), (30, y), (20, y - 1))
        neck = brush([(16, y), (10, y - 8), (12, y - 17), (17, y - 20), (19, y - 17)], 6, 4, 3, 3, 2) | poly((18, y - 19), (24, y - 16), (18, y - 15))
        mast = pen([(34, y), (34, y - 58)], [(49, y), (49, y - 40)])
        puff = 1.5 * math.sin(t + 1)
        sail = poly(*spline([(35, y - 57), (29 - puff, y - 42), (21 - puff, y - 25), (19, y - 9)]), *spline([(19, y - 9), (28, y - 11), (34, y - 9)]))
        sail2 = poly(*spline([(36, y - 54), (50 - puff, y - 34), (46, y - 9)]), (36, y - 9))
        sail3 = poly((50, y - 38), *spline([(50, y - 38), (60 - puff, y - 24), (58, y - 9)]), (50, y - 8))
        ship = hull | neck | mast | sail | sail2 | sail3
        img[grow(grow(ship))] = False
        img[mast] = True
        for m, tone in ((sail, 1.0), (sail2, 0.8), (sail3, 0.62)):
            img[m] = dither(np.clip(tone + 0.12 * np.sin((XX + YY * 0.4) / 2.6 + t), 0, 1))[m]
            img[outline(m)] = True
        img[sail & (np.abs(np.hypot(XX - 28, YY - y + 24) - 3.6) < 0.7)] = False
        img[hull | neck] = True
        img[hull & (np.abs(YY - (y + 2 + ((XX - 37) / 25) ** 2 * -5)) < 0.6)] = False
        for x in range(24, 56, 5):
            put(img, x, y + 4 - ((x - 37) / 25) ** 2 * 5, False)
        put(img, 17, y - 18, False)
        for k in range(8):
            yy = y - 60 + 1.2 * math.sin(k * 0.9 - 2 * t) * k / 7
            put(img, 35 + k, yy), put(img, 35 + k, yy + 1)

        # The star itself, over everything.
        img[ellipse(sx, sy, 4.5, 4.5)] = False
        img[ellipse(sx, sy, 2.4, 2.4)] = True
        reach = 11 + 2 * math.sin(2 * t)
        for k in range(1, int(reach)):
            for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                put(img, sx + dx, sy + dy)
            if k < reach * 0.55:
                for dx, dy in ((k, k), (-k, k), (k, -k), (-k, -k)):
                    put(img, sx + dx, sy + dy)

        # A sea of cloud, with a wake of light.
        for k, (base, speed) in enumerate(((90, 1), (98, 1), (107, 2))):
            period = 68 / (2 + k % 2)
            crest = base + 3 * np.abs(np.sin((XX + speed * q * period) / period * math.pi)) * -1 + bob * 0.3
            cloud = YY > crest
            img[grow(cloud)] = False
            img[cloud] = dither(np.clip(0.75 - (YY - crest) / 12 - k * 0.12, 0.06, 1))[cloud]
            img[cloud & ~shift(cloud, 0, 1)] = True
        frames.append(img)
    return frames


@scene(160)
def nazgul():
    """The Witch-king on his fell beast, over Minas Morgul."""
    n = 16
    tower = mirrored((0, 76), (5, 78), (4, 81), (3.4, 90), (4.4, 104), (6, 121), (0, 121), cx=33)
    wall = rect(10, 104, 58, 121) & (YY > 104 + (XX.astype(int) % 4 < 2) * 2)
    for x in (12, 52):
        wall |= rect(x, 96, x + 5, 121) | poly((x - 1, 96), (x + 2.5, 88), (x + 6, 96))
    cliffs = (np.abs(XX - 33) > 22 + 5 * np.sin(YY / 11) - (YY - 78) * 0.13) & (YY > 62 + 10 * np.sin(XX / 5) * 0.3)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        flap = math.cos(t + 0.5 * math.sin(t))
        # Corpse-light rises from the city.
        glow = np.clip(0.82 - np.hypot((XX - 33) * 0.9, (YY - 96) * 0.6) / 48 + 0.2 * (noise(152, 8, 8, 32 * q, rows=4) - 0.5), 0.0, 0.8)
        moon = np.hypot(XX - 33, YY - 34)
        img = dither(np.maximum(glow, np.clip(0.62 - (moon - 25) / 34, 0, 0.5) * (moon > 25)))
        img[moon < 25] = True
        for cy, cx, rx, d in ((54, 44, 18, -2), (57, 22, 12, 2)):
            cloud = ellipse(cx + d * math.sin(t), cy, rx, 1.7)
            img[cloud] = dither(np.full((H, W), 0.3))[cloud]
        img[grow(cliffs)] = False
        img[cliffs] = dither(0.16 * (noise(153, 3, 7) > 0.5) + 0.0)[cliffs]
        img[cliffs & ~shift(cliffs, 0, 1)] = True
        img[grow(tower | wall)] = False
        for y in range(82, 118, 5):
            lit = (f + y) % 16 > 2
            for x in (31, 34):
                img[rect(x, y, x + 1, y + 2)] = lit
        img[(tower | wall) & ~shift(tower | wall, 1, 0) & (YY.astype(int) % 2 == 0)] = True
        img[rect(30, 110, 37, 121) | ellipse(33, 110, 3.4, 3)] = True
        for x in range(31, 37, 2):
            img[rect(x, 112, x + 1, 121)] = False

        y = 37 + 2.4 * flap
        body, _, near, ribs = flying_dragon(36, y, 0.15 + 0.85 * flap, 1.02)
        rider = poly((27, y + 1), (28, y - 7), (30, y - 12), (33, y - 12), (35, y - 7), (39, y - 1), (44 + 2 * math.sin(2 * t), y - 3), (40, y + 3))
        rider |= poly((29, y - 11), (29, y - 17), (30.5, y - 14.5), (32, y - 18), (33, y - 14.5), (34.5, y - 17), (34.5, y - 11))
        mace = pen([(28, y - 6), (23, y - 10), (21, y - 16)]) | ellipse(20.5, y - 17, 1.8, 1.8)
        beast = body | near
        edge = grow(beast) & ~beast & (moon >= 25)
        img[edge] = True
        img[beast] = False
        img[ribs & near & ((XX + YY) % 2 == 0)] = True
        img[grow(rider | mace)] = True
        img[rider | mace] = False
        put(img, 30, y - 10), put(img, 32, y - 10)
        frames.append(img)
    return frames


@scene(180)
def iron_throne():
    n = 16
    c = 33.5
    rng = random.Random(81)
    # Blades fan out behind the seat, the longest in the middle.
    blades = []
    for layer, (count, r0, r1, spread) in enumerate(((23, 40, 58, 1.35), (17, 30, 46, 1.15), (11, 20, 34, 0.95))):
        for k in range(count):
            u = (k / (count - 1)) * 2 - 1
            angle = u * spread
            reach = r1 - (r1 - r0) * abs(u) ** 1.4 + rng.uniform(-4, 3)
            blades.append((layer, angle, reach, rng.random() < 0.35, u))
    back = mirrored((0, 44), (10, 46), (12, 58), (12, 84), (0, 84))
    seat = mirrored((0, 80), (15, 80), (16, 88), (0, 88))
    arms = pair((11, 70), (19, 68), (20, 73), (18, 90), (12, 90))
    steps = [(22, 92), (26, 98), (30, 104), (36, 110)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        # A tall window behind, and torches at the sides.
        glass = (np.abs(XX - c) < 17) & (YY > 2 + (np.abs(XX - c) / 17) ** 2 * 14) & (YY < 70)
        img[glass] = dither(np.clip(0.5 - YY / 150, 0, 1))[glass]
        img[glass & ((np.abs(XX - c) % 8 < 1) | (YY.astype(int) % 12 == 0))] = False
        img[outline(glass)] = True
        for tx in (5, 62):
            post = rect(tx, 62, tx + 1, 110) | rect(tx - 2, 60, tx + 3, 62)
            glow = np.hypot(XX - tx, YY - 54)
            img |= dither(np.clip(0.7 + 0.08 * math.sin(3 * t + tx) - glow / 20, 0, 1))
            sway = math.sin(2 * t + tx)
            fl = poly((tx - 2.4, 59), (tx - 1.5, 54), (tx + 0.5 + sway, 47), (tx + 2.6, 54), (tx + 3.4, 59))
            img[grow(fl | post)] = False
            img[fl | post] = True

        sweep = -1.5 + 3.4 * ((q * 1.0) % 1)
        for layer, angle, reach, hilt, u in blades:
            x0, y0 = c + 0.5 + 4 * math.sin(angle), 84
            x1, y1 = x0 + math.sin(angle) * reach * 0.72, y0 - math.cos(angle) * reach - 16 * (1 - abs(u)) * (layer < 2)
            w = 1.5
            nx, ny = math.cos(angle) * w, math.sin(angle) * w
            blade = poly((x0 - nx, y0 - ny), (x1 - nx, y1 - ny + 4), (x1, y1), (x1 + nx, y1 + ny + 4), (x0 + nx, y0 + ny))
            img[grow(blade)] = False
            bright = abs(u - sweep) < 0.35
            img[blade] = (dither(np.full((H, W), 0.85 if bright else 0.3 + layer * 0.12)) | (XX < (x0 + x1) / 2 - 2 + (YY - (y0 + y1) / 2) * (x1 - x0) / (y1 - y0 - 0.01) + 1.4))[blade]
            if hilt:
                hx, hy = x1 * 0.82 + x0 * 0.18, y1 * 0.82 + y0 * 0.18
                guard = pen([(hx - 2.5 * math.cos(angle), hy - 2.5 * math.sin(angle)), (hx + 2.5 * math.cos(angle), hy + 2.5 * math.sin(angle))])
                img[grow(guard) & blade] = False
                img[guard] = True
        for m, tone in ((back, 0.25), (arms, 0.5), (seat, 0.8)):
            img[grow(m)] = False
            img[m] = dither(np.full((H, W), tone))[m]
            img[outline(m)] = True
        for x in range(23, 46, 3):
            img[rect(x, 49 + abs(x - 34) // 3, x + 1, 80) & back] = True
        for side in (-1, 1):
            for k in range(4):
                x = c + 0.5 + side * (13 + k * 2)
                point = poly((x - 1, 70), (x, 61 + k * 1.5), (x + 1.3, 70))
                img[grow(point)] = False
                img[point] = True
        for half, y in steps:
            m = (np.abs(XX - c) < half) & (YY >= y) & (YY < y + 6)
            img[grow(m)] = False
            img[m & (YY < y + 2)] = True
            img[m & (YY >= y + 2)] = dither(np.clip(0.6 - np.abs(XX - c) / 60, 0, 1))[m & (YY >= y + 2)]
        img[YY > 116] = dither(np.full((H, W), 0.15))[YY > 116]
        frames.append(img)
    return frames


@scene(190)
def kings_landing():
    """The Red Keep on Aegon's hill, over the city and Blackwater Bay."""
    n = 20
    rng = random.Random(91)
    hill = poly((10, 80), (18, 66), (28, 58), (44, 57), (56, 62), (68, 58), (68, 92), (0, 92), (0, 84))
    keeps = [(26, 60, 6, 22, 7), (62, 62, 6, 20, 7), (52, 62, 5, 27, 8), (35, 60, 6, 31, 9), (44, 60, 9, 25, 9), (20, 68, 5, 15, 6)]
    houses = []
    for y, start in ((77, 16), (85, -4)):
        x = start
        while x < W:
            w = rng.choice([9, 10, 12])
            houses.append((x, y + rng.randrange(0, 3), w, rng.random()))
            x += w + 1
    dome = ellipse(9, 72, 7, 7.5) & (YY < 73)
    wall = (YY >= 92 - (XX.astype(int) % 4 < 2)) & (YY < 99)
    gulls = [(12, 22, 0), (22, 30, 2), (54, 16, 1)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # The sun goes down beside the keep.
        d = np.hypot(XX - 15, YY - 40)
        img = dither(np.clip(0.72 - d / 62, 0.06, 0.8))
        img[d < 10] = True
        for cy, cx, rx, v in ((30, 10, 15, 2), (44, 22, 17, -2), (13, 44, 19, 2), (52, 4, 12, 1)):
            cl = ellipse(cx + v * math.sin(t), cy, rx, 1.5) | ellipse(cx + 4 + v * math.sin(t), cy - 1.4, rx * 0.5, 1.4)
            img[cl] = False
        for x, y, p in gulls:
            x2, y2 = x + 4 * math.sin(t + p), y + 2 * math.cos(t + p)
            up = (f + p) % 4 < 2
            g = pen([(x2 - 3, y2 - up), (x2 - 1, y2 + 1 - up), (x2, y2 + 1), (x2 + 1, y2 + 1 - up), (x2 + 3, y2 - up)])
            img[grow(g)] = d[int(y2), int(x2)] >= 0
            img[g] = False
        img[grow(hill)] = False
        img[hill] = dither(np.where(XX < 30 + 4 * np.sin(YY / 3), 0.5, 0.15))[hill]
        for x, base, w, body, roof in keeps:
            m, top = spire(x, base, w, body, roof)
            img[grow(m)] = False
            img[m] = dither(np.where(XX <= x, 1.0, 0.3))[m]
            img[outline(m)] = True
            img[rect(x - w / 2 - 1, base - body, x + w / 2 + 2, base - body + 1)] = False
            for y in range(base - body + 5, base - 2, 7):
                img[rect(x + 1, y, x + 2, y + 3)] = (f + x + y) % 10 > 1
                img[rect(x - 2, y, x - 1, y + 3)] = False
        curtain = rect(16, 58, 68, 68) & (YY >= 59 - (XX.astype(int) % 4 < 2))
        img[grow(curtain)] = False
        img[curtain] = dither(np.clip(1.05 - XX / 70, 0.3, 1))[curtain]
        img[curtain & (XX.astype(int) % 9 == 4) & (YY > 61) & (YY < 65)] = False
        for k in range(9):
            y = 18 + 1.3 * math.sin(k * 0.8 - 2 * t) * k / 8
            put(img, 36 + k, y), put(img, 36 + k, y + 1), put(img, 36 + k, y + 2, k < 6)
        img[grow(dome)] = False
        img[dome] = dither(np.clip(1.1 - (XX - 3) / 12, 0.2, 1))[dome]
        img[rect(9, 61, 10, 65)] = True
        for x, y, w, p in houses:
            roof = poly((x - 0.5, y), (x + w / 2, y - 4 - w * 0.3), (x + w + 0.5, y))
            body = rect(x, y, x + w, y + 10)
            img[grow(roof | body)] = False
            img[roof] = (XX < x + w / 2 + 1)[roof]
            img[outline(roof)] = True
            img[body] = False
            for k in range(2, w - 1, 4):
                img[rect(x + k, y + 2, x + k + 1, y + 4)] = (f + int(p * 40) + k * 3) % 20 > 3
        img[grow(wall)] = False
        img[wall] = True
        img[wall & (YY > 94) & (XX.astype(int) % 11 == 5)] = False
        water = YY >= 100
        img[water] = (np.sin(YY * 1.9 + 1.3 * np.sin(XX / 7 + t)) > 0.75)[water]
        streak = water & (np.abs(XX - 15) < 4 + (YY - 100) * 0.35) & (YY.astype(int) % 2 == 0)
        img[streak] = (np.sin(XX * 0.9 + YY * 2 - 2 * t) > -0.4)[streak]
        x = round(-20 + q * 90)
        bob = round(0.7 * math.sin(2 * t))
        y = 110 + bob
        ship = poly((x, y), (x + 19, y), (x + 22, y - 3), (x + 17, y + 5), (x + 3, y + 5)) | rect(x + 10, y - 18, x + 11, y)
        canvas = poly(*spline([(x + 4, y - 16), (x + 7, y - 9), (x + 4, y - 3)]), (x + 17, y - 3), *spline([(x + 17, y - 3), (x + 20, y - 9), (x + 17, y - 16)]))
        oars = np.zeros((H, W), bool)
        for k in range(5):
            oars |= pen([(x + 5 + k * 3, y + 4), (x + 3 + k * 3 + 2 * math.sin(3 * t), y + 8)])
        img[grow(grow(ship | canvas))] = False
        img[ship | canvas | oars] = True
        img[canvas & (np.abs(np.hypot(XX - x - 11, YY - y + 9.5) - 3) < 0.7)] = False
        frames.append(img)
    return frames


@scene(150)
def fremen_rider():
    """A Fremen rides the maker across the open desert."""
    n = 16
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        sway = 1.6 * math.sin(t)
        sun = np.hypot(XX - 52, YY - 18)
        img = dither(np.clip(0.28 + 0.5 * np.exp(-((sun / 20) ** 2)) + YY / 500, 0, 1))
        img[sun < 9] = True
        # Far dunes slide past.
        for base, amp, tone, turns in ((66, 3, 0.5, 1), (78, 4, 0.7, 1)):
            period = 34 if turns == 1 else 17
            x = XX + q * period * turns
            top = base + amp * np.sin(x / period * math.tau) * 0.7 + amp * 0.4 * np.sin(x / period * 2 * math.tau + 1)
            dune = YY >= top
            img[grow(dune)] = False
            lee = np.cos(x / period * math.tau) > 0
            img[dune] = dither(np.where(lee, tone, tone * 0.4))[dune]
            img[dune & ~shift(dune, 0, 1)] = True

        # The worm: the head rises at the left, the back runs off to the right.
        pts = [(80, 108), (62, 92 + sway * 0.4), (46, 78 + sway * 0.7), (30, 64 + sway), (17, 57 + sway)]
        widths = (44, 42, 38, 34, 29)
        worm = brush(pts, *widths)
        curve = spline(pts)
        cxs, cys = np.array([p[0] for p in curve]), np.array([p[1] for p in curve])
        near = np.argmin((XX[..., None] - cxs) ** 2 + (YY[..., None] - cys) ** 2, axis=-1)
        tx, ty = np.gradient(cxs)[near], np.gradient(cys)[near]
        norm = np.hypot(tx, ty) + 1e-6
        across = ((XX - cxs[near]) * ty - (YY - cys[near]) * tx) / norm / 19
        along = np.cumsum(np.hypot(np.gradient(cxs), np.gradient(cys)))[near] - 5 * across**2
        img[grow(worm)] = False
        rings = (along % 7) < 1.5
        top_side = np.clip(0.55 + 0.75 * -across * np.sign(-tx), 0, 1)
        top_side = np.clip(0.55 - 0.6 * ((YY - cys[near]) / 18), 0.04, 1)
        img[worm] = (dither(top_side) & ~rings)[worm]
        img[outline(worm)] = True
        # The mouth, half turned away.
        mx, my = 11, 57 + sway
        lip = np.hypot((XX - mx) / 9.5, (YY - my) / 15)
        ang = np.arctan2((YY - my) / 15, (XX - mx) / 9.5)
        img[lip < 1.1] = False
        img[lip < 1] = True
        img[lip < 0.8] = False
        for r0, r1, count in ((0.8, 0.5, 18), (0.48, 0.24, 12)):
            saw = np.abs(((ang / math.tau * count) % 1) - 0.5) * 2
            img[(lip < r0) & (lip > r0 - (r0 - r1) * (1 - saw))] = True

        # The rider stands on the first ring, with a line to each hook.
        rx, ry = 37, 50 + sway * 0.85
        cape = 2 * math.sin(2 * t)
        rider = ellipse(rx, ry - 22, 2.4, 2.8) | poly((rx - 3, ry - 18.5), (rx + 4, ry - 18.5), (rx + 3, ry - 8), (rx - 2, ry - 8))
        rider |= poly((rx - 2, ry - 9), (rx + 1, ry - 9), (rx - 2.5, ry + 2), (rx - 5.5, ry + 2)) | poly((rx, ry - 9), (rx + 3.5, ry - 9), (rx + 6, ry + 3), (rx + 3, ry + 3))
        rider |= poly((rx + 1, ry - 19), (rx + 5, ry - 18), (rx + 15, ry - 13 + cape), (rx + 17, ry - 7 - cape), (rx + 10, ry - 8 + cape), (rx + 3, ry - 5))
        rider |= brush([(rx - 2, ry - 17), (rx - 7, ry - 14), (rx - 10, ry - 16)], 2.6, 1.8) | brush([(rx - 1, ry - 15), (rx - 6, ry - 10), (rx - 9, ry - 11)], 2.6, 1.8)
        lines = pen([(rx - 10, ry - 16), (21, 43 + sway)], [(rx - 9, ry - 11), (27, 47 + sway)])
        img[grow(grow(rider)) | grow(lines)] = True
        img[rider | lines] = False

        # Sand breaks over the flanks like surf.
        near_top = 103 + 3 * np.sin((XX + q * 34) / 34 * math.tau) + 0.02 * XX
        spray = fire(163, q, 112, 34) - 0.5 - np.clip((30 - XX) / 40, 0, 1)
        dust = (YY > 74) & (spray > 0)
        img[dust] = dither(np.clip(spray * 2.6, 0, 1))[dust]
        for i in range(40):
            r0 = random.Random(i + 15)
            a = (r0.random() + q * r0.choice([1, 2])) % 1
            x = 24 + r0.uniform(0, 34) + 26 * a
            y = 100 - r0.uniform(6, 22) * 4 * a * (1 - a)
            put(img, x, y, i % 3 > 0)
        sand = YY >= near_top
        img[grow(sand)] = False
        img[sand] = True
        img[sand & (np.sin(YY * 1.2 + 1.5 * np.sin((XX + q * 34) / 34 * math.tau) + 0.4) > 0.72)] = False
        frames.append(img)
    return frames


@scene(200)
def god_emperor():
    """Leto II: the face of a man in the cowl of a worm."""
    n = 16
    c = 33.5
    body = mirrored((0, 8), (12, 10), (20, 18), (24, 32), (25, 48), (27, 66), (31, 86), (36, 106), (36, 121), (0, 121))
    cowl = mirrored((0, 18), (9, 19), (14.5, 25), (16, 36), (14, 47), (9, 55), (0, 58))
    face = mirrored((0, 25), (6, 26), (9, 31), (9.4, 38), (7.5, 45), (4.5, 51), (0, 53.5))
    d = np.abs(XX - c)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        breath = math.sin(t)
        img = np.zeros((H, W), bool)
        # Rays, as on an idol in its shrine.
        a = np.arctan2(YY - 38, XX - c)
        r = np.hypot(XX - c, YY - 38)
        ray = np.sin(a * 18) > 0.25
        img = dither(np.clip(np.where(ray, 0.62, 0.12) - r / 190 + 0.06 * math.sin(t), 0, 1))
        for x in (3, 63):
            col = rect(x - 3, 0, x + 5, H)
            img[grow(col)] = False
            img[col] = dither(np.clip(0.8 - np.abs(XX - x) / 6, 0.1, 1))[col]
        img[grow(grow(body))] = False
        # Ring upon ring of the great body.
        grow_y = (YY - 14) / (1 + 0.012 * breath)
        bow = grow_y - 6.5 * np.sqrt(np.clip(1 - (d / 37) ** 2, 0, 1))
        seam = (bow % 8) < 1.6
        tone = np.clip(1.0 - d / 33 + 0.12 * np.sin(bow / 8 * math.tau), 0.06, 1) * np.clip(1.2 - YY / 230, 0.5, 1)
        img[body] = (dither(tone) & ~seam)[body]
        img[outline(body)] = True

        # Folds of sandtrout skin frame the face.
        img[grow(cowl)] = False
        fold = np.abs(((np.hypot((XX - c) / 16, (YY - 38) / 20.5)) * 9) % 1 - 0.5) < 0.24
        img[cowl] = (fold & (np.hypot((XX - c) / 16, (YY - 38) / 20.5) > 0.6))[cowl]
        img[outline(cowl)] = True
        img[grow(face)] = False
        img[face] = dither(np.where(XX < c + 2, 1.0, 0.75))[face]
        dark = pair((2, 34.5), (4, 33), (7.4, 33.6), (7, 36.6), (3.4, 36.8)) | pair((1.6, 32.5), (4, 30.8), (8, 31.8), (4, 32.2))
        dark |= pen([(33, 37), (32, 42), (34, 43)]) | pen([(30, 47), (33, 46), (34, 46), (37, 47)]) | pen([(32, 49), (35, 49)])
        dark |= pair((6, 41), (8, 39), (6.6, 45), (4.6, 48))
        img[dark & face] = False
        # Eyes of the spice, blue within blue: here they burn.
        blink = f == 9
        for x in (29, 38):
            img[rect(x - 1, 34, x + 1, 36)] = not blink

        # Small arms, folded on the first segments.
        for side in (-1, 1):
            arm = brush([(c + 0.5 + side * 17, 60), (c + 0.5 + side * 20, 70), (c + 0.5 + side * 10, 75), (c + 0.5 + side * 2, 73 + 0.5 * breath)], 4.5, 4, 3.2, 3)
            img[grow(arm)] = False
            img[arm] = True
            for k in range(3):
                put(img, c + 0.5 + side * 4, 72 + k, False)
        # Petitioners before him, each with a light.
        floor = YY > 111
        img[floor & ~body] = dither(np.full((H, W), 0.3))[floor & ~body]
        for i, x in enumerate((6, 15, 47, 57)):
            man = np.zeros((H, W), bool)
            sprite(man, ["..#..", ".###.", "..#..", ".###.", "#####", "#####", "#####", "#####", "#####"], x, 109 + i % 2)
            img[grow(grow(man))] = False
            img[man] = True
            flicker = (f + i * 3) % 6 < 4
            put(img, x + (6 if i < 2 else -2), 110, flicker), put(img, x + (6 if i < 2 else -2), 111)
        frames.append(img)
    return frames


WITCHER_SIGNS = {  # triangles, as lines in a box of 10 x 10
    "aard": [[(5, 9), (0, 0), (10, 0), (5, 9)], [(2, 4), (8, 4)]],
    "igni": [[(5, 0), (0, 9), (10, 9), (5, 0)]],
    "yrden": [[(0, 0), (10, 0), (0, 9), (10, 9), (0, 0)]],
    "quen": [[(5, 9), (0, 0), (10, 0), (5, 9)]],
    "axii": [[(5, 0), (0, 9), (10, 9), (5, 0)], [(2, 5), (8, 5)]],
}


@scene(170)
def witcher():
    """The medallion of the Wolf hums, and the five signs light up in turn."""
    n = 20
    c = 33.5
    wolf = mirrored(
        (0, 37), (4, 35), (7, 31), (10, 23), (13, 28), (14, 36), (17, 43), (14, 45), (16, 51), (12, 52), (11.5, 58), (8, 59), (6.5, 66), (3, 71), (0, 71),
    )  # fmt: skip
    dark = pair((2.6, 47), (6, 43.5), (10.5, 42), (9, 46), (5.5, 48))
    dark |= pair((1.4, 39), (4, 41), (9, 40), (4.4, 43.5), (2, 46))
    dark |= pair((8.6, 33), (10, 28), (11.6, 34), (10, 38))
    dark |= mirrored((0, 58), (2.6, 57.6), (2.8, 60), (0, 62.5))
    dark |= pair((1.6, 64), (6, 60), (5.4, 65), (2.6, 69), (1.4, 68)) | pen([(47, 50), (43, 52)], [(45, 56), (42, 57)], [(20, 50), (24, 52)], [(22, 56), (25, 57)])
    teeth = pair((2.2, 64), (3.4, 62.4), (3.6, 66)) | pair((4.2, 62.4), (5.2, 61.4), (5, 64.4))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        r = np.hypot(XX - c, YY - 47)
        a = np.arctan2(YY - 47, XX - c)
        hum = math.sin(t)
        # Waves of magic spread from the medallion.
        waves = (np.abs(((r - 25 - q * 16) / 8) % 1 - 0.5) < 0.1) & (r > 27) & (r < 46) & (np.sin(a * 22 + r) > 0.1) & (YY > 4)
        img |= waves & (YY < 92)
        for side in (-1, 1):
            for k in range(8):
                x, y = c + 0.5 + side * (3 + k * 3.2), 19 - k * 3.1
                link = (np.abs(np.hypot((XX - x) / 2.1, (YY - y) / 1.6) - 1) < 0.35) if k % 2 else pen([(x - side * 1.6, y + 1.5), (x + side * 1.6, y - 1.5)])
                img[ellipse(x, y, 3, 2.6)] = False
                img[link] = True
        ring = np.hypot(XX - c, YY - 20)
        img[ring < 4.6] = False
        img[(ring < 3.8) & (ring > 2)] = True
        img[r < 26] = False
        img[(r < 25) & (r > 23)] = True
        img[(r <= 22) & (r > 20.6) & (np.sin(a * 40) > -0.2)] = True
        jitter = round(0.5 * math.sin(4 * t))
        head = shift(wolf, jitter, 0)
        back = (r < 20) & ~grow(head)
        img[back] = False
        img[grow(head)] = False
        img[head] = True
        img[shift(dark, jitter, 0) & head] = False
        img[shift(teeth, jitter, 0)] = True
        for x in (27, 40):
            img[rect(x + jitter - (hum > 0), 45, x + jitter + 1, 46)] = True

        lit = int(q * 5)
        for i, lines in enumerate(WITCHER_SIGNS.values()):
            x0, y0 = 2 + i * 13.4, 96 + (2 if i % 2 else 0) + (3 if i in (1, 3) else 0)
            sign = pen(*[[(x0 + x, y0 + y) for x, y in line] for line in lines])
            if i == lit:
                glow = np.hypot(XX - x0 - 5, YY - y0 - 4.5)
                img |= dither(np.clip(0.8 - glow / 15, 0, 0.6))
                img[grow(grow(sign))] = False
                img[grow(sign) & ~sign] = False
                img[sign | (shift(sign, 1, 0))] = True
            else:
                img[sign] = True
        frames.append(img)
    return frames


@scene(200)
def kaer_morhen():
    """The keep of the Wolf School, under the northern lights."""
    n = 16
    rng = random.Random(101)
    stars = [(rng.randrange(W), rng.randrange(0, 46), rng.random()) for _ in range(20)]
    far = poly((0, 62), (8, 44), (15, 52), (25, 34), (33, 46), (42, 30), (52, 46), (59, 38), (68, 52), (68, 100), (0, 100))
    rock = poly((0, 121), (0, 104), (8, 99), (12, 88), (20, 84), (50, 82), (56, 88), (61, 98), (68, 102), (68, 121))
    parts = [
        poly((14, 88), (14, 64), (15, 60), (17, 63), (19, 58), (21, 61), (22, 66), (22, 88)),
        poly((44, 86), (44, 52), (46, 48), (47, 51), (50, 46), (52, 50), (53, 55), (53, 88)),
        poly((24, 86), (24, 46), (26, 46), (26, 43), (28, 43), (28, 46), (31, 46), (31, 43), (33, 43), (33, 46), (36, 46), (36, 43), (38, 43), (38, 47), (38, 86)),
        poly((18, 92), (18, 74), (22, 72), (27, 75), (34, 73), (41, 76), (48, 73), (54, 76), (55, 94), (18, 94)),
    ]
    pines = [(4, 88, 12), (10, 94, 14), (60, 90, 13), (65, 84, 14), (54, 98, 12), (17, 101, 11)]
    trail = (np.abs(XX - 34 - 9 * np.sin((YY - 92) / 6)) < 1.2 + (YY - 92) * 0.09) & (YY > 93)
    flakes = [(rng.uniform(0, W), rng.uniform(0, H), rng.choice([1, 1, 2]), rng.uniform(0, 6)) for _ in range(26)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        # Curtains of light hang from a line that sways.
        light = np.zeros((H, W))
        for k, (y0, amp, reach) in enumerate(((30, 6, 24), (18, 5, 16))):
            hem = y0 + amp * np.sin(XX / 10 + t + k * 2) + 2.5 * np.sin(XX / 4.3 - t + k)
            up = (hem - YY) / reach
            fold = 0.72 + 0.28 * np.sin(XX / 2.1 + 3 * np.sin(XX / 10 + t + k * 2))
            light = np.maximum(light, np.where(up > 0, np.clip(0.9 - up, 0, 1) * fold, np.clip(1 + up * 9, 0, 1) * 0.5))
        img |= dither(np.clip(light, 0, 0.85))
        for x, y, p in stars:
            if light[y, x] < 0.05 and math.sin(t + p * 50) > -0.7:
                put(img, x, y)
        img[grow(far)] = False
        img[far] = False
        snow = far & ~shift(far, 0, 4)
        img[snow & ((XX + YY) % 5 != 0)] = True
        for i, m in enumerate(parts):
            img[grow(m)] = False
            x0 = np.flatnonzero(m.any(0))[0]
            w = np.flatnonzero(m.any(0))[-1] - x0
            img[m] = dither(np.where(XX - x0 < w * 0.5, 1.0, 0.45))[m]
            stone = m & ((YY.astype(int) % 6 == 0) & (np.sin(XX * 0.9 + YY) > 0.4))
            img[stone] = False
            img[outline(m)] = True
        for x, y in ((30, 53), (34, 60), (29, 67), (48, 58), (49, 68), (18, 70)):
            img[rect(x - 1, y - 1, x + 3, y + 4)] = False
            img[rect(x, y, x + 2, y + 3)] = (f + x) % 9 > 1
        gate = rect(31, 84, 39, 95) | ellipse(34.5, 84, 3.8, 3.8)
        img[grow(gate)] = False
        img[gate] = dither(np.full((H, W), 0.6 + 0.15 * math.sin(2 * t)))[gate]
        for x in range(32, 39, 2):
            img[rect(x, 80, x + 1, 90) & gate] = False
        img[grow(rock) & (YY > 94)] = False
        ledge = rock & ((YY > 94) | (XX < 18) | (XX > 55))
        img[ledge] = dither(np.clip(0.5 * (noise(171, 4, 4) > 0.52) + 0.1, 0, 1))[ledge]
        img[ledge & ~shift(ledge, 0, 2)] = True
        img[grow(trail)] = False
        img[trail] = True
        for x, y, h in pines:
            for k in range(4):
                w = 1.5 + k * 1.2
                tier = poly((x - w, y + (k + 1) * h / 3.4), (x + 0.5, y + k * h / 4.4 - 2), (x + w + 1, y + (k + 1) * h / 3.4))
                img[grow(tier)] = False
                img[tier & ((XX <= x - 0.5) | ~shift(tier, 0, 1))] = True
        # A witcher leads his horse up the trail.
        u = 2 * q if q < 0.5 else 2 - 2 * q
        man = np.zeros((H, W), bool)
        rows = ["......#.#.", ".#...####.", "###..###..", ".#######..", "########..", "#.######..", "...#..#...", "...#..#..."]
        walk = rows[:6] + (["...#..#...", "...#..#..."] if f % 2 else ["..#...##..", "..#....#.."])
        sprite(man, walk if q < 0.5 else [r[::-1] for r in walk], round(24 + 10 * u), 108)
        img[grow(man)] = False
        img[man] = True
        for x, y, speed, p in flakes:
            yy = (y + speed * q * H) % H
            xx = (x + 1.5 * math.sin(t + p)) % W
            put(img, xx, yy)
        frames.append(img)
    return frames


@scene(170)
def cintra():
    """The night Cintra fell, under the Great Sun of Nilfgaard."""
    n = 16
    towers = [(10, 88, 6, 24, 9), (57, 88, 6, 26, 10), (20, 86, 6, 34, 11), (47, 86, 6, 31, 11), (33, 84, 10, 44, 15)]
    halls = rect(6, 72, 62, 92) | ellipse(27, 72, 4, 5) | ellipse(40.5, 72, 4, 5)
    wall = (YY >= 88 - 2 * (XX.astype(int) % 5 < 3)) & (YY < 101)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        smoke = noise(181, 8, 9, 36 * q, rows=4)
        # The sun of the Empire stands behind the keep, with its sharp rays.
        a = np.arctan2(YY - 38, XX - 33.5)
        d = np.hypot(XX - 33.5, YY - 38)
        points = np.abs(((a / math.tau * 16 + 0.5) % 1) - 0.5) * 2
        reach = 27 + 11 * (1 - points * 1.9).clip(0) + 0.8 * math.sin(t)
        img = dither(np.clip(0.1 + YY / 300 + 0.4 * (smoke - 0.5), 0, 0.5))
        img[(d < reach + 2) & (d > 24)] = False
        img[(d < reach) & (d > 27.5)] = True
        img[d < 26] = dither(np.clip(0.8 - d / 130, 0, 1))[d < 26]
        img[(d < 27.5) & (d > 25)] = False
        blaze = np.clip((fire(183, q, 92, 46) - 0.5) * 2.2, 0, 1)
        flames = dither(blaze) & (YY > 40) & (d > 25)
        img |= flames

        for x, base, w, body, roof in towers:
            m, top = spire(x, base, w, body, roof)
            img[grow(m)] = False
            img[m & ~top] = False
            img[m & ~shift(m, 1, 0) & (d > 26)] = True
            img[rect(x - w / 2 - 1, base - body, x + w / 2 + 2, base - body + 1)] = False
            for y in range(base - body + 5, 74, 8):
                img[rect(x - 1, y - 1, x + 2, y + 4)] = False
                img[rect(x, y, x + 1, y + 3)] = (f + x + y) % 7 > 1
        img[grow(halls) & (YY > 64)] = False
        img[halls] = False
        img[halls & ~shift(halls, 0, 1)] = True
        for x in range(9, 62, 6):
            img[rect(x, 78, x + 2, 84)] = (f + x) % 8 > 1
        # Fire at the roofs.
        for k, (x, y, r) in enumerate(((10, 60, 4), (47, 50, 4.5), (57, 60, 3.6), (26, 68, 4.5), (41, 68, 4))):
            sway = math.sin(2 * t + k * 1.8)
            fl = poly((x - r, y + 4), (x - r * 0.8, y - 1), (x - r * 0.2 + sway, y - 5 - sway), (x + 1 - sway, y - 11 - 2 * sway), (x + r * 0.7, y - 3 + sway), (x + r + 1, y + 4))
            img[grow(fl)] = False
            img[fl] = True
            heart = poly((x - r * 0.4, y + 4), (x + 0.5, y - 3 + sway), (x + r * 0.5, y + 4))
            img[heart] = dither(np.full((H, W), 0.5))[heart]
        # The lions still fly from the keep.
        for k in range(12):
            y = 21 + 1.6 * math.sin(k * 0.7 - 2 * t) * k / 11
            img[rect(34 + k, y - 1, 35 + k, y + 7)] = False
            img[rect(34 + k, y, 35 + k, y + 6)] = True
        for k in (3, 8):
            y = 22 + 1.6 * math.sin(k * 0.7 - 2 * t) * k / 11
            put(img, 34 + k, y + 1, False), put(img, 35 + k, y + 2, False), put(img, 34 + k, y + 2, False), put(img, 34 + k, y + 3, False)
        img[grow(wall)] = False
        img[wall] = dither(np.clip(0.95 - XX / 90, 0.3, 1))[wall]
        img[wall & ~shift(wall, 0, 1)] = True
        img[wall & (YY > 92) & (YY.astype(int) % 4 == 0)] = False
        gate = rect(29, 92, 39, 101) | ellipse(33.5, 92, 4.8, 4)
        img[grow(gate)] = False
        img[gate] = True

        # A black rider carries the child across the field.
        field = YY > 101
        img[field] = dither(np.full((H, W), 0.7))[field]
        img[(YY > 100) & (YY < 102)] = True
        gallop = [
            ["........##..", ".......####.", "......####..", "..##.######.", ".##########.", "##.#######..", "#..######...", "..##...##...", ".#.......##.", "#..........#"],
            ["........##..", ".......####.", "......####..", "#.##.######.", "###########.", "...#######..", "...######...", "....##.##...", "....#..#....", "...##...#..."],
        ]
        x = round(-14 + q * 84)
        rider = np.zeros((H, W), bool)
        sprite(rider, gallop[f % 2], x, 107 - (f % 2))
        sprite(rider, [".#.#.", ".###.", "####.", "####.", "####."], x + 3, 103 - (f % 2))
        cape = poly((x + 4, 105), (x - 5, 106 + 2 * math.sin(3 * t)), (x - 3, 110), (x + 5, 110))
        rider |= cape
        img[grow(grow(rider)) & (YY > 98)] = True
        img[rider] = False
        for i in range(12):
            r0 = random.Random(i + 35)
            b = (r0.random() + q * r0.choice([1, 2])) % 1
            put(img, r0.uniform(0, W) + 4 * math.sin(b * 6 + i), 86 - b * 80, i % 3 > 0)
        frames.append(img)
    return frames


@scene(130)
def sigil_baratheon():
    # The stag, front on, with a crown between its antlers.
    head = mirrored((0, 42), (6, 43), (9, 48), (9.5, 54), (7, 62), (5, 72), (4.6, 79), (2.5, 83), (0, 84))
    ears = pair((8, 49), (13, 45), (20, 45), (16, 51), (9.5, 54))
    antler = brush([(37.5, 45), (41, 37), (48, 31), (54, 22), (54, 9)], 4.2, 3.6, 3.2, 2.6, 1)
    antler |= brush([(41, 37), (40, 29), (43, 23)], 3, 2, 0.8) | brush([(47, 32), (46, 23), (48, 14)], 2.8, 2, 0.8)
    antler |= brush([(51, 28), (58, 25), (60, 18)], 2.8, 2, 0.8) | brush([(45, 34), (53, 36), (58, 33)], 2.6, 1.8, 0.8)
    neck = mirrored((5, 66), (10, 70), (15, 82), (17, 92), (9, 89), (5, 97), (0, 91), (0, 66))
    m = neck & ~grow(head)
    m &= ~(pen([(43, 76), (46, 88)], [(39, 84), (41, 92)], [(24, 76), (21, 88)], [(28, 84), (26, 92)]))
    m |= head | ears | antler | flip(antler)
    dark = pair((4.4, 54), (7.6, 52), (8, 55), (5.6, 56.6)) | pair((11, 48), (16.5, 46.8), (14, 49.6))
    dark |= pair((1.2, 77), (3.2, 75.8), (3.2, 78.4), (1.6, 79)) | pen([(32, 81), (35, 81)]) | pen([(30, 60), (31, 72)], [(37, 60), (36, 72)])
    m &= ~dark
    crown = poly((25, 41), (23, 29), (28, 35), (31, 26), (33.5, 22), (34.5, 22), (37, 26), (40, 35), (45, 29), (43, 41))
    m &= ~grow(crown)
    m |= crown
    m &= ~(rect(26, 38, 42, 39) | rect(33, 29, 35, 32))
    return banner(crop(m), n=12)


@scene(130)
def sigil_arryn():
    # The falcon rises to the crescent moon.
    moon = ellipse(33.5, 13, 15, 14.5) & ~ellipse(33.5, 7.5, 13, 11.5)
    wing = poly((37, 50), (42, 42), (50, 37), (58, 34), (59, 41), (57.5, 49), (55, 46.5), (55, 57), (51, 53), (50, 64), (46, 58), (44, 68), (40, 62))
    for x0, y0, x1, y1 in ((43, 46, 55, 49), (42, 50, 51, 56), (41, 54, 46, 61)):
        wing &= ~pen([(x0, y0), (x1, y1)])
    body = mirrored((0, 44), (4, 46), (6, 52), (5.6, 64), (3, 74), (0, 78))
    tail = mirrored((0, 70), (3, 72), (8, 91), (4.6, 88), (2.6, 94), (0, 90))
    tail &= ~pen([(31, 80), (29, 90)], [(36, 80), (38, 90)])
    head = blob((30, 34), (34, 31), (38.5, 34), (39, 40), (37, 46), (31, 46), (29.5, 40)) | poly((31, 34.5), (25, 38), (25.5, 41.5), (28, 39.5), (31, 41))
    legs = pair((3, 72), (8, 76), (11, 75), (9, 79), (12, 81), (7, 81), (2.5, 77))
    m = wing | flip(wing)
    for part in (tail, legs, body):
        m &= ~grow(part)
        m |= part
    for k in range(5):
        m &= ~pen([(30, 51 + k * 4), (32, 52.6 + k * 4)], [(35, 52.6 + k * 4), (37, 51 + k * 4)])
    m &= ~grow(head)
    m |= head
    m &= ~rect(32, 36, 34, 38)
    m = (m & ~grow(moon)) | moon
    return banner(crop(m), n=12)


@scene(130)
def sigil_tully():
    # The trout leaps over a stream.
    body = brush([(49, 78), (45, 64), (38, 48), (30, 34), (22, 24), (17, 19)], 5, 11, 17, 18, 13, 5)
    tail = poly((48, 74), (40, 88), (48, 86), (53, 93), (54, 84), (61, 80), (52, 74))
    fins = poly((39, 33), (52, 33), (54, 42), (50, 46), (46, 52)) | poly((24, 48), (17, 56), (17, 64), (25, 61), (32, 56)) | poly((36, 66), (29, 74), (33, 78), (42, 72))
    rays = pen([(42, 38), (51, 35)], [(45, 43), (53, 40)], [(46, 48), (51, 45)], [(24, 52), (18, 59)], [(28, 55), (20, 63)], [(37, 69), (32, 75)], [(48, 78), (44, 85)], [(50, 78), (52, 88)], [(52, 77), (57, 81)])
    m = (tail | fins) & ~rays
    m = (m & ~grow(body)) | body
    curve = spline([(49, 78), (45, 64), (38, 48), (30, 34), (22, 24), (17, 19)])
    xs, ys = np.array([p[0] for p in curve]), np.array([p[1] for p in curve])
    near = np.argmin((XX[..., None] - xs) ** 2 + (YY[..., None] - ys) ** 2, axis=-1)
    length = np.cumsum(np.hypot(np.gradient(xs), np.gradient(ys)))[near]
    tx, ty = np.gradient(xs)[near], np.gradient(ys)[near]
    off = ((XX - xs[near]) * ty - (YY - ys[near]) * tx) / (np.hypot(tx, ty) + 1e-6)
    row = np.round(length / 4).astype(int)
    scale = np.hypot((length - row * 4), (off - (row % 2) * 2.5 + 20) % 5 - 2.5)
    inner = body & ~outline(body)
    m &= ~(inner & (np.abs(scale - 2.4) < 0.42) & (length < 56) & (length > 5))
    gill = brush([(30, 24), (29, 32), (22, 36)], 1.3, 1.3)
    m &= ~(gill & inner)
    m &= ~ellipse(22, 24.5, 1.9, 1.9)
    put(m, 22, 24)
    m &= ~pen([(14, 22), (19, 28)])
    waves = np.zeros((H, W), bool)
    for y0 in (84, 90, 96):
        waves |= (np.abs(YY - y0 - 1.8 * np.sin(XX / 3.4 + y0)) < 1) & (XX > 11) & (XX < 57)
    m |= waves & ~grow(grow(tail | body | fins))
    return banner(crop(m), n=12)


@scene(170)
def smaug():
    """Smaug on the hoard of Erebor, and a burglar who flatters him."""
    n = 16
    rng = random.Random(41)
    heap_line = 86 + 7 * np.cos((XX - 42) / 26) * -1 + 7 + wave(XX, (1.2, 0.5, 1), (0.8, 1.1, 0))
    coins = [(rng.randrange(W), rng.randrange(80, 119)) for _ in range(120)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        breath = math.sin(t)
        img = np.zeros((H, W), bool)
        # Pillars of the great hall.
        for x, w in ((2, 7), (20, 5), (59, 7)):
            p = rect(x, 0, x + w, 100)
            img[p] = dither(np.clip(0.36 - np.abs(XX - x - 1.5) / 14 - YY / 420, 0, 1))[p]
            img[p & ((YY.astype(int) + x) % 23 == 0)] = False

        # The far wing, half open.
        lift = 1.5 * breath
        wing = poly((45, 60), (49, 40 - lift), (46, 16 - lift), (52, 3 - lift), (58, 14 - lift), (69, 24), (69, 66), (61, 58), (58, 68), (52, 60))
        ribs = pen([(49, 42 - lift), (52, 4 - lift)], [(52, 5 - lift), (61, 58)], [(52, 5 - lift), (69, 46)], [(52, 5 - lift), (54, 60)])
        img[grow(wing)] = False
        img[wing] = dither(np.clip(0.34 - (YY - 10) / 200, 0.1, 1))[wing]
        img[(outline(wing) | ribs) & wing] = True

        # Body, neck and tail: thick brushes with a lit back and a plated belly.
        def coil(points, widths, plates):
            m = brush(points, *widths)
            curve = spline(points)
            xs, ys = np.array([p[0] for p in curve]), np.array([p[1] for p in curve])
            near = np.argmin((XX[..., None] - xs) ** 2 + (YY[..., None] - ys) ** 2, axis=-1)
            tx, ty = np.gradient(xs)[near], np.gradient(ys)[near]
            off = ((XX - xs[near]) * ty - (YY - ys[near]) * tx) / (np.hypot(tx, ty) + 1e-6)
            half = np.interp(near / (len(curve) - 1), np.linspace(0, 1, len(widths)), widths) / 2
            side = off / half
            along = np.cumsum(np.hypot(np.gradient(xs), np.gradient(ys)))[near]
            img[grow(m)] = False
            scales = ((along + 3 * np.abs(side)) % 4 < 1) | (np.abs(side * half % 4 - 2) < 0.5)
            tone = np.clip(0.95 - 0.35 * (side + 1), 0.15, 1)
            img[m] = (dither(tone) & ~(scales & (side < 0.2)))[m]
            belly = m & (side > 0.25)
            img[belly] = (along % 4 > 1.1)[belly] if plates else img[belly]
            img[outline(m)] = True
            return xs, ys

        coil([(70, 92), (58, 78), (44, 72), (30, 78), (20, 90)], (16, 26, 30, 24, 14), False)
        haunch = blob((44, 96), (42, 80), (50, 70), (61, 74), (65, 86), (62, 98))
        img[grow(haunch)] = False
        img[haunch] = dither(np.clip(0.9 - np.hypot(XX - 48, YY - 74) / 34, 0.1, 1))[haunch]
        img[outline(haunch)] = True
        neck = [(34, 80), (46, 66), (50, 50), (43, 36 - breath * 0.5), (31, 31 - breath)]
        coil(neck, (20, 16, 12, 10, 9), True)
        # Spines down the neck.
        curve = spline(neck)
        for i in range(8, len(curve) - 3, 4):
            x, y = curve[i]
            x0, y0 = curve[i - 2]
            dx, dy = x - x0, y - y0
            norm = math.hypot(dx, dy) or 1
            nx, ny = -dy / norm, dx / norm
            r = np.interp(i / (len(curve) - 1), np.linspace(0, 1, 5), (10, 8, 6, 5, 4.5))
            tip = (x + nx * (r + 4), y + ny * (r + 4))
            spine = poly((x + nx * r - dx * 0.6, y + ny * r - dy * 0.6), tip, (x + nx * r + dx * 0.6, y + ny * r + dy * 0.6))
            img[grow(spine) & ~brush(neck, 18, 14, 10, 8, 7)] = False
            img[spine] = True

        # The head, with a crest of horns and a fire that kindles in the throat.
        hy = 30 - breath
        glow = 0.5 - 0.5 * math.cos(t)
        for pts, w in (([(33, hy - 4), (41, hy - 12), (49, hy - 15)], (4, 3, 0.8)), ([(31, hy - 5), (37, hy - 14), (43, hy - 20)], (3.4, 2.4, 0.8)), ([(35, hy), (43, hy - 5), (50, hy - 5)], (3.4, 2.4, 0.8))):
            horn = brush(pts, *w)
            img[grow(horn)] = False
            img[horn] = True
        jaw = poly((32, hy + 4), (24, hy + 8), (13, hy + 13 + 2 * glow), (10, hy + 12 + 2 * glow), (21, hy + 4))
        mouth = poly((30, hy + 2), (9, hy + 6), (12, hy + 12 + 2 * glow), (25, hy + 8))
        img[grow(jaw) | grow(mouth)] = False
        img[mouth] = dither(np.full((H, W), 0.25 + 0.6 * glow))[mouth]
        img[jaw] = True
        skull = blob((36, hy + 2), (35, hy - 5), (29, hy - 7), (23, hy - 4), (15, hy - 1), (8, hy + 1), (6, hy + 4), (9, hy + 6), (18, hy + 5), (28, hy + 5))
        img[grow(skull)] = False
        img[skull] = True
        for x in range(10, 24, 3):
            tooth = poly((x, hy + 5), (x + 2, hy + 5), (x + 1, hy + 8.5))
            img[tooth] = True
        brow = poly((22, hy - 3.2), (30, hy - 4.5), (31, hy - 2.5), (24, hy - 1))
        img[brow] = False
        blink = f == 11
        img[rect(26, round(hy) - 3, 28, round(hy) - 2)] = not blink
        img[rect(9, round(hy) + 2, 11, round(hy) + 3)] = False
        for x, y in ((32, hy - 1), (30, hy + 2), (34, hy + 1), (20, hy + 1), (25, hy + 2)):
            put(img, round(x), round(y), False)
        for k in range(4):
            age = (k + q) / 4
            x, y = 6 - 3 * age + 3 * math.sin(age * 6), hy - age * 26
            puff = ellipse(x, y, 0.8 + 3 * age, 0.8 + 2 * age)
            img[puff] = dither(np.full((H, W), 0.8 - 0.7 * age))[puff]

        # Gold, up to his elbows.
        heap = YY >= heap_line
        img[grow(heap)] = False
        img[heap] = dither(np.clip(0.7 - (YY - heap_line) / 70, 0.3, 0.7))[heap]
        for i, (x, y) in enumerate(coins):
            if heap[y, x]:
                img[rect(x - 1, y - 1, x + 3, y + 2)] = False
                img[rect(x, y, x + 2, y + 1)] = True
                if (i + f) % 16 == 0 and i % 2:
                    star(img, x, y, 2)
        claw = brush([(38, 84), (30, 90), (25, 96)], 8, 6, 4)
        talons = brush([(26, 95), (21, 98)], 2.4, 1) | brush([(27, 97), (23, 102)], 2.4, 1) | brush([(30, 97), (28, 103)], 2.4, 1)
        tail = [(62, 98), (50, 106), (34, 109), (20, 106), (9, 111)]
        coil(tail, (12, 10, 8, 5, 2), False)
        img[grow(claw | talons)] = False
        img[claw] = dither(np.full((H, W), 0.75))[claw]
        img[outline(claw) | talons] = True
        goblet = poly((48, 112), (55, 112), (53, 116), (50, 116)) | rect(51, 116, 52, 118) | rect(49, 118, 54, 119)
        img[grow(goblet)] = False
        img[goblet] = True
        # The burglar bows.
        bow = f % 16 in (6, 7, 8, 9)
        bilbo = np.zeros((H, W), bool)
        sprite(bilbo, ["......", "......", "..##..", ".####.", "#####.", "##.##.", ".#..#."] if bow else [".##...", ".##...", "####..", ".###..", ".###..", ".#.#..", ".#.#.."], 5, round(float(heap_line[0, 7])) - 7)
        img[grow(grow(bilbo))] = False
        img[bilbo] = True
        frames.append(img)
    return frames


NINE = {  # the bodies of the Fellowship, to the hips: they walk to the right
    "gandalf": ["...#...", "...##..", "..###..", ".######", "..###..", "..###..", ".####..", ".#####.", ".#####.", ".####..", ".####..", "#####..", "#####..", "#####.."],
    "aragorn": [".......", "..##...", ".####..", ".####..", "..##...", ".####..", "#####..", "######.", "#####..", "#####..", ".####..", ".####..", ".####..", ".####.."],
    "legolas": ["#......", "#.##...", ".####..", ".####..", "#.##...", "#####..", ".####..", ".#####.", ".####..", "..###..", "..###..", "..###..", "..###..", "..###.."],
    "boromir": [".......", "..##...", ".####..", ".####..", "..##...", "#####..", "######.", "###.###", "######.", "#####..", ".####..", ".####..", "#####..", "#####.."],
    "gimli": [".......", ".......", ".......", ".......", "#......", "##.##..", "#.####.", "#.####.", ".#.###.", ".#####.", "######.", "######.", "######.", ".#####."],
    "hobbit": [".......", ".......", ".......", ".......", ".......", ".......", "..##...", ".####..", ".####..", "..##...", ".####..", ".####..", ".####..", ".####.."],
    "sam": [".......", ".......", ".......", ".......", ".......", ".......", "..##...", ".####..", ".####..", "#.##...", "#####..", "#####..", "#####..", ".####.."],
}
NINE_LEGS = [
    [".##.#..", ".#...#.", "##...##"],
    ["..###..", "..#.#..", ".##.##."],
    ["..##...", "..##...", "..###.."],
    ["..###..", ".##.#..", ".#..##."],
]


@scene(150)
def fellowship():
    """The nine walkers on a ridge of the Misty Mountains."""
    n = 34
    order = ["boromir", "hobbit", "hobbit", "aragorn", "gimli", "legolas", "sam", "hobbit", "gandalf"]

    def ridge(x):
        a = np.asarray(x) / 68 * math.tau
        return 99 + 3 * np.sin(a) + 1.4 * np.sin(2 * a + 1) + 0.6 * np.sin(5 * a)

    def peaks(points, period):
        xs, ys = zip(*points, (points[0][0] + period, points[0][1]))
        return lambda x: np.interp((np.asarray(x) - xs[0]) % period + xs[0], xs, ys)

    far = peaks([(0, 52), (6, 40), (11, 47), (19, 28), (25, 39), (30, 34), (36, 45), (43, 22), (50, 36), (55, 31), (62, 46)], 68)
    near = peaks([(0, 70), (10, 56), (17, 64), (27, 50), (38, 68), (46, 60), (52, 64), (60, 58)], 68)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.12 + YY / 110, 0, 0.6))
        for cy, cx, rx, v in ((9, 16, 15, 1), (15, 52, 13, -1)):
            x = cx + 2.5 * v * math.sin(t)
            img[ellipse(x, cy, rx, 1.6) | ellipse(x + 4, cy - 1.6, rx * 0.5, 1.6)] = True
        for line, lit, dark in ((far(XX), 1.0, 0.38), (near(XX + q * 68), 1.0, 0.5)):
            m = YY >= line
            rock = np.sin(XX * 0.8 + YY * 0.45) + np.sin(XX * 0.33 - YY * 0.7)
            slope = np.gradient(line, axis=1)
            img[grow(m)] = False
            img[m] = dither(np.where(slope < 0, np.where(rock > 1.1, 0.6, lit), np.where(rock > 0.9, 0.12, dark)))[m]
            img[m & ~shift(m, 0, 1)] = True
        # Cloud fills the valley, so the nine stand out against it.
        top = 72 + 2 * np.sin(XX / 68 * 2 * math.tau + t) + 1.2 * np.sin(XX / 68 * 5 * math.tau - t)
        img |= dither(np.clip((YY - top + 10) / 12, 0, 1))
        img[YY > top + 2] = True

        rock = YY >= ridge(XX + q * 68)
        nine = np.zeros((H, W), bool)
        for i, name in enumerate(order):
            x = round(i * 7.5 - 0.5)
            step = ((f + i * 3) // 2) % 4
            y = round(float(ridge(x + 3 + q * 68))) - 16 - (step == 2)
            sprite(nine, NINE[name] + NINE_LEGS[step], x, y)
            if name == "gandalf":
                for k in range(1, 17):
                    put(nine, x + 7, y + k)
        img[nine] = False
        img[rock] = False
        ground_x = (XX + q * 68) % 68
        for k in range(26):
            r0 = random.Random(k + 60)
            x, y = r0.uniform(0, 66), r0.uniform(106, 119)
            img[(np.abs(ground_x - x) < r0.choice([1, 1.6, 2.4])) & (YY == int(y))] = True
        frames.append(img)
    return frames


@scene(170)
def trolls():
    """Bert, Tom and William have caught a burglar."""
    n = 16
    fx = 33.5
    rng = random.Random(33)
    stars = [(rng.randrange(W), rng.randrange(0, 34), rng.random()) for _ in range(20)]
    pines = [(3, 16, 80), (64, 12, 84), (15, 34, 60), (53, 32, 60)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        sway = math.sin(t)
        img = np.zeros((H, W), bool)
        for x, y, p in stars:
            if math.sin(t + p * 50) > -0.75:
                put(img, x, y)
        img[ellipse(51, 11, 6, 6) & ~ellipse(48.5, 9.5, 5.5, 5.5)] = True
        for x, y, h in pines:
            for k in range(6):
                w = 2 + k * 1.8
                tier = poly((x - w, y + (k + 1) * h / 6.5), (x + 0.5, y + k * h / 7 - 3), (x + w + 1, y + (k + 1) * h / 6.5))
                img[grow(tier)] = False
                img[outline(tier) & ~shift(tier, 0, 1)] = True
        ground = YY > 104 + ((XX - 34) / 34) ** 2 * 2
        flick = 1 + 0.06 * math.sin(2 * t)
        light = np.clip(1.1 - np.hypot(XX - fx, (YY - 100) * 1.6) / (44 * flick), 0, 1)
        img[ground] = dither(light)[ground]

        def part(m, tone):
            img[grow(m)] = False
            img[m] = dither(tone + 0 * XX)[m]
            img[outline(m)] = True

        # William, behind the fire: he holds Bilbo up and wonders what it is.
        part(blob((17, 100), (15, 74), (21, 62), (33.5, 58), (46, 62), (52, 74), (50, 100)), np.clip(0.2 + (YY - 60) / 90, 0, 0.6))
        part(brush([(49, 66), (55, 76), (47, 85)], 10, 9, 7), 0.5)
        part(brush([(19, 66), (7, 60), (3, 42), (4, 24), (11, 15)], 10, 9, 8, 7, 6), 0.4)
        part(poly((24, 44), (17, 38), (23, 52)) | poly((43, 44), (50, 38), (44, 52)), 1.0)
        head = blob((23, 52), (23, 42), (27, 35), (33.5, 33), (40, 35), (44, 42), (44, 52), (40, 60), (33.5, 62), (27, 60))
        part(head, 1.0)
        dark = rect(26, 44, 31, 46) | rect(36, 44, 41, 46) | pen([(25, 42), (31, 43)], [(36, 43), (42, 42)]) | pen([(27, 55), (30, 57), (37, 57), (40, 55)])
        dark |= pen([(32, 36), (33, 39)], [(36, 36), (35, 38)])
        img[dark] = False
        look = round(-1 + 0.6 * sway)
        for x in (28, 38):
            img[rect(x + look, 44, x + look + 2, 46)] = True
        nose = blob((31, 45), (36, 45), (38, 50), (33.5, 54), (29, 50))
        img[grow(nose)] = False
        img[nose] = True
        img[rect(31, 51, 32, 52) | rect(35, 51, 36, 52)] = False
        for x in (30, 36):
            img[poly((x, 57), (x + 2.4, 57), (x + 1.2, 53.6))] = True

        # Tom and Bert sit on each side, with their faces to the fire.
        for s in (-1, 1):
            lean = round(0.8 * sway * s)

            def fl(points):
                return [(fx + 0.5 + s * d, y) for d, y in points]

            part(blob(*fl([(36, 118), (38, 92), (33, 82), (24, 82), (18, 92), (16, 106), (18, 118)])), np.clip(0.62 - np.abs(XX - fx - s * 16) / 34, 0.1, 1))
            part(brush(fl([(26, 108), (15, 103), (13, 114)]), 10, 9, 6), 0.5)
            part(brush(fl([(27, 92), (18, 99), (10, 93)]), 8, 7, 5), 0.6)
            part(blob(*fl([(30, 74 + lean), (36, 66 + lean), (32, 80 + lean)])), 1.0)
            face = blob(*fl([(31, 86 + lean), (33, 74 + lean), (28, 66 + lean), (20, 66 + lean), (15, 71 + lean), (15, 76 + lean), (13, 84 + lean), (18, 90 + lean), (26, 91 + lean)]))
            part(face, 1.0)
            nose = blob(*fl([(16, 72 + lean), (10, 75 + lean), (9, 80 + lean), (13, 82 + lean), (18, 79 + lean)]))
            img[grow(nose)] = False
            img[nose] = True
            img[pen(fl([(15, 85 + lean), (20, 87 + lean), (25, 85 + lean)]), fl([(17, 70.5 + lean), (23, 71 + lean)]), fl([(27, 72 + lean), (29, 76 + lean)]))] = False
            img[rect(*[v for v in (min(fl([(22, 0)])[0][0], fl([(19, 0)])[0][0]), 72 + lean, max(fl([(22, 0)])[0][0], fl([(19, 0)])[0][0]), 75 + lean)])] = False
            put(img, round(fl([(20.5, 0)])[0][0] - 0.5), 73 + lean)
            img[poly(*fl([(16, 85.5 + lean), (18.4, 86.5 + lean), (17, 82.5 + lean)]))] = True

        # The fire between them.
        img[ellipse(fx, 106, 10, 9)] = False
        for k in range(5):
            h = 15 + 4 * math.sin(2 * t + k * 1.9) - abs(k - 2) * 3
            x = fx - 6.5 + k * 3.3
            tongue = poly((x - 2.6, 110), (x - 1.8, 105), (x + 1.3 * math.sin(2 * t + k), 110 - h), (x + 2.2, 105), (x + 2.8, 110))
            img[grow(tongue)] = False
            img[tongue] = True
        for a, b in (((24, 114), (41, 109)), ((43, 114), (26, 109))):
            log = brush([a, b], 4, 4)
            img[grow(log)] = False
            img[outline(log)] = True
        for k in range(8):
            r0 = random.Random(k + 5)
            a = (r0.random() + q * r0.choice([1, 2])) % 1
            x, y = fx + r0.uniform(-5, 5) + 3 * math.sin(a * 6 + k), 98 - a * 30
            img[rect(round(x) - 1, round(y) - 1, round(x) + 2, round(y) + 2)] = False
            put(img, round(x), round(y))

        # Bilbo hangs by his collar and kicks.
        kick = f % 4 < 2
        x, y = 10 + round(0.9 * sway), 19
        rows = ["..####..", ".######.", ".#.##.#.", ".######.", "..####..", "#.####.#", "########", ".######.", "..####..", "..####..", ".##.##.."]
        rows += ["##...##.", "......##"] if kick else [".##..##.", "##......"]
        bilbo = np.zeros((H, W), bool)
        sprite(bilbo, rows, x, y)
        img[grow(grow(bilbo))] = False
        img[bilbo] = True
        fist = blob((9, 18), (9, 12), (14, 10), (19, 12), (19, 18), (14, 20))
        part(fist, 1.0)
        for k in (12, 15):
            img[rect(k, 14, k + 1, 19)] = False
        frames.append(img)
    return frames


@scene(180)
def orthanc():
    """The tower of Saruman in the ring of Isengard, over its pits of fire."""
    n = 16
    c = 33.5
    outer = mirrored((0, 22), (3, 21), (4.5, 12), (7.5, 2), (8, 16), (9, 24), (8.6, 40), (9.4, 60), (11, 82), (14, 98), (17, 106), (0, 106))
    inner = mirrored((0, 25), (2.2, 22), (2.8, 13), (3.6, 24), (3.4, 60), (4.4, 84), (6, 106), (0, 106))
    grooves = pen([(40, 26), (40, 60), (42, 84), (45, 105)], [(37, 26), (37, 60), (38, 84), (40, 105)])
    grooves |= flip(grooves)
    wall = (YY > 92 + ((XX - c) / 34) ** 2 * -7 + 4) & (YY < 102) & (np.abs(XX - c) > 12)
    peaks = np.interp(XX, [0, 6, 12, 18, 26, 34, 42, 48, 55, 61, 68], [62, 46, 58, 50, 66, 58, 68, 54, 40, 54, 44])
    mountains = YY > peaks
    slope = np.gradient(peaks, axis=1)
    pits = [(8, 111, 5), (24, 115, 6), (46, 112, 6), (61, 116, 5)]
    rng = random.Random(14)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.1 + 0.4 * (noise(191, 14, 5, 0) - 0.25) + np.clip(0.5 - np.hypot(XX - 12, YY - 16) / 34, 0, 0.5), 0, 0.6))
        img[ellipse(12, 16, 8, 8)] = True
        img[ellipse(15 + math.sin(t), 18, 13, 1.6) | ellipse(8 + math.sin(t), 12, 8, 1.2)] = False
        img[grow(mountains)] = False
        img[mountains] = dither(np.clip(np.where(slope < 0, 0.75, 0.2) - (YY - peaks) / 160, 0.12, 1))[mountains]
        img[mountains & ~shift(mountains, 0, 1)] = True
        # Smoke and firelight from the pits.
        for x, y, r in pits:
            up = np.clip((y - YY) / 50, 0, 1)
            column = np.abs(XX - x - 4 * up * math.sin(x) - 1.5 * np.sin(YY / 5 + t + x) * up) < r * 0.5 + 6 * up
            m = column & (YY < y) & (up < 0.6)
            img[m] = dither(np.clip(0.6 - up * 0.85, 0, 1))[m]
        img[grow(wall)] = False
        img[wall] = dither(np.full((H, W), 0.5))[wall]
        img[wall & ~shift(wall, 0, 1)] = True
        plain = YY >= 102
        img[plain] = dither(np.full((H, W), 0.12))[plain]
        img[plain & ~shift(plain, 0, 1)] = True
        # Four piers of black stone, joined, with horns at the top.
        img[grow(outer)] = False
        img[outer] = False
        left_face = outer & (XX < c - 3)
        img[left_face] = dither(np.clip(0.75 - (c - XX) / 60, 0, 1))[left_face]
        img[outer & (XX > c + 4)] = dither(np.full((H, W), 0.15))[outer & (XX > c + 4)]
        img[grow(inner)] = False
        img[inner] = dither(np.where(XX < c, 0.9, 0.35))[inner]
        img[grooves & outer] = False
        img[outline(outer)] = True
        for y, w in ((36, 2), (48, 2), (60, 2), (74, 2), (88, 3)):
            img[rect(c + 0.5 - w, y - 1, c + 0.5 + w, y + 5)] = False
            img[rect(c + 1.5 - w, y, c - 0.5 + w, y + 4)] = (f + y) % 11 > 1
        door = rect(31, 98, 37, 106) | ellipse(33.5, 98, 2.6, 2.6)
        img[grow(door)] = False
        img[door] = True
        # Saruman stands between the horns.
        white = np.zeros((H, W), bool)
        sprite(white, [".#.", "###", ".#.", "###", "###", "###"], 32, 15)
        img[rect(31, 12, 37, 22)] = False
        img[white | rect(36, 13, 37, 21)] = True
        star(img, 36, 12, 1 + 2 * (f in (3, 4, 10, 11)))
        for x, y, r in pits:
            img[ellipse(x, y, r + 1, 2.6)] = False
            img[ellipse(x, y, r, 1.7)] = dither(np.full((H, W), 0.75 + 0.2 * math.sin(2 * t + x)))[ellipse(x, y, r, 1.7)]
            for k in range(3):
                h = 4 + 2 * math.sin(2 * t + k * 2 + x)
                img[poly((x - 4 + k * 3, y), (x - 2.5 + k * 3 + math.sin(2 * t + k), y - h), (x - 1 + k * 3, y))] = True
            for k in range(3):
                a = (k / 3 + q + x / 10) % 1
                put(img, x + 3 * math.sin(a * 7 + k), y - 5 - a * 30)
        # Crebain circle the tower.
        for k in range(7):
            a = t + k * 0.9
            x, y = c + (17 + k % 3 * 4) * math.cos(a), 34 + k * 3 + 5 * math.sin(a)
            if math.sin(a) < -0.15 and abs(x - c) < 11:
                continue
            up = (f + k) % 4 < 2
            bird = pen([(x - 2, y - up), (x, y + 1), (x + 2, y - up)])
            img[grow(bird)] = True
            img[bird] = False
        frames.append(img)
    return frames


def sword(cx, top, guard, width):
    """Elendil's sword, point up: (blade, hilt, fuller)."""
    half = width / 2
    blade = poly((cx - half, guard), (cx - half * 0.86, top + 9), (cx, top), (cx + half * 0.86, top + 9), (cx + half, guard))
    hilt = brush([(cx - 14, guard + 2.5), (cx - 7, guard + 1.5), (cx, guard + 2.5), (cx + 7, guard + 1.5), (cx + 14, guard + 2.5)], 3, 2.6, 4.6, 2.6, 3)
    hilt |= rect(cx - 1.5, guard + 3, cx + 1.5, guard + 19) | ellipse(cx - 0.5, guard + 21.5, 3.4, 3.4)
    fuller = rect(cx - 0.5, top + 16, cx + 0.5, guard - 2)
    return blade, hilt, fuller


def white_tree(seed, x0, y0, length, width, depth=5):
    """A tree in blossom: (wood, blossoms, places of the flowers with a random number each)."""
    rng = random.Random(seed)
    limbs, tips = [], []

    def branch(x, y, angle, length, width, level):
        bend = angle + rng.uniform(-0.14, 0.14)
        x1, y1 = x + length * math.sin(bend), y - length * math.cos(bend)
        limbs.append(([(x, y), ((x + x1) / 2 + rng.uniform(-1.2, 1.2), (y + y1) / 2), (x1, y1)], width, width * 0.7))
        if level <= 2:
            tips.append((x1, y1))
        if level == 0:
            return
        for turn in (-0.46, 0.46) if level == depth else (-0.52, 0.42) if level % 2 else (-0.42, 0.52):
            branch(x1, y1, bend * 0.92 + turn + rng.uniform(-0.1, 0.1), length * rng.uniform(0.68, 0.82), width * 0.66, level - 1)

    branch(x0, y0, 0.0, length, width, depth)
    wood = np.zeros((H, W), bool)
    for pts, w0, w1 in limbs:
        wood |= brush(pts, max(w0, 1), max(w1, 0.9))
    for dx in (-1.7, -0.9, 0.8, 1.6):
        wood |= brush([(x0, y0 - 4), (x0 + dx * width * 0.5, y0 + 2), (x0 + dx * width, y0 + 5)], width * 0.7, width * 0.4, 1)
    blossoms = np.zeros((H, W), bool)
    flowers = []
    for x, y in tips:
        for _ in range(3):
            bx, by, size = x + rng.uniform(-3.4, 3.4), y + rng.uniform(-3.4, 2.6), rng.uniform(1.2, 2.5)
            blossoms |= ellipse(bx, by, size, size * 0.9)
            flowers.append((round(bx), round(by), rng.random()))
    return wood, blossoms & (noise(seed + 200, 1.8, 1.8) > 0.33), flowers


@scene(190)
def nimloth():
    """Nimloth the Fair by night, and a thief in the King's court."""
    n = 16
    rng = random.Random(8)
    wood, lit, flowers = white_tree(4, 34, 94, 23, 7.5)
    stars = [(rng.randrange(W), rng.randrange(0, 70), rng.random()) for _ in range(34)]
    petals = [(rng.uniform(6, 62), rng.random(), rng.uniform(0, 6)) for _ in range(16)]
    crown_glow = np.hypot(XX - 34, (YY - 42) * 0.92)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.5 + 0.04 * math.sin(t) - crown_glow / 62, 0, 0.5))
        for x, y, p in stars:
            if crown_glow[y, x] > 33 and math.sin(t + p * 50) > -0.75:
                star(img, x, y, int(p > 0.8))
        # The court: an arcade, and paving in rings around the tree.
        for x in range(-4, 72, 12):
            arch = (np.abs(XX - x - 5.5) < 4.4) & (YY > 76 + (np.abs(XX - x - 5.5) / 4.4) ** 2 * 5) & (YY < 96)
            wall = rect(x, 72, x + 12, 96) & ~arch
            img[wall] = dither(np.full((H, W), 0.3))[wall]
            img[arch] = False
        img[rect(0, 71, W, 72)] = True
        img[rect(0, 70, W, 71) | rect(0, 72, W, 73)] = False
        floor = YY >= 96
        img[floor] = dither(np.clip(0.75 - np.hypot((XX - 34) / 44, (YY - 100) / 22), 0.08, 1))[floor]
        for r in (14, 25, 38, 52):
            img[floor & (np.abs(np.hypot(XX - 34, (YY - 100) * 2.6) - r) < 0.9)] = False
        img[YY == 96] = True

        img[grow(wood)] = False
        img[grow(lit)] = False
        img[wood] = True
        img[wood & ~shift(wood, -2, 0) & (YY > 50) & ((XX + YY) % 2 == 0)] = False
        img[lit] = True
        for k, (x, y, p) in enumerate(flowers):
            if p < 0.12:
                img[rect(x - 1, y - 1, x + 2, y + 2)] = False
                star(img, x, y, 1)
            if p > 0.95 and (f + k) % 16 < 3:
                img[ellipse(x, y, 4, 4)] = False
                star(img, x, y, 3)
        # One fruit hangs low.
        img[ellipse(50, 70, 3.6, 4)] = False
        img[ellipse(50, 70.5, 1.8, 2.2)] = True
        img[rect(50, 62, 51, 68)] = True
        for k, (x, p, w) in enumerate(petals):
            a = (p + q) % 1
            px, py = x + 5 * math.sin(a * 7 + w), 40 + a * 72
            around = rect(round(px) - 1, round(py) - 1, round(px) + 3, round(py) + 2)
            if wood[around].any():
                continue
            img[around] = False
            for dx, dy in ((0, 0), (1, 0)) if (f + k) % 4 < 2 else ((0, 0), (1, 1)):
                put(img, round(px) + dx, round(py) + dy)
        # Isildur, cloaked, steals towards it and looks about him.
        step = [0, 0, 1, 2, 2, 3, 3, 3, 3, 3, 2, 2, 1, 1, 0, 0][f]
        thief = np.zeros((H, W), bool)
        rows = ["...###.", "..#####", "..#..##", "..#..##", "...###.", "..####.", "######.", "#.#####", "..#####", "..#####", ".######", ".######", "#######", ".##.##."]
        sprite(thief, rows if f < 6 or f > 9 else [r[::-1] for r in rows], 55 - step, 88)
        img[grow(grow(thief))] = False
        img[grow(thief) & ~thief] = True
        frames.append(img)
    return frames


@scene(130)
def helms_deep():
    """At dawn on the fifth day: the charge down to the Hornburg."""
    n = 16
    sx, sy = 46, 27

    def slope(x):
        return 49 + np.clip(54 - np.asarray(x, float), 0, None) * 0.74 + np.clip(np.asarray(x, float) - 60, 0, None) * -0.3

    ground = YY >= slope(XX) + 0.6 * np.sin(XX * 1.1)
    gallop = [
        ["......#.....", "......#.....", "..##..#.....", "..##.##..##.", ".#####..####", ".####.#####.", "##########..", "#.#######...", "..##...##...", ".#.......##.", "#..........."],
        ["......#.....", "......#.....", "..##..#.....", "..##.##..##.", ".#####..####", ".####.#####.", ".#########..", "#.######....", "....####....", "....#.##....", ".....##....."],
    ]
    # Shadowfax rears on the crest.
    horse = brush([(55, 42), (51, 35), (45, 29)], 9, 8, 8) | brush([(45, 29), (41, 22), (38, 18)], 7, 5, 4.4)
    horse |= blob((40, 14), (41, 19), (35, 23), (31, 24), (30, 21), (35, 16)) | poly((39, 16), (41, 11), (42, 17))
    horse |= brush([(44, 31), (36, 31), (35, 36)], 3.4, 2.4, 1.6) | brush([(43, 28), (34, 26), (31, 30)], 3.2, 2.2, 1.6)
    horse |= brush([(54, 42), (58, 46), (56, 51)], 5, 3.4, 2) | brush([(53, 43), (51, 47), (52, 51)], 5, 3, 2)
    rider = poly((47, 31), (46, 20), (49, 15), (53, 17), (55, 27), (53, 34)) | ellipse(49, 12, 2.8, 3.2) | poly((46.5, 13), (51.5, 13), (49, 20))
    rider |= brush([(48, 19), (42, 13), (40, 8)], 3, 2.4, 2)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # The sun breaks over the ridge.
        a = np.arctan2(YY - sy, XX - sx)
        r = np.hypot(XX - sx, YY - sy)
        rays = 0.5 + 0.5 * np.sin(a * 18 + t)
        img = dither(np.clip(1.12 - r / 62 - 0.34 * rays * np.clip((r - 16) / 10, 0, 1), 0, 1))
        img[r < 20] = True
        img[(r < 21.5) & (r > 20.2)] = False

        # The slope: dust and light above, shadow below.
        img[grow(ground)] = False
        depth = YY - slope(XX)
        img[ground] = dither(np.clip(0.8 - depth / 20 + 0.12 * np.sin(XX * 0.9 + YY * 0.6), 0.06, 0.8))[ground]
        img[ground & ~shift(ground, 0, 1)] = True

        # The riders of Rohan come down in an endless stream, in a cloud of lit dust.
        cloud = (depth < 1 + np.sin(XX * 0.7 + t)) & (depth > -19 + 2.5 * np.sin(XX * 0.33 + 2) + np.sin(XX * 0.9 - t)) & (XX < 40)
        img[cloud] = True
        for k in range(-1, 5):
            x = round(50 - (k + q) * 19)
            if x > 31:
                continue
            y = round(float(slope(x + 5))) - 10
            man = np.zeros((H, W), bool)
            sprite(man, [row[::-1] for row in gallop[(f // 2 + k) % 2]], x, y)
            man |= pen([(x + 7, y - 1), (x - 3, y + 6)])
            img[man] = False

        # Gandalf, black on the sun, and his staff full of light.
        clear = horse | rider
        cloak = poly((53, 17), (61, 22 + 1.5 * math.sin(2 * t)), (65, 30 + 2 * math.sin(2 * t + 1)), (59, 33), (54, 33))
        tail = brush([(57, 40), (62, 42 + math.sin(2 * t)), (65, 47 + math.sin(2 * t))], 3, 2.6, 1)
        mane = pen([(43, 17), (47, 18 + math.sin(2 * t))], [(44, 20), (48, 22 + math.sin(2 * t))])
        staff = pen([(44, 24), (39, 3)])
        dark = clear | cloak | tail | mane | staff
        img[grow(dark) & (r > 19)] = True
        img[dark] = False
        img[ellipse(39, 3, 5, 4)] = False
        star(img, 39, 3, 4 + f % 2)
        for k in (1, 2):
            for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                put(img, 39 + i * k, 3 + j * k)

        # The host of Isengard: pikes, and faces that turn to the light.
        host = YY > 98 + np.where(XX > 26, (XX - 26) * 0.05, (26 - XX) * 0.12) - 1.5 * np.abs(np.sin(XX * 0.8))
        img[grow(host)] = False
        img[host] = False
        for k in range(16):
            r0 = random.Random(k + 5)
            x = k * 4.6 + r0.uniform(-1, 1)
            top = 84 + r0.uniform(0, 8) + 1.2 * math.sin(2 * t + k)
            pike = pen([(x, 108), (x + 5 + r0.uniform(0, 4), top)])
            img[grow(pike) & (YY < 99)] = False
            img[pike] = True
        for row, y in enumerate((101, 107, 113)):
            for k in range(13):
                x = k * 6 - 3 * (row % 2) + 1
                bob = (f + k * 3 + row) % 8 < 4
                helm = ellipse(x, y + bob, 2.4, 2.8)
                img[grow(helm)] = False
                img[outline(helm) & (YY < y + bob + 1)] = True
                put(img, x - 1, y + bob), put(img, x + 1, y + bob)
        frames.append(img)
    return frames


@scene(180)
def edoras():
    """Meduseld, the golden hall, on its hill under the White Mountains."""
    n = 16
    peaks = np.interp(XX, [0, 7, 13, 22, 30, 38, 46, 53, 60, 68], [34, 20, 30, 8, 26, 16, 30, 12, 28, 22])
    slope = np.gradient(peaks, axis=1)
    hill = YY > 66 + ((XX - 34) / 34) ** 2 * 26 + wave(XX, (1, 0.7, 0))
    rng = random.Random(6)
    houses = [(10, 92, 9), (22, 86, 8), (44, 86, 8), (57, 91, 9), (15, 101, 10), (30, 98, 9), (47, 100, 10), (62, 102, 9), (2, 103, 9)]
    roof = poly((8, 60), (14, 47), (54, 47), (60, 60))
    gable = poly((23, 62), (34, 38), (45, 62))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip(0.34 - YY / 160, 0.06, 0.4))
        for cy, cx, rx, v in ((7, 12, 13, 1), (14, 56, 11, -1), (3, 44, 10, 1)):
            x = cx + 2.4 * v * math.sin(t)
            img[ellipse(x, cy, rx, 1.6) | ellipse(x + 3, cy - 1.5, rx * 0.5, 1.5)] = True
        m = YY > peaks
        img[grow(m)] = False
        rock = np.sin(XX * 0.9 + YY * 0.5) + np.sin(XX * 0.35 - YY * 0.6)
        snow = YY < peaks + 16 + 4 * np.sin(XX * 0.8)
        img[m] = dither(np.where(slope < 0, np.where(snow, np.where(rock > 1.2, 0.7, 1.0), 0.5), np.where(snow, 0.4, 0.14)))[m]
        img[m & ~shift(m, 0, 1)] = True

        img[grow(grow(hill))] = False
        img[hill] = dither(np.clip(0.42 - (XX - 10) / 190, 0.1, 1) * np.where(np.sin(XX * 0.6 + YY * 1.1) > 0.3, 1, 0.5))[hill]
        img[hill & ~shift(hill, 0, 1)] = True
        # The road climbs to the stair.
        road = np.abs(XX - 34 - 9 * np.sin((YY - 74) / 8.5) * np.clip((YY - 74) / 12, 0, 1)) < 1.6 + (YY - 74) * 0.06
        img[grow(road & (YY > 74))] = False
        img[road & (YY > 74)] = True
        for x, y, w in houses:
            body = rect(x - w / 2 + 1, y, x + w / 2, y + 5)
            thatch = poly((x - w / 2 - 1, y + 1), (x - w / 4, y - 5), (x + w / 4 + 1, y - 5), (x + w / 2 + 2, y + 1))
            img[grow(body | thatch)] = False
            img[thatch] = dither(np.where(XX < x + 1, 0.9, 0.5))[thatch]
            img[outline(thatch)] = True
            img[body & (XX < x - 1)] = True
            put(img, x + 1, y + 2, (f + x) % 9 > 1), put(img, x + 1, y + 3, (f + x) % 9 > 1)
            a = (q + x / 7) % 1
            for k in range(3):
                b = (a + k / 3) % 1
                put(img, x - 2 + 2 * math.sin(b * 5 + x), y - 7 - b * 11, b < 0.8)

        # The golden hall shines by itself.
        terrace = rect(6, 69, 62, 74)
        img[grow(grow(roof | gable)) | rect(8, 56, 61, 70)] = False
        shine = 0.75 + 0.2 * np.sin(XX / 5 - YY / 3 - t)
        img[roof] = (dither(shine) | (YY.astype(int) % 3 == 0))[roof]
        img[outline(roof)] = True
        for x in (11, 16, 50, 55):
            img[rect(x, 61, x + 2, 69)] = True
        img[grow(gable)] = False
        img[gable] = dither(np.full((H, W), 0.2))[gable]
        for inset in (0, 2.6):
            edge = pen([(22 + inset, 62), (34, 37 + inset * 1.7), (46 - inset, 62)])
            img[edge] = True
        img[pen([(34, 38), (29, 32), (27, 34)], [(34, 38), (39, 32), (41, 34)], [(29, 32), (30, 30)], [(39, 32), (38, 30)])] = True
        wheel = np.hypot(XX - 34, YY - 52)
        img[wheel < 5] = False
        img[(wheel < 4.2) & ((wheel > 3) | (np.abs(XX - 34) < 0.6) | (np.abs(YY - 52) < 0.6))] = True
        for x in (24, 28, 39, 43):
            img[rect(x - 1, 61, x + 3, 70)] = False
            img[rect(x, 62, x + 2, 70)] = True
        door = rect(32, 62, 37, 70)
        img[grow(door)] = False
        img[door] = dither(np.full((H, W), 0.65 + 0.2 * math.sin(2 * t)))[door]
        img[rect(21, 60, 48, 62)] = True
        img[grow(terrace)] = False
        img[terrace] = (YY < 71)[terrace] | ((XX.astype(int) + 2 * (YY.astype(int) % 2)) % 5 == 0)[terrace]
        for k in range(4):
            img[rect(30 - k, 70 + k, 39 + k, 71 + k)] = k % 2 == 0

        # Banners of the white horse.
        for bx, top in ((5, 50), (63, 50)):
            img[rect(bx - 1, top - 2, bx + 2, 71)] = False
            img[rect(bx, top - 1, bx + 1, 70)] = True
            for k in range(9):
                yy = top + 1.3 * math.sin(k * 0.8 - 2 * t) * k / 8
                xx = bx + 1 + k if bx < 30 else bx - 1 - k
                img[rect(xx, round(yy) - 1, xx + 1, round(yy) + 6)] = False
                img[rect(xx, round(yy), xx + 1, round(yy) + 5)] = not (3 <= k <= 5)
                img[rect(xx, round(yy) + (2 if k == 4 else 1), xx + 1, round(yy) + (3 if k == 4 else 2))] = True
        # Eowyn on the terrace, with the wind in her dress.
        lady = np.zeros((H, W), bool)
        sway = f % 8 < 4
        sprite(lady, [".##..", ".###.", ".##..", ".###.", ".##..", ".###.", "####." if sway else ".####", "####." if sway else ".####"], 50, 62)
        img[grow(grow(lady))] = False
        img[lady] = True
        # A banner torn from its staff sails away.
        a = q
        x0, y0 = -10 + a * 88, 44 - 18 * math.sin(a * math.pi) + 3 * math.sin(a * 9)
        rag = np.zeros((H, W), bool)
        for k in range(8):
            yy = y0 + 1.8 * math.sin(k * 0.9 - 3 * t)
            rag |= rect(round(x0) + k, round(yy), round(x0) + k + 1, round(yy) + 4 - (k > 5))
        img[grow(grow(rag))] = False
        img[rag] = True
        # The palisade and tall grass.
        for x in range(0, W, 3):
            if abs(x - 33) > 6:
                stake = poly((x, 121), (x, 111), (x + 1, 109), (x + 2, 111), (x + 2, 121))
                img[grow(stake)] = False
                img[stake] = True
        for x in (26, 40):
            post = rect(x, 104, x + 3, 121)
            img[grow(post)] = False
            img[post] = True
        img[rect(25, 103, 44, 105)] = True
        frames.append(img)
    return frames


@scene(180)
def coronation():
    """My friends, you bow to no one."""
    n = 28
    wood, lit, flowers = white_tree(11, 34, 72, 17, 5.5)
    petals = [(random.Random(k).uniform(2, 66), random.Random(k + 20).random(), k) for k in range(14)]
    halfling = ["..###..", ".#####.", ".#####.", ".##.##.", "..###..", ".#####.", "#######", "#.###.#", "..###..", ".#####.", ".##.##.", ".##.##."]

    def bow_at(f, delay):
        """0 upright, 1 bowed: down, a long hold, and up again."""
        u = f - delay
        ramp = min(max((u - 4) / 4, 0), 1) if u < 18 else min(max((24 - u) / 3, 0), 1)
        return ramp * ramp * (3 - 2 * ramp)

    def man(img, x, ground, size, bow, king=False):
        """A standing figure that faces left: the king goes down on one knee, the others bow."""
        a = bow * (0.34 if king else 0.8)
        hx, hy = x, ground - size * 0.46 + bow * size * (0.2 if king else 0.04)
        sx, sy = hx - math.sin(a) * size * 0.36, hy - math.cos(a) * size * 0.36
        b = a * (2.3 if king else 1.3)
        px, py = sx - math.sin(b) * size * 0.17, sy - math.cos(b) * size * 0.17
        w = size * 0.17
        cloak = poly((sx - w, sy + w * 0.6), (sx + w * 0.8, sy - w * 0.5), (hx + w * 1.5, hy), (hx + w * 2, ground), (hx - w * 1.2, ground), (hx - w * 1.1, hy))
        head = ellipse(px, py, size * 0.085, size * 0.1)
        body = cloak | head
        if king and bow > 0.3:
            knee = brush([(hx, hy + 1), (hx - 8 * bow, hy + 0.5), (hx - 8.5 * bow, ground - 1)], 5, 4.4, 3.4)
            body |= knee | poly((hx, hy), (hx + w * 2 + 5 * bow, ground), (hx - 2, ground))
        if king:
            arm = brush([(sx - 1, sy + 2), (sx - 4 - bow, sy + 7), (sx - 2 - 3 * bow, sy + 11 - bow)], 2.6, 2)
            body |= arm
            # The winged crown.
            up, side = (math.sin(b), math.cos(b)), (math.cos(b), -math.sin(b))
            for s in (-1, 1):
                ax, ay = px + side[0] * s * 1.6 - up[0] * 1.6, py + side[1] * s * 1.6 - up[1] * 1.6
                body |= poly((ax - side[0], ay - side[1]), (ax + side[0] * (s * 1.2) - up[0] * 4.4, ay + side[1] * (s * 1.2) - up[1] * 4.4), (ax + side[0], ay + side[1]))
        img[grow(grow(body)) if king else grow(body)] = False
        img[body] = True
        if king:
            img[pen([(sx - 0.4, sy + 3), (hx - 0.5, hy + 1), (hx - 0.5, ground - 1)])] = False
            img[pen([(hx + 2.4, hy), (hx + 3.4, ground - 1)])] = False

    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        glow = np.hypot(XX - 34, (YY - 32) * 0.95)
        img = dither(np.clip(0.5 - glow / 88 + 0.03 * math.sin(t), 0.06, 0.5))
        # Seven stars over the tree.
        for k, a in enumerate(np.linspace(math.pi * 1.12, math.pi * 1.88, 7)):
            x, y = 34 + 31 * math.cos(a), 36 + 34 * math.sin(a)
            img[ellipse(round(x), round(y), 3, 3)] = False
            star(img, round(x), round(y), 1 + ((f + k * 4) % 28 < 4))
        wall = (YY >= 60) & (YY < 78)
        img[wall] = dither(np.full((H, W), 0.2))[wall]
        img[(YY >= 59) & (YY < 61)] = True
        for x in range(2, W, 9):
            img[rect(x, 64, x + 3, 78) | ellipse(x + 1, 64, 1.6, 2)] = False
        court = YY >= 78
        img[court] = dither(np.clip(0.55 - np.hypot((XX - 30) / 60, (YY - 92) / 34), 0.06, 0.6))[court]
        img[YY == 78] = True
        img[grow(wood)] = False
        img[grow(lit)] = False
        img[wood] = True
        img[lit] = True
        for x, y, p in flowers:
            if p < 0.1:
                img[rect(x - 1, y - 1, x + 2, y + 2)] = False
                star(img, x, y, 1)
        for x, p, k in petals:
            a = (p + q) % 1
            px, py = round(x + 5 * math.sin(a * 7 + k)), round(26 + a * 70)
            if not wood[rect(px - 1, py - 1, px + 3, py + 2)].any():
                img[rect(px - 1, py - 1, px + 3, py + 2)] = False
                put(img, px, py), put(img, px + 1, py + (f + k) % 2)

        # The lords of the West stand by, and bow after their king.
        for k, x in enumerate((56, 63)):
            man(img, x, 93, 17, bow_at(f, 3 + k))
        # Four hobbits, who do not know where to look.
        for k, x in enumerate((2, 10, 18, 26)):
            body = np.zeros((H, W), bool)
            glance = (f + k * 5) % 28 < 8
            rows = [row[::-1] for row in halfling] if glance else halfling
            lift = 1 if bow_at(f, 2) > 0.5 and (f + k * 3) % 9 < 2 else 0
            sprite(body, rows, x, 91 - lift)
            img[grow(body)] = False
            img[body] = True
            put(img, x + (2 if glance else 3), 94 - lift, False), put(img, x + (4 if glance else 5), 94 - lift, False)
        man(img, 47, 104, 27, bow_at(f, 0), king=True)

        # The people of Gondor go down in a wave.
        img[YY > 106] = False
        for row, (y, gap, off) in enumerate(((110, 7, 0), (116, 8, 4))):
            for k in range(-1, 11):
                x = k * gap + off
                b = bow_at(f, 2 + abs(x - 40) / 11 + row)
                hy = y - 3 + 5 * b
                back = ellipse(x + 2 * b, y + 6 + b, 4.2, 6 - 1.5 * b) & (YY < 120)
                head = ellipse(x - 2 * b, hy, 2, 2.4)
                img[grow(back | head)] = False
                img[(outline(back) & (YY < y + 5)) | head] = True
        frames.append(img)
    return frames


@scene(160)
def feanor():
    """The Oath, sworn by torchlight in Tirion."""
    n = 16
    c = 31
    face = blob((c + 0.5, 31), (c + 5.6, 32.6), (c + 7, 38), (c + 6.4, 44), (c + 4, 49.5), (c + 0.5, 53), (c - 3, 49.5), (c - 5.4, 44), (c - 6, 38), (c - 4.6, 32.6))
    features = pen([(26, 39), (29, 40)], [(34, 40), (37, 39)]) | rect(27, 42, 29, 43) | rect(34, 42, 36, 43)
    features |= pen([(32, 43), (32, 46), (31, 46)], [(30, 49), (33, 49)])
    tunic = poly((c - 4, 52), (c + 5, 52), (c + 16, 57), (c + 19, 64), (c + 15, 70), (c + 14, 104), (c - 13, 104), (c - 14, 70), (c - 18, 64), (c - 15, 57))
    arm = brush([(45, 60), (53, 54), (52, 41)], 8, 7, 5)
    left_arm = brush([(17, 60), (13, 72), (18, 82)], 8, 7, 5)
    sword = poly((50.4, 34), (50.8, 8), (52, 2), (53.2, 8), (53.6, 34)) | rect(46, 34, 58, 36) | rect(51, 36, 53, 44)
    sons = [(4, 96, 70), (13, 101, 78), (22, 105, 84), (33, 107, 88), (43, 105, 83), (54, 101, 76), (63, 96, 68)]
    jewels = [(25, 33), (32, 30), (38, 33)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        pulse = 0.5 + 0.5 * math.sin(t)
        # The light of the Silmarils goes out in rays.
        a = np.arctan2(YY - 32, XX - c)
        r = np.hypot(XX - c, YY - 32)
        rays = np.sin(a * 14 + 0.6 * math.sin(t)) > 0.1
        img = dither(np.clip(np.where(rays, 0.78, 0.36) + 0.06 * pulse - r / 92, 0, 0.8))
        # Hair that streams in the wind.
        wind = 2 * math.sin(t)
        hair = blob((c - 6, 33), (c, 27), (c + 7, 33), (c + 9, 44), (c + 10, 58), (c + 5, 56), (c - 5, 56), (c - 12, 60 + wind), (c - 22, 55 + wind), (c - 14, 52), (c - 20, 45 - wind * 0.6), (c - 10, 43))
        cloak = poly((c - 14, 56), (c + 15, 56), (c + 22, 108), (c - 20 + wind, 108), (c - 28 + wind, 92), (c - 20, 74))
        img[grow(grow(cloak))] = False
        img[cloak] = dither(np.clip(0.22 + 0.16 * np.sin(XX * 0.8 + YY * 0.07 + t), 0, 1))[cloak]
        img[outline(cloak)] = True
        img[grow(hair)] = False
        img[hair] = (np.sin(YY * 1.1 + (XX - c) * 0.35 + t) > 0.86)[hair]
        img[outline(hair)] = True
        for m, tone in ((left_arm, 0.6), (tunic, 0.5)):
            img[grow(m)] = False
            img[m] = dither(np.clip(tone + 0.4 - np.abs(XX - c + 6) / 26, 0.12, 1))[m]
            img[outline(m)] = True
        # The star of his house.
        img[np.hypot(XX - c, YY - 72) < 11] = False
        for k in range(8):
            b = k * math.pi / 4
            long = 10 if k % 2 == 0 else 6.4
            tip = (c + 0.5 + long * math.sin(b), 72.5 - long * math.cos(b))
            side = (2 * math.cos(b), 2 * math.sin(b))
            img[poly((c + 0.5 - side[0], 72.5 - side[1]), tip, (c + 0.5 + side[0], 72.5 + side[1]))] = True
        img[rect(c - 14, 86, c + 15, 89)] = False
        img[rect(c - 13, 87, c + 14, 88)] = True

        img[grow(rect(c - 2, 47, c + 4, 54))] = False
        img[rect(c - 2, 47, c + 4, 57)] = dither(np.full((H, W), 0.5))[rect(c - 2, 47, c + 4, 57)]
        frame = blob((c + 0.5, 26), (c + 8, 30), (c + 10.4, 40), (c + 9.4, 55), (c + 5, 54), (c - 4, 54), (c - 8.6, 55), (c - 9.6, 40), (c - 7, 30))
        img[grow(frame)] = True
        img[frame] = False
        img[grow(face)] = False
        img[face] = True
        img[face & (XX > c + 4) & ((XX + YY) % 2 == 0)] = False
        img[features] = False
        img[grow(arm)] = False
        img[arm] = dither(np.full((H, W), 0.75))[arm]
        img[outline(arm)] = True
        # His sword, bright as a flame.
        lick = (np.abs(XX - 52) < 3.4 + 1.6 * np.sin(YY * 0.7 + 2 * t) + np.sin(YY * 1.7 + 4 * t)) & (YY < 33)
        img[grow(lick)] = False
        img[lick] = dither(np.full((H, W), 0.5))[lick]
        img[grow(sword)] = False
        img[sword] = True
        hand = ellipse(52, 40, 3, 2.6)
        img[grow(hand)] = False
        img[hand] = True

        # The circlet with the three jewels.
        band = pen([(24, 35), (28, 33), (32, 32), (36, 33), (39, 35)])
        img[grow(band)] = False
        img[band] = True
        for k, (x, y) in enumerate(jewels):
            img[ellipse(x, y, 2.6, 2.6)] = False
            img[rect(x - 1, y - 1, x + 2, y + 2)] = True
            reach = (7 if k == 1 else 5) + round(math.sin(2 * t + k * 2))
            for i in range(2, reach):
                for dx, dy in ((0, -i), (-i * 0.7, -i * 0.7), (i * 0.7, -i * 0.7)):
                    img[rect(round(x + dx) - 1, round(y + dy), round(x + dx) + 2, round(y + dy) + 1)] = False
                    put(img, round(x + dx), round(y + dy))

        # Seven swords answer his.
        for k, (x, y, top) in enumerate(sons):
            lift = min(max(math.sin(t) * 1.4 + 0.5, 0), 1) * 5
            lean = (x - 33) * 0.1
            blade = poly((x + 2, y), (x + 2.6 + lean, top + 4 - lift), (x + 3.6 + lean, top - lift), (x + 4.6 + lean, top + 4 - lift), (x + 5, y))
            guard = pen([(x, y - 2), (x + 7, y - 2)])
            img[grow(blade) | grow(guard)] = False
            img[blade | guard] = True
            img[rect(x + 3, y - 12, x + 4, y - 2) & blade] = False
            head = blob((x - 4, y + 22), (x - 4.5, y + 8), (x - 1, y + 2), (x + 3.5, y + 5), (x + 5, y + 12), (x + 7, y + 24))
            img[grow(head)] = False
            img[head] = False
            img[outline(head)] = True
        frames.append(img)
    return frames


@scene(190)
def mandos():
    """The Doom of the Noldor, spoken on the shore of Araman."""
    n = 24
    rng = random.Random(77)
    stars = [(rng.randrange(W), rng.randrange(0, 60), rng.random()) for _ in range(44)]
    rock = poly((28, 121), (30, 92), (27, 84), (33, 78), (41, 75), (56, 74), (64, 79), (68, 78), (68, 121))
    hood = blob((47, 12), (53, 15), (55, 23), (52, 29), (44, 30), (40, 25), (41, 17))
    hollow = blob((43, 18), (47, 17), (49, 22), (47, 27), (43, 26), (41.4, 22))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        pulse = 0.5 + 0.5 * math.sin(t)
        # Cold light of the north behind him.
        img = np.zeros((H, W), bool)
        curtain = np.zeros((H, W))
        for k, (y0, amp, tall) in enumerate(((58, 7, 46), (44, 6, 34))):
            hem = y0 + amp * np.sin(XX / 11 + t + k * 2.2) + 2 * np.sin(XX / 4.6 - t)
            up = (hem - YY) / tall
            folds = 0.72 + 0.28 * np.sin(XX / 2.4 + 2.4 * np.sin(XX / 11 + t + k * 2))
            curtain = np.maximum(curtain, np.where(up > 0, np.clip(0.8 - up, 0, 1) * folds, 0))
        img |= dither(np.clip(curtain, 0, 0.75))
        for x, y, p in stars:
            if curtain[y, x] < 0.06 and math.sin(t + p * 50) > -0.75:
                star(img, x, y, int(p > 0.85))
        # The sea, and the far ice.
        sea = YY > 66
        img[sea] = (np.sin(YY * 1.5 + 1.6 * np.sin(XX / 6 + t) + XX * 0.06) > 0.84)[sea]
        ice = (YY > 66 - 4 * np.abs(np.sin(XX / 5 + 0.5)) - 2 * np.abs(np.sin(XX / 2.3))) & (YY < 68)
        img[grow(ice)] = False
        img[ice] = True

        # Mandos: a shape of night, taller than the hills.
        sway = 1.5 * math.sin(t)
        robe = poly((43, 27), (52, 27), (59, 36), (62, 54), (66 + sway, 80), (30 + sway * 0.5, 84), (36, 58), (37, 38))
        sleeve = poly((41, 34), (45, 44), (30, 48), (17, 51 + sway * 0.6), (15, 43), (12, 38.5), (26, 36))
        cape = poly((56, 32), (64, 46), (72, 58 + 2 * sway), (72, 80), (60, 80))
        finger = brush([(16, 40), (10, 38.5), (5, 37.6)], 2.6, 2, 1)
        figure = robe | sleeve | cape | hood
        img[grow(grow(figure | finger))] = False
        img[outline(figure)] = True
        img[(outline(robe) | outline(hood)) & (sleeve & ~outline(sleeve))] = False
        folds = pen([(47, 48), (45, 64), (41, 82)], [(53, 40), (55, 60), (54, 81)], [(59, 50), (61, 66), (61, 80)], [(30, 40), (22, 46)], [(37, 39), (31, 46)])
        img[folds & figure] = True
        img[finger] = True
        img[hollow] = False
        img[outline(hollow) & hood] = True
        glare = pulse > 0.15
        img[rect(43, 22, 45, 23) | rect(46, 22, 48, 23)] = glare
        # His voice goes over the water.
        for k in range(3):
            b = (q * 2 + k / 3) % 1
            ring = np.abs(np.hypot((XX - 8) * 1.0, (YY - 38) * 1.1) - 4 - b * 26) < 0.6
            img[ring & (XX < 14) & ((XX + YY) % 2 == 0) & ~grow(figure | finger) & (b < 0.85)] = True

        img[grow(rock)] = False
        img[rock] = dither(np.where(np.sin(XX * 0.55 + YY * 0.33) + np.sin(XX * 0.2 - YY * 0.5) > 0.5, 0.36, 0.06))[rock]
        img[outline(rock)] = True

        # The host of the Noldor goes by with torches, and some look back.
        shore = YY > 98 + 2.2 * np.sin(XX / 13) + 0.6 * np.sin(XX / 2.4)
        img[grow(shore)] = False
        img[shore] = dither(np.full((H, W), 0.12))[shore]
        img[shore & ~shift(shore, 0, 1)] = True
        for row, (y0, gap, off) in enumerate(((99, 12, 0), (109, 12, 6))):
            for k in range(-1, 7):
                x = round(W - (k + q) * gap - off)
                y = y0 + round(2 * math.sin(x / 13))
                step = (f + k) % 4 < 2
                looks_back = (k + row) % 3 == 1
                rows = ["..##.", ".###.", "..##.", ".###.", "####.", "####.", ".###.", ".#.#." if step else "..#.."]
                if looks_back:
                    rows = [rows[0][::-1], rows[1][::-1], *rows[2:]]
                elf = np.zeros((H, W), bool)
                sprite(elf, rows, x, y)
                torch = rect(x - 2, y, x - 1, y + 6)
                flame = [(x - 2, y - 1), (x - 2, y - 2), (x - 1 - 2 * ((f + k) % 2), y - 2), (x - 2, y - 3 - (f + k) % 2)]
                img[grow(elf) | grow(torch)] = False
                img[rect(x - 4, y - 5, x + 1, y)] = False
                img[elf | torch] = True
                for px, py in flame:
                    put(img, px, py)
        frames.append(img)
    return frames


@scene(190)
def valinor():
    """Taniquetil, and a white ship that leaves the Haven of the Swans."""
    n = 20
    peak = np.interp(XX, [0, 8, 16, 23, 29, 34, 38, 45, 52, 60, 68], [66, 58, 46, 34, 20, 8, 19, 33, 44, 56, 64])
    slope = np.gradient(peak, axis=1)
    rng = random.Random(21)
    stars = [(rng.randrange(W), rng.randrange(0, 52), rng.random()) for _ in range(42)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        bob = round(0.9 * math.sin(t))
        a = np.arctan2(YY - 9, XX - 34)
        r = np.hypot(XX - 34, YY - 9)
        rays = np.sin(a * 12 + t) > 0.2
        img = dither(np.clip(np.where(rays, 0.75, 0.42) - r / 44, 0, 0.8))
        for x, y, p in stars:
            if r[y, x] > 32 and math.sin(t + p * 50) > -0.8:
                star(img, x, y, int(p > 0.85))
        mountain = YY > peak
        img[grow(mountain)] = False
        rock = np.sin(XX * 0.8 + YY * 0.5) + np.sin(XX * 0.3 - YY * 0.65)
        snow = YY < peak + 24 - np.abs(XX - 34) * 0.3 + 3 * np.sin(XX * 0.9)
        img[mountain] = dither(np.where(slope < 0, np.where(snow, np.where(rock > 1.3, 0.75, 1.0), 0.55), np.where(snow, 0.45, 0.16)))[mountain]
        img[mountain & ~shift(mountain, 0, 1)] = True
        # The halls of Manwe on the summit.
        hall = rect(31, 6, 38, 12) | poly((30, 6), (34.5, 2), (39, 6))
        img[grow(hall)] = False
        img[hall] = True
        for x in (32, 34, 36):
            img[rect(x, 8, x + 1, 12)] = False
        star(img, 34, 1, 2 + (f % 10 < 3))
        # Eagles ride the wind beneath it.
        for k in range(2):
            b = t + k * math.pi
            x, y = 34 + 23 * math.cos(b), 34 + 6 * math.sin(b) + k * 5
            up = (f // 2 + k) % 4 < 1
            bird = pen([(x - 4, y - 1 - up), (x - 2, y - up), (x, y + 1), (x + 2, y - up), (x + 4, y - 1 - up)]) | pen([(x - 1, y + 1), (x + 1, y + 1)])
            img[grow(bird)] = False
            img[bird] = True

        # Low hills with the lamps of Alqualonde, and the arch of living rock.
        coast = YY > 69 - 3 * np.sin(XX / 9 + 1)
        img[grow(coast)] = False
        img[coast] = dither(np.full((H, W), 0.14))[coast]
        img[coast & ~shift(coast, 0, 1)] = True
        for k, (x, tall, w) in enumerate(((4, 17, 4), (10, 11, 5), (17, 21, 4), (23, 12, 5), (48, 13, 5), (54, 20, 4), (60, 12, 5), (65, 16, 4))):
            m, top = spire(x, 80, w, tall, 6)
            img[grow(m)] = False
            img[m] = (XX <= x)[m] | dither(np.full((H, W), 0.5))[m]
            img[outline(top)] = True
            for y in range(80 - tall + 3, 78, 5):
                img[rect(x, y, x + 1, y + 2)] = (f + k * 3 + y) % 20 < 3
        water = YY >= 80
        img[water] = False
        ripple = np.sin(YY * 1.7 + 1.4 * np.sin(XX / 6 + t) + XX * 0.05) > 0.8
        img[water] = ripple[water]
        path = water & (np.abs(XX - 34) < 3 + (YY - 80) * 0.22) & (YY.astype(int) % 2 == 0)
        img[path] = (np.sin(XX * 0.8 + YY * 2 - 2 * t) > -0.5)[path]
        outer = np.hypot((XX - 33.5) / 33, (YY - 84) / 26)
        gate = (outer < 1) & (np.hypot((XX - 33.5) / 25, (YY - 84) / 18.5) > 1) & (YY < 85) & (YY > 56)
        gate |= rect(0, 82, 10, 90) | rect(58, 82, 68, 90)
        img[grow(gate)] = False
        img[gate] = dither(np.where(np.sin(XX * 0.7 + YY * 0.9) > 0.3, 0.7, 0.38))[gate]
        img[outline(gate)] = True
        for x in (6, 33, 60):
            y = 64 if x == 33 else 76
            img[ellipse(x + 0.5, y, 3, 3)] = False
            star(img, x, y, 1 + ((f + x) % 6 < 3))

        # The swan ship.
        y = 106 + bob
        hull = blob((13, y - 4), (17, y + 3), (26, y + 7), (42, y + 7), (52, y + 3), (59, y - 7), (54, y - 2), (44, y), (28, y), (19, y - 1))
        neck = brush([(16, y + 2), (9, y - 6), (10, y - 17), (16, y - 21), (19, y - 17)], 7, 4.4, 3.4, 3.4, 2.4) | poly((18, y - 19), (25, y - 15), (18, y - 14.6))
        wing = blob((30, y), (25, y - 9), (28, y - 20), (40, y - 29), (56, y - 31), (52, y - 24), (56, y - 21), (50, y - 16), (52, y - 11), (45, y - 8), (45, y - 1))
        img[grow(grow(hull | neck | wing))] = False
        img[wing] = True
        feathers = pen([(31, y - 4), (36, y - 14), (46, y - 22), (54, y - 25)], [(35, y - 3), (41, y - 12), (52, y - 18)], [(39, y - 2), (45, y - 9)])
        img[feathers] = False
        img[grow(hull) & wing] = False
        img[hull | neck] = True
        img[hull & (np.abs(YY - (y + 2.4 - ((XX - 36) / 24) ** 2 * 4)) < 0.6)] = False
        put(img, 16, y - 19, False), put(img, 17, y - 19, False)
        for k in range(4):
            x = 20 + k * 9
            oar = pen([(x, y + 4), (x + 4 + 2 * math.sin(2 * t), y + 11)])
            img[oar] = True
        for k in range(3):
            img[(np.abs(YY - (y + 9 + k * 2)) < 0.5) & (np.abs(XX - 58 - k * 3 - 2 * math.sin(t + k)) < 5 - k)] = True
        frames.append(img)
    return frames


@scene(150)
def balrog():
    """Durin's Bane: horns that sweep down past an open furnace of a mouth, and one small light below."""
    n = 16
    c = 33.5
    d = np.abs(XX - c)
    horn_line = [(36, 25), (44, 19), (55, 21), (62, 33), (62, 49), (56, 63), (50, 72), (48, 81)]
    widths = (7, 11, 12.5, 12, 10, 7.5, 5, 1.2)
    right = brush(horn_line, *widths)
    curve = spline(horn_line)
    xs, ys = np.array([p[0] for p in curve]), np.array([p[1] for p in curve])
    near = np.argmin((XX[..., None] - xs) ** 2 + (YY[..., None] - ys) ** 2, axis=-1)
    tx, ty = np.gradient(xs)[near], np.gradient(ys)[near]
    half = np.interp(near / (len(curve) - 1), np.linspace(0, 1, len(widths)), widths) / 2
    # -1 at the outer edge of the horn, 1 at the inner one.
    across = ((YY - ys[near]) * tx - (XX - xs[near]) * ty) / (np.hypot(tx, ty) + 1e-6) / half
    along = np.cumsum(np.hypot(np.gradient(xs), np.gradient(ys)))[near]
    lit_band = right & (across > 0.05) & ((along + 2.2 * across) % 4 > 1.5)
    outer_marks = right & (across < -0.15) & (across > -0.8) & ((along - 2 * across) % 4 < 1)
    horns, lit_band, outer_marks = right | flip(right), lit_band | flip(lit_band), outer_marks | flip(outer_marks)

    face = mirrored((0, 24), (3, 22), (8, 25), (12, 30), (12, 38), (9, 44), (9.4, 55), (7, 64), (3, 68), (0, 68))
    maw = mirrored((0, 43), (4.4, 42), (6.4, 45), (6, 51), (6.4, 57), (4.8, 62), (2, 64), (0, 64))
    eyes = pair((2.4, 38), (4.6, 35), (10, 32), (9.6, 36), (6, 38.6))
    throat = mirrored((0, 56), (12, 50), (19, 56), (20, 70), (14, 84), (0, 88))
    shoulder = pair((8, 30), (18, 20), (26, 18), (35, 24), (35, 121), (0, 121), (0, 60))
    veins = pen([(60, 70), (64, 76), (61, 83), (65, 90)], [(64, 76), (67, 74)], [(45, 88), (52, 92), (56, 88), (62, 94)], [(52, 92), (51, 99)], [(43, 60), (46, 66), (43, 72)], [(38, 70), (41, 76), (39, 82)])
    veins |= flip(veins)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        pulse = 0.5 + 0.5 * math.sin(t)
        # A storm of fire over his back.
        halo = 1.12 - np.hypot(XX - c, (YY - 16) * 1.15) / 46
        img = dither(np.clip(np.maximum(halo, (fire(51, q, 100, 96) - 0.46) * 1.4), 0, 1), levels=4)
        spread = 1.4 * math.sin(t)
        for s in (-1, 1):
            img[poly(*[(c + 0.5 + s * a, y) for a, y in ((24, 24), (27, 8 - spread), (30, -3), (36, -3), (36, 40))])] = False
        img[grow(shoulder)] = True
        img[shoulder] = False
        glow = dither(np.full((H, W), 0.3 + 0.4 * pulse))
        img[grow(veins) & shoulder & glow] = True
        img[veins & shoulder] = True
        for k in range(15):
            x = c + 0.5 + (k - 7) * 3.9
            base = 24 + max(0, abs(k - 7) - 4) * -1.2
            h = 20 - abs(k - 7) * 1.5 + 4.5 * math.sin(2 * t + k * 2.1)
            lean = (k - 7) * 0.9 + 2 * math.sin(2 * t + k)
            lick = poly((x - 3.4, base), (x - 1.6, base - h * 0.5), (x + lean, base - h), (x + 2, base - h * 0.45), (x + 3.4, base))
            img[grow(lick)] = False
            img[lick] = True

        # The throat glows between the horns.
        img[throat] = dither(np.clip(0.5 + 0.15 * pulse - np.hypot(d, (YY - 56) * 0.8) / 40 - 0.25 * (np.sin(YY * 0.9 - d * 0.5) > 0.2), 0, 0.6))[throat]
        img[grow(face)] = False
        img[face] = dither(np.clip(0.3 - d / 40, 0, 0.3))[face]
        img[outline(face) & (YY > 36)] = True

        img[grow(horns)] = False
        img[horns] = False
        img[outer_marks & ((XX + YY) % 2 == 0)] = True
        img[lit_band] = True
        img[outline(horns)] = True
        # The horns meet over the brow like a crown.
        img[pen([(34, 24), (34, 33)]) | pen([(33, 24), (33, 33)])] = True
        brow = pen([(35, 35), (39, 32), (45, 28)], [(35, 34), (39, 31), (44, 27)])
        brow |= flip(brow)
        img[grow(brow)] = False
        img[brow] = True
        img[grow(eyes)] = False
        img[eyes] = True
        for x in (27, 40):
            img[rect(x, 34, x + 1, 38) & eyes] = False
        snout = pen([(34, 37), (34, 40)], [(33, 37), (33, 40)], [(31, 40), (30, 39)], [(36, 40), (37, 39)])
        img[snout] = True

        # The maw.
        img[grow(grow(maw))] = False
        img[outline(grow(grow(grow(maw)))) & face] = True
        heat = np.clip(1.15 + 0.15 * pulse - np.hypot(d * 1.2, YY - 50) / 24 + 0.4 * (fire(54, q, 66, 30) - 0.6), 0.45, 1)
        img[maw] = dither(heat)[maw]
        for k, long in ((-4, 8), (-2, 4), (0, 3), (2, 4), (4, 8)):
            x = c + 0.5 + k * 1.35
            fang = poly((x - 1.3, 41), (x + 1.3, 41), (x, 43 + long))
            img[fang] = False
        for k, long in ((-3, 6), (-1, 3), (1, 3), (3, 6)):
            x = c + 0.5 + k * 1.35
            img[poly((x - 1.3, 66), (x + 1.3, 66), (x, 63 - long))] = False
        for k in range(12):
            r0 = random.Random(k)
            a = (r0.random() + q * 2) % 1
            put(img, c + r0.uniform(-6, 6) * (1 + a), 66 + a * 22)

        # Smoke rolls over the bridge.
        smoke = noise(55, 8, 6, 24 * q, rows=4)
        low = YY > 92 + 5 * np.sin(d / 7 + 1)
        img[low] = dither(np.clip((smoke - 0.42) * 1.5, 0, 0.5))[low]
        # You shall not pass.
        light = np.hypot(XX - 33.5, YY - 86)
        dark = (light < 12) | rect(20, 94, 49, 121)
        img[dark] = False
        ray = (np.abs(YY - 86) < 0.6) & (np.abs(XX - 33.5) < 17 + 3 * pulse)
        img[ray] = True
        img[(np.abs(light - 7 - pulse) < 0.6) & ((XX + YY) % 2 == 0)] = True
        for x in (33, 34):
            star(img, x, 86, 5 + f % 2)
        img[ellipse(33.5, 86, 1.8, 1.8)] = True
        robe = poly((31, 101), (37, 101), (40, 106), (43, 120), (25 + math.sin(t), 120), (28, 106))
        hair = blob((31, 97), (34, 95), (37, 98), (38, 104), (35, 107), (31, 104))
        arm = brush([(31, 104), (29, 100), (33, 96)], 3, 2.4, 2)
        blade = pen([(39, 106), (49, 99)]) | pen([(40, 103), (42, 107)])
        staff = rect(33, 88, 34, 101)
        wizard = robe | hair | arm | blade | staff
        img[grow(wizard)] = False
        img[wizard] = True
        img[pen([(34, 108), (34, 119)], [(31, 108), (29, 119)], [(37, 108), (39, 119)], [(31, 103), (33, 107), (37, 106)])] = False
        bridge = YY >= 118
        img[bridge & ((XX < 24) | (XX > 44))] = dither(np.full((H, W), 0.75))[bridge & ((XX < 24) | (XX > 44))]
        frames.append(img)
    return frames


def elendil_hilt(cx, guard, way):
    """The hilt of Narsil and Anduril, pommel down (way 1) or up (way -1): (metal, grip, engraving)."""

    def at(*points):
        return [(cx + x, guard + way * p) for x, p in points]

    # Slim arms that open into fans, a little towards the pommel.
    right = poly(*at((0, -2.6), (2.6, -1), (12, 0.4), (14.6, -1.6), (17.6, -2.8), (18.8, 0.6), (18.6, 4), (17, 6.4), (14.4, 4.6), (12, 3), (3, 3), (0, 3.4)))
    left = poly(*at((0, -2.6), (-2.6, -1), (-12, 0.4), (-14.6, -1.6), (-17.6, -2.8), (-18.8, 0.6), (-18.6, 4), (-17, 6.4), (-14.4, 4.6), (-12, 3), (-3, 3), (0, 3.4)))
    grip = poly(*at((-2.2, 3), (2.2, 3), (2.6, 9), (2.2, 15), (-2.2, 15), (-2.6, 9)))
    pommel = poly(*at((-2.6, 15), (2.6, 15), (2.4, 17), (2, 20), (2.8, 23.6), (6.6, 26.6), (6, 28.6), (3.6, 30.4), (0, 31), (-3.6, 30.4), (-6, 28.6), (-6.6, 26.6), (-2.8, 23.6), (-2, 20), (-2.4, 17)))
    engraving = pen(at((-0.5, 21), (-0.5, 29))) | pen(at((-0.5, 25), (-3, 28))) | pen(at((-0.5, 25), (2, 28))) | pen(at((-3, 17), (2, 17)))
    for x in (-17, 16):
        engraving |= pen(at((x, 0), (x, 3)))
    return left | right | pommel, grip, engraving


@scene(130)
def anduril():
    """The shards come together, and the Flame of the West is lit."""
    n = 32
    cx, top, guard = 34, 4, 82
    blade = poly((cx - 4.6, guard), (cx - 3.9, top + 9), (cx, top), (cx + 3.9, top + 9), (cx + 4.6, guard))
    fuller = rect(cx - 0.5, top + 16, cx + 0.5, guard - 2)
    metal, grip, engraving = elendil_hilt(cx, guard, 1)
    whole = blade | metal | grip
    # The wrapping of the grip is dark, with turns that catch the light.
    wrap = (grip & ~outline(grip) & ((XX + 2 * YY).astype(int) % 5 > 1)) | engraving
    cuts = [(22, 2.2), (36, -2.4), (49, 1.8), (61, -2), (73, 2.4)]
    piece = np.zeros((H, W), int)
    for y, slant in cuts:
        piece += YY > y + slant * np.sin((XX - cx) * 0.9) + (XX - cx) * slant * 0.2
    apart = [(-6, -2, -0.5), (9, -3, 0.45), (-10, -1, 0.3), (8, 1, -0.55), (-7, 3, -0.25), (0, 5, 0)]
    runes = np.zeros((H, W), bool)
    glyphs = ["#.#", "##.", ".##", "#..", "..#"]
    for k, y in enumerate(range(top + 14, guard - 6, 5)):
        for j in range(3):
            for i, ch in enumerate(glyphs[(k * 2 + j * 3) % 5]):
                if ch == "#":
                    put(runes, cx - 2 + i + (i > 0), y + j)
    star_places = [(34 + 26 * math.cos(a), 46 + 34 * math.sin(a)) for a in np.linspace(-math.pi * 0.86, -math.pi * 0.14, 7)]
    frames = []
    for f in range(n):
        t = f / n * math.tau
        if f < 8:
            spread, flame = 1.0 + 0.06 * math.sin(f / 8 * math.tau), 0.0
        elif f < 14:
            spread, flame = (1 - (f - 7) / 6) ** 2, 0.0
        elif f < 26:
            spread, flame = 0.0, min(1, (f - 13) / 3)
        else:
            u = (f - 25) / 6
            spread, flame = u * u * (3 - 2 * u), max(0, 1 - (f - 25) / 3)
        img = np.zeros((H, W), bool)
        # The forge glows below, and rays stand around the finished blade.
        forge = np.clip((fire(201, f / n, 124, 34) - 0.5) * 2, 0, 1)
        img |= dither(forge)
        a = np.arctan2(YY - 46, XX - cx)
        r = np.hypot((XX - cx) * 1.3, (YY - 46) * 0.62)
        if flame:
            rays = np.where(np.sin(a * 16 + t * 2) > 0, 0.62, 0.3)
            img |= dither(np.clip((rays + 0.2 - r / 62) * flame, 0, 0.75))
        for k, (x, y) in enumerate(star_places):
            img[ellipse(x, y, 3.5, 3.5)] = False
            star(img, x, y, (2 if flame > 0.5 else 1) - ((f + k * 3) % 12 < 2))

        shards = np.zeros((H, W), bool)
        dark = np.zeros((H, W), bool)
        marks = np.zeros((H, W), bool)
        cut = np.zeros((H, W), bool)
        for k, (dx, dy, turn) in enumerate(apart):
            rows = (piece == k) & whole
            ys, xs = np.nonzero(rows)
            my, mx = ys.mean(), xs.mean()
            ang = -turn * spread
            # Look up each pixel in the whole sword.
            ux, uy = XX - mx - dx * spread, YY - my - dy * spread
            sx = np.round(mx + ux * math.cos(ang) - uy * math.sin(ang)).astype(int)
            sy = np.round(my + ux * math.sin(ang) + uy * math.cos(ang)).astype(int)
            ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
            sx, sy = np.clip(sx, 0, W - 1), np.clip(sy, 0, H - 1)
            m = ok & rows[sy, sx]
            shards |= m
            dark |= m & ((blade & (np.arange(W)[None, :] > cx))[sy, sx] | fuller[sy, sx])
            marks |= m & runes[sy, sx]
            cut |= m & wrap[sy, sx]
        if flame:
            # Fire licks along both edges.
            lick = 4 + 2.6 * np.sin(YY * 0.55 + 4 * t) + 1.8 * np.sin(YY * 1.3 + 8 * t)
            edge = np.interp(YY, [top, top + 9, guard], [0, 4, 4.5])
            aura = (np.abs(XX + 0.5 - cx) < edge + np.clip(lick, 1, None) * flame) & (YY < guard) & (YY > top - 5)
            img[grow(aura)] = False
            img[aura] = dither(np.full((H, W), 0.62))[aura]
        img[grow(shards)] = False
        img[shards] = True
        shade = dark & ((XX + YY) % 2 == 0) if flame < 0.5 else np.zeros((H, W), bool)
        img[shade] = False
        if flame > 0.3:
            img[marks] = False
        gleam = np.abs((XX * 0.5 + YY) - (f * 9 % 170)) < 2
        img[gleam & shards] = True
        img[cut] = False
        if f in (13, 14):
            flash = np.hypot(XX - cx, (YY - 46) * 0.6)
            img[(flash < (34 if f == 13 else 60)) & ~grow(shards)] = True
        for k in range(12):
            r0 = random.Random(k + 90)
            b = (r0.random() + f / n * 2) % 1
            put(img, r0.uniform(4, 64) + 3 * math.sin(b * 7 + k), 118 - b * 80, k % 2 == 0 or flame > 0)
        frames.append(img)
    return frames


@scene(180)
def narsil():
    """The sword that was broken, on the slopes of Orodruin."""
    n = 16
    c = 33.5
    blade = poly((c - 4.4, 36), (c + 5.4, 36), (c + 4.6, 82), (c + 0.5, 92), (c - 3.6, 82))
    piece = np.zeros((H, W), int)
    for y, teeth in ((54, (0, 3, -2, 4, 1)), (66, (3, -1, 3, 0, -3)), (76, (-2, 2, -1, 3, 1))):
        piece += YY > y + np.interp(XX, [28, 31, 33.5, 36, 39], teeth)
    drops = [0, 6, 13, 20]
    metal, grip, engraving = elendil_hilt(c + 0.5, 34, -1)
    hilt = metal | grip
    bands = (grip & ~outline(grip) & ((XX + 2 * YY).astype(int) % 5 > 1)) | engraving
    cone = poly((-6, 121), (8, 100), (20, 82), (27, 70), (30, 72), (37, 72), (40, 70), (47, 82), (59, 100), (74, 121))
    crags = YY > 111 + wave(XX, (2.4, 0.35, 1), (1.4, 0.9, 0), (0.8, 2.1, 2))
    ash = [(random.Random(k).uniform(0, W), random.Random(k + 40).random(), 1 + k % 2) for k in range(26)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        pulse = 0.5 + 0.5 * math.sin(t)
        # Orodruin: its fire lights the cloud from below.
        smoke = noise(211, 9, 8, 32 * q, rows=4)
        glow = 0.62 + 0.08 * pulse - np.hypot(XX - c, (YY - 70) * 0.8) / 58
        img = dither(np.clip(glow + 0.4 * (smoke - 0.5), 0, 0.7))
        plume = (np.abs(XX - c - 2 * np.sin(YY / 8 + t)) < 4 + (72 - YY) * 0.16) & (YY < 73)
        img[plume] = dither(np.clip(0.25 + (YY - 20) / 75 + 0.5 * (smoke - 0.5), 0, 1))[plume]
        img[grow(cone)] = False
        img[cone] = dither(np.clip(0.22 - np.abs(XX - c) / 180, 0.06, 1))[cone]
        img[outline(cone)] = True
        for side, bend in ((-1, 1.2), (1, 2.6)):
            stream = np.abs(XX - c - side * ((YY - 72) * 0.36 + 2 * np.sin(YY / 5 + bend))) < 1.1
            img[stream & cone & (np.sin(YY * 0.9 - 2 * t) > -0.6)] = True
        img[grow(crags)] = False
        img[crags] = False
        img[crags & ~shift(crags, 0, 1)] = True
        for x, p, speed in ash:
            y = ((p + speed * q) % 1) * 116
            put(img, (x + 3 * math.sin(y / 11 + x)) % W, y)

        # A dark field around the sword keeps its edges clean.
        parts = []
        for k, drop in enumerate(drops):
            sway = 0 if k == 0 else round(0.8 * math.sin(t + k * 1.6))
            parts.append((shift(blade & (piece == k), (0, 1, -1, 1)[k], drop + sway), drop + sway, (0, 1, -1, 1)[k]))
        clear = hilt.copy()
        for m, _, _ in parts:
            clear |= m
        img[grow(grow(grow(clear)))] = False
        sweep = q * 170 - 20
        for m, dy, dx in parts:
            img[m] = np.where(XX <= c + dx, True, dither(np.full((H, W), 0.5)))[m]
            img[outline(m)] = True
            img[m & (np.abs(XX - c - dx - 0.5) < 0.6) & (YY < 80 + dy) & (YY > 40)] = False
            img[m & (np.abs(YY + XX * 0.5 - sweep - 17) < 2)] = True
        img[hilt] = True
        img[bands] = False
        frames.append(img)
    return frames


def jewel(cx, cy, size, turn):
    """A cut gem that turns on its axis: (mask, brightness, edges). Its eight sides repeat after 1/8 of a turn."""
    planes = []
    for k in range(8):
        a = k * math.pi / 4
        planes.append((0.62 * math.cos(a), 0.78, 0.62 * math.sin(a), 0.74))
        planes.append((0.8 * math.cos(a + math.pi / 8), -0.6, 0.8 * math.sin(a + math.pi / 8), 0.72))
        planes.append((math.cos(a), 0.0, math.sin(a), 0.98))
    planes.append((0.0, 1.0, 0.0, 0.5))
    tilt, spin = 0.42, turn * math.tau / 8
    x, y = (XX - cx) / size, -(YY - cy) / size
    enter, face, light = np.full((H, W), -9.0), np.zeros((H, W), int), np.zeros((H, W))
    leave = np.full((H, W), 9.0)
    for i, (px, py, pz, dist) in enumerate(planes):
        qx, qz = px * math.cos(spin) - pz * math.sin(spin), px * math.sin(spin) + pz * math.cos(spin)
        ry, rz = py * math.cos(tilt) - qz * math.sin(tilt), py * math.sin(tilt) + qz * math.cos(tilt)
        norm = math.sqrt(qx**2 + ry**2 + rz**2)
        rest = dist - qx * x - ry * y
        # The view runs along z, from the viewer at +z.
        with np.errstate(divide="ignore", invalid="ignore"):
            depth = -rest / rz if abs(rz) > 1e-6 else np.where(rest >= 0, 9.0, -99.0)
        if rz > 1e-6:
            better = depth > enter
            enter, face = np.where(better, depth, enter), np.where(better, i + 1, face)
            light = np.where(better, 0.5 * (-0.5 * qx + 0.62 * ry + 0.6 * rz) / norm + 0.5, light)
        elif rz < -1e-6:
            leave = np.minimum(leave, depth)
        else:
            leave = np.where(rest < 0, -99.0, leave)
    mask = enter < leave
    edges = mask & ((face != shift(face, 1, 0)) | (face != shift(face, 0, 1)))
    return mask, light, edges


@scene(120)
def silmarils():
    """The three jewels, each before its fate: the sky, the sea and the fire of the earth."""
    n = 24
    gems = [(33.5, 30, 15, 0.0), (16.5, 72, 12.5, 0.33), (51, 72, 12.5, 0.66)]
    rng = random.Random(3)
    stars = [(rng.randrange(W), rng.randrange(0, 56), rng.random()) for _ in range(46)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        shine = np.zeros((H, W))
        for k, (x, y, size, phase) in enumerate(gems):
            a = np.arctan2(YY - y, XX - x)
            r = np.hypot(XX - x, YY - y)
            beam = 0.5 + 0.5 * np.sin(a * 12 + (1 if k % 2 else -1) * t + k)
            shine = np.maximum(shine, (0.72 + 0.06 * math.sin(2 * t + k * 2)) * (0.5 + 0.5 * beam) - (r - size * 0.6) / (34 if k == 0 else 26))
        for x, y, p in stars:
            if shine[y, x] < 0.05 and math.sin(t + p * 50) > -0.75:
                star(img, x, y, int(p > 0.85))
        # The sea on the left, the chasm on the right.
        split = 33.5 + 2 * np.sin(YY / 5)
        sea = (YY > 84 + 1.5 * np.sin(XX / 4 + t)) & (XX < split)
        img[sea] = (np.sin(YY * 1.25 + 1.7 * np.sin(XX / 5 + t) + XX * 0.08) > 0.35)[sea]
        land = (YY > 84 + np.abs(XX - 62) * 0.1 - 3 * np.sin(XX * 0.7)) & (XX >= split)
        flames = np.clip((fire(241, q, 122, 46) - 0.42) * 1.7, 0, 1)
        img[land] = dither(flames)[land]
        rift = np.abs(XX - split) < 1.6
        img[rift & (YY > 82)] = False
        img |= dither(np.clip(shine, 0, 0.8))
        for k, (x, y, size, phase) in enumerate(gems):
            mask, light, edges = jewel(x, y, size, q + phase)
            img[grow(grow(mask))] = False
            glow = np.clip(light * 1.15 - 0.12 + 0.35 * np.exp(-((np.hypot(XX - x, YY - y) / size) ** 2) * 5), 0.1, 1)
            img[mask] = dither(glow)[mask]
            img[edges] = False
            img[outline(mask)] = True
            for j, (dx, dy) in enumerate(((-0.45, -0.5), (0.5, -0.2), (0.1, 0.55))):
                if (f + k * 5 + j * 8) % 24 < 4:
                    sx, sy = round(x + dx * size), round(y + dy * size)
                    img[ellipse(sx, sy, 2, 2)] = False
                    star(img, sx, sy, 4 if (f + k * 5 + j * 8) % 24 in (1, 2) else 2)
        frames.append(img)
    return frames


@scene(160)
def alqualonde():
    """The first Kinslaying, on the quays under the lamps."""
    n = 16
    rng = random.Random(12)
    stars = [(rng.randrange(W), rng.randrange(0, 44), rng.random()) for _ in range(34)]
    # Fighters, 12 px high, in the two poses of a blow. They face right.
    strike = [
        ["..##....#..", ".####..#...", "..##..#....", ".#####.....", "####.......", "####.......", ".####......", ".##.##.....", "##...##....", "#.....#...."],
        ["..##.......", ".####......", "..##.......", ".####......", "#####......", "####.######", ".####......", ".###.......", "##.##......", "#...##....."],
    ]
    guard = [
        ["..##.#.....", ".####.#....", "..##..#....", ".####.#....", "#######....", "####.......", ".###.......", ".####......", ".##.#......", "##..##....."],
        ["..##.......", ".####...#..", "..##...#...", ".####.#....", "#####......", "####.......", ".####......", ".##.##.....", ".#...##....", "##....#...."],
    ]
    pairs = [(1, 84, 0), (24, 86, 3), (46, 84, 6)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        bob = round(0.8 * math.sin(t))
        img = np.zeros((H, W), bool)
        haze = np.clip(0.5 - np.abs(YY - 62) / 46 + 0.05 * np.sin(XX / 8 + t), 0, 0.45)
        img |= dither(haze)
        for x, y, p in stars:
            if haze[y, x] < 0.08 and math.sin(t + p * 50) > -0.75:
                star(img, x, y, int(p > 0.85))
        # The arch of the haven, far off, and the towers with their lamps.
        outer = np.hypot((XX - 33.5) / 24, (YY - 66) / 27)
        arch = (outer < 1) & (np.hypot((XX - 33.5) / 18, (YY - 66) / 20) > 1) & (YY < 66)
        img[grow(arch)] = False
        img[arch] = dither(np.where(np.sin(XX * 0.8 + YY) > 0, 0.5, 0.25))[arch]
        img[outline(arch)] = True
        for x, tall, w in ((3, 30, 5), (63, 34, 5)):
            m, top = spire(x, 66, w, tall, 8)
            img[grow(m)] = False
            img[m] = dither(np.where(XX <= x, 0.75, 0.25))[m]
            img[outline(m)] = True
            for y in range(66 - tall + 4, 62, 7):
                img[rect(x, y, x + 1, y + 3)] = (f + y) % 9 < 2
        img[ellipse(34, 39, 3.6, 3.6)] = False
        star(img, 34, 39, 2 + (f % 5 < 2))

        # A swan ship pulls at its ropes, with archers along the rail.
        y = 66 + bob
        hull = blob((11, y - 6), (15, y + 3), (25, y + 9), (45, y + 9), (57, y + 3), (63, y - 8), (58, y - 3), (46, y - 1), (26, y - 1), (17, y - 2))
        neck = brush([(14, y), (7, y - 9), (8, y - 21), (14, y - 25), (17, y - 21)], 7, 4.6, 3.6, 3.6, 2.6) | poly((16, y - 23), (23, y - 19), (16, y - 18.6))
        mast = rect(37, y - 36, 38, y)
        sail = poly(*spline([(39, y - 35), (52 + math.sin(t), y - 24), (51 + math.sin(t), y - 10)]), (39, y - 8))
        ship = hull | neck | mast | sail
        img[grow(grow(ship))] = False
        img[sail] = dither(np.clip(0.95 - (XX - 39) / 24 + 0.1 * np.sin(YY / 4 + t), 0.3, 1))[sail]
        img[outline(sail) | mast | neck | hull] = True
        img[hull & (np.abs(YY - (y + 3 - ((XX - 37) / 26) ** 2 * 5)) < 0.6)] = False
        put(img, 14, y - 23, False)
        for k, x in enumerate((21, 28, 47)):
            archer = np.zeros((H, W), bool)
            sprite(archer, ["..##..#", ".####..", "..##..#", ".######", "..##..#", "..##..#", ".####.#"], x, y - 8)
            img[grow(archer)] = False
            img[archer] = True
        # Arrows go over and back.
        for k in range(5):
            r0 = random.Random(k + 3)
            a = (r0.random() + q * 2) % 1
            x = 24 + 46 * a if k % 2 else 66 - 60 * a
            yy = y - 12 - 26 * a * (1 - a) + 30 * a * a + k * 2
            way = 1 if k % 2 else -1
            tilt = (-26 + 112 * a) / 46
            shaft = pen([(x, yy), (x - 5 * way, yy - 5 * tilt)])
            img[grow(shaft)] = False
            img[shaft] = True

        water = (YY > 73 + 0.8 * np.sin(XX / 5 + t)) & (YY < 94)
        img[water & ~grow(hull)] = (np.sin(YY * 1.7 + 1.4 * np.sin(XX / 6 + t)) > 0.75)[water & ~grow(hull)]

        # The quay, with lamps at its ends.
        quay = YY >= 94
        img[grow(quay)] = False
        img[quay] = dither(np.where(YY < 97, 1.0, 0.3))[quay]
        img[quay & (YY > 97) & (((XX.astype(int) + 6 * (YY.astype(int) // 6 % 2)) % 13 == 0) | (YY.astype(int) % 6 == 2))] = False
        for x, y0, phase in pairs:
            blow = ((f + phase) // 2) % 4
            lunge = 1 if blow in (1, 2) else 0
            left, right = np.zeros((H, W), bool), np.zeros((H, W), bool)
            sprite(left, strike[1 if blow in (1, 2) else 0], x + lunge, y0)
            sprite(right, [row[::-1] for row in guard[1 if blow in (2, 3) else 0]], x + 10 + (blow == 2), y0)
            img[grow(grow(left | right)) & (YY < 94)] = False
            img[left | right] = True
            if blow == 1:
                sx, sy = x + 12, y0 + 4
                img[ellipse(sx, sy, 3, 3)] = False
                star(img, sx, sy, 3)
        # What runs over the edge of the quay, into the dark below.
        for j, (x, w, long) in enumerate(((7, 2, 12), (10, 1, 18), (18, 1, 7), (30, 3, 15), (34, 1, 22), (37, 2, 9), (52, 2, 19), (56, 1, 11), (60, 1, 15))):
            end = 95 + long + 1.5 * math.sin(t + j * 1.7)
            run = rect(x, 95, x + w, end)
            img[grow(run) & (YY > 97)] = True
            img[run] = False
        # One goes over the edge of the ship.
        a = min(f / 9, 1)
        if f < 10:
            fx, fy = 55 + 7 * a, y - 8 + 30 * a * a
            tumble = np.zeros((H, W), bool)
            pose = [["..##.", ".####", "####.", "##.#."], ["#..#.", "####.", ".####", "..##."]][(f // 3) % 2]
            sprite(tumble, pose, round(fx), round(fy))
            tumble &= YY < 88
            img[grow(tumble)] = False
            img[tumble] = True
        elif f < 15:
            for s in (-1, 1):
                for k in range(3):
                    put(img, 63 + s * (f - 9) * (1 + k * 0.5), 86 - (3 - abs(f - 12)) * (2 + k))
        frames.append(img)
    return frames


@scene(120)
def ash_nazg():
    """The verse on the One Ring: its band turns, and the fire-letters come round."""
    verse = np.asarray(Image.open(MASKS / "ring_verse.png").convert("L")) / 255
    long = verse.shape[0] // 2
    step = 3
    n = long // step
    middle, radius = 59.5, 58.0
    left, right = 0, W
    rise = (YY - middle) / radius
    angle = np.arcsin(np.clip(rise, -0.999, 0.999))
    facing = np.cos(angle)
    band = (XX >= left) & (XX < right) & (np.abs(rise) < 0.985)
    rim = (XX < 2) | (XX >= W - 2)
    column = np.clip(((XX + 0.5) * 2).astype(int), 0, verse.shape[1] - 1)
    wide = np.zeros_like(verse)
    for dy in range(-5, 6):
        for dx in range(-5, 6):
            if dx * dx + dy * dy <= 26:
                wide = np.maximum(wide, np.roll(verse, (dy, dx), (0, 1)))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau * 8
        # Lines on the band come up from below, and shorten towards both edges.
        along = angle * radius * 1.04 + f * step
        row = np.round(along * 2).astype(int) % verse.shape[0]
        letters = (verse[row, column] > 0.5) & band
        # The letters keep a dark edge of 1 px, and the glow starts outside it.
        halo = (wide[row, column] > 0.4) & band & ~grow(letters)
        inside = shift(letters, 0, 2) | shift(letters, 0, 4) | shift(letters, 0, 6)
        inside &= shift(letters, 0, -2) | shift(letters, 0, -4) | shift(letters, 0, -6)
        halo &= ~inside
        # They kindle in the lower half, burn in the middle and die out above.
        heat = np.clip(1.25 - np.abs(YY - middle - 2) / 44, 0.12, 1)
        shimmer = 0.5 + 0.5 * np.sin(XX * 0.5 + YY * 0.35 - t) * np.sin(XX * 0.21 - YY * 0.5 + t)

        img = np.zeros((H, W), bool)
        sheen = 0.46 * np.exp(-(((rise + 0.62) / 0.16) ** 2)) + 0.3 * np.exp(-(((rise - 0.78) / 0.12) ** 2)) + 0.05
        img[band] = dither(sheen * (0.7 + 0.5 * np.sin((XX - left) / (right - left) * math.pi)))[band]
        glow = halo & dither(heat * (0.32 + 0.4 * shimmer))
        img[(wide[row, column] > 0.4) & band] = False
        img[glow] = True
        img[letters & (dither(np.clip(heat * 1.5 - 0.1, 0.25, 1)) | (heat > 0.6))] = True
        # Small flames stand on the hottest letters.
        tops = letters & ~shift(letters, 0, 1) & (heat > 0.8)
        for y, x in zip(*np.nonzero(tops)):
            h = 2.2 * math.sin(x * 1.9 + t * 2 + y * 0.3) + 1.2
            if letters[max(y - 9, 0) : y, x].any():
                continue
            for k in range(2, int(h) + 3):
                img[y - k, x] = True
        img[band & rim] = dither(np.clip(0.25 + facing * 0.9, 0, 1))[band & rim]
        img[band & (np.abs(np.abs(rise) - 0.97) < 0.014)] = True
        for k in range(14):
            r0 = random.Random(k + 400)
            a = (r0.random() + q * (3 + k % 3)) % 1
            x, y = r0.uniform(6, 62) + 3 * math.sin(a * 8 + k), 92 - a * 86
            if not letters[int(y), int(x) % W]:
                put(img, x, y)
        frames.append(img)
    return frames


@scene(150)
def palantir():
    """The seeing-stone of Orthanc: mist, then fire, then an Eye that looks for you."""
    n = 32
    cx, cy, size = 33.5, 50, 29
    r = np.hypot(XX - cx, YY - cy) / size
    ball = r < 1
    depth = np.sqrt(np.clip(1 - r**2, 0, 1))
    # Positions inside the glass, bent by its curve.
    bend = np.clip(0.62 + 0.38 * depth, 0.4, 1)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        wake = float(np.interp(f, [0, 7, 13, 23, 28, 32], [0, 0, 1, 1, 0, 0]))
        img = np.zeros((H, W), bool)
        # The stone lights the chamber from below and behind.
        a = np.arctan2(YY - cy, XX - cx)
        ray = 0.5 + 0.5 * np.sin(a * 14 + 2 * np.sin(t))
        img |= dither(np.clip((0.2 + 0.42 * wake) * (0.6 + 0.4 * ray) - (r - 1) * 0.5, 0, 0.6)) & ~ball
        for x in (2, 62):
            pillar = rect(x, 0, x + 5, 96) & ~grow(grow(ball))
            img[grow(pillar)] = False
            img[pillar] = dither(np.clip(0.55 - np.abs(YY - cy) / 90, 0.06, 1))[pillar]

        # Mist that turns in the glass.
        swirl = a + 2.6 * (1 - r) + t
        gx, gy = r * np.cos(swirl) * 2.6, r * np.sin(swirl) * 2.6
        mist = 0.5 + 0.28 * np.sin(gx * 2.1 + 1.3 * np.sin(gy * 1.7 + t)) + 0.22 * np.sin(gy * 3.1 - gx * 1.3 + 2 * t)
        tone = np.clip((mist - 0.52) * 1.5, 0, 0.75) * np.clip(1.25 - r, 0, 1)
        # Fire rises around the Eye.
        flames = np.clip((fire(251, q, cy + 34, 62) - 0.42) * 1.8, 0, 1)
        ex, ey = XX - cx - 3.4 * math.sin(2 * t) * wake, YY - cy
        wide, high = 21.0, 9.5 * wake + 0.01
        lid = (np.abs(ex / bend) / wide) ** 1.5 + (np.abs(ey / bend) / high) ** 1.25
        aura = np.clip(1.35 - 0.42 * lid, 0, 1) if wake > 0.05 else np.zeros((H, W))
        tone = np.maximum(tone * (1 - 0.8 * wake), np.maximum(flames * 0.8 * wake, aura * 0.75 * wake))
        img[ball] = dither(tone * np.clip(1.5 - r, 0, 1))[ball]
        if wake > 0.2:
            eye = (lid < 1) & ball
            img[grow(eye) & ball] = False
            iris = np.hypot(ex, ey * 0.92)
            streaks = np.sin(np.arctan2(ey, ex) * 22 + t * 2) > -0.2
            img[eye] = ((iris < 9) | streaks)[eye]
            slit = (np.abs(ex) / 2.1 + np.abs(ey) / (9.4 * wake + 0.1)) < 1
            img[grow(slit) & eye & (iris < 9)] = True
            img[slit & eye] = False
        # Black glass: a dark rim, a bright edge and two reflections.
        img[(r > 0.93) & ball] = False
        img[(np.abs(r - 1) < 0.022)] = True
        for bx, by, w, h, tilt in ((-13, -17, 6, 2.2, -0.75), (-19, -8, 2.2, 1.2, -1.1), (14, 19, 4, 1.1, -0.7)):
            ux, uy = XX - cx - bx, YY - cy - by
            vx, vy = ux * math.cos(tilt) - uy * math.sin(tilt), ux * math.sin(tilt) + uy * math.cos(tilt)
            spot = (vx / w) ** 2 + (vy / h) ** 2
            img[spot < 1.9] = False
            img[spot < 1] = True

        # A stand of black iron, with claws that hold the stone.
        foot = mirrored((0, 80), (9, 80), (12, 84), (7, 88), (5, 94), (8, 101), (17, 106), (20, 111), (0, 111))
        claws = np.zeros((H, W), bool)
        for s in (-1, 1):
            claws |= brush([(cx + 0.5 + s * 7, 88), (cx + 0.5 + s * 18, 84), (cx + 0.5 + s * 25, 74), (cx + 0.5 + s * 24, 66)], 4.4, 4, 3, 1)
        claws |= brush([(cx + 0.5, 88), (cx + 0.5, 78), (cx + 0.5, 70)], 4.4, 3.2, 1)
        stand = foot | claws
        img[grow(stand)] = False
        img[stand] = dither(np.clip(0.42 - np.abs(XX - cx + 5) / 60 + 0.2 * wake, 0.06, 1))[stand]
        img[outline(stand)] = True
        for y in (90, 97):
            img[rect(cx - 5, y, cx + 7, y + 1) & stand] = True
        # The cloth it was hidden under.
        cloth = YY > 108 + 2.4 * np.sin(XX / 5.5) + 1.2 * np.sin(XX / 2.3)
        img[grow(cloth)] = False
        img[cloth] = dither(np.clip(0.3 + 0.3 * np.sin(XX / 2.4 + YY / 9), 0.05, 0.7))[cloth]
        img[cloth & ~shift(cloth, 0, 1)] = True
        frames.append(img)
    return frames


@scene(150)
def bombadil():
    """Tom Bombadil hops along the Withywindle, and Old Man Willow does not like it."""
    n = 16
    cx = 41
    rng = random.Random(19)
    grass = [(rng.randrange(W), rng.randrange(101, 119)) for _ in range(26)]
    strands = [(x, long, x * 0.7) for x, long in ((-1, 30), (21, 50), (24, 34), (27, 22), (30, 10))]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        hop = abs(math.sin(t))
        up = round(7 * hop)
        side = 1 if math.sin(t) >= 0 else -1
        img = np.zeros((H, W), bool)
        # A bright morning with small clouds, and the Downs far away.
        sun = np.hypot(XX - 56, YY - 13)
        img |= dither(np.clip(0.62 - sun / 24, 0, 0.5))
        img[sun < 7] = True
        for x0, y, rx in ((64, 34, 8),):
            x = x0 + 2 * math.sin(t)
            img[ellipse(x, y, rx, 1.8) | ellipse(x - 1, y - 2, rx * 0.55, 2)] = True
        downs = YY > 62 - 6 * np.sin(XX / 13 + 2.4) - 2.5 * np.sin(XX / 5)
        img[grow(downs)] = False
        img[downs] = False
        img[downs & ~shift(downs, 0, 1)] = True

        # Old Man Willow: a grey trunk with a sour face, and hanging branches.
        trunk = blob((-8, 106), (-6, 70), (-8, 44), (2, 30), (13, 32), (19, 42), (17, 58), (20, 76), (25, 98), (32, 106))
        img[grow(trunk)] = False
        bark = np.sin(XX * 1.15 + 1.5 * np.sin(YY / 7)) > 0.72
        img[trunk] = (dither(np.clip(0.62 - XX / 44, 0.1, 1)) & ~bark)[trunk]
        img[outline(trunk)] = True
        glance = 1 if f % 16 in (3, 4, 5, 6, 7, 8) else 0
        for ex in (4, 13):
            socket = ellipse(ex, 51, 3.2, 2.4)
            img[grow(socket)] = False
            img[socket] = True
            img[rect(ex - 1 + glance, 50, ex + 1 + glance, 53)] = False
        img[grow(pen([(0, 45), (7, 49)], [(10, 49), (17, 45)]))] = False
        img[pen([(0, 45), (7, 48)], [(10, 48), (17, 45)])] = True
        mouth = blob((2, 66), (8, 62.5), (15, 66), (13, 69), (8, 66), (4, 69))
        img[grow(mouth)] = True
        img[mouth] = False
        knot = blob((7, 54), (11, 57), (9, 60), (6, 58))
        img[grow(knot)] = False
        img[knot] = True
        for k, (x, long, p) in enumerate(strands):
            sway = 2.2 * math.sin(t + p)
            leaf_line = [(x, 8 + (k * 5) % 13), (x + sway * 0.3, 22 + long * 0.3), (x + sway, 10 + long)]
            twig = brush(leaf_line, 1, 1)
            img[grow(twig) & ~grow(ellipse(4, 51, 3, 3) | ellipse(13, 51, 3, 3) | mouth)] = False
            img[twig & ((YY + k) % 4 < 3) & ~grow(ellipse(4, 51, 3, 3) | ellipse(13, 51, 3, 3) | mouth)] = True
        crown = YY < 18 + 6 * noise(261, 4, 4) - np.clip((XX - 22) * 0.9, 0, 60)
        img[grow(crown)] = False
        img[crown] = (noise(262, 2.4, 2.4) > 0.5)[crown]

        # The river, with lilies, and the path that Tom keeps hopping on.
        river = (YY > 78) & (YY < 95)
        img[river & ~grow(trunk)] = (np.sin(YY * 1.5 + 1.5 * np.sin(XX / 6 + t) + XX * 0.1) > 0.62)[river & ~grow(trunk)]
        for k, (x, y) in enumerate(((58, 83), (66, 90), (30, 90))):
            pad = ellipse(x + math.sin(t + k), y, 4.4, 1.5)
            img[grow(pad)] = False
            img[pad] = dither(np.full((H, W), 0.5))[pad]
            star(img, round(x + math.sin(t + k)), y - 2, 1)
        bank = YY > 96 + 1.4 * np.sin(XX / 8 + 1)
        img[grow(bank)] = False
        img[bank] = dither(np.full((H, W), 0.07))[bank]
        img[bank & ~shift(bank, 0, 1)] = True
        for x, y in grass:
            put(img, x, y), put(img, x + 1, y - 1)
        shadow = ellipse(cx, 111, 12 - 4 * hop, 2)
        img[shadow] = False

        # Tom: boots, coat, beard, hat and feather.
        y = 110 - up
        lean = 1.4 * math.sin(t)

        def part(m, tone=1.0):
            img[grow(m)] = False
            img[m] = dither(tone + 0 * XX)[m]
            img[outline(m)] = True

        kick = 5 * hop
        for s in (-1, 1):
            free = s == side
            fx, fy = cx + s * (5 + (kick if free else 0)), y - (3 * hop if free else 0)
            part(brush([(cx + s * 3.5, y - 19), (fx - s * 0.5, y - 9 - (2 * hop if free else 0))], 5, 5), 0.3)
            part(blob((fx - 4, fy - 12), (fx + 4, fy - 12), (fx + 4 + s, fy - 4), (fx + 4 + s * 4, fy - 1), (fx + 3 + s * 4, fy + 1.6), (fx - 4 + s * 3, fy + 1.6), (fx - 4 + s, fy - 4)), 1.0)
            img[pen([(fx - 3, fy - 9), (fx + 3, fy - 9)])] = False
        coat = blob((cx - 5 + lean, y - 40), (cx + 6 + lean, y - 40), (cx + 11, y - 30), (cx + 12, y - 18), (cx + 8, y - 15), (cx - 7, y - 15), (cx - 11, y - 18), (cx - 10, y - 30))
        part(coat, 0.42)
        img[pen([(cx - 10, y - 23), (cx + 11, y - 23)])] = True
        img[rect(cx - 1, y - 25, cx + 3, y - 21)] = True
        img[rect(cx, y - 24, cx + 2, y - 22)] = False
        swing = 3 * math.sin(t)
        part(brush([(cx + 7 + lean, y - 37), (cx + 15, y - 38 - swing), (cx + 20, y - 46 - swing)], 5.4, 4.6, 3.6), 0.6)
        part(brush([(cx - 6 + lean, y - 37), (cx - 13, y - 31), (cx - 12, y - 25 + swing * 0.5)], 5.4, 4.6, 3.6), 0.6)
        # White lilies on a leaf, for Goldberry.
        lx, ly = cx + 20, y - 49 - swing
        leaf = blob((lx - 9, ly), (lx, ly + 3), (lx + 9, ly), (lx + 4, ly + 4.6), (lx - 4, ly + 4.6))
        part(leaf, 0.5)
        for dx, dy in ((-5, -2), (0, -4), (5, -2)):
            bloom = poly((lx + dx - 3, ly + dy - 1.6), (lx + dx - 1, ly + dy), (lx + dx + 0.5, ly + dy - 3.6), (lx + dx + 2, ly + dy), (lx + dx + 4, ly + dy - 1.6), (lx + dx + 2.4, ly + dy + 2.4), (lx + dx - 1.4, ly + dy + 2.4))
            img[grow(bloom)] = False
            img[bloom] = True

        hx, hy = cx + 0.5 + lean * 1.6, y - 46
        beard = blob((hx - 6, hy + 1), (hx + 6, hy + 1), (hx + 7, hy + 8), (hx + 3 + lean, hy + 17), (hx - 2 + lean, hy + 18), (hx - 7, hy + 8))
        part(beard, 1.0)
        img[pen([(hx - 3, hy + 7), (hx - 2 + lean, hy + 15)], [(hx + 1, hy + 8), (hx + 1 + lean, hy + 16)], [(hx + 4, hy + 7), (hx + 3 + lean, hy + 13)])] = False
        face = ellipse(hx - 0.5, hy, 7, 5.8)
        part(face, 1.0)
        for s in (-1, 1):
            # Eyes creased with laughter.
            img[pen([(hx - 0.5 + s * 5, hy - 0.5), (hx - 0.5 + s * 3.4, hy - 2), (hx - 0.5 + s * 2, hy - 0.5)])] = False
        img[rect(round(hx) - 1, round(hy), round(hx) + 1, round(hy) + 2)] = False
        img[pen([(hx - 4, hy + 3), (hx - 2, hy + 5), (hx + 1, hy + 5), (hx + 3, hy + 3)])] = False
        if f % 8 < 4:
            img[rect(round(hx) - 2, round(hy) + 3, round(hx) + 2, round(hy) + 5)] = False
        brim = ellipse(hx - 0.5, hy - 5.4, 12, 2.2)
        hat = blob((hx - 7, hy - 6), (hx - 6.4, hy - 16), (hx - 3, hy - 20), (hx + 3, hy - 18), (hx + 5.6, hy - 15), (hx + 6.4, hy - 6))
        feather = brush([(hx + 5, hy - 8), (hx + 10, hy - 16), (hx + 9 + lean, hy - 26), (hx + 2 + 2 * lean, hy - 32)], 2, 4.6, 4, 0.8)
        part(feather, 1.0)
        img[pen([(hx + 5, hy - 8), (hx + 9.6, hy - 16), (hx + 8.6 + lean, hy - 25)])] = False
        part(hat, 0.5)
        img[rect(round(hx) - 7, round(hy) - 10, round(hx) + 7, round(hy) - 8) & hat] = True
        part(brim, 1.0)

        # He sings.
        for k in range(3):
            a = (q + k / 3) % 1
            nx, ny = round(hx - 13 - 9 * a + 2 * math.sin(a * 9)), round(hy + 2 - 26 * a)
            note = np.zeros((H, W), bool)
            sprite(note, ["..##", "..#.", "..#.", "###.", "###."] if k % 2 else [".####", ".#..#", ".#..#", "##.##", "##.##"], nx, ny)
            img[grow(note)] = False
            img[note] = True
        frames.append(img)
    return frames


@scene(180)
def erebor():
    """The Front Gate of Erebor, between its kings of stone."""
    n = 16
    c = 33.5
    d = np.abs(XX - c)
    helm = pair((15, 30), (15.5, 24), (18, 20), (21.5, 17), (25, 20), (27.5, 24), (28, 30), (27, 36), (16, 36))
    crest = pair((20, 20), (21.5, 10), (23, 20)) | pair((15.6, 25), (12, 18), (17.6, 21)) | pair((27.4, 25), (31, 18), (25.4, 21))
    body = pair((10.5, 48), (14, 42), (29, 42), (33, 48), (34, 92), (9.5, 92))
    beard = pair((15, 35), (28, 35), (29, 46), (26, 58), (21.5, 68), (17, 58), (14, 46))
    plaits = pen([(51, 40), (51, 52), (54, 64)], [(55, 40), (55, 66)], [(59, 40), (59, 52), (56, 64)], [(48, 46), (62, 46)], [(50, 54), (60, 54)])
    plaits |= flip(plaits)
    haft = pair((20.4, 66), (22.8, 66), (22.8, 93), (20.4, 93))
    axe = pair((21.5, 69), (14, 64.5), (12.2, 72), (13, 80), (21.5, 76), (30, 80), (30.8, 72), (29, 64.5))
    hands = pair((17.6, 82), (25.6, 82), (25.6, 87.5), (17.6, 87.5))
    plinth = pair((7.5, 92), (35, 92), (35, 104), (6.5, 104))
    frame = mirrored((0, 14), (6, 20), (9, 34), (9.6, 92), (0, 92))
    arch = mirrored((0, 22), (4, 27), (6, 38), (6.6, 92), (0, 92))
    doors = mirrored((0, 30), (3, 34), (4.4, 42), (4.8, 92), (0, 92))
    rock = noise(271, 7, 11) * 0.6 + noise(272, 3, 4) * 0.4
    snow = [(random.Random(k).uniform(0, W), random.Random(k + 9).random(), 1 + k % 2) for k in range(22)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        pulse = 0.5 + 0.5 * math.sin(t)
        # The mountain's face, and a little night above it.
        ridge = 7 + d * 0.24 - 4 * np.abs(np.sin(XX * 0.42))
        img = dither(np.clip(0.04 + 0.42 * rock - YY / 420, 0, 0.45)) & ~(np.abs(rock - 0.5) < 0.02)
        sky = YY < ridge
        img[sky] = False
        img[~sky & shift(sky, 0, 1)] = True
        for k in range(7):
            r0 = random.Random(k + 70)
            x, y = r0.randrange(W), r0.randrange(0, 6)
            if sky[y, x]:
                put(img, x, y, (f + k * 3) % 16 > 2)

        # Firelight pours out of the gate.
        img[grow(frame)] = False
        img[frame] = dither(np.full((H, W), 0.3))[frame]
        img[outline(frame)] = True
        for k in range(8):
            y = 30 + k * 8
            img[frame & ~arch & (np.abs(YY - y + (d - 6) * 1.2) < 0.7)] = True
        img[grow(arch)] = False
        glow = np.clip(0.5 + 0.12 * pulse + (YY - 60) / 90 - d / 22, 0.1, 1)
        img[arch] = dither(glow)[arch]
        img[doors] = dither(np.clip(glow + 0.3, 0, 1))[doors]
        img[grow(doors) & ~doors & arch] = False
        for y in (46, 60, 74):
            img[(np.abs(YY - y) < 0.6) & doors] = False
        img[(d < 0.6) & doors] = False

        # The kings.
        for m, tone in ((body, 0.34), (crest, 0.8), (helm, 0.62), (beard, 0.5)):
            img[grow(m)] = False
            img[m] = dither(np.clip(tone + 0.22 - np.abs(d - 15) / 40, 0.06, 1))[m]
            img[outline(m)] = True
        img[plaits & beard] = False
        mask_ = pair((17, 27), (21, 28.6), (21, 31), (17.6, 30)) | pair((26, 27), (22, 28.6), (22, 31), (25.4, 30))
        img[mask_] = False
        for x in (19, 24):
            for s in (-1, 1):
                img[rect(round(c + 0.5 + s * x) - (s > 0), 29, round(c + 0.5 + s * x) + (s < 0), 30)] = pulse > 0.2
        img[pair((21, 24), (22, 24), (22.6, 35), (20.4, 35))] = True
        for m in (haft, axe, hands):
            img[grow(m)] = False
            img[m] = True
        rune = pen([(53, 71), (55, 74), (57, 71)], [(55, 71), (55, 75)], [(50, 70), (50, 75)], [(60, 70), (60, 75)])
        img[rune | flip(rune)] = False
        img[grow(plinth)] = False
        img[plinth] = dither(np.full((H, W), 0.22))[plinth]
        img[outline(plinth)] = True
        for k in range(3):
            edge = pen([(44 + k * 8, 102), (47 + k * 8, 95), (50 + k * 8, 102)])
            img[(edge | flip(edge)) & plinth] = True

        # Braziers.
        for s in (-1, 1):
            x = c + 0.5 + s * 9
            bowl = poly((x - 3, 88), (x + 3, 88), (x + 1.6, 91.5), (x - 1.6, 91.5)) | rect(x - 0.5, 91, x + 0.5, 98)
            img[grow(bowl) | ellipse(x, 84, 4, 6)] = False
            img[bowl] = True
            for k in range(3):
                h = 8 + 2.4 * math.sin(2 * t + k * 2.1 + s)
                img[poly((x - 3 + k * 1.6, 88), (x - 1.6 + k * 1.6 + math.sin(2 * t + k), 88 - h + abs(k - 1) * 3), (x - 0.2 + k * 1.6, 88))] = True

        # The stair, and the River Running beneath it.
        for k in range(4):
            w = 7.4 + k * 1.3
            step = (d < w) & (YY >= 92 + k * 3) & (YY < 95 + k * 3)
            img[grow(step)] = False
            img[step] = (YY < 93.4 + k * 3)[step]
        river = YY >= 104
        img[river] = False
        flow = np.sin((YY - 104) * 1.3 - 2 * t + 0.6 * np.sin(XX * 0.35)) + 0.5 * np.sin(XX * 0.8 + YY * 0.4)
        img[river] = (flow > 0.85)[river]
        for k, x in enumerate((3, 17, 50, 64)):
            mouth = (np.abs(XX - x) < 2.6) & (YY > 98) & (YY < 106)
            img[grow(mouth)] = False
            img[mouth] = ((YY + XX * 2 - q * 16 * 2) % 5 > 1.4)[mouth]
        bridge = (YY >= 112 + (d / 34) ** 2 * 3) & (YY < 115 + (d / 34) ** 2 * 3)
        under = (YY >= 115 + (d / 34) ** 2 * 3) & (np.hypot((XX - c) / 24, (YY - 124) / 10) > 1)
        img[grow(bridge | under)] = False
        img[under] = dither(np.full((H, W), 0.5))[under]
        img[bridge] = True
        # Thirteen dwarves and a hobbit look up.
        for k in range(14):
            x = 1 + k * 4.8
            y = round(112 + ((x + 1.5 - c) / 34) ** 2 * 3) - 6 - ((f + k * 5) % 16 < 2)
            small = k == 13
            man = np.zeros((H, W), bool)
            sprite(man, ["...", "...", ".#.", "###", "###", "#.#"] if small else [".#.", "###", "###", "###", "###", "#.#"] if k % 3 else ["##.", ".##", "###", "###", "###", "#.#"], round(x), y)
            img[grow(man) & ~bridge] = False
            img[man] = True
        for x, p, speed in snow:
            y = ((p + speed * q) % 1) * 100
            put(img, (x + 3 * math.sin(y / 13 + x)) % W, y)
        frames.append(img)
    return frames


@scene(180)
def esgaroth():
    """Lake-town by night, and a shadow from the Lonely Mountain."""
    n = 24
    rng = random.Random(44)
    stars = [(rng.randrange(W), rng.randrange(0, 46), rng.random()) for _ in range(36)]
    peak = np.interp(XX, [0, 9, 17, 23, 28, 33, 37, 42, 49, 58, 68], [62, 54, 44, 34, 24, 13, 20, 29, 41, 53, 60])
    slope = np.gradient(peak, axis=1)
    houses = [  # x, width, eaves, height of the roof
        (1, 9, 76, 10), (10, 8, 72, 13), (18, 10, 77, 9), (27, 9, 70, 15), (36, 8, 76, 10), (43, 11, 73, 13), (54, 8, 77, 9), (61, 9, 72, 12),
    ]  # fmt: skip
    water_line = 92
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        mx, my = 53, 15
        moon = np.hypot(XX - mx, YY - my)
        img |= dither(np.clip(0.5 - (moon - 9) / 26, 0, 0.4))
        for x, y, p in stars:
            if moon[y, x] > 22 and math.sin(t + p * 50) > -0.75:
                star(img, x, y, int(p > 0.88))
        img[moon < 9] = True
        img[ellipse(50, 13, 2, 1.6) | ellipse(56, 18, 2.4, 1.8) | ellipse(54, 10, 1.2, 1)] = False
        mountain = YY > peak
        img[grow(mountain)] = False
        rock = np.sin(XX * 0.8 + YY * 0.45) + np.sin(XX * 0.31 - YY * 0.66)
        snow = YY < peak + 20 - np.abs(XX - 33) * 0.3 + 3 * np.sin(XX * 0.95)
        lit = slope > 0
        img[mountain] = dither(np.where(lit, np.where(snow, np.where(rock > 1.2, 0.7, 1.0), 0.45), np.where(snow, 0.4, 0.12)) * np.clip(1.5 - YY / 90, 0.4, 1))[mountain]
        img[mountain & ~shift(mountain, 0, 1)] = True
        # A red light wakes in the Gate.
        wake = max(0.0, math.sin(t - 0.6))
        gate = np.hypot((XX - 31) / 5, (YY - 50) / 4)
        img[gate < 1.6] &= ~dither(np.full((H, W), 0.8 * wake))[gate < 1.6]
        img[gate < 0.4 + 0.4 * wake] = True

        # Smaug crosses the moon.
        sx, sy = 92 - 116 * q, 17 + 5 * math.sin(q * 5)
        flap = math.cos(4 * t)
        body, _, near, _ = flying_dragon(sx, sy, 0.2 + 0.7 * flap, 0.5)
        beast = body | near
        img[grow(beast) & (moon >= 9)] = True
        img[beast] = False

        shore = (YY > 66 + 1.5 * np.sin(XX / 7)) & (YY < water_line)
        img[grow(shore)] = False
        img[shore] = False
        # The town: steep roofs, crooked chimneys and warm windows.
        town = np.zeros((H, W), bool)
        for k, (x, w, eaves, tall) in enumerate(houses):
            wall = rect(x, eaves, x + w, 88)
            roof = poly((x - 1.5, eaves + 1), (x + w * 0.5 - 1, eaves - tall), (x + w * 0.5 + 1, eaves - tall), (x + w + 1.5, eaves + 1))
            stack = rect(x + w - 3, eaves - tall * 0.8, x + w - 1, eaves)
            img[grow(wall | roof | stack)] = False
            img[stack] = True
            img[grow(roof)] = False
            img[roof] = (dither(np.where(XX < x + w / 2, 0.35, 0.8)) & (YY.astype(int) % 3 != 0))[roof]
            img[outline(roof)] = True
            img[wall] = dither(np.full((H, W), 0.14))[wall]
            img[rect(x, eaves, x + 1, 88) | rect(x + w - 1, eaves, x + w, 88)] = True
            for wx in range(x + 2, x + w - 2, 4):
                for wy in (eaves + 3, eaves + 9):
                    if wy < 85:
                        img[rect(wx - 1, wy - 1, wx + 3, wy + 4)] = False
                        img[rect(wx, wy, wx + 2, wy + 3)] = (f + wx * 3 + wy) % 24 > 2
            for j in range(3):
                a = (q * 2 + j / 3 + k * 0.17) % 1
                if k % 3 == 0:
                    put(img, x + w - 2 + 2 * math.sin(a * 6 + k) + 3 * a, eaves - tall * 0.8 - 1 - a * 14)
            town |= wall | roof
        deck = rect(0, 88, W, 90)
        img[grow(deck)] = False
        img[deck] = True
        for x in range(1, W, 5):
            img[rect(x, 90, x + 1, 96)] = True

        # The lake holds it all upside down.
        above = img.copy()
        for y in range(water_line, H):
            src = water_line - 2 - round((y - water_line) * 1.35)
            if src < 0:
                continue
            row = np.roll(above[src], round((1 + (y - water_line) * 0.08) * math.sin(y * 0.8 + t)))
            keep = (y % 3 != 0) & (np.sin(XX[y] * 0.5 + y * 1.3 + t) > -0.5)
            img[y] = row & keep
        for x in range(1, W, 5):
            img[rect(x - 1, 90, x + 2, 97)] = False
            img[rect(x, 90, x + 1, 97)] = True
        # A lantern boat goes home.
        bx = round(-22 + q * 112)
        by = 108 + round(0.7 * math.sin(2 * t))
        boat = poly((bx, by), (bx + 3, by + 5), (bx + 17, by + 5), (bx + 21, by - 1), (bx + 16, by + 1), (bx + 4, by + 1))
        man = np.zeros((H, W), bool)
        sprite(man, [".##.", ".##.", "####", ".###", ".##.", ".##.", ".##."], bx + 4, by - 6)
        pole = pen([(bx + 7, by - 9), (bx + 1, by + 9)])
        lamp = rect(bx + 18, by - 7, bx + 20, by - 4) | rect(bx + 19, by - 4, bx + 20, by)
        barrels = ellipse(bx + 11, by - 1, 1.7, 2) | ellipse(bx + 15, by - 1, 1.7, 2)
        img[grow(grow(boat | man | pole | lamp | barrels))] = False
        img[boat | man | pole | lamp | barrels] = True
        img[grow(barrels) & ~barrels & (YY < by)] = False
        for k in range(3):
            img[(np.abs(YY - (by + 8 + k * 3)) < 0.5) & (np.abs(XX - bx - 18 - 1.5 * math.sin(2 * t + k)) < 3 - k * 0.7)] = True
        frames.append(img)
    return frames


@scene(200)
def the_wall():
    n = 24
    rng = random.Random(11)
    top, foot = 34, 103
    stars = [(rng.randrange(W), rng.randrange(0, top - 8), rng.random()) for _ in range(26)]
    crest = top + np.round(wave(XX, (0.8, 0.5, 0), (0.7, 1.3, 2)))
    wall = YY >= crest

    # Slabs of ice: each column belongs to a facet with its own brightness.
    facets, x = np.zeros((H, W)), 0
    while x < W:
        w = rng.choice([5, 7, 8, 10, 12])
        shade, lean = rng.uniform(-0.17, 0.14), rng.uniform(-0.07, 0.07)
        facets[(XX + (YY - 60) * lean >= x)] = shade
        x += w
    ice = np.clip(0.93 - (YY - top) / (foot - top) * 0.52 + facets, 0.12, 0.96)
    cracks = np.zeros((H, W), bool)
    for x0 in (9, 27, 60):
        x, y = x0, top + rng.randrange(4, 14)
        for _ in range(rng.randrange(18, 34)):
            cracks[y, min(max(x, 0), W - 1)] = True
            y += 1
            x += rng.choice([-1, 0, 0, 0, 1])

    def roof(x0, x1, eave, peak):
        return poly((x0 - 1, eave), ((x0 + x1) / 2, peak), (x1 + 1, eave))

    castle = (
        rect(4, 88, 12, 110) | roof(4, 12, 88, 79)
        | rect(12, 98, 26, 110) | poly((11, 98), (14, 93), (24, 93), (27, 98))
        | rect(26, 84, 33, 110) | rect(25, 82, 34, 85)
        | rect(33, 101, 46, 110) | poly((32, 101), (35, 96), (44, 96), (47, 101))
        | rect(55, 92, 64, 110) | roof(55, 64, 92, 81)
    )  # fmt: skip
    for x in (25, 28, 31, 33):
        castle |= rect(x, 80, x + 1, 82)
    snowcap = castle & ~shift(castle, 0, 1)
    ground = YY >= 108 + np.round(wave(XX, (0.8, 0.15, 1)))
    lights = [(7, 92), (8, 99), (16, 102), (21, 102), (29, 88), (29, 96), (38, 104), (42, 104), (59, 96), (60, 103)]

    flakes = [(rng.uniform(0, W), rng.uniform(0, H), rng.choice([1, 1, 2]), rng.uniform(0, 6)) for _ in range(34)]
    frames = []
    for f in range(n):
        t = f / n * math.tau
        img = np.zeros((H, W), bool)
        for x, y, p in stars:
            if math.sin(t * (1 + int(p * 3)) + p * 40) > -0.75:
                put(img, x, y)
        img[ellipse(55, 10, 5.4, 5.4) & ~ellipse(52.6, 8.8, 4.9, 4.9)] = True

        img[wall] = dither(ice)[wall]
        img[wall & ~shift(wall, 0, 1)] = True
        img[cracks] = False

        # The lift runs up the ice beside the castle.
        lift_y = round(68 + 26 * math.cos(t))
        for y in range(top - 4, 108):
            put(img, 50, y, False)
            put(img, 53, y, y % 3 != 0 and img[y, 53])
        img[rect(48, top - 5, 55, top - 3)] = True
        img[rect(47, lift_y - 1, 55, lift_y + 7)] = False
        img[rect(48, lift_y, 54, lift_y + 6)] = True
        img[rect(49, lift_y + 1, 53, lift_y + 5)] = False
        img[rect(50, lift_y + 2, 52, lift_y + 5)] = True

        img[castle] = False
        img[snowcap] = True
        for i, (x, y) in enumerate(lights):
            put(img, x, y)
            if (f + i * 5) % 7:
                put(img, x, y + 1)

        img[ground] = True

        # Patrols: out and back in one loop.
        def patrol(x0, span, phase, y, ink, torch):
            u = (f / n + phase) % 1
            right = u < 0.5
            x = round(x0 + span * (2 * u if right else 2 - 2 * u))
            rows = WATCH_WALK[f % 2]
            sprite(img, rows if right else [row[::-1] for row in rows], x, y, ink)
            if torch:
                tx = x + 5 if right else x - 1
                for dy in (1, 2, 3, 4):
                    put(img, tx, y + dy, ink)
                put(img, tx, y - 1, ink)
                put(img, tx - (f % 2), y - 2, ink)

        ridge = int(crest.min())
        patrol(4, 12, 0.0, ridge - 6, True, True)
        patrol(27, 12, 0.35, ridge - 6, True, True)
        patrol(14, 12, 0.6, 111, False, True)
        patrol(38, 12, 0.15, 113, False, False)

        for x, y, speed, p in flakes:
            yy = (y + speed * f * H / n) % H
            xx = (x + 1.5 * math.sin(t + p)) % W
            if yy < 108:
                put(img, xx, yy)
        frames.append(img)
    return frames


def mask_file(name, w, h):
    """The silhouette scene_masks/<name>.png, scaled to fit w x h, as gray coverage."""
    img = Image.open(MASKS / f"{name}.png").convert("L")
    img.thumbnail((w, h), Image.Resampling.LANCZOS)
    return np.asarray(img) / 255


def banner(charge, n):
    """A hanging banner with charge (gray coverage) in light on a dark field."""
    bw, bh, tail = 54, 110, 14
    cloth = np.zeros((bh, bw))
    cy = (bh - tail) // 2 - charge.shape[0] // 2 + 1
    cx = (bw - charge.shape[1]) // 2
    cloth[cy : cy + charge.shape[0], cx : cx + charge.shape[1]] = charge
    by, bx = np.mgrid[0:bh, 0:bw]
    mid = np.abs(bx - (bw - 1) / 2) / (bw / 2)
    bottom = bh - 1 - tail * (1 - mid)
    inside = by <= bottom
    edge = np.minimum(np.minimum(bx, bw - 1 - bx), (bottom - by) * 0.86)
    frames = []
    for f in range(n):
        t = f / n * math.tau
        img = np.zeros((H, W), bool)
        for y in range(bh):
            sway = (y / bh) ** 1.3
            for x in range(W):
                phase = y / 15 - t + x / 26
                u = x - (W - bw) / 2 - sway * 3.4 * math.sin(phase)
                v = y - sway * 1.6 * math.sin(x / 11 - t + 1)
                ui, vi = int(round(u)), int(round(v))
                if not (0 <= ui < bw and 0 <= vi < bh and inside[vi, ui]):
                    continue
                light = sway * math.cos(phase)
                e = edge[vi, ui]
                if e < 1:
                    on = True
                elif 3 <= e < 4:
                    on = True
                elif cloth[vi, ui] >= 0.5:
                    on = True
                else:
                    on = 0.16 * light > THRESHOLD[y, x] if e >= 4 else False
                img[y + 6, x] = on
        img[rect(3, 2, 65, 5)] = True
        img[rect(4, 3, 64, 4)] = False
        img[ellipse(2.5, 3, 2.4, 2.4) | ellipse(64.5, 3, 2.4, 2.4)] = True
        frames.append(img)
    return frames


@scene(130)
def sigil_lannister():
    return banner(mask_file("lion", 47, 80), n=12)


@scene(200)
def weirwood():
    n = 16
    trunk = blob((18, 124), (13, 112), (20, 100), (22, 84), (20, 66), (17, 50), (26, 44), (34, 48), (42, 44), (50, 50), (47, 66), (45, 84), (48, 100), (56, 112), (50, 124))
    limbs = brush([(22, 58), (15, 46), (6, 38), (-2, 34)], 8, 5, 3, 2) | brush([(45, 58), (52, 46), (61, 40), (70, 34)], 8, 5, 3, 2)
    limbs |= brush([(29, 52), (26, 36), (19, 22), (17, 10)], 7, 4.5, 2.5, 1.5) | brush([(39, 52), (42, 36), (48, 24), (50, 9)], 7, 4.5, 2.5, 1.5)
    limbs |= brush([(25, 34), (32, 24), (33, 12)], 3, 2, 1) | brush([(13, 44), (10, 32), (4, 24)], 3, 2, 1) | brush([(55, 43), (58, 30), (64, 22)], 3, 2, 1)
    roots = brush([(20, 106), (12, 111), (2, 113)], 6, 4, 2) | brush([(48, 106), (56, 111), (67, 112)], 6, 4, 2) | brush([(30, 112), (26, 118), (18, 121)], 5, 3, 2)
    tree = trunk | limbs | roots
    clumps = [(8, 10, 13, 9), (26, 5, 14, 9), (46, 6, 15, 9), (62, 13, 11, 10), (4, 26, 9, 8), (64, 30, 8, 7), (34, 16, 9, 6), (17, 18, 8, 7), (51, 19, 8, 7)]
    leaves = np.zeros((H, W), bool)
    for x, y, rx, ry in clumps:
        leaves |= ellipse(x, y, rx, ry)
    leaf = leaves & (noise(91, 2.6, 2.6) + 0.15 * noise(92, 8, 8) > 0.5)
    # The face: heavy brows, eyes that weep sap, and a long mouth.
    brow = brush([(23.5, 66), (28, 65), (32, 69)], 2, 2.6, 1.6)
    eye = poly((24, 69), (28, 68), (32, 72.5), (28, 74.5), (25, 73))
    face = brow | eye
    face |= flip(face)
    face |= poly((33, 72), (35, 72), (36.5, 80), (34, 82), (31.5, 80))
    mouth = poly((26, 88), (30, 86), (34, 87.5), (38, 86), (42, 88), (39, 94), (34, 96.5), (29, 94))
    teeth = mouth & (YY < 91) & (XX.astype(int) % 3 == 0)
    tears = [(26, 74, 11), (29, 75, 17), (38, 75, 13), (41, 74, 19), (31, 95, 10), (36, 95, 13)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        mist = np.clip(0.34 - np.abs(YY - 92) / 70 + 0.08 * np.sin(XX / 9 + t), 0, 0.34)
        img = dither(mist)
        for x, w in ((4, 2), (11, 1), (57, 1), (63, 2)):
            img[rect(x - 1, 30, x + w + 1, 106)] = False
            img[rect(x, 30, x + 1, 106) & (YY.astype(int) % 6 != x % 6)] = True
        ground = YY > 109 + wave(XX, (1, 0.2, 1))
        img[ground] = dither(np.full((H, W), 0.15))[ground]
        img[grow(tree)] = False
        img[tree] = True
        side = tree & ~shift(tree, -3, 0)
        img[side] = dither(np.full((H, W), 0.5))[side]
        grain = trunk & (np.sin(XX * 1.2 + 1.4 * np.sin(YY / 7)) > 0.93) & ((YY < 62) | (YY > 98))
        img[grain] = False
        img[face | mouth] = False
        img[teeth] = True
        pulse = 1 if math.sin(t) > -0.3 else 0
        for x in (28, 39):
            img[rect(x, 71, x + 1 + 0, 72 + pulse)] = True
        for x, y, length in tears:
            reach = length + 2.5 * math.sin(t + x)
            for k in range(int(reach)):
                put(img, x + (k > 6) * (1 if x % 2 else -1), y + k, False)
        img[grow(leaf) & leaves] = False
        img[leaf] = True
        img[leaf & ((XX + 2 * YY).astype(int) % 5 == 0)] = False
        for i in range(11):
            r0 = random.Random(i + 11)
            a = (r0.random() + q) % 1
            x, y = r0.uniform(2, 66) + 5 * math.sin(a * 7 + i), 20 + a * 92
            shape_ = ((0, 0), (1, 0), (0, 1)) if (f + i) % 4 < 2 else ((0, 0), (1, 1), (0, 1))
            on = not tree[min(int(y), H - 1), int(min(max(x, 0), W - 1))]
            for dx, dy in shape_:
                put(img, x + dx, y + dy, on)
        frames.append(img)
    return frames


def flying_dragon(x, y, flap, scale=1.0):
    """A dragon in flight to the left: (body, far wing, near wing, ribs). flap goes from -1 (down) to 1 (up)."""

    def at(*points):
        return [(x + px * scale, y + py * scale) for px, py in points]

    w = scale
    body = brush(at((-21, -5), (-17, -7), (-12, -4), (-6, 0), (3, 1), (11, 3), (19, 1), (27, 5), (34, 2)), 2 * w, 2.5 * w, 3 * w, 6 * w, 7 * w, 4.5 * w, 2.6 * w, 1.6 * w, 0.7)
    body |= poly(*at((-20, -8.5), (-28, -4.5), (-28, -3), (-21, -2.5), (-17, -5)))
    body |= brush(at((-19, -7), (-14, -11)), 1.6 * w, 0.7) | brush(at((-21, -7), (-17, -12)), 1.4 * w, 0.6)
    body |= poly(*at((31, 4), (38, -2), (36, 5)))
    body |= brush(at((6, 3), (10, 8), (15, 8)), 3 * w, 1.6 * w, 1) | brush(at((-5, 2), (-5, 7), (-1, 9)), 2.4 * w, 1.5 * w, 1)
    tip = -26 * flap
    near = poly(*at((-7, -1), (-3, 0.45 * tip - 4), (3, tip - 3), (9, tip * 0.95), (15, 0.62 * tip - 1), (22, 0.5 * tip + 1), (17, 0.25 * tip + 1), (20, 0.08 * tip + 3), (12, 2), (8, 4), (2, 2)))
    far = poly(*at((-8, -2), (-12, 0.45 * tip - 4), (-12, 0.9 * tip - 3), (-6, 0.75 * tip - 2), (-3, 0.45 * tip), (2, 0.3 * tip), (2, 0)))
    ribs = pen(at((-5, -1), (3, tip - 3)), at((3, tip - 2), (16, 0.28 * tip + 1)), at((3, tip - 2), (10, 3)))
    return body, far, near, ribs


@scene(150)
def dragon_moon():
    n = 16
    mx, my, mr = 35, 42, 31
    craters = [(23, 30, 5, 4), (45, 24, 6, 4), (49, 49, 7, 6), (26, 58, 6, 4), (36, 38, 3, 2.4), (18, 46, 3, 3), (41, 65, 4, 2.5)]
    rng = random.Random(17)
    stars = [(rng.randrange(W), rng.randrange(0, 92), rng.random()) for _ in range(30)]
    castle = poly((0, 120), (0, 104), (8, 101), (14, 97), (20, 99), (22, 96), (46, 96), (52, 101), (60, 99), (68, 106), (68, 120))
    for x, w, y0, peak in ((23, 5, 86, 79), (30, 7, 80, 70), (39, 5, 84, 76), (16, 4, 92, 86), (45, 4, 90, 84)):
        castle |= rect(x, y0, x + w, 100) | poly((x - 1, y0), (x + w / 2, peak), (x + w + 1, y0))
    lights = [(25, 89), (33, 84), (33, 90), (41, 88), (18, 95), (47, 94), (36, 94), (29, 94), (12, 106), (50, 106), (24, 104), (40, 103)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = np.zeros((H, W), bool)
        for x, y, p in stars:
            if math.sin(t + p * 50) > -0.8:
                put(img, x, y)
        moon = ellipse(mx, my, mr, mr)
        img[ellipse(mx, my, mr + 2.5, mr + 2.5)] = False
        img[moon] = True
        for x, y, rx, ry in craters:
            c = ellipse(x, y, rx, ry)
            img[c] = dither(np.full((H, W), 0.8))[c]
        for cy, cx, rx, d in ((66, 12, 20, 2), (70, 58, 18, -2)):
            cloud = ellipse(cx + d * math.sin(t), cy, rx, 1.8) | ellipse(cx + 5 + d * math.sin(t), cy - 1.6, rx * 0.5, 1.8)
            img[cloud] = False
        # The wings beat: a quick stroke down and a slow one up.
        flap = math.cos(t + 0.5 * math.sin(t))
        body, far, near, ribs = flying_dragon(33, 44 + 2.2 * flap, 0.15 + 0.85 * flap, 1.0)
        img[far] = dither(np.full((H, W), 0.25))[far]
        edge = grow(body | near) & ~(body | near) & ~moon
        img[edge] = dither(np.full((H, W), 0.5))[edge]
        img[body | near] = False
        img[ribs & near & ((XX + YY) % 2 == 0)] = True
        img[grow(castle)] = False
        img[castle & ~shift(castle, 0, 1) & (XX > 8)] = True
        for i, (x, y) in enumerate(lights):
            if (f + i * 5) % 16 > 1:
                put(img, x, y), put(img, x, y + 1)
        frames.append(img)
    return frames


@scene(140)
def harrenhal():
    """Balerion the Black Dread burns the five towers of Harrenhal."""
    n = 16
    towers = [(7, 12, 66), (21, 11, 74), (34, 13, 60), (48, 11, 71), (61, 12, 64)]
    ground = YY > 112 + wave(XX, (0.8, 0.3, 0))

    def tower(x, w, top, seed):
        """Broken and melted: a ragged crown, a lean, and drips of stone."""
        rng = random.Random(seed)
        pts = [(x - w / 2 - 1, 116), (x - w / 2, top + 14), (x - w / 2 - 1, top + 5)]
        for k in range(6):
            pts.append((x - w / 2 + (k + 0.5) * w / 6, top + rng.uniform(-2, 8) + abs(k - 2.5) * 1.2))
        pts += [(x + w / 2 + 1, top + 8), (x + w / 2 - 0.5, top + 18), (x + w / 2 + 1, 116)]
        return poly(*pts)

    keep = [tower(x, w, top, i) for i, (x, w, top) in enumerate(towers)]
    walls = rect(0, 98, W, 116) & (YY > 98 + (XX.astype(int) % 5 < 2) * 2 + 2 * noise(97, 5, 5))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        beat = math.sin(t)
        # The sky is lit from below by the burning castle.
        smoke = 0.45 * (noise(95, 11, 10, 40 * q, rows=4) - 0.5)
        sky = np.clip(0.5 + (YY - 40) / 160 + smoke, 0.25, 0.9)
        img = dither(sky)
        blaze = np.clip((fire(96, q, 116, 64) - 0.42) * 2, 0, 1)
        img |= dither(blaze)

        # Balerion fills the sky: wings from edge to edge.
        lift = 2.5 * beat
        wing_r = poly((38, 22), (44, 11 - lift), (54, 1 - lift), (72, -4 - lift), (72, 34), (66, 27 + lift), (60, 37 + lift), (54, 28), (48, 35), (43, 29))
        wing_l = poly((27, 20), (21, 9 - lift), (12, 1 - lift), (-4, -4 - lift), (-4, 30), (3, 24 + lift), (8, 33 + lift), (14, 25), (20, 32), (25, 27))
        body = brush([(46, -4), (41, 8), (35, 20), (30, 28), (25, 33), (20, 37)], 7, 12, 14, 9, 6, 5)
        hx, hy = 17, 40
        head = blob((hx + 7, hy - 5), (hx + 2, hy - 6), (hx - 5, hy - 2), (hx - 10, hy + 2), (hx - 9, hy + 4), (hx - 2, hy + 2.5), (hx + 5, hy + 2))
        jaw = poly((hx + 5, hy + 1), (hx + 1, hy + 4), (hx - 4, hy + 9), (hx + 1, hy + 8), (hx + 7, hy + 3))
        horns = brush([(hx + 5, hy - 4), (hx + 10, hy - 9), (hx + 15, hy - 9)], 2.6, 1.8, 0.7) | brush([(hx + 3, hy - 5), (hx + 6, hy - 11), (hx + 11, hy - 13)], 2.2, 1.5, 0.6)
        claws = brush([(36, 26), (40, 34), (37, 38)], 5, 3, 1.5) | brush([(42, 22), (49, 30), (47, 36)], 5, 3, 1.5)
        beast = wing_l | wing_r | body | head | jaw | horns | claws
        img[grow(beast)] = True
        img[beast] = False
        for a, b in (((53, 2 - lift), (66, 26 + lift)), ((53, 2 - lift), (54, 27)), ((13, 2 - lift), (3, 23 + lift)), ((13, 2 - lift), (14, 24)), ((53, 2 - lift), (39, 21)), ((13, 2 - lift), (27, 20))):
            img[pen([a, b]) & beast & ((XX + YY) % 2 == 0)] = True
        img[rect(hx - 1, hy - 3, hx + 2, hy - 2)] = True

        for i, m in enumerate(keep):
            img[grow(m)] = False
            x, w, top = towers[i]
            rim = m & ~shift(m, 0, 2)
            img[rim] = True
            # Molten stone runs down from the top.
            for k in range(3):
                dx = round(x - w / 2 + 2 + k * (w - 4) / 2)
                reach = 9 + 5 * math.sin(t + i * 1.7 + k * 2.3) + 4 * ((i + k) % 3)
                run = rect(dx, top, dx + 1, top + 6 + reach) & m
                img[run] = True
            for y in range(top + 18, 98, 9):
                if (f + i * 3 + y) % 8 < 6:
                    img[rect(x - 1 + (y % 2) * 2, y, x + (y % 2) * 2 + 1, y + 3)] = True
        img[grow(walls)] = False
        img[walls & ~shift(walls, 0, 1)] = True
        img[rect(29, 105, 39, 116) | ellipse(33.5, 105, 5, 4)] = True
        img[rect(31, 106, 37, 116) | ellipse(33.5, 106, 3, 3)] = dither(np.full((H, W), 0.5))[rect(31, 106, 37, 116) | ellipse(33.5, 106, 3, 3)]
        img[ground] = False
        img[ground & ~shift(ground, 0, 1)] = True

        # The black flame, with a white heart, pours over the towers.
        u = np.clip((YY - 45) / 40, 0, 1)
        axis = hx - 7 + 13 * u**1.4 + 1.5 * np.sin(YY / 4 - 3 * t) * u
        half = 1.2 + 13 * u**1.1 + 1.4 * np.sin(YY / 2.7 - 4 * t) * u
        d = np.abs(XX - axis) / half
        flame = (d < 1) & (YY > 44) & (YY < 84 + 4 * np.sin(XX / 2.6 + 2 * t))
        img[grow(flame) & (YY > 44)] = False
        img[flame] = dither(np.clip(1.35 - 0.75 * d - 0.35 * u + 0.4 * (noise(98, 4, 6, -48 * q, rows=8) - 0.5), 0, 1))[flame]
        for i in range(14):
            r0 = random.Random(i + 3)
            a = (r0.random() + q * r0.choice([1, 2])) % 1
            put(img, r0.uniform(0, W) + 4 * math.sin(a * 6 + i), 96 - a * 60)
        frames.append(img)
    return frames


FREMEN = [
    ["...##.", "..###.", "...##.", "......", "..###.", ".####.", ".####.", "#####.", "..###.", ".##.#.", ".#..##"],
    ["...##.", "..###.", "...##.", "......", "..###.", "..###.", ".####.", ".####.", "..##..", "..##..", "..###."],
    ["...##.", "..###.", "...##.", "......", "..###.", ".####.", "#####.", "#####.", "..###.", ".##.##", "##...#"],
]
# The sandwalk: steps with no rhythm, 17 px in 24 frames.
SANDWALK = [0, 1, 2, 2, 2, 3, 5, 5, 6, 6, 7, 9, 9, 9, 10, 11, 12, 12, 12, 13, 15, 15, 16, 16]


def fremen_file(img, f, crest, spacing, ink, skip=()):
    """Walkers spacing px apart on the line crest(x). They move one place to the right per loop."""
    scale = spacing / 17
    for i in range(-1, W // spacing + 1):
        if i in skip:
            continue
        step = SANDWALK[(f + 0) % 24] * scale
        x = round(i * spacing + step)
        y = round(crest(x + 3)) - 11
        body = np.zeros((H, W), bool)
        sprite(body, FREMEN[(SANDWALK[f % 24] + i) % 3], x, y)
        if i % 3 == 1:
            for k in range(12):
                put(body, x + 7, y - 1 + k)
        img[grow(body) & (YY < crest(XX))] = not ink
        img[body] = ink


@scene(180)
def arrakis():
    n = 24

    def crest(x):
        return 92 - 7 * np.sin((np.asarray(x) - 8) / 68 * math.tau) * 0.8 - 3

    far = 70 + wave(XX, (3.5, 0.11, 0.5), (1.5, 0.27, 2))
    mid = 79 + wave(XX, (4.5, 0.085, 2.6), (1, 0.31, 0))
    rock = poly((0, 78), (0, 56), (3, 52), (6, 55), (8, 48), (12, 47), (14, 54), (17, 58), (19, 66), (24, 78))
    rng = random.Random(23)
    stars = [(rng.randrange(W), rng.randrange(0, 50), rng.random()) for _ in range(28)]
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        img = dither(np.clip((YY - 34) / 85, 0, 0.5))
        for x, y, p in stars:
            if math.sin(t + p * 50) > -0.8:
                put(img, x, y)
        # The first moon bears a hand, the second a mouse.
        big = ellipse(45, 23, 15, 15)
        img[ellipse(45, 23, 17, 17)] = False
        img[big] = True
        img[big & ~ellipse(42, 21, 15, 15)] = dither(np.full((H, W), 0.5))[big & ~ellipse(42, 21, 15, 15)]
        hand = ellipse(44, 27, 4, 4.5) | brush([(41, 25), (38, 18)], 1.8, 1.4) | brush([(43, 24), (42, 15)], 1.8, 1.4) | brush([(45, 24), (46, 15)], 1.8, 1.4) | brush([(47, 25), (50, 18)], 1.8, 1.4) | brush([(41, 29), (36, 26)], 1.8, 1.4)
        img[hand] = dither(np.full((H, W), 0.5))[hand]
        small = ellipse(15, 14, 7, 7)
        img[ellipse(15, 14, 8.5, 8.5)] = False
        img[small] = True
        mouse = ellipse(15, 16, 2.4, 1.8) | ellipse(12.8, 12.6, 1.3, 1.8) | ellipse(17, 12.6, 1.3, 1.8)
        img[mouse] = dither(np.full((H, W), 0.5))[mouse]

        img[grow(rock)] = False
        img[rock] = dither(np.where(np.sin(XX * 0.9 + YY / 9) > 0.1, 0.45, 0.12))[rock]
        img[outline(rock) & (XX > 8)] = True
        for wx, wy in ((9, 60), (6, 66), (12, 69)):
            put(img, wx, wy, True), put(img, wx, wy + 1, (f + wx) % 8 < 6)

        for top, lit, dark in ((far, 0.5, 0.25), (mid, 0.12, 0.0)):
            dune = YY >= top
            slope = np.gradient(top, axis=1)
            img[grow(dune)] = False
            img[dune] = dither(np.clip(np.where(slope < 0, lit, dark) - (YY - top) / 90, 0, 1))[dune]
            img[dune & ~shift(dune, 0, 1)] = True
        near_top = crest(XX)
        near = YY >= near_top
        img[grow(near)] = False
        img[near] = True
        # The lee side of the near dune lies in shadow, with wind ripples.
        edge = 34 + 11 * np.sin((YY - 84) / 13) + (YY - 88) * 0.5
        lee = near & (XX > edge) & (YY > near_top + 1)
        img[lee] = dither(np.full((H, W), 0.2))[lee]
        ripple = np.sin(YY * 1.15 + 1.6 * np.sin(XX / 7) + XX * 0.12 - t) > 0.72
        img[near & ~lee & ripple & (YY > near_top + 3)] = False
        fremen_file(img, f, crest, 17, True)
        for i in range(12):
            r0 = random.Random(i + 31)
            a = (r0.random() + q * 2) % 1
            x = (a * 80) - 6
            y = float(crest(x)) - 1 - r0.uniform(0, 10) * a
            put(img, x, y, i % 2 == 0)
        frames.append(img)
    return frames


@scene(170)
def sandworm():
    n = 24

    def crest(x):
        return 107 + 3.5 * np.sin((np.asarray(x) + 6) / 68 * math.tau)

    far = 80 + wave(XX, (3, 0.12, 1.5), (1.2, 0.3, 0))
    mid = 90 + wave(XX, (3.5, 0.09, 4), (1, 0.33, 1))
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        rise = 3.5 * math.sin(t)
        # A white sun behind haze and blown sand.
        sun = np.hypot(XX - 12, YY - 14)
        img = dither(np.clip(0.42 - YY / 400 + 0.5 * np.exp(-((sun / 17) ** 2)) - 0.16 * (noise(101, 14, 5, 0) > 0.6), 0, 1))
        img[sun < 7] = True
        dune = YY >= far
        img[grow(dune)] = False
        img[dune] = dither(np.full((H, W), 0.62))[dune]
        img[dune & ~shift(dune, 0, 1)] = True

        # The worm bends out of the sand, and its mouth opens to the viewer.
        mx, my = 34 + 1.5 * math.sin(t + 1), 35 - rise
        pts = [(58, 108), (60, 90), (58, 72 - rise * 0.5), (50, 52 - rise), (mx + 4, my + 1)]
        widths = (34, 33, 33, 36, 38)
        body = brush(pts, *widths)
        img[grow(body)] = False
        curve = spline(pts)
        cxs, cys = np.array([p[0] for p in curve]), np.array([p[1] for p in curve])
        near_i = np.argmin((XX[..., None] - cxs) ** 2 + (YY[..., None] - cys) ** 2, axis=-1)
        tx, ty = np.gradient(cxs)[near_i], np.gradient(cys)[near_i]
        norm = np.hypot(tx, ty) + 1e-6
        across = ((XX - cxs[near_i]) * -ty + (YY - cys[near_i]) * tx) / norm / 18
        along = np.cumsum(np.hypot(np.gradient(cxs), np.gradient(cys)))[near_i] + 4.5 * across**2
        tone = np.clip(0.55 - 0.6 * across, 0, 1)
        ringline = (along % 6) < 1.3
        img[body] = (dither(tone) & ~ringline)[body]
        img[outline(body)] = True

        gape = 1 + 0.05 * math.sin(t)
        lip = np.hypot((XX - mx) / (19.5 * gape), (YY - my) / (20.5 * gape))
        ang = np.arctan2(YY - my, XX - mx)
        # Three petals part the rim.
        rim = 1 - 0.1 * np.abs(np.cos(1.5 * (ang + math.pi / 2))) ** 8
        img[lip < rim + 0.08] = False
        img[lip < rim] = True
        img[(lip < rim - 0.02) & (np.sin(ang * 26) > 0.55) & (lip > 0.86)] = False
        img[lip < 0.8] = False
        # Rows of crystal teeth point down the gullet.
        for k, (r0, r1, count) in enumerate(((0.8, 0.56, 22), (0.55, 0.36, 16), (0.35, 0.2, 10))):
            saw = np.abs(((ang / math.tau * count + k * 0.5 + 0.02 * math.sin(t)) % 1) - 0.5) * 2
            tooth = (lip < r0) & (lip > r0 - (r0 - r1) * (1 - saw))
            img[tooth] = True if k < 2 else dither(np.full((H, W), 0.5))[tooth]

        dune = YY >= mid
        img[grow(dune)] = False
        img[dune] = dither(np.clip(0.8 - (YY - mid) / 50, 0, 1))[dune]
        img[dune & ~shift(dune, 0, 1)] = True
        # Sand bursts where the body breaks through.
        for i in range(44):
            r0 = random.Random(i + 5)
            a = (r0.random() + q * 2) % 1
            x = 54 + r0.uniform(-20, 14) + r0.uniform(-16, 10) * a
            y = 92 - r0.uniform(8, 26) * 4 * a * (1 - a)
            put(img, x, y, i % 3 > 0)
        plume = fire(103, q, 99, 22) - 0.45 - (np.abs(XX - 50) / 34) ** 2 * 0.5
        dust = (YY > 78) & (YY < 99) & (plume > 0)
        img[dust] = dither(np.clip(plume * 2.4, 0, 1))[dust]
        near = YY >= crest(XX)
        img[grow(near)] = True
        img[near] = False
        shade = (YY >= crest(XX) - 14) & ~near & (XX < 36)
        img[shade] &= dither(np.full((H, W), 0.25))[shade]
        img[near & (np.sin(YY * 1.3 + 1.4 * np.sin(XX / 8) + XX * 0.1) > 0.8)] = True
        fremen_file(img, f, crest, 17, True, skip=(2, 3))
        frames.append(img)
    return frames


def crop(mask):
    ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
    return mask[ys[0] : ys[-1] + 1, xs[0] : xs[-1] + 1].astype(float)


@scene(130)
def sigil_targaryen():
    # Three heads, two wings and a tail that curls into a ring.
    wing = poly((36, 46), (40, 34), (47, 24), (57, 17), (56, 26), (59, 36), (54, 36), (56, 47), (50, 45), (49, 56), (43, 52), (38, 57))
    wing_ribs = pen([(39, 46), (47, 26), (56, 34)], [(47, 27), (54, 45)], [(46, 29), (48, 53)])
    wing &= ~wing_ribs
    neck = brush([(36, 46), (42, 37), (43, 27), (49, 21)], 6, 5, 4, 4)
    head = blob((47, 17), (52, 17), (59, 21), (60, 23), (54, 23.5), (50, 25), (46, 23)) | poly((50, 24), (57, 27), (50, 27.5)) | brush([(47, 19), (43, 14), (43, 10)], 2.4, 1.6, 0.6)
    sides = wing & ~grow(grow(neck | head)) | neck | head
    sides &= ~rect(51, 20, 53, 21)
    m = sides | flip(sides)
    mid_neck = brush([(33.5, 50), (34.5, 38), (32, 28), (34, 18)], 8, 6, 4.5, 4.5)
    mid_head = blob((38, 10), (34, 9), (26, 12), (22, 15), (27, 16.5), (32, 18), (38, 17)) | poly((32, 17), (24, 20), (33, 21)) | brush([(36, 11), (41, 7), (42, 3)], 2.6, 1.8, 0.6)
    m &= ~grow(mid_neck | mid_head)
    m |= mid_neck | mid_head
    m &= ~rect(30, 13, 32, 14)
    body = blob((28, 46), (39, 46), (41, 56), (37, 66), (30, 66), (26, 56))
    m |= body
    leg = brush([(38, 60), (45, 62), (46, 68), (51, 72)], 6, 4.5, 3, 2) | brush([(46, 69), (47, 75)], 2.4, 0.8) | brush([(46, 68), (42, 74)], 2.4, 0.8)
    m |= leg | flip(leg)
    tail = brush([(33, 64), (31, 73), (37, 80), (45, 83), (43, 91), (33, 92), (24, 88), (19, 80)], 6, 5, 4, 3.4, 3, 2.4, 2, 1.6)
    m |= tail | poly((15, 80), (19, 73), (23, 79), (19, 82))
    for k in range(4):
        m &= ~pen([(30 + k * 0.5, 50 + k * 4), (33.5, 52 + k * 4), (37 - k * 0.5, 50 + k * 4)])
    return banner(crop(m), n=12)


@scene(130)
def sigil_stark():
    # The direwolf, front on: every plane of the head is symmetric.
    c = 33.5
    head = mirrored(
        (0, 25), (5, 23), (9, 20), (13, 9), (17, 4), (20, 13), (21, 24), (23, 31), (27, 38), (23, 41), (26, 49), (21, 50), (22, 58), (16, 57),
        (15, 64), (10, 63), (8.5, 72), (6, 78), (2.5, 81), (0, 81),
    )  # fmt: skip
    dark = pair((14, 13), (16.5, 9.5), (18, 16), (17.5, 23), (12, 22))  # ears
    dark |= pair((4.5, 43), (8, 39.5), (15, 37), (13.5, 42), (8.5, 45))  # eyes
    dark |= pair((2, 30), (5.5, 33), (14, 33), (6, 36.5), (3.2, 41), (2.4, 36))  # brows
    dark |= pair((6, 49), (7.2, 58), (6.5, 67), (5.2, 58))  # sides of the muzzle
    dark |= mirrored((0, 65), (3.5, 64.5), (4.2, 67), (2, 70.5), (0.5, 71), (0, 72))  # nose
    dark |= pen([(33, 70), (33, 74), (28, 76)], [(34, 70), (34, 74), (39, 76)])
    fur = pen([(51, 46), (46, 49)], [(49, 54), (44, 56)], [(46, 60), (43, 61)], [(54, 37), (49, 39)], [(33, 26), (33, 30)], [(34, 26), (34, 30)])
    dark |= fur | flip(fur)
    m = head & ~dark
    iris = rect(43, 40, 45, 42)
    m |= iris | flip(iris)
    return banner(crop(m), n=12)


@scene(130)
def sigil_greyjoy():
    mantle = mirrored((0, 4), (4, 7), (8, 14), (10.5, 23), (9.5, 31), (12, 35), (9, 42), (0, 45))
    fin = pair((7, 11), (14, 17), (16, 25), (10, 26))
    arms = [
        ([(37, 41), (43, 46), (52, 44), (56, 36), (53, 30), (49, 33)], (6, 5, 4, 3, 2.2, 1.4)),
        ([(38, 42), (45, 53), (54, 55), (58, 49), (55, 45)], (6, 5, 3.6, 2.4, 1.4)),
        ([(36, 43), (42, 58), (50, 66), (57, 66), (58, 60), (54, 60)], (6, 5, 4, 3, 2, 1.2)),
        ([(35, 43), (37, 60), (42, 74), (50, 79), (54, 74), (50, 71)], (6, 5, 4, 3, 2, 1.2)),
        ([(34, 44), (34, 62), (36, 78), (42, 87), (47, 84)], (5, 4, 3.2, 2.2, 1.2)),
    ]
    half = np.zeros((H, W), bool)
    for pts, widths in arms:
        limb = brush(pts, *widths)
        half = (half & ~grow(limb)) | limb
        for x, y in spline(pts)[6:-12:5]:
            put(half, x, y, False)
    half &= XX > 33
    m = half | flip(half)
    top = mantle | fin
    m = (m & ~grow(top)) | top
    eyes = pair((3, 33), (8, 30), (8.5, 34), (5, 36.5))
    m &= ~eyes
    m |= pair((5.4, 32.4), (7, 32.4), (7, 34), (5.4, 34))
    folds = pen([(38, 12), (40, 20), (39, 27)], [(34, 10), (34, 22)])
    m &= ~(folds | flip(folds))
    return banner(crop(m), n=12)


@scene(130)
def sigil_martell():
    cx, cy = 33.5, 42
    d, a = np.hypot(XX - cx, YY - cy), np.arctan2(YY - cy, XX - cx)
    # Straight and wavy rays take turns.
    m = d < 12.5
    for k in range(16):
        mid = k * math.tau / 16 + math.tau / 32
        bend = mid + (0.11 * np.sin((d - 14) / 2.6) if k % 2 else 0)
        off = np.abs((a - bend + math.pi) % math.tau - math.pi) * d
        reach = 23 if k % 2 else 25
        m |= (d > 14) & (d < reach) & (off < 2.9 * (reach - d) / (reach - 14) + 0.35)
    m &= ~((d > 9.2) & (d < 10.4))
    ux, uy = 0.42, -0.9075

    def along(p, q):
        return (cx + 0.5 + ux * p - uy * q, cy + 0.5 + uy * p + ux * q)

    shaft = poly(along(-40, -1.1), along(-40, 1.1), along(30, 1.1), along(30, -1.1))
    blade = poly(along(25, 0), along(30, 4.5), along(45, 0), along(30, -4.5))
    butt = poly(along(-39, -2), along(-39, 2), along(-45, 0))
    spear = shaft | blade | butt
    m &= ~grow(grow(spear))
    m |= spear
    m &= ~pen([along(31, 0), along(38, 0)])
    return banner(crop(m), n=12)


# --- Output ----------------------------------------------------------------


def save_gif(path, frames, ms):
    images = [Image.fromarray(f.astype(np.uint8) * 255).convert("P", palette=Image.Palette.ADAPTIVE, colors=2) for f in frames]
    images[0].save(path, save_all=True, append_images=images[1:], duration=ms, loop=0, optimize=False)


def screen_gif(frames, ms):
    """The whole right screen with the scene in its slot."""
    status = Image.open(ROOT / "docs/themes/martin/peripheral.png").convert("L").resize((W, 160), Image.Resampling.NEAREST)
    status = np.asarray(status) > 128
    out = []
    for f in frames:
        full = status.copy()
        full[34:] = False
        full[34 : 34 + H + TITLE_H] = f
        out.append(full)
    buf = io.BytesIO()
    images = [Image.fromarray(np.where(f, 222, 18).astype(np.uint8)) for f in out]
    images[0].save(buf, format="GIF", save_all=True, append_images=images[1:], duration=ms, loop=0)
    return base64.b64encode(buf.getvalue()).decode()


def preview_page(drawn):
    cards = "".join(
        f'<figure><img src="data:image/gif;base64,{screen_gif(frames, ms)}" alt="{name}">'
        f"<figcaption>{name}<small>{len(frames)} frames, {ms} ms</small></figcaption></figure>"
        for name, (frames, ms) in drawn.items()
    )
    return f"""<!doctype html><meta charset="utf-8"><title>Screen scenes</title>
<style>
body {{ margin: 0; padding: 32px; background: #2a2c30; color: #ddd; font: 15px system-ui; }}
main {{ display: flex; flex-wrap: wrap; gap: 36px; }}
figure {{ margin: 0; }}
img {{ width: 272px; height: 640px; image-rendering: pixelated; border: 10px solid #0b0b0c; border-radius: 10px; background: #121212; }}
body.small img {{ width: 68px; height: 160px; border-width: 4px; }}
figcaption {{ margin-top: 10px; }} small {{ display: block; color: #999; }}
label {{ display: block; margin-bottom: 24px; }}
</style>
<label><input type="checkbox" onchange="document.body.classList.toggle('small', this.checked)"> Show at 1:1 pixels</label>
<main>{cards}</main>"""


GALLERY_FRAMES, GALLERY_MS, GALLERY_COLUMNS = 24, 170, 8


def load_scene(name):
    """The scene of art/ in GALLERY_FRAMES frames, so scenes of any length loop together.

    A very long scene shows its first part only: it would jump if frames were left out.
    """
    gif = Image.open(ART / f"{name}.gif")
    length = gif.n_frames if gif.n_frames <= 2 * GALLERY_FRAMES else GALLERY_FRAMES
    frames = []
    for i in range(GALLERY_FRAMES):
        gif.seek(i * length // GALLERY_FRAMES)
        frames.append(np.asarray(gif.convert("L")) > 127)
    return frames


def save_picture(path, frames, scale):
    """frames are gray images: 18 is the dark display, 222 is lit, and 0 is transparent."""
    palette = [0, 0, 0, 18, 18, 18, 222, 222, 222]
    images = []
    for f in frames:
        index = np.select([f == 18, f == 222], [1, 2], 0).astype(np.uint8)
        image = Image.fromarray(np.kron(index, np.ones((scale, scale), np.uint8)), "P")
        image.putpalette(palette)
        images.append(image)
    images[0].save(path, save_all=True, append_images=images[1:], duration=GALLERY_MS, loop=0, transparency=0, disposal=1)


def panel(lit):
    """A display with a dark border of 2 px."""
    return np.pad(np.where(lit, 222, 18), 2, constant_values=18)


def gallery_sheets(folder):
    folder.mkdir(parents=True, exist_ok=True)
    cell_w, cell_h = W + 8, H + TITLE_H + 8
    for world, names in WORLDS.items():
        scenes = [load_scene(name) for name in names]
        rows = -(-len(names) // GALLERY_COLUMNS)
        sheets = []
        for i in range(GALLERY_FRAMES):
            sheet = np.zeros((rows * cell_h, min(len(names), GALLERY_COLUMNS) * cell_w), int)
            for k, frames in enumerate(scenes):
                cell = panel(frames[i])
                y, x = k // GALLERY_COLUMNS * cell_h + 2, k % GALLERY_COLUMNS * cell_w + 2
                sheet[y : y + cell.shape[0], x : x + cell.shape[1]] = cell
            sheets.append(sheet)
        save_picture(folder / f"{world}.gif", sheets, 2)

    # Both halves. The preview has five profiles, and this keyboard has three.
    themes = ROOT / "docs/themes/martin"
    left, right = (
        np.asarray(Image.open(themes / f"{half}.png").convert("L").resize((W, 160), Image.Resampling.NEAREST)) > 128
        for half in ("central", "peripheral")
    )
    left = left.copy()
    gems = ROOT / "boards/shields/nice_view_themes/widgets/profiles_gems/assets"
    on, off = (np.asarray(Image.open(gems / f"{n}.png").convert("L")) > 127 for n in ("active", "inactive"))
    left[143:150] = False
    for k, gem in enumerate((on, off, off)):
        left[143:150, 15 + 15 * k : 22 + 15 * k] = gem
    both = []
    for name in ("bag_end", "balrog", "numenor", "helms_deep", "sandworm", "harrenhal"):
        for frame in load_scene(name):
            screen = right.copy()
            screen[34:] = frame
            both.append(np.hstack([panel(left), np.zeros((164, 24), int), panel(screen)]))
    save_picture(folder / "screens.gif", both, 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenes", nargs="*", metavar="scene", help=", ".join(SCENES))
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--gallery", action="store_true")
    args = parser.parse_args()
    if args.gallery:
        gallery_sheets(ROOT / "docs/gallery")
        return
    unknown = [s for s in args.scenes if s not in SCENES]
    if unknown:
        raise SystemExit(f"no scene {', '.join(unknown)}. The scenes are: {', '.join(SCENES)}")
    drawn = {}
    for name in args.scenes or SCENES:
        fn, ms = SCENES[name]
        strip = title_strip(TITLES[name])
        drawn[name] = ([np.vstack([f, strip]) for f in fn()], ms)
        save_gif(ART / f"{name}.gif", *drawn[name])
        print(f"art/{name}.gif: {len(drawn[name][0])} frames")
    if args.preview:
        args.preview.write_text(preview_page(drawn))


if __name__ == "__main__":
    main()

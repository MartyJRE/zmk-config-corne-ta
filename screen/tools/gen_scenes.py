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
    "argonath": "THE ARGONATH",
    "arrakis": "ARRAKIS",
    "bag_end": "BAG END",
    "balrog": "DURIN'S BANE",
    "barad_dur": "BARAD-DUR",
    "cintra": "CINTRA",
    "cuivienen": "CUIVIENEN",
    "doriath": "DORIATH",
    "dragon_moon": "DRAGONSTONE",
    "durin_doors": "DOORS OF DURIN",
    "earendil": "EARENDIL",
    "fremen_rider": "SHAI-HULUD",
    "god_emperor": "GOD EMPEROR",
    "gondolin": "GONDOLIN",
    "harrenhal": "HARRENHAL",
    "imladris": "IMLADRIS",
    "iron_throne": "IRON THRONE",
    "kaer_morhen": "KAER MORHEN",
    "kings_landing": "KING'S LANDING",
    "lothlorien": "LOTHLORIEN",
    "minas_tirith": "MINAS TIRITH",
    "moria_halls": "KHAZAD-DUM",
    "nargothrond": "NARGOTHROND",
    "nazgul": "NAZGUL",
    "numenor": "NUMENOR",
    "one_ring": "THE ONE RING",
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
    "smaug": "SMAUG",
    "thangorodrim": "THANGORODRIM",
    "the_wall": "THE WALL",
    "two_trees": "THE TWO TREES",
    "weirwood": "WEIRWOOD",
    "witcher": "THE WITCHER",
}
WORLDS = {  # the pictures of the main README
    "middle-earth": [
        "ainulindale", "two_trees", "cuivienen", "thangorodrim", "doriath", "nargothrond", "gondolin", "earendil",
        "numenor", "imladris", "lothlorien", "bag_end", "smaug", "durin_doors", "moria_halls", "balrog",
        "argonath", "minas_tirith", "barad_dur", "one_ring", "sauron_crown", "nazgul",
    ],
    "westeros": [
        "the_wall", "weirwood", "dragon_moon", "harrenhal", "iron_throne", "kings_landing",
        "sigil_stark", "sigil_lannister", "sigil_targaryen", "sigil_greyjoy",
        "sigil_martell", "sigil_baratheon", "sigil_arryn", "sigil_tully",
    ],
    "dune-and-the-witcher": ["arrakis", "sandworm", "fremen_rider", "god_emperor", "witcher", "kaer_morhen", "cintra"],
}  # fmt: skip
LETTERS = {
    "A": ".#./#.#/###/#.#/#.#", "B": "##./#.#/##./#.#/##.", "C": ".##/#../#../#../.##", "D": "##./#.#/#.#/#.#/##.",
    "E": "###/#../##./#../###", "F": "###/#../##./#../#..", "G": ".##/#../#.#/#.#/.##", "H": "#.#/#.#/###/#.#/#.#",
    "I": "#/#/#/#/#", "J": "..#/..#/..#/#.#/.#.", "K": "#.#/#.#/##./#.#/#.#", "L": "#../#../#../#../###",
    "M": "#...#/##.##/#.#.#/#...#/#...#", "N": "##./#.#/#.#/#.#/#.#", "O": ".#./#.#/#.#/#.#/.#.", "P": "##./#.#/##./#../#..",
    "R": "##./#.#/##./#.#/#.#", "S": ".##/#../.#./..#/##.", "T": "###/.#./.#./.#./.#.", "U": "#.#/#.#/#.#/#.#/###",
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


@scene(160)
def balrog():
    n = 16
    cx = 40.5
    body = mirrored((0, 42), (5, 42), (9, 45), (10, 51), (7, 58), (5.5, 66), (7.5, 74), (8.5, 92), (2, 92), (0, 80), cx=cx)
    head = mirrored((0, 31), (3, 31), (4.4, 35), (3.2, 40), (1.6, 45), (0, 46), cx=cx)
    horns = brush([(cx + 3.5, 33), (cx + 8, 33), (cx + 10.5, 28), (cx + 8.5, 22)], 3, 2.6, 1.8, 0.6)
    horns |= brush([(cx - 2.5, 33), (cx - 7, 33), (cx - 9.5, 28), (cx - 7.5, 22)], 3, 2.6, 1.8, 0.6)
    arms = brush([(cx + 8, 47), (cx + 14, 51), (cx + 17, 45), (cx + 17, 40)], 5, 4, 3, 3)
    arms |= brush([(cx - 7, 47), (cx - 14, 54), (cx - 17, 62)], 5, 4, 3)

    def wing(side, lift):
        pts = [(7, 47), (12, 33 - lift), (17, 14 - lift), (19, 4 - lift), (22, 14 - lift), (30, 28 - lift * 0.5), (33, 46), (27, 40), (24, 51), (19, 43), (14, 54)]
        if side < 0:
            pts = [(d * 1.22, y) for d, y in pts]
        return poly(*[(cx + 0.5 + side * d, y) for d, y in pts])

    arc = ((XX - 34) / 34) ** 2
    bridge = (YY >= 92 + arc * 5) & (YY < 96 + arc * 22)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        # Bright at the beast, so horns, wings and limbs stand out in black.
        halo = 1.0 - np.hypot(XX - cx, (YY - 48) * 0.85) / 66 + 0.3 * (noise(52, 8, 9, 36 * q, rows=4) - 0.5)
        lit = np.clip(np.maximum(halo, (fire(51, q, 112, 60) - 0.36) * 1.5), 0, 1)
        img = dither(np.where(YY > 93, 0, lit))
        lift = 1.5 * math.sin(t)
        beast = body | head | horns | arms | wing(1, lift) | wing(-1, lift)
        img[beast] = False
        for side in (-1, 1):
            k = 1.22 if side < 0 else 1
            for ex, ey in ((24, 48), (30, 38)):
                rib = pen([(cx + side * 18 * k, 12 - lift), (cx + side * ex * k, ey)])
                img[rib & beast & ((XX + YY) % 2 == 0)] = True
        for sx in (0, 3):
            img[rect(cx - 1.5 + sx, 37, cx - 0.5 + sx, 39)] = True
        img[rect(cx - 0.5, 42, cx + 1.5, 43)] = f % 4 < 2
        for k in range(4):
            crack = pen([(cx - 4 + k * 0.5, 49 + k * 5), (cx + 0.5, 52 + k * 5), (cx + 5 - k * 0.5, 49 + k * 5)])
            img[crack & body] = (f + k * 3) % 8 < 6
        # The sword of flame, and the whip that curls towards the wizard.
        for k in range(26):
            w = 2.2 * (1 - k / 26) + 0.4
            x = cx + 17.5 + 0.9 * math.sin(k / 3 - 2 * t) * k / 20
            img[rect(x - w - 1, 39 - k, x + w + 1, 40 - k)] = False
            img[rect(x - w, 39 - k, x + w, 40 - k)] = True
        s = math.sin(t)
        lash = brush([(cx - 17, 62), (cx - 22, 70 + s), (cx - 18, 77 - 2 * s), (cx - 24, 82 + 2 * s), (cx - 30, 74 + 4 * s)], 1.8, 1)
        img[grow(lash)] = False
        img[lash] = True

        img[grow(bridge)] = False
        top = 92 + arc * 5
        img[bridge & (YY < top + 1.5)] = True
        img[bridge & (YY > top + 2)] = dither(np.full((H, W), 0.5))[bridge & (YY > top + 2)]
        img[bridge & (XX.astype(int) % 8 == 3) & (YY > top + 1)] = False
        # The abyss.
        deep = (YY > 100 + arc * 22) & (YY < 121)
        img[deep] = dither(np.clip((YY - 108) / 26 + 0.1 * math.sin(t), 0, 0.5))[deep]

        ring = np.hypot(XX - 12, YY - 80)
        img[ring < 6.5] = False
        wizard = np.zeros((H, W), bool)
        sprite(wizard, GANDALF, 2, 83)
        wizard |= rect(12, 82, 13, 95)
        img[grow(wizard)] = False
        img[wizard] = True
        star(img, 12, 80, 3 + f % 2)
        for d in (1, 2):
            for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                put(img, 12 + a * d, 80 + b * d)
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


@scene(190)
def smaug():
    """The dragon sleeps on his hoard, with one eye open."""
    n = 16
    heap_line = 78 + wave(XX, (4, 0.085, 0.4), (1.5, 0.31, 1))
    rng = random.Random(41)
    coins = [(rng.randrange(W), rng.randrange(76, 120)) for _ in range(150)]
    coil = brush([(74, 66), (60, 46), (42, 40), (24, 46), (12, 60), (-6, 66)], 26, 30, 32, 28, 20, 14)
    frames = []
    for f in range(n):
        q = f / n
        t = q * math.tau
        breath = 1.2 * math.sin(t)
        img = np.zeros((H, W), bool)
        # The pillared hall, far behind.
        for x, w in ((4, 5), (18, 4), (46, 4), (59, 5)):
            p = rect(x, 0, x + w, 60)
            img[p] = dither(np.clip(0.4 - YY / 120, 0, 1))[p]
        light = np.hypot(XX - 33, YY - 2)
        img |= dither(np.clip(0.42 - light / 48, 0, 0.5)) & ~rect(0, 0, 0, 0)

        back = shift(coil, 0, round(-breath))
        img[grow(back)] = False
        along = np.hypot(XX - 34, (YY - 84 + breath) * 1.1)
        rings = (np.arctan2(YY - 84, XX - 34) * 11 + along * 0.12) % 1.9 < 0.45
        tone = np.clip(1.0 - (YY - 26 + breath) / 46 - np.abs(XX - 30) / 130, 0.05, 1)
        img[back] = (dither(tone) & ~rings)[back]
        img[back & ~shift(back, 0, 1)] = True
        for x, y in ((14, 47), (21, 38), (29, 31), (38, 25), (47, 25), (56, 29), (63, 36)):
            fin = poly((x - 3, y + 3 - breath), (x + 2, y - 7 - breath), (x + 4, y + 3 - breath))
            img[grow(fin)] = False
            img[fin] = (XX < x + 1)[fin]
            img[outline(fin)] = True

        heap = YY >= heap_line
        img[grow(heap)] = False
        img[heap] = dither(np.clip(0.8 - (YY - heap_line) / 60, 0.2, 0.8))[heap]
        for i, (x, y) in enumerate(coins):
            if heap[y, x]:
                img[rect(x - 1, y - 1, x + 3, y + 2)] = False
                img[rect(x, y, x + 2, y + 1)] = True
                if (i + f) % 16 == 0:
                    star(img, x, y, 2)

        # The head rests on the gold.
        y = 78 - breath * 0.5
        skull = blob((66, y - 8), (56, y - 14), (44, y - 12), (33, y - 6), (20, y - 3), (8, y - 1), (4, y + 4), (7, y + 9), (22, y + 10), (40, y + 12), (56, y + 14), (68, y + 12))
        horn = brush([(54, y - 10), (62, y - 20), (72, y - 24)], 6, 4, 2) | brush([(48, y - 11), (53, y - 19), (60, y - 25)], 4, 2.6, 1)
        jaw = blob((10, y + 11), (24, y + 12), (44, y + 14), (60, y + 18), (44, y + 20), (22, y + 17))
        img[grow(grow(skull | horn | jaw))] = False
        img[skull | horn | jaw] = True
        shade = (skull & (YY > y + 4 + (XX - 8) * 0.03)) | jaw
        img[shade] = dither(np.full((H, W), 0.62))[shade]
        for k in range(8):
            put_x = 12 + k * 5
            tooth = poly((put_x, y + 9.5), (put_x + 3, y + 9.5), (put_x + 1.5, y + 13))
            img[grow(tooth)] = False
            img[tooth] = True
        for sx, sy in ((58, y - 3), (62, y + 3), (54, y + 4), (60, y + 8), (50, y + 8), (64, y - 4), (48, y + 3), (52, y - 1)):
            img[pen([(sx - 1, sy), (sx + 1, sy + 1), (sx + 2, sy - 1)]) & skull] = False
        img[brush([(34, y - 5.5), (40, y - 7.5), (47, y - 5)], 2, 2.4, 1.4) & skull] = False
        # The lid lifts, the pupil follows, and the lid falls again.
        lid = 0.5 - 0.5 * math.cos(t)
        eye = ellipse(41, y - 1.5, 5.4, 0.9 + 2.8 * lid)
        img[grow(eye)] = False
        img[eye] = True
        if lid > 0.25:
            img[ellipse(41 - 2 * math.sin(t), y - 1.5, 0.9, 3.4) & eye] = False
        img[ellipse(9, y + 2, 1.8, 1.1)] = False
        for k in range(5):
            age = (k + q) / 5
            x, yy = 8 + 9 * math.sin(age * 4) * age, y - 3 - age * 54
            puff = ellipse(x, yy, 1 + 4 * age, 1 + 2.8 * age)
            img[puff] = dither(np.full((H, W), 0.85 - 0.75 * age))[puff]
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
    """The scene of art/ in GALLERY_FRAMES frames, so scenes of any length loop together."""
    gif = Image.open(ART / f"{name}.gif")
    frames = []
    for i in range(GALLERY_FRAMES):
        gif.seek(i * gif.n_frames // GALLERY_FRAMES)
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
    for name in ("bag_end", "sandworm", "numenor", "harrenhal"):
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

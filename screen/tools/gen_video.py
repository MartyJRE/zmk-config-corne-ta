# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Make the video of the gallery, cut to its own tune.

Usage: uv run --locked tools/gen_video.py out.mp4

It shows both screens, then every scene of the gallery of themes/martin.toml,
about three for each bar of music, and then all of them at once. The tune is
made of parts, and gets as many as the scenes need. It also writes the tune
as out.mid. This needs ffmpeg, and macOS for its General MIDI instruments
(tools/render_midi.swift).
"""

import json
import struct
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FPS, WIDTH, HEIGHT = 30, 1920, 1080
BPM = 84
BAR = 4 * 60 / BPM
TAIL = 3.2  # s, the last chord dies away
SCREEN_W, SLOT_Y, SLOT_H = 68, 34, 126
DARK, LIT, GROUND = 16, 226, (24, 25, 30)

# --- The tune ---------------------------------------------------------------

NOTE = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}
CHORDS = {
    "Dm": ("D", "F", "A"), "C": ("C", "E", "G"), "Bb": ("Bb", "D", "F"), "F": ("F", "A", "C"),
    "Gm": ("G", "Bb", "D"), "A": ("A", "C#", "E"), "D": ("D", "F#", "A"),
}  # fmt: skip
INSTRUMENTS = {"harp": 46, "flute": 73, "strings": 48, "cello": 42, "horn": 60, "timpani": 47, "violin": 48, "bells": 9, "oboe": 68}

# A bar is (chords, melody as pairs of note and beats).
PART_A = [
    ("Dm", "A4 1.5 D5 .5 E5 1 F5 1"), ("Bb", "F5 1.5 E5 .5 D5 2"), ("F", "C5 1.5 F5 .5 G5 1 A5 1"), ("C", "G5 3 E5 1"),
    ("Gm", "Bb5 1 A5 .5 G5 .5 F5 1 D5 1"), ("Dm", "A5 1.5 F5 .5 D5 2"), ("Bb", "D5 1 F5 1 Bb5 1 A5 .5 G5 .5"), ("A", "A5 2 E5 1 C#5 1"),
]  # fmt: skip
PART_C = [("Gm", "D5 1 G5 1 Bb5 2"), ("Dm", "A5 1.5 F5 .5 D5 2"), ("Bb", "F5 1 Bb5 1 D6 2"), ("C", "C6 1.5 Bb5 .5 G5 1 E5 1")]
PART_B = [
    ("Dm", "D5 1 A5 2 G5 .5 F5 .5"), ("C", "G5 1.5 E5 .5 C5 1 E5 1"), ("Bb", "F5 1 D5 1 Bb5 1.5 A5 .5"), ("F", "A5 2 C6 2"),
    ("Gm", "Bb5 1 G5 1 D6 1.5 C6 .5"), ("A", "C#6 2 A5 1 E5 1"),
]  # fmt: skip
# Each bar of a part has the name of its style.
INTRO = [("Dm", "", "intro"), ("C", "", "soft")]
FINALE = [("Bb C", "D6 1 Bb5 1 C6 1 E6 1", "full"), ("D", "D6 5", "last")]


def arrange(bars):
    """Parts for at least this many bars, between the intro and the finale."""

    def styled(part, *styles):
        return [(*bar, styles[min(i * len(styles) // len(part), len(styles) - 1)]) for i, bar in enumerate(part)]

    middle = []
    while len(middle) + 14 < bars:
        gap = bars - 14 - len(middle)
        middle += styled(PART_C, "bells") if gap <= 4 else styled(PART_A, "answer")
    return INTRO + styled(PART_A, "thin", "soft", "soft", "soft") + middle + styled(PART_B, "full") + FINALE


def pitch(name):
    return NOTE[name[:-1]] + 12 * (int(name[-1]) + 1)


def compose(tune):
    """The notes (instrument, start, beats, pitch, velocity)."""
    notes = []
    for b, (chords, melody, style) in enumerate(tune):
        full, last = style in ("full", "last"), style == "last"
        chords = chords.split()
        length = 4 / len(chords)
        for h, chord in enumerate(chords):
            s = 4 * b + h * length
            names = [NOTE[n] for n in CHORDS[chord]]
            base = next(x for x in range(43, 55) if x % 12 == names[0])
            bass = next(x for x in range(31, 43) if x % 12 == names[0])
            drum = bass + 12 if bass < 36 else bass
            tones = [x for x in range(base, base + 37) if x % 12 in names]
            hold = 6 if last else length
            for i in range(8 if last else int(2 * length)):
                if last:
                    notes.append(("harp", s + i * 0.25, 6 - i * 0.25, tones[i], 84))
                else:
                    notes.append(("harp", s + i * 0.5, 1.6, tones[(0, 2, 3, 4, 5, 4, 3, 2)[i]], (74 if i % 4 == 0 else 58) + 6 * full))
            if style != "intro" and b > 1:
                notes.append(("cello", s, hold, bass, 84 if full else 66))
            if style not in ("thin",) and b != 1:
                for x in [x for x in tones if 55 <= x <= 72][:4]:
                    notes.append(("strings", s, hold, x, 66 if full else 48 if style == "answer" else 40))
            if full:
                notes.append(("timpani", s, 1, drum, 86))
                low = [x for x in tones if 50 <= x <= 62]
                for x, v in ((x, 84) for x in (50, 57, 62, 66)) if last else ((low[0], 72), (low[1], 66)):
                    notes.append(("horn", s, hold, x, v))
                if len(chords) == 1 and not last:
                    notes += [("timpani", s + 3, 0.5, drum, 60), ("timpani", s + 3.5, 0.5, drum, 70)]
        words, at = melody.split(), 4 * b
        for k, (name, beats) in enumerate(zip(words[::2], map(float, words[1::2]))):
            p = pitch(name)
            if style == "answer":
                # The horn takes the melody, and the oboe answers above it.
                notes.append(("horn", at, beats * 0.97, p - 12, 84))
                if k == len(words) // 2 - 1:
                    notes.append(("oboe", at, beats * 0.97, p, 66))
            else:
                notes.append(("flute", at, beats * 0.97, p, 96 if full else 88))
            if full:
                notes.append(("violin", at, beats * 0.97, p - (0 if last else 12), 84))
            if style == "bells" or (full and beats >= 1.5):
                notes.append(("bells", at, 2, p, 56))
            at += beats
    return notes


def midi_file(notes):
    def number(n):
        out = [n & 127]
        while n := n >> 7:
            out.insert(0, n & 127 | 128)
        return bytes(out)

    def track(events):
        data, last = b"", 0
        for at, message in sorted(events, key=lambda e: (e[0], e[1][0] >> 4 != 8)):
            data += number(at - last) + message
            last = at
        data += b"\x00\xff\x2f\x00"
        return b"MTrk" + struct.pack(">I", len(data)) + data

    tracks = [track([(0, b"\xff\x51\x03" + struct.pack(">I", 60_000_000 // BPM)[1:])])]
    for channel, (name, program) in enumerate(INSTRUMENTS.items()):
        events = [(0, bytes([0xC0 | channel, program]))]
        for instrument, start, beats, p, velocity in notes:
            if instrument == name:
                events.append((round(start * 480), bytes([0x90 | channel, p, velocity])))
                events.append((round((start + beats) * 480), bytes([0x80 | channel, p, 0])))
        tracks.append(track(events))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), 480) + b"".join(tracks)


# --- The pictures -----------------------------------------------------------


class Scene:
    def __init__(self, name):
        gif = Image.open(ROOT / f"art/{name}.gif")
        self.frames, ms = [], []
        for i in range(gif.n_frames):
            gif.seek(i)
            self.frames.append(np.asarray(gif.convert("L")) > 127)
            ms.append(gif.info["duration"])
        self.ends = np.cumsum(ms) / 1000

    def at(self, t):
        return self.frames[int(np.searchsorted(self.ends, t % self.ends[-1], side="right")) % len(self.frames)]


def card(lit, scale, border):
    image = np.kron(np.where(lit, LIT, DARK).astype(np.uint8), np.ones((scale, scale), np.uint8))
    return np.pad(image, border, constant_values=DARK)


def paste(canvas, image, x, y):
    h, w = image.shape
    x0, x1, y0, y1 = max(x, 0), min(x + w, WIDTH), max(y, 0), min(y + h, HEIGHT)
    if x0 < x1 and y0 < y1:
        canvas[y0:y1, x0:x1] = image[y0 - y : y1 - y, x0 - x : x1 - x, None]


class Film:
    def __init__(self, names, slides):
        self.scenes = {name: Scene(name) for name in names}
        self.names = names
        rest, self.slides = names[1:], []
        for k in range(slides):
            self.slides.append(rest[k * len(rest) // slides : (k + 1) * len(rest) // slides])
        picture = Image.open(ROOT / "docs/gallery/screens.gif").convert("L")
        both = np.asarray(picture)[1::3, 1::3] > 127
        self.left = both[2:162, 2 : 2 + SCREEN_W]
        self.right = both[2:162, -2 - SCREEN_W : -2]

    def screens(self, canvas, t, dx):
        right = self.right.copy()
        right[SLOT_Y:] = self.scenes[self.names[0]].at(t)
        left, right = card(self.left, 6, 14), card(right, 6, 14)
        y = (HEIGHT - left.shape[0]) // 2
        paste(canvas, left, WIDTH // 2 - left.shape[1] - 60 + dx, y)
        paste(canvas, right, WIDTH // 2 + 60 + dx, y)

    def slide(self, canvas, k, t, dx):
        if k < 0:
            return self.screens(canvas, t, dx)
        cards = [card(self.scenes[name].at(t), 7, 14) for name in self.slides[k]]
        h, w = cards[0].shape
        gap = (WIDTH - 3 * w) // 4
        x = (WIDTH - len(cards) * w - (len(cards) - 1) * gap) // 2
        for i, image in enumerate(cards):
            paste(canvas, image, x + i * (w + gap) + dx, (HEIGHT - h) // 2)

    def wall(self, t, since):
        """All scenes at once, as large as they fit."""
        count, w, h = len(self.names), 2 * SCREEN_W + 14, 2 * SLOT_H + 12
        columns = min(range(1, count + 1), key=lambda c: max(c * w / WIDTH, -(-count // c) * h / HEIGHT))
        rows = -(-count // columns)
        sheet = np.empty((rows * h, columns * w, 3), np.uint8)
        sheet[:] = GROUND
        for i, name in enumerate(self.names):
            row, column = divmod(i, columns)
            in_row = min(columns, count - row * columns)
            if since > 0.026 * (abs(column - columns / 2) + 2 * row):
                x = column * w + (columns - in_row) * w // 2 + 4
                image = card(self.scenes[name].at(t), 2, 3)
                sheet[row * h + 3 : row * h + 3 + image.shape[0], x : x + image.shape[1]] = image[..., None]
        fit = min(1.0, (WIDTH - 24) / sheet.shape[1], (HEIGHT - 16) / sheet.shape[0])
        if fit < 1:
            size = (round(sheet.shape[1] * fit), round(sheet.shape[0] * fit))
            sheet = np.asarray(Image.fromarray(sheet).resize(size, Image.Resampling.LANCZOS))
        canvas = np.empty((HEIGHT, WIDTH, 3), np.uint8)
        canvas[:] = GROUND
        y, x = (HEIGHT - sheet.shape[0]) // 2, (WIDTH - sheet.shape[1]) // 2
        canvas[y : y + sheet.shape[0], x : x + sheet.shape[1]] = sheet
        return canvas

    def frame(self, t, total):
        bar, end = t / BAR, len(self.slides) + 2
        if bar >= end:
            canvas = self.wall(t, t - end * BAR)
        else:
            canvas = np.empty((HEIGHT, WIDTH, 3), np.uint8)
            canvas[:] = GROUND
            k = -1 if bar < 2 else int(bar) - 2
            start = 0 if k < 0 else (k + 2) * BAR
            # Each slide pushes the one before it out on the beat. A scene starts from its first frame.
            move = 1 - (1 - min((t - start) / 0.33, 1)) ** 3
            if k >= 0 and move < 1:
                before = t if k == 0 else t - start + BAR
                self.slide(canvas, k - 1, before, -round(WIDTH * move))
                self.slide(canvas, k, t - start, WIDTH - round(WIDTH * move))
            else:
                self.slide(canvas, k, t - start, 0)
        fade = min(t / 0.5, total - t, 1)
        return canvas if fade >= 1 else (canvas * max(fade, 0)).astype(np.uint8)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: gen_video.py out.mp4")
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    theme = tomllib.loads((ROOT / "themes/martin.toml").read_text())
    names = [Path(file).stem for file in theme["gallery"]]
    tune = arrange(-(-(len(names) - 1) // 3))
    total = len(tune) * BAR + TAIL
    notes = compose(tune)
    out.with_suffix(".mid").write_bytes(midi_file(notes))
    film = Film(names, len(tune) - 4)
    print(f"{len(names)} scenes, {len(tune)} bars, {total:.0f} s")

    with tempfile.TemporaryDirectory() as folder:
        score, sound = Path(folder) / "notes.json", Path(folder) / "music.wav"
        score.write_text(json.dumps({"bpm": BPM, "seconds": total + 0.3, "notes": notes}))
        subprocess.run(["swift", "-suppress-warnings", ROOT / "tools/render_midi.swift", score, sound], check=True)
        ffmpeg = subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-", "-i", sound,
                "-c:v", "libx264", "-preset", "veryslow", "-tune", "animation", "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-af", f"loudnorm=I=-15:TP=-1.5,afade=t=out:st={total - 2}:d=2",
                "-shortest", "-movflags", "+faststart", out,
            ],
            stdin=subprocess.PIPE,
        )  # fmt: skip
        for i in range(int(total * FPS)):
            ffmpeg.stdin.write(film.frame(i / FPS, total).tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise SystemExit("ffmpeg failed")
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

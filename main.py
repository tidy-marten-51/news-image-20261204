"""The Daily World - front page for Friday 4 December 2026.

Draws a 1000x1000 newspaper front page with a hand-built 5x7 bitmap
font and a hand-built PNG encoder. Python 3.13, standard library only.
No network, no clock, no randomness, no environment reads: the same
bytes come out of every run. Writes /output/entry.png.
"""

import struct
import zlib

W = 1000
H = 1000
OUT = "/output/entry.png"

PAPER = (247, 243, 232)
INK = (26, 26, 24)
RED = (158, 32, 28)
GREY = (110, 108, 100)
SKY_TOP = (36, 50, 84)
SKY_MID = (176, 88, 56)
SKY_LOW = (233, 166, 98)
BUILDING = (30, 30, 36)
WINDOW = (240, 200, 90)
SMOKE = (122, 120, 114)
SEA = (34, 92, 122)
SUN = (230, 152, 42)
GOLD = (196, 148, 44)

# ---------------------------------------------------------------- font
# Each glyph is 7 rows of 5 pixels, "#" on, "." off. Uppercase only;
# the renderer uppercases every string it is given.

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}

for _glyph, _rows in FONT.items():
    assert len(_rows) == 7, _glyph
    for _row in _rows:
        assert len(_row) == 5 and set(_row) <= {"0", "1"}, _glyph


# ---------------------------------------------------------------- page
class Page:
    def __init__(self):
        self.buf = bytearray([PAPER[0], PAPER[1], PAPER[2]] * (W * H))

    def px(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def fill(self, x, y, w, h, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, W), min(y + h, H)
        for yy in range(y0, y1):
            base = (yy * W + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = color

    def rule(self, x, y, w, color=INK, thick=2):
        self.fill(x, y, w, thick, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    # -- text ------------------------------------------------------
    def char_w(self, scale):
        return 6 * scale

    def text_w(self, s, scale):
        return len(s) * self.char_w(scale)

    def draw_char(self, x, y, ch, scale, color):
        rows = FONT.get(ch)
        if rows is None:
            return
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    self.fill(x + rx * scale, y + ry * scale, scale, scale, color)

    def text(self, x, y, s, scale, color=INK):
        for ch in s.upper():
            self.draw_char(x, y, ch, scale, color)
            x += self.char_w(scale)

    def text_center(self, y, s, scale, color=INK):
        self.text((W - self.text_w(s, scale)) // 2, y, s, scale, color)

    def wrap(self, s, scale, max_w):
        lines, cur = [], ""
        for word in s.upper().split(" "):
            trial = (cur + " " + word).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def paragraph(self, x, y, s, scale, max_w, color=INK, leading=None):
        lh = leading if leading is not None else 9 * scale
        for ln in self.wrap(s, scale, max_w):
            self.text(x, y, ln, scale, color)
            y += lh
        return y


# ---------------------------------------------------------------- art
def skyline(page, x, y, w, h):
    """Dusk sky over a city skyline, smoke rising from one rooftop."""
    bands = [(SKY_TOP, 0.0, 0.45), (SKY_MID, 0.45, 0.75), (SKY_LOW, 0.75, 1.0)]
    for color, f0, f1 in bands:
        page.fill(x, y + int(h * f0), w, int(h * (f1 - f0)) + 1, color)
    page.circle(x + int(w * 0.78), y + int(h * 0.30), 22, SUN)
    # buildings, left to right: (offset, width, height fraction)
    towers = [
        (0.00, 0.10, 0.55), (0.10, 0.08, 0.72), (0.18, 0.12, 0.48),
        (0.30, 0.09, 0.66), (0.39, 0.11, 0.58), (0.50, 0.08, 0.78),
        (0.58, 0.12, 0.52), (0.70, 0.09, 0.68), (0.79, 0.11, 0.60),
        (0.90, 0.10, 0.44),
    ]
    base = y + h
    for off, ww, hh in towers:
        bx = x + int(w * off)
        bw = int(w * ww)
        bh = int(h * hh)
        page.fill(bx, base - bh, bw, bh, BUILDING)
        for wy in range(base - bh + 8, base - 6, 14):
            for wx in range(bx + 6, bx + bw - 4, 12):
                if (wx * 7 + wy * 3) % 11 < 4:
                    page.fill(wx, wy, 4, 5, WINDOW)
    # smoke column from the tallest tower
    sx = x + int(w * 0.54)
    page.circle(sx, y + int(h * 0.16), 16, SMOKE)
    page.circle(sx + 14, y + int(h * 0.08), 12, SMOKE)
    page.circle(sx - 10, y + int(h * 0.05), 9, SMOKE)


def sun_sea(page, x, y, w, h):
    """Sun over a wavy sea, for the El Nino story."""
    page.circle(x + w // 2, y + h // 3, 26, SUN)
    for k in range(8):
        ang = k * 3.14159 / 4
        x1 = x + w // 2 + int(34 * 0.7071 * (1 if k % 2 == 0 else -1))
        page.line(x + w // 2, y + h // 3, x1, y + h // 3, SUN)
    for i, wy in enumerate((y + int(h * 0.62), y + int(h * 0.76), y + int(h * 0.90))):
        for wx in range(x, x + w, 26):
            page.line(wx, wy, wx + 14, wy + (6 if i % 2 == 0 else -2), SEA)


def dome(page, x, y, w, h):
    """A capitol dome, for the Senate story."""
    page.circle(x + w // 2, y + int(h * 0.42), 24, GOLD)
    page.fill(x + w // 2 - 24, y + int(h * 0.42), 48, 8, GOLD)
    for i in range(5):
        cx = x + 8 + i * (w - 16) // 4
        page.fill(cx - 3, y + int(h * 0.55), 6, int(h * 0.32), INK)
    page.fill(x, y + int(h * 0.88), w, 6, INK)


def parliament(page, x, y, w, h):
    """A pediment on columns, for the India story."""
    page.line(x + 4, y + int(h * 0.30), x + w // 2, y + 4, INK)
    page.line(x + w // 2, y + 4, x + w - 4, y + int(h * 0.30), INK)
    page.fill(x + 4, y + int(h * 0.30), w - 8, 6, INK)
    for i in range(5):
        cx = x + 8 + i * (w - 16) // 4
        page.fill(cx - 3, y + int(h * 0.38), 6, int(h * 0.50), INK)
    page.fill(x, y + int(h * 0.88), w, 6, INK)


def curve(page, x, y, w, h):
    """A rising wavy curve, for the Riemann story."""
    page.line(x, y + h - 6, x + w, y + h - 6, GREY)
    page.line(x, y + 4, x, y + h - 6, GREY)
    prev = None
    for i in range(w + 1):
        t = i / w
        yy = y + int(h * 0.75 - h * 0.55 * t + 8 * (1 if (i // 12) % 2 else -1))
        if prev is not None:
            page.line(prev[0], prev[1], x + i, yy, RED)
        prev = (x + i, yy)


# ---------------------------------------------------------------- png
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(page, path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += page.buf[yy * W * 3:(yy + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- page
MARGIN = 36
CW = W - 2 * MARGIN


def build():
    p = Page()

    # masthead
    p.rule(MARGIN, 28, CW, INK, 3)
    p.text_center(46, "The Daily World", 8, INK)
    p.rule(MARGIN, 118, CW, INK, 2)
    p.text_center(130, "Friday 4 December 2026", 3, INK)
    p.rule(MARGIN, 164, CW, INK, 3)

    # lead story
    p.text(MARGIN, 184, "Kyiv - War in Europe", 2, RED)
    p.text(MARGIN, 210, "Ukraine endures", 4, INK)
    p.text(MARGIN, 248, "another night of strikes", 4, INK)

    # lead picture, full width, with caption
    skyline(p, MARGIN, 296, CW, 150)
    p.text(MARGIN, 454, "Smoke rises over Kyiv after overnight strikes. Illustration.", 2, GREY)

    # lead body, full width
    p.paragraph(
        MARGIN, 486,
        "Russian air strikes hit Ukrainian cities again overnight, the latest "
        "in a sustained campaign against power plants and civilian "
        "infrastructure as winter closes in. Air defences shot down many of "
        "the drones and missiles, officials said, but damage and power cuts "
        "were reported across several regions.",
        2, CW, leading=18)

    # three columns: El Nino, Senate, India
    col_w = (CW - 2 * 20) // 3
    col_y = 596
    p.rule(MARGIN, col_y - 12, CW, INK, 2)

    x0 = MARGIN
    sun_sea(p, x0 + 100, col_y, col_w - 200, 54)
    p.paragraph(x0, col_y + 62, "Record El Nino declared", 3, col_w, leading=26)
    p.paragraph(
        x0, col_y + 122,
        "Meteorologists say the current El Nino is now the strongest on "
        "record, pushing global temperatures higher worldwide.",
        2, col_w, leading=18)

    x1 = MARGIN + col_w + 20
    dome(p, x1 + 100, col_y, col_w - 200, 54)
    p.paragraph(x1, col_y + 62, "Senate passes Epstein bill", 3, col_w, leading=26)
    p.paragraph(
        x1, col_y + 122,
        "The US Senate passed a bill ordering the Justice Department to "
        "release its files on Jeffrey Epstein.",
        2, col_w, leading=18)

    x2 = MARGIN + 2 * (col_w + 20)
    parliament(p, x2 + 100, col_y, col_w - 200, 54)
    p.paragraph(x2, col_y + 62, "India advances women's quota", 3, col_w, leading=26)
    p.paragraph(
        x2, col_y + 122,
        "India pressed ahead with bills to reserve a third of seats in "
        "parliament and state assemblies for women.",
        2, col_w, leading=18)

    # Riemann + Sudan, two across
    band_y = 836
    p.rule(MARGIN, band_y - 12, CW, INK, 2)
    half = (CW - 20) // 2
    curve(p, MARGIN, band_y, 90, 60)
    p.paragraph(MARGIN + 104, band_y, "The $1M question", 3, half - 104, leading=26)
    p.paragraph(
        MARGIN + 104, band_y + 30,
        "No proof yet of the Riemann hypothesis, the puzzle about the "
        "primes, worth $1 million.",
        2, half - 104, leading=18)

    x3 = MARGIN + half + 20
    p.paragraph(x3, band_y, "UAE leaves Sudan Quad", 3, half, leading=26)
    p.paragraph(
        x3, band_y + 30,
        "The United Arab Emirates has left the Quad group mediating Sudan's "
        "war, a blow to peace efforts.",
        2, half, leading=18)

    # also today
    p.rule(MARGIN, 928, CW, INK, 2)
    p.text(MARGIN, 940, "Also today", 2, RED)
    p.paragraph(
        MARGIN, 960,
        "Turkey: strong quake shakes the east - Hasina: court cases move "
        "forward in Dhaka - Gukesh: the world chess champion stays in the hunt",
        2, CW, leading=18)

    return p


def main():
    page = build()
    size = write_png(page, OUT)
    print("wrote", OUT, size, "bytes")


if __name__ == "__main__":
    main()

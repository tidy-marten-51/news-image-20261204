"""The Daily World: Friday 4 December 2026 in one image.

Entry for the make.fun competition news-image-20261204.

The program draws a newspaper front page that sums up the world news of
Friday 4 December 2026 and writes it as a PNG to /output/entry.png (or
to $MAKEFUN_OUTPUT_DIR/entry.png when that variable is set).  It uses
only the Python standard library: the page is painted pixel by pixel
into an RGB framebuffer and encoded as a PNG with zlib.  Nothing in the
drawing reads a clock or a random source, so two runs of the program
write exactly the same bytes.

The page, top to bottom:
  * a masthead naming the paper and the date the page sums up,
  * the lead story: Russia's third straight day of strikes on Ukraine,
  * two half-width stories: the record El Nino and the US Senate's
    Epstein-files bill,
  * three third-width stories: India's quota bills, the Riemann prize
    question, and the UAE leaving the Sudan peace group,
  * an "also today" strip with three shorter items from the same day.

The stories are the ones reported by 4 December 2026: the strikes and
Kyiv's day of mourning, the WMO's warning of the strongest El Nino on
record, the Senate clearing the Epstein files bill, India's parliament
passing the women's reservation and delimitation bills, the Clay
Institute's undecided 1 million dollar prize for the AI-assisted
Riemann proof, the UAE withdrawing from the Sudan Quad, the 5.5
earthquake in Turkey, Sheikh Hasina postponing her return to
Bangladesh, and Gukesh's draw in game 7 of the World Chess
Championship.
"""

import math
import os
import struct
import zlib

# ---------------------------------------------------------------- canvas

WIDTH = 1000
HEIGHT = 1000

PAPER = (247, 243, 232)
PANEL_BG = (255, 253, 247)
INK = (26, 26, 32)
WHITE = (255, 255, 255)
NAVY = (23, 37, 84)
RED = (178, 34, 34)
BLUE = (29, 78, 216)
TEAL = (13, 115, 119)
ORANGE = (194, 65, 12)
GOLD = (212, 160, 32)
SAFFRON = (233, 126, 34)
GREEN = (21, 101, 52)
CRIMSON = (153, 27, 27)
PURPLE = (91, 33, 182)
SLATE = (100, 116, 139)
SLATE_DARK = (71, 85, 105)
SKY = (147, 197, 253)
YELLOW = (250, 204, 21)
FLAME = (249, 115, 22)
PALE_AMBER = (254, 243, 199)
PALE_GRAY = (226, 232, 240)
PALE_BLUE = (219, 234, 254)


class Canvas:
    """A minimal RGB raster with the primitives the page is drawn with."""

    def __init__(self, width, height, background):
        self.w = width
        self.h = height
        self.px = bytearray(background * (width * height))

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(int(x), 0)
        y0 = max(int(y), 0)
        x1 = min(int(x) + int(w), self.w)
        y1 = min(int(y) + int(h), self.h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def rect_outline(self, x, y, w, h, color, width=1):
        self.fill_rect(x, y, w, width, color)
        self.fill_rect(x, y + h - width, w, width, color)
        self.fill_rect(x, y, width, h, color)
        self.fill_rect(x + w - width, y, width, h, color)

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(r * r - dy * dy, 0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def fill_ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for dy in range(-ry, ry + 1):
            frac = 1.0 - (dy / ry) ** 2
            dx = int(rx * math.sqrt(max(frac, 0.0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        x0 = int(round(x0))
        y0 = int(round(y0))
        x1 = int(round(x1))
        y1 = int(round(y1))
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        r = width // 2
        for i in range(steps + 1):
            x = round(x0 + (x1 - x0) * i / steps)
            y = round(y0 + (y1 - y0) * i / steps)
            if r > 0:
                self.fill_circle(x, y, r, color)
            else:
                self.set_px(x, y, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        y_lo = max(int(math.floor(min(ys))), 0)
        y_hi = min(int(math.ceil(max(ys))), self.h - 1)
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            nodes = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= y < by) or (by <= y < ay):
                    nodes.append(ax + (y - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa = int(nodes[i])
                xb = int(nodes[i + 1])
                self.fill_rect(xa, y, xb - xa + 1, 1, color)


# ------------------------------------------------------------------ font
# A 5x7 pixel font, drawn from scratch for this page.  Each glyph is
# seven rows; in each row the five bits run from the leftmost pixel
# (16) to the rightmost (1).  Only upper-case letters, digits and a
# small set of punctuation are needed, so the page's copy sticks to
# them: no dollar sign, no em dash, no curly quotes.

FONT = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 17, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    "'": (4, 4, 8, 0, 0, 0, 0),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "-": (0, 0, 0, 15, 0, 0, 0),
    "+": (0, 4, 4, 14, 4, 4, 0),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "&": (12, 18, 18, 12, 21, 18, 13),
}


def text_width(text, scale):
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(cv, x, y, text, scale, color, bold=False):
    """Draw text with its top-left corner at (x, y); returns its width."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (16 >> col):
                    w = scale + 1 if (bold and col < 4) else scale
                    cv.fill_rect(cx + col * scale, y + row * scale, w, scale, color)
        cx += 6 * scale
    return cx - x - scale


def draw_text_centered(cv, center_x, y, text, scale, color, bold=False):
    w = text_width(text, scale)
    return draw_text(cv, center_x - w // 2, y, text, scale, color, bold)


def draw_text_right(cv, right_x, y, text, scale, color, bold=False):
    w = text_width(text, scale)
    return draw_text(cv, right_x - w, y, text, scale, color, bold)


def wrap_text(text, max_chars):
    """Split text into lines of at most max_chars, breaking on spaces."""
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= max_chars:
            current += " " + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ----------------------------------------------------------------- icons

def burst_points(cx, cy, r_out, r_in, spikes=12):
    pts = []
    for i in range(spikes * 2):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / spikes
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def icon_explosion(cv, cx, cy):
    """A jagged orange blast with grey smoke puffs above it."""
    cv.fill_circle(cx - 44, cy - 52, 20, SLATE)
    cv.fill_circle(cx - 8, cy - 62, 24, SLATE_DARK)
    cv.fill_circle(cx + 34, cy - 50, 18, SLATE)
    cv.polygon(burst_points(cx, cy + 6, 66, 30), FLAME)
    cv.polygon(burst_points(cx, cy + 6, 42, 20), YELLOW)
    cv.polygon(burst_points(cx, cy + 6, 20, 10), WHITE)
    for dx, dy in ((-56, 44), (-34, 58), (40, 52), (58, 38)):
        cv.fill_circle(cx + dx, cy + dy, 4, SLATE)


def icon_sun_waves(cv, cx, cy):
    """A blazing sun over three blue waves: the record El Nino."""
    for i in range(8):
        a = -math.pi / 2 + i * math.pi / 4
        x0 = cx + 30 * math.cos(a)
        y0 = cy - 8 + 30 * math.sin(a)
        x1 = cx + 42 * math.cos(a)
        y1 = cy - 8 + 42 * math.sin(a)
        cv.line(x0, y0, x1, y1, GOLD, 4)
    cv.fill_circle(cx, cy - 8, 26, YELLOW)
    cv.fill_circle(cx, cy - 8, 20, FLAME)
    for k, yy in enumerate((cy + 26, cy + 38, cy + 50)):
        for x in range(cx - 46, cx + 47, 4):
            dy = int(4 * math.sin((x - cx + k * 9) * math.pi / 23))
            cv.set_px(x, yy + dy, BLUE)
            cv.set_px(x, yy + dy + 1, BLUE)
            cv.set_px(x, yy + dy + 2, BLUE)


def icon_capitol(cv, cx, cy):
    """A domed capitol building on pale blue."""
    cv.fill_rect(cx - 44, cy - 44, 88, 88, PALE_BLUE)
    cv.fill_rect(cx - 38, cy + 26, 76, 8, NAVY)
    for dx in (-30, -12, 6, 24):
        cv.fill_rect(cx + dx, cy - 2, 6, 28, NAVY)
    cv.fill_rect(cx - 38, cy - 6, 76, 5, NAVY)
    cv.fill_ellipse(cx, cy - 6, 26, 18, NAVY)
    cv.fill_ellipse(cx, cy - 4, 21, 13, SKY)
    cv.fill_rect(cx - 26, cy - 14, 52, 10, NAVY)
    cv.fill_rect(cx - 2, cy - 34, 4, 20, NAVY)
    cv.fill_rect(cx + 2, cy - 34, 14, 8, RED)


def icon_parliament(cv, cx, cy):
    """A small parliament house: pediment, columns and steps."""
    cv.fill_rect(cx - 22, cy - 22, 44, 44, PALE_AMBER)
    cv.polygon([(cx - 20, cy - 10), (cx, cy - 20), (cx + 20, cy - 10)],
               SAFFRON)
    for dx in (-15, -4, 7):
        cv.fill_rect(cx + dx, cy - 10, 4, 22, INK)
    cv.fill_rect(cx - 20, cy + 12, 40, 3, INK)
    cv.fill_rect(cx - 22, cy + 16, 44, 3, INK)


def icon_pi(cv, cx, cy):
    """The letter pi in purple, with the first primes beneath it."""
    cv.fill_rect(cx - 22, cy - 22, 44, 44, (237, 233, 254))
    cv.fill_rect(cx - 13, cy - 14, 26, 5, PURPLE)
    cv.fill_rect(cx - 13, cy - 14, 4, 26, PURPLE)
    cv.fill_rect(cx + 9, cy - 14, 4, 26, PURPLE)
    cv.fill_rect(cx - 13, cy - 6, 4, 5, PURPLE)
    draw_text_centered(cv, cx, cy + 14, "2 3 5 7", 1, PURPLE, True)


def icon_cracked_circle(cv, cx, cy):
    """A green ring split by a jagged crack: a peace group breaking up."""
    cv.fill_circle(cx, cy, 20, GREEN)
    cv.fill_circle(cx, cy, 14, PANEL_BG)
    crack = [(cx - 4, cy - 22), (cx + 2, cy - 12), (cx - 4, cy - 4),
             (cx + 3, cy + 4), (cx - 3, cy + 12), (cx + 4, cy + 22),
             (cx - 2, cy + 22), (cx - 8, cy + 12), (cx - 1, cy + 4),
             (cx - 8, cy - 4), (cx - 2, cy - 12), (cx - 8, cy - 22)]
    cv.polygon(crack, PANEL_BG)
    cv.line(cx - 4, cy - 22, cx + 2, cy - 12, INK, 1)
    cv.line(cx + 2, cy - 12, cx - 4, cy - 4, INK, 1)
    cv.line(cx - 4, cy - 4, cx + 3, cy + 4, INK, 1)
    cv.line(cx + 3, cy + 4, cx - 3, cy + 12, INK, 1)
    cv.line(cx - 3, cy + 12, cx + 4, cy + 22, INK, 1)


# ---------------------------------------------------------------- panels

def panel(cv, x, y, w, h, kicker, kicker_color, kicker_h):
    cv.fill_rect(x, y, w, h, PANEL_BG)
    cv.rect_outline(x, y, w, h, INK, 2)
    cv.fill_rect(x, y, w, kicker_h, kicker_color)
    draw_text(cv, x + 14, y + (kicker_h - 14) // 2, kicker, 2, WHITE, True)


def story(cv, x, y, headline, body, head_scale, head_step, body_chars,
          body_step, body_top):
    yy = y
    for line in headline:
        draw_text(cv, x, yy, line, head_scale, INK, True)
        yy += head_step
    yy = body_top
    for line in wrap_text(body, body_chars):
        draw_text(cv, x, yy, line, 2, INK)
        yy += body_step
    return yy


# ------------------------------------------------------------------ page

def build_page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    cv.rect_outline(10, 10, WIDTH - 20, HEIGHT - 20, INK, 3)
    cv.rect_outline(18, 18, WIDTH - 36, HEIGHT - 36, INK, 1)

    # Masthead.
    draw_text(cv, 36, 24, "FRIDAY EDITION", 2, INK)
    draw_text_right(cv, 964, 24, "ONE DAY - ONE IMAGE", 2, INK)
    draw_text_centered(cv, 500, 46, "THE DAILY WORLD", 9, INK, True)
    cv.fill_rect(36, 120, 928, 4, INK)
    cv.fill_rect(36, 130, 928, 1, INK)

    # The date band: the day this page sums up, named in full.
    cv.fill_rect(36, 140, 928, 54, NAVY)
    draw_text_centered(cv, 500, 150, "FRIDAY 4 DECEMBER 2026", 5, WHITE, True)
    draw_text_centered(cv, 500, 204, "THE WORLD'S NEWS OF ONE DAY, IN ONE IMAGE",
                       2, INK)

    # Lead story: Russia's third straight day of strikes on Ukraine.
    panel(cv, 36, 240, 928, 236, "TOP STORY - UKRAINE WAR", RED, 30)
    icon_explosion(cv, 148, 372)
    story(cv, 272, 288,
          ["THIRD DAY OF STRIKES", "ON UKRAINE"],
          "RUSSIA HITS UKRAINE FOR A THIRD STRAIGHT DAY; 4 KILLED IN "
          "KYIV, 33 ACROSS THE COUNTRY. KYIV MARKS FRIDAY A DAY OF "
          "MOURNING. BERLIN SUMMONS MOSCOW'S ENVOY; THE US SAYS PUTIN "
          "IS NOT SERIOUS ABOUT PEACE.",
          5, 48, 56, 20, 390)

    # Two half-width stories.
    panel(cv, 36, 492, 456, 238, "CLIMATE - EL NINO", TEAL, 26)
    icon_sun_waves(cv, 84, 606)
    story(cv, 144, 534,
          ["STRONGEST EL NINO", "EVER RECORDED"],
          "THE UN WARNS THE 2026-27 EL NINO IS THE STRONGEST SINCE "
          "1950, SET TO PEAK IN DECEMBER-JANUARY. NOVEMBER WAS THE "
          "FIRST MONTH EVER 2C ABOVE PRE-INDUSTRIAL LEVELS.",
          3, 30, 24, 19, 592)

    panel(cv, 508, 492, 456, 238, "UNITED STATES - POLITICS", NAVY, 26)
    icon_capitol(cv, 556, 606)
    story(cv, 616, 534,
          ["SENATE CLEARS BILL", "ON EPSTEIN FILES"],
          "THE US SENATE CLEARS A BILL TO RELEASE MORE JEFFREY "
          "EPSTEIN FILES, PILING PRESSURE ON TRUMP. THE PRESIDENT IS "
          "ALSO EXPECTED TO ISSUE MORE THAN 60 PARDONS.",
          3, 30, 24, 19, 592)

    # Three third-width stories.
    panel(cv, 36, 746, 300, 166, "INDIA", SAFFRON, 24)
    icon_parliament(cv, 68, 812)
    story(cv, 98, 782,
          ["INDIA PASSES", "QUOTA BILLS"],
          "PARLIAMENT PASSES WOMEN'S RESERVATION AND DELIMITATION "
          "BILLS, 177-65.",
          2, 20, 18, 16, 824)

    panel(cv, 350, 746, 300, 166, "SCIENCE - MATHS", PURPLE, 24)
    icon_pi(cv, 382, 812)
    story(cv, 412, 782,
          ["AI PROOF OF", "RIEMANN PRIZE"],
          "CLAY INSTITUTE UNDECIDED ON A 1 MILLION DOLLAR PRIZE FOR "
          "THE AI-ASSISTED PROOF.",
          2, 20, 18, 16, 824)

    panel(cv, 664, 746, 300, 166, "SUDAN - DIPLOMACY", SLATE_DARK, 24)
    icon_cracked_circle(cv, 696, 812)
    story(cv, 726, 782,
          ["UAE QUITS", "SUDAN QUAD"],
          "THE UAE LEAVES THE GROUP WORKING ON SUDAN, CITING "
          "DIFFERENCES OVER PEACE.",
          2, 20, 18, 16, 824)

    # Also today: three shorter items from the same day.
    cv.fill_rect(36, 926, 928, 42, NAVY)
    draw_text_centered(cv, 500, 932,
                       "ALSO TODAY: 5.5 QUAKE IN TURKEY - HASINA "
                       "POSTPONES RETURN TO BANGLADESH", 2, WHITE)
    draw_text_centered(cv, 500, 950,
                       "GUKESH DRAWS GAME 7 AT WORLD CHESS "
                       "CHAMPIONSHIP, TRAILING 5-3", 2, WHITE)

    return cv


# ------------------------------------------------------------------- png

def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


def main():
    data = png_bytes(build_page())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote", path, len(data), "bytes")


if __name__ == "__main__":
    main()

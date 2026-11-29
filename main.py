"""THE WORLD -- 29 NOVEMBER 2026.

Draws one 1024x1024 newspaper front page summing up Sunday
29 November 2026 in five stories, with a hand-built 5x7 bitmap
font and a pure-stdlib PNG writer. No network, no files read:
everything on the page is drawn by this program.
"""

import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

W, H = 1024, 1024

PAPER = (245, 239, 227)
INK = (20, 33, 61)
WHITE = (255, 255, 255)
BORDER = (216, 208, 188)
RED = (193, 39, 45)
TEAL = (14, 124, 123)
AMBER = (183, 121, 31)
SLATE = (51, 80, 122)
GREEN = (90, 125, 42)
GREY = (90, 88, 80)

# 5x7 bitmap font, '#' = ink. Uppercase, digits and punctuation only;
# all page text is set in capitals.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    '.': (".....", ".....", ".....", ".....", ".....", ".....", ".##.."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", "..#..", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ')': ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    '&': (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
}


class Canvas:
    """An RGB pixel buffer with rect, disc, line and bitmap-text drawing."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        steps = max(dx, dy, 1)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s // steps
            y = y0 + (y1 - y0) * s // steps
            self.fill(x - t // 2, y - t // 2, t, t, c)

    def frame(self, x, y, w, h, c, t=2):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def text(self, x, y, s, c, msg):
        """Draw msg in capitals at scale s; returns width in pixels."""
        cx = x
        for ch in msg.upper():
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == '#':
                        self.fill(cx + col * s, y + row * s, s, s, c)
            cx += 6 * s
        return cx - x - s

    def text_w(self, s, msg):
        return (len(msg) * 6 - 1) * s

    def wrap(self, s, msg, max_w):
        """Word-wrap msg into lines no wider than max_w at scale s."""
        lines, cur = [], ""
        for word in msg.upper().split():
            trial = (cur + " " + word).strip()
            if self.text_w(s, trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def write_png(cv, path):
    """Encode the canvas as a deterministic PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- page art

def ballot_box(cv, x, y, s, box_c, lid_c):
    """A ballot box with a paper going in and a check mark."""
    cv.fill(x, y + 14 * s, 26 * s, 20 * s, box_c)
    cv.fill(x - 2 * s, y + 12 * s, 30 * s, 3 * s, lid_c)
    cv.fill(x + 9 * s, y + 12 * s, 8 * s, 2 * s, PAPER)
    cv.fill(x + 8 * s, y + 2 * s, 10 * s, 11 * s, WHITE)
    cv.frame(x + 8 * s, y + 2 * s, 10 * s, 11 * s, lid_c, s)
    cv.line(x + 10 * s, y + 7 * s, x + 12 * s, y + 10 * s, RED, s)
    cv.line(x + 12 * s, y + 10 * s, x + 16 * s, y + 4 * s, RED, s)
    cv.disc(x + 13 * s, y + 24 * s, 3 * s, WHITE)


def school_burst(cv, x, y, s):
    """A schoolhouse under a burst of alarm lines."""
    cv.fill(x, y + 12 * s, 26 * s, 18 * s, (214, 164, 92))
    cv.line(x - 2 * s, y + 12 * s, x + 13 * s, y + 2 * s, RED, 2 * s)
    cv.line(x + 28 * s, y + 12 * s, x + 13 * s, y + 2 * s, RED, 2 * s)
    cv.fill(x + 4 * s, y + 18 * s, 4 * s, 5 * s, INK)
    cv.fill(x + 18 * s, y + 18 * s, 4 * s, 5 * s, INK)
    cv.fill(x + 11 * s, y + 23 * s, 5 * s, 7 * s, INK)
    for dx, dy in ((-8, -6), (0, -10), (8, -6), (-12, 2), (12, 2)):
        cv.line(x + 13 * s, y + 2 * s, x + 13 * s + dx, y + 2 * s + dy, AMBER, s)


def cloud_bolt(cv, x, y, s):
    """A cloud with a lightning bolt."""
    cv.disc(x + 8 * s, y + 12 * s, 7 * s, SLATE)
    cv.disc(x + 16 * s, y + 9 * s, 9 * s, SLATE)
    cv.disc(x + 24 * s, y + 13 * s, 6 * s, SLATE)
    cv.fill(x + 4 * s, y + 12 * s, 24 * s, 7 * s, SLATE)
    pts = [(16, 18), (11, 30), (15, 30), (12, 40), (20, 27), (16, 27)]
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        cv.line(x + a[0] * s, y + a[1] * s, x + b[0] * s, y + b[1] * s,
                (250, 200, 40), s)


def tennis_ball(cv, x, y, s):
    """A tennis ball with curved seams."""
    cv.disc(x + 14 * s, y + 14 * s, 13 * s, (190, 205, 60))
    for k in range(-12, 13):
        off = int(11 * s * (1 - (k / 13.0) ** 2) ** 0.5)
        cv.fill(x + 14 * s + k, y + 14 * s - off, s, s, WHITE)
        cv.fill(x + 14 * s + k, y + 14 * s + off - s, s, s, WHITE)
    cv.fill(x + 2 * s, y + 13 * s, 2 * s, 2 * s, WHITE)
    cv.fill(x + 24 * s, y + 13 * s, 2 * s, 2 * s, WHITE)


def panel(cv, x, y, w, h, accent, kicker, headline, body, icon, hscale=4):
    cv.fill(x, y, w, h, WHITE)
    cv.frame(x, y, w, h, BORDER, 2)
    cv.fill(x, y, w, 10, accent)
    tx = x + 22
    cv.text(tx, y + 26, 3, accent, kicker)
    reserve = 130 if icon else 0
    hl = cv.wrap(hscale, headline, w - 44 - reserve)
    yy = y + 58
    for ln in hl:
        cv.text(tx, yy, hscale, INK, ln)
        yy += hscale * 7 + 6
    yy += 6
    for ln in cv.wrap(2, body, w - 44 - reserve):
        cv.text(tx, yy, 2, GREY, ln)
        yy += 20
    if icon:
        icon(cv, x + w - 132, y + 62, 2)


def build():
    cv = Canvas(W, H, PAPER)

    # Masthead.
    cv.fill(0, 0, W, 118, INK)
    cv.fill(0, 112, W, 6, RED)
    cv.text(28, 22, 7, WHITE, "THE WORLD")
    cv.text(28, 82, 3, (200, 205, 220), "SUNDAY, 29 NOVEMBER 2026")
    right = "IN ONE IMAGE"
    cv.text(W - 28 - cv.text_w(3, right), 82, 3, (200, 205, 220), right)
    cv.text(W - 28 - cv.text_w(4, "FIVE STORIES"), 26, 4, (250, 200, 40),
            "FIVE STORIES")

    # Lead story: Taiwan.
    panel(cv, 24, 134, 976, 252, TEAL, "TAIWAN",
          "KMT SWEEPS LOCAL POLLS AS NUCLEAR VOTE PASSES",
          "The opposition KMT takes 11 of 22 mayor and county posts "
          "against 10 for the ruling DPP. Voters back restarting nuclear "
          "power: 7.4 million yes to 4.6 million no, about 62 percent.",
          lambda c, x, y, s: ballot_box(c, x, y, s, TEAL, INK))

    # Second row.
    panel(cv, 24, 402, 482, 252, AMBER, "AFGHANISTAN",
          "BLAST BESIDE SCHOOL KILLS 10, WOUNDS 110",
          "An explosion at a mining-explosives depot in Asadabad, Kunar. "
          "Most of the wounded are children.",
          lambda c, x, y, s: school_burst(c, x, y, s), hscale=3)
    panel(cv, 518, 402, 482, 252, RED, "SPAIN",
          "SPAIN VOTES IN SNAP GENERAL ELECTION",
          "38.7 million voters choose 350 Congress seats. Polls favour "
          "the conservative People's Party.",
          lambda c, x, y, s: ballot_box(c, x, y, s, RED, INK), hscale=3)

    # Third row.
    panel(cv, 24, 670, 482, 252, SLATE, "UNITED STATES",
          "HACKERS BREACH U.S. AIR FORCE CLOUD",
          "Cloud One, the Air Force's flagship cloud, is breached. "
          "Sensitive military data is at risk.",
          lambda c, x, y, s: cloud_bolt(c, x, y, s), hscale=3)
    panel(cv, 518, 670, 482, 252, GREEN, "SPORT - DAVIS CUP",
          "SPAIN INTO DAVIS CUP FINAL",
          "Carlos Alcaraz powers Spain past Britain 2-0 in Bologna. "
          "Spain play the final on Sunday.",
          lambda c, x, y, s: tennis_ball(c, x, y, s), hscale=3)

    # Footer: sources.
    cv.fill(0, 938, W, 86, INK)
    cv.text(28, 956, 2, (200, 205, 220),
            "SOURCES: REUTERS - THE HINDU - BBC - REPORTED 29 NOVEMBER 2026")
    cv.text(28, 986, 2, (200, 205, 220),
            "MAKE.FUN - THE WORLD IN ONE IMAGE - ALL FIVE STORIES VERIFIED")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(build(), path)
    print("wrote %s (%d bytes)" % (path, size))


if __name__ == "__main__":
    main()

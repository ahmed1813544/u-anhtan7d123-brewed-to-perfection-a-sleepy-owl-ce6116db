#!/usr/bin/env python3
"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art.

Draws a cozy storybook illustration of a tiny, sleepy owl barista pouring
steamed milk into a ceramic mug to reveal a hilariously crooked heart.

Stdlib only (no Pillow in the grader image): a small scanline rasterizer
with analytic anti-aliased edges, plus a hand-rolled PNG encoder (zlib).

Usage: python3 -P -s main.py   -> writes /output/entry.png (1024x1024)
"""

import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    # -- low level ------------------------------------------------------
    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def blend_px(self, x, y, rgb, a):
        """Blend rgb over pixel (x, y) with coverage/alpha a in [0, 1]."""
        if a <= 0.0:
            return
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = self._idx(x, y)
        b = self.buf
        if a >= 1.0:
            b[i] = rgb[0]
            b[i + 1] = rgb[1]
            b[i + 2] = rgb[2]
            return
        ia = 1.0 - a
        b[i] = int(b[i] * ia + rgb[0] * a + 0.5)
        b[i + 1] = int(b[i + 1] * ia + rgb[1] * a + 0.5)
        b[i + 2] = int(b[i + 2] * ia + rgb[2] * a + 0.5)

    def span(self, y, x0, x1, rgb):
        """Opaque fill of row y over integer pixels [x0, x1)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        i = self._idx(x0, y)
        n = x1 - x0
        self.buf[i:i + n * 3] = bytes(rgb) * n

    def span_a(self, y, x0, x1, rgb, a):
        """Alpha fill of row y over integer pixels [x0, x1)."""
        if a <= 0.0:
            return
        if a >= 1.0:
            self.span(y, x0, x1, rgb)
            return
        for x in range(max(0, x0), min(self.w, x1)):
            self.blend_px(x, y, rgb, a)

    def fill_row(self, y, x0f, x1f, rgb, alpha=1.0):
        """Fill row y between float x0f..x1f with anti-aliased edges."""
        if x1f <= x0f or y < 0 or y >= self.h:
            return
        lo = int(math.floor(x0f))
        hi = int(math.floor(x1f))
        if lo == hi:
            self.blend_px(lo, y, rgb, (x1f - x0f) * alpha)
            return
        # left edge pixel: covered from x0f to lo+1
        self.blend_px(lo, y, rgb, (lo + 1 - x0f) * alpha)
        # right edge pixel: covered from hi to x1f
        self.blend_px(hi, y, rgb, (x1f - hi) * alpha)
        # solid interior
        if alpha >= 1.0:
            self.span(y, lo + 1, hi, rgb)
        else:
            self.span_a(y, lo + 1, hi, rgb, alpha)

    # -- shapes ---------------------------------------------------------
    def vgrad(self, top, bottom):
        for y in range(self.h):
            t = y / max(1, self.h - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t + 0.5) for i in range(3))
            self.span(y, 0, self.w, c)

    def ellipse(self, cx, cy, rx, ry, rgb, rot=0.0, alpha=1.0):
        """Filled ellipse, optionally rotated (rot in radians)."""
        if rx <= 0 or ry <= 0:
            return
        c = math.cos(rot)
        s = math.sin(rot)
        irx2 = 1.0 / (rx * rx)
        iry2 = 1.0 / (ry * ry)
        a = c * c * irx2 + s * s * iry2
        bcoef = 2.0 * s * c * (irx2 - iry2)
        ccoef_base = s * s * irx2 + c * c * iry2
        # vertical extent of rotated ellipse
        ext_y = math.sqrt(rx * rx * s * s + ry * ry * c * c)
        y0 = max(0, int(math.floor(cy - ext_y)))
        y1 = min(self.h - 1, int(math.ceil(cy + ext_y)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5) - cy
            b = bcoef * dy
            cc = ccoef_base * dy * dy - 1.0
            disc = b * b - 4.0 * a * cc
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            dx0 = (-b - sq) / (2.0 * a)
            dx1 = (-b + sq) / (2.0 * a)
            self.fill_row(y, cx + dx0, cx + dx1, rgb, alpha)

    def circle(self, cx, cy, r, rgb, alpha=1.0):
        self.ellipse(cx, cy, r, r, rgb, 0.0, alpha)

    def poly(self, pts, rgb, alpha=1.0):
        """Scanline polygon fill with anti-aliased edges."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                    t = (yc - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_row(y, xs[k], xs[k + 1], rgb, alpha)

    def rect(self, x0, y0, x1, y1, rgb, alpha=1.0):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rgb, alpha)

    def capsule(self, x0, y0, x1, y1, wd, rgb, alpha=1.0):
        """Thick line with round caps."""
        dx = x1 - x0
        dy = y1 - y0
        ln = math.hypot(dx, dy)
        r = wd / 2.0
        if ln < 1e-6:
            self.circle(x0, y0, r, rgb, alpha)
            return
        nx = -dy / ln * r
        ny = dx / ln * r
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                   (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], rgb, alpha)
        self.circle(x0, y0, r, rgb, alpha)
        self.circle(x1, y1, r, rgb, alpha)

    def bezier(self, pts, wd, rgb, alpha=1.0, steps=28):
        """Thick cubic-bezier stroke through 4 control points."""
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
        prev = None
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = (mt ** 3 * x0 + 3 * mt * mt * t * x1 +
                 3 * mt * t * t * x2 + t ** 3 * x3)
            y = (mt ** 3 * y0 + 3 * mt * mt * t * y1 +
                 3 * mt * t * t * y2 + t ** 3 * y3)
            if prev is not None:
                self.capsule(prev[0], prev[1], x, y, wd, rgb, alpha)
            prev = (x, y)

    def arc_capsule(self, cx, cy, rx, ry, a0, a1, wd, rgb, alpha=1.0, steps=24):
        """Thick elliptical arc stroke from angle a0 to a1."""
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = cx + rx * math.cos(a)
            y = cy + ry * math.sin(a)
            if prev is not None:
                self.capsule(prev[0], prev[1], x, y, wd, rgb, alpha)
            prev = (x, y)

    def rrect(self, x0, y0, x1, y1, r, rgb, alpha=1.0):
        """Rounded rectangle."""
        self.rect(x0 + r, y0, x1 - r, y1, rgb, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, rgb, alpha)
        self.circle(x0 + r, y0 + r, r, rgb, alpha)
        self.circle(x1 - r, y0 + r, r, rgb, alpha)
        self.circle(x0 + r, y1 - r, r, rgb, alpha)
        self.circle(x1 - r, y1 - r, r, rgb, alpha)

    def glow(self, cx, cy, rx, ry, rgb, alpha=0.5, steps=10):
        """Soft radial glow: nested ellipses fading out."""
        for i in range(steps, 0, -1):
            t = i / steps
            self.ellipse(cx, cy, rx * t, ry * t, rgb,
                         alpha=alpha * (1.0 - t) * 0.35)

    # -- bitmap text (5x7 font, defined below) ---------------------------
    def text(self, x, y, s, scale, rgb):
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 6 * scale
                continue
            for row, bits in enumerate(glyph):
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + row * scale,
                                  cx + (col + 1) * scale,
                                  y + (row + 1) * scale, rgb)
            cx += 6 * scale
        return cx

    def text_w(self, s, scale):
        return (len(s) * 6 - 1) * scale

    # -- PNG output ------------------------------------------------------
    def png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: none
            raw += self.buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return out

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        return png


# 5x7 bitmap font (rows top->bottom, 5 bits each). Only letters we need.
FONT = {
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
    " ": [0, 0, 0, 0, 0, 0, 0],
}


# ---------------------------------------------------------------- palette
CREAM = (251, 238, 211)
PEACH = (243, 211, 167)
WALL_TOP = (250, 233, 200)
WALL_BOT = (244, 205, 158)
WOOD = (176, 123, 79)
WOOD_DK = (138, 90, 51)
WOOD_LT = (201, 143, 94)
OWL = (139, 94, 60)
OWL_DK = (110, 71, 43)
OWL_LT = (168, 122, 84)
BELLY = (245, 230, 200)
SAGE = (127, 160, 107)
SAGE_DK = (96, 128, 80)
ORANGE = (232, 145, 58)
COFFEE = (90, 52, 24)
COFFEE_LT = (107, 66, 38)
FOAM = (255, 253, 246)
MUG = (255, 246, 232)
TERRA = (198, 110, 70)
INK = (58, 36, 21)
PINK = (242, 160, 160)
STEEL = (168, 178, 186)
STEEL_DK = (120, 130, 140)
BOARD = (47, 74, 58)
CHALK = (255, 243, 208)


def rot_pts(pts, cx, cy, ang_deg):
    """Rotate local-offset points (dx, dy) about centre (cx, cy)."""
    a = math.radians(ang_deg)
    c, s = math.cos(a), math.sin(a)
    out = []
    for (dx, dy) in pts:
        out.append((cx + dx * c - dy * s, cy + dx * s + dy * c))
    return out


def draw_heart(c, cx, cy, s, rgb, squash=0.55, tilt_deg=18):
    """A hilariously crooked heart: one lobe huge, one tiny, tilted,
    with a kinked tail that bends sideways. Drawn in local coords then
    squashed vertically (latte-art perspective) and tilted."""
    # local heart pieces (before squash/tilt)
    pieces = []
    pieces.append(("c", -34, -8, 32))    # big left lobe
    pieces.append(("c", 24, -4, 18))     # tiny right lobe
    pieces.append(("p", [(-64, -2), (44, 0), (-14, 52)]))  # body -> tip
    pieces.append(("c", -14, 50, 9))     # wobbly drip at the tip
    pieces.append(("c", -52, -28, 6))    # stray foam dot
    a = math.radians(tilt_deg)
    ca, sa = math.cos(a), math.sin(a)
    for kind, *rest in pieces:
        if kind == "c":
            lx, ly, r = rest
            lx, ly, r = lx * s, ly * s, r * s
            x = cx + (lx * ca - ly * sa)
            y = cy + (lx * sa + ly * ca) * squash
            c.ellipse(x, y, r, r * squash, rgb)
        else:
            pts = []
            for (lx, ly) in rest[0]:
                lx, ly = lx * s, ly * s
                x = cx + (lx * ca - ly * sa)
                y = cy + (lx * sa + ly * ca) * squash
                pts.append((x, y))
            c.poly(pts, rgb)


def draw_scene():
    c = Canvas(W, H)

    # ---- warm cafe wall ------------------------------------------------
    c.vgrad(WALL_TOP, WALL_BOT)
    c.glow(880, 140, 300, 220, (255, 233, 168), alpha=0.55, steps=12)

    # ---- shelf with jars (top-left) ------------------------------------
    c.rect(70, 118, 330, 142, WOOD_DK)
    c.rect(70, 112, 330, 136, WOOD)
    # jar 1: coffee beans
    c.rrect(92, 62, 140, 116, 8, (122, 74, 40))
    c.rect(100, 52, 132, 64, (90, 58, 32))
    c.rect(100, 88, 132, 104, (245, 230, 200))
    # jar 2: sugar
    c.rrect(158, 68, 206, 116, 8, (250, 246, 236))
    c.rect(166, 58, 198, 70, (150, 140, 150))
    c.rect(166, 88, 198, 104, (245, 230, 200))
    # jar 3: cookies
    c.rrect(226, 58, 288, 116, 8, (214, 164, 102))
    c.rect(234, 48, 280, 60, (120, 90, 60))
    c.circle(246, 88, 7, (150, 100, 50))
    c.circle(268, 98, 7, (150, 100, 50))
    c.circle(258, 76, 6, (150, 100, 50))

    # ---- chalkboard: "FIRST LATTE ART!" (top-right) --------------------
    c.rrect(694, 124, 976, 256, 10, WOOD_DK)
    c.rrect(704, 134, 966, 246, 6, BOARD)
    t1 = "FIRST"
    t2 = "LATTE ART!"
    sc = 4
    w1 = c.text_w(t1, sc)
    w2 = c.text_w(t2, sc)
    c.text(835 - w1 // 2, 152, t1, sc, CHALK)
    c.text(835 - w2 // 2, 196, t2, sc, CHALK)

    # ---- wooden counter -------------------------------------------------
    c.rect(0, 760, W, H, WOOD)
    c.rect(0, 760, W, 774, WOOD_LT)
    for y in (838, 912, 984):
        c.rect(0, y, W, y + 3, WOOD_DK)
    # wood grain
    c.bezier([(80, 800), (300, 790), (520, 806), (760, 794)], 3, WOOD_DK, 0.5)
    c.bezier([(120, 880), (360, 872), (600, 886), (900, 874)], 3, WOOD_DK, 0.5)
    c.bezier([(60, 950), (320, 942), (620, 956), (940, 946)], 3, WOOD_DK, 0.5)

    # ---- soft shadows on the counter ------------------------------------
    c.ellipse(470, 812, 200, 24, (60, 35, 15), alpha=0.20)
    c.ellipse(760, 840, 140, 18, (60, 35, 15), alpha=0.20)

    # ---- the owl ---------------------------------------------------------
    # ear tufts
    c.poly([(398, 380), (424, 322), (442, 382)], OWL_DK)
    c.poly([(500, 382), (522, 322), (546, 380)], OWL_DK)
    # head ruffle tufts
    c.poly([(440, 348), (452, 322), (464, 348)], OWL)
    c.poly([(478, 344), (490, 320), (502, 344)], OWL)
    # body
    c.ellipse(470, 560, 168, 215, OWL)
    # ruffled feather strokes on the body sides
    for (x0, y0, x1, y1, x2, y2) in [
            (318, 520, 348, 540, 320, 560),
            (622, 520, 592, 540, 620, 560),
            (322, 640, 352, 660, 324, 680),
            (618, 640, 588, 660, 616, 680)]:
        c.bezier([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 - 8),
                  ((x1 + x2) / 2, (y1 + y2) / 2 + 8), (x2, y2)],
                 5, OWL_DK, 0.7)
    # belly
    c.ellipse(470, 640, 112, 148, BELLY)
    # chest ruffle zigzag
    c.poly([(400, 560), (420, 538), (440, 560), (460, 538), (480, 560),
            (500, 538), (520, 560), (540, 538), (545, 566), (395, 566)],
           (235, 216, 178))
    # feet
    c.ellipse(428, 800, 28, 15, ORANGE)
    c.ellipse(512, 800, 28, 15, ORANGE)
    c.capsule(414, 800, 442, 800, 4, (200, 110, 30))
    c.capsule(498, 800, 526, 800, 4, (200, 110, 30))

    # ---- apron (starts below the beak, so the face stays on fur) --------
    c.poly([(404, 560), (536, 560), (550, 640), (552, 772), (388, 772),
            (390, 640)], SAGE)
    # apron straps over the shoulders (short tabs, not antennae)
    c.capsule(416, 564, 402, 530, 15, SAGE_DK)
    c.capsule(524, 564, 538, 530, 15, SAGE_DK)
    # stitching
    c.capsule(404, 580, 404, 760, 3, (235, 240, 220), 0.8)
    c.capsule(536, 580, 536, 760, 3, (235, 240, 220), 0.8)
    # pocket with a tiny embroidered heart
    c.rrect(438, 648, 502, 716, 8, SAGE_DK)
    draw_heart(c, 470, 684, 0.55, (242, 160, 160), squash=0.9, tilt_deg=0)

    # ---- wings -------------------------------------------------------------
    # left wing tucked at the side
    c.ellipse(322, 630, 52, 92, OWL_DK, rot=0.28)
    c.ellipse(322, 630, 40, 78, OWL, rot=0.28)
    # right wing reaching out to hold the pitcher
    c.ellipse(598, 548, 74, 36, OWL_DK, rot=-0.5)
    c.ellipse(598, 548, 62, 28, OWL, rot=-0.5)

    # ---- face ---------------------------------------------------------------
    # eye whites with dark rims
    c.circle(415, 470, 35, INK)
    c.circle(525, 470, 35, INK)
    c.circle(415, 470, 32, (255, 255, 255))
    c.circle(525, 470, 32, (255, 255, 255))
    # pupils, looking down at the mug
    c.circle(415, 482, 12, INK)
    c.circle(525, 482, 12, INK)
    c.circle(411, 477, 4, (255, 255, 255))
    c.circle(521, 477, 4, (255, 255, 255))
    # sleepy lids: left eye half-shut, right eye drooping
    c.ellipse(415, 448, 37, 24, OWL)
    c.ellipse(525, 446, 37, 15, OWL)
    # lash lines
    c.bezier([(386, 462), (405, 455), (425, 455), (444, 462)], 5, INK)
    c.bezier([(496, 458), (515, 452), (535, 452), (554, 458)], 5, INK)
    # brows: one raised, one drooping
    c.bezier([(388, 424), (406, 414), (424, 412), (442, 418)], 7, OWL_DK)
    c.bezier([(498, 416), (516, 414), (534, 418), (552, 426)], 7, OWL_DK)
    # beak
    c.poly([(458, 512), (482, 512), (470, 534)], ORANGE)
    # blush
    c.ellipse(386, 542, 22, 12, PINK, alpha=0.55)
    c.ellipse(554, 542, 22, 12, PINK, alpha=0.55)

    # ---- milk pitcher (tilted, held by the right wing) ---------------------
    # pitcher body in local coords, rotated +30 deg about (652, 516) so the
    # spout tips down toward the mug
    pcx, pcy = 652, 516
    body = rot_pts([(-30, -36), (30, -36), (24, 36), (-24, 36)], pcx, pcy, 30)
    c.poly(body, STEEL)
    c.poly(rot_pts([(-30, -36), (30, -36), (26, -18), (-26, -18)], pcx, pcy, 30),
           STEEL_DK)
    # spout (bottom-right, pointing down at the mug)
    spout = rot_pts([(22, 8), (52, 22), (26, 30)], pcx, pcy, 30)
    c.poly(spout, STEEL)
    spout_tip = rot_pts([(52, 22)], pcx, pcy, 30)[0]
    # handle
    c.arc_capsule(pcx - 6, pcy + 2, 34, 26, math.radians(150),
                  math.radians(320), 10, STEEL_DK)
    # milk inside the pitcher rim
    c.poly(rot_pts([(-26, -36), (26, -36), (22, -26), (-22, -26)], pcx, pcy, 30),
           FOAM)

    # ---- ceramic mug --------------------------------------------------------
    # saucer
    c.ellipse(760, 836, 150, 26, (232, 214, 190))
    c.ellipse(760, 832, 150, 24, (245, 232, 212))
    # body
    c.poly([(648, 668), (872, 668), (862, 828), (658, 828)], MUG)
    c.ellipse(760, 668, 112, 26, MUG)
    # terracotta band
    c.poly([(652, 730), (868, 730), (864, 772), (656, 772)], TERRA)
    # handle (right side)
    c.arc_capsule(872, 748, 42, 46, math.radians(-70), math.radians(70),
                  16, MUG)
    c.arc_capsule(872, 748, 42, 46, math.radians(-70), math.radians(70),
                  8, (232, 214, 190))
    # coffee surface
    c.ellipse(760, 664, 106, 24, COFFEE)
    c.ellipse(760, 664, 100, 21, COFFEE_LT)

    # ---- pouring milk stream (lands at the right edge of the coffee,
    #      curving clear of the heart) --------------------------------------
    sx, sy = spout_tip
    c.bezier([(sx, sy), (sx + 14, sy + 30), (770, 600), (812, 646)],
             7, FOAM, 0.95)
    c.bezier([(sx, sy), (sx + 14, sy + 30), (770, 600), (812, 646)],
             3, (255, 255, 255), 0.9)
    # small splash where the milk lands
    c.ellipse(816, 648, 10, 5, FOAM)

    # ---- THE CROOKED HEART on the coffee --------------------------------------
    # a faint darker edge first so the foam heart reads against the coffee
    draw_heart(c, 754, 662, 1.1, (232, 213, 176), squash=0.5, tilt_deg=12)
    draw_heart(c, 752, 659, 1.1, FOAM, squash=0.5, tilt_deg=12)

    # ---- steam curls ------------------------------------------------------------
    c.bezier([(716, 636), (700, 600), (736, 570), (714, 536)], 10,
             (255, 255, 255), 0.35)
    c.bezier([(792, 636), (810, 600), (778, 568), (800, 532)], 10,
             (255, 255, 255), 0.35)

    # ---- sleepy "Zzz" -------------------------------------------------------------
    for (zx, zy, s) in [(596, 330, 34), (626, 292, 27), (652, 258, 21)]:
        c.capsule(zx, zy, zx + s, zy, 6, (138, 123, 104), 0.85)
        c.capsule(zx + s, zy, zx, zy + s, 6, (138, 123, 104), 0.85)
        c.capsule(zx, zy + s, zx + s, zy + s, 6, (138, 123, 104), 0.85)

    # ---- coffee beans scattered on the counter ---------------------------------------
    for (bx, by, ang) in [(906, 902, 20), (940, 930, -30), (884, 946, 60)]:
        c.ellipse(bx, by, 14, 10, (90, 52, 24), rot=math.radians(ang))
        c.capsule(bx - 8, by, bx + 8, by, 3, (60, 35, 15))

    return c


def main():
    c = draw_scene()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    data = c.png_bytes()
    with open(OUT, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (OUT, len(data), W, H))


if __name__ == "__main__":
    main()

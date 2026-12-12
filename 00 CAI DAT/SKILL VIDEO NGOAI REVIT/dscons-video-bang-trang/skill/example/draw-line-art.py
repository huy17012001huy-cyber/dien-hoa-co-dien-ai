"""Line art for D3 drawn by code (no image model): video/scenes/scene-01.png and scene-02.png, 1920x1080.

Follows prompts/line-art.txt: paper #F5EBD7, dark grey even sketch lines with a slight hand jitter, only small
red/orange/blue accents, no text, wide gaps between subjects (each subject sits in its own box; the boxes are the
regions of the annotation files). Usage: reelcrew python tools/draw-line-art.py <project-dir>
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

S = 2                     # supersampling: drawn at 3840x2160, saved at 1920x1080
W, H = 1920, 1080
PAPER = (0xF5, 0xEB, 0xD7)
INK = (0x3A, 0x3A, 0x3A)
LW = 5                    # line width at 1x
BLUE = (0x2E, 0x86, 0xC1)       # accent lines
WATER = (0x9F, 0xD3, 0xEA)      # water fill (light blue)
ICE = (0xC4, 0xE6, 0xF2)
RED = (0xC8, 0x45, 0x3A)
ORANGE = (0xE8, 0x8A, 0x3A)
SAND = (0xF0, 0xB2, 0x6A)


class Pen:
    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.img = Image.new("RGB", (W * S, H * S), PAPER)
        self.d = ImageDraw.Draw(self.img)

    # --- jitter -----------------------------------------------------------------------------------------------
    def wobble(self, pts, amp=1.4, step=10, closed=False):
        """Densify a polyline and push each point sideways by a smooth random offset (hand-drawn feel)."""
        if closed:
            pts = list(pts) + [pts[0]]
        out = []
        ph1, ph2 = self.rnd.uniform(0, 6.28), self.rnd.uniform(0, 6.28)
        f1, f2 = self.rnd.uniform(0.010, 0.02), self.rnd.uniform(0.03, 0.05)
        dist = 0.0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            seg = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(seg / step))
            nx, ny = ((y0 - y1) / seg, (x1 - x0) / seg) if seg else (0, 0)
            for i in range(n):
                t = i / n
                dd = dist + seg * t
                o = amp * (0.7 * math.sin(dd * f1 + ph1) + 0.3 * math.sin(dd * f2 + ph2))
                out.append((x0 + (x1 - x0) * t + nx * o, y0 + (y1 - y0) * t + ny * o))
            dist += seg
        out.append(pts[-1] if not closed else out[0])
        return out

    # --- primitives (coordinates at 1x) -------------------------------------------------------------------------
    def line(self, pts, color=INK, w=LW, amp=1.4, closed=False):
        p = self.wobble(pts, amp=amp, closed=closed)
        q = [(x * S, y * S) for x, y in p]
        self.d.line(q, fill=color, width=int(w * S), joint="curve")
        r = w * S / 2
        for x, y in (q[0], q[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def fill(self, pts, color):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=color)

    def poly(self, pts, color=INK, w=LW, fill=None, amp=1.4):
        if fill:
            self.fill(pts, fill)
        self.line(pts, color, w, amp, closed=True)

    def rect(self, x0, y0, x1, y1, **kw):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], **kw)

    def ellipse_pts(self, cx, cy, rx, ry, a0=0, a1=360, n=None):
        n = n or max(16, int((rx + ry) * abs(a1 - a0) / 360 * 0.5))
        return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                 cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    def circle(self, cx, cy, r, color=INK, w=LW, fill=None, amp=1.2):
        pts = self.ellipse_pts(cx, cy, r, r)[:-1]
        self.poly(pts, color, w, fill, amp)

    def ellipse(self, cx, cy, rx, ry, color=INK, w=LW, fill=None, amp=1.0):
        self.poly(self.ellipse_pts(cx, cy, rx, ry)[:-1], color, w, fill, amp)

    def arc(self, cx, cy, r, a0, a1, color=INK, w=LW):
        self.line(self.ellipse_pts(cx, cy, r, r, a0, a1), color, w, amp=1.0)

    def dashed(self, x0, y0, x1, y1, dash=22, gap=16, color=INK, w=LW - 1):
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        t = 0
        while t < L:
            e = min(L, t + dash)
            self.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)], color, w, amp=0.6)
            t = e + gap

    def arrow(self, x0, y0, x1, y1, color=INK, w=LW, head=18):
        self.line([(x0, y0), (x1, y1)], color, w)
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (-0.5, 0.5):
            self.line([(x1, y1), (x1 - head * math.cos(a + s), y1 - head * math.sin(a + s))], color, w, amp=0.5)

    def drop(self, cx, cy, r, fill=WATER, color=BLUE, w=LW - 1):
        pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(-30, 211, 12)]
        pts.append((cx, cy - 2.2 * r))
        self.poly(pts, color, w, fill, amp=0.6)

    def snowflake(self, cx, cy, r, color=BLUE, w=LW):
        for k in range(6):
            a = math.radians(90 + 60 * k)
            ex, ey = cx + r * math.cos(a), cy - r * math.sin(a)
            self.line([(cx, cy), (ex, ey)], color, w, amp=0.8)
            for f in (0.55, 0.8):
                bx, by = cx + r * f * math.cos(a), cy - r * f * math.sin(a)
                L = r * 0.22
                for s in (-0.7, 0.7):
                    self.line([(bx, by), (bx + L * math.cos(a + s), by - L * math.sin(a + s))], color, w - 1, amp=0.4)

    def flame(self, cx, by, h):
        """A small flame standing on (cx, by), height h: orange outer, red inner."""
        def shape(cx, by, h, wd):
            top = [(-1, 0.3), (-0.95, 0.55), (-0.55, 0.8), (-0.35, 0.62), (0.05, 1.0), (0.6, 0.68), (0.95, 0.45), (1, 0.3)]
            pts = [(cx + u * wd, by - v * h) for u, v in top]
            for i in range(10, 171, 10):
                a = math.radians(i)
                pts.append((cx + wd * math.cos(a), by - 0.3 * h + 0.3 * h * math.sin(a)))
            return pts
        outer = shape(cx, by, h, h * 0.38)
        self.poly(outer, INK, LW, ORANGE, amp=0.8)
        inner = shape(cx + 2, by - 4, h * 0.5, h * 0.18)
        self.poly(inner, RED, LW - 2, RED, amp=0.5)

    def head(self, x, top, closed=True):
        """A pendent sprinkler head hanging from a pipe bottom at `top`."""
        self.rect(x - 9, top, x + 9, top + 20)
        self.line([(x - 12, top + 20), (x - 5, top + 58)])
        self.line([(x + 12, top + 20), (x + 5, top + 58)])
        self.line([(x - 26, top + 62), (x + 26, top + 62)])
        if closed:
            self.ellipse(x, top + 40, 5, 13, INK, 3, RED, amp=0.3)

    def pipe_h(self, x0, x1, y, r=20, water=False, ice=False, air=False):
        """A horizontal pipe from x0 to x1 centred on y (outline: two lines); filled with water/ice, or air dashes."""
        if water:
            self.fill([(x0, y - r), (x1, y - r), (x1, y + r), (x0, y + r)], WATER)
        if ice:
            self.fill([(x0, y - r), (x1, y - r), (x1, y + r), (x0, y + r)], ICE)
        self.line([(x0, y - r), (x1, y - r)])
        self.line([(x0, y + r), (x1, y + r)])
        if air:
            self.dashed(x0 + 10, y, x1 - 10, y, dash=18, gap=22, color=(0x8A, 0x8A, 0x8A), w=3)

    def save(self, path):
        self.img.resize((W, H), Image.LANCZOS).save(path)


def bubbles(p, x0, x1, y, r, every=70, seed_off=0):
    x = x0 + 25
    k = seed_off
    while x < x1 - 20:
        p.circle(x, y + (-8 if k % 2 else 7), 5 + (k % 3), (0x7A, 0x7A, 0x7A), 3, amp=0.3)
        x += every
        k += 1


# ===================================================================================================================
def scene1(out):
    p = Pen(31)
    # 1 tank + pump (box 60..345 x 110..600)
    p.fill([(100, 330), (250, 330), (250, 520), (100, 520)], WATER)
    p.rect(100, 160, 250, 520)
    p.line(p.ellipse_pts(175, 330, 75, 10, 180, 360), BLUE, 4)      # water surface
    p.line([(115, 520), (115, 560)]); p.line([(235, 520), (235, 560)]); p.line([(95, 560), (255, 560)])
    p.line([(250, 470), (275, 470)]); p.line([(250, 500), (275, 500)])
    p.circle(305, 485, 32, fill=None)                              # pump
    p.arc(305, 485, 16, 200, 520, INK, 4)
    p.fill([(290, 235), (320, 235), (320, 453), (290, 453)], WATER)   # riser to the main pipe
    p.line([(290, 453), (290, 235)]); p.line([(320, 453), (320, 275)])
    p.line([(290, 235), (345, 235)]); p.line([(320, 275), (345, 275)])
    p.fill([(320, 235), (345, 235), (345, 275), (320, 275)], WATER)
    # 2 pipe full of water + the head above the fire (box 350..1045 x 180..345)
    p.pipe_h(345, 1045, 255, water=True)
    p.head(900, 275, closed=False)
    for x in (480, 700):  # small water ripples inside the pipe
        p.line([(x, 255), (x + 14, 249), (x + 28, 255), (x + 42, 249)], BLUE, 3, amp=0.3)
    # 3 flame + heat (box 770..1030 x 470..610)
    p.flame(900, 600, 120)
    for dx in (-80, 80):
        p.line([(900 + dx, 590), (905 + dx, 570), (895 + dx, 550), (900 + dx, 530)], ORANGE, 4, amp=0.4)
    # 4 spray (box 790..1010 x 350..462)
    for (dx, dy) in ((-60, 380), (-20, 400), (20, 395), (60, 378), (-40, 440), (0, 445), (40, 438)):
        p.drop(900 + dx, dy, 8)
    # 5 far heads, closed (box 1050..1440 x 180..345)
    p.pipe_h(1045, 1420, 255, water=True)
    p.line([(1420, 235), (1420, 275)])
    p.head(1170, 275, closed=True)
    p.head(1330, 275, closed=True)
    # 6 buildings: many works use it (box 1520..1880 x 120..600)
    p.rect(1560, 260, 1700, 590)
    for y in (330, 400, 470, 540):
        p.line([(1560, y), (1700, y)], INK, 3, amp=0.5)
        for x in (1585, 1645):
            p.rect(x, y - 52, x + 28, y - 22, w=3, amp=0.4)
    p.rect(1720, 180, 1840, 590)
    for y in (250, 320, 390, 460, 530):
        p.line([(1720, y), (1840, y)], INK, 3, amp=0.5)
        for x in (1742, 1792):
            p.rect(x, y - 50, x + 26, y - 22, w=3, amp=0.4)
    p.drop(1780, 160, 14)
    p.drop(1630, 225, 12)
    # 7 cold room: snowflake + thermometer (box 70..640 x 650..1030)
    p.rect(110, 690, 600, 1000)
    p.line([(110, 690), (150, 660), (560, 660), (600, 690)])
    p.snowflake(320, 845, 105)
    p.rect(495, 745, 525, 920, w=4)
    p.circle(510, 945, 26, fill=WATER, color=BLUE)
    p.fill([(503, 880), (517, 880), (517, 925), (503, 925)], WATER)
    p.line([(510, 880), (510, 925)], BLUE, 5, amp=0.2)
    # 8 frozen pipe, cracked, broken head (box 720..1270 x 700..1030)
    p.pipe_h(750, 1240, 790, r=26, ice=True)
    p.line([(750, 764), (750, 816)]); p.line([(1240, 764), (1240, 816)])
    for x in (800, 880, 1100, 1180):
        p.poly([(x, 772), (x + 22, 768), (x + 30, 790), (x + 10, 806), (x - 6, 795)], BLUE, 3, None, amp=0.3)
    p.line([(990, 764), (1002, 778), (984, 790), (1006, 802), (992, 816)], RED, 5, amp=0.3)   # crack
    p.line([(1018, 760), (1030, 744)], RED, 4); p.line([(970, 760), (958, 744)], RED, 4)
    p.rect(1091, 816, 1109, 836)
    p.line([(1088, 836), (1080, 870)]); p.line([(1112, 836), (1124, 862)]); p.line([(1124, 862), (1140, 872)])
    p.drop(1060, 940, 9, fill=ICE)
    p.drop(1150, 960, 9, fill=ICE)
    # 9 the answer: a pipe holding compressed air (box 1340..1880 x 700..1030)
    p.arrow(1370, 860, 1460, 860, ORANGE, 5)
    p.pipe_h(1500, 1850, 860, r=26, air=True)
    p.line([(1500, 834), (1500, 886)]); p.line([(1850, 834), (1850, 886)])
    bubbles(p, 1500, 1850, 860, 26, every=60)
    p.save(out)


def scene2(out):
    p = Pen(52)
    # 1 warm valve room, valve holds water back (box 60..525 x 100..610)
    p.line([(90, 230), (290, 115), (490, 230)])
    p.line([(110, 220), (110, 590)]); p.line([(470, 220), (470, 238)]); p.line([(470, 312), (470, 590)])
    p.line([(80, 590), (500, 590)])
    p.rect(140, 470, 230, 575, w=4)                               # radiator
    for x in (160, 185, 210):
        p.line([(x, 480), (x, 565)], INK, 3, amp=0.3)
    for x in (160, 190, 220):
        p.line([(x, 455), (x + 8, 438), (x - 4, 420), (x + 4, 402)], ORANGE, 4, amp=0.3)
    p.fill([(285, 480), (315, 480), (315, 600), (285, 600)], WATER)  # supply riser (water)
    p.line([(285, 480), (285, 600)]); p.line([(315, 480), (315, 600)])
    p.circle(300, 430, 52, fill=None)                              # valve body
    p.fill(p.ellipse_pts(300, 430, 44, 44, 20, 160), WATER)        # water below the closed clapper
    p.line([(262, 446), (338, 446)], BLUE, 5, amp=0.3)
    p.line([(258, 422), (342, 422)], INK, 6, amp=0.3)             # clapper (closed)
    p.line([(272, 373), (272, 342)]); p.line([(328, 373), (328, 342)])
    p.line([(258, 342), (342, 342)])                                # flange
    p.line([(285, 342), (285, 255)]); p.line([(315, 342), (315, 295)])
    p.line([(285, 255), (525, 255)]); p.line([(315, 295), (525, 295)])
    bubbles(p, 300, 525, 275, 20, every=80)
    # 2 the pipe full of compressed air (box 530..1275 x 200..340)
    p.pipe_h(525, 1275, 275, air=True)
    bubbles(p, 525, 1275, 275, 20, every=75, seed_off=1)
    # 3 end head opens, air escapes, pressure drops (box 1285..1640 x 110..430)
    p.pipe_h(1275, 1460, 275)
    p.line([(1460, 255), (1460, 295)])
    p.line([(1340, 255), (1340, 215)]); p.circle(1340, 182, 34)    # gauge
    p.line([(1340, 182), (1316, 200)], RED, 4, amp=0.2)
    p.arrow(1400, 150, 1400, 205, ORANGE, 4, head=12)
    p.head(1420, 295, closed=False)
    for (cx, cy) in ((1350, 390), (1495, 385), (1420, 405)):       # air puffs
        p.arc(cx - 14, cy, 14, 120, 330, (0x6E, 0x6E, 0x6E), 4)
        p.arc(cx + 10, cy - 6, 16, 200, 400, (0x6E, 0x6E, 0x6E), 4)
    # 4 water flows in under the pipe (box 530..1275 x 350..480)
    for x in (570, 820, 1070):
        p.arrow(x, 410, x + 150, 410, BLUE, 6, head=20)
        p.line([(x + 10, 445), (x + 45, 435), (x + 80, 445), (x + 115, 435), (x + 150, 445)], BLUE, 3, amp=0.3)
    # 5 water now sprays from the head (box 1285..1640 x 440..640)
    for (dx, dy) in ((-70, 480), (-25, 500), (25, 495), (75, 478), (-50, 560), (0, 575), (50, 560), (-20, 625), (30, 625)):
        p.drop(1420 + dx, dy, 9)
    # 6 slower: hourglass (box 1690..1880 x 130..470)
    p.line([(1710, 160), (1860, 160)]); p.line([(1710, 440), (1860, 440)])
    p.line([(1725, 160), (1725, 175), (1785, 300), (1725, 425), (1725, 440)])
    p.line([(1845, 160), (1845, 175), (1785, 300), (1845, 425), (1845, 440)])
    p.fill([(1752, 230), (1818, 230), (1785, 290)], SAND)
    p.fill([(1742, 425), (1828, 425), (1785, 372)], SAND)
    p.line([(1785, 300), (1785, 380)], ORANGE, 3, amp=0.2)
    # 7 compressor + wrench (box 60..700 x 660..1040)
    p.rect(110, 840, 430, 960)                                     # tank
    p.arc(110, 900, 60, 90, 270); p.arc(430, 900, 60, -90, 90)
    p.line([(150, 960), (130, 1000)]); p.line([(390, 960), (410, 1000)])
    p.line([(110, 1000), (160, 1000)]); p.line([(380, 1000), (430, 1000)])
    p.rect(170, 760, 310, 840)                                     # motor
    p.circle(240, 800, 26); p.line([(240, 800), (256, 786)], INK, 3)
    p.circle(380, 800, 24)                                         # gauge
    p.line([(380, 800), (396, 790)], RED, 3, amp=0.2)
    p.line([(380, 824), (380, 840)])
    p.dashed(380, 776, 380, 700, dash=14, gap=12, color=(0x8A, 0x8A, 0x8A), w=3)
    p.arrow(380, 712, 380, 690, (0x8A, 0x8A, 0x8A), 3, head=10)
    ang = math.radians(-35)                                         # wrench
    cx, cy = 610, 905

    def rot(pts):
        return [(cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)) for x, y in pts]

    def on(a, r=32, ox=65):
        return (ox + r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    wr = [(-90, -10), on(200)] + [on(a) for a in range(210, 340, 10)] + [on(340), (62, -11), (62, 11), on(20)]
    wr += [on(a) for a in range(30, 160, 10)] + [on(160), (-90, 10)]
    wr += [(-90 + 10 * math.cos(math.radians(a)), 10 * math.sin(math.radians(a))) for a in range(100, 261, 20)]
    p.poly(rot(wr))
    # 8 normal place: sun -> pipe full of water (box 720..1520 x 660..845)
    p.line([(760, 845), (760, 800), (860, 745)])
    p.circle(930, 745, 30, fill=ORANGE)
    for k in range(8):
        a = math.radians(45 * k)
        p.line([(930 + 42 * math.cos(a), 745 + 42 * math.sin(a)), (930 + 58 * math.cos(a), 745 + 58 * math.sin(a))], ORANGE, 4, amp=0.2)
    p.arrow(1010, 745, 1090, 745, INK, 4, head=14)
    p.pipe_h(1120, 1480, 745, r=24, water=True)
    p.line([(1120, 721), (1120, 769)]); p.line([(1480, 721), (1480, 769)])
    # 9 freezing place: snowflake -> pipe with air (box 720..1520 x 850..1040)
    p.line([(760, 855), (760, 900), (860, 955)])
    p.snowflake(930, 955, 50)
    p.arrow(1010, 955, 1090, 955, INK, 4, head=14)
    p.pipe_h(1120, 1480, 955, r=24, air=True)
    p.line([(1120, 931), (1120, 979)]); p.line([(1480, 931), (1480, 979)])
    bubbles(p, 1120, 1480, 955, 24, every=60)
    p.circle(760, 850, 8, fill=INK)
    # 10 your turn: speech bubble with dots (box 1600..1880 x 680..1000)
    pts = p.ellipse_pts(1745, 810, 115, 80, 110, 430)
    p.line(pts + [(1700, 925), (1712, 886)])
    for x in (1705, 1745, 1785):
        p.circle(x, 810, 9, fill=INK, amp=0.2)
    p.save(out)


if __name__ == "__main__":
    proj = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    d = proj / "video/scenes"
    d.mkdir(parents=True, exist_ok=True)
    scene1(d / "scene-01.png")
    scene2(d / "scene-02.png")
    print("wrote", d / "scene-01.png", d / "scene-02.png")

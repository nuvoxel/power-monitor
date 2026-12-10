#!/usr/bin/env python3
"""Laser test coupon for the first (v1) dryer-monitor board, which is cut out and has cured
solder mask over a solid back copper pour.

Everything is in the v1 board's KiCad/Gerber frame: board outline 0,0 -> 107.2 x 79 mm, seen
from the front. Back layers are mirrored in Spinnvill about X 53.6 like the v1 job.
Free pour on the back: X 42-98, Y 23-72 (4 mm holes sit at X 35.5 and X 104.1 only).

Back (copper side, through the mask):
  coupon-B_Cu.gbr         test islands to isolate-mill into the pour (heat test)
  coupon-B_Mask-c1..c8    mask openings, one file per column = one laser setting each
  coupon-B_Silk-s1..s6    marks in the mask, one file per column = one setting each
Front (bare FR4, after flipping the board):
  coupon-F_Silk-f1..f6    char marks on bare FR4, one file per column
  (plus two Laser test grid operations made in Spinnvill, squares raster / shapes)
"""
from pathlib import Path

OUT = Path(__file__).parent / "gerbers"
OUT.mkdir(exist_ok=True)

def fmt(v):  # 4.6 format, mm
    return str(int(round(v * 1_000_000)))

class Gerber:
    def __init__(self, function, polarity="Positive"):
        self.function = function
        self.apertures = {}
        self.body = []
        self.polarity = polarity
    def ap(self, kind, *dims):
        key = (kind, dims)
        if key not in self.apertures:
            self.apertures[key] = 10 + len(self.apertures)
        return self.apertures[key]
    def flash_circle(self, x, y, d):
        self.body += [f"D{self.ap('C', d)}*", f"X{fmt(x)}Y{fmt(y)}D03*"]
    def flash_rect(self, x, y, w, h):
        self.body += [f"D{self.ap('R', w, h)}*", f"X{fmt(x)}Y{fmt(y)}D03*"]
    def line(self, x1, y1, x2, y2, w):
        self.body += [f"D{self.ap('C', w)}*", f"X{fmt(x1)}Y{fmt(y1)}D02*", f"X{fmt(x2)}Y{fmt(y2)}D01*"]
    def write(self, name):
        head = [
            "%TF.GenerationSoftware,Spinnvill laser coupon,make_coupon.py,1*%",
            f"%TF.FileFunction,{self.function}*%",
            f"%TF.FilePolarity,{self.polarity}*%",
            "%FSLAX46Y46*%", "%MOMM*%", "%LPD*%", "G01*",
        ]
        for (kind, dims), num in self.apertures.items():
            if kind == "C":
                head.append(f"%ADD{num}C,{dims[0]:.6f}*%")
            else:
                head.append(f"%ADD{num}R,{dims[0]:.6f}X{dims[1]:.6f}*%")
        (OUT / name).write_text("\n".join(head + self.body + ["M02*", ""]))

# --- a tiny stroke font: glyphs on a 4 x 6 grid, strokes as polylines -------------------
FONT = {
    "0": [[(0,0),(4,0),(4,6),(0,6),(0,0)],[(0,0),(4,6)]],
    "1": [[(1,5),(2,6),(2,0)],[(1,0),(3,0)]],
    "2": [[(0,5),(1,6),(3,6),(4,5),(4,4),(0,0),(4,0)]],
    "3": [[(0,6),(4,6),(2,3.5),(4,2),(4,1),(3,0),(1,0),(0,1)]],
    "4": [[(3,0),(3,6),(0,2),(4,2)]],
    "5": [[(4,6),(0,6),(0,3.5),(3,3.5),(4,2.5),(4,1),(3,0),(0,0)]],
    "6": [[(4,6),(1,6),(0,5),(0,1),(1,0),(3,0),(4,1),(4,2.5),(3,3.5),(0,3.5)]],
    "7": [[(0,6),(4,6),(1,0)]],
    "8": [[(1,3),(0,4),(0,5),(1,6),(3,6),(4,5),(4,4),(3,3),(1,3),(0,2),(0,1),(1,0),(3,0),(4,1),(4,2),(3,3)]],
    "9": [[(4,2.5),(1,2.5),(0,3.5),(0,5),(1,6),(3,6),(4,5),(4,1),(3,0),(0,0)]],
    "G": [[(4,5),(3,6),(1,6),(0,5),(0,1),(1,0),(3,0),(4,1),(4,3),(2,3)]],
    "N": [[(0,0),(0,6),(4,0),(4,6)]],
    "D": [[(0,0),(0,6),(3,6),(4,5),(4,1),(3,0),(0,0)]],
    "V": [[(0,6),(2,0),(4,6)]],
    "+": [[(0,3),(4,3)],[(2,1),(2,5)]],
}

def text(g, s, x, y, height, stroke, mirror=False):
    """Writes `s` with its bottom-left at x, y (bottom-right if mirrored, reading from the back)."""
    k = height / 6.0
    advance = 5.5 * k
    for i, ch in enumerate(s):
        for poly in FONT[ch]:
            pts = [(x + (i * advance + px * k), y + py * k) for px, py in poly]
            if mirror:  # mirror about the string's own start so it reads right from the back
                pts = [(2 * x - px, py) for px, py in pts]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                g.line(x1, y1, x2, y2, stroke)

# --- layout --------------------------------------------------------------------------------
COL_W = 7.0
X0 = 42.0
MASK_COLS = 8
PAD = 1.8
SMD = (1.2, 1.6)
ROWS = {  # row name: y centre
    "pad": 25.5, "smd": 29.0, "pad_trace_03": 32.5, "pad_trace_05": 36.0,
    "pad_on_pour": 39.5, "trace_03": 43.0, "trace_05": 46.5,
}

cu = Gerber("Copper,L2,Bot")
masks = [Gerber("Soldermask,Bot", "Negative") for _ in range(MASK_COLS)]
for c in range(MASK_COLS):
    x0 = X0 + c * COL_W
    cx = x0 + COL_W / 2
    m = masks[c]
    # isolated round pad and SMD pad: islands milled out of the pour, mask opened over them
    y = ROWS["pad"]; cu.flash_circle(cx, y, PAD); m.flash_circle(cx, y, PAD)
    y = ROWS["smd"]; cu.flash_rect(cx, y, *SMD); m.flash_rect(cx, y, *SMD)
    # a pad on a narrow trace stub (the heat can only leave through the trace)
    for key, w in (("pad_trace_03", 0.3), ("pad_trace_05", 0.5)):
        y = ROWS[key]; px = x0 + 1.6
        cu.flash_circle(px, y, PAD); cu.line(px, y, x0 + COL_W - 0.9, y, w)
        m.flash_circle(px, y, PAD)
    # control: the same pad left joined to the pour (no island), only the mask opened
    m.flash_circle(cx, ROWS["pad_on_pour"], PAD)
    # exposed narrow traces: islands 5 mm long, mask opened over their middle 3 mm
    for key, w in (("trace_03", 0.3), ("trace_05", 0.5)):
        y = ROWS[key]
        cu.line(x0 + 1.0, y, x0 + COL_W - 1.0, y, w)
        m.line(cx - 1.5, y, cx + 1.5, y, w + 0.2)
    m.write(f"coupon-B_Mask-c{c + 1}.gbr")
cu.write("coupon-B_Cu.gbr")

SILK_COLS = 6
SCOL_W = 9.0

def silk_column(g, c, mirror):
    x0 = X0 + c * SCOL_W
    left = x0 + 1.0
    right = x0 + SCOL_W - 1.0
    # a filled 3 x 3 mm square to judge darkness / clearing
    for i in range(16):
        yy = 53.0 + i * 0.2
        g.line(left, yy, left + 3.0, yy, 0.2)
    # lines 0.15 / 0.25 / 0.4 mm wide
    for i, w in enumerate((0.15, 0.25, 0.4)):
        yy = 57.0 + i * 1.2
        g.line(left, yy, right, yy, w)
    # text at three heights; on the back it reads right once mirrored, so start at the right
    start = right if mirror else left
    text(g, "88", start, 60.6, 1.0, 0.15, mirror)
    text(g, "3V3", start, 62.6, 1.5, 0.18, mirror)
    text(g, "GND", start, 65.4, 2.0, 0.22, mirror)

for c in range(SILK_COLS):
    g = Gerber("Legend,Bot"); silk_column(g, c, mirror=True); g.write(f"coupon-B_Silk-s{c + 1}.gbr")
    g = Gerber("Legend,Top"); silk_column(g, c, mirror=False); g.write(f"coupon-F_Silk-f{c + 1}.gbr")

# an outline of the v1 board, for preview and placement only (not to be cut)
edge = Gerber("Profile,NP")
for (a, b) in [((0, 0), (107.2, 0)), ((107.2, 0), (107.2, 79)), ((107.2, 79), (0, 79)), ((0, 79), (0, 0))]:
    edge.line(*a, *b, 0.1)
edge.write("v1-board-Edge_Cuts.gbr")
print("written to", OUT)

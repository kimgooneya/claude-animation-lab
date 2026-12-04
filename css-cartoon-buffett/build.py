#!/usr/bin/env python3
"""Warren Buffett, American-cartoon style, drawn with nothing but HTML + CSS.

Python is only the "pencil": this script computes geometry and writes a single
static file (index.html). The result contains no JavaScript, no SVG, no canvas
and no images -- every shape is a <div>/<i>/<b> styled with CSS.

    python3 build.py          # writes index.html next to this file

Techniques used (all plain CSS):
  * border-radius ellipses/blobs for organic shapes
  * "union silhouettes": every blob is emitted twice (ink layer + fill layer)
    so several overlapping shapes share one clean cartoon outline
  * clip-path polygons (+ stacked drop-shadows as outline) for hard-edged parts
  * one-sided borders on ellipses for tapered brush strokes (wrinkles, smiles)
  * @keyframes for idle acting, :has() + checkboxes / :hover for interaction
  * container query units (cqw) so the whole drawing scales with its box
"""
from __future__ import annotations

import math
import random
from pathlib import Path

random.seed(1930)  # deterministic output (and his birth year)

# ----------------------------------------------------------------------------
# palette
# ----------------------------------------------------------------------------
INK = "#1d1a24"
SKIN = "#f7cba8"
SKIN_SH = "#e8a987"
WRINKLE = "#a8674a"
BLUSH = "#f1907c"
HAIR = "#f8f6f0"
HAIR_SH = "#cfccc2"
FRAME = "#33241a"
SUIT = "#2f3e5c"
SUIT_LT = "#41557f"
SHIRT = "#ffffff"
TIE = "#d7263d"
TIE_DK = "#a3122a"
CAN = "#e22b2b"
GREEN = "#17a35a"
RED = "#e03131"

# ----------------------------------------------------------------------------
# tiny scene DSL -- the drawing lives on a 1000 x 1000 grid
# ----------------------------------------------------------------------------
RULES: list[str] = []


def u(v: float) -> str:
    """Design units -> container-relative length (1000 units == stage width)."""
    return f"{round(v / 10, 3):g}cqw"


def rule(selector: str, decls: str) -> None:
    RULES.append(f"{selector}{{{decls.strip().rstrip(';')}}}")


def geom(x=None, y=None, w=None, h=None) -> str:
    out = []
    if x is not None:
        out.append(f"left:{u(x)}")
    if y is not None:
        out.append(f"top:{u(y)}")
    if w is not None:
        out.append(f"width:{u(w)}")
    if h is not None:
        out.append(f"height:{u(h)}")
    return ";".join(out)


def el(cls, x=None, y=None, w=None, h=None, css="", kids="", extra="", tag="div", attrs=""):
    """One absolutely positioned element; geometry + css go to a class rule."""
    decls = ";".join(p for p in (geom(x, y, w, h), css) if p)
    if decls:
        rule(f".{cls}", decls)
    classes = f"{cls} {extra}".strip()
    return f'<{tag} class="{classes}"{attrs}>{kids}</{tag}>'


def ol(t=6, c=INK) -> str:
    """Cartoon outline that follows border-radius without changing layout."""
    return f"box-shadow:0 0 0 {u(t)} {c}"


def blob(name, parts, fill, t=6, kids=""):
    """Union of rounded shapes with ONE shared outline.

    parts: (x, y, w, h, radius[, rotate_deg]). Each part is emitted twice:
    first in an ink layer (slightly grown via box-shadow), then in a fill
    layer on top, so interior outlines disappear.
    """
    shapes = ""
    for i, p in enumerate(parts):
        x, y, w, h, r = p[:5]
        rot = p[5] if len(p) > 5 else 0
        css = f"{geom(x, y, w, h)};border-radius:{r}"
        if rot:
            css += f";transform:rotate({rot}deg)"
        rule(f".{name}-{i}", css)
        shapes += f'<i class="{name}-{i}"></i>'
    rule(f".{name}-ink>i", f"background:{INK};{ol(t)}")
    rule(f".{name}-fill>i", f"background:{fill}")
    return f'<div class="L {name}-ink">{shapes}</div><div class="L {name}-fill">{shapes}</div>{kids}'


def poly(name, pts, fill, t=5, css="", kids="", extra=""):
    """Outlined polygon: clip-path child + 4 stacked drop-shadows on the parent."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    pct = ",".join(f"{(px - x0) / w * 100:.2f}% {(py - y0) / h * 100:.2f}%" for px, py in pts)
    o = u(t)
    shadow = (
        f"filter:drop-shadow({o} 0 0 {INK}) drop-shadow(-{o} 0 0 {INK}) "
        f"drop-shadow(0 {o} 0 {INK}) drop-shadow(0 -{o} 0 {INK})"
    ) if t else ""
    rule(f".{name}", ";".join(p for p in (geom(x0, y0, w, h), shadow, css) if p))
    rule(f".{name}>b", f"inset:0;background:{fill};clip-path:polygon({pct})")
    classes = f"{name} {extra}".strip()
    return f'<div class="{classes}"><b></b>{kids}</div>'


def arc(cls, x, y, w, h, side="top", t=5, c=INK, rot=0, extra=""):
    """Tapered brush stroke: an ellipse with a border on one side only."""
    css = f"border-radius:50%;border-{side}:{u(t)} solid {c}"
    if rot:
        css += f";transform:rotate({rot}deg)"
    return el(cls, x, y, w, h, css, extra=extra)


def layer(name: str, html: str) -> str:
    """A parallax plane: shifts by --px/--py times its own depth factor."""
    return f'<div class="L par par-{name}">{html}</div>'


def sym(html: str) -> str:
    """Draw something on the left, get its mirror image for free."""
    return f'<div class="L">{html}</div><div class="L mir">{html}</div>'


# ----------------------------------------------------------------------------
# head (local grid 460 x 560, face centred on x = 230)
# ----------------------------------------------------------------------------
def build_head() -> str:
    h = ""

    # ears (behind everything)
    ear = blob("ear", [(4, 238, 86, 148, "50%", -8)], SKIN)
    ear += arc("ear-in", 22, 262, 48, 98, "left", 5, WRINKLE, -8)
    ear += arc("ear-in2", 38, 306, 32, 44, "top", 4, WRINKLE, -30)
    back = sym(ear)

    # back hair: a white dome peeking out behind the skull + fluffy sides
    back += blob("hairback", [
        (56, 14, 348, 300, "50% 50% 45% 45% / 55% 55% 45% 45%"),
        (24, 150, 72, 132, "50%", -10),
        (364, 150, 72, 132, "50%", 10),
        (26, 104, 64, 84, "50%", -30),
        (370, 104, 64, 84, "50%", 30),
    ], HAIR)
    h += layer("back", back)

    # face = skull + cheeks/jowls + chin, one outline
    h += blob("face", [
        (68, 28, 324, 348, "50%"),
        (44, 205, 372, 258, "48% 48% 50% 50% / 42% 42% 58% 58%"),
        (138, 396, 184, 122, "50%"),
    ], SKIN)
    # thin comb-over on top, parted on his left
    top = blob("hairtop", [
        (96, 16, 276, 74, "50% 50% 50% 50% / 80% 80% 20% 20%", -4),
        (58, 50, 104, 62, "60% 40% 50% 50%", -30),
        (318, 34, 84, 66, "50%", 26),
        (40, 92, 60, 56, "50%", -50),
        (360, 86, 60, 56, "50%", 50),
    ], HAIR)
    # strands, generated: a fan of tapered strokes sweeping from the parting
    strands = ""
    for i in range(8):
        w = 250 - i * 24
        x = 98 + i * 3
        y = 24 + i * 6
        rule(f".strand-{i}", f"{geom(x, y, w, 60)};transform:rotate({-5 - i * 0.6:.1f}deg)")
        strands += f'<i class="strand strand-{i}"></i>'
    rule(".strand", f"border-radius:50%;border-top:{u(4)} solid {HAIR_SH}")
    top += f'<div class="L strands">{strands}</div>'
    h += layer("top", top)
    rule(".strands", f"clip-path:ellipse({u(142)} {u(36)} at {u(232)} {u(52)})")

    # sideburn fluff over the temples
    h += sym(blob("burn", [(42, 166, 48, 104, "50% 30% 60% 40%", -4)], HAIR, t=5)
             + arc("burn-s", 52, 190, 30, 60, "left", 3, HAIR_SH, -6))

    # forehead wrinkles
    h += layer("brow", arc("wr1", 140, 106, 180, 30, "top", 4, WRINKLE)
               + arc("wr2", 160, 130, 140, 26, "top", 4, WRINKLE))

    # ---- eye area (drawn once, mirrored) ----
    side = el("blush", 74, 338, 92, 56, f"border-radius:50%;background:{BLUSH};opacity:.42;filter:blur({u(4)})")
    eye_kids = el("eyeball", 0, 0, 48, 42, f"border-radius:50%;background:#fff;{ol(4)};overflow:hidden",
                  el("pupil", 15, 11, 20, 22, f"border-radius:50%;background:{INK}",
                     el("glint", 11, 3, 7, 7, "border-radius:50%;background:#fff"))
                  + el("lid", -4, -38, 56, 46, f"background:{SKIN};border-bottom:{u(4)} solid {INK};border-radius:0 0 50% 50% / 0 0 30% 30%"))
    eye_kids += arc("eye-happy", -8, 6, 64, 52, "top", 8, INK)
    side += el("eye", 127, 254, 48, 42, "", eye_kids)
    side += arc("bag", 120, 288, 62, 24, "bottom", 3, WRINKLE)
    side += arc("crow1", 62, 262, 34, 20, "top", 3, WRINKLE, -28)
    side += arc("crow2", 62, 284, 34, 20, "bottom", 3, WRINKLE, 24)

    # glasses: temple arm + lens (the lens glare is un-mirrored in CSS)
    side += el("temple", 38, 242, 46, 11, f"background:{FRAME};border-radius:{u(6)};transform:rotate(7deg)")
    side += el("lens", 74, 212, 142, 118, f"""
        border:{u(9)} solid {FRAME};
        border-radius:34% 30% 42% 44% / 38% 34% 50% 52%;
        background:
          linear-gradient(118deg, transparent 0 24%, rgba(255,255,255,.7) 24% 33%, transparent 33% 39%,
                          rgba(255,255,255,.45) 39% 43%, transparent 43%),
          rgba(200,230,255,.1)""")

    # the famous eyebrows: a dome + generated wild tufts, one outline
    tufts = [(6, 20, 138, 34, "50% 50% 45% 45% / 85% 85% 15% 15%")]
    for i in range(7):
        t = i / 6
        tw = 27 - t * 7
        th = 52 - t * 24 + random.uniform(-3, 3)
        tx = 0 + i * 19.5
        ty = 2 + t * 16 + random.uniform(-2, 2)
        rot = -52 + t * 62 + random.uniform(-5, 5)
        tufts.append((round(tx, 1), round(ty, 1), round(tw, 1), round(th, 1), "50% 50% 40% 40% / 70% 70% 30% 30%", round(rot, 1)))
    brow = blob("brow-shape", tufts, "#efede6", t=5)
    brow += arc("brow-s1", 26, 26, 90, 24, "top", 3, HAIR_SH, -2)
    side += el("brow", 64, 150, 150, 58, "transform-origin:80% 80%", brow)

    # laugh lines from the nose wing to the corner of the mouth
    side += arc("smile-line", 116, 326, 66, 116, "left", 5, WRINKLE, -12)
    side += arc("dimple", 130, 400, 30, 44, "left", 5, INK, 14)
    f = sym(side)

    # bridge of the glasses
    f += arc("bridge", 208, 240, 44, 34, "top", 9, FRAME)

    # nose: rosy tip, U-shaped stroke, wings, highlight
    nose = el("nose-tip", 190, 314, 80, 62, f"border-radius:50%;background:radial-gradient(closest-side,{BLUSH} 0,transparent 100%);opacity:.6")
    nose += arc("nose", 189, 286, 82, 96, "bottom", 7, INK)
    nose += sym(arc("nose-wing", 176, 330, 34, 40, "left", 5, INK, -10))
    nose += el("nose-glint", 208, 318, 20, 11, "border-radius:50%;background:#fff;opacity:.7;transform:rotate(-24deg)")

    # mouth: grin with teeth, opens wide when laughing
    mouth = el("teeth", -6, -12, 180, 48, f"background:repeating-linear-gradient(90deg,#fff 0 {u(21)},#d9d6d0 {u(21)} {u(23)}) {u(1)} 0;border-bottom:{u(3)} solid {INK};border-radius:0 0 50% 50% / 0 0 100% 100%")
    mouth += el("tongue", 42, None, 84, 52, f"bottom:{u(-60)};border-radius:50%;background:#f0707f;{ol(3)}")
    f += el("mouth", 146, 408, 168, 46, f"""
        border-radius:12% 12% 50% 50% / 18% 18% 82% 82%;
        background:#5a1823;{ol(5)};overflow:hidden""", mouth)
    f += arc("chin", 192, 478, 76, 24, "bottom", 4, WRINKLE)
    h += layer("front", f + layer("nose", nose))
    return h


# ----------------------------------------------------------------------------
# body: suit, shirt, tie (stage grid, centred on x = 500)
# ----------------------------------------------------------------------------
def build_body() -> str:
    b = blob("torso", [(150, 684, 700, 400, "27% 27% 0 0 / 44% 44% 0 0")], SUIT)
    b += el("neck", 440, 590, 120, 110, f"background:{SKIN_SH};{ol(6)};border-radius:20%")
    b += poly("shirt", [(424, 656), (576, 656), (604, 704), (500, 950), (396, 704)], SHIRT)
    b += poly("tie-blade", [(486, 740), (514, 740), (540, 905), (500, 948), (460, 905)],
              f"repeating-linear-gradient(135deg,{TIE} 0 {u(16)},{TIE_DK} {u(16)} {u(24)})")
    half = poly("collar", [(428, 648), (500, 716), (466, 770), (404, 694)], SHIRT)
    half += poly("lapel", [(404, 670), (497, 960), (372, 866), (316, 794), (352, 772), (330, 716)], SUIT_LT)
    b += sym(half)
    b += poly("tie-knot", [(476, 702), (524, 702), (515, 744), (485, 744)], TIE)
    b += poly("hanky", [(636, 806), (700, 794), (704, 822), (640, 832)], SHIRT, t=4)
    return b


def build_arm_thumb() -> str:
    """His right arm (viewer's left): a big thumbs-up. Local grid 200 x 480."""
    a = el("sleeve-l", 46, 176, 112, 330, f"background:{SUIT};{ol(6)};border-radius:28% 28% 0 0 / 12% 12% 0 0")
    a += el("cuff-l", 40, 152, 124, 46, f"background:{SHIRT};{ol(5)};border-radius:{u(12)}")
    hand = blob("fist", [
        (44, 0, 42, 90, "50% 50% 35% 35% / 40% 40% 30% 30%", -6),
        (8, 58, 114, 100, "34%"),
    ], SKIN)
    hand += arc("thumbnail", 51, 6, 26, 26, "top", 3, WRINKLE, -6)
    for i in range(4):
        hand += el(f"fing-{i}", 34 - (i == 3) * 2, 62 + i * 23, 90 - i * 3, 26,
                   f"background:{SKIN};{ol(4)};border-radius:{u(13)}", extra="fing")
    a += el("hand-l", 36, 0, 130, 160, "", hand)
    return a


def build_arm_can() -> str:
    """His left arm (viewer's right) holding a generic cola. Local grid 220 x 500."""
    a = el("sleeve-r", 62, 196, 112, 330, f"background:{SUIT};{ol(6)};border-radius:28% 28% 0 0 / 12% 12% 0 0")
    a += el("cuff-r", 56, 172, 124, 46, f"background:{SHIRT};{ol(5)};border-radius:{u(12)}")
    hand = blob("palm", [(64, 60, 88, 118, "40%")], SKIN)
    can = el("can-band", -4, 128, 94, 12, "background:#fff")
    can += el("can-name", -32, 44, 110, 40, f"""
        font:italic 900 {u(31)}/{u(40)} Georgia,'Times New Roman',serif;color:#fff;text-align:center;
        transform:rotate(-90deg)""", "Cola")
    can += el("can-shine", 74, 6, 7, 144, "background:rgba(255,255,255,.4);border-radius:9cqw")
    hand += el("can", 26, 16, 86, 156, f"background:{CAN};{ol(5)};border-radius:14% / 8%;overflow:hidden", can)
    hand += el("can-lid", 30, 6, 78, 20, f"background:#d9dde2;{ol(5)};border-radius:50%")
    hand += el("can-tab", 58, 9, 22, 9, f"background:#9aa1a9;border-radius:50%")
    for i in range(4):
        hand += el(f"grip-{i}", 70 + (i == 0) * 2, 68 + i * 25, 66 - (i % 3 == 0) * 4, 27,
                   f"background:{SKIN};{ol(4)};border-radius:{u(13)}", extra="grip")
    a += el("hand-r", 30, 0, 160, 190, "", hand)
    return a


# ----------------------------------------------------------------------------
# props: chart board, starburst, dollars, ticker
# ----------------------------------------------------------------------------
def chart_polygons(up: bool, n=14, thick=5.5):
    """Random-walk line chart -> clip-path polygons for the stroke and the area."""
    ys, y = [], 78.0 if up else 20.0
    for i in range(n):
        ys.append(y)
        drift = -5.2 if up else 5.2
        y = min(92, max(8, y + drift + random.uniform(-9, 9)))
    ys[-1] = 10 if up else 90
    xs = [i / (n - 1) * 100 for i in range(n)]
    top = [f"{x:.1f}% {y - thick:.1f}%" for x, y in zip(xs, ys)]
    bot = [f"{x:.1f}% {y + thick:.1f}%" for x, y in zip(xs, ys)][::-1]
    area = [f"{x:.1f}% {y:.1f}%" for x, y in zip(xs, ys)] + ["100% 100%", "0% 100%"]
    return ",".join(top + bot), ",".join(area)


def build_board() -> str:
    kids = el("board-head", 0, 0, 230, 40, f"""
        background:{INK};color:#fff;font:900 {u(22)}/{u(40)} 'Arial Black',Impact,sans-serif;
        letter-spacing:{u(3)};text-align:center""", "MARKET")
    plot = ""
    for name, up, col in (("up", True, GREEN), ("down", False, RED)):
        line, area = chart_polygons(up)
        rule(f".line-{name}", f"inset:0;background:{col};clip-path:polygon({line})")
        rule(f".area-{name}", f"inset:0;background:{col};opacity:.2;clip-path:polygon({area})")
        plot += f'<div class="L series s-{name}"><i class="area-{name}"></i><i class="line-{name}"></i></div>'
    kids += el("plot", 14, 52, 202, 126, f"""
        background:
          repeating-linear-gradient(0deg, transparent 0 {u(24)}, rgba(29,26,36,.14) {u(24)} {u(26)}),
          repeating-linear-gradient(90deg, transparent 0 {u(24)}, rgba(29,26,36,.14) {u(24)} {u(26)})""", plot)
    return el("board", 22, 176, 230, 192, f"""
        background:#fffdf5;border-radius:{u(10)};overflow:hidden;
        box-shadow:0 0 0 {u(6)} {INK}, {u(12)} {u(12)} 0 {u(6)} rgba(29,26,36,.85);
        transform:rotate(-5deg)""", kids)


def star(n=14, r_in=74):
    pts = []
    for i in range(n * 2):
        r = 100 if i % 2 == 0 else r_in
        a = math.pi * i / n
        pts.append(f"{50 + r / 2 * math.sin(a):.1f}% {50 - r / 2 * math.cos(a):.1f}%")
    return ",".join(pts)


def build_buy() -> str:
    kids = el("buy-star", 0, 0, 214, 186, f"background:{INK};clip-path:polygon({star()})")
    kids += el("buy-star2", 9, 8, 196, 170, f"background:#ffe14d;clip-path:polygon({star()})")
    kids += el("buy-text", 0, 45, 214, 96, f"""
        font-size:{u(68)};line-height:{u(96)};text-align:center;color:{RED};
        -webkit-text-stroke:{u(9)} {INK};transform:rotate(-8deg)""", "BUY!", extra="comic")
    return el("buy", 752, 340, 214, 186, "transform:scale(0) rotate(-40deg)", kids)


def build_dollars(n=12) -> str:
    out = ""
    for i in range(n):
        x = random.choice([random.uniform(20, 300), random.uniform(680, 940)]) if i % 3 else random.uniform(260, 700)
        size = random.uniform(46, 92)
        dur = random.uniform(6, 11)
        rule(f".d{i}", f"left:{u(x)};font-size:{u(size)};animation-duration:{dur:.1f}s;"
                       f"animation-delay:-{random.uniform(0, dur):.1f}s;--sway:{random.choice([-1, 1]) * random.uniform(10, 40):.0f}deg")
        out += f'<i class="dollar comic d{i}">$</i>'
    return f'<div class="L dollars">{out}</div>'


def build_ticker() -> str:
    names = ["COLA", "CANDY", "RAILS", "INSUR", "BRICK", "FUDGE", "PAINT", "BATT", "JETS", "SODA"]

    def run(sign: str, cls: str) -> str:
        items = "".join(
            f"<span>{n} <b>{sign} {random.uniform(0.2, 9.9):.2f}%</b></span>" for n in names
        )
        return f'<div class="tape {cls}"><div class="tape-run">{items}{items}</div></div>'

    return el("ticker", 0, 936, 1000, 64, "", run("▲", "t-up") + run("▼", "t-down"))


# ----------------------------------------------------------------------------
# assemble
# ----------------------------------------------------------------------------
def build() -> str:
    head = build_head()
    scene = ""
    scene += '<div class="L bg"><i class="rays"></i><i class="dots"></i></div>'
    scene += '<div class="L bg bg-crash"><i class="rays"></i><i class="dots"></i></div>'
    scene += build_zones()
    scene += build_dollars()
    scene += el("title", 0, 22, 1000, 110, "", "The Oracle of Omaha", extra="comic", tag="h1")
    scene += build_board()
    scene += build_buy()

    haha = ""
    for i, (x, y, r, s) in enumerate([(150, 392, -14, 62), (636, 138, 10, 56), (196, 486, 8, 46), (724, 380, 16, 54)]):
        rule(f".ha{i}", f"left:{u(x)};top:{u(y)};font-size:{u(s)};--r:{r}deg;animation-delay:{i * 0.11:.2f}s")
        haha += f'<i class="ha comic ha{i}">HA!</i>'

    figure = '<div class="L body">' + build_body() + "</div>"
    figure += el("arm-l", 52, 566, 200, 480, "transform-origin:50% 100%", build_arm_thumb())
    figure += el("head", 270, 132, 460, 560, "transform-origin:50% 92%", head)
    figure += el("arm-r", 736, 552, 220, 500, "transform-origin:45% 100%", build_arm_can())
    scene += f'<div class="L buffett">{figure}</div>'
    scene += f'<div class="L hahas">{haha}</div>'
    scene += build_ticker()

    # controls: real checkboxes + labels, no script
    scene += (
        '<div class="controls">'
        '<input type="checkbox" id="laugh" class="sw-laugh"><label class="btn comic" for="laugh">Tell a joke</label>'
        '<input type="checkbox" id="crash" class="sw-crash"><label class="btn comic" for="crash">Crash market</label>'
        "</div>"
    )
    return scene


def build_zones(cols=9, rows=7) -> str:
    """Invisible hover cells. `.stage:has(.cN:hover)` turns the pointer position
    into two CSS variables (--px, --py in -1..1) -- cursor tracking, no script."""
    cells = ""
    for r in range(rows):
        for c in range(cols):
            cells += f'<i class="zone c{c} r{r}"></i>'
    rule(".zones", f"inset:0;display:grid;grid-template-columns:repeat({cols},1fr);grid-template-rows:repeat({rows},1fr)")
    for c in range(cols):
        rule(f".stage:has(.c{c}:hover)", f"--px:{c / (cols - 1) * 2 - 1:.2f}")
    for r in range(rows):
        # the face sits at ~45% of the stage height, so "level" is not the middle row
        rule(f".stage:has(.r{r}:hover)", f"--py:{max(-1, min(1, ((r + .5) / rows - .42) * 2.4)):.2f}")
    return f'<div class="zones">{cells}</div>'



LAUGH = ":is(.stage:has(.sw-laugh:checked), .stage:has(.face-fill:hover))"
CRASH = ".stage:has(.sw-crash:checked)"
POINTER = ".stage:has(.zone:hover)"

BASE_CSS = f"""
@property --px{{syntax:'<number>';inherits:true;initial-value:0}}
@property --py{{syntax:'<number>';inherits:true;initial-value:0}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{height:100%}}
body{{background:{INK};display:grid;place-items:center;overflow:hidden;
  font-family:'Arial Black',Impact,'Helvetica Neue',Arial,sans-serif}}
.stage{{position:relative;width:min(100vw,100dvh);aspect-ratio:1;container-type:size;overflow:hidden;
  background:#ffcf33;user-select:none;-webkit-user-select:none;animation:wander 12s ease-in-out infinite}}
.stage *{{position:absolute;pointer-events:none}}
.zone{{position:static!important;pointer-events:auto!important}}
.L{{inset:0}}
.mir{{transform:scaleX(-1)}}
.comic{{font-family:Impact,'Anton','Haettenschweiler','Arial Narrow Bold','Arial Black',sans-serif;
  font-weight:900;font-style:italic;paint-order:stroke fill;-webkit-text-stroke:{u(8)} {INK};
  text-transform:uppercase;white-space:nowrap}}

/* ---------- background: pop-art sunburst + halftone ---------- */
.bg{{background:#ffcf33;transition:opacity .6s}}
.rays{{left:50%;top:56%;width:240cqw;height:240cqw;margin:-120cqw 0 0 -120cqw;border-radius:50%;
  background:repeating-conic-gradient(#ffb21a 0 7.5deg, transparent 7.5deg 15deg);
  animation:spin 90s linear infinite}}
.dots{{inset:0;background:radial-gradient(circle, rgba(29,26,36,.2) 26%, transparent 29%) 0 0/2.2cqw 2.2cqw;
  -webkit-mask-image:radial-gradient(circle at 50% 55%, transparent 34%, #000 78%);
  mask-image:radial-gradient(circle at 50% 55%, transparent 34%, #000 78%)}}
.bg-crash{{background:#8fb6cf;opacity:0}}
.bg-crash .rays{{background:repeating-conic-gradient(#7aa3c0 0 7.5deg, transparent 7.5deg 15deg)}}
{CRASH} .bg-crash{{opacity:1}}

/* ---------- lettering ---------- */
.title{{font-size:{u(70)};line-height:{u(110)};text-align:center;color:#fff;letter-spacing:{u(1)};
  -webkit-text-stroke:{u(11)} {INK};text-shadow:{u(6)} {u(7)} 0 {TIE};transform:rotate(-1.5deg)}}

/* ---------- floating dollars ---------- */
.dollar{{top:100%;color:#39c46f;-webkit-text-stroke:{u(7)} {INK};opacity:.9;
  animation:floatup 8s linear infinite}}
{CRASH} .dollars{{opacity:0}}
.dollars{{transition:opacity .4s}}

/* ---------- chart board ---------- */
.series{{animation:draw 5s ease-in-out infinite}}
.s-down{{visibility:hidden}}
{CRASH} .s-up{{visibility:hidden}}
{CRASH} .s-down{{visibility:visible}}

/* ---------- BUY! burst ---------- */
.buy{{transition:transform .45s cubic-bezier(.3,1.7,.5,1)}}
{CRASH} .buy{{transform:scale(1) rotate(8deg);animation:pulse .9s .45s ease-in-out infinite alternate}}

/* ---------- ticker ---------- */
.ticker{{background:{INK};box-shadow:0 0 0 {u(5)} {INK};overflow:hidden}}
.tape{{inset:0;font:700 {u(30)}/{u(64)} 'DejaVu Sans Mono','SF Mono',Menlo,Consolas,monospace;color:#fff;
  transition:opacity .4s}}
.tape-run{{left:0;top:0;height:100%;display:flex;width:max-content;animation:tape 22s linear infinite}}
.tape-run span{{position:static;padding:0 {u(22)};white-space:nowrap}}
.tape-run b{{position:static;color:#4ade80}}
.t-down{{opacity:0}}
.t-down b{{color:#ff6b6b}}
{CRASH} .t-up{{opacity:0}}
{CRASH} .t-down{{opacity:1}}

/* ---------- controls (checkbox hack, keyboard accessible) ---------- */
.controls{{left:{u(752)};top:{u(168)};width:{u(226)};height:{u(170)};display:flex;flex-direction:column;gap:{u(22)}}}
.controls input{{opacity:0;width:1px;height:1px;pointer-events:none}}
.btn{{position:static!important;pointer-events:auto!important;cursor:pointer;display:block;height:{u(64)};
  font-size:{u(27)};line-height:{u(64)};text-align:center;color:{INK};-webkit-text-stroke:0;letter-spacing:0;
  background:#fff;border-radius:{u(14)};
  box-shadow:0 0 0 {u(6)} {INK}, {u(8)} {u(9)} 0 {u(6)} rgba(29,26,36,.85);
  transition:transform .12s, box-shadow .12s, background .2s}}
.btn:hover{{background:#fff3b8}}
input:checked + .btn{{background:{TIE};color:#fff;transform:translate({u(6)},{u(7)});
  box-shadow:0 0 0 {u(6)} {INK}, {u(2)} {u(2)} 0 {u(6)} rgba(29,26,36,.85)}}
input:focus-visible + .btn{{outline:{u(5)} dashed #fff;outline-offset:{u(9)}}}

/* ---------- acting: idle ---------- */
.face-fill>i{{pointer-events:auto}}
.mir .lens{{transform:scaleX(-1)}}
.mir{{--dir:-1}}
.head{{animation:bob 7s ease-in-out infinite alternate}}
.body{{transform-origin:50% 100%;animation:breathe 3.6s ease-in-out infinite alternate}}
.lid{{animation:blink 5.2s infinite}}
/* 2.5D head turn: each plane slides by (--px, --py) x its depth */
.par{{transform:translate(calc(var(--px) * var(--k) * 1cqw), calc(var(--py) * var(--k) * .55cqw));
  transition:transform .3s cubic-bezier(.2,.7,.3,1)}}
.par-back{{--k:-.7}} .par-top{{--k:.35}} .par-brow{{--k:.7}} .par-front{{--k:1.05}} .par-nose{{--k:.75}}
.pupil{{transform:translate(calc(var(--dir,1) * var(--px) * .72cqw), calc(var(--py) * .5cqw));
  transition:transform .22s ease-out}}
.brow{{animation:brow 6.5s ease-in-out infinite}}
.mir .brow{{animation-delay:.12s}}
.arm-l{{--tilt:-7deg}}
.arm-r{{--tilt:5deg;animation:cheers 5s ease-in-out infinite}}
.arm-l{{animation:thumb 2.6s ease-in-out infinite alternate}}
.eye-happy{{opacity:0}}
.mouth{{transition:height .16s ease-out, width .2s, left .2s, border-radius .16s}}
.teeth,.tongue{{transition:all .16s ease-out}}
.ha{{color:#fff;-webkit-text-stroke:{u(8)} {INK};text-shadow:{u(4)} {u(5)} 0 {TIE};opacity:0;transform:scale(0) rotate(var(--r))}}

/* ---------- acting: laughing (hover his face, or the button) ---------- */
{LAUGH} .head{{animation:laugh-head .34s ease-in-out infinite alternate}}
{LAUGH} .body{{animation:laugh-body .17s ease-in-out infinite alternate}}
{LAUGH} .arm-l,{LAUGH} .arm-r{{animation:laugh-arm .17s ease-in-out infinite alternate}}
{LAUGH} .mouth{{height:{u(116)};border-radius:10% 10% 50% 50% / 10% 10% 90% 90%}}
{LAUGH} .tongue{{bottom:{u(-10)}}}
{LAUGH} .teeth{{height:{u(42)}}}
{LAUGH} .eyeball{{opacity:0}}
{LAUGH} .eye-happy{{opacity:1}}
{LAUGH} .brow{{animation:none;transform:translateY({u(-14)}) rotate(-6deg)}}
{LAUGH} .chin{{transform:translateY({u(14)})}}
{LAUGH} .ha{{animation:ha .8s cubic-bezier(.3,1.6,.5,1) infinite}}

/* ---------- acting: market crash -> he cheers up ---------- */
{CRASH} .brow{{animation:none;transform:translateY({u(-12)}) rotate(-4deg)}}
{CRASH}{{animation:none;--px:-.85;--py:-.35}}

/* ---------- pointer present: stop wandering, follow the cursor instead ---------- */
{POINTER}{{animation:none}}
{CRASH} .mouth{{width:{u(184)};left:{u(138)};height:{u(54)}}}
{CRASH} .arm-l{{animation:thumb-big .5s ease-in-out infinite alternate}}

@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes floatup{{
  from{{transform:translateY(0) rotate(calc(var(--sway) * -1))}}
  to{{transform:translateY(-125cqw) rotate(var(--sway))}}}}
@keyframes draw{{
  0%{{clip-path:inset(0 100% 0 0)}} 55%,90%{{clip-path:inset(0 0 0 0);opacity:1}} 100%{{clip-path:inset(0 0 0 0);opacity:0}}}}
@keyframes pulse{{to{{transform:scale(1.1) rotate(3deg)}}}}
@keyframes tape{{to{{transform:translateX(-50%)}}}}
@keyframes bob{{
  from{{transform:rotate(-2.2deg) translateY(0)}}
  50%{{transform:rotate(.4deg) translateY({u(4)})}}
  to{{transform:rotate(2.6deg) translateY(0)}}}}
@keyframes breathe{{to{{transform:scaleY(1.014)}}}}
@keyframes blink{{0%,91%,100%{{transform:translateY(0)}} 94.5%{{transform:translateY({u(36)})}}}}
@keyframes wander{{
  0%,30%,100%{{--px:0;--py:0}}
  38%,52%{{--px:-.8;--py:-.25}}
  62%,80%{{--px:.75;--py:.15}}
  90%{{--px:0;--py:0}}}}
@keyframes brow{{
  0%,70%,100%{{transform:translateY(0)}}
  76%{{transform:translateY({u(-11)}) rotate(-5deg)}}
  82%{{transform:translateY({u(-2)})}}
  88%{{transform:translateY({u(-11)}) rotate(-5deg)}}}}
@keyframes cheers{{
  0%,60%,100%{{transform:rotate(var(--tilt))}}
  70%{{transform:rotate(calc(var(--tilt) + 3deg)) translateY({u(-26)})}}
  76%{{transform:rotate(calc(var(--tilt) + 1deg)) translateY({u(-14)})}}
  82%{{transform:rotate(calc(var(--tilt) + 3deg)) translateY({u(-26)})}}}}
@keyframes thumb{{from{{transform:rotate(calc(var(--tilt) - 2deg))}} to{{transform:rotate(calc(var(--tilt) + 3deg)) translateY({u(-8)})}}}}
@keyframes thumb-big{{from{{transform:rotate(calc(var(--tilt) - 4deg))}} to{{transform:rotate(calc(var(--tilt) + 5deg)) translateY({u(-34)})}}}}
@keyframes laugh-head{{
  from{{transform:rotate(-6deg) translateY({u(-10)})}}
  to{{transform:rotate(-2deg) translateY({u(6)})}}}}
@keyframes laugh-body{{from{{transform:translateY({u(-5)})}} to{{transform:translateY({u(5)})}}}}
@keyframes laugh-arm{{from{{transform:translateY({u(-8)}) rotate(calc(var(--tilt) - 1deg))}} to{{transform:translateY({u(6)}) rotate(calc(var(--tilt) + 1deg))}}}}
@keyframes ha{{
  0%{{opacity:0;transform:scale(.2) rotate(var(--r))}}
  35%,70%{{opacity:1;transform:scale(1) rotate(var(--r))}}
  100%{{opacity:0;transform:scale(1.25) rotate(var(--r)) translateY({u(-18)})}}}}

@media (prefers-reduced-motion:reduce){{
  .stage *{{animation:none!important;transition:none!important}}
}}
"""


def main() -> None:
    scene = build()
    css = BASE_CSS.strip() + "\n\n/* ---------- generated geometry ---------- */\n" + "\n".join(RULES)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CSS Cartoon: The Oracle of Omaha</title>
<!-- Generated by build.py. Pure HTML + CSS: no JavaScript, no SVG, no images. -->
<style>
{css}
</style>
</head>
<body>
<main class="stage" aria-label="Cartoon caricature of Warren Buffett drawn entirely with CSS">
{scene}
</main>
</body>
</html>
"""
    out = Path(__file__).with_name("index.html")
    out.write_text(html, encoding="utf-8")
    n_el = html.count("<div") + html.count("<i ") + html.count("<b>") + html.count("<span")
    print(f"wrote {out.name}: {len(html) / 1024:.1f} KB, ~{n_el} elements, {len(RULES)} generated rules")


if __name__ == "__main__":
    main()

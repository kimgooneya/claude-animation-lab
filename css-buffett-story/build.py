#!/usr/bin/env python3
"""The Oracle of Omaha -- a nine-page animated comic in pure HTML + CSS.

Builds on ../css-cartoon-buffett: the same CSS-drawn caricature, now
parametric (five ages, six hand props) and placed in nine scenes that tell
Warren Buffett's life story. Python only computes geometry and writes one
static file; the page itself has no JavaScript, SVG, canvas or images.

    python3 build.py          # writes index.html next to this file

Story mechanics, all CSS:
  * pages   : radio buttons + labels, `.stage:has(#sN:checked) .scN{display:block}`
              (arrow keys flip pages for free once a radio has focus)
  * replay  : display:none -> block restarts every animation in a scene, so
              each page plays its little timeline on entry
  * ageing  : one DOM for the character; age classes swap custom properties
              (--hair, --suit, --wr ...) and hide/show a few parts
  * gaze    : invisible hover cells set --px/--py via :has(); planes of the
              head slide by different amounts -> 2.5D head turn
"""
from __future__ import annotations

import math
import random
from pathlib import Path

random.seed(1930)  # deterministic output (and his birth year)

# ----------------------------------------------------------------------------
# palette (values that change with age/scene are CSS custom properties)
# ----------------------------------------------------------------------------
INK = "#1d1a24"
SKIN = "#f7cba8"
SKIN_SH = "#e8a987"
WRINKLE = "#a8674a"
BLUSH = "#f1907c"
HAIR = "var(--hair)"
HAIR_SH = "var(--hair-sh)"
FRAME = "#33241a"
SUIT = "var(--suit)"
SUIT_LT = "var(--suit-lt)"
CUFF = "var(--cuff)"
SHIRT = "#ffffff"
TIE = "#d7263d"
TIE_DK = "#a3122a"
CAN = "#e22b2b"
GREEN = "#17a35a"
RED = "#e03131"
PAPER = "#fffdf5"

KO = "'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR','NanumGothic',system-ui,sans-serif"
CHALK = "'Chalkduster','Chalkboard SE','Comic Sans MS','Marker Felt',cursive"

# ----------------------------------------------------------------------------
# tiny scene DSL -- everything is laid out on a 1000-unit-wide grid
# ----------------------------------------------------------------------------
RULES: dict[str, str] = {}


def u(v: float) -> str:
    """Design units -> container-relative length (1000 units == stage width)."""
    return f"{round(v / 10, 3):g}cqw"


def rule(selector: str, decls: str) -> None:
    decls = " ".join(decls.split()).rstrip(";")
    if selector in RULES and RULES[selector] != decls:
        raise ValueError(f"conflicting rule for {selector}")
    RULES[selector] = decls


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
    """Union of rounded shapes with ONE shared outline: every part is emitted
    twice, in an ink layer (grown by a box-shadow) and a fill layer on top."""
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


def text(cls, x, y, w, h, size, content, css="", extra="", tag="div"):
    return el(cls, x, y, w, h, f"font-size:{u(size)};line-height:{u(h)};text-align:center;{css}", content, extra, tag)


# ----------------------------------------------------------------------------
# the character: head (local grid 460 x 560, face centred on x = 230)
# ----------------------------------------------------------------------------
def build_head() -> str:
    h = ""

    ear = blob("ear", [(4, 238, 86, 148, "50%", -8)], SKIN)
    ear += arc("ear-in", 22, 262, 48, 98, "left", 5, WRINKLE, -8)
    ear += arc("ear-in2", 38, 306, 32, 44, "top", 4, WRINKLE, -30)
    back = sym(ear)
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

    # old man's thin comb-over ...
    top = blob("hairtop", [
        (96, 16, 276, 74, "50% 50% 50% 50% / 80% 80% 20% 20%", -4),
        (58, 50, 104, 62, "60% 40% 50% 50%", -30),
        (318, 34, 84, 66, "50%", 26),
        (40, 92, 60, 56, "50%", -50),
        (360, 86, 60, 56, "50%", 50),
    ], HAIR)
    strands = ""
    for i in range(8):
        rule(f".strand-{i}", f"{geom(98 + i * 3, 24 + i * 6, 250 - i * 24, 60)};transform:rotate({-5 - i * 0.6:.1f}deg)")
        strands += f'<i class="strand strand-{i}"></i>'
    rule(".strand", f"border-radius:50%;border-top:{u(4)} solid {HAIR_SH}")
    rule(".strands", f"clip-path:ellipse({u(142)} {u(36)} at {u(232)} {u(52)})")
    top += f'<div class="L strands">{strands}</div>'
    # ... and the full fringe he had when he was young (toggled by age class)
    fringe = blob("fringe-shape", [
        (70, 8, 326, 134, "50% 50% 38% 62% / 62% 62% 38% 38%", -5),
        (48, 70, 128, 80, "50%", -22),
        (306, 56, 104, 84, "50%", 26),
        (150, 96, 150, 56, "50%", -8),
    ], HAIR)
    fringe += arc("fr-s1", 110, 34, 240, 80, "top", 4, HAIR_SH, -8)
    fringe += arc("fr-s2", 96, 62, 200, 70, "top", 4, HAIR_SH, -12)
    fringe += arc("fr-s3", 170, 20, 190, 70, "top", 3, HAIR_SH, -2)
    top += f'<div class="L fringe">{fringe}</div>'
    h += layer("top", top)

    h += sym(blob("burn", [(42, 166, 48, 104, "50% 30% 60% 40%", -4)], HAIR, t=5)
             + arc("burn-s", 52, 190, 30, 60, "left", 3, HAIR_SH, -6))

    h += layer("brow", arc("wr1", 140, 106, 180, 30, "top", 4, WRINKLE, extra="wrk")
               + arc("wr2", 160, 130, 140, 26, "top", 4, WRINKLE, extra="wrk"))

    # ---- eye area (drawn once, mirrored) ----
    side = el("blush", 74, 338, 92, 56, f"border-radius:50%;background:{BLUSH};opacity:.42;filter:blur({u(4)})")
    eye_kids = el("eyeball", 0, 0, 48, 42, f"border-radius:50%;background:#fff;{ol(4)};overflow:hidden",
                  el("pupil", 15, 11, 20, 22, f"border-radius:50%;background:{INK}",
                     el("glint", 11, 3, 7, 7, "border-radius:50%;background:#fff"))
                  + el("lid", -4, -38, 56, 46, f"background:{SKIN};border-bottom:{u(4)} solid {INK};border-radius:0 0 50% 50% / 0 0 30% 30%"))
    eye_kids += arc("eye-happy", -8, 6, 64, 52, "top", 8, INK)
    side += el("eye", 127, 254, 48, 42, "", eye_kids)
    side += arc("bag", 120, 288, 62, 24, "bottom", 3, WRINKLE, extra="wrk")
    side += arc("crow1", 62, 262, 34, 20, "top", 3, WRINKLE, -28, extra="wrk")
    side += arc("crow2", 62, 284, 34, 20, "bottom", 3, WRINKLE, 24, extra="wrk")

    side += el("temple", 38, 242, 46, 11, f"background:{FRAME};border-radius:{u(6)};transform:rotate(7deg)", extra="specs")
    side += el("lens", 74, 212, 142, 118, f"""
        border:{u(9)} solid {FRAME};
        border-radius:34% 30% 42% 44% / 38% 34% 50% 52%;
        background:
          linear-gradient(118deg, transparent 0 24%, rgba(255,255,255,.7) 24% 33%, transparent 33% 39%,
                          rgba(255,255,255,.45) 39% 43%, transparent 43%),
          rgba(200,230,255,.1)""", extra="specs")

    # the famous eyebrows: a dome + generated wild tufts; --brow-s tames them for younger ages
    tufts = [(6, 20, 138, 34, "50% 50% 45% 45% / 85% 85% 15% 15%")]
    for i in range(7):
        t = i / 6
        tufts.append((
            round(i * 19.5, 1),
            round(2 + t * 16 + random.uniform(-2, 2), 1),
            round(27 - t * 7, 1),
            round(52 - t * 24 + random.uniform(-3, 3), 1),
            "50% 50% 40% 40% / 70% 70% 30% 30%",
            round(-52 + t * 62 + random.uniform(-5, 5), 1),
        ))
    brow = blob("brow-shape", tufts, "var(--brow)", t=5)
    brow += arc("brow-s1", 26, 26, 90, 24, "top", 3, HAIR_SH, -2)
    side += el("brow", 64, 150, 150, 58, "transform-origin:80% 80%",
               el("brow-in", 0, 0, 150, 58, "transform-origin:50% 96%;transform:scaleY(var(--brow-s))", brow))

    side += arc("smile-line", 116, 326, 66, 116, "left", 5, WRINKLE, -12, extra="wrk")
    side += arc("dimple", 130, 400, 30, 44, "left", 5, INK, 14)
    f = sym(side)
    f += arc("bridge", 208, 240, 44, 34, "top", 9, FRAME, extra="specs")

    nose = el("nose-tip", 190, 314, 80, 62, f"border-radius:50%;background:radial-gradient(closest-side,{BLUSH} 0,transparent 100%);opacity:.6")
    nose += arc("nose", 189, 286, 82, 96, "bottom", 7, INK)
    nose += sym(arc("nose-wing", 176, 330, 34, 40, "left", 5, INK, -10))
    nose += el("nose-glint", 208, 318, 20, 11, "border-radius:50%;background:#fff;opacity:.7;transform:rotate(-24deg)")

    mouth = el("teeth", -6, -12, 180, 48, f"""
        background:repeating-linear-gradient(90deg,#fff 0 {u(21)},#d9d6d0 {u(21)} {u(23)}) {u(1)} 0;
        border-bottom:{u(3)} solid {INK};border-radius:0 0 50% 50% / 0 0 100% 100%""")
    mouth += el("tongue", 42, None, 84, 52, f"bottom:{u(-60)};border-radius:50%;background:#f0707f;{ol(3)}")
    f += el("mouth", 146, 408, 168, 46, f"""
        border-radius:12% 12% 50% 50% / 18% 18% 82% 82%;
        background:#5a1823;{ol(5)};overflow:hidden""", mouth)
    f += arc("chin", 192, 478, 76, 24, "bottom", 4, WRINKLE, extra="wrk")
    h += layer("front", f + layer("nose", nose))
    return h


def build_body() -> str:
    b = blob("torso", [(150, 684, 700, 400, "27% 27% 0 0 / 44% 44% 0 0")], SUIT)
    b += el("neck", 440, 590, 120, 110, f"background:{SKIN_SH};{ol(6)};border-radius:20%")
    b += poly("shirt", [(424, 656), (576, 656), (604, 704), (500, 950), (396, 704)], SHIRT, extra="suit-only")
    b += poly("tie-blade", [(486, 740), (514, 740), (540, 905), (500, 948), (460, 905)],
              f"repeating-linear-gradient(135deg,{TIE} 0 {u(16)},{TIE_DK} {u(16)} {u(24)})", extra="suit-only")
    half = poly("collar", [(428, 648), (500, 716), (466, 770), (404, 694)], SHIRT)
    half += poly("lapel", [(404, 670), (497, 960), (372, 866), (316, 794), (352, 772), (330, 716)], SUIT_LT, extra="suit-only")
    b += sym(half)
    b += poly("tie-knot", [(476, 702), (524, 702), (515, 744), (485, 744)], TIE, extra="suit-only")
    b += poly("hanky", [(636, 806), (700, 794), (704, 822), (640, 832)], SHIRT, t=4, extra="suit-only")
    return b


def build_arm_thumb() -> str:
    """His right arm (viewer's left): a big thumbs-up. Local grid 200 x 480."""
    a = el("sleeve-l", 46, 176, 112, 400, f"background:{SUIT};{ol(6)};border-radius:28% 28% 0 0 / 12% 12% 0 0")
    a += el("cuff-l", 40, 152, 124, 46, f"background:{CUFF};{ol(5)};border-radius:{u(12)}")
    hand = blob("fist", [
        (44, 0, 42, 90, "50% 50% 35% 35% / 40% 40% 30% 30%", -6),
        (8, 58, 114, 100, "34%"),
    ], SKIN)
    hand += arc("thumbnail", 51, 6, 26, 26, "top", 3, WRINKLE, -6)
    for i in range(4):
        hand += el(f"fing-{i}", 34 - (i == 3) * 2, 62 + i * 23, 90 - i * 3, 26,
                   f"background:{SKIN};{ol(4)};border-radius:{u(13)}")
    a += el("hand-l", 36, 0, 130, 160, "", hand)
    return a


# ---- things he can hold (hand-r local grid 160 x 190) ----------------------
def prop_can() -> str:
    can = el("can-band", -4, 128, 94, 12, "background:#fff")
    can += el("can-name", -32, 44, 110, 40, f"""
        font:italic 900 {u(31)}/{u(40)} Georgia,'Times New Roman',serif;color:#fff;text-align:center;
        transform:rotate(-90deg)""", "Cola")
    can += el("can-shine", 74, 6, 7, 144, "background:rgba(255,255,255,.4);border-radius:9cqw")
    p = el("can", 26, 16, 86, 156, f"background:{CAN};{ol(5)};border-radius:14% / 8%;overflow:hidden", can)
    p += el("can-lid", 30, 6, 78, 20, f"background:#d9dde2;{ol(5)};border-radius:50%")
    p += el("can-tab", 58, 9, 22, 9, "background:#9aa1a9;border-radius:50%")
    return p


def prop_bottle() -> str:
    p = blob("bottle", [
        (28, 44, 80, 132, "24% / 12%"),
        (36, 22, 64, 60, "50%"),
        (52, -40, 32, 84, "34% / 20%"),
    ], "#5a2c18")
    p += el("bottle-shine", 38, 56, 9, 104, "background:rgba(255,255,255,.3);border-radius:9cqw")
    p += el("bottle-label", 28, 84, 80, 44, f"""
        background:{CAN};border-block:{u(3)} solid #fff;color:#fff;text-align:left;padding-left:{u(5)};
        font:italic 900 {u(24)}/{u(38)} Georgia,'Times New Roman',serif""", "Cola")
    p += el("bottle-cap", 48, -50, 40, 18, f"background:#d9dde2;{ol(5)};border-radius:{u(5)}")
    return p


def prop_card(kind: str) -> str:
    """A flat rectangular thing: stock certificate, book or gift box."""
    if kind == "cert":
        inner = el("cert-frame", 8, 8, 108, 154, f"border:{u(3)} double #b08a3c;border-radius:{u(4)}")
        inner += text("cert-title", 8, 16, 108, 30, 22, "STOCK", "font-family:Georgia,serif;font-weight:900;color:#5a4420;letter-spacing:.2cqw")
        inner += el("cert-lines", 20, 54, 46, 44, f"background:repeating-linear-gradient(0deg,#b9a98a 0 {u(3)},transparent {u(3)} {u(11)})")
        inner += el("cert-seal", 18, 108, 34, 34, f"border-radius:50%;background:{RED};{ol(3, '#8f1d1d')}")
        return el("cert", 0, -22, 124, 170, f"background:#fff3cf;{ol(5)};border-radius:{u(6)};transform:rotate(-6deg)", inner)
    if kind == "book":
        inner = el("book-spine", 0, 0, 16, 176, "background:#1d4c94")
        inner += el("book-pages", 112, 4, 10, 168, "background:repeating-linear-gradient(0deg,#fff 0 .3cqw,#d8d8d8 .3cqw .5cqw)")
        inner += text("book-title", 18, 18, 92, 34, 23, "VALUE", "font-family:Georgia,serif;font-weight:900;color:#fff;letter-spacing:.1cqw")
        inner += el("book-bar", 30, 60, 46, 8, "background:#ffd23f")
        inner += el("book-bar2", 30, 76, 30, 6, "background:#ffd23f;opacity:.7")
        return el("book", 0, -26, 122, 176, f"background:#2e6fd1;{ol(5)};border-radius:{u(5)} {u(8)} {u(8)} {u(5)};overflow:hidden;transform:rotate(-6deg)", inner)
    if kind == "gift":
        inner = el("gift-v", 44, 0, 26, 124, "background:#ffd23f")
        inner += el("gift-h", 0, 40, 124, 26, "background:#ffd23f")
        box = el("gift", 0, 34, 124, 124, f"background:{RED};{ol(5)};border-radius:{u(8)};overflow:hidden", inner)
        bow = blob("bow", [(14, 0, 50, 40, "50% 50% 50% 10%", -24), (60, 0, 50, 40, "50% 50% 10% 50%", 24), (48, 18, 28, 26, "40%")], "#ffd23f", t=5)
        return f'<div class="L gift-tilt">{box}{el("bow", 0, 4, 124, 50, "", bow)}</div>'
    raise ValueError(kind)


def build_arm_prop(prop: str) -> str:
    """His left arm (viewer's right) holding something. Local grid 220 x 500."""
    a = el("sleeve-r", 62, 196, 112, 400, f"background:{SUIT};{ol(6)};border-radius:28% 28% 0 0 / 12% 12% 0 0")
    a += el("cuff-r", 56, 172, 124, 46, f"background:{CUFF};{ol(5)};border-radius:{u(12)}")
    hand = blob("palm", [(64, 60, 88, 118, "40%")], SKIN)
    hand += {"can": prop_can, "bottle": prop_bottle}.get(prop, lambda: prop_card(prop))()
    for i in range(4):
        hand += el(f"grip-{i}", 70 + (i == 0) * 2, 68 + i * 25, 66 - (i % 3 == 0) * 4, 27,
                   f"background:{SKIN};{ol(4)};border-radius:{u(13)}")
    a += el("hand-r", 30, 0, 160, 190, "", hand)
    return a


PARTS: dict[str, str] = {}


def figure(prop: str) -> str:
    """The whole character; every sub-tree is built once and then reused."""
    if "head" not in PARTS:
        PARTS["head"] = build_head()
        PARTS["body"] = build_body()
        PARTS["arm-l"] = build_arm_thumb()
    if prop not in PARTS:
        PARTS[prop] = build_arm_prop(prop)
    f = f'<div class="L body">{PARTS["body"]}</div>'
    f += el("arm-l", 52, 566, 200, 480, "transform-origin:50% 100%", PARTS["arm-l"])
    f += el("head", 270, 132, 460, 560, "transform-origin:50% 92%", PARTS["head"])
    f += el("arm-r", 736, 552, 220, 500, "transform-origin:45% 100%", PARTS[prop])
    return f'<div class="L fig">{f}</div>'


# ----------------------------------------------------------------------------
# backdrop pieces
# ----------------------------------------------------------------------------
def panel(cls, x, y, w, h, rot, title, inner) -> str:
    kids = text(f"{cls}-hd", 0, 0, w, 40, 21, title, extra="panel-hd")
    kids += el(f"{cls}-in", 0, 40, w, h - 40, "", inner)
    return el(cls, x, y, w, h, f"transform:rotate({rot}deg)", kids, extra="panel")


def stroke_polygons(pts, thick=5.5):
    top = [f"{x:.1f}% {y - thick:.1f}%" for x, y in pts]
    bot = [f"{x:.1f}% {y + thick:.1f}%" for x, y in pts][::-1]
    area = [f"{x:.1f}% {y:.1f}%" for x, y in pts] + ["100% 100%", "0% 100%"]
    return ",".join(top + bot), ",".join(area)


def random_walk(up: bool, n=14):
    ys, y = [], 78.0 if up else 20.0
    for _ in range(n):
        ys.append(y)
        y = min(92, max(8, y + (-5.2 if up else 5.2) + random.uniform(-9, 9)))
    ys[-1] = 10 if up else 90
    return [(i / (n - 1) * 100, v) for i, v in enumerate(ys)]


def chart(name, pts, color, extra_html="") -> str:
    line, area = stroke_polygons(pts)
    rule(f".line-{name}", f"inset:0;background:{color};clip-path:polygon({line})")
    rule(f".area-{name}", f"inset:0;background:{color};opacity:.2;clip-path:polygon({area})")
    plot = f'<div class="L series series-{name}"><i class="area-{name}"></i><i class="line-{name}"></i></div>{extra_html}'
    return el("plot", 14, 12, 202, 126, f"""
        background:
          repeating-linear-gradient(0deg, transparent 0 {u(24)}, rgba(29,26,36,.14) {u(24)} {u(26)}),
          repeating-linear-gradient(90deg, transparent 0 {u(24)}, rgba(29,26,36,.14) {u(24)} {u(26)})""", plot)


def star(n=14, r_in=74):
    pts = []
    for i in range(n * 2):
        r = 100 if i % 2 == 0 else r_in
        a = math.pi * i / n
        pts.append(f"{50 + r / 2 * math.sin(a):.1f}% {50 - r / 2 * math.cos(a):.1f}%")
    return ",".join(pts)


def burst(cls, x, y, w, h, label, size, fill="#ffe14d", color=RED) -> str:
    kids = el("burst-a", 0, 0, None, None, f"inset:0;background:{INK};clip-path:polygon({star()})")
    kids += el("burst-b", None, None, None, None, f"inset:4.5%;background:var(--burst);clip-path:polygon({star()})")
    kids += text(f"{cls}-t", 0, h * 0.24, w, h * 0.52, size, label,
                 f"color:{color};-webkit-text-stroke:{u(9)} {INK};transform:rotate(-8deg)", extra="comic")
    return el(cls, x, y, w, h, f"--burst:{fill}", kids, extra="burst")


def floaters(glyph: str, n=12) -> str:
    out = ""
    for i in range(n):
        if f".d{i}" not in RULES:
            x = random.choice([random.uniform(20, 300), random.uniform(680, 940)]) if i % 3 else random.uniform(260, 700)
            dur = random.uniform(6, 11)
            rule(f".d{i}", f"left:{u(x)};font-size:{u(random.uniform(46, 92))};animation-duration:{dur:.1f}s;"
                           f"animation-delay:-{random.uniform(0, dur):.1f}s;--sway:{random.choice([-1, 1]) * random.uniform(10, 40):.0f}deg")
        out += f'<i class="floater comic d{i}">{glyph}</i>'
    return f'<div class="L floaters">{out}</div>'


def house() -> str:
    k = el("chimney", 156, 22, 28, 60, f"background:#b5523c;{ol(5)}")
    k += poly("roof", [(4, 96), (115, 8), (226, 96)], "#b5523c")
    k += el("house-wall", 28, 94, 174, 106, f"background:#fff1cf;{ol(5)}")
    k += el("house-door", 98, 134, 36, 66, f"background:#8a4f2c;{ol(4)};border-radius:{u(6)} {u(6)} 0 0")
    win = f"background:linear-gradient(#1d1a24,#1d1a24) 50% 0/{u(3)} 100% no-repeat,linear-gradient(#1d1a24,#1d1a24) 0 50%/100% {u(3)} no-repeat,#a8dcff;{ol(4)}"
    k += el("house-win1", 46, 116, 36, 36, win)
    k += el("house-win2", 150, 116, 36, 36, win)
    k += text("house-tag", 34, 198, 162, 40, 27, "$31,500", f"background:#ffe14d;color:{INK};{ol(5)};border-radius:{u(8)};-webkit-text-stroke:0;transform:rotate(-4deg)", extra="comic")
    return el("house", 20, 196, 230, 250, "", k, extra="bobber")


def factory() -> str:
    k = ""
    for c, (cx, cy, ch) in enumerate([(40, 34, 96), (112, 58, 72)]):
        for i in range(3):
            rule(f".puff-{c}-{i}", f"left:{u(cx - 2)};top:{u(cy - 34)};animation-delay:{-i * 1.1 - c * 0.5:.1f}s")
            k += f'<i class="puff puff-{c}-{i}"></i>'
        k += el(f"stack-{c}", cx, cy, 36, ch, f"background:#8f3b2c;{ol(5)};border-top:{u(10)} solid #5e241b")
    k += poly("sawroof", [(6, 130), (6, 100), (56, 130), (56, 100), (106, 130), (106, 100), (156, 130), (156, 100), (206, 130), (224, 130)], "#7a8798")
    k += el("mill", 6, 128, 218, 110, f"""
        {ol(5)};background:
          repeating-linear-gradient(90deg, transparent 0 {u(16)}, #c8553d {u(16)} {u(34)}) 0 {u(34)}/100% {u(30)} no-repeat,
          linear-gradient(#ffe9a8,#ffe9a8) 0 {u(34)}/100% {u(30)} no-repeat, #c8553d""")
    k += text("mill-sign", 40, 132, 150, 26, 17, "TEXTILE MILL", f"background:{INK};color:#fff;font-family:'Arial Black',Impact,sans-serif;font-weight:900;letter-spacing:.15cqw")
    return el("factory", 752, 214, 230, 240, "", k)


def chalkboard() -> str:
    lines = ""
    for i, (word, y) in enumerate([("PRICE", 14), ("≠", 62), ("VALUE", 110)]):
        lines += text(f"chalk-{i}", 0, y, 212, 54, 44, word, f"animation-delay:{0.7 + i * 0.7:.1f}s", extra="chalk")
    lines += el("chalk-tray", -12, 182, 236, 12, "background:#8a5527")
    return el("chalkboard", 22, 176, 236, 206, f"""
        background:#2f6b4f;border:{u(12)} solid #b9793f;border-radius:{u(8)};overflow:hidden;
        box-shadow:0 0 0 {u(6)} {INK}, {u(12)} {u(12)} 0 {u(6)} rgba(29,26,36,.85);transform:rotate(-4deg)""", lines)


def stamp() -> str:
    return text("stamp", 772, 214, 180, 162, 104, "A+", f"""
        border:{u(11)} solid {RED};border-radius:50%;color:{RED};font-family:Georgia,'Times New Roman',serif;
        font-weight:900;font-style:italic;background:rgba(255,255,255,.55)""")


def candy_box() -> str:
    k = text("candy-lid", 0, 0, 216, 46, 27, "CANDY", "background:#6b3a1f;color:#fff;font-family:Georgia,serif;font-weight:900;letter-spacing:.5cqw")
    k += el("candy-tray", 10, 56, 196, 94, f"""
        background:radial-gradient(circle, #6b3a1f 0 36%, #9a5a33 37% 46%, transparent 48%) 0 0/{u(49)} {u(47)}, #f6e3c5;
        border-radius:{u(6)}""")
    return el("candy", 756, 196, 216, 160, f"""
        background:#fff;border-radius:{u(10)};overflow:hidden;
        box-shadow:0 0 0 {u(6)} {INK}, {u(12)} {u(12)} 0 {u(6)} rgba(29,26,36,.85)""", k, extra="bobber")


def heart() -> str:
    shape = blob("heart-shape", [
        (14.6, 4.6, 100, 100, "50%"),
        (85.4, 4.6, 100, 100, "50%"),
        (50, 40, 100, 100, "0 0 14% 0", 45),
    ], "#ff4d6d", t=7)
    shape += el("heart-glint", 40, 30, 34, 20, "border-radius:50%;background:#fff;opacity:.6;transform:rotate(-30deg)")
    return el("heart", 764, 206, 200, 170, "", shape)


def snowball() -> str:
    k = el("slope", 0, 0, 230, 152, "background:#dff0ff;clip-path:polygon(0 30%,100% 100%,0 100%)")
    k += el("slope-line", 0, 0, 230, 152, f"background:{INK};clip-path:polygon(0 28%,100% 98%,100% 100%,0 31.5%)")
    k += el("ball", 8, 16, 30, 30, f"border-radius:50%;background:#fff;{ol(4)}",
            el("ball-mark", 6, 5, 9, 6, "border-radius:50%;background:#b9d6ee"))
    return panel("snow", 22, 176, 230, 192, -5, "COMPOUNDING", k)


# ----------------------------------------------------------------------------
# the story
# ----------------------------------------------------------------------------
def scene_cover() -> str:
    s = text("title", 0, 22, 1000, 110, 70, "The Oracle of Omaha", extra="comic", tag="h1")
    s += panel("board", 22, 176, 230, 192, -5, "MARKET", chart("up", random_walk(True), GREEN))
    s += f'<label class="start comic" for="s1">Start ▶</label>'
    return s


def scene_kid() -> str:
    sign = text("nickel", 0, 4, 230, 104, 104, "5¢", f"color:{RED};-webkit-text-stroke:{u(9)} {INK}", extra="comic")
    sign += text("nickel-sub", 0, 108, 230, 34, 22, "a bottle", "font-family:Georgia,serif;font-style:italic;font-weight:700")
    s = panel("sign5", 22, 176, 230, 192, -5, "ICE COLD COLA", sign)
    s += text("plus5", 760, 420, 200, 90, 70, "+5¢", "color:#ffe14d", extra="comic popper")
    return s


def scene_first_stock() -> str:
    pts = [(0, 68), (10, 72), (20, 86), (30, 80), (40, 66), (52, 60), (64, 46), (76, 34), (88, 18), (100, 8)]
    flags = text("flag-sold", 62, 92, 92, 28, 17, "SOLD $40", f"background:{INK};color:#fff;border-radius:{u(6)}", extra="flag")
    flags += text("flag-moon", 108, 4, 74, 28, 18, "$200!", f"background:{GREEN};color:#fff;border-radius:{u(6)}", extra="flag")
    s = panel("board2", 22, 176, 230, 192, -5, "CITIES SERVICE", chart("first", pts, GREEN, flags))
    rows = ""
    for i, (price, note, col) in enumerate([("$38", "buy", INK), ("$27", "ouch", RED), ("$40", "sell", INK), ("$200", "oops", GREEN)]):
        rows += text(f"tape-{i}", 0, 6 + i * 36, 230, 36, 27,
                     f"<b>{price}</b> {note}", f"color:{col};animation-delay:{[0.3, 1.2, 2.2, 3.6][i]}s", extra="tape-row")
    s += panel("tape", 748, 180, 230, 192, 4, "PRICE", rows)
    return s


def scene_teacher() -> str:
    return chalkboard() + stamp()


def scene_omaha() -> str:
    return house() + factory()


def scene_forever() -> str:
    s = panel("board5", 22, 176, 230, 192, -5, "HOLD FOREVER", chart("forever", random_walk(True), GREEN))
    return s + candy_box()


def scene_crash() -> str:
    s = panel("board6", 22, 176, 230, 192, -5, "MARKET", chart("down", random_walk(False), RED))
    return s + burst("buy", 752, 190, 222, 194, "BUY!", 70)


def scene_giving() -> str:
    sign = text("pct", 0, 8, 230, 100, 82, "99%+", f"color:#ff4d6d;-webkit-text-stroke:{u(9)} {INK}", extra="comic")
    sign += text("pct-sub", 0, 108, 230, 34, 22, "to philanthropy", "font-family:Georgia,serif;font-style:italic;font-weight:700")
    return panel("pledge", 22, 176, 230, 192, -5, "THE PLEDGE", sign) + heart()


def scene_today() -> str:
    s = snowball() + burst("theend", 740, 170, 244, 214, "The End", 41, fill="#fff", color=TIE)
    return s


# (key, age, prop, floater glyph, year, chapter title, caption, backdrop builder, extra scene classes)
SCENES = [
    ("cover", "old", "can", "$", "", "",
     "Python이 좌표를 계산하고 HTML과 CSS가 연기하는 아홉 장짜리 만화. 자바스크립트는 한 줄도 없습니다. "
     "▶ 버튼이나 ← → 키로 넘기고, 얼굴에 커서를 올려 보세요. <small>비공식 팬 캐리커처입니다.</small>",
     scene_cover, ""),
    ("kid", "kid", "bottle", "¢", "1936", "여섯 살의 장사꾼",
     "1930년 네브래스카주 오마하에서 태어난 워런. 여섯 살 때 콜라 여섯 병 묶음을 25센트에 사서 한 병에 5센트씩 팔았다. "
     "한 묶음에 5센트, 생애 첫 이익이었다.",
     scene_kid, ""),
    ("first", "kid", "cert", "$", "1942", "첫 주식, 첫 교훈",
     "열한 살에 첫 주식을 샀다. 시티즈 서비스 우선주 3주, 한 주에 38달러. 27달러까지 떨어졌다가 40달러가 되자 얼른 팔았는데, "
     "그 뒤 주가는 200달러를 넘겼다. 첫 교훈은 인내였다.",
     scene_first_stock, "x-wow"),
    ("teacher", "young", "book", "$", "1950", "스승을 만나다",
     "컬럼비아 경영대학원에서 ‘가치투자의 아버지’ 벤저민 그레이엄을 만났다. 훗날 그는 스승의 가르침을 이렇게 옮겼다. "
     "“가격은 내가 내는 것이고, 가치는 내가 얻는 것이다.”",
     scene_teacher, ""),
    ("omaha", "adult", "cert", "$", "1956–65", "오마하로 돌아오다",
     "1956년 고향 오마하에서 투자조합을 열었다. 1958년에 3만 1,500달러를 주고 산 집에서 지금도 산다. "
     "1965년에는 기울어 가던 섬유회사 버크셔 해서웨이의 경영권을 쥐었다.",
     scene_omaha, ""),
    ("forever", "mid", "can", "$", "1972–88", "훌륭한 회사를, 영원히",
     "동업자 찰리 멍거와 함께 방식을 바꿨다. 그저 그런 회사를 싸게 사는 대신, 훌륭한 회사를 적당한 값에. "
     "1972년 시즈캔디, 1988년 코카콜라. 가장 좋아하는 보유 기간은 “영원”이라고 했다.",
     scene_forever, ""),
    ("crash", "old", "can", "", "2008", "모두가 팔 때",
     "2008년 금융위기. 모두가 주식을 던지던 10월, 그는 신문에 “미국을 사라. 나는 사고 있다”라고 썼다. "
     "원칙은 단순했다. 남들이 탐욕스러울 때 두려워하고, 남들이 두려워할 때 탐욕스러워져라.",
     scene_crash, "x-crash"),
    ("giving", "old", "gift", "♥", "2010", "돌려주는 사람",
     "2006년, 재산 대부분을 사회에 돌려주겠다고 약속했다. 2010년에는 빌 게이츠 부부와 함께 ‘기빙 플레지’를 시작하며 "
     "재산의 99% 이상을 기부하겠다고 적었다.",
     scene_giving, ""),
    ("today", "old", "can", "$", "오늘", "긴 언덕의 눈덩이",
     "2025년 말, 아흔다섯에 최고경영자 자리에서 물러났다. 그는 이렇게 말한 적이 있다. "
     "“인생은 눈덩이와 같다. 중요한 건 잘 뭉쳐지는 눈과 아주 긴 언덕을 찾는 것이다.”",
     scene_today, "x-cheer"),
]


def build_zones(cols=9, rows=7) -> str:
    """Invisible hover cells. `.stage:has(.cN:hover)` turns the pointer position
    into two CSS variables (--px, --py in -1..1) -- cursor tracking, no script."""
    cells = "".join(f'<i class="zone c{c} r{r}"></i>' for r in range(rows) for c in range(cols))
    rule(".zones", f"left:0;top:0;width:100cqw;height:100cqw;display:grid;grid-template-columns:repeat({cols},1fr);grid-template-rows:repeat({rows},1fr)")
    for c in range(cols):
        rule(f".stage:has(.c{c}:hover)", f"--px:{c / (cols - 1) * 2 - 1:.2f}")
    for r in range(rows):
        rule(f".stage:has(.r{r}:hover)", f"--py:{max(-1, min(1, ((r + .5) / rows - .42) * 2.4)):.2f}")
    return f'<div class="zones">{cells}</div>'


def build() -> str:
    n = len(SCENES)
    html = "".join(
        f'<input class="sw" type="radio" name="page" id="s{i}" aria-label="{i + 1} / {n}"{" checked" if i == 0 else ""}>'
        for i in range(n)
    )
    html += build_zones()

    haha = ""
    for i, (x, y, r, s) in enumerate([(150, 392, -14, 62), (636, 138, 10, 56), (196, 486, 8, 46), (724, 420, 16, 54)]):
        rule(f".ha{i}", f"left:{u(x)};top:{u(y)};font-size:{u(s)};--r:{r}deg")
        haha += f'<i class="ha comic ha{i}">HA!</i>'

    for i, (key, age, prop, glyph, year, chap, caption, backdrop, extra) in enumerate(SCENES):
        pic = '<div class="L bg"><i class="rays"></i><i class="dots"></i></div>'
        if glyph:
            pic += floaters(glyph)
        if year:
            pic += f'<div class="year comic">{year}</div><h2 class="chap">{chap}</h2>'
        pic += backdrop()
        pic += figure(prop)
        pic += f'<div class="L hahas">{haha}</div>'

        prev = f'<label class="nb" for="s{i - 1}" title="이전">◀</label>' if i else '<span class="nb off">◀</span>'
        nxt = (f'<label class="nb nb-next" for="s{i + 1}" title="다음">▶</label>' if i < n - 1
               else '<label class="nb nb-next nb-word" for="s0">처음으로</label>')
        dots = "".join(f'<label class="dot{" on" if j == i else ""}" for="s{j}" title="{j + 1}"></label>' for j in range(n))
        panel_html = (
            f'<div class="caption"><p>{caption}</p></div>'
            f'<nav class="nav">{prev}<div class="dots">{dots}</div>{nxt}</nav>'
        )
        rule(f".stage:has(#s{i}:checked) .sc{i}", "display:block")
        html += (
            f'<section class="scene sc{i} sc-{key} {age} {extra}">'
            f'<div class="pic">{pic}</div><div class="strip">{panel_html}</div></section>'
        )
    return html


LAUGH = ":is(.stage:has(.face-fill:hover), .x-laugh)"
POINTER = ".stage:has(.zone:hover)"
H = 1340  # stage height in design units (picture 1000 + caption strip)

BASE_CSS = f"""
@property --px{{syntax:'<number>';inherits:true;initial-value:0}}
@property --py{{syntax:'<number>';inherits:true;initial-value:0}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{height:100%}}
body{{background:{INK};display:grid;place-items:center;overflow:hidden;
  font-family:'Arial Black',Impact,'Helvetica Neue',Arial,sans-serif}}
.stage{{position:relative;width:min(100vw,calc(100dvh * 1000 / {H}));aspect-ratio:1000/{H};container-type:size;
  overflow:hidden;background:{INK};user-select:none;-webkit-user-select:none;animation:wander 12s ease-in-out infinite;
  /* the character's "old" look is the default; age classes below override */
  --hair:#f8f6f0;--hair-sh:#cfccc2;--brow:#efede6;--brow-s:1;--wr:1;
  --suit:#2f3e5c;--suit-lt:#41557f;--cuff:#fff;--bg:#ffcf33;--ray:#ffb21a;--float:#39c46f}}
.stage *{{position:absolute;pointer-events:none}}
.zone{{position:static!important;pointer-events:auto!important}}
.sw{{opacity:0;width:1px;height:1px}}
.L{{inset:0}}
.mir{{transform:scaleX(-1);--dir:-1}}
.comic{{font-family:Impact,'Anton','Haettenschweiler','Arial Narrow Bold','Arial Black',sans-serif;
  font-weight:900;font-style:italic;paint-order:stroke fill;-webkit-text-stroke:{u(8)} {INK};
  text-transform:uppercase;white-space:nowrap}}

/* ---------- pages ---------- */
.scene{{inset:0;display:none}}
.pic{{left:0;top:0;width:100cqw;height:100cqw;overflow:hidden;animation:iris .7s cubic-bezier(.3,.8,.3,1) both}}
.strip{{left:0;top:100cqw;width:100cqw;bottom:0;background:{INK}}}
.caption{{left:{u(22)};top:{u(18)};width:{u(956)};height:{u(250)};background:#fff6d6;border-radius:{u(12)};
  display:flex;align-items:center;
  box-shadow:inset 0 0 0 {u(5)} #ffd23f;animation:rise .5s .25s cubic-bezier(.3,1.3,.5,1) both}}
.caption p{{position:static;padding:{u(15)} {u(26)};font:600 {u(32)}/{u(45)} {KO};color:{INK};
  word-break:keep-all;overflow-wrap:break-word}}
.caption small{{position:static;font-size:.72em;opacity:.6;white-space:nowrap}}
.nav{{left:{u(22)};top:{u(277)};width:{u(956)};height:{u(54)};display:flex;align-items:center;justify-content:space-between}}
.nav *{{position:static}}
.nb{{pointer-events:auto;cursor:pointer;width:{u(120)};height:{u(50)};border-radius:{u(12)};background:#fff;color:{INK};
  font:900 {u(28)}/{u(50)} 'Arial Black',sans-serif;text-align:center;box-shadow:0 {u(5)} 0 #ffd23f;transition:transform .1s, background .2s}}
.nb:hover{{background:#fff3b8}} .nb:active{{transform:translateY({u(4)})}}
.nb.off{{opacity:.25;cursor:default;pointer-events:none}}
.nb-next{{background:#ffd23f;box-shadow:0 {u(5)} 0 #c79a12}}
.nb-word{{width:{u(170)};font:900 {u(26)}/{u(50)} {KO}}}
.sc0 .nb-next{{animation:nudge 1.2s ease-in-out infinite}}
.dots{{display:flex;gap:{u(16)};align-items:center}}
.dot{{pointer-events:auto;cursor:pointer;width:{u(22)};height:{u(22)};border-radius:50%;background:#4a4658;transition:transform .15s}}
.dot:hover{{transform:scale(1.3)}}
.dot.on{{background:#ffd23f;transform:scale(1.25)}}
.stage:has(.sw:focus-visible) .dots{{outline:{u(4)} dashed #fff;outline-offset:{u(10)};border-radius:{u(20)}}}

/* ---------- background: pop-art sunburst + halftone, tinted per page ---------- */
.bg{{background:var(--bg)}}
.rays{{left:50%;top:56%;width:240cqw;height:240cqw;margin:-120cqw 0 0 -120cqw;border-radius:50%;
  background:repeating-conic-gradient(var(--ray) 0 7.5deg, transparent 7.5deg 15deg);
  animation:spin 90s linear infinite}}
.dots{{inset:0;background:radial-gradient(circle, rgba(29,26,36,.2) 26%, transparent 29%) 0 0/2.2cqw 2.2cqw;
  -webkit-mask-image:radial-gradient(circle at 50% 55%, transparent 34%, #000 78%);
  mask-image:radial-gradient(circle at 50% 55%, transparent 34%, #000 78%)}}
.nav .dots{{background:none;-webkit-mask-image:none;mask-image:none;inset:auto}}
.sc-kid{{--bg:#a5e0c5;--ray:#8cd2b1;--float:#ffe14d}}
.sc-first{{--bg:#cdbcff;--ray:#bba6f7}}
.sc-teacher{{--bg:#ffc48a;--ray:#ffb06b}}
.sc-omaha{{--bg:#a8d8ff;--ray:#8ec9fa}}
.sc-forever{{--bg:#ffb3bd;--ray:#ff9aa8}}
.sc-crash{{--bg:#8fb6cf;--ray:#7aa3c0}}
.sc-giving{{--bg:#ffe59a;--ray:#ffd866;--float:#ff5d7a}}

/* ---------- lettering ---------- */
.title{{color:#fff;letter-spacing:{u(1)};-webkit-text-stroke:{u(11)} {INK};text-shadow:{u(6)} {u(7)} 0 {TIE};transform:rotate(-1.5deg)}}
.year{{left:{u(26)};top:{u(18)};font-size:{u(92)};line-height:{u(108)};color:#fff;-webkit-text-stroke:{u(12)} {INK};
  text-shadow:{u(6)} {u(7)} 0 {TIE};transform:rotate(-3deg);transform-origin:0 50%;animation:slam .5s .15s cubic-bezier(.3,1.5,.5,1) both}}
.chap{{right:{u(30)};top:{u(34)};height:{u(76)};padding:0 {u(26)};font:900 {u(42)}/{u(76)} {KO};color:{INK};white-space:nowrap;
  background:#fff;border-radius:{u(14)};box-shadow:0 0 0 {u(6)} {INK}, {u(8)} {u(9)} 0 {u(6)} rgba(29,26,36,.85);
  transform:rotate(1.5deg);animation:rise .5s .35s cubic-bezier(.3,1.3,.5,1) both}}
.start{{left:{u(752)};top:{u(190)};width:{u(226)};height:{u(84)};font-size:{u(44)};line-height:{u(84)};text-align:center;
  pointer-events:auto;cursor:pointer;color:{INK};-webkit-text-stroke:0;background:#fff;border-radius:{u(16)};
  box-shadow:0 0 0 {u(6)} {INK}, {u(8)} {u(9)} 0 {u(6)} rgba(29,26,36,.85);transform:rotate(3deg);animation:throb .8s ease-in-out infinite alternate}}
.start:hover{{background:#fff3b8}}

/* ---------- backdrop pieces ---------- */
.floater{{top:100%;color:var(--float);-webkit-text-stroke:{u(7)} {INK};opacity:.9;animation:floatup 8s linear infinite}}
.panel{{background:{PAPER};border-radius:{u(10)};overflow:hidden;
  box-shadow:0 0 0 {u(6)} {INK}, {u(12)} {u(12)} 0 {u(6)} rgba(29,26,36,.85)}}
.panel-hd{{background:{INK};color:#fff;font-family:'Arial Black',Impact,sans-serif;font-weight:900;letter-spacing:{u(2)}}}
.series{{animation:draw 5s ease-in-out infinite}}
.series-first{{animation:draw-once 6.5s linear infinite}}
.flag{{font-family:'Arial Black',sans-serif;font-weight:900;opacity:0;animation:flag 6.5s linear infinite}}
.flag-moon{{animation-name:flag-late}}
.tape-row{{font-family:'DejaVu Sans Mono','SF Mono',Menlo,Consolas,monospace;font-weight:700;opacity:0;
  animation:rise .4s cubic-bezier(.3,1.3,.5,1) both}}
.tape-row b{{position:static;font-size:1.2em}}
.popper{{opacity:0;animation:pop-up 2.6s ease-out infinite}}
.bobber{{animation:bobble 3.2s ease-in-out infinite alternate}}
.chalk{{font-family:{CHALK};font-weight:700;color:#f4f1e4;clip-path:inset(0 100% 0 0);animation:write .6s ease-out both}}
.stamp{{animation:stamp .45s 2.9s cubic-bezier(.3,1.4,.5,1) both}}
.puff{{width:{u(40)};height:{u(40)};border-radius:50%;background:#fff;{ol(4)};opacity:0;animation:smoke 3.3s ease-out infinite}}
.burst{{animation:pop .5s 1s cubic-bezier(.3,1.7,.5,1) both, pulse .9s 1.5s ease-in-out infinite alternate}}
.heart{{animation:beat 1.1s ease-in-out infinite}}
.ball{{animation:roll 4.6s cubic-bezier(.5,0,.9,.6) infinite}}
.gift-tilt{{transform:rotate(-6deg)}}

/* ---------- the five ages of one drawing ---------- */
.kid{{--hair:#a56a3a;--hair-sh:#84512a;--brow:#8a5630;--brow-s:.5;--wr:0;--suit:#e8583f;--cuff:#e8583f}}
.young{{--hair:#6a4426;--hair-sh:#50321b;--brow:#5a3a22;--brow-s:.5;--wr:0;--suit:#7a6a58;--suit-lt:#93826d}}
.adult{{--hair:#5d4631;--hair-sh:#463323;--brow:#56402d;--brow-s:.66;--wr:.3;--suit:#566178;--suit-lt:#6c7993}}
.mid{{--hair:#b9b7b0;--hair-sh:#92908a;--brow:#c9c7c0;--brow-s:.86;--wr:.65}}
.wrk{{opacity:var(--wr)}}
.fringe{{display:none}}
.kid .fringe,.young .fringe,.adult .fringe{{display:block}}
.kid .specs,.kid .suit-only{{display:none}}
.kid .eye{{transform:scale(1.28)}}
.kid .blush{{opacity:.62}}
.kid .fig{{transform:scale(.82);transform-origin:50% 100%}}
.young .fig{{transform:scale(.95);transform-origin:50% 100%}}

/* ---------- acting: idle ---------- */
.face-fill>i{{pointer-events:auto}}
.mir .lens{{transform:scaleX(-1)}}
.head{{animation:bob 7s ease-in-out infinite alternate}}
.body{{transform-origin:50% 100%;animation:breathe 3.6s ease-in-out infinite alternate}}
.lid{{animation:blink 5.2s infinite}}
.par{{transform:translate(calc(var(--px) * var(--k) * 1cqw), calc(var(--py) * var(--k) * .55cqw));
  transition:transform .3s cubic-bezier(.2,.7,.3,1)}}
.par-back{{--k:-.7}} .par-top{{--k:.35}} .par-brow{{--k:.7}} .par-front{{--k:1.05}} .par-nose{{--k:.75}}
.pupil{{transform:translate(calc(var(--dir,1) * var(--px) * .72cqw), calc(var(--py) * .5cqw));
  transition:transform .22s ease-out}}
.brow{{animation:brow 6.5s ease-in-out infinite}}
.mir .brow{{animation-delay:.12s}}
.arm-l{{--tilt:-7deg;animation:thumb 2.6s ease-in-out infinite alternate}}
.arm-r{{--tilt:5deg;animation:cheers 5s ease-in-out infinite}}
.eye-happy{{opacity:0}}
.mouth{{transition:height .16s ease-out, width .2s, left .2s, border-radius .16s}}
.teeth,.tongue{{transition:all .16s ease-out}}
.ha{{color:#fff;-webkit-text-stroke:{u(8)} {INK};text-shadow:{u(4)} {u(5)} 0 {TIE};opacity:0;transform:scale(0) rotate(var(--r))}}

/* ---------- acting: per-page moods ---------- */
.x-wow .mouth{{animation:wow-mouth 6.5s linear infinite}}
.x-wow .teeth{{animation:wow-teeth 6.5s linear infinite}}
.x-wow .brow{{animation:wow-brow 6.5s linear infinite}}
.x-crash .brow,.x-cheer .brow{{animation:none;transform:translateY({u(-12)}) rotate(-4deg)}}
.x-crash .mouth,.x-cheer .mouth{{width:{u(184)};left:{u(138)};height:{u(54)}}}
.x-crash .arm-l,.x-cheer .arm-l{{animation:thumb-big .5s ease-in-out infinite alternate}}

/* ---------- acting: laughing (hover his face) ---------- */
{LAUGH} .head{{animation:laugh-head .34s ease-in-out infinite alternate}}
{LAUGH} .body{{animation:laugh-body .17s ease-in-out infinite alternate}}
{LAUGH} .arm-l,{LAUGH} .arm-r{{animation:laugh-arm .17s ease-in-out infinite alternate}}
{LAUGH} .mouth{{animation:none;width:{u(168)};left:{u(146)};height:{u(116)};border-radius:10% 10% 50% 50% / 10% 10% 90% 90%}}
{LAUGH} .teeth{{animation:none;height:{u(42)}}}
{LAUGH} .tongue{{bottom:{u(-10)}}}
{LAUGH} .eyeball{{opacity:0}}
{LAUGH} .eye-happy{{opacity:1}}
{LAUGH} .brow{{animation:none;transform:translateY({u(-14)}) rotate(-6deg)}}
{LAUGH} .chin{{transform:translateY({u(14)})}}
{LAUGH} .ha{{animation:ha .8s cubic-bezier(.3,1.6,.5,1) infinite}}
{LAUGH} .ha1{{animation-delay:.11s}} {LAUGH} .ha2{{animation-delay:.22s}} {LAUGH} .ha3{{animation-delay:.33s}}

/* ---------- pointer present: stop wandering, follow the cursor instead ---------- */
{POINTER}{{animation:none}}

@keyframes iris{{from{{clip-path:circle(0 at 50% 45%)}} to{{clip-path:circle(75% at 50% 45%)}}}}
@keyframes rise{{from{{opacity:0;translate:0 {u(26)}}} to{{opacity:1;translate:0 0}}}}
@keyframes slam{{from{{opacity:0;scale:2.2}} to{{opacity:1;scale:1}}}}
@keyframes throb{{to{{transform:rotate(3deg) scale(1.07)}}}}
@keyframes nudge{{50%{{transform:translateX({u(8)})}}}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes floatup{{
  from{{transform:translateY(0) rotate(calc(var(--sway) * -1))}}
  to{{transform:translateY(-125cqw) rotate(var(--sway))}}}}
@keyframes draw{{
  0%{{clip-path:inset(0 100% 0 0)}} 55%,90%{{clip-path:inset(0 0 0 0);opacity:1}} 100%{{clip-path:inset(0 0 0 0);opacity:0}}}}
@keyframes draw-once{{
  0%,4%{{clip-path:inset(0 100% 0 0)}} 34%,40%{{clip-path:inset(0 60% 0 0)}} 62%,94%{{clip-path:inset(0 0 0 0);opacity:1}}
  100%{{clip-path:inset(0 0 0 0);opacity:0}}}}
@keyframes flag{{0%,33%{{opacity:0;scale:.3}} 37%,94%{{opacity:1;scale:1}} 100%{{opacity:0}}}}
@keyframes flag-late{{0%,60%{{opacity:0;scale:.3}} 64%,94%{{opacity:1;scale:1}} 100%{{opacity:0}}}}
@keyframes wow-mouth{{
  0%,58%,97%,100%{{width:{u(168)};left:{u(146)};height:{u(46)}}}
  63%,93%{{width:{u(70)};left:{u(195)};height:{u(76)};border-radius:50%}}}}
@keyframes wow-teeth{{0%,58%,97%,100%{{transform:none}} 63%,93%{{transform:translateY(-100%)}}}}
@keyframes wow-brow{{0%,58%,97%,100%{{transform:none}} 63%,93%{{transform:translateY({u(-16)}) rotate(-7deg)}}}}
@keyframes pop-up{{
  0%{{opacity:0;transform:translateY({u(30)}) scale(.4) rotate(-8deg)}}
  25%,60%{{opacity:1;transform:translateY(0) scale(1) rotate(-8deg)}}
  100%{{opacity:0;transform:translateY({u(-70)}) scale(1.1) rotate(-8deg)}}}}
@keyframes bobble{{from{{transform:rotate(-2deg)}} to{{transform:rotate(3deg) translateY({u(-8)})}}}}
@keyframes write{{to{{clip-path:inset(0 0 0 0)}}}}
@keyframes stamp{{from{{opacity:0;transform:scale(2.6) rotate(8deg)}} to{{opacity:.92;transform:scale(1) rotate(-14deg)}}}}
@keyframes smoke{{
  0%{{opacity:0;transform:scale(.4)}} 15%{{opacity:.95}}
  100%{{opacity:0;transform:translate({u(40)},{u(-84)}) scale(1.5)}}}}
@keyframes pop{{from{{transform:scale(0) rotate(-40deg)}} to{{transform:scale(1) rotate(8deg)}}}}
@keyframes pulse{{from{{transform:scale(1) rotate(8deg)}} to{{transform:scale(1.1) rotate(3deg)}}}}
@keyframes beat{{0%,40%,100%{{transform:scale(1)}} 15%{{transform:scale(1.14)}} 28%{{transform:scale(1.04)}}}}
@keyframes roll{{
  0%{{transform:translate(0,0) scale(.45) rotate(0)}}
  88%{{transform:translate({u(158)},{u(62)}) scale(2.1) rotate(900deg);opacity:1}}
  100%{{transform:translate({u(182)},{u(74)}) scale(2.3) rotate(1000deg);opacity:0}}}}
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
  .stage,.stage *{{animation:none!important;transition:none!important}}
  .chalk{{clip-path:none}} .flag,.tape-row,.popper,.stamp{{opacity:1}}
}}
"""


def main() -> None:
    scene = build()
    generated = "\n".join(f"{sel}{{{decls}}}" for sel, decls in RULES.items())
    css = BASE_CSS.strip() + "\n\n/* ---------- generated geometry ---------- */\n" + generated
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Oracle of Omaha — CSS 만화</title>
<!-- Generated by build.py. Pure HTML + CSS: no JavaScript, no SVG, no images. -->
<style>
{css}
</style>
</head>
<body>
<main class="stage" aria-label="워런 버핏의 일생을 다룬 아홉 장짜리 CSS 만화">
{scene}
</main>
</body>
</html>
"""
    out = Path(__file__).with_name("index.html")
    out.write_text(html, encoding="utf-8")
    n_el = sum(html.count(t) for t in ("<div", "<i ", "<b>", "<label", "<section"))
    print(f"wrote {out.name}: {len(html) / 1024:.1f} KB, ~{n_el} elements, {len(RULES)} generated rules, {len(SCENES)} pages")


if __name__ == "__main__":
    main()

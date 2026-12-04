"""toon.py -- the drawing kit shared by the film: a tiny CSS scene DSL plus the
parametric Buffett caricature (head, bust, hands, props) and a few backdrop pieces.

Lifted from ../css-buffett-story/build.py; nothing here knows about time.
"""
from __future__ import annotations

import math
import random

random.seed(1930)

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


GRID = 1000  # design units across the stage width; the film sets this to 1600


def u(v: float) -> str:
    """Design units -> container-relative length (GRID units == stage width)."""
    return f"{round(v / GRID * 100, 3):g}cqw"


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

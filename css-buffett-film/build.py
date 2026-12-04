#!/usr/bin/env python3
"""The Oracle of Omaha -- a 75-second animated short in pure HTML + CSS.

    python3 build.py          # writes index.html next to this file

Unlike the click-through comic (../css-buffett-story), this is staged like a
film: fifteen shots, each framed differently (wide pan, insert, over-the-
shoulder, extreme close-up, push-in, tracking shot, pull-back reveal ...),
cut together on one timeline. The page has no JavaScript, SVG or images.

How a film is made out of CSS:
  * ONE clock  : every timed property is a `track()` -- a @keyframes rule whose
                 duration is the whole film (T seconds), looping forever. All
                 tracks therefore stay frame-locked, and pausing is one rule.
  * cuts       : a shot is a layer whose `visibility` track is on only during
                 its slot (step-end timing = hard cut).
  * camera     : each shot's world sits in a `.cam` element; pans, zooms and
                 tilts are transform tracks on it, shakes on a wrapper.
  * lenses     : depth of field is `filter:blur()` on fore/background planes.
  * acting     : gaze is two registered custom properties (--px/--py) that
                 tracks animate; expressions are tracks on mouth/brows/lids.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import toon  # noqa: E402
from toon import (BLUSH, CAN, CHALK, GREEN, INK, KO, RED, SKIN, SUIT, TIE,  # noqa: E402
                  arc, blob, el, geom, ol, poly, rule, text)

toon.GRID = 1600  # the film frame is 1600 x 900 design units
u = toon.u
random.seed(1965)

T = 75.0  # running time in seconds

# ----------------------------------------------------------------------------
# timeline engine
# ----------------------------------------------------------------------------
KEYFRAMES: list[str] = []
TRACKS: dict[str, list[str]] = {}


def track(sel: str, keys, ease: str = "ease-in-out") -> None:
    """Animate `sel` on the film clock. keys = [(seconds, "decls"[, easing]), ...].

    The value holds before the first key and after the last one. `easing`
    shapes the segment that STARTS at that key.
    """
    frames = sorted(((k[0], k[1], k[2] if len(k) > 2 else ease) for k in keys), key=lambda f: f[0])
    if frames[0][0] > 0:
        frames.insert(0, (0, frames[0][1], "linear"))
    if frames[-1][0] < T:
        frames.append((T, frames[-1][1], "linear"))
    name = f"k{len(KEYFRAMES)}"
    body = "".join(f"{t / T * 100:.3f}%{{{d};animation-timing-function:{e}}}" for t, d, e in frames)
    KEYFRAMES.append(f"@keyframes {name}{{{body}}}")
    TRACKS.setdefault(sel, []).append(name)


def pulse(sel, a, b, on, off, fade=0.25, ease="ease-out"):
    """`off` -> `on` at a, back to `off` at b."""
    track(sel, [(a - fade, off), (a, on), (b, on), (b + fade, off)], ease)


def pop(sel, t, rot=0, dur=0.32):
    """Comic 'slam in' with overshoot, then stay."""
    track(sel, [(t - 0.01, f"opacity:0;transform:scale(2.6) rotate({rot + 14}deg)", "cubic-bezier(.3,1.5,.5,1)"),
                (t + dur, f"opacity:1;transform:scale(1) rotate({rot}deg)")])


def view(wx, wy, z=1.0, sx=800, sy=450) -> str:
    """Camera transform that puts world point (wx, wy) at screen point (sx, sy) at zoom z."""
    return f"transform:translate({u(sx - wx * z)},{u(sy - wy * z)}) scale({z:.4g})"


def shake(i, t, dur, amp=10):
    keys, n = [], max(2, int(dur / 0.05))
    for k in range(n):
        f = 1 - k / n
        keys.append((t + k * 0.05, f"transform:translate({u(random.uniform(-amp, amp) * f)},{u(random.uniform(-amp, amp) * f)})"))
    keys.append((t + dur, "transform:translate(0,0)"))
    track(f".s{i}>.shk", [(t - 0.01, "transform:translate(0,0)")] + keys, "linear")


SUBS: list[str] = []


def sub(a, b, line):
    n = len(SUBS)
    SUBS.append(f'<p class="sub sub{n}">{line}</p>')
    pulse(f".sub{n}", a, b, "opacity:1;transform:translateY(0)", f"opacity:0;transform:translateY({u(10)})", 0.2)


SLUGS: list[str] = []


def slug(a, b, line):
    n = len(SLUGS)
    SLUGS.append(f'<div class="slug slug{n}">{line}</div>')
    pulse(f".slug{n}", a, b, "clip-path:inset(0 0 0 0)", "clip-path:inset(0 100% 0 0)", 0.45)


def shot(i, a, b, world, fixed="") -> str:
    keys = [(a, "visibility:visible", "step-end"), (b, "visibility:hidden", "step-end")]
    if a > 0:
        keys.insert(0, (0, "visibility:hidden", "step-end"))
    track(f".s{i}", keys)
    return f'<div class="shot s{i}"><div class="L shk"><div class="L cam">{world}</div>{fixed}</div></div>'


# ----------------------------------------------------------------------------
# drawing helpers on top of toon
# ----------------------------------------------------------------------------
def actor(cls, html, x, y, s, w, h, extra="", css=""):
    """Place a drawing at (x, y) scaled by s. Tracks may animate `.cls`
    freely: the scale lives on an inner element."""
    inner = el(f"{cls}-s", 0, 0, w, h, f"transform:scale({s});transform-origin:0 0", html, extra=extra)
    return el(cls, x, y, round(w * s, 1), round(h * s, 1), css, inner)


def head_html() -> str:
    toon.figure("can")
    return toon.PARTS["head"]


def offset_polygon(pts, thick):
    """Turn a polyline into the outline polygon of a stroke `thick` units wide."""
    half, n = thick / 2, len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        ax, ay = (x - pts[i - 1][0], y - pts[i - 1][1]) if i else (pts[1][0] - x, pts[1][1] - y)
        bx, by = (pts[i + 1][0] - x, pts[i + 1][1] - y) if i < n - 1 else (ax, ay)
        la, lb = math.hypot(ax, ay) or 1, math.hypot(bx, by) or 1
        dx, dy = ax / la + bx / lb, ay / la + by / lb
        dl = math.hypot(dx, dy) or 1
        nx, ny = -dy / dl, dx / dl
        k = half / max(0.45, nx * (-ay / la) + ny * (ax / la))  # miter
        left.append((x + nx * k, y + ny * k))
        right.append((x - nx * k, y - ny * k))
    return left + right[::-1]


def polyline(cls, pts, thick, fill, t=0, css=""):
    """Stroke a polyline. The ink outline is a second, fatter stroke underneath
    (not a drop-shadow filter), so revealing it with an animated clip stays cheap."""
    ink = poly(f"{cls}-ink", offset_polygon(pts, thick + 2 * t), INK, 0, css) if t else ""
    return ink + poly(cls, offset_polygon(pts, thick), fill, 0, css)


def inflate(pts, d):
    """Push a convex polygon's corners outwards from its centroid by about d units."""
    cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
    out = []
    for x, y in pts:
        r = math.hypot(x - cx, y - cy) or 1
        out.append((x + (x - cx) / r * d, y + (y - cy) / r * d))
    return out


def stars(cls, n, w, h, color="#fff"):
    dots = ",".join(f"{u(random.uniform(0, w))} {u(random.uniform(0, h))} 0 {u(random.choice([1, 1.5, 2.5]))} {color}" for _ in range(n))
    return el(cls, 0, 0, 2, 2, f"border-radius:50%;box-shadow:{dots}")


def fullbody() -> str:
    """Whole figure for wide shots (local grid 300 x 540): the same head on a small body."""
    limb = f"background:{SUIT};{ol(5)};border-radius:{u(19)};transform-origin:50% 14%"
    hand = el("fb-hand", 1, 92, 36, 36, f"border-radius:50%;background:{SKIN};{ol(4)}")
    leg = f"background:var(--pants);{ol(5)};border-radius:{u(10)};transform-origin:50% 8%"
    shoe = el("fb-shoe", -4, 84, 60, 28, f"background:#2a2530;{ol(4)};border-radius:{u(14)} {u(16)} {u(6)} {u(6)}")
    b = el("fb-arm-l", 70, 296, 38, 118, limb, hand)
    b += el("fb-leg-b", 110, 408, 40, 106, leg, shoe)
    b += el("fb-leg-f", 152, 408, 40, 106, leg, shoe)
    shirt = el("fb-shirt", 34, 0, 50, 64, "background:#fff;clip-path:polygon(0 0,100% 0,50% 100%)", extra="suit-only")
    shirt += el("fb-tie", 52, 6, 14, 66, f"background:{TIE};clip-path:polygon(0 0,100% 0,80% 78%,50% 100%,20% 78%)", extra="suit-only")
    b += el("fb-torso", 92, 284, 118, 146, f"background:{SUIT};{ol(5)};border-radius:34% 34% 22% 22%;overflow:hidden", shirt)
    b += el("fb-head", 21, 0, 460, 560, "transform:scale(.56);transform-origin:0 0", head_html())
    b += el("fb-arm-r", 194, 296, 38, 118, limb, hand)
    return f'<div class="L fb">{b}</div>'


def backhead(hair, shirt) -> str:
    """Someone seen from behind (local 240 x 340): for over-the-shoulder framing."""
    k = el("bh-ear-l", 4, 96, 44, 70, f"border-radius:50%;background:{SKIN};{ol(5)}")
    k += el("bh-ear-r", 192, 96, 44, 70, f"border-radius:50%;background:{SKIN};{ol(5)}")
    k += el("bh-neck", 88, 160, 64, 70, f"background:{toon.SKIN_SH};{ol(5)}")
    k += el("bh-sh", -30, 208, 300, 190, f"background:var(--shirt);{ol(6)};border-radius:42% 42% 0 0 / 60% 60% 0 0")
    k += el("bh-hair", 22, 0, 196, 200, f"background:var(--hairc);{ol(6)};border-radius:50% 50% 46% 46% / 54% 54% 46% 46%")
    k += arc("bh-swirl", 70, 40, 100, 80, "top", 5, "rgba(0,0,0,.25)", -20)
    return f'<div class="L" style="--hairc:{hair};--shirt:{shirt}">{k}</div>'


def laugh(prefix, a, b):
    base = f"height:{u(46)};border-radius:12% 12% 50% 50% / 18% 18% 82% 82%"
    wide = f"height:{u(116)};border-radius:10% 10% 50% 50% / 10% 10% 90% 90%"
    pulse(f"{prefix} .mouth", a, b, wide, base, 0.15)
    pulse(f"{prefix} .tongue", a, b, f"bottom:{u(-10)}", f"bottom:{u(-60)}", 0.15)
    pulse(f"{prefix} .eyeball", a, b, "opacity:0", "opacity:1", 0.08)
    pulse(f"{prefix} .eye-happy", a, b, "opacity:1", "opacity:0", 0.08)
    keys, t, k = [(a - 0.1, "transform:rotate(0)")], a, 0
    while t < b:
        keys.append((t, f"transform:rotate({-6 if k % 2 else -2}deg) translateY({u(-10 if k % 2 else 6)})"))
        t, k = t + 0.17, k + 1
    keys.append((b + 0.2, "transform:rotate(0)"))
    track(f"{prefix} .head", keys)


def wow(prefix, a, b):
    base = f"width:{u(168)};left:{u(146)};height:{u(46)};border-radius:12% 12% 50% 50% / 18% 18% 82% 82%"
    pulse(f"{prefix} .mouth", a, b, f"width:{u(70)};left:{u(195)};height:{u(76)};border-radius:50%", base, 0.14)
    pulse(f"{prefix} .teeth", a, b, "transform:translateY(-100%)", "transform:none", 0.14)
    pulse(f"{prefix} .brow", a, b, f"transform:translateY({u(-18)}) rotate(-7deg)", "transform:none", 0.14)


# ----------------------------------------------------------------------------
# the shots
# ----------------------------------------------------------------------------
def s1_street(i, a, b):
    """WIDE, side-scrolling pan: six-year-old Warren hauls a wagon of cola down the street."""
    w = el("s1-sky", 0, 0, 1600, 900, "background:linear-gradient(#7cc8ff,#dff3ff 72%)")
    w += el("s1-rays", 1205, -5, 300, 300, "border-radius:50%;opacity:.8;animation:spin 40s linear infinite;"
            "background:repeating-conic-gradient(#ffe9a0 0 10deg,transparent 10deg 20deg)")
    w += el("s1-sun", 1280, 70, 150, 150, f"border-radius:50%;background:#ffd23f;{ol(6)}")
    cloud = blob("cloud", [(0, 40, 150, 80, "50%"), (60, 0, 150, 110, "50%"), (150, 36, 150, 84, "50%")], "#fff", t=6)
    for n, (x, y, s) in enumerate([(110, 70, 1.0), (640, 34, 0.7), (960, 150, 0.85)]):
        w += actor(f"s1-cloud{n}", cloud, x, y, s, 300, 120)
        track(f".s1-cloud{n}", [(a, "transform:translateX(0)"), (b, f"transform:translateX({u(-70 - n * 40)})")], "linear")
    w += el("s1-hill", -200, 450, 2200, 600, f"border-radius:50%;background:#8fcf7a;{ol(6)}")

    far = ""
    for n in range(7):
        far += actor(f"s1-house{n}", toon.house(), 60 + n * 440 - 24, 146, 1.2, 230, 250,
                     css=f"filter:hue-rotate({[0, 150, 40, 200, 320, 90, 250][n]}deg)")
    w += el("s1-far", 0, 0, 3400, 900, "", far)
    track(".s1-far", [(a, "transform:translateX(0)"), (b, f"transform:translateX({u(-430)})")], "linear")

    tree = el("tree-trunk", 78, 150, 44, 130, f"background:#8a5527;{ol(5)}")
    tree += blob("tree-top", [(0, 40, 130, 130, "50%"), (60, 0, 140, 150, "50%"), (30, 70, 150, 120, "50%")], "#3fa565", t=6)
    mid = "".join(actor(f"s1-tree{n}", tree, 150 + n * 640, 300, 1.25, 200, 280) for n in range(5))
    mid += el("s1-rail1", 0, 588, 4300, 14, f"background:#fff;{ol(4)}")
    mid += el("s1-rail2", 0, 622, 4300, 14, f"background:#fff;{ol(4)}")
    mid += el("s1-fence", 0, 562, 4300, 96, f"""
        background:repeating-linear-gradient(90deg,{INK} 0 {u(5)},#fff {u(5)} {u(37)},{INK} {u(37)} {u(42)},transparent {u(42)} {u(58)});
        clip-path:polygon(0 12%,100% 12%,100% 100%,0 100%)""")
    w += el("s1-mid", 0, 0, 4300, 900, "", mid)
    track(".s1-mid", [(a, "transform:translateX(0)"), (b, f"transform:translateX({u(-1050)})")], "linear")

    w += el("s1-grass", 0, 640, 1600, 40, f"background:#6dbb5c;border-top:{u(6)} solid {INK}")
    w += el("s1-walk", 0, 676, 1600, 340, f"""
        border-top:{u(6)} solid {INK};
        background:repeating-linear-gradient(90deg,#eadfcd 0 {u(232)},#b9ad98 {u(232)} {u(240)})""")
    track(".s1-walk", [(a, "background-position-x:0"), (b, f"background-position-x:{u(-1680)}")], "linear")

    wg = ""
    for n in range(5):
        bt = el("wb-neck", 9, -8, 12, 26, f"background:#5a2c18;{ol(4)}")
        bt += el("wb-cap", 6, -14, 18, 9, f"background:#d9dde2;{ol(3)}")
        bt += el("wb-body", 0, 12, 30, 60, f"background:#5a2c18;{ol(4)};border-radius:{u(9)} {u(9)} 0 0")
        wg += el(f"wb{n}", 22 + n * 43, 0, 30, 70, f"transform:rotate({[-6, 3, -2, 5, -4][n]}deg)", bt)
    wg += el("wg-box", 0, 60, 250, 86, f"background:{RED};{ol(6)};border-radius:{u(12)}",
             text("wg-label", 0, 14, 250, 56, 40, "COLA 5¢", "color:#fff;-webkit-text-stroke:0", extra="comic"))
    wheel = el("wg-hub", 22, 22, 20, 20, "border-radius:50%;background:#d9dde2") + el("wg-spoke", 29, 4, 6, 56, "background:#d9dde2")
    wg += el("wg-wheel1", 26, 122, 64, 64, f"border-radius:50%;background:#2a2530;{ol(5)};animation:spin .7s linear infinite", wheel)
    wg += el("wg-wheel2", 160, 122, 64, 64, f"border-radius:50%;background:#2a2530;{ol(5)};animation:spin .7s linear infinite", wheel)
    wg += el("wg-handle", 246, 78, 112, 11, f"background:#2a2530;border-radius:{u(6)};transform-origin:0 50%;transform:rotate(-6deg)")
    w += el("s1-wagon", 262, 628, 380, 200, "animation:jiggle .35s ease-in-out infinite alternate", wg)
    w += actor("s1-kid", fullbody(), 580, 316, 1.0, 300, 540, extra="kid walk pull")

    track(".s1>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(820, 520, 1.12))], "linear")
    slug(a + 0.5, a + 4.2, "OMAHA, NEBRASKA · 1936")
    sub(a + 0.9, b - 0.3, "1936년 오마하. 여섯 살 워런은 수레에 콜라를 싣고 동네를 돌았다.")
    return shot(i, a, b, w)


def s2_jar(i, a, b):
    """INSERT: nickels drop into a jar; the kid peeks over the table edge, eyes following each coin."""
    w = el("s2-bg", -100, -100, 1800, 1100, f"""
        filter:blur({u(7)});background:
          repeating-linear-gradient(90deg,#c9463a 0 {u(70)},#e8b04a {u(70)} {u(130)},#3f7fb5 {u(130)} {u(210)},#7a4a2a {u(210)} {u(240)}) 0 {u(180)}/100% {u(150)} no-repeat,
          repeating-linear-gradient(90deg,#3f8f5f 0 {u(90)},#d9d0c0 {u(90)} {u(170)},#b5523c {u(170)} {u(260)},#7a4a2a {u(260)} {u(300)}) 0 {u(430)}/100% {u(150)} no-repeat,
          linear-gradient(#8a5a36,#5c3519)""")
    w += actor("s2-kid", head_html(), 96, 150, 1.52, 460, 560, extra="kid")
    w += el("s2-table", -100, 640, 1800, 360, f"background:linear-gradient(#c98a52,#a3683a);border-top:{u(8)} solid {INK};box-shadow:inset 0 {u(14)} 0 #e0a66e")
    for side, x0 in enumerate([150, 600]):
        for n in range(4):
            w += el(f"s2-fing{side}{n}", x0 + n * 40, 606, 38, 74, f"background:{SKIN};{ol(5)};border-radius:{u(19)}")
    w += el("s2-jar-back", 930, 300, 340, 360, "background:rgba(205,238,255,.5);border-radius:14% / 12%")
    rest = [(952, 572), (1042, 580), (1132, 572), (1178, 566), (996, 500), (1088, 506)]
    lands = [a + 0.7 + n * 0.55 for n in range(6)]
    for n, ((cx, cy), tl) in enumerate(zip(rest, lands)):
        w += el(f"s2-coin{n}", cx, cy, 86, 86, f"border-radius:50%;background:#e9c33d;{ol(5)};box-shadow:0 0 0 {u(5)} {INK},inset 0 0 0 {u(7)} #c79a12",
                text("s2-coin-t", 0, 0, 86, 86, 34, "5¢", f"color:#7a5a08;font-family:Georgia,serif;font-weight:900"))
        track(f".s2-coin{n}", [(tl - 0.5, f"transform:translateY({u(-760)})", "cubic-bezier(.5,0,1,.6)"),
                               (tl, "transform:translateY(0)", "ease-out"),
                               (tl + 0.12, f"transform:translateY({u(-30)})", "ease-in"),
                               (tl + 0.24, "transform:translateY(0)")])
    w += el("s2-jar", 930, 300, 340, 360, f"border-radius:14% / 12%;{ol(8)};background:linear-gradient(100deg,transparent 8%,rgba(255,255,255,.55) 9% 15%,transparent 16%)")
    w += el("s2-jar-neck", 968, 250, 264, 64, f"border-radius:{u(20)};{ol(8)};background:rgba(205,238,255,.6)")
    rows = "".join(text(f"s2-n{n}", 0, n * 120, 300, 120, 104, f"{n * 5}¢", "color:#ffe14d", extra="comic") for n in range(7))
    w += el("s2-count", 1290, 96, 300, 120, "overflow:hidden", el("s2-strip", 0, 0, 300, 840, "", rows))
    keys = [(a, "transform:translateY(0)")]
    for n, tl in enumerate(lands):
        keys += [(tl - 0.02, f"transform:translateY({u(-n * 120)})", "cubic-bezier(.3,1.6,.5,1)"),
                 (tl + 0.22, f"transform:translateY({u(-(n + 1) * 120)})", "linear")]
    track(".s2-strip", keys)
    w += el("s2-clink", 1050, 150, 110, 110, f"background:#fff;clip-path:polygon({toon.star(8, 40)})")
    keys = [(a, "transform:scale(0)")]
    for tl in lands:
        keys += [(tl - 0.02, "transform:scale(0)"), (tl + 0.07, "transform:scale(1.2) rotate(20deg)"), (tl + 0.22, "transform:scale(0) rotate(40deg)")]
    track(".s2-clink", keys, "ease-out")
    gaze = [(a, "--px:.9;--py:-.2")]
    for tl in lands:
        gaze += [(tl - 0.42, "--px:.9;--py:-1"), (tl + 0.05, "--px:.95;--py:.35")]
    track(".s2-kid", gaze, "ease-in")
    pulse(".s2 .brow", lands[3], b, f"transform:translateY({u(-14)}) rotate(-5deg)", "transform:none", 0.2)
    track(".s2>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(860, 470, 1.13))], "linear")
    sub(a + 0.3, b - 0.25, "여섯 병 한 묶음에 25센트, 한 병에 5센트. 한 묶음을 다 팔면 5센트가 남았다.")
    return shot(i, a, b, w)


def s3_board(i, a, b):
    """OVER-THE-SHOULDER + TILT UP: the quote board, age eleven. He sells at $40; the line keeps climbing."""
    w = el("s3-wall", 0, 0, 1600, 1500, f"""background:
        radial-gradient(ellipse at 30% 60%,rgba(255,255,255,.08),transparent 50%),
        radial-gradient(ellipse at 80% 20%,rgba(255,255,255,.07),transparent 45%),#24543f""")
    letters = "ABCDEFGHIKLMNOPRSTUW"
    for side, x0 in enumerate([40, 1356]):
        cells = "".join(f'<span>{"".join(random.choice(letters) for _ in range(3))} {random.randint(4, 180)}</span>' for _ in range(34))
        w += el(f"s3-quotes{side}", x0, 40, 420 if side == 0 else 210, 1420, "", cells, extra="s3-quotes")
    w += el("s3-frame", 486, 60, 850, 1380, f"border:{u(6)} solid rgba(244,241,228,.7);border-radius:{u(6)};"
            f"background:repeating-linear-gradient(0deg,transparent 0 {u(112)},rgba(244,241,228,.16) {u(112)} {u(115)})")
    w += text("s3-name", 816, 1368, 500, 60, 40, "CITIES SERVICE PFD.", f"font-family:{CHALK};color:#f4f1e4;text-align:right")

    def P(px, py):
        return (486 + px * 8.5, 60 + py * 13.8)

    pts = [P(5, 86), P(12, 89), P(20, 94), P(28, 90), P(36, 85), P(46, 80), P(56, 71), P(66, 58), P(76, 43), P(86, 27), P(95, 9)]
    line = polyline("s3-line", pts, 15, "#fff3c4")
    w += el("s3-reveal", 0, 0, 1600, 1500, "", line)

    def rv(px):
        return f"clip-path:inset(0 {u(1600 - (486 + px * 8.5))} 0 0)"

    t_buy, t_low, t_sell, t_run, t_top = a + 0.6, a + 2.1, a + 3.3, a + 4.2, a + 6.2
    track(".s3-reveal", [(t_buy, rv(5), "ease-in"), (t_low, rv(20), "ease-in-out"), (t_sell, rv(36), "linear"),
                         (t_run, rv(36), "ease-in"), (t_top, rv(96))])
    for n, (label, (px, py), t, color, dy) in enumerate([
            ("$38", (5, 86), t_buy, "#f4f1e4", -92), ("$27", (20, 94), t_low, "#ff8f8f", 24),
            ("$40", (36, 85), t_sell, "#f4f1e4", -96), ("$200", (95, 9), t_top, "#ffe14d", -30)]):
        x, y = P(px, py)
        size = 110 if n == 3 else 64
        w += text(f"s3-tag{n}", x - (330 if n == 3 else 80), y + dy, 300 if n == 3 else 170, 80, size, label,
                  f"font-family:{CHALK};font-weight:700;color:{color}")
        track(f".s3-tag{n}", [(t - 0.05, "opacity:0;transform:scale(.3)", "cubic-bezier(.3,1.6,.5,1)"), (t + 0.25, "opacity:1;transform:scale(1)")])
    sx, sy = P(36, 85)
    w += text("s3-sold", sx - 40, sy + 20, 250, 86, 62, "SOLD", f"color:{RED};border:{u(8)} solid {RED};border-radius:{u(12)};font-family:Georgia,serif;font-weight:900;letter-spacing:.3cqw")
    pop(".s3-sold", t_sell + 0.35, -10)
    track(".s3>.shk>.cam", [(a, "transform:translateY(-37.5cqw)"), (t_run + 0.1, "transform:translateY(-37.5cqw)", "cubic-bezier(.5,0,.3,1)"),
                             (t_top + 0.2, "transform:translateY(0)")])
    shake(i, t_sell + 0.35, 0.3, 8)

    ots = actor("s3-ots", backhead("#a56a3a", "#e8583f"), -70, 400, 2.3, 240, 340, css=f"filter:blur({u(5)});transform-origin:50% 80%")
    track(".s3-ots", [(a, "transform:rotate(2deg)"), (t_low, "transform:rotate(4deg) translateY(1cqw)"), (t_sell, "transform:rotate(1deg)"),
                      (t_run + 0.2, "transform:rotate(1deg)"), (t_top, "transform:rotate(-7deg) translateY(1.4cqw)")])
    slug(a + 0.3, a + 3.6, "1942 · 열한 살, 첫 주식")
    sub(a + 0.3, t_run - 0.3, "열한 살에 첫 주식을 샀다. 38달러에 산 주식이 27달러까지 떨어졌고, 40달러로 오르자마자 팔았다.")
    sub(t_run + 0.2, b - 0.2, "그런데 주가는 곧 200달러를 넘어섰다.")
    return shot(i, a, b, w, ots)


def s4_eyes(i, a, b):
    """EXTREME CLOSE-UP (reverse angle): his eyes as the price runs away."""
    w = el("s4-bg", -200, -200, 2000, 1300, "background:repeating-conic-gradient(from 0deg at 50% 50%,#bba6f7 0 6deg,#cdbcff 6deg 12deg)")
    w += actor("s4-kid", head_html(), 800 - 230 * 3.3, 440 - 276 * 3.3, 3.3, 460, 560, extra="kid")
    w += el("s4-drop", 1250, 330, 46, 46, f"background:#8fd3ff;{ol(5)};border-radius:0 50% 50% 50%;transform-origin:50% 50%")
    track(".s4-drop", [(a + 0.5, f"opacity:0;transform:translateY(0) rotate(45deg)"), (a + 0.8, "opacity:1;transform:translateY(0) rotate(45deg)", "ease-in"),
                       (b, f"opacity:1;transform:translateY({u(260)}) rotate(45deg)")])
    track(".s4-kid", [(a, "--px:0;--py:0"), (a + 0.45, "--px:0;--py:-1"), (a + 1.7, "--px:0;--py:-1"), (b - 0.3, "--px:0;--py:.2")])
    track(".s4 .eye", [(a + 0.3, "transform:scale(1.28)", "cubic-bezier(.3,1.6,.5,1)"), (a + 0.6, "transform:scale(1.7)"),
                       (a + 1.9, "transform:scale(1.7)"), (b - 0.2, "transform:scale(1.3)")])
    track(".s4 .brow", [(a + 0.3, "transform:none"), (a + 0.6, f"transform:translateY({u(-16)}) rotate(-8deg)"),
                        (a + 1.9, f"transform:translateY({u(-16)}) rotate(-8deg)"), (b - 0.2, f"transform:translateY({u(4)}) rotate(6deg)")])
    track(".s4>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(800, 440, 1.16))], "ease-out")
    shake(i, a + 0.35, 0.35, 9)
    sub(a + 0.4, b - 0.2, "그가 주식에서 배운 첫 번째 교훈은, 인내였다.")
    return shot(i, a, b, w)


def s5_class(i, a, b):
    """WIDE from the back of the lecture hall: Columbia, the chalkboard, a professor in silhouette."""
    w = el("s5-wall", -100, -100, 1800, 1100, "background:linear-gradient(#f0dcb4 0 62%,#b98a55 62%)")
    w += el("s5-light", -100, -100, 1800, 1100, "background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.3) 31% 40%,transparent 41% 47%,rgba(255,255,255,.2) 48% 52%,transparent 53%)")
    words = ""
    for n, (word, x, wd) in enumerate([("PRICE", 40, 440), ("≠", 480, 170), ("VALUE", 650, 440)]):
        words += text(f"s5-w{n}", x, 120, wd, 190, 122, word, f"font-family:{CHALK};font-weight:700;color:#f4f1e4")
        ts = a + 0.5 + n * 0.75
        track(f".s5-w{n}", [(ts, "clip-path:inset(0 100% 0 0)", "linear"), (ts + 0.6, "clip-path:inset(0 0 0 0)")])
    words += el("s5-under", 60, 310, 1010, 12, "background:#f4f1e4;border-radius:9cqw")
    track(".s5-under", [(a + 2.8, "clip-path:inset(0 100% 0 0)", "ease-out"), (a + 3.2, "clip-path:inset(0 0 0 0)")])
    words += text("s5-sig", 70, 372, 460, 60, 40, "— Prof. Graham", f"font-family:{CHALK};color:rgba(244,241,228,.75);text-align:left")
    w += el("s5-board", 200, 70, 1160, 520, f"background:#2f6b4f;border:{u(18)} solid #9a6233;border-radius:{u(10)};"
            f"box-shadow:0 0 0 {u(7)} {INK},{u(14)} {u(16)} 0 {u(7)} rgba(29,26,36,.5)", words)
    prof = blob("prof", [(60, 0, 120, 124, "50%"), (20, 116, 210, 470, "38% 38% 8% 8% / 22% 22% 4% 4%")], "#2b3350", t=7)
    prof += el("prof-arm", -150, 150, 240, 34, f"background:#2b3350;{ol(7)};border-radius:{u(17)};transform-origin:100% 50%;animation:tap 1.1s ease-in-out infinite alternate",
               el("prof-stick", -210, 12, 220, 9, "background:#e9d2a8;border-radius:9cqw"))
    w += el("s5-prof", 1290, 230, 250, 600, "", prof)
    w += el("s5-lectern", 1440, 560, 190, 340, f"background:#8a5527;{ol(7)};border-radius:{u(8)} {u(8)} 0 0")

    fg = ""
    for n, (x, hair, shirt, s) in enumerate([(-40, "#2a2530", "#566178", 1.45), (290, "#6a4426", "#7a6a58", 1.5),
                                              (640, "#d9b25f", "#3f7fb5", 1.42), (960, "#3a2a22", "#8f3b2c", 1.5), (1290, "#b5523c", "#41557f", 1.45)]):
        fg += actor(f"s5-st{n}", backhead(hair, shirt), x, 590 + (n % 2) * 24, s, 240, 340)
    fg += el("s5-hand", 560, 600, 60, 220, f"background:#7a6a58;{ol(6)};border-radius:{u(30)}",
             el("s5-fist", -6, -44, 72, 72, f"border-radius:45%;background:{SKIN};{ol(6)}"))
    track(".s5-hand", [(a + 2.9, f"transform:translateY({u(330)})", "cubic-bezier(.3,1.5,.5,1)"), (a + 3.3, "transform:translateY(0)")])
    fixed = el("s5-fg", 0, 0, 1600, 900, f"filter:blur({u(2.5)})", fg)
    track(".s5>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(790, 360, 1.14))], "linear")
    slug(a + 0.3, a + 3.4, "COLUMBIA UNIVERSITY · 1950")
    sub(a + 0.3, b - 0.2, "1950년, 컬럼비아에서 ‘가치투자의 아버지’ 벤저민 그레이엄의 수업을 들었다.")
    return shot(i, a, b, w, fixed)


def s6_student(i, a, b):
    """MEDIUM (reverse): the student gets it."""
    w = el("s6-bg", -100, -100, 1800, 1100, f"filter:blur({u(9)});background:"
           f"radial-gradient(circle at 16% 62%,#566178 0 9%,transparent 9.5%),radial-gradient(circle at 84% 58%,#8f3b2c 0 10%,transparent 10.5%),"
           f"radial-gradient(circle at 8% 30%,#3a2a22 0 6%,transparent 6.5%),radial-gradient(circle at 92% 28%,#d9b25f 0 6%,transparent 6.5%),"
           f"linear-gradient(#f0dcb4 0 55%,#b98a55 55%)")
    w += el("s6-shaft", -100, -100, 1800, 1100, "background:linear-gradient(115deg,transparent 52%,rgba(255,255,255,.35) 53% 62%,transparent 63%)")
    w += actor("s6-me", toon.figure("book"), 335, 16, 0.93, 1000, 1000, extra="young")
    bulb = el("bulb-rays", -50, -50, 240, 240, "border-radius:50%;background:repeating-conic-gradient(#ffe14d 0 8deg,transparent 8deg 30deg);"
              "-webkit-mask-image:radial-gradient(circle,transparent 46%,#000 47% 68%,transparent 69%);mask-image:radial-gradient(circle,transparent 46%,#000 47% 68%,transparent 69%);animation:spin 6s linear infinite")
    bulb += el("bulb-base", 44, 112, 52, 44, f"background:#9aa1a9;{ol(6)};border-radius:0 0 {u(14)} {u(14)}")
    bulb += el("bulb-glass", 0, 0, 140, 126, f"border-radius:50% 50% 46% 46% / 50% 50% 50% 50%;background:#ffe14d;{ol(6)}")
    bulb += arc("bulb-fil", 44, 46, 52, 50, "top", 6, "#c79a12")
    w += el("s6-bulb", 1130, 60, 140, 160, "transform-origin:50% 100%", bulb)
    track(".s6-bulb", [(a + 0.55, "transform:scale(0) rotate(-30deg)", "cubic-bezier(.3,1.7,.5,1)"), (a + 0.95, "transform:scale(1) rotate(8deg)")])
    w += toon.stamp()
    rule(".s6 .stamp", f"left:{u(1150)};top:{u(360)};width:{u(310)};height:{u(280)};font-size:{u(170)};line-height:{u(258)}")
    pop(".s6 .stamp", a + 1.75, -14)
    shake(i, a + 2.05, 0.3, 9)
    track(".s6-me", [(a, "--px:0;--py:.4"), (a + 0.6, "--px:.9;--py:-.9"), (a + 1.6, "--px:.9;--py:-.9"), (a + 2.0, "--px:.7;--py:.3"), (b, "--px:0;--py:0")])
    track(".s6 .head", [(a, "transform:rotate(0)"), (a + 0.7, "transform:rotate(4deg)"), (a + 1.3, f"transform:rotate(-2deg) translateY({u(10)})"),
                        (a + 1.6, "transform:rotate(-2deg)"), (a + 1.9, f"transform:rotate(-2deg) translateY({u(10)})"), (b, "transform:rotate(1deg)")])
    wow(".s6", a + 0.6, a + 1.4)
    track(".s6>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(820, 420, 1.08))], "linear")
    sub(a + 0.2, b - 0.2, "훗날 그는 스승의 가르침을 이렇게 옮겼다. “가격은 내가 내는 것이고, 가치는 내가 얻는 것이다.”")
    return shot(i, a, b, w)


def s7_night(i, a, b):
    """ESTABLISHING + PUSH-IN: the Omaha house at night, one window lit."""
    w = el("s7-sky", -200, -200, 2000, 1300, "background:linear-gradient(#0d1338,#2a3a7a 70%,#4a4f8f)")
    w += stars("s7-stars", 90, 1600, 560)
    w += el("s7-moon", 1180, 80, 150, 150, f"border-radius:50%;background:#ffe9a8;box-shadow:0 0 {u(60)} {u(10)} rgba(255,233,168,.45)",
            el("s7-moon-cut", 44, -20, 150, 150, "border-radius:50%;background:#101742"))
    w += el("s7-hill", -300, 640, 2200, 700, f"border-radius:50%;background:#1f3d33;{ol(6)}")
    tree = blob("ntree", [(40, 0, 130, 200, "50%"), (0, 90, 120, 160, "50%"), (90, 100, 120, 150, "50%")], "#16302a", t=6)
    tree += el("ntree-trunk", 90, 230, 34, 120, f"background:#16302a;{ol(6)}")
    w += actor("s7-tree0", tree, 120, 330, 1.5, 220, 350) + actor("s7-tree1", tree, 1200, 380, 1.3, 220, 350)
    for n in range(3):
        rule(f".s7-puff{n}", f"left:{u(905)};top:{u(250)};animation-delay:{-n * 1.1:.1f}s")
        w += f'<i class="puff s7-puff{n}"></i>'
    w += actor("s7-house", toon.house(), 500 - 52, 232 - 510, 2.6, 230, 250, css="filter:brightness(.62) saturate(.8)")
    w += el("s7-window", 890, 532, 94, 94, f"background:linear-gradient({INK},{INK}) 50% 0/{u(7)} 100% no-repeat,linear-gradient({INK},{INK}) 0 50%/100% {u(7)} no-repeat,#ffd866;"
            f"box-shadow:0 0 0 {u(9)} {INK},0 0 {u(70)} {u(26)} rgba(255,216,102,.55);animation:flicker 2.3s ease-in-out infinite alternate")
    w += el("s7-figure", 912, 566, 44, 60, f"background:{INK};border-radius:50% 50% 0 0 / 60% 60% 0 0;opacity:.75")
    track(".s7>.shk>.cam", [(a, view(800, 450, 1.0), "cubic-bezier(.6,0,.6,1)"), (b, view(937, 579, 3.4))])
    slug(a + 0.3, a + 3.0, "OMAHA · 1958")
    sub(a + 0.3, b - 0.2, "1956년 고향으로 돌아와 투자조합을 열었다. 1958년에 3만 1,500달러를 주고 산 이 집에서 그는 지금도 산다.")
    return shot(i, a, b, w)


def s8_desk(i, a, b):
    """INTERIOR, framed through stacks of paper: reading, reading, reading."""
    w = el("s8-bg", -200, -200, 2000, 1300, "background:radial-gradient(ellipse 60% 70% at 62% 40%,#6b5a4a,#2a2233 70%)")
    w += el("s8-shelf", -200, 120, 2000, 330, f"opacity:.35;filter:blur({u(4)});background:"
            f"repeating-linear-gradient(90deg,#b5523c 0 {u(34)},#3f7fb5 {u(34)} {u(60)},#e8b04a {u(60)} {u(100)},#3f8f5f {u(100)} {u(128)},#2a2233 {u(128)} {u(140)})")
    w += actor("s8-me", toon.figure("cert"), 335, 30, 0.93, 1000, 1000, extra="adult")
    w += el("s8-cone", 520, 250, 900, 700, "background:linear-gradient(rgba(255,226,140,.42),rgba(255,226,140,.06));clip-path:polygon(72% 0,92% 0,100% 100%,0 100%);mix-blend-mode:screen")
    w += el("s8-desk", -200, 770, 2000, 300, f"background:linear-gradient(#9a6233,#6e4423);border-top:{u(8)} solid {INK};box-shadow:inset 0 {u(14)} 0 #b9793f")
    lamp = el("lamp-arm", 150, 150, 16, 330, f"background:#2a2530;{ol(5)};transform:rotate(14deg);transform-origin:50% 100%")
    lamp += el("lamp-base", 70, 470, 180, 40, f"background:#2a2530;{ol(6)};border-radius:{u(20)} {u(20)} 0 0")
    lamp += poly("lamp-shade", [(40, 20), (190, 20), (250, 140), (-20, 140)], "#2f8f6a", 6)
    w += el("s8-lamp", 1150, 268, 260, 520, "", lamp)
    for n in range(3):
        w += el(f"s8-page{n}", 980, 560, 110, 140, f"background:#fff;{ol(5)};border-radius:{u(5)};"
                f"background-image:repeating-linear-gradient(0deg,transparent 0 {u(14)},#c9c9c9 {u(14)} {u(17)});opacity:0")
        ts = a + 0.7 + n * 1.05
        track(f".s8-page{n}", [(ts, "opacity:1;transform:translate(0,0) rotate(-6deg)", "cubic-bezier(.3,.6,.4,1)"),
                               (ts + 0.45, f"opacity:1;transform:translate({u(-300)},{u(-530)}) rotate(-120deg)", "cubic-bezier(.6,0,.8,.6)"),
                               (ts + 0.9, f"opacity:1;transform:translate({u(-900)},{u(-260)}) rotate(-260deg)"),
                               (ts + 0.95, f"opacity:0;transform:translate({u(-900)},{u(-260)}) rotate(-260deg)")])
    rule(".s8 .arm-l", "display:none")
    track(".s8-me", [(a, "--px:-.7;--py:.7")] + [(a + 0.35 + k * 0.5, f"--px:{0.8 if k % 2 == 0 else -0.7};--py:.75") for k in range(7)], "ease-in-out")
    paper = "background:repeating-linear-gradient(0deg,#fff 0 {a},#bdb7ab {a} {b})".format(a=u(9), b=u(12))
    fg = el("s8-stack0", -70, 380, 360, 560, f"{paper};{ol(7)};transform:rotate(-2deg)")
    fg += el("s8-stack1", -40, 300, 250, 90, f"{paper};{ol(7)};transform:rotate(4deg)")
    fg += el("s8-stack2", 1330, 500, 330, 440, f"{paper};{ol(7)};transform:rotate(2deg)")
    fixed = el("s8-fg", 0, 0, 1600, 900, f"filter:blur({u(3)}) brightness(.72)", fg)
    track(".s8-fg", [(a, f"transform:translateX({u(60)})"), (b, f"transform:translateX({u(-70)})")], "linear")
    track(".s8>.shk>.cam", [(a, view(770, 450, 1.03)), (b, view(830, 450, 1.03))], "linear")
    sub(a + 0.3, b - 0.2, "그는 기업 보고서를 읽고, 또 읽었다.")
    return shot(i, a, b, w, fixed)


def s9_mill(i, a, b):
    """WIDE at dusk + flying paper: Berkshire Hathaway, 1965."""
    w = el("s9-sky", -100, -100, 1800, 1100, "background:linear-gradient(#ff8f6b,#ffc98f 55%,#ffe2ad)")
    w += el("s9-sun", 250, 400, 520, 520, "border-radius:50%;background:#fff1c4;box-shadow:0 0 6cqw 2cqw rgba(255,241,196,.6)")
    w += actor("s9-mill", toon.factory(), 640 - 752 * 3.3, 730 - (214 + 238) * 3.3, 3.3, 230, 240)
    w += el("s9-ground", -100, 724, 1800, 300, f"background:#5c3b2e;border-top:{u(8)} solid {INK}")
    cert = el("bc-frame", 22, 22, 516, 336, f"border:{u(7)} double #b08a3c;border-radius:{u(8)}")
    cert += text("bc-title", 22, 46, 516, 60, 39, "BERKSHIRE HATHAWAY", "font-family:Georgia,serif;font-weight:900;color:#5a4420;letter-spacing:.1cqw")
    cert += text("bc-sub", 22, 104, 516, 40, 24, "COMMON STOCK", "font-family:Georgia,serif;font-style:italic;color:#7a6a4a")
    cert += el("bc-lines", 70, 170, 300, 120, f"background:repeating-linear-gradient(0deg,#b9a98a 0 {u(5)},transparent {u(5)} {u(26)})")
    cert += el("bc-seal", 420, 230, 84, 84, f"border-radius:50%;background:{RED};{ol(5, '#8f1d1d')}")
    w += el("s9-cert", 90, 250, 560, 380, f"background:#fff3cf;{ol(8)};border-radius:{u(10)};box-shadow:0 0 0 {u(8)} {INK},{u(14)} {u(18)} 0 {u(8)} rgba(29,26,36,.45)", cert)
    track(".s9-cert", [(a + 0.3, f"transform:translate({u(-800)},{u(500)}) rotate(-200deg)", "cubic-bezier(.2,.8,.3,1)"), (a + 1.3, "transform:translate(0,0) rotate(-6deg)")])
    w += text("s9-stamp", 210, 370, 470, 110, 50, "CONTROL · 1965", f"white-space:nowrap;color:{RED};border:{u(10)} solid {RED};border-radius:{u(14)};font-family:Georgia,serif;font-weight:900;background:rgba(255,243,207,.6)")
    pop(".s9-stamp", a + 2.0, 10)
    shake(i, a + 2.3, 0.35, 12)
    track(".s9>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(760, 450, 1.08))], "linear")
    slug(a + 0.3, a + 3.2, "NEW BEDFORD, MASSACHUSETTS · 1965")
    sub(a + 0.3, b - 0.2, "1965년, 기울어 가던 섬유회사 버크셔 해서웨이의 경영권을 손에 넣었다.")
    return shot(i, a, b, w)


def s10_climb(i, a, b):
    """TRACKING SHOT: the camera rides the chart line with him for two decades."""
    A, B = (300, 2300), (4100, 500)
    t0, t1 = a + 0.4, b - 0.5
    n, pts = 26, []
    dx, dy = B[0] - A[0], B[1] - A[1]
    L = math.hypot(dx, dy)
    for k in range(n + 1):
        f = k / n
        j = 0 if k in (0, n) else random.uniform(-34, 34)
        pts.append((A[0] + dx * f - dy / L * j, A[1] + dy * f + dx / L * j))
    w = el("s10-far", -400, 900, 5400, 1900, "opacity:.5;background:"
           f"repeating-linear-gradient(90deg,#b99ad6 0 {u(120)},transparent {u(120)} {u(150)},#a88bc9 {u(150)} {u(330)},transparent {u(330)} {u(350)},#c3a8dd {u(350)} {u(430)},transparent {u(430)} {u(470)});"
           "clip-path:polygon(0 30%,8% 30%,8% 12%,17% 12%,17% 40%,26% 40%,26% 20%,38% 20%,38% 46%,50% 46%,50% 26%,61% 26%,61% 50%,73% 50%,73% 34%,85% 34%,85% 56%,100% 56%,100% 100%,0 100%)")
    cloud = blob("cloud", [(0, 40, 150, 80, "50%"), (60, 0, 150, 110, "50%"), (150, 36, 150, 84, "50%")], "#fff", t=6)
    for k, (x, y, s) in enumerate([(700, 1500, 1.3), (1500, 900, 1.0), (2300, 1300, 1.5), (2900, 500, 1.1), (3600, 900, 1.4), (4000, 60, 1.0)]):
        w += actor(f"s10-cloud{k}", cloud, x, y, s, 300, 120)
    area = pts + [(B[0], 2700), (A[0], 2700)]
    line = poly("s10-area", area, "rgba(23,163,90,.22)", 0) + polyline("s10-line", pts, 26, GREEN, 6)
    w += el("s10-reveal", 0, 0, 4400, 2700, "", line)
    track(".s10-reveal", [(t0, f"clip-path:inset(0 {u(4400 - A[0] - 90)} 0 0)", "linear"), (t1, f"clip-path:inset(0 {u(4400 - B[0] - 90)} 0 0)")])

    def on_line(f):
        return A[0] + dx * f, A[1] + dy * f

    tag = f"background:#ffe14d;color:{INK};-webkit-text-stroke:0;{ol(5)};border-radius:{u(10)}"
    candy = el("ms-pole", 120, 200, 16, 460, f"background:#8a5527;{ol(5)}") + toon.candy_box()
    rule(".s10 .candy", f"left:{u(20)};top:{u(0)}")
    candy += text("ms-year1", 40, 170, 180, 56, 44, "1972", tag, extra="comic")
    x, y = on_line(0.42)
    w += actor("s10-m1", candy, x - 128 * 1.35, y - 660 * 1.35 + 12, 1.35, 260, 660, css="transform-origin:50% 100%")
    bottle = el("ms-pole2", 62, 230, 16, 390, f"background:#8a5527;{ol(5)}") + f'<div class="L ms-bottle">{toon.prop_bottle()}</div>'
    bottle += text("ms-year2", -20, 190, 180, 56, 44, "1988", tag, extra="comic")
    x, y = on_line(0.76)
    w += actor("s10-m2", bottle, x - 70 * 1.5, y - 620 * 1.5 + 12, 1.5, 160, 620, css="transform-origin:50% 100%")
    for k, f in enumerate((0.42, 0.76)):
        tm = t0 + (t1 - t0) * f
        track(f".s10-m{k + 1}", [(tm - 1.9, "transform:scale(0)", "cubic-bezier(.3,1.6,.5,1)"), (tm - 1.5, "transform:scale(1)")])

    rider = fullbody()
    for k in range(4):
        rule(f".s10-wind{k}", f"left:{u(-220 - k * 30)};top:{u(120 + k * 90)};width:{u(170 + k * 20)};animation-delay:{-k * 0.17:.2f}s")
        rider += f'<i class="wind s10-wind{k}"></i>'
    w += actor("s10-rider", rider, 0, 0, 1.0, 300, 540, extra="mid surf")
    r0, r1 = on_line(0), on_line(1)
    track(".s10-rider", [(t0, f"transform:translate({u(r0[0] - 150)},{u(r0[1] - 530)})", "linear"), (t1, f"transform:translate({u(r1[0] - 150)},{u(r1[1] - 530)})")])
    track(".s10>.shk>.cam", [(t0, view(r0[0], r0[1] - 400, 0.75, 680, 520), "linear"), (t1, view(r1[0], r1[1] - 400, 0.75, 680, 520))])
    fixed_bg = "background:linear-gradient(#7fb8ff,#cfe6ff 40%,#ffd1e0 75%,#ffc2a8)"
    rule(".s10", fixed_bg)
    track(".s10-far", [(t0, "transform:translate(0,0)", "linear"), (t1, f"transform:translate({u(dx * 0.55)},{u(dy * 0.55)})")])
    slug(a + 0.4, a + 3.4, "1972 — 1988")
    sub(a + 0.3, a + 3.5, "동업자 찰리 멍거와 함께 방식을 바꿨다. 그저 그런 회사를 싸게 사는 대신, 훌륭한 회사를 적당한 값에.")
    sub(a + 4.0, b - 0.2, "1972년 시즈캔디, 1988년 코카콜라. 가장 좋아하는 보유 기간은 “영원”이라고 했다.")
    return shot(i, a, b, w)


def s11_crash(i, a, b):
    """WIDE crowd scene: 2008. Everyone runs one way; he strolls the other with a shopping cart."""
    w = el("s11-sky", -100, -100, 1800, 1100, "background:linear-gradient(#2f3a57,#6f7fa3 60%,#8f9dbd)")
    w += el("s11-flash", -100, -100, 1800, 1100, "background:#fff;opacity:0")
    track(".s11-flash", [(a + 0.5, "opacity:0"), (a + 0.56, "opacity:.8"), (a + 0.7, "opacity:0"), (a + 2.1, "opacity:0"), (a + 2.16, "opacity:.6"), (a + 2.35, "opacity:0")], "linear")
    for n, (x, wd, ht, c) in enumerate([(-20, 210, 420, "#273049"), (210, 170, 560, "#2d3856"), (400, 250, 380, "#232b43"),
                                         (720, 190, 500, "#2d3856"), (930, 230, 610, "#273049"), (1190, 200, 440, "#2d3856"), (1410, 230, 540, "#232b43")]):
        w += el(f"s11-b{n}", x, 700 - ht, wd, ht, f"{ol(6)};background:"
                f"repeating-linear-gradient(90deg,transparent 0 {u(18)},{c} {u(18)} {u(46)}) 0 {u(24)}/100% calc(100% - {u(40)}) no-repeat,"
                f"repeating-linear-gradient(0deg,{c} 0 {u(26)},#e9c46a {u(26)} {u(48)})")
    arrow_pts = [(120, 70), (420, 250), (560, 170), (860, 400), (980, 320), (1250, 560)]
    head = [(1190, 470), (1390, 660), (1150, 650)]
    arrow = poly("s11-head-ink", inflate(head, 16), INK, 0) + polyline("s11-arrow", arrow_pts, 50, RED, 7) + poly("s11-head", head, RED, 0)
    w += el("s11-reveal", 0, 0, 1600, 900, "", arrow)
    track(".s11-reveal", [(a + 0.15, "clip-path:inset(0 100% 0 0)", "cubic-bezier(.5,0,.8,.5)"), (a + 1.5, "clip-path:inset(0 0 0 0)")])
    w += el("s11-street", -100, 700, 1800, 300, f"background:#3a3f4f;border-top:{u(8)} solid {INK};box-shadow:inset 0 {u(16)} 0 #565c6e")

    person = ('<i class="pp pp-arm1"></i><i class="pp pp-arm2"></i><i class="pp pp-leg1"></i><i class="pp pp-leg2"></i>'
              '<i class="pp pp-body"></i><i class="pp pp-head"></i><i class="pp-paper"></i>')
    for n in range(13):
        s = random.uniform(0.9, 1.5)
        dur = random.uniform(2.6, 4.4)
        y = 690 - 200 * s + random.uniform(20, 110) * (s / 1.2)
        rule(f".s11-p{n}", f"left:0;top:{u(y)};width:{u(120)};height:{u(220)};--s:{s:.2f};z-index:{int(y + 220 * s)};"
                           f"--c:{random.choice(['#1f2740', '#2b2440', '#33304f', '#1d2a3a', '#3a2a44'])};"
                           f"animation:runleft {dur:.1f}s linear {-random.uniform(0, dur):.1f}s infinite")
        w += f'<div class="person s11-p{n}"><div class="L person-in">{person}</div></div>'
    for n in range(7):
        rule(f".s11-paper{n}", f"left:{u(random.uniform(100, 1500))};top:{u(-60)};animation:flutter {random.uniform(2.2, 3.6):.1f}s linear {-random.uniform(0, 3):.1f}s infinite")
        w += f'<i class="fly s11-paper{n}"></i>'
    for n, (x, y, r, t) in enumerate([(1080, 250, -10, a + 1.3), (300, 330, 8, a + 2.2), (1260, 420, 12, a + 3.0)]):
        w += text(f"s11-sell{n}", x, y, 260, 90, 70, "SELL!", f"color:#fff;-webkit-text-stroke:{u(9)} {INK};text-shadow:{u(5)} {u(6)} 0 {RED}", extra="comic")
        track(f".s11-sell{n}", [(t, f"opacity:0;transform:scale(.3) rotate({r}deg)", "cubic-bezier(.3,1.6,.5,1)"), (t + 0.25, f"opacity:1;transform:scale(1) rotate({r}deg)"),
                                 (t + 1.1, f"opacity:1;transform:scale(1) rotate({r}deg)"), (t + 1.4, f"opacity:0;transform:scale(1.2) rotate({r}deg) translateY({u(-30)})")])

    cart = el("cart-handle", -44, 12, 60, 12, f"background:#d9dde2;{ol(5)};border-radius:{u(6)};transform:rotate(-24deg);transform-origin:100% 50%")
    cart += el("cart-leg", 26, 128, 12, 60, f"background:#d9dde2;{ol(5)}") + el("cart-leg2", 176, 128, 12, 60, f"background:#d9dde2;{ol(5)}")
    for n in range(3):
        box = text(f"cart-box-t{n}", 0, 0, 96, 70, 26, "STOCK", "font-family:'Arial Black',sans-serif;font-weight:900;color:#5a4420")
        box += text(f"cart-tag{n}", 44, -22, 74, 36, 22, ["-40%", "-50%", "-60%"][n], f"background:{RED};color:#fff;border-radius:{u(8)};font-family:'Arial Black',sans-serif;font-weight:900;transform:rotate(10deg)")
        cart += el(f"cart-box{n}", [14, 104, 56][n], [56, 50, -18][n], 96, 70, f"background:#f3d9a4;{ol(5)};border-radius:{u(6)}", box)
        td = a + 2.5 + n * 1.15
        track(f".cart-box{n}", [(td - 0.5, f"transform:translateY({u(-900)}) rotate(-20deg)", "cubic-bezier(.5,0,1,.7)"), (td, "transform:translateY(0) rotate(0)", "ease-out"),
                                (td + 0.1, f"transform:translateY({u(-16)}) rotate(3deg)", "ease-in"), (td + 0.2, "transform:translateY(0) rotate(0)")])
    cart += el("cart-basket", 0, 20, 226, 116, f"border:{u(7)} solid #d9dde2;border-radius:{u(6)} {u(6)} {u(22)} {u(22)};box-shadow:0 0 0 {u(5)} {INK},inset 0 0 0 {u(5)} {INK};"
               f"background:repeating-linear-gradient(90deg,transparent 0 {u(24)},rgba(217,221,226,.9) {u(24)} {u(29)}),repeating-linear-gradient(0deg,transparent 0 {u(24)},rgba(217,221,226,.9) {u(24)} {u(29)})")
    wheel = "border-radius:50%;background:#2a2530;animation:spin .9s linear infinite;" + ol(5)
    cart += el("cart-w1", 10, 176, 44, 44, wheel, el("cart-hub", 14, 4, 6, 36, "background:#d9dde2"))
    cart += el("cart-w2", 162, 176, 44, 44, wheel, el("cart-hub", 14, 4, 6, 36, "background:#d9dde2"))
    hero = actor("s11-me", fullbody(), 0, 0, 1.0, 300, 540, extra="old stroll push") + el("s11-cart", 262, 300, 230, 230, "", cart)
    w += el("s11-hero", 0, 322, 520, 540, "z-index:2000", hero)
    track(".s11-hero", [(a, f"transform:translateX({u(60)})", "linear"), (b, f"transform:translateX({u(760)})")])
    w += toon.burst("buy", 1150, 120, 330, 290, "BUY!", 106)
    rule(".s11 .buy", "z-index:2100;animation:none")
    track(".s11 .buy", [(a + 5.1, "transform:scale(0) rotate(-40deg)", "cubic-bezier(.3,1.7,.5,1)"), (a + 5.5, "transform:scale(1) rotate(8deg)", "ease-in-out"),
                        (a + 6.3, "transform:scale(1.1) rotate(3deg)", "ease-in-out"), (b, "transform:scale(1) rotate(8deg)")])
    shake(i, a + 0.15, 1.5, 9)
    track(".s11>.shk>.cam", [(a + 1.5, view(800, 450, 1.0)), (b, view(860, 500, 1.14))])
    slug(a + 0.4, a + 3.2, "2008 · 금융위기")
    sub(a + 0.3, a + 3.3, "2008년 금융위기. 모두가 주식을 내던지던 그해 10월,")
    sub(a + 3.8, b - 0.2, "그는 신문에 이렇게 썼다. “미국을 사라. 나는 사고 있다.”")
    return shot(i, a, b, w)


def s12_give(i, a, b):
    """PULL-BACK REVEAL: starts tight on him and a sack, pulls out to a sky filling with hearts."""
    w = el("s12-sky", -200, -200, 2000, 1300, "background:linear-gradient(#6a4fc0,#ff8fa3 48%,#ffcf6b 80%)")
    w += el("s12-sun", 1010, 470, 380, 380, "border-radius:50%;background:#fff1c4;box-shadow:0 0 6cqw 2cqw rgba(255,241,196,.55)")
    w += el("s12-city", -100, 560, 1900, 420, f"background:repeating-linear-gradient(90deg,#3b2a66 0 {u(34)},transparent {u(34)} {u(50)}),"
            f"repeating-linear-gradient(0deg,#3b2a66 0 {u(36)},#ffb84d {u(36)} {u(54)});"
            "clip-path:polygon(0 40%,7% 40%,7% 18%,15% 18%,15% 50%,24% 50%,24% 28%,31% 28%,31% 8%,39% 8%,39% 46%,50% 46%,50% 30%,58% 30%,58% 54%,69% 54%,69% 22%,78% 22%,78% 48%,88% 48%,88% 34%,100% 34%,100% 100%,0 100%)")
    w += el("s12-roof", -200, 690, 1000, 400, f"background:#2a1f4a;{ol(8)};border-radius:0 {u(30)} 0 0")
    t_open = a + 0.9
    for n in range(28):
        tx, ty = random.uniform(430, 1560), random.uniform(20, 560)
        size = random.uniform(54, 150)
        ts = t_open + n * 0.11
        rule(f".s12-h{n}", f"left:{u(570)};top:{u(470)};font-size:{u(size)};--bob:{random.uniform(1.4, 2.6):.1f}s")
        w += f'<i class="hrt comic s12-h{n}"><b>♥</b></i>'
        track(f".s12-h{n}", [(ts, "opacity:0;transform:translate(0,0) scale(.1)", "cubic-bezier(.2,.7,.3,1)"),
                             (ts + 0.2, f"opacity:1;transform:translate({u((tx - 570) * 0.2)},{u((ty - 470) * 0.5)}) scale(.5)", "cubic-bezier(.2,.7,.3,1)"),
                             (ts + 1.5, f"opacity:1;transform:translate({u(tx - 570)},{u(ty - 470)}) scale(1)", "linear"),
                             (b, f"opacity:1;transform:translate({u(tx - 570 + 30)},{u(ty - 470 - 40)}) scale(1)")])
    sack = blob("sack", [(10, 60, 220, 200, "44% 44% 40% 40% / 50% 50% 40% 40%"), (70, 14, 100, 70, "30%"), (50, 0, 140, 34, "50%")], "#b98a55", t=7)
    sack += el("sack-rope", 62, 56, 116, 14, "background:#6e4423;border-radius:9cqw")
    sack += text("sack-t", 10, 110, 220, 100, 76, "99%", f"color:#fff;-webkit-text-stroke:{u(8)} {INK}", extra="comic")
    w += el("s12-sack", 470, 440, 240, 270, "transform-origin:30% 100%", sack)
    track(".s12-sack", [(a + 0.5, "transform:rotate(0)", "cubic-bezier(.3,1.5,.5,1)"), (t_open, "transform:rotate(26deg)"), (b, "transform:rotate(22deg)")])
    w += actor("s12-me", fullbody(), 190, 162, 1.0, 300, 540, extra="old cheer")
    track(".s12-me", [(a, "--px:.8;--py:.4"), (t_open + 0.4, "--px:.9;--py:-.8"), (b, "--px:.6;--py:-1")])
    track(".s12>.shk>.cam", [(a, view(450, 440, 1.6)), (t_open + 0.3, view(460, 432, 1.6), "cubic-bezier(.5,0,.2,1)"), (t_open + 2.6, view(800, 450, 1.0))])
    slug(a + 0.4, a + 3.2, "2010 · THE GIVING PLEDGE")
    sub(a + 0.3, b - 0.2, "2010년, 그는 재산의 99% 이상을 사회에 돌려주겠다고 약속했다.")
    return shot(i, a, b, w)


def s13_hill(i, a, b):
    """EXTREME WIDE + follow: a small man, a small snowball, a very long hill."""
    S0, S1 = (350, 520), (3300, 1750)
    th = math.atan2(S1[1] - S0[1], S1[0] - S0[0])
    nx, ny = math.sin(th), -math.cos(th)
    w = el("s13-sky", -400, -400, 4600, 3000, "background:linear-gradient(#a9dcff,#e8f6ff 60%)")
    w += poly("s13-mtn", [(-200, 1500), (500, 300), (900, 760), (1500, 120), (2300, 900), (2900, 420), (3900, 1500)], "#cfe6f7", 0)
    ridge = [(-400, 370), (S0[0] - 300, 400), S0, S1, (4200, 2120)]
    w += poly("s13-snow", [(-400, 2700)] + ridge + [(4200, 2700)], "#f7fcff", 0) + polyline("s13-ridge", ridge, 8, INK)
    pine = poly("pine", [(60, 0), (120, 110), (86, 110), (140, 210), (74, 210), (74, 260), (46, 260), (46, 210), (-20, 210), (34, 110), (0, 110)], "#2f8f6a", 6)
    for n in range(9):
        f = 0.1 + n * 0.1
        x, y = S0[0] + (S1[0] - S0[0]) * f, S0[1] + (S1[1] - S0[1]) * f
        w += actor(f"s13-pine{n}", pine, x - 60, y + (120 if n % 2 else -330) - 100, 1.0 if n % 2 else 1.25, 140, 260, css="" if n % 2 else "opacity:.9")
    r0, r1 = 26, 300
    tr0, tr1 = a + 1.0, b - 0.9
    c0 = (480 + nx * r0, S0[1] + (480 - S0[0]) * math.tan(th) + ny * r0)
    c1 = (S1[0] - 260 + nx * r1, S0[1] + (S1[0] - 260 - S0[0]) * math.tan(th) + ny * r1)
    w += polyline("s13-trail", [(470, S0[1] + 120 * math.tan(th)), (S1[0] - 100, S0[1] + (S1[0] - 100 - S0[0]) * math.tan(th))], 22, "#d6ebf7", 0)
    roll = "cubic-bezier(.55,0,.85,.55)"
    track(".s13-trail", [(tr0, f"clip-path:inset(0 {u(S1[0] - 100 - 470)} 0 0)", roll), (tr1, f"clip-path:inset(0 {u(S1[0] - 100 - c1[0])} 0 0)")])
    ball = "".join(f'<i class="ball-m" style="left:{l}%;top:{t}%;width:{bw}%;height:{bh}%"></i>' for l, t, bw, bh in [(24, 18, 25, 17), (54, 58, 19, 14), (17, 60, 15, 15)])
    rule(".s13-ball", f"left:0;top:0;border-radius:50%;background:#fff;box-shadow:0 0 0 {u(5)} {INK}")
    rule(".ball-m", "border-radius:50%;background:#c4dcf0")
    w += el("s13-ballpos", 0, 0, 2, 2, "", f'<div class="s13-ball">{ball}</div>')
    track(".s13-ballpos", [(tr0, f"transform:translate({u(c0[0])},{u(c0[1])})", roll), (tr1, f"transform:translate({u(c1[0])},{u(c1[1])})")])
    track(".s13-ball", [(tr0, f"width:{u(2 * r0)};height:{u(2 * r0)};transform:translate(-50%,-50%) rotate(0deg)", roll),
                        (tr1, f"width:{u(2 * r1)};height:{u(2 * r1)};transform:translate(-50%,-50%) rotate(1500deg)")])
    w += actor("s13-me", fullbody(), 240, 268, 0.52, 300, 540, extra="old push", css="transform-origin:50% 100%")
    track(".s13-me", [(a + 0.5, "transform:rotate(0)"), (a + 0.9, "transform:rotate(12deg)"), (a + 1.3, "transform:rotate(14deg)"), (a + 1.9, "transform:rotate(0)")])
    track(".s13>.shk>.cam", [(a, view(620, 560, 1.25, 800, 470)), (tr0, view(c0[0] + 120, c0[1], 1.25, 800, 500), roll), (tr1, view(c1[0], c1[1], 0.9, 800, 470))])
    fixed = stars("s13-flakes", 70, 1600, 900) + stars("s13-flakes2", 50, 1600, 900)
    fixed += el("s13-white", 0, 0, 1600, 900, "background:#fff;opacity:0")
    track(".s13-white", [(b - 0.55, "opacity:0", "ease-in"), (b - 0.05, "opacity:1")])
    sub(a + 0.3, b - 0.3, "그는 이렇게 말한 적이 있다. “인생은 눈덩이와 같다. 중요한 건 잘 뭉쳐지는 눈과, 아주 긴 언덕을 찾는 것이다.”")
    return shot(i, a, b, w, fixed)


def s14_final(i, a, b):
    """MEDIUM CLOSE-UP, push-in: the wink."""
    w = el("s14-bg", -200, -200, 2000, 1300, "background:#ffcf33")
    w += el("s14-rays", -600, -900, 2800, 2800, "border-radius:50%;background:repeating-conic-gradient(#ffb21a 0 7.5deg,transparent 7.5deg 15deg);animation:spin 90s linear infinite")
    w += actor("s14-me", toon.figure("can"), 335, 30, 0.93, 1000, 1000, extra="old")
    track(".s14 .arm-r", [(a + 0.8, "transform:rotate(5deg)", "cubic-bezier(.3,1.5,.5,1)"), (a + 1.2, f"transform:rotate(-8deg) translate({u(-50)},{u(-120)})"),
                          (b, f"transform:rotate(-6deg) translate({u(-46)},{u(-110)})")])
    track(".s14 .mir .lid", [(a + 1.75, "transform:translateY(0)", "ease-in"), (a + 1.9, f"transform:translateY({u(36)})"), (a + 2.5, f"transform:translateY({u(36)})"), (a + 2.65, "transform:translateY(0)")])
    rule(".s14 .lid", "animation:none")
    track(".s14 .mir .brow", [(a + 1.75, "transform:none"), (a + 1.9, f"transform:translateY({u(10)}) rotate(6deg)"), (a + 2.5, f"transform:translateY({u(10)}) rotate(6deg)"), (a + 2.7, "transform:none")])
    laugh(".s14", a + 3.1, b - 0.1)
    end = text("s14-end", 50, 56, 620, 150, 130, "The End", f"color:#fff;-webkit-text-stroke:{u(14)} {INK};text-shadow:{u(8)} {u(9)} 0 {TIE}", extra="comic")
    pop(".s14-end", a + 2.7, -6)
    shake(i, a + 3.0, 0.3, 10)
    fixed = end + el("s14-white", 0, 0, 1600, 900, "background:#fff")
    track(".s14-white", [(a, "opacity:1", "ease-out"), (a + 0.7, "opacity:0")])
    track(".s14>.shk>.cam", [(a, view(800, 450, 1.0)), (b, view(800, 400, 1.2))], "ease-out")
    return shot(i, a, b, w, fixed)


def s15_credits(i, a, b):
    w = el("s15-bg", 0, 0, 1600, 900, f"background:{INK}")
    w += text("s15-t", 0, 250, 1600, 130, 96, "The Oracle of Omaha", f"color:#fff;-webkit-text-stroke:{u(4)} #fff;letter-spacing:.2cqw", extra="comic")
    w += text("s15-a", 0, 420, 1600, 60, 38, "Python이 그리고 · HTML과 CSS가 연기했습니다", f"color:#ffd23f;font-family:{KO};font-weight:700")
    w += text("s15-b", 0, 490, 1600, 50, 30, "JavaScript 0줄 · 이미지 0장 · 소리 0초", f"color:#bdb7ab;font-family:{KO};font-weight:600")
    w += text("s15-c", 0, 620, 1600, 44, 24, "비공식 팬 애니메이션 · 자막은 알려진 사실과 본인의 글·발언을 옮긴 것입니다", f"color:#77728a;font-family:{KO};font-weight:500")
    for n, cls in enumerate(["s15-t", "s15-a", "s15-b", "s15-c"]):
        pulse(f".{cls}", a + 0.4 + n * 0.35, b - 0.6, "opacity:1;transform:translateY(0)", f"opacity:0;transform:translateY({u(20)})", 0.4)
    return shot(i, a, b, w)


CUTS = [  # (builder, start, end)
    (s1_street, 0.0, 6.5),
    (s2_jar, 6.5, 11.0),
    (s3_board, 11.0, 18.3),
    (s4_eyes, 18.3, 21.3),
    (s5_class, 21.3, 25.3),
    (s6_student, 25.3, 28.8),
    (s7_night, 28.8, 33.0),
    (s8_desk, 33.0, 36.8),
    (s9_mill, 36.8, 40.8),
    (s10_climb, 40.8, 48.4),
    (s11_crash, 48.4, 56.0),
    (s12_give, 56.0, 61.0),
    (s13_hill, 61.0, 67.0),
    (s14_final, 67.0, 71.6),
    (s15_credits, 71.6, T),
]


def build() -> str:
    shots = "".join(fn(n + 1, a, b) for n, (fn, a, b) in enumerate(CUTS))
    track(".prog", [(0, "transform:scaleX(0)", "linear"), (T, "transform:scaleX(1)")])
    poster = el("poster-bg", 0, 0, 1600, 900, "background:#ffcf33;overflow:hidden",
                el("poster-rays", -600, -900, 2800, 2800, "border-radius:50%;background:repeating-conic-gradient(#ffb21a 0 7.5deg,transparent 7.5deg 15deg);animation:spin 90s linear infinite"))
    poster += actor("poster-me", toon.figure("can"), -40, 30, 0.93, 1000, 1000, extra="old")
    for n, word in enumerate(["The Oracle", "of Omaha"]):
        poster += text(f"poster-t{n}", 820, 170 + n * 130, 760, 130, 106, word, f"color:#fff;-webkit-text-stroke:{u(15)} {INK};text-shadow:{u(8)} {u(9)} 0 {TIE};text-align:left", extra="comic")
    poster += text("poster-sub", 826, 462, 740, 60, 32, "CSS로만 만든 단편 애니메이션 · 75초 · 무음", f"font-family:{KO};font-weight:800;color:{INK};text-align:left;white-space:nowrap")
    poster += '<label class="playbtn comic" for="play">▶ Play</label>'
    hint = '<p class="hint">재생을 누르면 시작합니다. 자막은 화면 아래에 나옵니다.</p>'
    controls = ('<label class="ctl ctl-pause" for="pause" title="일시정지"><i></i><i></i></label>'
                '<label class="ctl ctl-resume" for="play" title="계속"><i></i></label>'
                '<label class="ctl ctl-stop" for="home" title="처음으로"><i></i></label>')
    return (
        '<input class="sw" type="radio" name="mode" id="home" aria-label="표지" checked>'
        '<input class="sw" type="radio" name="mode" id="play" aria-label="재생">'
        '<input class="sw" type="radio" name="mode" id="pause" aria-label="일시정지">'
        f'<div class="poster"><div class="frame">{poster}</div><div class="strip">{hint}</div></div>'
        f'<div class="film"><div class="frame">{shots}<div class="slugs">{"".join(SLUGS)}</div></div>'
        f'<div class="strip"><div class="bar"><i class="prog"></i></div><div class="subs">{"".join(SUBS)}</div>{controls}</div></div>'
    )


STRIP = 230  # height of the subtitle bar under the 16:9 frame, in design units

BASE_CSS = f"""
@property --px{{syntax:'<number>';inherits:true;initial-value:0}}
@property --py{{syntax:'<number>';inherits:true;initial-value:0}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{height:100%}}
body{{background:#000;display:grid;place-items:center;overflow:hidden;font-family:'Arial Black',Impact,'Helvetica Neue',Arial,sans-serif}}
.stage{{position:relative;width:min(100vw,calc(100dvh * 1600 / {900 + STRIP}));aspect-ratio:1600/{900 + STRIP};container-type:size;
  overflow:hidden;background:#000;user-select:none;-webkit-user-select:none;
  --hair:#f8f6f0;--hair-sh:#cfccc2;--brow:#efede6;--brow-s:1;--wr:1;--pants:#2f3e5c;
  --suit:#2f3e5c;--suit-lt:#41557f;--cuff:#fff}}
.stage *{{position:absolute;pointer-events:none}}
.sw{{opacity:0;width:1px;height:1px}}
.L{{inset:0}}
.mir{{transform:scaleX(-1);--dir:-1}}
.comic{{font-family:Impact,'Anton','Haettenschweiler','Arial Narrow Bold','Arial Black',sans-serif;
  font-weight:900;font-style:italic;paint-order:stroke fill;-webkit-text-stroke:{u(8)} {INK};text-transform:uppercase;white-space:nowrap}}

/* ---------- screen, poster, transport ---------- */
.poster,.film{{inset:0}}
.film{{display:none}}
.stage:has(#play:checked) .film,.stage:has(#pause:checked) .film{{display:block}}
.stage:has(#play:checked) .poster,.stage:has(#pause:checked) .poster{{display:none}}
.stage:has(#pause:checked) .film,.stage:has(#pause:checked) .film *,
.stage:has(#pause:checked) .film *::before,.stage:has(#pause:checked) .film *::after{{animation-play-state:paused!important}}
.frame{{left:0;top:0;width:100cqw;height:56.25cqw;overflow:hidden;background:#000}}
.strip{{left:0;top:56.25cqw;width:100cqw;bottom:0;background:#000}}
.playbtn{{left:{u(826)};top:{u(580)};width:{u(330)};height:{u(110)};font-size:{u(60)};line-height:{u(110)};text-align:center;
  pointer-events:auto;cursor:pointer;color:{INK};-webkit-text-stroke:0;background:#fff;border-radius:{u(22)};
  box-shadow:0 0 0 {u(8)} {INK},{u(10)} {u(12)} 0 {u(8)} rgba(29,26,36,.85);animation:throb .8s ease-in-out infinite alternate}}
.playbtn:hover{{background:#fff3b8}}
.stage:has(#play:focus-visible) .playbtn,.stage:has(#home:focus-visible) .playbtn{{outline:{u(6)} dashed #fff;outline-offset:{u(12)}}}
.hint{{left:0;top:{u(60)};width:100%;text-align:center;font:600 max({u(30)},13px)/1.4 {KO};color:#8d88a0}}
.bar{{left:0;top:0;width:100%;height:{u(8)};background:#24212e}}
.prog{{inset:0;background:#ffd23f;transform-origin:0 50%}}
.subs{{left:{u(250)};top:{u(26)};right:{u(250)};bottom:{u(10)}}}
.sub{{inset:0;display:grid;place-items:center;text-align:center;opacity:0;color:#fff;
  font:700 max({u(37)},15px)/1.42 {KO};word-break:keep-all;overflow-wrap:break-word}}
.ctl{{pointer-events:auto;cursor:pointer;top:{u(84)};width:{u(84)};height:{u(84)};border-radius:50%;background:#24212e;display:grid;place-items:center;transition:background .2s}}
.ctl:hover{{background:#3a3550}}
.ctl i{{position:static;display:block;background:#fff}}
.ctl-pause,.ctl-resume{{right:{u(136)};display:flex;gap:{u(10)};justify-content:center;align-items:center}}
.ctl-pause i{{width:{u(11)};height:{u(34)};border-radius:{u(3)}}}
.ctl-resume i{{width:{u(34)};height:{u(36)};clip-path:polygon(12% 0,100% 50%,12% 100%)}}
.ctl-stop{{right:{u(36)}}}
.ctl-stop i{{width:{u(30)};height:{u(30)};border-radius:{u(4)}}}
.ctl-resume{{display:none}}
.stage:has(#pause:checked) .ctl-resume{{display:flex}}
.stage:has(#pause:checked) .ctl-pause{{display:none}}
@media (max-aspect-ratio:1/1){{
  .stage{{width:100vw;aspect-ratio:1600/1400}}
  .subs{{left:{u(40)};right:{u(40)};top:{u(30)};bottom:{u(150)}}}
  .ctl{{top:auto;bottom:{u(30)}}}
}}

/* ---------- film grammar ---------- */
.shot{{inset:0;visibility:hidden;overflow:hidden}}
.cam{{transform-origin:0 0;will-change:transform}}
.slugs{{inset:0}}
.slug{{left:{u(44)};top:{u(40)};height:{u(58)};padding:0 {u(24)};background:{INK};color:#fff;border-left:{u(12)} solid #ffd23f;white-space:nowrap;
  font:700 {u(27)}/{u(58)} 'DejaVu Sans Mono','SF Mono',Menlo,Consolas,{KO},monospace;letter-spacing:{u(3)};clip-path:inset(0 100% 0 0)}}

/* ---------- the five ages of one drawing ---------- */
.kid{{--hair:#a56a3a;--hair-sh:#84512a;--brow:#8a5630;--brow-s:.5;--wr:0;--suit:#e8583f;--cuff:#e8583f;--pants:#5a6f96}}
.young{{--hair:#6a4426;--hair-sh:#50321b;--brow:#5a3a22;--brow-s:.5;--wr:0;--suit:#7a6a58;--suit-lt:#93826d;--pants:#7a6a58}}
.adult{{--hair:#5d4631;--hair-sh:#463323;--brow:#56402d;--brow-s:.66;--wr:.3;--suit:#566178;--suit-lt:#6c7993;--pants:#566178}}
.mid{{--hair:#b9b7b0;--hair-sh:#92908a;--brow:#c9c7c0;--brow-s:.86;--wr:.65}}
.wrk{{opacity:var(--wr)}}
.fringe{{display:none}}
.kid .fringe,.young .fringe,.adult .fringe{{display:block}}
.kid .specs,.kid .suit-only{{display:none}}
.kid .eye{{transform:scale(1.28)}}
.kid .blush{{opacity:.62}}

/* ---------- acting defaults ---------- */
.mir .lens{{transform:scaleX(-1)}}
.lid{{animation:blink 4.7s infinite}}
.par{{transform:translate(calc(var(--px) * var(--k) * .62cqw), calc(var(--py) * var(--k) * .34cqw))}}
.par-back{{--k:-.7}} .par-top{{--k:.35}} .par-brow{{--k:.7}} .par-front{{--k:1.05}} .par-nose{{--k:.75}}
.pupil{{transform:translate(calc(var(--dir,1) * var(--px) * .45cqw), calc(var(--py) * .31cqw))}}
.eye-happy{{opacity:0}}
.body{{transform-origin:50% 100%;animation:breathe 3.6s ease-in-out infinite alternate}}
.arm-l{{transform:rotate(-7deg);animation:thumb 2.6s ease-in-out infinite alternate}}
.arm-r{{transform:rotate(5deg)}}
.gift-tilt{{transform:rotate(-6deg)}}
.house-tag{{display:none}}
.puff{{width:{u(40)};height:{u(40)};border-radius:50%;background:#fff;{ol(4)};opacity:0;animation:smoke 3.3s ease-out infinite}}
.s7 .puff{{background:#8f97c4;box-shadow:none}}

/* full-body poses */
.fb{{transform-origin:50% 100%}}
.walk .fb{{animation:hop .26s ease-in-out infinite alternate}}
.walk .fb-leg-b{{animation:step .52s ease-in-out infinite alternate}}
.walk .fb-leg-f{{animation:step .52s ease-in-out infinite alternate-reverse}}
.walk .fb-arm-r{{animation:step .52s ease-in-out infinite alternate}}
.pull .fb-arm-l{{transform:rotate(44deg)}}
.stroll .fb{{animation:hop .4s ease-in-out infinite alternate}}
.stroll .fb-leg-b{{animation:step .8s ease-in-out infinite alternate}}
.stroll .fb-leg-f{{animation:step .8s ease-in-out infinite alternate-reverse}}
.push .fb-arm-l,.push .fb-arm-r{{transform:rotate(-68deg)}}
.surf .fb{{transform:rotate(9deg);animation:surf .5s ease-in-out infinite alternate}}
.surf .fb-leg-b{{transform:rotate(22deg)}} .surf .fb-leg-f{{transform:rotate(-22deg)}}
.surf .fb-arm-l{{transform:rotate(74deg)}} .surf .fb-arm-r{{transform:rotate(-74deg)}}
.cheer .fb-arm-l{{transform:rotate(128deg)}} .cheer .fb-arm-r{{transform:rotate(-128deg)}}
.cheer .fb{{animation:hop .45s ease-in-out infinite alternate}}
.wind{{height:{u(12)};border-radius:9cqw;background:#fff;opacity:0;animation:wind .5s linear infinite}}

/* shot-specific static styling */
.s3-quotes{{display:grid;grid-template-columns:repeat(auto-fill,{u(200)});gap:{u(18)} {u(10)};align-content:start;
  font:700 {u(34)}/1.2 {CHALK};color:rgba(244,241,228,.42)}}
.s3-quotes span{{position:static;white-space:nowrap}}
.person{{transform-origin:50% 100%}}
.person-in{{transform:scale(var(--s)) rotate(-12deg);transform-origin:50% 100%;animation:hop .2s ease-in-out infinite alternate}}
.pp{{background:var(--c)}}
.pp-head{{left:{u(36)};top:0;width:{u(50)};height:{u(50)};border-radius:50%}}
.pp-body{{left:{u(24)};top:{u(44)};width:{u(74)};height:{u(100)};border-radius:40% 40% 24% 24%}}
.pp-arm1{{left:{u(10)};top:{u(-14)};width:{u(18)};height:{u(84)};border-radius:9cqw;transform:rotate(-24deg)}}
.pp-arm2{{left:{u(92)};top:{u(-14)};width:{u(18)};height:{u(84)};border-radius:9cqw;transform:rotate(24deg)}}
.pp-leg1,.pp-leg2{{top:{u(132)};width:{u(20)};height:{u(86)};border-radius:9cqw;transform-origin:50% 0}}
.pp-leg1{{left:{u(38)};animation:step .22s ease-in-out infinite alternate}}
.pp-leg2{{left:{u(64)};animation:step .22s ease-in-out infinite alternate-reverse}}
.pp-paper{{left:{u(-6)};top:{u(-40)};width:{u(34)};height:{u(40)};background:#fff;transform:rotate(-20deg)}}
.fly{{width:{u(40)};height:{u(52)};background:#fff;box-shadow:0 0 0 {u(3)} {INK}}}
.hrt{{color:#ff4d6d;-webkit-text-stroke:{u(7)} {INK};line-height:1}}
.hrt b{{position:static;display:block;animation:floaty var(--bob) ease-in-out infinite alternate}}
.s13-flakes{{animation:snow 5s linear infinite}}
.s13-flakes2{{animation:snow 7.5s linear -3s infinite}}
.ms-bottle{{left:{u(-2)};top:{u(56)}}}

@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes throb{{to{{transform:scale(1.06)}}}}
@keyframes blink{{0%,91%,100%{{transform:translateY(0)}} 94.5%{{transform:translateY({u(36)})}}}}
@keyframes breathe{{to{{transform:scaleY(1.014)}}}}
@keyframes thumb{{from{{transform:rotate(-9deg)}} to{{transform:rotate(-4deg) translateY({u(-8)})}}}}
@keyframes hop{{to{{transform:translateY({u(-9)})}}}}
@keyframes step{{from{{transform:rotate(-26deg)}} to{{transform:rotate(26deg)}}}}
@keyframes surf{{from{{transform:rotate(7deg) translateY(0)}} to{{transform:rotate(12deg) translateY({u(-10)})}}}}
@keyframes wind{{from{{opacity:0;transform:translateX({u(80)})}} 30%{{opacity:.9}} to{{opacity:0;transform:translateX({u(-260)})}}}}
@keyframes jiggle{{to{{transform:translateY({u(-5)}) rotate(-.6deg)}}}}
@keyframes tap{{from{{transform:rotate(16deg)}} to{{transform:rotate(22deg)}}}}
@keyframes flicker{{from{{opacity:.86}} to{{opacity:1}}}}
@keyframes smoke{{0%{{opacity:0;transform:scale(.4)}} 15%{{opacity:.95}} 100%{{opacity:0;transform:translate({u(40)},{u(-84)}) scale(1.5)}}}}
@keyframes runleft{{from{{transform:translateX({u(1760)})}} to{{transform:translateX({u(-300)})}}}}
@keyframes flutter{{from{{transform:translate(0,0) rotate(0)}} to{{transform:translate({u(-520)},{u(1000)}) rotate(-540deg)}}}}
@keyframes floaty{{to{{transform:translateY({u(-18)}) rotate(6deg)}}}}
@keyframes snow{{from{{transform:translate(0,{u(-900)})}} to{{transform:translate({u(-120)},0)}}}}

@media (prefers-reduced-motion:reduce){{
  .hint::after{{content:" (동작 줄이기 설정이 켜져 있어도 영상은 재생됩니다.)"}}
}}
"""


def main() -> None:
    body = build()
    generated = "\n".join(f"{sel}{{{decls}}}" for sel, decls in toon.RULES.items())
    tracks = "\n".join(f"{sel}{{animation:{','.join(f'{n} {T:g}s linear infinite' for n in names)}}}" for sel, names in TRACKS.items())
    css = "\n\n".join([BASE_CSS.strip(), "/* ---------- generated geometry ---------- */\n" + generated,
                       "/* ---------- timeline: one clock, many tracks ---------- */\n" + tracks, "\n".join(KEYFRAMES)])
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Oracle of Omaha — CSS 단편 애니메이션</title>
<!-- Generated by build.py. Pure HTML + CSS: no JavaScript, no SVG, no images. -->
<style>
{css}
</style>
</head>
<body>
<main class="stage" aria-label="워런 버핏의 일생을 다룬 75초짜리 CSS 단편 애니메이션">
{body}
</main>
</body>
</html>
"""
    out = Path(__file__).with_name("index.html")
    out.write_text(html, encoding="utf-8")
    n_el = sum(html.count(t) for t in ("<div", "<i ", "<b>", "<label", "<span", "<p "))
    print(f"wrote {out.name}: {len(html) / 1024:.0f} KB, ~{n_el} elements, {len(CUTS)} shots, {len(KEYFRAMES)} tracks, {T:g}s")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""워런 버핏 캐릭터 SVG 생성기 (만화책풍, 반측면 캐리커처).

레퍼런스 사진에서 뽑은 특징:
  넓고 높은 이마, 옆으로 뻗친 흰 머리, 낮게 걸친 얇은 금속테 안경,
  처진 눈꺼풀과 작은 눈, 크고 둥근 코, 얇은 입술의 비대칭 미소,
  깊은 팔자 주름과 늘어진 볼, 큰 귀, 붉은 혈색, 줄무늬 정장과 점무늬 붉은 넥타이.
작풍: 색 조명(청록·자홍 림라이트), 면 분할 음영, 망점, 빗금, 어긋난 색판.

모든 도형은 path/circle만 쓰고 필터·클립·그라디언트를 쓰지 않는다
(Manim의 SVGMobject가 그대로 읽을 수 있어야 하기 때문).

사용: python3 build_character.py  → 같은 폴더에 buffett-elder*.svg 생성
"""
import math
import os

INK = "#1a0b2e"
SKIN = "#f4a88c"
SKIN_HI = "#ffd3b0"
SKIN_SH = "#c9507f"
SKIN_DEEP = "#7b2d86"
BLUSH = "#ff7d86"
HAIR = "#f6f3ec"
HAIR_SH = "#b6a6ea"
CYAN = "#19c3f5"
MAGENTA = "#ff2e88"
YELLOW = "#ffd400"
NAVY = "#1b1f3b"
NAVY_HI = "#2b3470"
STRIPE = "#5564c8"
PAPER = "#fbfbf6"
PAPER_SH = "#cbbdf3"
RED = "#e4002b"
RED_SH = "#9b0033"

W, H = 800, 900


# ---------- 도형 도우미 ----------
def _unit(ax, ay, bx, by):
    d = math.hypot(bx - ax, by - ay) or 1.0
    return (bx - ax) / d, (by - ay) / d, d


def rpath(pts, r=14, closed=True):
    """꼭짓점을 둥글린 다각형 경로. 점은 (x, y) 또는 (x, y, r)."""
    n = len(pts)
    P = [(p[0], p[1], (p[2] if len(p) > 2 else r)) for p in pts]
    segs = []
    for i in range(n):
        x, y, rr = P[i]
        if not closed and i in (0, n - 1):
            segs.append(("pt", x, y))
            continue
        px, py, _ = P[(i - 1) % n]
        nx, ny, _ = P[(i + 1) % n]
        ux, uy, d0 = _unit(x, y, px, py)
        vx, vy, d1 = _unit(x, y, nx, ny)
        a = min(rr, d0 / 2)
        b = min(rr, d1 / 2)
        segs.append(("q", x + ux * a, y + uy * a, x, y, x + vx * b, y + vy * b))
    out = []
    for i, s in enumerate(segs):
        if s[0] == "pt":
            out.append(("M" if i == 0 else "L") + f" {s[1]:.1f} {s[2]:.1f}")
        else:
            out.append(("M" if i == 0 else "L") + f" {s[1]:.1f} {s[2]:.1f} Q {s[3]:.1f} {s[4]:.1f} {s[5]:.1f} {s[6]:.1f}")
    return " ".join(out) + (" Z" if closed else "")


def shape(pts, fill, r=14, stroke=None, sw=0, sid=None, op=None):
    a = f'd="{rpath(pts, r)}" fill="{fill}"'
    if stroke:
        a += f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"'
    if op is not None:
        a += f' fill-opacity="{op}"'
    if sid:
        a = f'id="{sid}" ' + a
    return f"<path {a}/>"


def line(d, sw=5, color=INK, sid=None):
    i = f'id="{sid}" ' if sid else ""
    return f'<path {i}d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'


def inside(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i][0], poly[i][1]
        x2, y2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def halftone(poly, color, spacing=15, rmax=6.0, rmin=0.8, direction=(1, 0)):
    """다각형 안을 망점으로 채운다. direction 쪽으로 갈수록 점이 커진다."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    dx, dy = direction
    dl = math.hypot(dx, dy)
    dx, dy = dx / dl, dy / dl
    proj = [p[0] * dx + p[1] * dy for p in poly]
    lo, hi = min(proj), max(proj)
    out = []
    j = 0
    y = min(ys)
    while y <= max(ys):
        x = min(xs) + (spacing / 2 if j % 2 else 0)
        while x <= max(xs):
            if inside(x, y, poly):
                t = ((x * dx + y * dy) - lo) / ((hi - lo) or 1)
                rad = rmin + (rmax - rmin) * t
                if rad >= 1.0:
                    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="{color}"/>')
            x += spacing
        y += spacing * 0.5
        j += 1
    return "".join(out)


def stripes(poly, color, spacing=26, sw=2.5, slope=0.08):
    """다각형 안쪽에만 세로 줄무늬를 그린다."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    out = []
    x0 = min(xs) - 100
    while x0 < max(xs) + 100:
        run = None
        y = min(ys)
        while y <= max(ys) + 4:
            x = x0 + (y - min(ys)) * slope
            ok = y <= max(ys) and inside(x, y, poly)
            if ok and run is None:
                run = (x, y)
            if not ok and run is not None:
                out.append(f'<path d="M {run[0]:.1f} {run[1]:.1f} L {x:.1f} {y:.1f}" fill="none" stroke="{color}" stroke-width="{sw}"/>')
                run = None
            y += 4
        x0 += spacing
    return "".join(out)


def shift(pts, dx, dy):
    return [(p[0] + dx, p[1] + dy) + tuple(p[2:]) for p in pts]


# ---------- 형태 정의 ----------
SUIT = [(60, 900, 0), (72, 800), (128, 716), (250, 664), (334, 636), (524, 636), (612, 668), (702, 722), (742, 804), (748, 900, 0)]
FACE = [(256, 300), (300, 150), (400, 104), (500, 118), (572, 180), (600, 270), (608, 320), (590, 352), (604, 408),
        (598, 470), (582, 532), (542, 592), (482, 624), (400, 630), (322, 604), (270, 552), (250, 470), (244, 380)]
EAR = [(254, 340), (222, 330), (196, 362), (200, 424), (220, 476), (250, 492), (266, 450)]
TUFT = [(306, 212, 10), (272, 250, 14), (264, 300, 14), (258, 348, 10), (230, 336, 12), (204, 350, 8), (178, 322, 14),
        (190, 298, 10), (160, 272, 8), (192, 250, 14), (176, 214, 8), (218, 204, 14), (220, 166, 8), (262, 166, 14),
        (286, 128, 8), (332, 150, 12)]
TOP = [(306, 212, 10), (332, 150, 12), (286, 128, 8), (334, 100, 16), (378, 104, 14), (398, 76, 8), (444, 90, 16),
       (488, 70, 8), (522, 96, 16), (566, 96, 8), (586, 140, 14), (618, 168, 8), (606, 216, 10), (580, 188, 12),
       (540, 172, 14), (470, 162, 14), (400, 170, 14), (350, 188, 12)]
FAR_TUFT = [(596, 212, 6), (630, 206, 4), (620, 250, 6), (644, 282, 4), (614, 300, 6), (606, 322, 6), (596, 270, 8)]


def body():
    o = []
    o.append(shape(SUIT, NAVY, r=26, stroke=INK, sw=8, sid="suit"))
    o.append(stripes(SUIT, STRIPE))
    o.append(shape([(60, 900, 0), (72, 800), (128, 716), (250, 664), (206, 722), (150, 794), (126, 900, 0)], CYAN, r=22, sid="suit-rim-cyan"))
    o.append(shape([(640, 682), (702, 722), (742, 804), (748, 900, 0), (712, 900, 0), (706, 808), (672, 738)], MAGENTA, r=20, sid="suit-rim-magenta"))
    o.append(halftone([(126, 900), (150, 794), (206, 722), (250, 664), (300, 680), (250, 760), (220, 900)], CYAN, spacing=18, rmax=6.5, direction=(-1, 0)))
    o.append(halftone([(712, 900), (706, 808), (672, 738), (640, 682), (590, 700), (628, 790), (640, 900)], MAGENTA, spacing=18, rmax=6.5, direction=(1, 0)))
    o.append(shape([(356, 636, 0), (524, 636, 0), (502, 900, 0), (384, 900, 0)], PAPER, r=0, stroke=INK, sw=6, sid="shirt"))
    o.append(shape([(356, 636, 0), (420, 636, 0), (410, 900, 0), (384, 900, 0)], PAPER_SH, r=0))
    tie = [(426, 712, 2), (464, 710, 2), (490, 900, 0), (406, 900, 0)]
    o.append(shape(tie, RED, r=2, stroke=INK, sw=6, sid="tie"))
    o.append(shape([(448, 711, 0), (464, 710, 2), (490, 900, 0), (456, 900, 0)], RED_SH, r=0))
    o.append(halftone(tie, YELLOW, spacing=22, rmax=3.6, rmin=3.6, direction=(0, 1)))
    o.append(shape([(416, 668, 6), (470, 662, 6), (464, 712, 4), (426, 716, 4)], RED, r=4, stroke=INK, sw=6, sid="tie-knot"))
    o.append(shape([(338, 642, 4), (288, 722, 8), (372, 900, 0), (408, 900, 0), (394, 764, 6)], NAVY_HI, r=6, stroke=INK, sw=6, sid="lapel-near"))
    o.append(shape([(522, 640, 4), (568, 712, 8), (502, 900, 0), (488, 900, 0), (490, 764, 6)], NAVY_HI, r=6, stroke=INK, sw=6, sid="lapel-far"))
    o.append(shape([(350, 606, 6), (432, 682, 4), (392, 730, 4), (330, 660, 8)], PAPER, r=6, stroke=INK, sw=6, sid="collar-near"))
    o.append(shape([(522, 606, 6), (448, 680, 4), (488, 726, 4), (542, 656, 8)], PAPER, r=6, stroke=INK, sw=6, sid="collar-far"))
    # 구겨진 정장의 빗금
    for i in range(5):
        x = 170 + i * 16
        o.append(line(f"M {x} {800 + i * 6} L {x + 26} {846 + i * 6}", sw=3.5))
    for i in range(4):
        x = 600 + i * 15
        o.append(line(f"M {x} {770 + i * 8} L {x - 22} {812 + i * 8}", sw=3.5))
    return "".join(o)


def eyes(kind):
    o = []
    if kind == "open":
        o.append(shape([(370, 364, 4), (394, 350), (426, 354), (440, 368, 4), (412, 378), (386, 376)], PAPER, r=8))
        o.append(f'<circle cx="406" cy="364" r="10" fill="#2463d6"/><circle cx="407" cy="364" r="5.5" fill="{INK}"/><circle cx="403" cy="360" r="2.6" fill="#ffffff"/>')
        o.append(shape([(518, 360, 4), (540, 348), (566, 352), (576, 364, 4), (554, 373), (532, 372)], PAPER, r=7))
        o.append(f'<circle cx="550" cy="360" r="9" fill="#2463d6"/><circle cx="551" cy="360" r="5" fill="{INK}"/><circle cx="547" cy="356" r="2.4" fill="#ffffff"/>')
        o.append(line("M 364 366 Q 396 338 442 366", sw=7, sid="lid-near"))
        o.append(line("M 512 362 Q 542 336 580 362", sw=7, sid="lid-far"))
    else:  # 웃느라 감긴 눈 / 깜빡임
        o.append(line("M 366 368 Q 402 346 442 368", sw=7.5, sid="lid-near"))
        o.append(line("M 514 364 Q 546 344 580 364", sw=7.5, sid="lid-far"))
    o.append(line("M 358 350 Q 398 324 448 350", sw=3.2))
    o.append(line("M 508 348 Q 544 324 584 348", sw=3.2))
    o.append(line("M 376 390 Q 406 402 440 386", sw=3.2))
    o.append(line("M 522 386 Q 550 396 576 382", sw=3.2))
    o.append(line("M 356 366 L 336 356 M 354 376 L 334 382", sw=3.2, sid="crow-feet"))
    return f'<g id="eyes">{"".join(o)}</g>'


def mouth(kind):
    o = []
    if kind == "smile":
        o.append(shape([(390, 528, 3), (440, 540), (500, 540), (556, 514, 3), (544, 554), (502, 576), (440, 574), (404, 554)], "#6d1035", r=10, stroke=INK, sw=6))
        o.append(shape([(408, 538, 3), (440, 547, 6), (500, 547, 6), (542, 528, 3), (536, 548), (500, 559), (440, 559), (414, 550)], PAPER, r=5))
        o.append(line("M 440 548 L 440 558 M 470 549 L 470 559 M 500 548 L 500 558", sw=2.2))
        o.append(line("M 384 522 L 392 530 M 562 508 L 554 516", sw=5))
    elif kind == "talk":
        o.append(shape([(404, 530, 4), (440, 524), (500, 522), (540, 524, 4), (536, 566), (500, 590), (444, 590), (410, 566)], "#6d1035", r=14, stroke=INK, sw=6))
        o.append(shape([(416, 534, 3), (440, 531, 4), (500, 529, 4), (530, 532, 3), (526, 546), (500, 549), (440, 550), (420, 547)], PAPER, r=4))
        o.append(shape([(436, 572), (470, 562), (508, 570), (500, 586), (446, 586)], "#ff5d7a", r=10))
    else:  # calm: 다문 입의 잔잔한 미소
        o.append(line("M 398 540 Q 440 556 500 552 Q 536 548 556 526", sw=7))
        o.append(line("M 388 532 L 398 542 M 562 518 L 554 528", sw=5))
        o.append(line("M 446 572 Q 474 580 504 572", sw=3.2))
    return f'<g id="mouth">{"".join(o)}</g>'


def head(eye_kind, mouth_kind):
    o = []
    o.append(shape(FAR_TUFT, HAIR, r=5, stroke=INK, sw=6, sid="hair-far"))
    o.append(shape([(322, 566), (544, 584), (524, 652), (440, 684), (346, 644)], SKIN_DEEP, r=10, stroke=INK, sw=6, sid="neck"))
    # 귀
    o.append(shape(EAR, SKIN, r=16, stroke=INK, sw=7, sid="ear"))
    o.append(shape([(222, 330), (196, 362), (200, 424), (220, 476), (224, 440), (214, 396), (218, 356)], CYAN, r=10))
    o.append(line("M 244 366 Q 218 372 224 410 Q 230 440 248 452", sw=4))
    # 얼굴
    o.append(shape(FACE, SKIN, r=34, stroke=INK, sw=8, sid="face"))
    o.append(shape([(330, 194), (420, 150), (500, 160), (544, 212), (522, 272), (430, 288), (350, 278), (318, 236)], SKIN_HI, r=30, sid="face-light"))
    far_sh = [(574, 190), (598, 270), (606, 320), (588, 352), (602, 408), (596, 470), (580, 530), (540, 590),
              (482, 622), (522, 562), (552, 500), (562, 440), (554, 400), (562, 350), (568, 300), (558, 240)]
    o.append(shape(far_sh, SKIN_SH, r=14, sid="face-shadow"))
    o.append(halftone([(520, 200), (574, 190), (558, 300), (554, 400), (552, 500), (522, 562), (486, 566), (508, 480), (502, 400), (512, 300)],
                      SKIN_SH, spacing=15, rmax=6.2, direction=(1, 0)))
    o.append(shape([(268, 548), (322, 604), (400, 630), (482, 624), (542, 592), (500, 602), (420, 608), (340, 586), (292, 536)], SKIN_SH, r=14, sid="jaw-shadow"))
    o.append(shape([(244, 380), (250, 470), (270, 552), (304, 590), (288, 546), (270, 470), (262, 386)], CYAN, r=10, sid="face-rim-cyan"))
    # 볼의 홍조 (망점)
    o.append(halftone([(308, 420), (350, 404), (400, 420), (412, 468), (380, 504), (330, 500), (300, 462)], BLUSH, spacing=14, rmax=5.6, rmin=2.0, direction=(0, 1)))
    # 이마 주름
    o.append(line("M 356 232 Q 440 208 534 228", sw=3.6))
    o.append(line("M 370 256 Q 446 236 528 252", sw=3.6))
    o.append(line("M 392 280 Q 452 266 512 278", sw=3.2))
    # 눈두덩 그늘
    o.append(shape([(346, 330), (400, 318), (452, 332), (446, 352), (398, 338), (356, 352)], SKIN_SH, r=10, op=0.55))
    o.append(shape([(504, 330), (544, 318), (590, 330), (584, 350), (544, 338), (510, 350)], SKIN_DEEP, r=10, op=0.45))
    o.append(eyes(eye_kind))
    # 코
    o.append(shape([(470, 352), (494, 354), (520, 430), (550, 458), (542, 486), (506, 494), (468, 494), (450, 474), (464, 440)], SKIN_HI, r=16, sid="nose-plane"))
    o.append(shape([(504, 452), (530, 448), (544, 464), (538, 482), (512, 486), (498, 470)], "#ff9c8e", r=12, sid="nose-blush"))
    o.append(shape([(462, 496), (542, 490), (530, 510), (480, 514)], SKIN_SH, r=8))
    o.append(line("M 490 358 L 516 428 Q 554 446 546 474 Q 538 496 506 492", sw=6.5, sid="nose-line"))
    o.append(line("M 472 492 Q 454 486 458 464", sw=5.5))
    o.append(shape([(484, 484), (506, 478), (514, 490), (494, 495)], INK, r=5))
    # 팔자 주름, 볼, 턱
    o.append(line("M 456 484 Q 398 502 384 552", sw=5.5, sid="fold-near"))
    o.append(line("M 548 486 Q 576 508 564 548", sw=5.5, sid="fold-far"))
    o.append(line("M 294 498 Q 288 562 338 590", sw=4.5))
    o.append(line("M 440 600 Q 470 610 502 598", sw=4))
    for i in range(5):
        o.append(line(f"M {300 + i * 13} {528 + i * 9} L {318 + i * 13} {512 + i * 9}", sw=3))
    for i in range(4):
        o.append(line(f"M {560 + i * 8} {428 + i * 12} L {578 + i * 6} {420 + i * 12}", sw=3))
    o.append(mouth(mouth_kind))
    # 눈썹
    o.append(shape([(334, 320, 3), (380, 294, 6), (440, 298, 6), (464, 318, 3), (430, 312, 6), (386, 312, 6), (344, 332, 3)], HAIR, r=5, stroke=INK, sw=4.5, sid="brow-near"))
    o.append(shape([(500, 316, 3), (540, 294, 6), (590, 304, 6), (602, 322, 3), (566, 310, 6), (530, 312, 6), (506, 328, 3)], HAIR, r=5, stroke=INK, sw=4.5, sid="brow-far"))
    # 안경 (얇은 금속테, 코에 낮게 걸침)
    g = []
    g.append(shape([(328, 334), (456, 330), (460, 410), (336, 416)], "#bfefff", r=30, stroke=INK, sw=6, sid="lens-near", op=0.22))
    g.append(shape([(500, 330), (602, 326), (606, 402), (506, 408)], "#bfefff", r=28, stroke=INK, sw=6, sid="lens-far", op=0.22))
    g.append(shape([(346, 344, 3), (384, 342, 3), (352, 392, 3)], "#ffffff", r=3, op=0.75))
    g.append(shape([(514, 338, 3), (544, 337, 3), (518, 378, 3)], "#ffffff", r=3, op=0.75))
    g.append(line("M 458 364 Q 480 348 502 362", sw=6))
    g.append(line("M 330 356 L 256 376", sw=6))
    g.append(line("M 330 344 Q 392 326 456 340", sw=3, color=YELLOW))
    g.append(line("M 502 340 Q 552 324 602 336", sw=3, color=YELLOW))
    o.append(f'<g id="glasses">{"".join(g)}</g>')
    # 머리카락 (얼굴 위로 덮임)
    o.append(shape(TUFT, HAIR, r=6, stroke=INK, sw=7, sid="hair-tuft"))
    o.append(shape([(160, 272, 8), (192, 250, 14), (176, 214, 8), (218, 204, 14), (220, 166, 8), (238, 170, 6), (234, 214, 8), (206, 224, 8), (218, 256, 8), (190, 274, 8)], CYAN, r=8))
    o.append(shape([(258, 348, 10), (230, 336, 12), (204, 350, 8), (178, 322, 14), (190, 298, 10), (224, 306, 8), (244, 320, 8), (264, 300, 10)], HAIR_SH, r=8))
    o.append(shape(TOP, HAIR, r=8, stroke=INK, sw=7, sid="hair-top"))
    o.append(shape([(488, 70, 8), (522, 96, 16), (566, 96, 8), (586, 140, 14), (618, 168, 8), (606, 216, 10), (580, 188, 10), (540, 172, 14), (500, 166, 10), (530, 140, 8), (512, 112, 6)], HAIR_SH, r=6))
    o.append(line("M 318 172 Q 380 126 462 128", sw=3.6))
    o.append(line("M 344 190 Q 410 148 500 148", sw=3.6))
    o.append(line("M 282 232 Q 258 262 262 300", sw=3.6))
    o.append(line("M 236 232 Q 222 262 232 296", sw=3.2))
    return "".join(o)


def misreg():
    """어긋난 색판: 윤곽선의 청록·자홍 사본."""
    o = []
    for color, dx, dy in ((CYAN, -9, -4), (MAGENTA, 9, 5)):
        for pts, r in ((SUIT, 26), (FACE, 34), (TUFT, 6), (TOP, 8), (EAR, 16)):
            o.append(f'<path d="{rpath(shift(pts, dx, dy), r)}" fill="none" stroke="{color}" stroke-width="7" stroke-linejoin="round"/>')
    return "".join(o)


def build(eye_kind="open", mouth_kind="smile"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<g id="misreg">{misreg()}</g>'
            f'<g id="body">{body()}</g>'
            f'<g id="head">{head(eye_kind, mouth_kind)}</g>'
            f"</svg>\n")


VARIANTS = {
    "buffett-elder.svg": ("open", "smile"),
    "buffett-elder-laugh.svg": ("closed", "smile"),
    "buffett-elder-talk.svg": ("open", "talk"),
    "buffett-elder-calm.svg": ("open", "calm"),
    "buffett-elder-rest.svg": ("closed", "calm"),
}

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for name, (e, m) in VARIANTS.items():
        with open(os.path.join(here, name), "w") as f:
            f.write(build(e, m))
        print("wrote", name)

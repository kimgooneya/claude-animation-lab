#!/usr/bin/env python3
"""워런 버핏 캐릭터 생성기 v3 (영화 「스파이더맨: 어크로스 더 유니버스」풍 조형).

조형 원칙
  - 전체 외곽선 없음. 형태는 색 조명과 면 분할로 만든다.
  - 잉크선은 눈꺼풀·코·주름 등에만, 굵기가 변하는 선으로 넣는다.
  - 조명: 왼쪽 앞 따뜻한 주광, 오른쪽 뒤 자홍 림라이트, 왼쪽 뒤 청록 반사광, 그 사이 보라 그림자.
  - 질감: 거친 가장자리, 종이 입자, 망점, 빗금, 어긋난 잉크선, 색수차.

레퍼런스 사진에서 뽑은 버핏의 특징
  넓고 높은 이마, 귀 위로 뻗친 흰 머리, 낮게 걸친 얇은 금속테 안경, 처진 눈꺼풀과 작은 눈,
  크고 둥근 코, 얇은 입술의 비대칭 미소, 깊은 팔자 주름과 늘어진 볼, 큰 귀, 줄무늬 정장, 점무늬 붉은 넥타이.

출력: svg/ 폴더에 필터가 포함된 SVG. render_sprites.js가 이를 투명 PNG로 굽는다.
"""
import math
import os

W, H = 1000, 1200

INK = "#160a2b"
SK_HI = "#ffcfa3"
SK_MID = "#ee9478"
SK_SH = "#b0447a"
SK_CORE = "#4a1c66"
PINK = "#ff4fa3"
PINK_HOT = "#ffc2df"
CYAN = "#35d6ff"
HAIR_HI = "#fffaf0"
HAIR_MID = "#d9d2f2"
HAIR_SH = "#8f7fd6"
HAIR_CORE = "#4b3a9e"
SUIT = "#14122e"
SUIT_PLANE = "#232a66"
STRIPE = "#4d5bd0"
SHIRT = "#f4efff"
SHIRT_SH = "#a99be8"
TIE = "#ff2748"
TIE_SH = "#99103f"
YELLOW = "#ffd400"


# ---------- 기하 도우미 ----------
def _unit(ax, ay, bx, by):
    d = math.hypot(bx - ax, by - ay) or 1.0
    return (bx - ax) / d, (by - ay) / d, d


def rpath(pts, r=14):
    n = len(pts)
    P = [(p[0], p[1], (p[2] if len(p) > 2 else r)) for p in pts]
    out = []
    for i in range(n):
        x, y, rr = P[i]
        px, py, _ = P[(i - 1) % n]
        nx, ny, _ = P[(i + 1) % n]
        ux, uy, d0 = _unit(x, y, px, py)
        vx, vy, d1 = _unit(x, y, nx, ny)
        a, b = min(rr, d0 / 2), min(rr, d1 / 2)
        out.append(("M" if i == 0 else "L") + f" {x + ux * a:.1f} {y + uy * a:.1f} Q {x:.1f} {y:.1f} {x + vx * b:.1f} {y + vy * b:.1f}")
    return " ".join(out) + " Z"


def plane(pts, fill, r=14, op=None, sid=None):
    a = f'd="{rpath(pts, r)}" fill="{fill}"'
    if op is not None:
        a += f' fill-opacity="{op}"'
    if sid:
        a = f'id="{sid}" ' + a
    return f"<path {a}/>"


def _spline(pts, per=14):
    """Catmull-Rom 스플라인으로 점들을 부드럽게 잇는다."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in range(per):
            t = s / per
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def ink(pts, w=6, color=INK, tin=0.3, tout=0.4, op=None):
    """굵기가 변하는 잉크선. 양 끝이 가늘어진다."""
    S = _spline(pts)
    n = len(S)
    left, right = [], []
    for i, (x, y) in enumerate(S):
        ax, ay = S[max(i - 1, 0)]
        bx, by = S[min(i + 1, n - 1)]
        ux, uy, _ = _unit(ax, ay, bx, by)
        t = i / (n - 1)
        k = min(1.0, t / tin if tin > 0 else 1.0) ** 0.7 * min(1.0, (1 - t) / tout if tout > 0 else 1.0) ** 0.7
        h = max(0.25, w / 2 * k)
        left.append((x - uy * h, y + ux * h))
        right.append((x + uy * h, y - ux * h))
    poly = left + right[::-1]
    d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in poly) + " Z"
    o = f' fill-opacity="{op}"' if op is not None else ""
    return f'<path d="{d}" fill="{color}"{o}/>'


def inside(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i][0], poly[i][1]
        x2, y2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def dots(poly, color, spacing=15, rmax=6.0, rmin=0.8, direction=(1, 0), op=None):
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
                    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}"/>')
            x += spacing
        y += spacing * 0.5
        j += 1
    o = f' fill-opacity="{op}"' if op is not None else ""
    return f'<g fill="{color}"{o}>{"".join(out)}</g>'


def hatch(poly, color=INK, spacing=11, sw=2.4, slope=-1.0, op=0.55):
    """다각형 안쪽에만 평행 빗금을 그린다."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    span = (max(ys) - min(ys)) * abs(slope) + 20
    out = []
    x0 = min(xs) - span
    while x0 < max(xs) + span:
        run = None
        y = min(ys)
        while y <= max(ys) + 3:
            x = x0 + (y - min(ys)) * slope
            ok = y <= max(ys) and inside(x, y, poly)
            if ok and run is None:
                run = (x, y)
            if not ok and run is not None:
                out.append(f"M {run[0]:.1f} {run[1]:.1f} L {x:.1f} {y:.1f}")
                run = None
            y += 3
        x0 += spacing
    return f'<path d="{" ".join(out)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-opacity="{op}"/>'


# ---------- 형태 ----------
SUIT_POLY = [(40, 1200, 0), (60, 1040), (130, 930), (280, 850), (400, 800), (640, 800), (760, 850), (900, 930), (950, 1040), (965, 1200, 0)]
FACE = [(372, 300), (400, 210), (500, 160), (610, 170), (685, 230), (706, 310), (714, 362), (694, 396), (708, 456),
        (696, 540), (664, 612), (606, 672), (540, 692), (450, 672), (396, 618), (366, 540), (356, 440), (360, 360)]
EAR = [(372, 372), (338, 360), (312, 396), (316, 462), (338, 518), (366, 528), (380, 480)]
TUFT = [(420, 236, 10), (384, 280), (376, 340), (372, 372, 8), (338, 360, 10), (306, 384, 8), (270, 352, 12), (286, 320, 8),
        (246, 292, 8), (284, 268, 12), (262, 224, 8), (310, 214, 12), (306, 170, 8), (354, 170, 12), (378, 130, 8), (430, 160, 10)]
TOP = [(420, 236, 10), (430, 160, 10), (378, 130, 8), (432, 100, 14), (480, 108, 12), (504, 76, 8), (556, 92, 14), (604, 70, 8),
       (642, 100, 14), (690, 100, 8), (708, 150, 12), (742, 180, 8), (728, 234, 10), (700, 204, 12), (656, 186, 14),
       (580, 176, 14), (505, 186, 14), (450, 206, 12)]
FAR_TUFT = [(718, 232, 8), (752, 226, 6), (742, 272, 8), (766, 304, 6), (734, 322, 8), (724, 346, 6), (714, 300, 8)]


def body():
    o = []
    o.append(plane(SUIT_POLY, SUIT, r=30))
    o.append(plane([(130, 930), (280, 850), (400, 800), (404, 806), (340, 900), (230, 968), (170, 1010)], SUIT_PLANE, r=18))
    o.append(plane([(640, 800), (760, 850), (840, 900), (760, 940), (690, 892)], SUIT_PLANE, r=18, op=0.7))
    o.append(hatch(SUIT_POLY, STRIPE, spacing=30, sw=3, slope=0.07, op=0.75))
    # 림라이트
    o.append(plane([(40, 1200, 0), (60, 1040), (130, 930), (280, 850), (232, 905), (150, 985), (105, 1080), (96, 1200, 0)], CYAN, r=22))
    o.append(dots([(96, 1200), (105, 1080), (150, 985), (232, 905), (300, 880), (250, 1000), (210, 1200)], CYAN, spacing=19, rmax=7, direction=(-1, 0)))
    o.append(plane([(760, 850), (900, 930), (950, 1040), (965, 1200, 0), (925, 1200, 0), (912, 1050), (868, 958), (770, 890)], PINK, r=22))
    o.append(plane([(800, 872), (900, 930), (950, 1040), (962, 1160), (944, 1050), (892, 944)], PINK_HOT, r=16))
    o.append(dots([(925, 1200), (912, 1050), (868, 958), (770, 890), (720, 900), (800, 1010), (830, 1200)], PINK, spacing=19, rmax=7, direction=(1, 0)))
    # 셔츠, 넥타이, 깃
    o.append(plane([(430, 790, 0), (630, 790, 0), (600, 1200, 0), (470, 1200, 0)], SHIRT, r=0))
    o.append(plane([(430, 790, 0), (510, 790, 0), (496, 1200, 0), (470, 1200, 0)], SHIRT_SH, r=0))
    tie = [(514, 876, 2), (560, 872, 2), (592, 1200, 0), (488, 1200, 0)]
    o.append(plane(tie, TIE, r=2))
    o.append(plane([(540, 874, 0), (560, 872, 2), (592, 1200, 0), (548, 1200, 0)], TIE_SH, r=0))
    o.append(dots(tie, YELLOW, spacing=24, rmax=4, rmin=4, direction=(0, 1)))
    o.append(plane([(504, 820, 6), (566, 814, 6), (560, 872, 4), (514, 878, 4)], TIE, r=4))
    o.append(plane([(540, 818, 2), (566, 814, 6), (560, 872, 4), (544, 874, 2)], TIE_SH, r=3))
    o.append(plane([(404, 806, 4), (340, 900, 8), (446, 1200, 0), (488, 1200, 0), (470, 960, 6)], SUIT_PLANE, r=6))
    o.append(plane([(634, 802, 4), (690, 892, 8), (600, 1200, 0), (592, 1200, 0), (588, 960, 6)], "#1b1f52", r=6))
    o.append(plane([(408, 742, 6), (512, 836, 4), (462, 890, 4), (384, 812, 8)], SHIRT, r=6))
    o.append(plane([(408, 742, 6), (440, 772, 4), (420, 850, 4), (384, 812, 8)], CYAN, r=6, op=0.55))
    o.append(plane([(628, 748, 6), (540, 836, 4), (584, 884, 4), (650, 806, 8)], SHIRT_SH, r=6))
    o.append(plane([(628, 748, 6), (650, 806, 8), (636, 826, 4), (616, 778, 4)], PINK, r=5))
    # 잉크선: 깃과 라펠, 구김
    o.append(ink([(404, 806), (346, 898), (400, 1060), (446, 1196)], w=7))
    o.append(ink([(634, 802), (688, 892), (640, 1060), (600, 1196)], w=6))
    o.append(ink([(408, 742), (512, 836), (462, 890), (386, 814)], w=5))
    o.append(ink([(628, 748), (540, 836), (584, 884), (650, 808)], w=5))
    o.append(ink([(514, 878), (500, 1040), (490, 1196)], w=4))
    for i in range(5):
        x = 190 + i * 20
        o.append(ink([(x, 1010 + i * 8), (x + 14, 1040 + i * 8), (x + 34, 1068 + i * 8)], w=4))
    for i in range(4):
        x = 800 + i * 18
        o.append(ink([(x, 990 + i * 10), (x - 12, 1020 + i * 10), (x - 28, 1048 + i * 10)], w=4))
    return "".join(o)


def eyes(kind):
    o = []
    if kind == "open":
        o.append(plane([(488, 415, 4), (514, 404), (552, 405), (570, 417, 4), (540, 427), (506, 426)], "#fff6ea", r=8))
        o.append('<circle cx="531" cy="414" r="10.5" fill="#3b82f6"/><circle cx="532" cy="414" r="5.8" fill="%s"/><circle cx="527" cy="411" r="2.6" fill="#ffffff"/>' % INK)
        o.append(plane([(474, 420, 3), (503, 401), (547, 399), (580, 419, 3), (584, 396), (520, 376), (468, 398)], SK_MID, r=8))
        o.append(plane([(642, 409, 4), (660, 400), (690, 401), (702, 411, 4), (680, 420), (654, 419)], "#f3d9f0", r=7))
        o.append('<circle cx="675" cy="409" r="9.5" fill="#3b82f6"/><circle cx="676" cy="409" r="5.2" fill="%s"/><circle cx="671" cy="406" r="2.4" fill="#ffffff"/>' % INK)
        o.append(plane([(630, 414, 3), (655, 396), (687, 395), (710, 412, 3), (710, 392), (666, 374), (628, 394)], SK_SH, r=8))
        o.append(ink([(474, 420), (503, 401), (547, 399), (580, 419)], w=9, tin=0.15, tout=0.25))
        o.append(ink([(630, 414), (655, 396), (687, 395), (710, 412)], w=9, tin=0.15, tout=0.25))
    else:
        o.append(ink([(478, 412), (528, 400), (578, 416)], w=9, tin=0.2, tout=0.3))
        o.append(ink([(634, 408), (672, 398), (708, 410)], w=9, tin=0.2, tout=0.3))
    o.append(ink([(468, 396), (520, 372), (584, 394)], w=4))
    o.append(ink([(628, 392), (666, 372), (710, 390)], w=4))
    o.append(ink([(472, 446), (522, 461), (582, 444)], w=3.6))
    o.append(ink([(632, 442), (668, 453), (706, 438)], w=3.6))
    o.append(ink([(454, 408), (440, 402), (428, 398)], w=3.4))
    o.append(ink([(452, 420), (440, 422), (426, 426)], w=3.4))
    return f'<g id="eyes">{"".join(o)}</g>'


def mouth(kind):
    o = []
    if kind == "smile":
        o.append(plane([(504, 586, 3), (560, 600), (620, 600), (674, 566, 3), (660, 612), (620, 640), (560, 640), (520, 616)], "#5a0f3a", r=12))
        o.append(plane([(524, 598, 3), (560, 608, 6), (620, 608, 6), (660, 583, 3), (652, 606), (620, 621), (560, 621), (530, 611)], "#fff6ea", r=6))
        o.append(ink([(560, 609), (561, 620)], w=2.4) + ink([(590, 610), (591, 621)], w=2.4) + ink([(620, 608), (621, 620)], w=2.4))
        o.append(ink([(496, 580), (560, 602), (620, 602), (680, 562)], w=7, tin=0.12, tout=0.12))
        o.append(ink([(520, 618), (562, 642), (620, 642), (660, 614)], w=4.5))
        o.append(plane([(552, 646), (628, 643), (612, 656), (566, 658)], SK_HI, r=6, op=0.8))
    elif kind == "talk":
        o.append(plane([(520, 588, 4), (560, 580), (626, 578), (662, 584, 4), (656, 628), (620, 656), (562, 656), (526, 628)], "#5a0f3a", r=16))
        o.append(plane([(532, 592, 3), (560, 588, 4), (626, 586, 4), (652, 590, 3), (648, 605), (620, 609), (560, 610), (536, 607)], "#fff6ea", r=4))
        o.append(plane([(552, 636), (590, 625), (632, 633), (620, 652), (564, 652)], "#ff5d86", r=10))
        o.append(ink([(514, 590), (560, 579), (626, 577), (668, 584)], w=6, tin=0.12, tout=0.12))
        o.append(ink([(524, 628), (562, 658), (620, 658), (658, 628)], w=5))
    else:
        o.append(ink([(504, 596), (560, 613), (626, 609), (678, 574)], w=8, tin=0.12, tout=0.15))
        o.append(ink([(552, 634), (590, 642), (626, 632)], w=3.6))
        o.append(plane([(548, 618), (630, 614), (616, 630), (560, 632)], SK_HI, r=6, op=0.6))
    o.append(ink([(492, 576), (498, 584), (506, 590)], w=5))
    o.append(ink([(682, 558), (678, 566)], w=4))
    return f'<g id="mouth">{"".join(o)}</g>'


def head(eye_kind, mouth_kind):
    o = []
    # 먼 쪽 머리카락, 목, 귀
    o.append(plane(FAR_TUFT, HAIR_SH, r=6))
    o.append(plane([(734, 228, 4), (752, 226, 6), (742, 272, 8), (766, 304, 6), (748, 312, 4), (732, 274, 6)], PINK, r=5))
    o.append(plane([(410, 610), (610, 680), (636, 760), (540, 836), (408, 760)], SK_CORE, r=10))
    o.append(plane([(410, 640), (474, 690), (470, 786), (412, 752)], SK_SH, r=10))
    o.append(hatch([(474, 690), (610, 690), (630, 760), (540, 830), (474, 786)], PINK, spacing=12, sw=2.4, slope=-0.9, op=0.5))
    o.append(plane(EAR, SK_MID, r=16))
    o.append(plane([(338, 360), (312, 396), (316, 462), (338, 518), (342, 470), (330, 420), (338, 384)], CYAN, r=10))
    o.append(plane([(346, 396), (366, 404), (368, 470), (350, 486), (340, 440)], SK_SH, r=10))
    o.append(ink([(366, 398), (340, 404), (338, 446), (358, 486)], w=5))
    # 얼굴 기본면
    o.append(plane(FACE, SK_MID, r=34, sid="face"))
    # 밝은 면
    o.append(plane([(418, 232), (505, 182), (610, 192), (660, 252), (640, 330), (560, 350), (450, 345), (404, 300)], SK_HI, r=30))
    o.append(plane([(432, 476), (520, 462), (580, 500), (566, 560), (500, 580), (436, 560), (410, 516)], SK_HI, r=30, op=0.6))
    o.append(plane([(540, 630), (600, 624), (622, 650), (582, 678), (540, 674)], SK_HI, r=14, op=0.85))
    # 그림자 면
    far_sh = [(672, 222), (706, 310), (714, 362), (694, 396), (708, 456), (696, 540), (664, 612), (606, 672), (630, 610),
              (656, 540), (664, 470), (650, 440), (664, 396), (672, 330), (664, 270)]
    o.append(plane(far_sh, SK_SH, r=14))
    o.append(dots([(616, 230), (672, 222), (664, 330), (650, 440), (656, 540), (630, 610), (586, 622), (610, 540), (602, 440), (610, 330)],
                  SK_SH, spacing=15, rmax=6.4, direction=(1, 0)))
    temple = [(372, 300), (406, 300), (422, 360), (402, 432), (366, 442), (360, 360)]
    o.append(plane(temple, SK_SH, r=12))
    o.append(hatch(temple, INK, spacing=10, sw=2.2, slope=-1.0, op=0.45))
    jaw = [(366, 540), (396, 618), (450, 672), (540, 692), (606, 672), (640, 628), (590, 652), (520, 654), (450, 632), (410, 582), (390, 530)]
    o.append(plane(jaw, SK_SH, r=14))
    o.append(dots([(390, 520), (430, 520), (450, 600), (520, 640), (520, 654), (450, 632), (410, 582)], SK_SH, spacing=13, rmax=5, direction=(0, 1)))
    o.append(plane([(462, 366), (530, 356), (592, 368), (588, 392), (528, 378), (468, 392)], SK_SH, r=10, op=0.6))
    o.append(plane([(626, 362), (668, 352), (712, 364), (706, 392), (664, 380), (630, 392)], SK_CORE, r=10, op=0.7))
    # 볼 홍조 (망점)
    o.append(dots([(420, 490), (470, 472), (530, 486), (548, 536), (510, 572), (450, 566), (416, 530)], "#ff5f7a", spacing=14, rmax=5.4, rmin=1.6, direction=(0, 1), op=0.85))
    # 림라이트: 먼 쪽 윤곽의 자홍, 뒤쪽 윤곽의 청록
    o.append(plane([(685, 230), (706, 310), (714, 362), (694, 396), (708, 456), (696, 540), (664, 612), (606, 672), (624, 648),
                    (656, 602), (682, 538), (694, 458), (680, 398), (700, 362), (692, 312), (674, 248)], PINK, r=12))
    o.append(plane([(697, 290), (708, 330), (713, 360), (704, 356), (696, 322)], PINK_HOT, r=5))
    o.append(plane([(700, 440), (706, 470), (698, 530), (688, 548), (694, 480)], PINK_HOT, r=5))
    o.append(plane([(356, 440), (366, 540), (396, 618), (450, 672), (430, 640), (400, 596), (380, 536), (372, 444)], CYAN, r=10))
    # 이마 주름
    o.append(ink([(440, 262), (520, 238), (630, 250)], w=4.4))
    o.append(ink([(452, 290), (530, 268), (626, 278)], w=4.4))
    o.append(ink([(476, 318), (540, 302), (610, 308)], w=3.8))
    o.append(eyes(eye_kind))
    # 코
    o.append(plane([(600, 404), (624, 402), (650, 470), (680, 500), (672, 526), (640, 534), (610, 522), (602, 470)], SK_HI, r=16))
    o.append(plane([(636, 486), (664, 484), (680, 502), (672, 524), (646, 530), (630, 510)], "#ff9a8a", r=12))
    o.append(plane([(600, 536), (674, 529), (660, 550), (612, 554)], SK_SH, r=8))
    o.append(ink([(620, 408), (640, 470), (672, 494), (684, 514), (670, 532), (640, 535)], w=8, tin=0.3, tout=0.2))
    o.append(ink([(614, 534), (596, 524), (600, 500)], w=6))
    o.append(plane([(624, 524), (646, 518), (654, 530), (634, 535)], INK, r=5))
    # 팔자 주름, 볼, 턱
    o.append(ink([(596, 530), (540, 548), (505, 580), (496, 620)], w=7, tin=0.25, tout=0.4))
    o.append(ink([(676, 532), (690, 556), (688, 580)], w=4))
    o.append(ink([(404, 548), (400, 612), (442, 652)], w=5.5))
    o.append(ink([(548, 652), (582, 660), (614, 646)], w=4.4))
    o.append(plane([(540, 612), (622, 606), (606, 624), (552, 628)], SK_SH, r=6, op=0.55))
    # 부분 윤곽 (끊기는 선)
    o.append(ink([(372, 548), (398, 620), (452, 674), (540, 694), (600, 676)], w=6.5, tin=0.2, tout=0.5))
    o.append(mouth(mouth_kind))
    # 눈썹
    o.append(plane([(456, 366, 3), (500, 340, 6), (560, 340, 6), (596, 360, 3), (560, 354, 6), (506, 356, 6), (466, 378, 3)], HAIR_HI, r=5))
    o.append(plane([(622, 358, 3), (660, 338, 6), (706, 346, 6), (718, 362, 3), (684, 352, 6), (652, 354, 6), (628, 370, 3)], HAIR_MID, r=5))
    o.append(ink([(462, 376), (506, 358), (560, 356), (594, 362)], w=4))
    o.append(ink([(626, 368), (652, 356), (686, 354), (716, 362)], w=4))
    # 안경
    g = []
    lens_n = [(452, 378), (590, 372), (594, 460), (460, 468)]
    lens_f = [(622, 372), (716, 366), (720, 448), (628, 454)]
    g.append(plane(lens_n, "#9fe8ff", r=30, op=0.16))
    g.append(plane(lens_f, "#ff9fd0", r=26, op=0.18))
    g.append(plane([(472, 386, 3), (522, 383, 3), (482, 456, 3), (466, 452, 3)], "#ffffff", r=3, op=0.6))
    g.append(plane([(534, 383, 3), (548, 382, 3), (506, 458, 3), (494, 458, 3)], "#ffffff", r=3, op=0.35))
    g.append(plane([(636, 376, 3), (668, 374, 3), (642, 440, 3), (632, 436, 3)], "#ffffff", r=3, op=0.5))
    g.append(f'<path d="{rpath(lens_n, 30)}" fill="none" stroke="{INK}" stroke-width="5.5"/>')
    g.append(f'<path d="{rpath(lens_f, 26)}" fill="none" stroke="{INK}" stroke-width="5.5"/>')
    g.append(ink([(456, 384), (520, 370), (588, 378)], w=4, color=YELLOW))
    g.append(ink([(626, 378), (670, 364), (714, 372)], w=4, color=PINK_HOT))
    g.append(ink([(592, 406), (606, 394), (622, 402)], w=6, tin=0.1, tout=0.1))
    g.append(ink([(454, 398), (410, 408), (372, 420)], w=6, tin=0.1, tout=0.3))
    o.append(f'<g id="glasses">{"".join(g)}</g>')
    # 머리카락
    o.append(plane(TUFT, HAIR_MID, r=8))
    o.append(plane([(246, 292, 8), (284, 268, 12), (262, 224, 8), (310, 214, 12), (306, 170, 8), (326, 172, 6), (322, 220, 8), (290, 232, 8), (304, 270, 8), (274, 296, 8)], CYAN, r=8))
    o.append(plane([(372, 372, 8), (338, 360, 10), (306, 384, 8), (270, 352, 12), (286, 320, 8), (322, 328, 8), (346, 344, 8), (376, 322, 10)], HAIR_SH, r=8))
    o.append(plane([(330, 196), (372, 160), (414, 176), (404, 232), (372, 268), (340, 250)], HAIR_HI, r=12))
    o.append(plane(TOP, HAIR_MID, r=10))
    o.append(plane([(440, 122), (500, 100), (560, 104), (620, 116), (600, 150), (530, 150), (470, 164), (444, 176)], HAIR_HI, r=14))
    o.append(plane([(604, 70, 8), (642, 100, 14), (690, 100, 8), (708, 150, 12), (742, 180, 8), (728, 234, 10), (700, 204, 12), (656, 186, 14), (620, 180, 10), (650, 150, 8), (630, 116, 6)], HAIR_SH, r=7))
    o.append(plane([(690, 100, 8), (708, 150, 12), (742, 180, 8), (728, 234, 10), (718, 196, 8), (696, 160, 8), (680, 122, 6)], PINK, r=6))
    o.append(dots([(560, 104), (620, 116), (650, 150), (620, 180), (580, 176), (560, 150)], HAIR_SH, spacing=13, rmax=5, direction=(1, 0)))
    o.append(ink([(432, 190), (500, 150), (590, 148)], w=4.6))
    o.append(ink([(456, 204), (530, 170), (640, 170)], w=4.6))
    o.append(ink([(396, 262), (374, 296), (376, 340)], w=4.4))
    o.append(ink([(346, 248), (330, 284), (342, 322)], w=4))
    o.append(ink([(430, 162), (424, 200), (420, 236)], w=4))
    return "".join(o)


DEFS = f"""<defs>
<filter id="rough" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="2" seed="7" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="9" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="inkrough" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="2" seed="3" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="finish" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
  <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="11" result="noise"/>
  <feColorMatrix in="noise" type="matrix" values="0.17 0.17 0.17 0 0.72  0.17 0.17 0.17 0 0.72  0.17 0.17 0.17 0 0.72  0 0 0 0 1" result="grain"/>
  <feBlend in="SourceGraphic" in2="grain" mode="multiply" result="tex"/>
  <feComposite in="tex" in2="SourceAlpha" operator="in" result="art"/>
  <feColorMatrix in="art" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r"/>
  <feOffset in="r" dx="-3" dy="-1" result="r2"/>
  <feColorMatrix in="art" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0" result="g"/>
  <feColorMatrix in="art" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0" result="b"/>
  <feOffset in="b" dx="3" dy="1" result="b2"/>
  <feBlend in="r2" in2="g" mode="screen" result="rg"/>
  <feBlend in="rg" in2="b2" mode="screen"/>
</filter>
</defs>"""


def build(part="all", eye_kind="open", mouth_kind="smile"):
    inner = ""
    if part in ("all", "body"):
        inner += f'<g id="body" filter="url(#rough)">{body()}</g>'
    if part in ("all", "head"):
        inner += f'<g id="head" filter="url(#rough)"><g transform="translate(0 84)">{head(eye_kind, mouth_kind)}</g></g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{DEFS}'
            f'<g filter="url(#finish)">{inner}</g></svg>\n')


EXPRESSIONS = {
    "smile": ("open", "smile"),
    "laugh": ("closed", "smile"),
    "talk": ("open", "talk"),
    "calm": ("open", "calm"),
    "rest": ("closed", "calm"),
}

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "svg")
    os.makedirs(out, exist_ok=True)
    files = {"elder-body.svg": build("body")}
    for name, (e, m) in EXPRESSIONS.items():
        files[f"elder-head-{name}.svg"] = build("head", e, m)
        files[f"elder-{name}.svg"] = build("all", e, m)
    for name, svg in files.items():
        with open(os.path.join(out, name), "w") as f:
            f.write(svg)
    print("wrote", len(files), "svg files to", out)

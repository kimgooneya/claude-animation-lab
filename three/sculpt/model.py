"""워런 버핏 3D 조형 v3 (부호 거리 함수). export_mesh.py가 이를 메시로 뽑아 three.js에 넘긴다.

조형 순서 (조각가의 순서와 같다)
  1. 큰 형태: 두개골 + 각진 얼굴 덩어리 + 볼살 + 턱   → base()
  2. 세부: 눈구멍, 코, 입술, 주름, 귀는 큰 형태의 표면 높이를 재서 그 위에 붙인다 → surf_z()
좌표: 머리 중심이 원점, +x는 캐릭터의 왼쪽, +y는 위, +z는 얼굴이 향하는 쪽. 머리 높이 약 2.

레퍼런스 사진의 특징: 넓고 높은 이마, 귀 위로 부푼 흰 머리, 낮게 걸친 큰 금속테 안경,
처진 눈꺼풀과 작은 눈, 길고 끝이 둥근 큰 코, 얇은 입술, 깊은 팔자 주름, 넓은 턱과 늘어진 볼, 큰 귀.
"""
import numpy as np

F = np.float32

DEFAULT = dict(nose=1.0, ears=1.0, jowl=1.0, brow=1.0, smooth=1.0, cranium=1.0, hair=1.0, body=1.0,
               mouth_open=0.0, eyes_closed=0.0, smile=1.0, teeth_show=0.0,
               # 나이와 차림: age 1=노년, 0=소년 / taper=턱이 좁아지는 정도 / eye=눈 크기 / cap=모자 / cloth=옷차림 번호
               age=1.0, taper=0.31, eye=1.0, cap=0.0, cloth=0, glasses=1, squash=1.0)   # squash<1이면 아래 얼굴이 짧아진다(아이 비율)

EYE_X, EYE_Y, EYE_R = 0.30, 0.08, 0.115
BODY_ANCHOR = (0.0, -1.30, -0.15)


def v(*a):
    return np.array(a, dtype=F)


def ln(p):
    return np.sqrt((p * p).sum(-1))


def sph(p, c, r):
    return ln(p - c) - F(r)


def ell(p, c, r):
    q = p - c
    k0 = ln(q / r)
    k1 = ln(q / (r * r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def cap(p, a, b, r):
    pa = p - a
    ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return ln(pa - h[:, None] * ba) - F(r)


def cone(p, a, b, ra, rb):
    """양 끝 반지름이 다른 캡슐."""
    pa = p - a
    ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return ln(pa - h[:, None] * ba) - (F(ra) + (F(rb) - F(ra)) * h)


def rbox(p, c, b, r):
    q = np.abs(p - c) - b
    return ln(np.maximum(q, 0)) + np.minimum(np.max(q, axis=1), 0) - F(r)


def smin(a, b, k):
    k = F(max(k, 1e-4))
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * F(0.25)


def smax(a, b, k):
    return -smin(-a, -b, k)


def mirror(p):
    q = p.copy()
    q[:, 0] = np.abs(q[:, 0])
    return q


def rot(p, c, rz=0.0, ry=0.0, rx=0.0):
    """점 p를 c 중심으로 역회전한다 (회전된 도형을 평가하기 위해)."""
    q = p - v(*c)
    for ax, ang in ((2, rz), (1, ry), (0, rx)):
        if ang == 0.0:
            continue
        a = np.radians(-ang)
        cs, sn = F(np.cos(a)), F(np.sin(a))
        i, j = [(1, 2), (2, 0), (0, 1)][ax]
        qi, qj = q[:, i].copy(), q[:, j].copy()
        q[:, i] = cs * qi - sn * qj
        q[:, j] = sn * qi + cs * qj
    return q + v(*c)


# ---------- 1. 큰 형태 ----------
def base(p, P):
    S, J, C = P["smooth"], P["jowl"], P["cranium"]
    t = np.clip((F(-0.20) - p[:, 1]) / F(0.85), 0, 1)
    pw = p.copy()
    pw[:, 0] = p[:, 0] / (1 - F(P["taper"]) * t * t)                                    # 턱으로 갈수록 좁아진다
    q = mirror(pw)
    d = ell(p, v(0, 0.25, -0.08), v(0.80 * C, 0.82 * C, 0.92))                   # 두개골
    d = smin(d, rbox(pw, v(0, -0.32, 0.14), v(0.40, 0.40, 0.33), 0.30), 0.36 * S)  # 얼굴 덩어리
    d = smin(d, ell(q, v(0.41, -0.56, 0.30), v(0.25, 0.36 * J, 0.30)), 0.26 * S)  # 볼에서 턱으로 처지는 살
    d = smin(d, ell(p, v(0, -0.90, 0.48), v(0.27, 0.17, 0.18)), 0.22 * S)         # 턱끝
    if P["age"] > 0.5:
        d = smin(d, ell(p, v(0, -1.00, 0.14), v(0.46 * J, 0.19, 0.40)), 0.22 * S)  # 이중 턱
    return d


_ZCACHE = {}


def surf_z(x, y, P):
    """큰 형태의 앞면 높이: (x, y)에서 +z 쪽 표면의 z."""
    key = (round(float(x), 4), round(float(y), 4), P["smooth"], P["jowl"], P["cranium"], P["age"], P["taper"])
    if key not in _ZCACHE:
        lo, hi = 0.0, 1.6
        for _ in range(26):
            mid = (lo + hi) / 2
            if base(v(x, y, mid)[None, :], P)[0] < 0:
                lo = mid
            else:
                hi = mid
        _ZCACHE[key] = (lo + hi) / 2
    return _ZCACHE[key]


def eye_r(P):
    return EYE_R * P["eye"]


def eye_center(P):
    return (EYE_X, EYE_Y, surf_z(EYE_X, EYE_Y, P) - 0.055 - (eye_r(P) - EYE_R) * 0.9)


def glasses_z(P):
    return surf_z(EYE_X, 0.06, P) + 0.17


MOUTH_W = 0.37


def _mouth(P):
    mo, sm, to = P["mouth_open"], P["smile"], P["teeth_show"]
    my = -0.60 - 0.02 * mo
    up = 0.12 * sm
    pts = [(0.0, my), (0.19, my + up * (0.19 / MOUTH_W) ** 2), (MOUTH_W, my + up)]
    A = [v(x, y, surf_z(x, y, P) + (0.022, 0.012, -0.005)[i]) for i, (x, y) in enumerate(pts)]
    return A, 0.021, 0.019, my


def _mouth_curves(p, P):
    """입의 윗선과 아랫선 높이 (x마다). 윗선은 미소 곡선을 따른다."""
    mo, sm, to = P["mouth_open"], P["smile"], P["teeth_show"]
    my, up = -0.60 - 0.02 * mo, 0.12 * sm
    xt = np.clip(np.abs(p[:, 0]) / F(MOUTH_W - 0.03), 0, 1.3)
    ytop = F(my) + F(up) * xt * xt
    ybot = ytop - F(0.05 * to + 0.30 * mo) * np.maximum(1 - xt * xt, 0)
    return ytop, ybot


def _mouth_hole(p, P):
    A, r0, r1, my = _mouth(P)
    ytop, ybot = _mouth_curves(p, P)
    d = np.maximum(p[:, 1] - ytop, ybot - p[:, 1])
    d = np.maximum(d, np.abs(p[:, 0]) - F(MOUTH_W - 0.03))
    return np.maximum(d, np.maximum(p[:, 2] - F(A[0][2] + 0.25), F(A[0][2] - 0.20) - p[:, 2]))


def _squash(p, P):
    """아래 얼굴을 세로로 줄인다. 조형은 원래 좌표에서 하고 결과만 눌린다."""
    sq = P["squash"]
    if sq == 1.0:
        return p
    p = p.copy()
    lo = p[:, 1] < F(0.1)
    p[lo, 1] = F(0.1) + (p[lo, 1] - F(0.1)) / F(sq)
    return p


# ---------- 2. 세부 ----------
def skin(p, P):
    p = _squash(p, P)
    q = mirror(p)
    S, N, E = P["smooth"], P["nose"], P["ears"]
    sm, mo = P["smile"], P["mouth_open"]
    Z = lambda x, y: surf_z(x, y, P)
    d = base(p, P)
    ex, ey, ez = eye_center(P)
    A_, R = P["age"], eye_r(P)
    # 눈썹뼈, 눈구멍, 눈밑 주머니
    d = smin(d, cap(q, v(0, 0.25, Z(0, 0.25) - 0.04), v(0.46, 0.22, Z(0.46, 0.22) - 0.04), 0.065 + 0.035 * A_), 0.15 * S)
    sz = Z(ex, ey)
    d = smax(d, -sph(q, v(ex, ey - 0.01, sz + 0.115 * P["eye"]), 0.155 * P["eye"]), 0.10 * S)
    if A_ > 0.5:
        d = smin(d, ell(q, v(ex, ey - 0.17, sz - 0.03), v(0.15, 0.045, 0.05)), 0.08)
    # 광대 (웃으면 올라간다)
    cy = -0.14 + 0.06 * sm
    d = smin(d, sph(q, v(0.40, cy, Z(0.40, cy) - 0.17), 0.24), 0.22 * S)
    # 코: 콧대는 아래로 갈수록 굵어지고, 끝은 둥글고, 콧방울이 넓다
    Nr = N ** 0.7
    root, mid, tb = v(0, 0.17, Z(0, 0.17) - 0.03), v(0, -0.06, Z(0, -0.06) + 0.07 * Nr - 0.03 * (1 - N)), v(0, -0.23, Z(0, -0.23) + 0.10 * Nr - 0.03 * (1 - N))
    n = cone(p, root, mid, 0.07 * Nr, 0.085 * Nr)
    n = smin(n, cone(p, mid, tb, 0.085 * Nr, 0.11 * N), 0.05)
    tip = v(0, -0.275, Z(0, -0.275) + 0.115 * Nr + 0.05 * (N - 1))
    n = smin(n, sph(p, tip, 0.15 * N), 0.08)
    n = smin(n, sph(q, v(0.145 * N, -0.325, Z(0.145, -0.325) + 0.035), 0.098 * N), 0.07)
    d = smin(d, n, 0.11 * S)
    d = smax(d, -sph(q, v(0.068 * N, -0.405 + 0.05 * (1 - N), tip[2] - 0.035), 0.036 * N), 0.03)
    # 입술 (얇다)
    A, r0, r1, my = _mouth(P)
    d = smin(d, ell(p, v(0, my + 0.07, Z(0, my + 0.07) - 0.035), v(0.24, 0.06, 0.08)), 0.09 * S)
    ly = my - 0.08 - 0.30 * mo - 0.05 * P["teeth_show"]
    d = smin(d, ell(p, v(0, ly, Z(0, ly) - 0.04), v(0.20, 0.055, 0.08)), 0.09 * S)
    # 주름: 팔자, 입꼬리 아래
    fy = A[2][1] - 0.05
    if A_ > 0.5:
        d = smax(d, -cap(q, v(0.20, -0.34, Z(0.20, -0.34) + 0.005), v(0.43, fy, Z(0.43, fy) + 0.005), 0.024), 0.08)
    # 입
    d = smax(d, -np.minimum(cap(q, A[0], A[1], r0), cap(q, A[1], A[2], r1)), 0.04)
    if mo > 0 or P["teeth_show"] > 0.3:
        d = smax(d, -_mouth_hole(p, P), 0.025)
    # 귀
    ce = (0.84, -0.08, -0.06)
    qe = rot(q, ce, ry=28, rz=-8)                                                 # 바깥으로 벌어진 귀
    e = ell(qe, v(*ce), v(0.075, 0.33 * E, 0.20 * E))
    e = smax(e, -ell(qe, v(ce[0] + 0.07, ce[1] + 0.02, ce[2] + 0.03), v(0.06, 0.23 * E, 0.115 * E)), 0.05)
    e = smin(e, sph(qe, v(ce[0] - 0.01, ce[1] - 0.30 * E, ce[2] + 0.04), 0.085), 0.07)   # 귓불
    d = smin(d, e, 0.07)
    # 처진 눈꺼풀
    ec = v(ex, ey, ez)
    drop = F(ey + (0.66 - 0.33 * A_) * R - 1.4 * R * P["eyes_closed"])           # 노년은 눈꺼풀이 처지고, 소년은 크게 뜬다
    lid = np.maximum(sph(q, ec, R + 0.020), -((q[:, 1] - drop) + F(0.30 * A_) * (q[:, 0] - F(ex))))
    lid2 = np.maximum(sph(q, ec, R + 0.015), (q[:, 1] - F(ey - (0.72 - 0.13 * A_) * R + 0.03 * (sm - 1))))
    d = smin(d, np.minimum(lid, lid2), 0.04)
    d = smin(d, cap(p, v(0, -0.9, -0.14), v(0, -1.7, -0.18), 0.27 + 0.13 * A_), 0.16 * S)    # 목
    return d


def teeth(p, P):
    """윗니 한 줄. 미소 곡선을 따라 휘고, 입이 벌어졌을 때만 보인다."""
    p = _squash(p, P)
    q = mirror(p)
    A, r0, r1, my = _mouth(P)
    back = 0.0 if (P["mouth_open"] > 0 or P["teeth_show"] > 0.3) else 0.12   # 다문 입에서는 뒤로 숨긴다
    cz = A[0][2] - 0.045 - 0.30 - back
    ytop, _ = _mouth_curves(p, P)
    arc = np.abs(np.sqrt(q[:, 0] ** 2 + ((q[:, 2] - cz) * F(0.9)) ** 2) - F(0.262)) - F(0.020)
    d = np.maximum(arc, np.abs(q[:, 1] - (ytop - F(0.035))) - F(0.06))
    return np.maximum(d, F(cz + 0.06) - q[:, 2])


def brow(p, P):
    q = mirror(p)
    B = P["brow"]
    Z = lambda x, y: surf_z(x, y, P) + 0.075
    d = cap(q, v(0.11, 0.285, Z(0.11, 0.285)), v(0.30, 0.325, Z(0.30, 0.325)), 0.034 * B)
    return smin(d, cap(q, v(0.30, 0.325, Z(0.30, 0.325)), v(0.50, 0.275, Z(0.50, 0.275) - 0.03), 0.028 * B), 0.03)


def hair(p, P):
    """두피를 따라 덮는 껍질 + 빗질 결(골) + 귀 위로 부푼 다발."""
    if P["age"] < 0.5:
        return hair_boy(p, P)
    q = mirror(p)
    C, Hh = P["cranium"], P["hair"]
    x, y, z = q[:, 0], p[:, 1], p[:, 2]
    scalp = ell(p, v(0, 0.25, -0.08), v(0.80 * C, 0.82 * C, 0.92))
    top = np.clip((y - 0.55) / 0.3, 0, 1)
    comb = np.sin((p[:, 0] * 0.35 + z) * 15.0) * top + np.sin((z * 0.9 - y * 0.5) * 17.0 + x * 3.0) * (1 - top)
    side = np.clip((x - 0.45) / 0.3, 0, 1) * np.clip((0.75 - y) / 0.4, 0, 1)      # 귀 위쪽은 더 두껍게
    thick = F(0.085) + F(0.05) * top.astype(F) + F(0.07 * Hh) * side.astype(F) + F(0.034) * comb.astype(F)
    shell = np.abs(scalp - thick * 0.5) - thick * 0.5
    hairline = F(0.60) - F(0.95) * np.maximum(F(0.96 * C) - y, 0) + F(0.55) * x * x
    cut_front = z - hairline
    cut_low = (F(-0.42) + F(0.75) * np.clip(z + 0.35, 0, 1)) - y
    h = smax(smax(shell, cut_front, 0.04), cut_low, 0.04)
    for c, r, rz, ry in (
        ((0.88, 0.36, -0.02), (0.08, 0.22, 0.26), 38, -18),
        ((0.93, 0.30, -0.26), (0.075, 0.19, 0.24), 52, -6),
        ((0.86, 0.52, -0.20), (0.085, 0.18, 0.28), 26, 0),
        ((0.82, 0.14, -0.50), (0.075, 0.17, 0.22), 60, 10),
    ):
        c = (c[0] * C, c[1], c[2])
        h = smin(h, ell(rot(q, c, rz=rz, ry=ry), v(*c), v(r[0] * Hh, r[1] * (0.7 + 0.3 * Hh), r[2])), 0.05)
    c = (0.16, 0.99 * C, 0.40)
    h = smin(h, ell(rot(p, c, rz=-12), v(*c), v(0.40, 0.085, 0.20)), 0.07)          # 앞머리 한 다발
    return h


def hair_boy(p, P):
    """짧게 깎은 옆머리와 모자 아래로 나온 앞머리."""
    q = mirror(p)
    C = P["cranium"]
    x, y, z = q[:, 0], p[:, 1], p[:, 2]
    scalp = ell(p, v(0, 0.25, -0.08), v(0.80 * C, 0.82 * C, 0.92))
    comb = np.sin((z * 0.9 - y * 0.5) * 17.0 + x * 3.0)
    thick = F(0.085) + F(0.02) * comb.astype(F)
    shell = np.abs(scalp - thick * 0.5) - thick * 0.5
    hairline = F(0.70) - F(0.95) * np.maximum(F(0.86 * C) - y, 0) + F(0.45) * x * x
    cut_low = (F(-0.22) + F(0.65) * np.clip(z + 0.35, 0, 1)) - y
    h = smax(smax(shell, z - hairline, 0.04), cut_low, 0.04)
    c = (0.12, 0.66, 0.68)
    h = smin(h, ell(rot(p, c, rz=-14, rx=12), v(*c), v(0.46, 0.11, 0.13)), 0.06)   # 옆으로 쓸어 넘긴 앞머리
    return h


def cap_part(p, P):
    """신문 배달 소년의 납작한 모자: 뒤로 넘어간 둥근 윗판과 앞으로 내민 챙."""
    c = (0.0, 0.80, -0.02)
    q = rot(p, c, rx=9, rz=5)
    d = ell(q, v(0.0, 0.90, -0.06), v(0.90, 0.33, 0.97))
    d = smax(d, F(0.73) - q[:, 1], 0.07)
    qb = rot(q, (0.0, 0.74, 0.70), rx=5)
    d = smin(d, ell(qb, v(0.0, 0.745, 0.84), v(0.52, 0.05, 0.32)), 0.09)           # 챙 (윗판 앞자락에 이어진다)
    return smin(d, sph(q, v(0.0, 1.23, -0.12), 0.07), 0.03)                        # 꼭지 단추


# ---------- 몸 ----------
def _body(p, P):
    bs = F(P["body"])
    anc = v(*BODY_ANCHOR)
    pb = (p - anc) / bs + anc
    return pb, mirror(pb), bs


def suit(p, P):
    pb, qb, bs = _body(p, P)
    d = rbox(pb, v(0, -2.85, -0.15), v(0.62, 0.85, 0.20), 0.40)                  # 가슴
    d = smin(d, ell(pb, v(0, -1.70, -0.17), v(0.90, 0.36, 0.46)), 0.30)           # 승모근 경사
    d = smin(d, ell(pb, v(0, -3.45, 0.00), v(0.86, 0.95, 0.56)), 0.30)            # 배
    d = smin(d, sph(qb, v(1.12, -2.00, -0.15), 0.42), 0.18)                       # 어깨
    d = smin(d, cap(qb, v(1.20, -2.10, -0.15), v(1.36, -4.3, -0.05), 0.36), 0.05)  # 위팔
    rad = np.sqrt(pb[:, 0] ** 2 + (pb[:, 2] + F(0.14)) ** 2)
    roll = np.maximum(np.maximum(np.abs(rad - F(0.53)) - F(0.045), np.abs(pb[:, 1] + F(1.42)) - F(0.13)), pb[:, 2] - F(0.12))
    d = smin(d, roll, 0.08)                                                       # 목 뒤로 올라온 재킷 깃
    return d * bs


def collar(p, P):
    """셔츠 깃의 띠. 깃 날개, 라펠, 넥타이는 셰이더가 몸통 표면에 그린다."""
    pb, qb, bs = _body(p, P)
    rad = np.sqrt(pb[:, 0] ** 2 + (pb[:, 2] + F(0.14)) ** 2)
    d = np.maximum(np.abs(rad - F(0.455)) - F(0.03), np.abs(pb[:, 1] + F(1.33)) - F(0.12))
    return d * bs


PARTS = dict(skin=skin, teeth=teeth, brow=brow, hair=hair, suit=suit, collar=collar, cap=cap_part)


def eyes(p, P):
    return sph(mirror(p), v(*eye_center(P)), eye_r(P))


def scene(p, P):
    """전체 장면까지의 거리 (주변 차폐 계산용)."""
    d = eyes(p, P)
    for name, f in PARTS.items():
        if name == "cap" and P["cap"] <= 0:
            continue
        d = np.minimum(d, f(p, P))
    return d

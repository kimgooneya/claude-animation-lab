"""워런 버핏 3D 조형 v2 (부호 거리 함수). export_mesh.py가 이를 메시로 뽑아 three.js에 넘긴다.

좌표: 머리 중심이 원점, +x는 캐릭터의 왼쪽, +y는 위, +z는 얼굴이 향하는 쪽. 머리 높이 약 2.
레퍼런스 사진의 특징: 넓고 높은 이마, 귀 위로 뻗친 흰 머리, 낮게 걸친 얇은 금속테 안경,
처진 눈꺼풀과 작은 눈, 크고 둥근 코, 깊은 팔자 주름과 늘어진 볼, 큰 귀, 정장과 넥타이.
"""
import numpy as np

F = np.float32

DEFAULT = dict(nose=1.0, ears=1.0, jowl=1.0, brow=1.0, smooth=1.0, cranium=1.0, hair=1.0, body=1.0,
               mouth_open=0.0, eyes_closed=0.0, smile=1.0, teeth_show=0.0)

EYE_C = (0.30, 0.08, 0.78)
EYE_R = 0.12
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


def _mouth(q, P):
    mo, sm, to = P["mouth_open"], P["smile"], P["teeth_show"]
    my = -0.615 - 0.03 * mo
    up = 0.13 * sm
    r0, r1 = 0.024 + 0.045 * to + 0.07 * mo, 0.022 + 0.016 * to + 0.03 * mo
    A0, A1, A2 = v(0, my, 0.875), v(0.18, my + 0.25 * up, 0.83), v(0.35, my + up, 0.70)
    return A0, A1, A2, r0, r1


def skin(p, P):
    q = mirror(p)
    S, J, N, E, C = P["smooth"], P["jowl"], P["nose"], P["ears"], P["cranium"]
    sm, mo = P["smile"], P["mouth_open"]
    d = ell(p, v(0, 0.22, -0.05), v(0.80 * C, 0.80 * C, 0.90))
    d = smin(d, ell(p, v(0, -0.30, 0.12), v(0.70, 0.72, 0.70)), 0.30 * S)
    d = smin(d, ell(p, v(0, -0.64, 0.14), v(0.54, 0.34, 0.56)), 0.20 * S)       # 턱뼈
    d = smin(d, sph(p, v(0, -0.90, 0.50), 0.19), 0.16 * S)                       # 턱끝
    d = smin(d, sph(q, v(0.36, -0.68, 0.32), 0.23 * J), 0.16 * S)                # 늘어진 볼
    d = smin(d, ell(p, v(0, -1.00, 0.14), v(0.38 * J, 0.18, 0.36)), 0.16 * S)    # 이중 턱
    d = smin(d, sph(q, v(0.41, -0.16 + 0.05 * sm, 0.54), 0.23), 0.20 * S)        # 광대
    d = smin(d, cap(q, v(0, 0.25, 0.74), v(0.46, 0.22, 0.64), 0.10), 0.15 * S)   # 눈썹뼈
    d = smax(d, -sph(q, v(0.30, 0.08, 0.90), 0.16), 0.10 * S)                    # 눈구멍
    d = smin(d, ell(q, v(0.30, -0.095, 0.80), v(0.15, 0.05, 0.06)), 0.06)        # 눈밑 주머니
    # 코
    n = cap(p, v(0, 0.16, 0.82), v(0, -0.20, 0.96 + 0.06 * N), 0.08)
    n = smin(n, sph(p, v(0, -0.27, 0.98 + 0.06 * N), 0.16 * N), 0.10)
    n = smin(n, sph(q, v(0.145 * N, -0.32, 0.93), 0.095 * N), 0.07)
    d = smin(d, n, 0.10 * S)
    d = smax(d, -sph(q, v(0.07 * N, -0.40, 0.99), 0.038), 0.03)                  # 콧구멍
    # 입술
    d = smin(d, ell(p, v(0, -0.535, 0.80), v(0.25, 0.06, 0.085)), 0.10 * S)
    d = smin(d, ell(p, v(0, -0.70 - 0.14 * mo, 0.78), v(0.20, 0.06, 0.09)), 0.10 * S)
    # 주름: 팔자, 입꼬리, 이마 세 줄, 눈가
    d = smax(d, -cap(q, v(0.19, -0.30, 0.96), v(0.44, -0.62, 0.74), 0.035), 0.07)
    d = smax(d, -cap(q, v(0.41, -0.62, 0.74), v(0.40, -0.86, 0.60), 0.022), 0.05)
    # 입
    A0, A1, A2, r0, r1 = _mouth(q, P)
    d = smax(d, -np.minimum(cap(q, A0, A1, r0), cap(q, A1, A2, r1)), 0.04)
    if mo > 0 or P["teeth_show"] > 0.3:                                        # 입 안
        d = smax(d, -ell(p, v(0, A0[1] - 0.04 * mo, 0.80), v(0.22, 0.045 + 0.10 * mo, 0.14)), 0.03)
    # 귀
    e = ell(q, v(0.83, -0.04, -0.05), v(0.085, 0.28 * E, 0.17 * E))
    e = smax(e, -ell(q, v(0.90, -0.02, -0.01), v(0.06, 0.19 * E, 0.10 * E)), 0.05)
    e = smin(e, sph(q, v(0.80, -0.04 - 0.27 * E, 0.0), 0.08), 0.06)
    d = smin(d, e, 0.07)
    # 처진 눈꺼풀
    ec = v(*EYE_C)
    drop = F(0.105 - 0.17 * P["eyes_closed"])
    lid = np.maximum(sph(q, ec, 0.137), -((q[:, 1] - drop) + F(0.30) * (q[:, 0] - F(0.30))))
    lid2 = np.maximum(sph(q, ec, 0.132), (q[:, 1] + F(0.015)))
    d = smin(d, np.minimum(lid, lid2), 0.04)
    d = smin(d, cap(p, v(0, -0.9, -0.14), v(0, -1.7, -0.18), 0.40), 0.16 * S)    # 목
    return d


def teeth(p, P):
    """윗니 한 줄. 입이 벌어졌을 때만 보인다."""
    q = mirror(p)
    A0, A1, A2, r0, r1 = _mouth(q, P)
    c = v(0, A0[1] + 0.025, 0.50)
    arc = np.abs(np.sqrt(q[:, 0] ** 2 + ((q[:, 2] - c[2]) * F(0.9)) ** 2) - F(0.255)) - F(0.022)   # 치열 곡선
    d = np.maximum(arc, np.abs(q[:, 1] - c[1]) - F(0.045))
    return np.maximum(d, F(0.55) - q[:, 2])


def brow(p, P):
    q = mirror(p)
    B = P["brow"]
    d = cap(q, v(0.11, 0.285, 0.88), v(0.30, 0.325, 0.83), 0.034 * B)
    d = smin(d, cap(q, v(0.30, 0.325, 0.83), v(0.50, 0.275, 0.71), 0.028 * B), 0.03)
    return d


def hair(p, P):
    """두피를 따라 덮는 껍질 + 빗질 결(골) + 귀 위로 뻗친 다발."""
    q = mirror(p)
    C, Hh = P["cranium"], P["hair"]
    x, y, z = q[:, 0], p[:, 1], p[:, 2]
    base = ell(p, v(0, 0.22, -0.05), v(0.80 * C, 0.80 * C, 0.90))
    # 결: 윗머리는 옆으로 빗어 넘기고, 옆·뒷머리는 아래로 흐른다
    top = np.clip((y - 0.55) / 0.3, 0, 1)
    comb = np.sin((p[:, 0] * 0.35 + z) * 15.0) * top + np.sin((z * 0.9 - y * 0.5) * 17.0 + x * 3.0) * (1 - top)
    thick = F(0.075) + F(0.022) * comb.astype(F)
    shell = np.abs(base - thick * 0.5) - thick * 0.5
    # 머리선: 이마 가운데는 뒤로 물러나고 관자놀이와 옆은 앞으로 나온다
    hairline = F(0.52) - F(0.95) * np.maximum(F(0.96 * C) - y, 0) + F(0.62) * x * x
    cut_front = z - hairline
    cut_low = (F(-0.42) + F(0.75) * np.clip(z + 0.35, 0, 1)) - y
    h = smax(smax(shell, cut_front, 0.04), cut_low, 0.04)
    # 귀 위로 뻗친 다발 (뾰족하게)
    for c, r, rz, ry in (
        ((0.86, 0.36, -0.02), (0.075, 0.22, 0.26), 38, -18),
        ((0.90, 0.20, -0.22), (0.07, 0.19, 0.24), 52, -6),
        ((0.84, 0.52, -0.20), (0.08, 0.18, 0.28), 26, 0),
        ((0.80, 0.08, -0.42), (0.07, 0.17, 0.22), 60, 10),
    ):
        c = (c[0] * C, c[1], c[2])
        h = smin(h, ell(rot(q, c, rz=rz, ry=ry), v(*c), v(r[0] * Hh, r[1] * (0.7 + 0.3 * Hh), r[2])), 0.05)
    # 앞머리 한 다발
    c = (0.20, 0.93 * C, 0.44)
    h = smin(h, ell(rot(p, c, rz=-12), v(*c), v(0.36, 0.07, 0.15)), 0.06)
    return h


def _body(p, P):
    bs = F(P["body"])
    anc = v(*BODY_ANCHOR)
    pb = (p - anc) / bs + anc
    return pb, mirror(pb), bs


def suit(p, P):
    pb, qb, bs = _body(p, P)
    d = rbox(pb, v(0, -2.78, -0.15), v(1.02, 0.78, 0.26), 0.42)
    d = smin(d, ell(pb, v(0, -1.66, -0.15), v(0.98, 0.34, 0.50)), 0.30)
    d = smin(d, sph(qb, v(1.22, -2.04, -0.15), 0.46), 0.25)
    return d * bs


def lapel(p, P):
    pb, qb, bs = _body(p, P)
    c = (0.37, -2.25, 0.535)
    d = rbox(rot(qb, c, rz=-13), v(*c), v(0.15, 0.80, 0.012), 0.03)
    return d * bs


def collar(p, P):
    pb, qb, bs = _body(p, P)
    rad = np.sqrt(pb[:, 0] ** 2 + (pb[:, 2] + F(0.14)) ** 2)
    d = np.maximum(np.abs(rad - F(0.455)) - F(0.03), np.abs(pb[:, 1] + F(1.28)) - F(0.15))
    c = (0.25, -1.50, 0.40)
    d = np.minimum(d, ell(rot(qb, c, rz=-38, ry=18), v(*c), v(0.25, 0.10, 0.035)))
    return d * bs


def tie(p, P):
    pb, qb, bs = _body(p, P)
    d = rbox(pb, v(0, -1.60, 0.47), v(0.07, 0.07, 0.035), 0.04)
    d = np.minimum(d, rbox(pb, v(0, -2.60, 0.545), v(0.085, 0.92, 0.008), 0.03))
    return d * bs


PARTS = dict(skin=skin, teeth=teeth, brow=brow, hair=hair, suit=suit, lapel=lapel, collar=collar, tie=tie)


def eyes(p, P):
    return sph(mirror(p), v(*EYE_C), EYE_R)


def scene(p, P):
    """전체 장면까지의 거리 (주변 차폐 계산용)."""
    d = eyes(p, P)
    for f in PARTS.values():
        d = np.minimum(d, f(p, P))
    return d

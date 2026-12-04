"""워런 버핏 3D 조형 (부호 거리 함수, SDF).

영화 제작 순서를 따른다: 먼저 3D로 형태를 만들고(이 파일), 그 위에 2D 처리를 입힌다(stylize.py).
좌표: 머리 중심이 원점, +x는 캐릭터의 왼쪽, +y는 위, +z는 얼굴이 향하는 쪽. 머리 높이는 약 2.

P(파라미터)로 조형을 바꾼다:
  nose, ears, jowl, brow, glasses : 부위별 과장 배율
  smooth : 덩어리 사이를 얼마나 부드럽게 잇는지 (작을수록 각짐)
  cranium : 이마·두개골 크기
  mouth_open, eyes_closed : 표정
"""
import numpy as np

F = np.float32

DEFAULT = dict(body=1.0, teeth_show=0.25, nose=1.0, ears=1.0, jowl=1.0, brow=1.0, glasses=1.0, smooth=1.0, cranium=1.0,
               mouth_open=0.0, eyes_closed=0.0, smile=1.0, hair=1.0)

MATS = ["none", "skin", "eye", "brow", "hair", "glasses", "suit", "collar", "teeth"]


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


def groups(p, P):
    """각 재질 덩어리까지의 거리를 돌려준다."""
    q = mirror(p)
    S = P["smooth"]
    J, N, E, B, G, C = P["jowl"], P["nose"], P["ears"], P["brow"], P["glasses"], P["cranium"]
    sm = P["smile"]
    mo = P["mouth_open"]

    # ---- 피부 ----
    d = ell(p, v(0, 0.22, -0.05), v(0.80 * C, 0.80 * C, 0.90))
    d = smin(d, ell(p, v(0, -0.30, 0.12), v(0.74, 0.72, 0.70)), 0.30 * S)
    d = smin(d, sph(q, v(0.40, -0.60, 0.26), 0.31 * J), 0.22 * S)            # 늘어진 볼
    d = smin(d, sph(p, v(0, -0.88, 0.50), 0.20), 0.18 * S)                    # 턱
    d = smin(d, ell(p, v(0, -1.00, 0.10), v(0.46 * J, 0.22, 0.40)), 0.20 * S)  # 이중 턱
    d = smin(d, sph(q, v(0.43, -0.18 + 0.04 * sm, 0.50), 0.27), 0.22 * S)     # 광대
    d = smin(d, cap(q, v(0, 0.25, 0.74), v(0.46, 0.22, 0.64), 0.10), 0.15 * S)  # 눈썹뼈
    d = smax(d, -sph(q, v(0.30, 0.08, 0.88), 0.15), 0.10 * S)                 # 눈구멍
    n = cap(p, v(0, 0.14, 0.84), v(0, -0.20, 0.98 + 0.06 * N), 0.085)
    n = smin(n, sph(p, v(0, -0.27, 1.00 + 0.05 * N), 0.165 * N), 0.10)
    n = smin(n, sph(q, v(0.15 * N, -0.32, 0.92), 0.10 * N), 0.08)
    d = smin(d, n, 0.10 * S)
    d = smin(d, ell(p, v(0, -0.50, 0.81), v(0.28, 0.07, 0.10)), 0.12 * S)     # 윗입술
    d = smin(d, ell(p, v(0, -0.74 - 0.10 * mo, 0.77), v(0.22, 0.07, 0.11)), 0.12 * S)  # 아랫입술
    g = cap(q, v(0.19, -0.30, 0.96), v(0.43, -0.62, 0.74), 0.035)             # 팔자 주름
    d = smax(d, -g, 0.07)
    my = -0.615 - 0.05 * mo
    up = 0.15 * sm
    to = P.get("teeth_show", 0.0)
    r0, r1 = 0.03 + 0.035 * to + 0.05 * mo, 0.03 + 0.012 * to + 0.03 * mo
    A0, A1, A2 = v(0, my, 0.95), v(0.19, my + 0.25 * up, 0.90), v(0.39, my + up, 0.75)
    m = np.minimum(cap(q, A0, A1, r0), cap(q, A1, A2, r1))
    back = v(0, 0.005, -0.045)
    teeth = np.minimum(cap(q, A0 + back, A1 + back, r0 * 0.72), cap(q, A1 + back, A2 + back * 1.4, r1 * 0.6))
    d = smax(d, -m, 0.05)
    e = ell(q, v(0.80, -0.04, -0.05), v(0.10, 0.28 * E, 0.17 * E))
    e = smax(e, -ell(q, v(0.88, -0.04, -0.01), v(0.06, 0.19 * E, 0.10 * E)), 0.05)
    d = smin(d, e, 0.08)
    # 처진 눈꺼풀
    ec = v(0.30, 0.08, 0.78)
    drop = F(0.105 - 0.16 * P["eyes_closed"])
    lid = np.maximum(sph(q, ec, 0.137), -((q[:, 1] - drop) + F(0.30) * (q[:, 0] - F(0.30))))
    lid2 = np.maximum(sph(q, ec, 0.132), (q[:, 1] + F(0.015)))
    d = smin(d, np.minimum(lid, lid2), 0.04)
    d = smin(d, cap(p, v(0, -0.9, -0.14), v(0, -1.6, -0.18), 0.40), 0.16 * S)  # 목

    eye = sph(q, ec, 0.12)
    brow = cap(q, v(0.12, 0.30, 0.875), v(0.48, 0.255, 0.725), 0.032 * B)
    brow = brow + F(0.006) * np.sin(q[:, 0] * 40) * np.sin(q[:, 1] * 30)

    # ---- 머리카락: 뒤, 옆, 뻗친 날개, 위, 앞머리 ----
    Hh = P["hair"]
    h = ell(p, v(0, 0.20, -0.50), v(0.83 * C, 0.80 * C, 0.60))
    h = smin(h, ell(q, v(0.76 * C, 0.38, -0.16), v(0.20 * Hh, 0.36, 0.52)), 0.18)
    h = smin(h, ell(q, v(0.92 * C, 0.32, -0.22), v(0.14 * Hh, 0.22, 0.30)), 0.14)
    h = smin(h, ell(p, v(0.04, 0.74 * C, -0.04), v(0.70 * C, 0.28, 0.80)), 0.2)
    h = smin(h, ell(p, v(0.14, 0.86 * C, 0.42), v(0.46, 0.13, 0.26)), 0.15)
    h = h + F(0.026) * np.sin(p[:, 0] * 15 + 1) * np.sin(p[:, 1] * 14) * np.sin(p[:, 2] * 16 + 2)

    # ---- 안경: 얇은 금속테 ----
    zc = F(1.0)
    c2 = v(0.31, 0.06)
    w = v(0.21 * G, 0.155 * G)
    rr = F(0.07)
    q2 = np.abs(q[:, :2] - c2) - (w - rr)
    d2 = ln(np.maximum(q2, 0)) + np.minimum(np.maximum(q2[:, 0], q2[:, 1]), 0) - rr
    ring = np.abs(d2) - F(0.014)
    dz = np.abs(p[:, 2] - zc) - F(0.014)
    fr = np.sqrt(np.maximum(ring, 0) ** 2 + np.maximum(dz, 0) ** 2) + np.minimum(np.maximum(ring, dz), 0)
    fr = np.minimum(fr, cap(p, v(-0.10, 0.11, 1.0), v(0.10, 0.11, 1.0), 0.014))
    fr = np.minimum(fr, cap(q, v(0.31 + 0.21 * G, 0.11, 0.99), v(0.84, 0.10, 0.05), 0.014))

    # ---- 몸: 어깨와 가슴, 셔츠 깃 ----
    bs = F(P.get("body", 1.0))
    anc = v(0, -1.30, -0.15)
    pb = (p - anc) / bs + anc
    qb = mirror(pb)
    bq = np.abs(pb - v(0, -2.78, -0.15)) - v(1.02, 0.78, 0.26)
    suit = ln(np.maximum(bq, 0)) + np.minimum(np.max(bq, axis=1), 0) - F(0.42)
    suit = smin(suit, ell(pb, v(0, -1.66, -0.15), v(0.98, 0.34, 0.50)), 0.30)   # 승모근 경사
    suit = smin(suit, sph(qb, v(1.22, -2.04, -0.15), 0.46), 0.25)               # 어깨
    rad = np.sqrt(pb[:, 0] ** 2 + (pb[:, 2] + F(0.14)) ** 2)
    collar = np.maximum(np.abs(rad - F(0.53)) - F(0.035), np.abs(pb[:, 1] + F(1.28) + F(0.10) * (pb[:, 2] > 0) * qb[:, 0]) - F(0.15))
    suit, collar = suit * bs, collar * bs

    return dict(skin=d, eye=eye, brow=brow, hair=h, glasses=fr, suit=suit, collar=collar, teeth=teeth)


ORDER = ["skin", "eye", "brow", "hair", "glasses", "suit", "collar", "teeth"]


def dist(p, P):
    g = groups(p, P)
    d = g["skin"]
    for k in ORDER[1:]:
        d = np.minimum(d, g[k])
    return d


def material(p, P):
    g = groups(p, P)
    st = np.stack([g[k] for k in ORDER], 0)
    return (np.argmin(st, 0) + 1).astype(np.uint8)

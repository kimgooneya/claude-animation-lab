"""SDF 모델을 광선 행진으로 렌더해 G-버퍼(위치, 법선, 재질, 그림자, AO)를 만든다."""
import numpy as np

from model import DEFAULT, dist, material

F = np.float32


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=F)


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=F)


def render(P=None, width=500, height=600, yaw=-24.0, pitch=4.0, center=(0.0, -0.78, 0.0), span=4.4,
           light=(-0.55, 0.65, 0.75), steps=90):
    """yaw: 음수면 캐릭터가 화면 오른쪽을 본다. span: 화면 세로에 담기는 높이."""
    P = {**DEFAULT, **(P or {})}
    R = rot_y(np.radians(yaw)) @ rot_x(np.radians(pitch))  # 카메라 → 모델 공간
    ys, xs = np.mgrid[0:height, 0:width].astype(F)
    u = (xs - width / 2 + 0.5) / height * span
    w = -(ys - height / 2 + 0.5) / height * span
    cam_d = F(14.0)
    ro_c = np.stack([np.zeros_like(u), np.zeros_like(u), np.full_like(u, cam_d)], -1).reshape(-1, 3)
    tgt = np.stack([u, w, np.zeros_like(u)], -1).reshape(-1, 3)
    rd_c = tgt - ro_c
    rd_c /= np.sqrt((rd_c * rd_c).sum(-1, keepdims=True))
    ctr = np.array(center, dtype=F)
    ro = ro_c @ R.T + ctr
    rd = rd_c @ R.T
    n = ro.shape[0]
    t = np.full(n, cam_d - F(3.2), dtype=F)
    hit = np.zeros(n, dtype=bool)
    active = np.arange(n)
    for _ in range(steps):
        if active.size == 0:
            break
        p = ro[active] + rd[active] * t[active, None]
        d = dist(p, P)
        t[active] += d * F(0.9)
        done = d < 0.0025
        hit[active[done]] = True
        far = t[active] > cam_d + 3.2
        active = active[~(done | far)]
    idx = np.nonzero(hit)[0]
    pos = ro[idx] + rd[idx] * t[idx, None]
    e = F(0.004)
    k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], dtype=F)
    nor = np.zeros_like(pos)
    for kk in k:
        nor += kk * dist(pos + kk * e, P)[:, None]
    nor /= np.maximum(np.sqrt((nor * nor).sum(-1, keepdims=True)), 1e-6)
    mat = material(pos, P)
    # 주변 차폐(AO)
    ao = np.zeros(len(idx), dtype=F)
    for i, hh in enumerate((0.04, 0.10, 0.20, 0.34)):
        ao += (F(hh) - dist(pos + nor * F(hh), P)) * F(1.0 / (1.6 ** i))
    ao = np.clip(1.0 - 1.6 * ao, 0, 1)
    # 주광 그림자
    L = R @ np.array(light, dtype=F)  # 카메라 기준 조명 방향을 모델 공간으로
    L /= np.sqrt((L * L).sum())
    sh = np.ones(len(idx), dtype=F)
    ts = np.full(len(idx), 0.03, dtype=F)
    alive = np.arange(len(idx))
    for _ in range(30):
        if alive.size == 0:
            break
        d = dist(pos[alive] + nor[alive] * F(0.01) + L * ts[alive, None], P)
        sh[alive] = np.minimum(sh[alive], np.clip(10.0 * d / ts[alive], 0, 1))
        ts[alive] += np.clip(d, 0.015, 0.25)
        alive = alive[(sh[alive] > 0.02) & (ts[alive] < 3.5)]

    def full(a, fill=0.0):
        shape = (n,) + a.shape[1:]
        o = np.full(shape, fill, dtype=a.dtype)
        o[idx] = a
        return o.reshape((height, width) + a.shape[1:])

    view = (np.array([0, 0, 1], dtype=F) @ R.T)
    return dict(alpha=hit.reshape(height, width), pos=full(pos), nor=full(nor), mat=full(mat), ao=full(ao, 1.0),
                shadow=full(sh, 1.0), depth=full(t[idx], 99.0), light=L, view=view, R=R, P=P,
                size=(width, height))

"""G-버퍼에 2D 처리를 입혀 만화풍 그림으로 만든다.

영화에서 쓰인 기법을 같은 순서로 흉내 낸다:
  1. 부드러운 음영 대신 끊어진 색면 (밝음·중간·그림자·짙은 그림자)
  2. 색면 경계의 망점, 짙은 그림자의 빗금
  3. 색 조명: 따뜻한 주광, 자홍 림라이트, 청록 반사광
  4. 3D 형태에서 뽑은 잉크선 (재질 경계, 깊이 단차, 주름)을 손으로 그은 듯 흔들기
  5. 어긋난 색판(잉크선의 자홍 사본), 색수차, 종이 입자
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

F = np.float32

SKIN, EYE, BROW, HAIR, GLASSES, SUIT, COLLAR, TEETH, TIE, LAPEL = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=F) / 255.0


PALETTES = {
    "comic": {
        SKIN: ["#4a1c66", "#b0447a", "#ee9478", "#ffcfa3"],
        HAIR: ["#4b3a9e", "#8f7fd6", "#d9d2f2", "#fffaf0"],
        BROW: ["#4b3a9e", "#8f7fd6", "#e6e0f6", "#fffaf0"],
        SUIT: ["#0b0920", "#14122e", "#232a66", "#3a46a8"],
        LAPEL: ["#0b0920", "#1b1f52", "#2c3580", "#4a58c0"],
        COLLAR: ["#6f5fc8", "#a99be8", "#ece6ff", "#ffffff"],
        TIE: ["#5c0a2c", "#99103f", "#ff2748", "#ff6a7c"],
        TEETH: ["#b48ac0", "#d9b8d8", "#fff6ea", "#ffffff"],
        GLASSES: ["#160a2b", "#160a2b", "#160a2b", "#ffd76a"],
        "ink": "#160a2b", "pink": "#ff4fa3", "pink_hot": "#ffc2df", "cyan": "#35d6ff", "blush": "#ff5f7a",
    },
    "neon": {
        SKIN: ["#1a0f4a", "#7a2a8c", "#f07c6e", "#ffd9a8"],
        HAIR: ["#2a1f7a", "#6f7fe6", "#cfe0ff", "#ffffff"],
        BROW: ["#2a1f7a", "#6f7fe6", "#dfe8ff", "#ffffff"],
        SUIT: ["#05041a", "#0d0b2e", "#1b2470", "#2f5cff"],
        LAPEL: ["#05041a", "#12144a", "#243090", "#3f6cff"],
        COLLAR: ["#4a4ad0", "#8fa0ff", "#e8f0ff", "#ffffff"],
        TIE: ["#4a0626", "#a00a3c", "#ff1f4f", "#ff7a8c"],
        TEETH: ["#9a8ad0", "#cfc0f0", "#ffffff", "#ffffff"],
        GLASSES: ["#0a0620", "#0a0620", "#0a0620", "#7df9ff"],
        "ink": "#0a0620", "pink": "#ff2a6d", "pink_hot": "#ffb0c8", "cyan": "#05d9e8", "blush": "#ff4f6a",
    },
    "water": {
        SKIN: ["#7a5aa8", "#d98aa8", "#f6b8a8", "#ffe6d4"],
        HAIR: ["#8a8ad0", "#b8c0f0", "#eef0ff", "#ffffff"],
        BROW: ["#8a8ad0", "#b8c0f0", "#eef0ff", "#ffffff"],
        SUIT: ["#2a2a6a", "#3a3f8a", "#5a66b8", "#8a9ae0"],
        LAPEL: ["#2a2a6a", "#444a9a", "#6672c4", "#96a6ea"],
        COLLAR: ["#a8a0e8", "#d0c8f8", "#f8f4ff", "#ffffff"],
        TIE: ["#a02a5a", "#d8487a", "#ff7a9a", "#ffb0c0"],
        TEETH: ["#d0b8e0", "#eedcf0", "#ffffff", "#ffffff"],
        GLASSES: ["#2a2a6a", "#2a2a6a", "#2a2a6a", "#ffffff"],
        "ink": "#2b2f7a", "pink": "#ff8fc0", "pink_hot": "#ffd8ea", "cyan": "#7fe6e0", "blush": "#ff8fa0",
    },
}

PRESETS = {
    # 만화 인쇄풍: 색면 + 망점 + 잉크선 (주인공 세계의 화풍)
    "comic": dict(palette="comic", dot=9.0, band=0.24, line=1.0, facet=0, hatch=True, ca=2.5, grain=0.10, soft=0.0, offset_ink=True),
    # 각진 면 + 네온: 법선을 면 단위로 끊어 깎아 낸 듯한 조형
    "neon": dict(palette="neon", dot=0.0, band=0.0, line=1.2, facet=90, hatch=True, ca=3.5, grain=0.08, soft=0.0, offset_ink=True),
    # 수채 워시: 번지는 색, 가는 선
    "water": dict(palette="water", dot=0.0, band=0.0, line=0.6, facet=0, hatch=False, ca=0.0, grain=0.16, soft=5.0, offset_ink=False),
    # 굵은 망점 인쇄: 망점이 화면을 지배하고 색판이 크게 어긋남
    "print": dict(palette="comic", dot=15.0, band=0.55, line=1.3, facet=0, hatch=False, ca=5.0, grain=0.12, soft=0.0, offset_ink=True),
}


def _noise(shape, sigma, seed):
    r = np.random.default_rng(seed).standard_normal(shape).astype(F)
    n = ndi.gaussian_filter(r, sigma)
    return n / (np.abs(n).max() + 1e-6)


def _fib(n):
    i = np.arange(n, dtype=F) + 0.5
    phi = np.arccos(1 - 2 * i / n)
    th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], -1).astype(F)


def _paint_torso(g):
    """몸통 표면에 셔츠, 넥타이, 라펠을 칠한다 (모델 좌표 기준)."""
    mat = g["mat"].copy()
    bs = g["P"].get("body", 1.0)
    anc = np.array([0, -1.30, -0.15], dtype=F)
    p = (g["pos"] - anc) / bs + anc
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    suit = (mat == SUIT) & (z > -0.15)
    half = 0.05 + 0.50 * np.clip((y + 2.55) / 1.45, 0, 1)
    shirt = suit & (x < half)
    lapel = suit & (x >= half) & (x < half + 0.26) & (y > -2.7)
    px = p[..., 0]
    tie_w = np.where(y > -1.50, 0.115, 0.075 + 0.07 * np.clip((-1.50 - y) / 1.2, 0, 1))
    tie = suit & (np.abs(px) < tie_w) & (y < -1.20)
    mat[shirt] = COLLAR
    mat[lapel] = LAPEL
    mat[tie] = TIE
    return mat


def stylize(g, preset="comic", seed=1):
    S = PRESETS[preset]
    pal = PALETTES[S["palette"]]
    W, H = g["size"]
    k = W / 1000.0  # 해상도 배율
    alpha = g["alpha"]
    nor = g["nor"].copy()
    R = g["R"]
    mat = _paint_torso(g)

    if S["facet"]:
        dirs = _fib(S["facet"])
        flat = nor.reshape(-1, 3)
        idx = np.argmax(flat @ dirs.T, 1)
        fm = (mat == SKIN) | (mat == HAIR) | (mat == BROW)
        nor = np.where(fm[..., None], dirs[idx].reshape(nor.shape), nor)

    L = g["light"]
    view = g["view"]
    lam = np.clip((nor * L).sum(-1), 0, 1) * g["shadow"]
    wob = _noise((H, W), 26 * k, seed) * 0.07 + _noise((H, W), 6 * k, seed + 1) * 0.03
    val = lam * 0.85 + g["ao"] * 0.15 + wob

    # 망점 문턱값 지도 (45도 격자)
    ys, xs = np.mgrid[0:H, 0:W].astype(F)
    if S["dot"] > 0:
        s = S["dot"] * k
        a, b = (xs + ys) / (s * 1.414), (xs - ys) / (s * 1.414)
        ht = np.sqrt((a - np.round(a)) ** 2 + (b - np.round(b)) ** 2) / 0.707
        thr = (ht - 0.5) * S["band"]
    else:
        thr = np.zeros((H, W), dtype=F)

    tone = np.zeros((H, W), dtype=np.int8)        # 0 짙은 그림자, 1 그림자, 2 중간, 3 밝음
    tone[val > 0.16 + thr * 0.6] = 1
    tone[val > 0.34 + thr] = 2
    tone[val > 0.64 + thr] = 3
    tone[(g["ao"] < 0.42) & (tone > 0)] = 1

    img = np.zeros((H, W, 3), dtype=F)
    for m, cols in pal.items():
        if not isinstance(m, int):
            continue
        cc = np.stack([hexc(c) for c in cols])
        sel = mat == m
        img[sel] = cc[tone[sel]]

    # 눈: 흰자, 홍채, 동공
    eye = mat == EYE
    if eye.any():
        p = g["pos"][eye]
        c = np.array([0.30, 0.08, 0.78], dtype=F)
        q = p.copy()
        sgn = np.sign(q[:, 0])
        q[:, 0] = np.abs(q[:, 0])
        d = q - c
        d /= np.sqrt((d * d).sum(-1, keepdims=True))
        gaze = view * 0.55 + np.array([0, 0, 1], dtype=F) * 0.45
        gaze = gaze / np.sqrt((gaze * gaze).sum())
        gz = np.stack([gaze[0] * sgn, np.full_like(sgn, gaze[1]), np.full_like(sgn, gaze[2])], -1)
        dd = (d * gz).sum(-1)
        col = np.where((tone[eye] >= 2)[:, None], hexc("#fff6ea"), hexc("#d9b8d8"))
        col = np.where((dd > 0.80)[:, None], hexc("#3b82f6"), col)
        col = np.where((dd > 0.93)[:, None], hexc(pal["ink"]), col)
        img[eye] = col

    # 볼과 코끝의 홍조 (망점)
    skin = mat == SKIN
    p = g["pos"]
    ax = np.abs(p[..., 0])
    cheek = np.sqrt((ax - 0.46) ** 2 + (p[..., 1] + 0.24) ** 2 + (p[..., 2] - 0.60) ** 2 * 0.3)
    nose = np.sqrt(p[..., 0] ** 2 + (p[..., 1] + 0.27) ** 2 + (p[..., 2] - 1.08) ** 2)
    bl = np.maximum(np.clip(1 - cheek / 0.26, 0, 1), np.clip(1 - nose / 0.20, 0, 1) * 0.8)
    s2 = 8.0 * k
    a2, b2 = (xs + ys) / (s2 * 1.414), (xs - ys) / (s2 * 1.414)
    ht2 = np.sqrt((a2 - np.round(a2)) ** 2 + (b2 - np.round(b2)) ** 2) / 0.707
    blm = skin & (tone >= 2) & (bl * 0.9 > ht2)
    if S["soft"] > 0:
        img[skin] = img[skin] * (1 - bl[skin, None] * 0.5) + hexc(pal["blush"]) * bl[skin, None] * 0.5
    else:
        img[blm] = hexc(pal["blush"])

    # 짙은 그림자의 빗금
    if S["hatch"]:
        hp = ((xs + ys) / (7.0 * k)) % 1.0
        hm = alpha & (tone == 0) & (hp < 0.32) & (mat != GLASSES)
        img[hm] = img[hm] * 0.45 + hexc(pal["pink"]) * 0.55
        hm2 = alpha & (tone == 1) & (g["ao"] < 0.55) & (((xs - ys) / (8.0 * k)) % 1.0 < 0.22) & (mat == SKIN)
        img[hm2] = hexc(pal["ink"]) * 0.6 + img[hm2] * 0.4

    # 림라이트 (카메라 기준 방향을 모델 공간으로 옮김)
    fres = (1 - np.clip((nor * view).sum(-1), 0, 1)) ** 2.0
    lp = R @ (np.array([0.92, 0.15, -0.36], dtype=F))
    lc = R @ (np.array([-0.93, 0.22, -0.30], dtype=F))
    rp = fres * np.clip((nor * lp).sum(-1) + 0.35, 0, 1) + wob * 0.4
    rc = fres * np.clip((nor * lc).sum(-1) + 0.25, 0, 1) + wob * 0.4
    nog = alpha & (mat != GLASSES) & (mat != EYE)
    img[nog & (rc > 0.30)] = hexc(pal["cyan"])
    img[nog & (rp > 0.26)] = hexc(pal["pink"])
    img[nog & (rp > 0.52)] = hexc(pal["pink_hot"])

    if S["soft"] > 0:  # 수채: 색을 번지게 한다
        blur = np.stack([ndi.gaussian_filter(img[..., i], S["soft"] * k) for i in range(3)], -1)
        wgt = ndi.gaussian_filter(alpha.astype(F), S["soft"] * k)[..., None]
        img = np.where(wgt > 1e-3, blur / np.maximum(wgt, 1e-3), img)
        wash = _noise((H, W), 40 * k, seed + 5)[..., None] * 0.10
        img = np.clip(img + wash, 0, 1)

    # ---- 잉크선: 3D 정보에서 뽑는다 ----
    def diff(a, dx, dy):
        return np.roll(a, (dy, dx), (0, 1))

    edge = np.zeros((H, W), dtype=bool)
    sil = np.zeros((H, W), dtype=bool)
    n0 = g["nor"]
    for dx, dy in ((1, 0), (0, 1)):
        m2 = diff(mat, dx, dy)
        a2_ = diff(alpha, dx, dy)
        both = alpha & a2_
        edge |= both & (m2 != mat) & (m2 != GLASSES) & (mat != GLASSES)
        edge |= both & (np.abs(diff(g["depth"], dx, dy) - g["depth"]) > 0.05) & (m2 != GLASSES) & (mat != GLASSES)
        edge |= both & ((diff(n0, dx, dy) * n0).sum(-1) < 0.72) & (mat != HAIR) & (mat != GLASSES)
        edge |= both & ((diff(n0, dx, dy) * n0).sum(-1) < 0.35) & (mat == HAIR)
        sil |= alpha ^ a2_
    for arr in (edge, sil):
        arr[:3] = arr[-3:] = False
        arr[:, :3] = arr[:, -3:] = False
    lit = ndi.maximum_filter((rp > 0.2) | (rc > 0.25), size=int(9 * k) | 1)
    sil &= ~lit
    lw = S["line"]
    base = ndi.binary_dilation(edge, iterations=max(1, int(round(1.6 * k * lw))))
    dark = ndi.binary_dilation(edge & (tone <= 1), iterations=max(1, int(round(2.6 * k * lw))))
    silm = ndi.binary_dilation(sil, iterations=max(1, int(round(2.0 * k * lw))))
    line = (base | dark | silm).astype(F)
    # 손으로 그은 듯 흔들기
    dxn = _noise((H, W), 9 * k, seed + 2) * 2.2 * k
    dyn = _noise((H, W), 9 * k, seed + 3) * 2.2 * k
    line = ndi.map_coordinates(line, [ys + dyn, xs + dxn], order=1, mode="constant")
    brk = _noise((H, W), 14 * k, seed + 4)
    line = line * np.clip(1.25 + brk * 1.1, 0, 1)          # 군데군데 끊기는 선
    line = np.clip(ndi.gaussian_filter(line, 0.7 * k) * 1.5, 0, 1)

    a_out = alpha.astype(F)
    if S["soft"] > 0:
        a_out = np.clip(ndi.gaussian_filter(a_out, S["soft"] * 0.9 * k) * 1.25, 0, 1)
        a_out *= np.clip(1.0 + _noise((H, W), 18 * k, seed + 6) * 0.5, 0, 1) * 0.3 + 0.7
    a_out = np.maximum(a_out, line)

    ink = hexc(pal["ink"])
    if S["offset_ink"]:
        off = np.roll(line, (int(round(3 * k)), int(round(4 * k))), (0, 1))
        img = img * (1 - off[..., None] * 0.85) + hexc(pal["pink"]) * off[..., None] * 0.85
    img = img * (1 - line[..., None]) + ink * line[..., None]

    # 종이 입자
    gr = np.random.default_rng(seed + 9).standard_normal((H, W)).astype(F)
    gr = ndi.gaussian_filter(gr, 0.8 * k)
    gr = gr / (np.abs(gr).max() + 1e-6)
    img = np.clip(img * (1.0 + gr[..., None] * S["grain"] * 2.2), 0, 1)

    # 색수차 (색판 어긋남)
    rgba = np.concatenate([img * a_out[..., None], a_out[..., None]], -1)
    sft = int(round(S["ca"] * k))
    if sft > 0:
        r = np.roll(rgba[..., [0, 3]], -sft, 1)
        b = np.roll(rgba[..., [2, 3]], sft, 1)
        out_a = np.maximum(np.maximum(r[..., 1], b[..., 1]), rgba[..., 3])
        rgba = np.stack([r[..., 0], rgba[..., 1], b[..., 0], out_a], -1)
    a = rgba[..., 3:4]
    rgb = np.where(a > 1e-4, rgba[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.concatenate([np.clip(rgb, 0, 1), a], -1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")

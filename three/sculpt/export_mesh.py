#!/usr/bin/env python3
"""SDF 조형을 부위별 메시로 뽑아 three.js가 읽는 형식으로 저장한다.

출력: ../public/models/<이름>.json (목록) + <이름>.bin (정점: 위치3, 법선3, 차폐1 / 인덱스)
사용: python3 export_mesh.py [품질: draft|final]
"""
import json
import os
import sys
import time

import numpy as np
from skimage import measure

import model as M

F = np.float32
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "models")

# 부위별 경계 상자와 격자 간격 (draft, final)
BOXES = dict(
    skin=((-1.05, -1.80, -1.05), (1.05, 1.10, 1.25), (0.016, 0.010)),
    teeth=((-0.50, -0.80, 0.55), (0.50, -0.42, 0.98), (0.012, 0.007)),
    brow=((-0.66, 0.16, 0.54), (0.66, 0.42, 0.96), (0.012, 0.007)),
    hair=((-1.30, -0.75, -1.20), (1.30, 1.25, 0.80), (0.016, 0.010)),
    suit=((-1.95, -4.45, -1.00), (1.95, -1.20, 0.75), (0.040, 0.022)),
    lapel=((-0.85, -3.20, 0.38), (0.85, -1.35, 0.66), (0.014, 0.008)),
    collar=((-0.70, -1.80, -0.75), (0.70, -1.08, 0.50), (0.014, 0.008)),
    tie=((-0.20, -3.60, 0.36), (0.20, -1.45, 0.62), (0.012, 0.007)),
    cap=((-1.15, 0.55, -1.25), (1.15, 1.45, 1.35), (0.016, 0.010)),
)


def sample(fn, P, lo, hi, h):
    xs = np.arange(lo[0], hi[0] + h, h, dtype=F)
    ys = np.arange(lo[1], hi[1] + h, h, dtype=F)
    zs = np.arange(lo[2], hi[2] + h, h, dtype=F)
    vol = np.empty((len(xs), len(ys), len(zs)), dtype=F)
    yy, zz = np.meshgrid(ys, zs, indexing="ij")
    for i, x in enumerate(xs):
        p = np.stack([np.full(yy.size, x, dtype=F), yy.ravel(), zz.ravel()], -1)
        vol[i] = fn(p, P).reshape(yy.shape)
    return vol


def chunked(fn, p, P, n=400000):
    return np.concatenate([fn(p[i:i + n], P) for i in range(0, len(p), n)])


def build_part(name, P, final):
    fn = M.PARTS[name]
    lo, hi, hs = BOXES[name]
    bs = P["body"] if name in ("suit", "lapel", "collar", "tie") else 1.0
    anc = np.array(M.BODY_ANCHOR)
    lo = tuple((np.array(lo) - anc) * bs + anc) if bs != 1.0 else lo
    hi = tuple((np.array(hi) - anc) * bs + anc) if bs != 1.0 else hi
    h = hs[1] if final else hs[0]
    vol = sample(fn, P, lo, hi, h)
    verts, faces, _, _ = measure.marching_cubes(vol, level=0.0, spacing=(h, h, h))
    verts = (verts + np.array(lo)).astype(F)
    e = F(0.003)
    nor = np.zeros_like(verts)
    for k in np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], dtype=F):
        nor += k * chunked(fn, verts + k * e, P)[:, None]
    nor /= np.maximum(np.sqrt((nor * nor).sum(-1, keepdims=True)), 1e-6)
    ao = np.zeros(len(verts), dtype=F)
    for i, hh in enumerate((0.04, 0.10, 0.20, 0.34)):
        ao += (F(hh) - chunked(M.scene, verts + nor * F(hh), P)) * F(1.0 / (1.6 ** i))
    ao = np.clip(1.0 - 1.6 * ao, 0, 1)
    # marching_cubes의 면 방향을 바깥쪽으로 맞춘다
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    fn_ = np.cross(b - a, c - a)
    if (fn_ * nor[faces[:, 0]]).sum(-1).mean() < 0:
        faces = faces[:, ::-1]
    return np.concatenate([verts, nor, ao[:, None]], 1).astype(F), faces.astype(np.uint32)


def export(name, P=None, final=True, parts=None):
    P = {**M.DEFAULT, **(P or {})}
    os.makedirs(OUT, exist_ok=True)
    manifest = dict(name=name, params=P, eye=dict(center=[float(c) for c in M.eye_center(P)], radius=float(M.eye_r(P))),
                    glasses_z=float(M.glasses_z(P)), body_anchor=M.BODY_ANCHOR, parts={})
    blob = bytearray()
    for part in (parts or M.PARTS):
        if part == "cap" and P["cap"] <= 0:
            continue
        t0 = time.time()
        vb, ib = build_part(part, P, final)
        manifest["parts"][part] = dict(vOffset=len(blob), vCount=len(vb), iOffset=len(blob) + vb.nbytes, iCount=ib.size)
        blob += vb.tobytes() + ib.tobytes()
        print(f"  {part}: {len(vb)} verts, {len(ib)} tris, {time.time() - t0:.1f}s", flush=True)
    with open(os.path.join(OUT, name + ".bin"), "wb") as f:
        f.write(blob)
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(manifest, f)
    print(f"{name}: {len(blob) / 1e6:.1f} MB")


VARIANTS = dict(
    smile=dict(),
    laugh=dict(teeth_show=1.0, mouth_open=0.45, smile=1.6, eyes_closed=0.8),
    talk=dict(mouth_open=0.7, teeth_show=0.6, smile=0.5),
    calm=dict(teeth_show=0.0, smile=0.8),
    rest=dict(teeth_show=0.0, smile=0.8, eyes_closed=1.0),
)

# 인물: 기본값(노년)에서 달라지는 조형 값
CHARACTERS = dict(
    elder=dict(),
    boy=dict(age=0.0, taper=0.42, eye=1.36, nose=0.55, jowl=0.62, brow=0.60, ears=1.05, body=0.78, cap=1.0, cloth=1, glasses=0,
             squash=0.80, cranium=1.03),
)

if __name__ == "__main__":
    # 사용: python3 export_mesh.py [draft|mid|final] [--boy] 표정...
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    who = "boy" if "--boy" in sys.argv else "elder"
    final = (args[0] if args else "draft") == "final"
    if args and args[0] == "mid":       # 다듬는 동안 쓰는 중간 품질
        BOXES["skin"] = BOXES["skin"][:2] + ((0.013, 0.013),)
        BOXES["hair"] = BOXES["hair"][:2] + ((0.014, 0.014),)
    which = args[1:] or ["smile"]
    for i, name in enumerate(which):
        # 표정이 바뀌어도 몸과 머리카락은 같으므로 첫 표정에서만 전부 뽑는다
        export(name if who == "elder" else f"{who}-{name}", {**CHARACTERS[who], **VARIANTS[name]}, final,
               parts=None if i == 0 else ["skin", "teeth"])

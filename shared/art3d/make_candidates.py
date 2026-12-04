"""시안 여러 개를 한꺼번에 렌더한다: 조형(모델 파라미터) × 화풍(프리셋)."""
import os, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

REAL = dict()                                                                                   # 실제 비율
CARI = dict(nose=1.22, ears=1.35, jowl=1.25, glasses=1.2, cranium=1.06, brow=1.3, hair=1.3, body=0.76)   # 캐리커처: 큰 머리
SHARP = dict(nose=1.15, ears=1.2, jowl=1.1, glasses=1.15, cranium=1.03, smooth=0.3, hair=1.2, body=0.88)  # 각진 조형
LAUGH = dict(CARI, teeth_show=1.0, smile=1.3)

CANDIDATES = [
    ("A-real-comic", REAL, "comic"),
    ("B-caricature-comic", CARI, "comic"),
    ("C-sharp-neon", SHARP, "neon"),
    ("D-real-watercolor", REAL, "water"),
    ("E-caricature-print", LAUGH, "print"),
]

def run(args):
    name, P, preset, w, h, out = args
    from render import render
    from stylize import stylize
    g = render(P, width=w, height=h)
    stylize(g, preset).save(os.path.join(out, name + ".png"))
    return name

if __name__ == "__main__":
    w = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "candidates")
    os.makedirs(out, exist_ok=True)
    with Pool(4) as pool:
        for n in pool.imap_unordered(run, [(n, P, s, w, int(w * 1.2), out) for n, P, s in CANDIDATES]):
            print("done", n, flush=True)

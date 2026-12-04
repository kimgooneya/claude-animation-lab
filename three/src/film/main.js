// 60초 영상의 한 프레임을 그린다: 2D 장면(망점, 글자, 칸) 위에 three.js 캐릭터를 합성한다.
// window.renderFrame(f)를 부르면 캔버스에 f번째 프레임(30fps, 0~1799)이 그려진다.
import { createCharacterView } from '../view.js';
import { W, H, C, glitch, finish, fill } from './gfx.js';
import { SCENES, INNER_CUTS, TOTAL } from './scenes.js';

const canvas = document.createElement('canvas');
canvas.width = W; canvas.height = H;
document.body.appendChild(canvas);
const ctx = canvas.getContext('2d', { willReadFrequently: true });

await Promise.all(['400 100px "Bangers"', '400 100px "Black Han Sans"', '700 100px "Gothic A1"', '800 100px "Gothic A1"', '700 100px "Comic Neue"']
  .map(f => document.fonts.load(f, 'A가1')));

const view = await createCharacterView({ width: 1100, height: 1100, exprs: ['smile', 'laugh', 'talk', 'calm', 'rest'] });
const boyView = await createCharacterView({ width: 900, height: 900, exprs: ['smile', 'laugh'], preset: 'boy', prefix: 'boy-' });
let gf = 0;
const env = {
  /** 캐릭터를 (x 가운데, y 바닥) 기준 높이 h로 그린다. 나머지는 자세 값. */
  char(c, lf, { x, y, h, slow, who, ...pose }) {
    const v = who === 'boy' ? boyView : view;
    v.draw({ ...pose, frame: gf });
    const w = h * v.width / v.height;
    c.drawImage(v.canvas, x - w / 2, y - h, w, h);
  },
};

const CUTS = [...SCENES.filter(s => s.from > 0 && !s.calm).map(s => s.from), ...INNER_CUTS];

window.renderFrame = (f) => {
  gf = f;
  const sc = SCENES.find(s => f >= s.from && f < s.to) || SCENES[SCENES.length - 1];
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  ctx.save();
  // 카메라: 장면마다 아주 느리게 다가간다 (그림은 끊기고 카메라는 부드럽게)
  const z = 1 + (sc.calm ? 0.025 : 0.04) * (f - sc.from) / (sc.to - sc.from);
  ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  sc.draw(ctx, f - sc.from, env);
  ctx.restore();
  // 장면이 바뀌는 순간 3프레임 동안 화면이 깨진다
  for (const cut of CUTS) {
    const d = f - cut;
    if (d >= -1 && d < 3) glitch(ctx, cut * 7 + d, d < 0 ? 0.5 : 1 - d * 0.3);
  }
  if (sc.calmEnd && f >= sc.to - 8) { ctx.save(); ctx.globalAlpha = (f - (sc.to - 8) + 1) / 8; fill(ctx, C.navy); ctx.restore(); }
  finish(ctx, f, { grain: sc.calm ? 0.07 : 0.10, ca: 3 });
  return f;
};
window.TOTAL = TOTAL;
window.READY = true;

// 캐릭터 미리보기. 주소 인자: w, h, yaw, pitch, preset, exprs(쉼표로 구분), span, cy, who(boy면 소년)
import { createCharacterView } from './view.js';

const q = new URLSearchParams(location.search);
const exprs = (q.get('exprs') || 'smile').split(',');
const view = await createCharacterView({
  width: +(q.get('w') || 1000), height: +(q.get('h') || 1200), exprs, preset: q.get('preset') || 'comic', prefix: q.get('who') ? q.get('who') + '-' : '',
});
document.body.appendChild(view.canvas);

const base = { yaw: +(q.get('yaw') || 24), pitch: +(q.get('pitch') || 4), span: +(q.get('span') || 4.4), cy: +(q.get('cy') || -0.78) };
window.draw = (opts = {}) => view.draw({ ...base, ...opts });
window.draw();
window.READY = true;

// 영상 장면이 함께 쓰는 2D 그리기 도구: 색, 시간 함수, 망점, 집중선, 글자, 칸, 말풍선, 글리치.
export const W = 1920, H = 1080;

export const C = {
  ink: '#160a2b', night: '#1c1040', navy: '#14122e', purple: '#3a1a6e', violet: '#6f3fd6', lilac: '#a99be8',
  magenta: '#ff2e88', pink: '#ff4fa3', hot: '#ffc2df', cyan: '#35d6ff', teal: '#12b5c9',
  yellow: '#ffd400', gold: '#ffb400', orange: '#ff9d3c', red: '#ff2748', paper: '#fff6ea', white: '#ffffff',
  lime: '#b6f24a', green: '#12a37a', forest: '#0a5c50', brick: '#c2413a',
};

export const F = {
  en: '"Bangers"', ko: '"Black Han Sans"', body: '"Gothic A1"', quote: '"Comic Neue"',
};

// ---------- 시간 ----------
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const prog = (f, a, b) => clamp((f - a) / (b - a));
export const twos = f => Math.floor(f / 2) * 2;            // 2프레임에 한 번만 움직이기
export const threes = f => Math.floor(f / 3) * 3;
export const ease = {
  out: t => 1 - Math.pow(1 - t, 3),
  in: t => t * t * t,
  inOut: t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  back: t => 1 + 2.4 * Math.pow(t - 1, 3) + 1.4 * Math.pow(t - 1, 2),          // 살짝 넘쳤다 돌아오기
  slam: t => (t < 0.7 ? Math.pow(t / 0.7, 3) * 1.08 : 1.08 - 0.08 * ((t - 0.7) / 0.3)),  // 쾅 찍히기
};
export function rng(seed) {
  let a = (seed * 2654435761) >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ---------- 면 ----------
export function fill(ctx, color, x = 0, y = 0, w = W, h = H) { ctx.fillStyle = color; ctx.fillRect(x, y, w, h); }

/** 45도 망점. r(x, y)는 0~1의 점 크기. */
export function halftone(ctx, { x = 0, y = 0, w = W, h = H, size = 18, color = C.ink, r = () => 0.5, angle = 45, alpha = 1 }) {
  ctx.save();
  ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
  ctx.fillStyle = color; ctx.globalAlpha *= alpha;
  const a = angle * Math.PI / 180, cs = Math.cos(a), sn = Math.sin(a);
  const cx = x + w / 2, cy = y + h / 2, R = Math.hypot(w, h) / 2 + size;
  const n = Math.ceil(R / size);
  ctx.beginPath();
  for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) {
    const px = cx + (i * cs - j * sn) * size, py = cy + (i * sn + j * cs) * size;
    if (px < x - size || px > x + w + size || py < y - size || py > y + h + size) continue;
    const rr = clamp(r(px, py)) * size * 0.72;
    if (rr < 0.6) continue;
    ctx.moveTo(px + rr, py); ctx.arc(px, py, rr, 0, 6.2832);
  }
  ctx.fill();
  ctx.restore();
}

/** 중심에서 퍼지는 쐐기 줄무늬 (폭발 배경). */
export function burst(ctx, cx, cy, { n = 24, colors = [C.yellow, C.gold], rot = 0, radius = 2400, inner = 0 }) {
  for (let i = 0; i < n; i++) {
    const a0 = rot + (i / n) * 6.2832, a1 = rot + ((i + 1) / n) * 6.2832;
    ctx.fillStyle = colors[i % colors.length];
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a0) * inner, cy + Math.sin(a0) * inner);
    ctx.lineTo(cx + Math.cos(a0) * radius, cy + Math.sin(a0) * radius);
    ctx.lineTo(cx + Math.cos(a1) * radius, cy + Math.sin(a1) * radius);
    ctx.lineTo(cx + Math.cos(a1) * inner, cy + Math.sin(a1) * inner);
    ctx.fill();
  }
}

/** 가장자리에서 중심으로 꽂히는 집중선. */
export function speedLines(ctx, cx, cy, { n = 70, seed = 1, color = C.ink, inner = 420, outer = 1500, width = 26, alpha = 1 }) {
  const r = rng(seed);
  ctx.save(); ctx.fillStyle = color; ctx.globalAlpha *= alpha;
  for (let i = 0; i < n; i++) {
    const a = (i + r() * 0.8) / n * 6.2832, w = (0.25 + r()) * width / outer, r0 = inner * (0.75 + r() * 0.7);
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0 * 0.75);
    ctx.lineTo(cx + Math.cos(a - w) * outer, cy + Math.sin(a - w) * outer);
    ctx.lineTo(cx + Math.cos(a + w) * outer, cy + Math.sin(a + w) * outer);
    ctx.fill();
  }
  ctx.restore();
}

/** 삐죽삐죽한 폭발 모양 (효과음 뒤). */
export function spiky(ctx, cx, cy, rx, ry, { n = 14, depth = 0.32, seed = 3, fill: fc = C.yellow, stroke = C.ink, lw = 10, rot = 0 }) {
  const r = rng(seed);
  ctx.beginPath();
  for (let i = 0; i < n * 2; i++) {
    const a = rot + (i / (n * 2)) * 6.2832, k = i % 2 ? 1 - depth * (0.7 + r() * 0.6) : 1 + r() * 0.12;
    const px = cx + Math.cos(a) * rx * k, py = cy + Math.sin(a) * ry * k;
    i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
  }
  ctx.closePath();
  ctx.lineJoin = 'miter'; ctx.miterLimit = 3;
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
  ctx.fillStyle = fc; ctx.fill();
}

// ---------- 글자 ----------
/**
 * 만화식 글자. 옵션: font, size, fill, stroke(외곽선 색), lw, align, rot(도), skew, spacing(px),
 * drop({dx, dy, color}: 딱딱한 그림자), misreg(px: 청록·분홍 판이 어긋난 정도), alpha, weight, maxWidth
 */
export function text(ctx, str, x, y, o = {}) {
  const { font = F.body, size = 48, fill: fc = C.paper, stroke = null, lw = size * 0.14, align = 'left', baseline = 'alphabetic',
    rot = 0, skew = 0, spacing = 0, drop = null, misreg = 0, alpha = 1, weight = 800, scale = 1, scaleX = 1 } = o;
  ctx.save();
  ctx.translate(x, y);
  if (rot) ctx.rotate(rot * Math.PI / 180);
  if (skew) ctx.transform(1, 0, -skew, 1, 0, 0);
  if (scale !== 1 || scaleX !== 1) ctx.scale(scale * scaleX, scale);
  ctx.font = `${weight} ${size}px ${font}`;
  ctx.textAlign = align; ctx.textBaseline = baseline;
  ctx.letterSpacing = `${spacing}px`;
  ctx.lineJoin = 'round'; ctx.miterLimit = 2;
  ctx.globalAlpha *= alpha;
  const put = (dx, dy, color, withStroke) => {
    if (withStroke && stroke) { ctx.strokeStyle = withStroke === true ? stroke : withStroke; ctx.lineWidth = lw; ctx.strokeText(str, dx, dy); }
    ctx.fillStyle = color; ctx.fillText(str, dx, dy);
  };
  if (drop) put(drop.dx, drop.dy, drop.color, drop.color);
  if (misreg) { put(-misreg, 0, C.cyan, stroke ? C.cyan : false); put(misreg, misreg * 0.5, C.magenta, stroke ? C.magenta : false); }
  put(0, 0, fc, true);
  const w = ctx.measureText(str).width;
  ctx.restore();
  return w;
}

export function measure(ctx, str, { font = F.body, size = 48, weight = 800, spacing = 0 }) {
  ctx.save(); ctx.font = `${weight} ${size}px ${font}`; ctx.letterSpacing = `${spacing}px`;
  const w = ctx.measureText(str).width; ctx.restore(); return w;
}

/** 낱말 단위로 줄을 나눈다. */
export function wrap(ctx, str, maxWidth, o) {
  const words = str.split(' '); const lines = []; let cur = '';
  for (const wd of words) {
    const t = cur ? cur + ' ' + wd : wd;
    if (measure(ctx, t, o) > maxWidth && cur) { lines.push(cur); cur = wd; } else cur = t;
  }
  if (cur) lines.push(cur);
  return lines;
}

/** 설명 상자: 기울어진 색 상자 + 딱딱한 그림자 + 글자. (x, y)는 상자 왼쪽 위. */
export function caption(ctx, str, x, y, o = {}) {
  const { size = 44, bg = C.yellow, fg = C.ink, pad = 22, rot = -1.5, shadow = C.ink, border = C.ink, font = F.body, weight = 800, align = 'left', scale = 1, shadowOff = 10 } = o;
  const w = measure(ctx, str, { font, size, weight }) + pad * 2, h = size * 1.42 + pad * 0.6;
  ctx.save();
  ctx.translate(x + (align === 'center' ? 0 : w / 2), y + h / 2);
  ctx.rotate(rot * Math.PI / 180); ctx.scale(scale, scale);
  ctx.translate(-w / 2, -h / 2);
  if (shadow) { ctx.fillStyle = shadow; ctx.fillRect(shadowOff, shadowOff, w, h); }
  ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
  if (border) { ctx.strokeStyle = border; ctx.lineWidth = 5; ctx.strokeRect(0, 0, w, h); }
  ctx.font = `${weight} ${size}px ${font}`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.fillStyle = fg;
  ctx.fillText(str, pad, h / 2 + size * 0.04);
  ctx.restore();
  return { w, h };
}

// ---------- 칸 ----------
/** 네 꼭짓점으로 된 만화 칸. draw()는 칸 안쪽에만 그려진다. */
export function panel(ctx, pts, draw, { border = C.ink, lw = 14, shadow = null, shadowOff = [16, 16] } = {}) {
  const path = (dx = 0, dy = 0) => { ctx.beginPath(); pts.forEach(([px, py], i) => (i ? ctx.lineTo(px + dx, py + dy) : ctx.moveTo(px + dx, py + dy))); ctx.closePath(); };
  if (shadow) { path(shadowOff[0], shadowOff[1]); ctx.fillStyle = shadow; ctx.fill(); }
  ctx.save(); path(); ctx.clip(); draw(); ctx.restore();
  path(); ctx.lineJoin = 'miter'; ctx.strokeStyle = border; ctx.lineWidth = lw; ctx.stroke();
}

/** 말풍선. (x, y, w, h)는 몸통, tail은 꼬리 끝 좌표. */
export function bubble(ctx, x, y, w, h, tail, { fill: fc = C.paper, stroke = C.ink, lw = 9, r = 70, shadow = C.ink, tailW = 70, tailAt = 0.2 } = {}) {
  const body = (dx = 0, dy = 0) => {
    ctx.beginPath();
    ctx.roundRect(x + dx, y + dy, w, h, r);
  };
  const tailPath = (dx = 0, dy = 0) => {
    const bx = x + w * tailAt, by = tail[1] > y + h / 2 ? y + h - 4 : y + 4;
    ctx.beginPath(); ctx.moveTo(bx + dx, by + dy); ctx.lineTo(tail[0] + dx, tail[1] + dy); ctx.lineTo(bx + tailW + dx, by + dy); ctx.closePath();
  };
  ctx.lineJoin = 'round';
  if (shadow) { ctx.fillStyle = shadow; body(12, 12); ctx.fill(); tailPath(12, 12); ctx.fill(); }
  ctx.strokeStyle = stroke; ctx.lineWidth = lw * 2; tailPath(); ctx.stroke(); body(); ctx.stroke();
  ctx.fillStyle = fc; tailPath(); ctx.fill(); body(); ctx.fill();
}

// ---------- 화면 전체 효과 ----------
let scratch = null;
function scratchCanvas() { if (!scratch) { scratch = document.createElement('canvas'); scratch.width = W; scratch.height = H; } return scratch; }

/** 글리치: 가로 띠를 어긋나게 밀고, 청록·분홍 판을 겹친다. amount 0~1 */
export function glitch(ctx, seed, amount = 1) {
  const s = scratchCanvas(), sc = s.getContext('2d');
  sc.globalCompositeOperation = 'copy'; sc.drawImage(ctx.canvas, 0, 0);
  const r = rng(seed);
  const off = 26 * amount;
  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  // 색 판 어긋남: 원본을 청록·분홍으로 물들여 좌우에 깔고 그 위에 원본을 곱한다
  ctx.fillStyle = C.ink; ctx.fillRect(0, 0, W, H);
  ctx.globalCompositeOperation = 'lighter';
  for (const [dx, tint] of [[-off, '#00ffff'], [off, '#ff0000']]) {
    const t = tintCanvas(s, tint);
    ctx.drawImage(t, dx, 0);
  }
  ctx.restore();
  const n = 5 + Math.floor(r() * 6);
  for (let i = 0; i < n; i++) {
    const y = Math.floor(r() * H), h = 12 + Math.floor(r() * 90), dx = (r() - 0.5) * 240 * amount;
    ctx.drawImage(s, 0, y, W, h, dx, y, W, h);
    if (r() < 0.4) { ctx.fillStyle = r() < 0.5 ? C.cyan : C.magenta; ctx.globalAlpha = 0.55; ctx.fillRect(r() * W * 0.7, y, 200 + r() * 500, 6 + r() * 14); ctx.globalAlpha = 1; }
  }
}
let tintC = null;
function tintCanvas(src, color) {
  if (!tintC) tintC = [0, 1].map(() => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; });
  const c = tintC[color === '#00ffff' ? 0 : 1], g = c.getContext('2d');
  g.globalCompositeOperation = 'copy'; g.drawImage(src, 0, 0);
  g.globalCompositeOperation = 'multiply'; g.fillStyle = color; g.fillRect(0, 0, W, H);
  return c;
}

/** 종이 입자와 가장자리 색수차. 모든 프레임의 마지막에 한 번. */
const grainTiles = [];
export function finish(ctx, frame, { grain = 0.10, ca = 3 } = {}) {
  if (ca > 0) {
    const img = ctx.getImageData(0, 0, W, H), d = img.data, src = new Uint8ClampedArray(d);
    const offs = new Int16Array(W);
    for (let x = 0; x < W; x++) offs[x] = Math.round(ca * Math.pow(Math.abs(x - W / 2) / (W / 2), 1.5) * Math.sign(x - W / 2));
    for (let y = 0; y < H; y++) {
      const row = y * W * 4;
      for (let x = 0; x < W; x++) {
        const o = offs[x]; if (!o) continue;
        const xr = Math.min(W - 1, Math.max(0, x + o)), xb = Math.min(W - 1, Math.max(0, x - o));
        d[row + x * 4] = src[row + xr * 4]; d[row + x * 4 + 2] = src[row + xb * 4 + 2];
      }
    }
    ctx.putImageData(img, 0, 0);
  }
  if (grain > 0) {
    if (!grainTiles.length) {
      for (let t = 0; t < 4; t++) {
        const c = document.createElement('canvas'); c.width = c.height = 320; const g = c.getContext('2d');
        const im = g.createImageData(320, 320), r = rng(77 + t);
        for (let i = 0; i < im.data.length; i += 4) { const v = 128 + (r() + r() - 1) * 110; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
        g.putImageData(im, 0, 0); grainTiles.push(c);
      }
    }
    ctx.save();
    ctx.globalCompositeOperation = 'overlay'; ctx.globalAlpha = grain;
    ctx.fillStyle = ctx.createPattern(grainTiles[Math.floor(frame / 2) % 4], 'repeat');
    ctx.scale(2, 2); ctx.fillRect(0, 0, W / 2, H / 2);
    ctx.restore();
  }
}

// 공통 스크립트(docs/SCRIPT.md)의 7개 장면. 각 함수는 (ctx, 장면 안 프레임 lf, 도구 env)를 받아 한 프레임을 그린다.
import { W, H, C, F, clamp, lerp, prog, twos, threes, ease, rng, fill, halftone, burst, speedLines, spiky, text, measure, caption, panel, bubble } from './gfx.js';

const TAU = Math.PI * 2;

// ============ S1 타이틀 (0–180) ============
function s1(ctx, lf, env) {
  fill(ctx, C.night);
  const p0 = ease.out(prog(lf, 0, 26));
  halftone(ctx, { size: 22, color: C.purple, r: (x, y) => p0 * 1.5 - Math.hypot(x - 960, y - 540) / 1150 });
  halftone(ctx, { size: 22, color: C.magenta, alpha: 0.9, r: (x, y) => (p0 * 1.1 - Math.hypot(x - 1460, y - 560) / 760) * 0.9 });

  // 폭발 원판 + 캐릭터
  if (lf >= 58) {
    const pb = ease.back(prog(twos(lf), 58, 74));
    ctx.save();
    ctx.beginPath(); ctx.arc(1470, 600, 560 * pb, 0, TAU); ctx.clip();
    burst(ctx, 1470, 600, { n: 28, colors: [C.magenta, C.pink], rot: twos(lf) * 0.012 });
    halftone(ctx, { x: 900, y: 0, w: 1020, h: 1080, size: 16, color: C.hot, alpha: 0.5, r: (x, y) => 0.75 - Math.hypot(x - 1470, y - 600) / 620 });
    ctx.restore();
    ctx.beginPath(); ctx.arc(1470, 600, 560 * pb, 0, TAU); ctx.lineWidth = 16; ctx.strokeStyle = C.ink; ctx.stroke();
    ctx.beginPath(); ctx.arc(1470, 600, 560 * pb + 22, 0, TAU); ctx.lineWidth = 8; ctx.strokeStyle = C.cyan; ctx.stroke();
    speedLines(ctx, 1470, 600, { n: 46, seed: 5 + Math.floor(lf / 3), color: C.cyan, inner: 640, outer: 1700, width: 22, alpha: 0.85 * prog(lf, 62, 70) });

    const pc = ease.back(prog(twos(lf), 62, 82));
    const laugh = lf >= 76 && lf < 128;
    env.char(ctx, lf, {
      x: 1470, y: 1090 + (1 - pc) * 900, h: 1050,
      yaw: lerp(-38, 14, ease.out(prog(lf, 62, 90))) + Math.sin(twos(lf) * 0.07) * 2.5,
      headPitch: laugh ? -5 + Math.sin(twos(lf) * 0.9) * 2.5 : 0, headRoll: laugh ? Math.sin(twos(lf) * 0.45) * 2 : 0,
      expr: laugh ? 'laugh' : 'smile', span: 4.3, cy: -0.72,
    });
  }

  // 제목: 한 줄씩 쾅 찍힌다
  const line = (str, y, at) => {
    if (lf < at) return;
    const p = ease.slam(prog(lf, at, at + 9));
    const land = lf - (at + 9);
    const shake = land >= 0 && land < 6 ? (land % 2 ? -7 : 7) * (1 - land / 6) : 0;
    text(ctx, str, 118 + shake, y - shake * 0.4, {
      font: F.en, size: 372, weight: 400, fill: C.yellow, stroke: C.ink, lw: 34, spacing: 6,
      drop: { dx: 14, dy: 14, color: C.magenta }, misreg: land >= 0 && land < 5 ? 18 : 0,
      scale: lerp(3.2, 1, p), rot: lerp(-7, -2.5, p), alpha: prog(lf, at, at + 3),
    });
  };
  line('WARREN', 400, 20);
  line('BUFFETT', 716, 31);

  if (lf >= 92) {
    const p = ease.back(prog(twos(lf), 92, 104));
    text(ctx, '1930 – 2026', 128, 880, { font: F.ko, size: 140, weight: 400, fill: C.paper, stroke: C.ink, lw: 18, drop: { dx: 8, dy: 8, color: C.cyan }, scale: p, rot: -2.5 });
  }
  if (lf >= 108) caption(ctx, '오마하의 현인', 136, 926, { size: 66, bg: C.cyan, rot: -2.5, scale: ease.back(prog(twos(lf), 108, 120)) });
}

// ============ S2 시작 (180–450) ============
function skyline(ctx, x0, x1, base, seed, color, hMin, hMax) {
  const r = rng(seed); ctx.fillStyle = color;
  let x = x0;
  while (x < x1) {
    const w = 60 + r() * 110, h = hMin + r() * (hMax - hMin), kind = r();
    ctx.beginPath();
    if (kind < 0.45) { ctx.moveTo(x, base); ctx.lineTo(x, base - h); ctx.lineTo(x + w / 2, base - h - w * 0.38); ctx.lineTo(x + w, base - h); ctx.lineTo(x + w, base); }   // 지붕 있는 집
    else if (kind < 0.7) { ctx.rect(x, base - h * 1.5, w * 0.55, h * 1.5); ctx.arc(x + w * 0.275, base - h * 1.5, w * 0.275, Math.PI, 0); }                                // 곡물 저장탑
    else ctx.rect(x, base - h * 1.15, w, h * 1.15);
    ctx.fill();
    x += w + r() * 14;
  }
}

function certificate(ctx, cx, cy, rot, scale) {
  ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot * Math.PI / 180); ctx.scale(scale, scale);
  const w = 560, h = 380;
  ctx.fillStyle = C.ink; ctx.fillRect(-w / 2 + 14, -h / 2 + 14, w, h);
  ctx.fillStyle = C.paper; ctx.fillRect(-w / 2, -h / 2, w, h);
  ctx.strokeStyle = C.ink; ctx.lineWidth = 7; ctx.strokeRect(-w / 2, -h / 2, w, h);
  ctx.strokeStyle = C.green; ctx.lineWidth = 10; ctx.strokeRect(-w / 2 + 22, -h / 2 + 22, w - 44, h - 44);
  ctx.lineWidth = 3; ctx.strokeRect(-w / 2 + 38, -h / 2 + 38, w - 76, h - 76);
  text(ctx, 'CITIES SERVICE', 0, -78, { font: F.en, size: 76, weight: 400, fill: C.forest, align: 'center', spacing: 3 });
  text(ctx, 'PREFERRED STOCK', 0, -28, { font: F.quote, size: 30, weight: 700, fill: C.ink, align: 'center', spacing: 4 });
  ctx.strokeStyle = C.ink; ctx.lineWidth = 3;
  for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-200, 14 + i * 26); ctx.lineTo(i === 2 ? 40 : 200, 14 + i * 26); ctx.stroke(); }
  text(ctx, '3 SHARES', -196, 130, { font: F.en, size: 62, weight: 400, fill: C.red });
  ctx.beginPath(); ctx.arc(170, 96, 46, 0, TAU); ctx.fillStyle = C.gold; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.beginPath(); ctx.arc(170, 96, 30, 0, TAU); ctx.lineWidth = 3; ctx.stroke();
  text(ctx, '$', 170, 116, { font: F.en, size: 54, weight: 400, fill: C.ink, align: 'center' });
  ctx.restore();
}

function s2(ctx, lf, env) {
  fill(ctx, C.magenta);
  halftone(ctx, { size: 26, color: C.purple, r: (x, y) => 0.95 - y / 900 + Math.sin(x / 300) * 0.08 });
  speedLines(ctx, 960, 540, { n: 40, seed: 11 + Math.floor(lf / 3), color: C.pink, inner: 700, outer: 1900, width: 30, alpha: 0.7 });

  // 칸 1: 1930년 오마하
  const p1 = ease.back(prog(twos(lf), 0, 16));
  ctx.save(); ctx.translate(-1100 * (1 - p1), 0);
  panel(ctx, [[84, 96], [1010, 60], [1046, 968], [120, 1012]], () => {
    fill(ctx, C.yellow);
    burst(ctx, 560, 820, { n: 30, colors: [C.yellow, C.gold], rot: twos(lf) * 0.006 });
    ctx.beginPath(); ctx.arc(560, 800, 210 + Math.sin(twos(lf) * 0.2) * 4, 0, TAU); ctx.fillStyle = C.orange; ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = C.ink; ctx.stroke();
    halftone(ctx, { x: 60, y: 40, w: 1010, h: 780, size: 18, color: C.red, alpha: 0.75, r: (x, y) => 0.9 - Math.hypot(x - 560, y - 800) / 420 });
    skyline(ctx, 40, 1100, 840, 21, C.violet, 60, 150);
    // 급수탑
    ctx.fillStyle = C.purple; ctx.fillRect(770, 560, 14, 280); ctx.fillRect(876, 560, 14, 280); ctx.fillRect(772, 690, 116, 10);
    ctx.beginPath(); ctx.roundRect(740, 440, 180, 130, 26); ctx.fill();
    ctx.beginPath(); ctx.moveTo(740, 452); ctx.lineTo(830, 392); ctx.lineTo(920, 452); ctx.fill();
    text(ctx, 'OMAHA', 830, 530, { font: F.en, size: 50, weight: 400, fill: C.yellow, align: 'center', spacing: 2 });
    skyline(ctx, 30, 1100, 900, 34, C.ink, 40, 110);
    fill(ctx, C.ink, 0, 895, 1100, 200);
    halftone(ctx, { x: 60, y: 880, w: 1010, h: 140, size: 14, color: C.purple, r: () => 0.5 });
    if (lf >= 14) text(ctx, '1930', 150, 330, { font: F.ko, size: 250, weight: 400, fill: C.paper, stroke: C.ink, lw: 26, drop: { dx: 12, dy: 12, color: C.magenta }, rot: -3, scale: ease.slam(prog(lf, 14, 23)), misreg: lf < 28 ? 14 : 0 });
  }, { shadow: C.ink, lw: 16 });
  if (lf >= 26) caption(ctx, '1930년 8월 30일 · 네브래스카 오마하', 150, 886, { size: 44, bg: C.paper, rot: -2, scale: ease.back(prog(twos(lf), 26, 38)) });
  ctx.restore();

  // 칸 2: 1942년 첫 주식
  if (lf >= 112) {
    const p2 = ease.back(prog(twos(lf), 112, 128));
    ctx.save(); ctx.translate(1000 * (1 - p2), -300 * (1 - p2));
    panel(ctx, [[1086, 52], [1842, 96], [1806, 1020], [1070, 980]], () => {
      fill(ctx, C.cyan);
      burst(ctx, 1450, 520, { n: 22, colors: [C.cyan, C.teal], rot: -twos(lf) * 0.01 });
      halftone(ctx, { x: 1060, y: 40, w: 800, h: 1000, size: 20, color: C.violet, alpha: 0.8, r: (x, y) => (y - 380) / 760 });
      // 소년: 날아오는 증서를 올려다보다가, 받아 들고 활짝 웃는다
      const land = lf - 150;
      const got = land >= 0;
      const hop = got && land < 12 ? Math.sin(Math.min(1, twos(land) / 10) * Math.PI) * 26 : 0;
      env.char(ctx, lf, {
        who: 'boy', x: 1400, y: 1050 - hop + (1 - ease.back(prog(twos(lf), 116, 130))) * 700, h: 700,
        yaw: got ? -6 : -22, headPitch: got ? -3 + Math.sin(twos(lf) * 0.5) * 2 : -10, headYaw: got ? Math.sin(twos(lf) * 0.2) * 4 : -8,
        expr: got ? 'laugh' : 'smile', span: 3.9, cy: -0.6,
      });
      // 증서가 날아와 가슴 앞에 꽂힌다
      const pc = ease.out(prog(lf, 132, 150));
      const wob = land >= 0 && land < 10 ? Math.sin(land * 1.6) * (10 - land) * 0.6 : 0;
      if (lf >= 132) certificate(ctx, lerp(2300, 1440, pc), lerp(-200, 775 - hop, pc), lerp(160, -6, pc) + wob, lerp(1.8, 0.74, pc));
      if (lf >= 150) {
        const ps = ease.back(prog(twos(lf), 150, 160));
        ctx.save(); ctx.translate(1690, 520); ctx.rotate(0.2); ctx.scale(ps * 0.82, ps * 0.82);
        spiky(ctx, 0, 0, 220, 150, { n: 13, fill: C.yellow, seed: 9, lw: 12, rot: twos(lf) * 0.01 });
        text(ctx, 'BUY!', 0, 44, { font: F.en, size: 150, weight: 400, fill: C.red, stroke: C.ink, lw: 18, align: 'center', misreg: land < 6 ? 12 : 4 });
        ctx.restore();
      }
    }, { shadow: C.ink, lw: 16 });
    if (lf >= 120) text(ctx, '1942 · 열한 살', 1118, 236, { font: F.ko, size: 112, weight: 400, fill: C.yellow, stroke: C.ink, lw: 20, drop: { dx: 9, dy: 9, color: C.magenta }, rot: 3, scale: ease.slam(prog(lf, 120, 129)) });
    if (lf >= 140) caption(ctx, '첫 주식을 사다', 1128, 266, { size: 60, bg: C.magenta, fg: C.paper, rot: 3, scale: ease.back(prog(twos(lf), 140, 152)) });
    if (lf >= 170) caption(ctx, '시티즈 서비스 우선주 3주', 1250, 948, { size: 42, bg: C.paper, rot: 2.5, scale: ease.back(prog(twos(lf), 170, 182)) });
    ctx.restore();
  }
}

// ============ S3 버크셔 해서웨이 (450–750) ============
function mill(ctx, x, base, s, lf) {
  ctx.save(); ctx.translate(x, base); ctx.scale(s, s);
  // 연기 (2프레임 간격으로 끊겨 움직인다)
  const t = twos(lf);
  for (const cx of [120, 610]) for (let i = 0; i < 5; i++) {
    const k = ((t * 0.035 + i / 5) % 1);
    ctx.beginPath(); ctx.arc(cx + Math.sin(i * 2.1 + k * 3) * 30 + k * 90, -560 - k * 330, 34 + k * 70, 0, TAU);
    ctx.fillStyle = i % 2 ? C.paper : C.hot; ctx.fill(); ctx.lineWidth = 7; ctx.strokeStyle = C.ink; ctx.stroke();
  }
  const ink = () => { ctx.lineWidth = 9; ctx.strokeStyle = C.ink; ctx.lineJoin = 'miter'; ctx.stroke(); };
  // 굴뚝
  for (const cx of [90, 580]) { ctx.beginPath(); ctx.moveTo(cx, -300); ctx.lineTo(cx + 10, -560); ctx.lineTo(cx + 54, -560); ctx.lineTo(cx + 64, -300); ctx.closePath(); ctx.fillStyle = C.brick; ctx.fill(); ink(); ctx.fillStyle = C.ink; ctx.fillRect(cx + 4, -574, 56, 22); }
  // 톱니 지붕
  ctx.beginPath(); ctx.moveTo(0, -300);
  for (let i = 0; i < 5; i++) { ctx.lineTo(i * 150, -400); ctx.lineTo(i * 150 + 150, -300); }
  ctx.closePath(); ctx.fillStyle = C.purple; ctx.fill(); ink();
  for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(i * 150 + 8, -394); ctx.lineTo(i * 150 + 8, -306); ctx.lineTo(i * 150 + 60, -306); ctx.closePath(); ctx.fillStyle = C.cyan; ctx.fill(); }
  // 벽
  ctx.beginPath(); ctx.rect(0, -300, 750, 300); ctx.fillStyle = C.brick; ctx.fill(); ink();
  ctx.save(); ctx.beginPath(); ctx.rect(0, -300, 750, 300); ctx.clip();
  halftone(ctx, { x: 0, y: -300, w: 750, h: 300, size: 13, color: C.purple, alpha: 0.9, r: (px) => (px - 330) / 480 });
  ctx.restore();
  for (let r = 0; r < 2; r++) for (let c = 0; c < 8; c++) {
    const lit = (c * 3 + r * 5 + Math.floor(t / 8)) % 7 !== 0;
    ctx.beginPath(); ctx.rect(34 + c * 88, -270 + r * 112, 56, 78); ctx.fillStyle = lit ? C.yellow : C.navy; ctx.fill(); ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(62 + c * 88, -270 + r * 112); ctx.lineTo(62 + c * 88, -192 + r * 112); ctx.moveTo(34 + c * 88, -231 + r * 112); ctx.lineTo(90 + c * 88, -231 + r * 112); ctx.lineWidth = 4; ctx.stroke();
  }
  // 간판
  ctx.beginPath(); ctx.rect(120, -356, 510, 62); ctx.fillStyle = C.paper; ctx.fill(); ink();
  text(ctx, 'BERKSHIRE HATHAWAY', 375, -306, { font: F.en, size: 50, weight: 400, fill: C.ink, align: 'center', spacing: 2 });
  ctx.restore();
}

const ICONS = {
  // 보험: 우산
  0(ctx) {
    ctx.beginPath(); ctx.moveTo(-150, 0); ctx.bezierCurveTo(-140, -200, 140, -200, 150, 0);
    for (let i = 2; i >= -2; i -= 2) ctx.quadraticCurveTo((i + 1) * 50 - 50, -52, (i - 1) * 50 + 0, 0);
    ctx.closePath(); ctx.fillStyle = C.red; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, -150); ctx.lineTo(0, 120); ctx.arc(-30, 120, 30, 0, Math.PI); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-50, -4); ctx.quadraticCurveTo(-40, -110, 0, -150); ctx.quadraticCurveTo(40, -110, 50, -4); ctx.stroke();
  },
  // 철도: 기관차
  1(ctx, t) {
    ctx.beginPath(); ctx.roundRect(-170, -70, 250, 110, 16); ctx.fillStyle = C.yellow; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.rect(40, -150, 110, 190); ctx.fillStyle = C.orange; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.rect(62, -124, 66, 56); ctx.fillStyle = C.cyan; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.rect(-140, -122, 44, 52); ctx.fillStyle = C.ink; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-170, 40); ctx.lineTo(-220, 76); ctx.lineTo(-150, 76); ctx.closePath(); ctx.fillStyle = C.red; ctx.fill(); ctx.stroke();
    for (const [x, r] of [[-110, 40], [-20, 40], [96, 52]]) {
      ctx.beginPath(); ctx.arc(x, 60, r, 0, TAU); ctx.fillStyle = C.paper; ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x, 60); ctx.lineTo(x + Math.cos(t * 0.5) * r * 0.8, 60 + Math.sin(t * 0.5) * r * 0.8); ctx.stroke();
    }
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(-118 - i * 34 - (t % 6) * 3, -170 - i * 34, 22 + i * 10, 0, TAU); ctx.fillStyle = C.paper; ctx.fill(); ctx.stroke(); }
  },
  // 에너지: 번개
  2(ctx) {
    ctx.beginPath(); ctx.moveTo(30, -190); ctx.lineTo(-100, 20); ctx.lineTo(-14, 20); ctx.lineTo(-56, 190); ctx.lineTo(110, -40); ctx.lineTo(18, -40); ctx.lineTo(80, -190); ctx.closePath();
    ctx.fillStyle = C.yellow; ctx.fill(); ctx.stroke();
  },
  // 소비재: 병과 사탕
  3(ctx) {
    ctx.beginPath(); ctx.moveTo(-28, -190); ctx.lineTo(28, -190); ctx.lineTo(28, -120); ctx.bezierCurveTo(74, -70, 74, -30, 62, 30); ctx.lineTo(62, 170); ctx.lineTo(-62, 170); ctx.lineTo(-62, 30); ctx.bezierCurveTo(-74, -30, -74, -70, -28, -120); ctx.closePath();
    ctx.fillStyle = C.red; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.rect(-62, 10, 124, 70); ctx.fillStyle = C.paper; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.rect(-34, -210, 68, 28); ctx.fillStyle = C.gold; ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(-40, 30); ctx.quadraticCurveTo(0, 70, 40, 30); ctx.stroke();
  },
};

function s3(ctx, lf, env) {
  if (lf < 120) {
    fill(ctx, C.cyan);
    halftone(ctx, { size: 24, color: C.violet, r: (x, y) => (y - 250) / 900 });
    burst(ctx, 1280, 1000, { n: 26, colors: ['rgba(255,255,255,0.0)', 'rgba(255,255,255,0.35)'], rot: twos(lf) * 0.004 });
    const pm = ease.back(prog(twos(lf), 6, 30));
    mill(ctx, 860, 930 + (1 - pm) * 900, 1.28, lf);
    fill(ctx, C.ink, 0, 925, W, 160);
    halftone(ctx, { x: 0, y: 925, w: W, h: 155, size: 15, color: C.purple, r: () => 0.5 });
    if (lf >= 5) text(ctx, '1965', 96, 372, { font: F.ko, size: 330, weight: 400, fill: C.yellow, stroke: C.ink, lw: 32, drop: { dx: 14, dy: 14, color: C.magenta }, rot: -3, scale: ease.slam(prog(lf, 5, 14)), misreg: lf < 19 ? 16 : 0 });
    if (lf >= 20) caption(ctx, '버크셔 해서웨이 경영권 인수', 110, 430, { size: 54, bg: C.paper, rot: -3, scale: ease.back(prog(twos(lf), 20, 32)) });
    if (lf >= 50) caption(ctx, '기울어 가던 섬유 회사', 130, 548, { size: 42, bg: C.magenta, fg: C.paper, rot: -3, scale: ease.back(prog(twos(lf), 50, 62)) });
    return;
  }
  // 네 칸으로 쪼개진다
  fill(ctx, C.ink);
  const quads = [
    [[40, 40], [930, 40], [900, 470], [40, 500]],
    [[970, 40], [1880, 40], [1880, 440], [940, 470]],
    [[40, 540], [898, 510], [868, 900], [40, 900]],
    [[938, 510], [1880, 480], [1880, 900], [908, 900]],
  ];
  const bgs = [[C.magenta, C.purple], [C.yellow, C.orange], [C.cyan, C.violet], [C.lime, C.green]];
  const tags = ['보험', '철도', '에너지', '소비재'], at = [135, 160, 185, 210];
  quads.forEach((q, i) => {
    const po = ease.back(prog(twos(lf), 120 + i * 3, 134 + i * 3));
    const cx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, cy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
    const pts = q.map(([x, y]) => [cx + (x - cx) * po, cy + (y - cy) * po]);
    panel(ctx, pts, () => {
      fill(ctx, bgs[i][0]);
      halftone(ctx, { x: cx - 520, y: cy - 280, w: 1040, h: 560, size: 20, color: bgs[i][1], r: (x, y) => 0.2 + (x - cx + 300) / 900 });
      if (lf >= at[i]) {
        const land = lf - at[i];
        speedLines(ctx, cx - 200, cy, { n: 30, seed: 40 + i + Math.floor(lf / 3), color: C.paper, inner: 260, outer: 1100, width: 26, alpha: 0.5 });
        ctx.save(); ctx.translate(cx - (tags[i].length > 2 ? 270 : 230), cy + 4); const ps = ease.back(prog(twos(lf), at[i], at[i] + 10)); ctx.scale(ps * 0.82, ps * 0.82); ctx.rotate(Math.sin(twos(lf) * 0.12 + i) * 0.05);
        ctx.lineWidth = 13; ctx.strokeStyle = C.ink; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
        ICONS[i](ctx, twos(lf));
        ctx.restore();
        text(ctx, tags[i], cx + (tags[i].length > 2 ? -40 : 30), cy + 62, { font: F.ko, size: tags[i].length > 2 ? 150 : 180, weight: 400, fill: C.paper, stroke: C.ink, lw: 24, drop: { dx: 10, dy: 10, color: C.ink }, rot: -4, scale: ease.slam(prog(lf, at[i], at[i] + 8)), misreg: land < 5 ? 14 : 0 });
      }
    }, { border: C.paper, lw: 10 });
  });
  if (lf >= 120 && lf < 150) {
    const p = prog(lf, 120, 150);
    text(ctx, 'WHOOSH', lerp(-900, 2100, ease.inOut(p)), 560, { font: F.en, size: 300, weight: 400, fill: C.cyan, stroke: C.ink, lw: 26, skew: 0.35, drop: { dx: 16, dy: 10, color: C.magenta }, misreg: 10 });
  }
  if (lf >= 228) {
    const ps = ease.back(prog(twos(lf), 228, 240));
    caption(ctx, '섬유 공장을 세계적인 지주회사로', 960, 936, { size: 70, bg: C.yellow, rot: -1, scale: ps, align: 'center' });
  }
}

// ============ S4 복리의 힘 (750–1110) ============
const BRK = 55023.84, SPX = 391.54;
function s4(ctx, lf, env) {
  fill(ctx, C.navy);
  halftone(ctx, { size: 22, color: C.purple, r: (x, y) => 0.75 - Math.hypot(x - 300, y - 1000) / 1500 });
  halftone(ctx, { size: 22, color: C.violet, alpha: 0.5, r: (x, y) => 0.6 - Math.hypot(x - 1800, y - 100) / 900 });

  text(ctx, '복리의 힘', 96, 170, { font: F.ko, size: 132, weight: 400, fill: C.yellow, stroke: C.ink, lw: 20, drop: { dx: 9, dy: 9, color: C.magenta }, scale: ease.slam(prog(lf, 0, 9)), misreg: lf < 14 ? 14 : 0 });
  if (lf >= 10) text(ctx, 'THE POWER OF COMPOUNDING', 640, 160, { font: F.en, size: 58, weight: 400, fill: C.cyan, spacing: 3, alpha: prog(lf, 10, 18) });

  // 좌표
  const X0 = 250, X1 = 1290, Y0 = 930, Y1 = 290, DEC = 5;
  const px = t => lerp(X0, X1, t / 60), py = v => lerp(Y0, Y1, Math.log10(v) / DEC);
  const pa = ease.out(prog(lf, 14, 50));
  ctx.save(); ctx.globalAlpha = pa;
  ['1배', '10배', '100배', '1,000배', '10,000배', ''].forEach((lab, i) => {
    const y = lerp(Y0, Y1, i / DEC);
    ctx.strokeStyle = i ? 'rgba(169,155,232,0.35)' : C.paper; ctx.lineWidth = i ? 3 : 6; ctx.setLineDash(i ? [10, 12] : []);
    ctx.beginPath(); ctx.moveTo(X0, y); ctx.lineTo(lerp(X0, X1 + 30, pa), y); ctx.stroke();
    if (lab) text(ctx, lab, X0 - 20, y + 14, { font: F.body, size: 36, weight: 800, fill: C.lilac, align: 'right' });
  });
  ctx.setLineDash([]);
  ctx.strokeStyle = C.paper; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(X0, Y0); ctx.lineTo(X0, lerp(Y0, Y1 - 30, pa)); ctx.stroke();
  [[0, '1965'], [15, '1980'], [30, '1995'], [45, '2010'], [59, '2024']].forEach(([t, lab]) => {
    const x = px(t * 60 / 59);
    ctx.beginPath(); ctx.moveTo(x, Y0); ctx.lineTo(x, Y0 + 16); ctx.stroke();
    text(ctx, lab, x, Y0 + 62, { font: F.body, size: 38, weight: 800, fill: C.lilac, align: 'center' });
  });
  ctx.restore();

  // 곡선 (2프레임에 한 번 전진)
  const T = 60 * ease.inOut(prog(twos(lf), 60, 270));
  const curve = (end, color, glow) => {
    ctx.beginPath();
    for (let t = 0; t <= T + 1e-6; t += 0.5) { const tt = Math.min(t, T); ctx.lineTo(px(tt), py(Math.pow(end, tt / 60))); }
    ctx.lineTo(px(T), py(Math.pow(end, T / 60)));
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.strokeStyle = C.ink; ctx.lineWidth = 26; ctx.stroke();
    ctx.strokeStyle = glow; ctx.lineWidth = 16; ctx.stroke();
    ctx.strokeStyle = color; ctx.lineWidth = 9; ctx.stroke();
  };
  if (lf >= 60) {
    // 버크셔 곡선 아래를 망점으로 채운다
    ctx.save(); ctx.beginPath(); ctx.moveTo(X0, Y0);
    for (let t = 0; t <= T; t += 0.5) ctx.lineTo(px(t), py(Math.pow(BRK, t / 60)));
    ctx.lineTo(px(T), Y0); ctx.closePath(); ctx.clip();
    halftone(ctx, { x: X0, y: Y1, w: X1 - X0, h: Y0 - Y1, size: 16, color: C.yellow, alpha: 0.5, r: (x, y) => 0.15 + (Y0 - y) / (Y0 - Y1) * 0.5 });
    ctx.restore();
    curve(SPX, C.cyan, C.teal);
    curve(BRK, C.yellow, C.orange);
    // 곡선 끝의 이름표: 버크셔는 곡선 왼쪽 위, S&P는 머리 오른쪽 (최종 수치가 찍히기 직전에 사라진다)
    const head = (end, color, name, above) => {
      const v = Math.pow(end, T / 60), x = px(T), y = py(v);
      ctx.beginPath(); ctx.arc(x, y, 17, 0, TAU); ctx.fillStyle = color; ctx.fill(); ctx.lineWidth = 7; ctx.strokeStyle = C.ink; ctx.stroke();
      const num = v >= 100 ? Math.round(v).toLocaleString('en-US') : v.toFixed(1);
      const lx = above ? Math.max(x - 34, X0 + 360) : x + 32, ly = above ? Math.min(y - 30, Y0 - 112) : Math.min(y + 26, Y0 - 16);
      const o = { align: above ? 'right' : 'left', alpha: above ? 1 : 1 - prog(lf, 256, 266) };
      text(ctx, `${num}배`, lx, ly, { font: F.ko, size: 66, weight: 400, fill: color, stroke: C.ink, lw: 14, ...o });
      text(ctx, name, lx, ly - 64, { font: F.body, size: 34, weight: 800, fill: C.paper, stroke: C.ink, lw: 9, ...o });
    };
    head(SPX, C.cyan, 'S&P 500', false);
    head(BRK, C.yellow, '버크셔 해서웨이', true);
  }

  // 최종 수치
  const stat = (at, y, name, val, color) => {
    if (lf < at) return;
    const p = ease.slam(prog(lf, at, at + 8)), land = lf - at - 8;
    text(ctx, name, 1392, y, { font: F.body, size: 42, weight: 800, fill: C.paper, alpha: prog(lf, at, at + 4) });
    text(ctx, val, 1388, y + 112, { font: F.ko, size: 112, weight: 400, fill: color, stroke: C.ink, lw: 20, drop: { dx: 8, dy: 8, color: C.magenta }, scale: lerp(2.2, 1, p), misreg: land >= 0 && land < 5 ? 14 : 0, alpha: prog(lf, at, at + 3) });
  };
  stat(270, 330, '버크셔 해서웨이', '연 19.9%', C.yellow);
  stat(290, 540, 'S&P 500 · 392배', '연 10.4%', C.cyan);
  if (lf >= 310) {
    const ps = ease.back(prog(twos(lf), 310, 322));
    ctx.save(); ctx.translate(1630, 800); ctx.scale(ps, ps); ctx.rotate(-0.035);
    ctx.fillStyle = C.ink; ctx.fillRect(-232, -78, 484, 176); ctx.fillStyle = C.yellow; ctx.fillRect(-242, -88, 484, 176); ctx.lineWidth = 6; ctx.strokeStyle = C.ink; ctx.strokeRect(-242, -88, 484, 176);
    text(ctx, '5,502,284%', 0, -12, { font: F.ko, size: 82, weight: 400, fill: C.ink, align: 'center' });
    text(ctx, 'vs  39,054%', 0, 62, { font: F.ko, size: 54, weight: 400, fill: C.purple, align: 'center' });
    ctx.restore();
  }
  if (lf >= 320) text(ctx, '1965–2024 누적 수익률 · 버크셔 해서웨이 2024 연차보고서', 250, 1044, { font: F.body, size: 30, weight: 700, fill: C.lilac, alpha: prog(lf, 320, 332) });
}

// ============ S5 말 (1110–1410) ============
function quoteScene(ctx, lf, env, { bg, dots, en, ko, src, enSize, accent, stay = false }) {
  fill(ctx, bg);
  halftone(ctx, { size: 24, color: dots, r: (x, y) => 0.85 - Math.hypot(x - 430, y - 620) / 900 });
  burst(ctx, 430, 640, { n: 24, colors: ['rgba(255,255,255,0)', 'rgba(255,255,255,0.22)'], rot: twos(lf) * 0.006 });

  const words = en.split(/\s+/);
  const shown = Math.min(words.length, Math.max(0, Math.floor((lf - 10) / 4) + 1));
  const speaking = lf >= 10 && shown < words.length + 2 && lf < 10 + words.length * 4 + 6;
  const pc = stay ? 1 : ease.back(prog(twos(lf), 0, 14));       // 두 번째 명언에서는 자리를 지킨다
  env.char(ctx, lf, {
    x: 450, y: 1090 + (1 - pc) * 700, h: 1060,
    yaw: 30 + Math.sin(twos(lf) * 0.05) * 3, headYaw: speaking ? Math.sin(twos(lf) * 0.23) * 4 : 0, headPitch: speaking ? Math.sin(twos(lf) * 0.4) * 2.5 : 0,
    expr: speaking ? (Math.floor(lf / 3) % 3 === 0 ? 'smile' : 'talk') : 'smile', span: 4.3, cy: -0.72,
  });

  // 말풍선
  const pb = ease.back(prog(twos(lf), 4, 16));
  ctx.save(); ctx.translate(900, 500); ctx.scale(pb, pb); ctx.translate(-900, -500);
  bubble(ctx, 850, 130, 990, 500, [760, 600], { r: 90, tailAt: 0.03, tailW: 110 });
  const o = { font: F.quote, size: enSize, weight: 700 };
  const lines = en.split('\n');                       // 줄은 뜻 단위로 미리 나눠 둔다
  let wi = 0; const lh = enSize * 1.2, y0 = 130 + 250 - (lines.length * lh) / 2 + enSize * 0.86;
  lines.forEach((ln, li) => {
    let x = 905;
    ln.split(' ').forEach(wd => {
      const idx = wi++;
      const wdt = measure(ctx, wd + ' ', o);
      if (idx < shown) {
        const age = lf - (10 + idx * 4);
        const hot = /^(Price|Value|fearful|greedy,?)/.test(wd);
        text(ctx, wd, x + wdt / 2, y0 + li * lh, { ...o, align: 'center', fill: hot ? accent : C.ink, scale: age < 4 ? lerp(1.45, 1, ease.out(age / 4)) : 1, misreg: age < 2 ? 6 : 0 });
      }
      x += wdt;
    });
  });
  ctx.restore();
  const tk = 10 + words.length * 4 + 6;
  if (lf >= tk) {
    const kl = ko.length > 24 ? [ko.slice(0, ko.indexOf(',') + 1), ko.slice(ko.indexOf(',') + 2)] : [ko];
    kl.forEach((s, i) => caption(ctx, s, 900 + i * 40, 700 + i * 96, { size: 54, bg: C.ink, fg: C.paper, shadow: accent, border: null, rot: -1.5, scale: ease.back(prog(twos(lf), tk + i * 6, tk + 12 + i * 6)) }));
    const ts = tk + 20;
    if (lf >= ts) caption(ctx, src, 1450, 700 + kl.length * 96 + 24, { size: 40, bg: C.paper, rot: 2, scale: ease.back(prog(twos(lf), ts, ts + 10)) });
  }
}
function s5(ctx, lf, env) {
  if (lf < 150) quoteScene(ctx, lf, env, { bg: C.yellow, dots: C.orange, accent: C.magenta, enSize: 96, en: 'Price is what you pay.\nValue is what you get.', ko: '가격은 지불하는 것이고, 가치는 얻는 것이다.', src: '2008년 주주 서한' });
  else quoteScene(ctx, lf - 150, env, { stay: true, bg: C.magenta, dots: C.purple, accent: C.violet, enSize: 88, en: 'Be fearful when\nothers are greedy,\nand be greedy when\nothers are fearful.', ko: '남들이 탐욕스러울 때 두려워하고, 남들이 두려워할 때 탐욕스러워져라.', src: '2008년 뉴욕타임스 기고' });
}

// ============ S6 나눔과 퇴장 (1410–1620) ============
function tree(ctx, x, base, lf) {
  const g = ease.out(prog(threes(lf), 4, 58));               // 3프레임씩 끊기며 자란다
  ctx.save(); ctx.translate(x, base); ctx.scale(1.22, 1.22);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  // 줄기와 가지
  const trunkH = 430 * g;
  ctx.beginPath(); ctx.moveTo(-58, 0); ctx.quadraticCurveTo(-30, -trunkH * 0.5, -26 * g, -trunkH); ctx.lineTo(26 * g, -trunkH); ctx.quadraticCurveTo(34, -trunkH * 0.5, 64, 0); ctx.closePath();
  ctx.fillStyle = C.purple; ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = C.ink; ctx.stroke();
  if (g > 0.5) for (const [dx, dy, s] of [[-150, -110, -1], [150, -150, 1]]) {
    const k = clamp((g - 0.5) * 2.4);
    ctx.beginPath(); ctx.moveTo(s * 14, -trunkH * 0.72); ctx.quadraticCurveTo(dx * 0.5 * k, -trunkH * 0.72 + dy * 0.2 * k, dx * k, -trunkH * 0.72 + dy * k);
    ctx.lineWidth = 34; ctx.strokeStyle = C.ink; ctx.stroke(); ctx.lineWidth = 18; ctx.strokeStyle = C.purple; ctx.stroke();
  }
  // 잎 덩어리가 하나씩 튀어나온다
  const blobs = [[0, -560, 170], [-190, -500, 130], [190, -520, 140], [-110, -690, 130], [120, -700, 135], [0, -800, 110], [-290, -620, 90], [300, -640, 95]];
  const drawBlobs = (stroke) => blobs.forEach(([bx, by, r], i) => {
    const k = ease.back(prog(threes(lf), 34 + i * 4, 46 + i * 4)); if (k <= 0) return;
    ctx.beginPath(); ctx.arc(bx, by + 90, r * k, 0, TAU);
    if (stroke) { ctx.lineWidth = 22; ctx.strokeStyle = C.ink; ctx.stroke(); } else { ctx.fillStyle = i % 3 === 0 ? C.green : C.forest; ctx.fill(); }
  });
  drawBlobs(true); drawBlobs(false);
  ctx.save(); ctx.beginPath(); blobs.forEach(([bx, by, r], i) => { const k = ease.back(prog(threes(lf), 34 + i * 4, 46 + i * 4)); if (k > 0) { ctx.moveTo(bx + r * k, by + 90); ctx.arc(bx, by + 90, r * k, 0, TAU); } }); ctx.clip();
  halftone(ctx, { x: -420, y: -840, w: 840, h: 640, size: 14, color: C.lime, r: (px, py) => 0.75 - Math.hypot(px + 120, py + 620) / 420 });
  ctx.restore();
  // 열매(동전)가 밖으로 날아간다 = 나눔
  const coins = [[-170, -520], [150, -560], [-40, -700], [220, -430], [-250, -400], [60, -470], [-120, -330], [260, -660]];
  coins.forEach(([cx, cy], i) => {
    const born = 66 + i * 3; if (lf < born) return;
    const fly = ease.in(prog(lf, born + 14, born + 50));
    const a = (i / coins.length) * TAU + 0.4, k = ease.back(prog(twos(lf), born, born + 8));
    const px = cx + Math.cos(a) * fly * 1300, py = cy + Math.sin(a) * fly * 900 - Math.sin(fly * Math.PI) * 120;
    ctx.beginPath(); ctx.arc(px, py, 34 * k, 0, TAU); ctx.fillStyle = C.yellow; ctx.fill(); ctx.lineWidth = 8; ctx.strokeStyle = C.ink; ctx.stroke();
    if (k > 0.6) text(ctx, '♥', px, py + 16, { font: F.body, size: 40, weight: 800, fill: C.red, align: 'center' });
  });
  ctx.restore();
}

function s6(ctx, lf, env) {
  if (lf < 120) {
    fill(ctx, C.lime);
    halftone(ctx, { size: 24, color: C.green, r: (x, y) => (y - 300) / 900 + Math.max(0, 0.5 - Math.hypot(x - 1400, y - 500) / 900) });
    burst(ctx, 1400, 560, { n: 26, colors: ['rgba(255,255,255,0)', 'rgba(255,255,255,0.3)'], rot: twos(lf) * 0.005 });
    fill(ctx, C.ink, 0, 960, W, 130);
    halftone(ctx, { x: 0, y: 960, w: W, h: 120, size: 15, color: C.forest, r: () => 0.55 });
    tree(ctx, 1400, 975, lf);
    text(ctx, '2010', 100, 300, { font: F.ko, size: 250, weight: 400, fill: C.paper, stroke: C.ink, lw: 28, drop: { dx: 12, dy: 12, color: C.magenta }, rot: -3, scale: ease.slam(prog(lf, 5, 14)), misreg: lf < 19 ? 16 : 0 });
    if (lf >= 16) text(ctx, '기빙 플레지', 110, 470, { font: F.ko, size: 150, weight: 400, fill: C.yellow, stroke: C.ink, lw: 24, drop: { dx: 10, dy: 10, color: C.ink }, rot: -3, scale: ease.slam(prog(lf, 16, 25)) });
    if (lf >= 35) {
      const ps = ease.back(prog(twos(lf), 35, 47));
      caption(ctx, '“재산의 99% 이상을', 120, 560, { size: 58, bg: C.ink, fg: C.paper, shadow: C.magenta, border: null, rot: -3, scale: ps });
      caption(ctx, '사회에 환원하겠다”', 170, 664, { size: 58, bg: C.ink, fg: C.paper, shadow: C.magenta, border: null, rot: -3, scale: ease.back(prog(twos(lf), 41, 53)) });
    }
    return;
  }
  // 2025 은퇴: 차분한 칸
  const l = lf - 120;
  fill(ctx, C.purple);
  halftone(ctx, { size: 24, color: C.night, r: (x, y) => Math.hypot(x - 1380, y - 520) / 1300 });
  halftone(ctx, { size: 24, color: C.violet, alpha: 0.7, r: (x, y) => 0.7 - Math.hypot(x - 1380, y - 560) / 700 });
  ctx.beginPath(); ctx.arc(1380, 620, 470, 0, TAU); ctx.fillStyle = C.gold; ctx.fill(); ctx.lineWidth = 14; ctx.strokeStyle = C.ink; ctx.stroke();
  ctx.save(); ctx.beginPath(); ctx.arc(1380, 620, 463, 0, TAU); ctx.clip();
  halftone(ctx, { x: 900, y: 140, w: 960, h: 960, size: 18, color: C.orange, r: (x, y) => (y - 300) / 800 });
  ctx.restore();
  const bow = ease.inOut(prog(twos(l), 36, 64));
  env.char(ctx, lf, {
    x: 1380, y: 1090, h: 1040, yaw: -16 + bow * 6, pitch: 4 + bow * 5, headPitch: bow * 14,
    expr: l < 30 ? 'smile' : 'rest', span: 4.3, cy: -0.72,
  });
  text(ctx, '2025', 100, 420, { font: F.ko, size: 330, weight: 400, fill: C.yellow, stroke: C.ink, lw: 32, drop: { dx: 14, dy: 14, color: C.magenta }, rot: -2, scale: ease.slam(prog(l, 4, 13)), misreg: l < 18 ? 14 : 0 });
  if (l >= 18) caption(ctx, '60년 만에', 116, 480, { size: 64, bg: C.paper, rot: -2, scale: ease.back(prog(twos(l), 18, 30)) });
  if (l >= 26) caption(ctx, 'CEO 자리에서 물러나다', 116, 596, { size: 64, bg: C.cyan, rot: -2, scale: ease.back(prog(twos(l), 26, 38)) });
}

// ============ S7 작별 (1620–1800) ============
function s7(ctx, lf, env) {
  fill(ctx, C.navy);
  const glow = ease.out(prog(lf, 0, 70));
  halftone(ctx, { size: 22, color: C.purple, r: (x, y) => glow * 0.95 - Math.hypot(x - 1400, y - 560) / 1000 });
  halftone(ctx, { size: 22, color: C.violet, alpha: 0.55, r: (x, y) => glow * 0.7 - Math.hypot(x - 1400, y - 600) / 620 });

  const pa = ease.out(prog(lf, 8, 70));
  ctx.save(); ctx.globalAlpha = pa;
  env.char(ctx, lf, {
    x: 1400, y: 1090 + (1 - pa) * 40, h: 1040, yaw: -14, pitch: 3,
    headPitch: lf > 112 ? ease.inOut(prog(lf, 112, 140)) * 7 : 0,
    expr: lf < 104 ? 'calm' : 'rest', span: 4.3, cy: -0.72, slow: true,
  });
  ctx.restore();

  const soft = (str, y, at, o) => {
    if (lf < at) return;
    const p = ease.out(prog(lf, at, at + 26));
    text(ctx, str, 130, y + (1 - p) * 26, { ...o, alpha: p });
  };
  soft('THANK YOU,', 400, 45, { font: F.en, size: 210, weight: 400, fill: C.paper, spacing: 6, drop: { dx: 8, dy: 8, color: C.violet } });
  soft('WARREN', 610, 55, { font: F.en, size: 250, weight: 400, fill: C.yellow, spacing: 8, drop: { dx: 8, dy: 8, color: C.violet } });
  soft('1930. 8. 30 – 2026. 12. 1', 730, 80, { font: F.ko, size: 76, weight: 400, fill: C.paper });
  soft('오마하의 현인, 편히 잠드소서', 826, 105, { font: F.body, size: 52, weight: 700, fill: C.lilac });

  const out = prog(lf, 160, 179);
  if (out > 0) { ctx.save(); ctx.globalAlpha = ease.inOut(out); fill(ctx, '#000'); ctx.restore(); }
}

export const SCENES = [
  { id: 'S1', from: 0, to: 180, draw: s1 },
  { id: 'S2', from: 180, to: 450, draw: s2 },
  { id: 'S3', from: 450, to: 750, draw: s3 },
  { id: 'S4', from: 750, to: 1110, draw: s4 },
  { id: 'S5', from: 1110, to: 1410, draw: s5 },
  { id: 'S6', from: 1410, to: 1620, draw: s6, calmEnd: true },
  { id: 'S7', from: 1620, to: 1800, draw: s7, calm: true },
];
// 장면 안에서 화면이 통째로 바뀌는 지점 (글리치를 넣는다)
export const INNER_CUTS = [570, 1260, 1530];
export const TOTAL = 1800;

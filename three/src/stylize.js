// 영화식 2D 처리 파이프라인.
//  1) G-버퍼: 법선, 재질 번호, 모델 좌표, 차폐, 깊이
//  2) 조명: three.js 그림자 맵으로 주광과 드리운 그림자
//  3) 그림: 끊어진 색면, 망점, 빗금, 색 조명, 3D 형태에서 뽑은 잉크선, 어긋난 잉크 사본
//  4) 마무리: 색수차, 종이 입자
import * as THREE from 'three';

const GB_VERT = /* glsl */`
precision highp float;
uniform mat4 modelViewMatrix, projectionMatrix;
uniform mat3 normalMatrix;
in vec3 position; in vec3 normal; in float ao;
out vec3 vN; out vec3 vPos; out float vAo; out float vZ;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vN = normalMatrix * normal; vPos = position; vAo = ao; vZ = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;

const GB_FRAG = /* glsl */`
precision highp float;
uniform float matId; uniform float isEye; uniform float clothStyle; uniform float bodyScale;
in vec3 vN; in vec3 vPos; in float vAo; in float vZ;
layout(location = 0) out vec4 g0;
layout(location = 1) out vec4 g1;
layout(location = 2) out vec4 g2;
// 옷은 형태 하나에 그림으로 나눈다: 셔츠, 깃, 넥타이, 라펠, 소매 솔기, 앞섶. (번호가 달라지는 곳에 잉크선이 생긴다)
float clothId(vec3 p) {
  float u = abs(p.x), y = p.y;
  float sx = 1.00 + 0.08 * clamp((-2.05 - y) / 2.0, 0.0, 1.0) + 0.55 * max(y + 2.15, 0.0) * max(y + 2.15, 0.0);
  bool sleeve = u > sx && y < -1.62;
  float base = ((p.x > 0.0) != sleeve) ? 11.0 : 6.0;
  if (p.z < 0.05 || y > -1.25) return base;
  float edge = 0.42 * (y + 3.25) / 1.80;                     // V자로 벌어진 앞섶의 반폭
  if (y > -3.25 && u < edge) {
    float l1 = -1.55 - 2.08 * (u - 0.03), l2 = -1.82 + 1.42 * (u - 0.16);
    if (y > max(l1, l2)) return 12.0;                        // 깃 날개
    float tw = y > -1.74 ? 0.070 + 0.035 * (y + 1.74) / 0.22 : 0.066 + 0.07 * clamp((-1.74 - y) / 1.3, 0.0, 1.0);
    if (u < tw && y < -1.50) return (y > -1.74) ? 13.0 : 9.0;  // 매듭, 넥타이
    return 7.0;
  }
  if (y > -3.25) {
    float lw = y < -2.02 ? 0.30 * (y + 3.25) / 1.23 : 0.24 - 0.12 * (y + 2.02) / 0.7;
    lw -= 0.11 * clamp(1.0 - abs(y + 2.02) / 0.055, 0.0, 1.0);   // 라펠의 V자 홈
    if (u < edge + lw) return 10.0;
  }
  if (length(vec2(p.x - 0.05, y + 3.36)) < 0.042) return 10.0;   // 단추
  return base;
}
// 소년: 흰 셔츠 위에 V넥 조끼
float clothBoy(vec3 p) {
  float u = abs(p.x), y = p.y;
  float sx = 1.00 + 0.08 * clamp((-2.05 - y) / 2.0, 0.0, 1.0) + 0.55 * max(y + 2.15, 0.0) * max(y + 2.15, 0.0);
  if (u > sx && y < -1.62) return 12.0;                      // 셔츠 소매
  if (y > -1.25) return 6.0;
  float edge = 0.40 * (y + 2.55) / 1.15;                     // V넥
  if (p.z > 0.05 && y > -2.55 && u < edge) {
    float l1 = -1.55 - 2.08 * (u - 0.03), l2 = -1.82 + 1.42 * (u - 0.16);
    if (y > max(l1, l2)) return 12.0;                        // 깃 날개
    if (u < 0.016) return 13.0;                              // 단추 줄
    return 7.0;
  }
  if (p.z > 0.05 && y > -2.63 && u < edge + 0.075) return 10.0;   // 조끼 목둘레 띠
  return 6.0;
}
void main() {
  vec3 pb = (vPos - vec3(0.0, -1.30, -0.15)) / bodyScale + vec3(0.0, -1.30, -0.15);
  float id = matId == 6.0 ? (clothStyle > 0.5 ? clothBoy(pb) : clothId(pb)) : matId;
  g0 = vec4(normalize(vN), id);
  g1 = vec4(isEye > 0.5 ? normalize(vPos) : vPos, vAo);
  g2 = vec4(vZ, 0.0, 0.0, 1.0);
}`;

export function gbufferMaterial(id, { isEye = false, clothStyle = 0, bodyScale = 1 } = {}) {
  return new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3, vertexShader: GB_VERT, fragmentShader: GB_FRAG,
    uniforms: { matId: { value: id }, isEye: { value: isEye ? 1 : 0 }, clothStyle: { value: clothStyle }, bodyScale: { value: bodyScale } },
  });
}

const FS_VERT = /* glsl */`
precision highp float;
in vec3 position; out vec2 vUv;
void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const PAINT_FRAG = /* glsl */`
precision highp float;
uniform sampler2D tG0, tG1, tG2, tLight;
uniform vec2 res;
uniform vec3 pal[56];
uniform vec3 inkC, pinkC, pinkHotC, cyanC, blushC;
uniform float dotSize, band, lineW, hatchOn, offsetInk, seed, k, bodyScale, facets, eyeArc;
uniform vec3 eyeC;
uniform float wrinkles;
uniform vec4 mouthL;   // 다문 입의 선: 가운데 높이, 입꼬리가 올라가는 양, 반폭, 켜짐
uniform vec3 bodyAnchor;
in vec2 vUv; out vec4 outColor;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float matAt(vec2 uv) { return floor(texture(tG0, uv).a + 0.5); }
float dotGrid(vec2 fc, float s) {
  float a = (fc.x + fc.y) / (s * 1.414), b = (fc.x - fc.y) / (s * 1.414);
  return length(vec2(a - floor(a + 0.5), b - floor(b + 0.5))) / 0.707;
}
float wobbleAt(vec2 uv) {
  return (vnoise(uv * res / (60.0 * k) + seed) - 0.5) * 0.14 + (vnoise(uv * res / (14.0 * k) + seed * 1.7) - 0.5) * 0.06;
}
float valueAt(vec2 uv) { return texture(tLight, uv).r * 0.85 + texture(tG1, uv).a * 0.15 + wobbleAt(uv); }

// 색 조명 띠: 빛이 오는 쪽으로 몇 픽셀 가면 바깥(또는 훨씬 먼 곳)인 자리에만 칠한다. x=분홍(오른쪽), y=청록(왼쪽)
vec2 rimAt(vec2 uv) {
  float z0 = texture(tG2, uv).r; vec2 px = 1.0 / res;
  float wv = 0.75 + 0.5 * vnoise(uv * res / (36.0 * k) + seed * 0.7);
  vec2 r = vec2(0.0);
  for (int i = 1; i <= 3; i++) {
    float t = float(i) / 3.0;
    vec2 sp = uv + vec2(17.0, 5.0) * t * wv * k * px, sc = uv + vec2(-10.0, 3.0) * t * wv * k * px;
    if (matAt(sp) < 0.5 || texture(tG2, sp).r - z0 > 0.30) r.x = max(r.x, i == 1 ? 2.0 : 1.0);
    if (matAt(sc) < 0.5 || texture(tG2, sc).r - z0 > 0.30) r.y = 1.0;
  }
  return r;
}

// 3D 정보에서 잉크선을 뽑는다: 재질 경계, 깊이 단차, 주름(법선 꺾임), 그림자 쪽 윤곽
float inkAt(vec2 uv0) {
  vec2 px = 1.0 / res;
  vec2 wv = vec2(vnoise(uv0 * res / (18.0 * k) + seed * 3.1), vnoise(uv0 * res / (18.0 * k) + 7.0 + seed * 2.3)) - 0.5;
  vec2 uv = uv0 + wv * 4.4 * k * px;                      // 손으로 그은 듯 흔들기
  vec4 c0 = texture(tG0, uv); float m0 = floor(c0.a + 0.5);
  if (m0 < 0.5) return 0.0;
  vec3 n0 = normalize(c0.xyz); float z0 = texture(tG2, uv).r;
  float val = valueAt(uv);
  vec2 rm = rimAt(uv); float rimLit = rm.x + rm.y;
  float r = (val < 0.34 ? 2.6 : 1.5) * k * lineW;
  float crease = m0 == 4.0 ? 0.55 : 0.80;
  float e = 0.0;
  for (int ring = 0; ring < 2; ring++) {
    float rr = r * (ring == 0 ? 1.0 : 0.5);
    for (int i = 0; i < 8; i++) {
      float a = float(i) * 0.7853982 + float(ring) * 0.39;
      vec2 s = uv + vec2(cos(a), sin(a)) * rr * px;
      vec4 cs = texture(tG0, s); float ms = floor(cs.a + 0.5);
      if (ms < 0.5) { if (rimLit < 0.5 && m0 != 5.0) e = 1.0; continue; }
      if (m0 == 5.0 || ms == 5.0) continue;                // 안경은 그 자체가 선
      if (ms != m0) e = 1.0;
      if (abs(texture(tG2, s).r - z0) > 0.05) e = 1.0;
      if (dot(normalize(cs.xyz), n0) < crease) e = 1.0;
    }
  }
  float brk = clamp(1.25 + (vnoise(uv0 * res / (28.0 * k) + seed * 5.0) - 0.5) * 2.2, 0.0, 1.0);  // 군데군데 끊김
  return e * brk;
}

void main() {
  vec2 fc = gl_FragCoord.xy;
  vec4 c0 = texture(tG0, vUv); float m = floor(c0.a + 0.5);
  float line = inkAt(vUv);
  if (m < 0.5) { outColor = vec4(0.0); return; }
  vec3 n = normalize(c0.xyz);
  vec4 g1 = texture(tG1, vUv); float ao = g1.a;
  float wob = wobbleAt(vUv);
  float lit = texture(tLight, vUv).r;
  if (facets > 0.5 && (m == 1.0 || m == 4.0)) {             // 각진 조형: 법선을 면 단위로 끊는다
    vec3 q = floor(n * facets + 0.5) / facets; n = normalize(q);
    lit = lit * 0.4 + 0.6 * clamp(dot(n, normalize(vec3(-0.55, 0.65, 0.75))), 0.0, 1.0) * step(0.15, lit);
  }
  float val = lit * 0.85 + ao * 0.15 + wob;
  float thr = dotSize > 0.0 ? (dotGrid(fc, dotSize * k) - 0.5) * band : 0.0;
  int tone = 0;
  if (val > 0.16 + thr * 0.6) tone = 1;
  if (val > 0.34 + thr) tone = 2;
  if (val > 0.64 + thr) tone = 3;
  if (ao < 0.42 && tone > 0) tone = 1;

  vec3 col = pal[int(m) * 4 + tone];

  if (m == 2.0) {                                            // 눈
    vec3 d = normalize(g1.xyz);
    col = tone >= 2 ? vec3(1.0, 0.965, 0.918) : vec3(0.85, 0.72, 0.85);
    if (d.z > 0.80) col = vec3(0.23, 0.51, 0.96);
    if (d.z > 0.93) col = inkC;
    if (dot(d, normalize(vec3(-0.28, 0.32, 0.9))) > 0.988) col = vec3(1.0);
  }
  if (m == 1.0) {                                            // 볼과 코끝의 홍조
    vec3 p = g1.xyz;
    float cheek = length(vec3(abs(p.x) - 0.46, p.y + 0.24, (p.z - 0.60) * 0.55));
    float nose = length(vec3(p.x, p.y + 0.27, p.z - 1.10));
    float bl = max(clamp(1.0 - cheek / 0.26, 0.0, 1.0), clamp(1.0 - nose / 0.20, 0.0, 1.0) * 0.8);
    if (tone >= 2 && bl * 0.9 > dotGrid(fc, 8.0 * k)) col = blushC;
  }
  if (hatchOn > 0.5 && m != 5.0) {                           // 그림자 속 빗금
    if (tone == 0 && fract((fc.x + fc.y) / (7.0 * k)) < 0.32) col = mix(col, pinkC, (m == 1.0 || m == 4.0) ? 0.55 : 0.22);
    if (tone == 1 && ao < 0.55 && m == 1.0 && fract((fc.x - fc.y) / (8.0 * k)) < 0.22) col = mix(col, inkC, 0.6);
  }
  if (m != 5.0 && m != 2.0) {                                // 림라이트
    vec2 rm = rimAt(vUv);
    if (rm.y > 0.5) col = cyanC;
    if (rm.x > 0.5) col = pinkC;
    if (rm.x > 1.5) col = pinkHotC;
  }
  if (m == 5.0) col = inkC;
  if (m == 1.0 && wrinkles > 0.5) {                          // 형태 위에 그리는 선: 이마 주름, 눈가 주름
    vec3 p = g1.xyz; float ax = abs(p.x); float w = 0.0;
    if (p.z > 0.3) {
      for (int i = 0; i < 2; i++) {
        float y0 = 0.50 + 0.14 * float(i), hw = 0.36 - 0.07 * float(i);
        float dy = p.y - (y0 - 0.10 * ax * ax + 0.012 * sin(p.x * 9.0 + float(i) * 2.0));
        float taper = clamp((hw - ax) / 0.16, 0.0, 1.0);
        w = max(w, step(abs(dy), 0.007 * taper + 0.001) * step(0.01, taper));
      }
      for (int i = 0; i < 2; i++) {
        float t = clamp((ax - 0.50) / 0.13, 0.0, 1.0);
        float dy = p.y - (0.085 + (float(i) == 0.0 ? 0.07 : -0.05) * t);
        w = max(w, step(abs(dy), 0.008 * (1.0 - t)) * step(0.50, ax) * step(ax, 0.63));
      }
    }
    line = max(line, w);
  }
  if (m == 1.0 && eyeArc > 0.5) {                            // 감은 눈: 위로 휜 곡선 하나
    vec3 p = g1.xyz; float ax = abs(p.x) - eyeC.x;
    float dy = p.y - (eyeC.y - 0.045 + 0.06 * (1.0 - (ax / 0.12) * (ax / 0.12)));
    if (p.z > 0.4 && abs(ax) < 0.12 && abs(dy) < 0.013 * (1.0 - 0.5 * abs(ax) / 0.12)) line = 1.0;
  }
  if (m == 1.0 && mouthL.w > 0.5) {                          // 다문 입: 미소 곡선 하나와 입꼬리 주름
    vec3 p = g1.xyz; float ax = abs(p.x), xt = ax / mouthL.z;
    float dy = p.y - (mouthL.x + mouthL.y * xt * xt);
    if (p.z > 0.4 && xt < 1.0 && abs(dy) < 0.014 * (1.0 - 0.55 * xt)) line = 1.0;
    float cx = ax - mouthL.z, cy = p.y - (mouthL.x + mouthL.y);
    if (p.z > 0.3 && abs(cx - 0.02 + 0.6 * cy * cy / 0.07) < 0.008 && abs(cy) < 0.07) line = 1.0;
  }
  if (m == 4.0) {                                            // 머리카락 결: 빗질 방향을 따라 끊어지는 붓선
    vec3 p = g1.xyz; float ax = abs(p.x);
    float top = clamp((p.y - 0.55) / 0.3, 0.0, 1.0);
    float ph = mix((p.z * 0.9 - p.y * 0.5) * 17.0 + ax * 3.0, (p.x * 0.35 + p.z) * 15.0, top);
    float s1 = sin(ph), s2 = sin(ph * 2.0 + 1.3);
    float brk = vnoise(p.xy * 5.0 + p.z * 3.0);
    if (s1 < -0.90 && brk > 0.30) col = pal[4 * 4 + (tone >= 2 ? 1 : 0)];
    else if (s2 > 0.965 && brk < 0.45 && tone >= 2) col = pal[4 * 4 + 2];
  }
  if (offsetInk > 0.5) col = mix(col, pinkC, inkAt(vUv - vec2(4.0, -3.0) * k / res) * 0.85);
  col = mix(col, inkC, line);
  outColor = vec4(col, 1.0);
}`;

const FINISH_FRAG = /* glsl */`
precision highp float;
uniform sampler2D tPaint; uniform vec2 res; uniform float ca, grain, seed, k;
in vec2 vUv; out vec4 outColor;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
void main() {
  vec2 o = vec2(ca * k / res.x, 0.0);
  vec4 r = texture(tPaint, vUv + o), g = texture(tPaint, vUv), b = texture(tPaint, vUv - o);
  float a = max(g.a, max(r.a, b.a));
  vec3 col = vec3(r.r * r.a, g.g * g.a, b.b * b.a);
  vec2 gp = floor(gl_FragCoord.xy / (1.6 * k));
  float gr = (hash(gp + seed) + hash(gp * 1.7 + 3.0 + seed) - 1.0);
  col *= 1.0 + gr * grain * 1.6;
  outColor = vec4(clamp(col, 0.0, 1.0), a);
}`;

const hex = h => new THREE.Color(h).convertLinearToSRGB();  // 색을 입력값 그대로 쓴다

export const PALETTES = {
  comic: {
    1: ['#4a1c66', '#b0447a', '#ee9478', '#ffcfa3'], 2: ['#000', '#000', '#000', '#000'],
    3: ['#4b3a9e', '#8f7fd6', '#e6e0f6', '#fffaf0'], 4: ['#4b3a9e', '#8f7fd6', '#d9d2f2', '#fffaf0'],
    5: ['#160a2b', '#160a2b', '#160a2b', '#ffd76a'], 6: ['#0b0920', '#14122e', '#232a66', '#3a46a8'],
    7: ['#6f5fc8', '#a99be8', '#ece6ff', '#ffffff'], 8: ['#b48ac0', '#d9b8d8', '#fff6ea', '#ffffff'],
    9: ['#5c0a2c', '#99103f', '#ff2748', '#ff6a7c'], 10: ['#0b0920', '#1b1f52', '#2c3580', '#4a58c0'],
    ink: '#160a2b', pink: '#ff4fa3', pinkHot: '#ffc2df', cyan: '#35d6ff', blush: '#ff5f7a',
  },
  neon: {
    1: ['#1a0f4a', '#7a2a8c', '#f07c6e', '#ffd9a8'], 2: ['#000', '#000', '#000', '#000'],
    3: ['#2a1f7a', '#6f7fe6', '#dfe8ff', '#ffffff'], 4: ['#2a1f7a', '#6f7fe6', '#cfe0ff', '#ffffff'],
    5: ['#0a0620', '#0a0620', '#0a0620', '#7df9ff'], 6: ['#05041a', '#0d0b2e', '#1b2470', '#2f5cff'],
    7: ['#4a4ad0', '#8fa0ff', '#e8f0ff', '#ffffff'], 8: ['#9a8ad0', '#cfc0f0', '#ffffff', '#ffffff'],
    9: ['#4a0626', '#a00a3c', '#ff1f4f', '#ff7a8c'], 10: ['#05041a', '#12144a', '#243090', '#3f6cff'],
    ink: '#0a0620', pink: '#ff2a6d', pinkHot: '#ffb0c8', cyan: '#05d9e8', blush: '#ff4f6a',
  },
};

PALETTES.boy = {
  ...PALETTES.comic,
  3: ['#2a1238', '#4a2036', '#6b3a2e', '#8a5236'], 4: ['#2a1238', '#5a2a3a', '#8a4a32', '#b8703c'],
  6: ['#3a0f3a', '#8a2a4a', '#e0503a', '#ff8a4a'], 10: ['#1a0f3a', '#3a2a7a', '#5a4ab8', '#8a7ae8'], 9: ['#3a0f3a', '#8a2a4a', '#ffd400', '#ffe873'],
};

export const PRESETS = {
  comic: { palette: 'comic', dotSize: 9, band: 0.24, lineW: 1.0, hatchOn: 1, offsetInk: 1, ca: 2.5, grain: 0.10, facets: 0 },
  print: { palette: 'comic', dotSize: 15, band: 0.55, lineW: 1.3, hatchOn: 0, offsetInk: 1, ca: 5.0, grain: 0.12, facets: 0 },
  boy: { palette: 'boy', dotSize: 9, band: 0.24, lineW: 1.0, hatchOn: 1, offsetInk: 1, ca: 2.5, grain: 0.10, facets: 0, wrinkles: 0 },
  neon: { palette: 'neon', dotSize: 0, band: 0, lineW: 1.2, hatchOn: 1, offsetInk: 1, ca: 3.5, grain: 0.08, facets: 3 },
};

export class Stylizer {
  constructor(renderer, width, height) {
    this.renderer = renderer;
    this.size = new THREE.Vector2(width, height);
    const opts = { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
    this.gbuf = new THREE.WebGLRenderTarget(width, height, { ...opts, count: 3, depthBuffer: true });
    this.light = new THREE.WebGLRenderTarget(width, height, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: true });
    this.paint = new THREE.WebGLRenderTarget(width, height, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
    this.lambert = new THREE.MeshLambertMaterial({ color: 0xffffff });
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.paintMat = new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader: FS_VERT, fragmentShader: PAINT_FRAG, depthTest: false, depthWrite: false,
      uniforms: {
        tG0: { value: this.gbuf.textures[0] }, tG1: { value: this.gbuf.textures[1] }, tG2: { value: this.gbuf.textures[2] },
        tLight: { value: this.light.texture }, res: { value: this.size }, pal: { value: [] },
        inkC: { value: null }, pinkC: { value: null }, pinkHotC: { value: null }, cyanC: { value: null }, blushC: { value: null },
        dotSize: { value: 9 }, band: { value: 0.24 }, lineW: { value: 1 }, hatchOn: { value: 1 }, offsetInk: { value: 1 },
        seed: { value: 1 }, k: { value: width / 1000 }, bodyScale: { value: 1 }, facets: { value: 0 }, eyeArc: { value: 0 }, wrinkles: { value: 1 }, mouthL: { value: new THREE.Vector4(0, 0, 1, 0) }, eyeC: { value: new THREE.Vector3(0.3, 0.08, 0.8) },
        bodyAnchor: { value: new THREE.Vector3(0, -1.30, -0.15) },
      },
    });
    this.finishMat = new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader: FS_VERT, fragmentShader: FINISH_FRAG, depthTest: false, depthWrite: false,
      transparent: true, blending: THREE.NoBlending,
      uniforms: { tPaint: { value: this.paint.texture }, res: { value: this.size }, ca: { value: 2.5 }, grain: { value: 0.1 }, seed: { value: 1 }, k: { value: width / 1000 } },
    });
    this.quad = new THREE.Mesh(tri, this.paintMat);
    this.quad.frustumCulled = false;
    this.fsScene = new THREE.Scene(); this.fsScene.add(this.quad);
    this.fsCam = new THREE.Camera();
    this.setPreset('comic');
  }

  setPreset(name) {
    const P = PRESETS[name], pal = PALETTES[P.palette], u = this.paintMat.uniforms;
    const arr = [];
    const alias = { 11: 6, 12: 7, 13: 9 };                  // 같은 색이지만 경계선이 생기도록 번호만 다른 재질
    for (let m = 0; m < 14; m++) { const pm = pal[alias[m] || m]; for (let t = 0; t < 4; t++) arr.push(new THREE.Color(pm ? pm[t] : '#000')); }
    u.pal.value = arr.map(c => new THREE.Vector3(c.r, c.g, c.b));
    for (const [k, key] of [['inkC', 'ink'], ['pinkC', 'pink'], ['pinkHotC', 'pinkHot'], ['cyanC', 'cyan'], ['blushC', 'blush']]) {
      const c = new THREE.Color(pal[key]); u[k].value = new THREE.Vector3(c.r, c.g, c.b);
    }
    for (const key of ['dotSize', 'band', 'lineW', 'hatchOn', 'offsetInk', 'facets']) u[key].value = P[key];
    u.wrinkles.value = P.wrinkles === undefined ? 1 : P.wrinkles;
    this.finishMat.uniforms.ca.value = P.ca; this.finishMat.uniforms.grain.value = P.grain;
    this.preset = name;
  }

  // seed는 2프레임에 한 번 바꾼다 (선이 끓는 느낌)
  render(scene, camera, { seed = 1, bodyScale = 1, target = null, eyeArc = 0, eyeC = null, mouthL = null } = {}) {
    if (mouthL) this.paintMat.uniforms.mouthL.value.fromArray(mouthL);
    this.paintMat.uniforms.eyeArc.value = eyeArc; if (eyeC) this.paintMat.uniforms.eyeC.value.fromArray(eyeC);
    const r = this.renderer;
    scene.overrideMaterial = null;
    r.setRenderTarget(this.gbuf); r.setClearColor(0x000000, 0); r.clear(); r.render(scene, camera);
    scene.overrideMaterial = this.lambert;
    r.setRenderTarget(this.light); r.setClearColor(0x000000, 1); r.clear(); r.render(scene, camera);
    scene.overrideMaterial = null;
    this.paintMat.uniforms.seed.value = seed; this.paintMat.uniforms.bodyScale.value = bodyScale;
    this.finishMat.uniforms.seed.value = seed;
    this.quad.material = this.paintMat;
    r.setRenderTarget(this.paint); r.setClearColor(0x000000, 0); r.clear(); r.render(this.fsScene, this.fsCam);
    this.quad.material = this.finishMat;
    r.setRenderTarget(target); r.setClearColor(0x000000, 0); r.clear(); r.render(this.fsScene, this.fsCam);
  }
}

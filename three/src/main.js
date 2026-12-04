// 캐릭터 미리보기. 주소 인자: w, h, yaw, pitch, preset, expr, turn(1이면 좌우로 고개 돌림)
import * as THREE from 'three';
import { buildCharacter } from './character.js';
import { Stylizer } from './stylize.js';

const q = new URLSearchParams(location.search);
const W = +(q.get('w') || 1000), H = +(q.get('h') || 1200);
const exprs = (q.get('exprs') || 'smile').split(',');

const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // 팔레트 색을 그대로 내보낸다
THREE.ColorManagement.enabled = false;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const span = +(q.get('span') || 4.4), fov = 18;
const camera = new THREE.PerspectiveCamera(fov, W / H, 1, 40);
const cy = +(q.get('cy') || -0.78);
camera.position.set(0, cy, (span / 2) / Math.tan(THREE.MathUtils.degToRad(fov / 2)));
camera.lookAt(0, cy, 0);

// 주광: 왼쪽 위 앞. 세기를 π로 두면 램버트 결과가 N·L이 된다.
const key = new THREE.DirectionalLight(0xffffff, Math.PI);
key.position.set(-0.36, 0.58, 0.92).multiplyScalar(8).add(new THREE.Vector3(0, -1, 0));
key.target.position.set(0, -1, 0);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 20 });
key.shadow.bias = -0.002; key.shadow.normalBias = 0.035; key.shadow.radius = 2;
scene.add(key, key.target);

const stylizer = new Stylizer(renderer, W, H);
stylizer.setPreset(q.get('preset') || 'comic');

const character = await buildCharacter(exprs);
scene.add(character.root);

// 프레임 그리기. frame은 30fps 기준. 캐릭터는 2프레임에 한 번만 움직인다(끊기는 동작).
window.draw = (opts = {}) => {
  const o = { yaw: +(q.get('yaw') || 24), pitch: +(q.get('pitch') || 4), headYaw: 0, headPitch: 0, expr: exprs[0], frame: 0, ...opts };
  character.root.rotation.set(THREE.MathUtils.degToRad(o.pitch), THREE.MathUtils.degToRad(o.yaw), 0);
  character.head.rotation.set(THREE.MathUtils.degToRad(o.headPitch), THREE.MathUtils.degToRad(o.headYaw), 0);
  character.setExpression(o.expr);
  if (o.preset) stylizer.setPreset(o.preset);
  stylizer.render(scene, camera, { seed: 1 + Math.floor(o.frame / 2) * 0.37, bodyScale: character.bodyScale, eyeArc: character.eyesClosed, eyeC: character.eyeC, mouthL: character.mouthL });
};
window.draw();
window.READY = true;

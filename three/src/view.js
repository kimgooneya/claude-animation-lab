// 캐릭터 한 명을 그리는 화면(WebGL 캔버스). 미리보기와 영상 장면이 함께 쓴다.
import * as THREE from 'three';
import { buildCharacter } from './character.js';
import { Stylizer } from './stylize.js';

export async function createCharacterView({ width = 1000, height = 1200, exprs = ['smile'], preset = 'comic', prefix = '' } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: false, alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;   // 팔레트 색을 그대로 내보낸다
  THREE.ColorManagement.enabled = false;

  const scene = new THREE.Scene();
  const fov = 18;
  const camera = new THREE.PerspectiveCamera(fov, width / height, 1, 40);

  // 주광: 왼쪽 위 앞. 세기를 π로 두면 램버트 결과가 N·L이 된다.
  const key = new THREE.DirectionalLight(0xffffff, Math.PI);
  key.position.set(-0.36, 0.58, 0.92).multiplyScalar(8).add(new THREE.Vector3(0, -1, 0));
  key.target.position.set(0, -1, 0);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3, near: 1, far: 20 });
  key.shadow.bias = -0.002; key.shadow.normalBias = 0.035; key.shadow.radius = 2;
  scene.add(key, key.target);

  const stylizer = new Stylizer(renderer, width, height);
  stylizer.setPreset(preset);
  const character = await buildCharacter(exprs, { prefix });
  scene.add(character.root);

  const DEFAULTS = { yaw: 24, pitch: 4, roll: 0, headYaw: 0, headPitch: 0, headRoll: 0, expr: exprs[0], frame: 0, preset, span: 4.4, cy: -0.78 };
  let lastKey = null;
  const rad = THREE.MathUtils.degToRad;

  // frame은 30fps 기준. 선의 떨림은 2프레임에 한 번만 바뀐다(끊기는 동작).
  function draw(opts = {}) {
    const o = { ...DEFAULTS, ...opts };
    const seedStep = Math.floor(o.frame / 2);
    const k = JSON.stringify({ ...o, frame: seedStep });
    if (k === lastKey) return false;                        // 같은 그림이면 다시 그리지 않는다
    lastKey = k;
    camera.position.set(0, o.cy, (o.span / 2) / Math.tan(rad(fov / 2)));
    camera.lookAt(0, o.cy, 0);
    character.root.rotation.set(rad(o.pitch), rad(o.yaw), rad(o.roll));
    character.head.rotation.set(rad(o.headPitch), rad(o.headYaw), rad(o.headRoll));
    character.setExpression(o.expr);
    stylizer.setPreset(o.preset);
    stylizer.render(scene, camera, {
      seed: 1 + seedStep * 0.37, bodyScale: character.bodyScale,
      eyeArc: character.eyesClosed, eyeC: character.eyeC, mouthL: character.mouthL,
    });
    return true;
  }

  return { canvas: renderer.domElement, draw, character, width, height };
}

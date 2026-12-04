// SDF에서 뽑은 메시를 불러와 three.js 캐릭터로 조립한다.
import * as THREE from 'three';
import { gbufferMaterial } from './stylize.js';

export const MAT = { skin: 1, eye: 2, brow: 3, hair: 4, glasses: 5, suit: 6, collar: 7, teeth: 8, tie: 9, lapel: 10, cap: 10 };
const HEAD_PARTS = ['skin', 'teeth', 'brow', 'hair'];

async function loadModel(name) {
  const [manifest, buf] = await Promise.all([
    fetch(`./public/models/${name}.json`).then(r => r.json()),
    fetch(`./public/models/${name}.bin`).then(r => r.arrayBuffer()),
  ]);
  const geos = {};
  for (const [part, m] of Object.entries(manifest.parts)) {
    const inter = new THREE.InterleavedBuffer(new Float32Array(buf, m.vOffset, m.vCount * 7), 7);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.InterleavedBufferAttribute(inter, 3, 0));
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(inter, 3, 3));
    g.setAttribute('ao', new THREE.InterleavedBufferAttribute(inter, 1, 6));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(buf, m.iOffset, m.iCount), 1));
    geos[part] = g;
  }
  return { manifest, geos };
}

function withAo(g) {
  const n = g.attributes.position.count;
  g.setAttribute('ao', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
  return g;
}

function mesh(geo, id, opts = {}) {
  const m = new THREE.Mesh(geo, gbufferMaterial(id, opts));
  m.castShadow = opts.castShadow !== false;
  m.receiveShadow = true;
  return m;
}

// 얇은 금속테 안경: 둥근 사각 고리 두 개, 코걸이, 다리
function buildGlasses(gz) {
  const g = new THREE.Group();
  const w = 0.285, h = 0.195, r = 0.11, t = 0.011;
  const rr = (s, ww, hh, rad) => {
    s.moveTo(-ww + rad, -hh); s.lineTo(ww - rad, -hh); s.quadraticCurveTo(ww, -hh, ww, -hh + rad);
    s.lineTo(ww, hh - rad); s.quadraticCurveTo(ww, hh, ww - rad, hh); s.lineTo(-ww + rad, hh);
    s.quadraticCurveTo(-ww, hh, -ww, hh - rad); s.lineTo(-ww, -hh + rad); s.quadraticCurveTo(-ww, -hh, -ww + rad, -hh);
  };
  const shape = new THREE.Shape(); rr(shape, w + t, h + t, r + t);
  const hole = new THREE.Path(); rr(hole, w - t, h - t, r - t); shape.holes.push(hole);
  const ring = withAo(new THREE.ExtrudeGeometry(shape, { depth: 0.026, bevelEnabled: false, curveSegments: 10 }));
  const rod = (a, b, rad = 0.013) => {
    const d = new THREE.Vector3().subVectors(b, a);
    const c = mesh(withAo(new THREE.CylinderGeometry(rad, rad, d.length(), 8)), MAT.glasses);
    c.position.copy(a).addScaledVector(d, 0.5);
    c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    return c;
  };
  for (const s of [-1, 1]) {
    const m = mesh(ring, MAT.glasses); m.position.set(0.36 * s, 0.03, gz - 0.013); m.rotation.y = -0.12 * s; g.add(m);
    g.add(rod(new THREE.Vector3((0.36 + w) * s, 0.13, gz - 0.045), new THREE.Vector3(0.86 * s, 0.12, 0.04)));
  }
  g.add(rod(new THREE.Vector3(-0.085, 0.11, gz + 0.012), new THREE.Vector3(0.085, 0.11, gz + 0.012)));
  return g;
}

export async function buildCharacter(expressions = ['smile'], { prefix = '' } = {}) {
  const root = new THREE.Group();
  const head = new THREE.Group();   // 머리 전체 (목 위쪽을 축으로 회전)
  const body = new THREE.Group();
  root.add(body, head);
  const lift = sq => 0.20 + (1 - sq) * 0.75;   // 턱이 깃 가까이 오도록 몸을 올린다 (아래 얼굴이 짧으면 더 올린다)
  const heads = {};
  let first = null;
  for (const name of expressions) {
    const { manifest, geos } = await loadModel(prefix + name);
    if (!first) {
      first = { manifest, geos };
      const pm0 = manifest.params;
      body.position.y = lift(pm0.squash || 1);
      body.add(mesh(geos.suit, MAT.suit, { clothStyle: pm0.cloth, bodyScale: pm0.body }), mesh(geos.collar, MAT.collar));
      if (geos.cap) head.add(mesh(geos.cap, MAT.cap));
      for (const p of ['brow', 'hair']) head.add(mesh(geos[p], MAT[p]));
    }
    const grp = new THREE.Group();
    grp.add(mesh(geos.skin, MAT.skin), mesh(geos.teeth, MAT.teeth));
    grp.userData.eyesClosed = manifest.params.eyes_closed > 0.5 ? 1 : 0;
    const pm = manifest.params, shut = pm.mouth_open === 0 && pm.teeth_show < 0.3;
    const sq = pm.squash || 1, my = -0.60 - 0.02 * pm.mouth_open;                                // model.py의 _mouth, _squash와 같은 식
    grp.userData.mouthL = [0.1 + (my - 0.1) * sq, 0.12 * pm.smile * sq, 0.37, shut ? 1 : 0];
    grp.visible = false;
    head.add(grp);
    heads[name] = grp;
  }
  const eyeGeo = withAo(new THREE.SphereGeometry(first.manifest.eye.radius, 32, 24));
  const eyes = [];
  for (const s of [-1, 1]) {
    const e = mesh(eyeGeo, MAT.eye, { isEye: true, castShadow: false });
    const c = first.manifest.eye.center;
    e.position.set(c[0] * s, c[1], c[2]);
    head.add(e); eyes.push(e);
  }
  if (first.manifest.params.glasses) head.add(buildGlasses(first.manifest.glasses_z));
  const state = { expression: null };
  const api = {
    root, head, body, eyes, bodyScale: first.manifest.params.body, eyeC: first.manifest.eye.center,
    get eyesClosed() { return heads[state.expression].userData.eyesClosed; },
    get mouthL() { return heads[state.expression].userData.mouthL; },
    setExpression(name) { for (const [k, g] of Object.entries(heads)) g.visible = k === name; state.expression = name; },
    lookAt(yaw = 0, pitch = 0) { for (const e of eyes) e.rotation.set(-pitch, yaw, 0); },
  };
  api.setExpression(expressions[0]);
  return api;
}

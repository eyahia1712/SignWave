// "Inside SignWave": a real-time 3D ESP-Mosaico that comes apart as you scroll down
// and joins again as you scroll up (inspired by m5stack.com "Stack & Play").
// three.js + GLB built in Blender (signwave-3d/build_mosaico.py). Smooth page scroll via Lenis.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import Lenis from './vendor/lenis/lenis.mjs';

const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const Q = new URLSearchParams(location.search);
const FORCE = Q.get('open');          // test hook: ?open=0..1
const CAPTURE = Q.has('capture');      // used to record the fallback frames
window.__sw3dRunning = true;           // tells the fallback script the 3D module started

// ------------------------------------------------------------ smooth page scrolling
let lenis = null;
if (!reduce) {
  lenis = new Lenis({ lerp: 0.085, smoothWheel: true, wheelMultiplier: 0.9 });
  window.__lenis = lenis;
  const raf = (t) => { lenis.raf(t); requestAnimationFrame(raf); };
  requestAnimationFrame(raf);
}

// ------------------------------------------------------------ scene
const section = document.getElementById('inside');
const canvas = document.getElementById('inside-canvas');
const stage = section.querySelector('.stage');
const labels = [...section.querySelectorAll('.tag3d')];

// If 3D cannot run here, hand over to the pre-rendered frames (see the inline script in index.html)
const fallback = () => { window.__sw3dRunning = false; dispatchEvent(new Event('sw3d-fallback')); };
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: !CAPTURE, preserveDrawingBuffer: CAPTURE, powerPreference: 'high-performance' });
  if (!renderer.getContext()) throw new Error('no WebGL context');
} catch (e) {
  fallback();
  throw e;
}
if (CAPTURE) renderer.setClearColor(0xffffff, 1);
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); fallback(); });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.9;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(20, 1, 0.1, 200);

const key = new THREE.DirectionalLight(0xffffff, 1.9);
key.position.set(6, 14, 8);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
key.shadow.camera.left = -8; key.shadow.camera.right = 8; key.shadow.camera.top = 8; key.shadow.camera.bottom = -8;
key.shadow.camera.near = 1; key.shadow.camera.far = 40;
key.shadow.radius = 6; key.shadow.bias = -0.0004;
scene.add(key);
scene.add(new THREE.HemisphereLight(0xffffff, 0xe8e6e1, 0.35));

const ground = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: 0.13 }));
ground.rotation.x = -Math.PI / 2; ground.position.y = -0.02; ground.receiveShadow = true;
scene.add(ground);

const rig = new THREE.Group();   // the whole device; rotated a little as it opens
scene.add(rig);

// part -> how far it lifts (cm) when fully open, and which label belongs to it
const LIFT = { BackCover: 0, Baseboard: 2.1, Coreboard: 4.3, Shell: 6.6, Screen: 9.0 };
const STAGGER = { BackCover: 0, Baseboard: 0.0, Coreboard: 0.06, Shell: 0.12, Screen: 0.18 };
const parts = {};
let ready = false;

new GLTFLoader().load('assets/3d/mosaico.glb', (gltf) => {
  const root = gltf.scene;
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true; o.receiveShadow = true;
    const m = o.material;
    if (m && m.map) m.map.anisotropy = renderer.capabilities.getMaxAnisotropy();
    if (m && m.name === 'Display') { m.emissiveIntensity = 0.42; m.roughness = 0.18; m.color.setScalar(0.55); }
    if (m && m.name === 'ShellWhite') { m.color.setRGB(0.80, 0.80, 0.78); m.roughness = 0.5; }
    if (m && m.name === 'GlassBlack') { m.roughness = 0.04; m.envMapIntensity = 1.4; }
    if (m && /Gold|Silver/.test(m.name)) m.envMapIntensity = 1.2;
  });
  // centre the device on the ground
  const box = new THREE.Box3().setFromObject(root);
  const c = box.getCenter(new THREE.Vector3());
  root.position.set(-c.x, -box.min.y, -c.z);
  rig.add(root);
  for (const name of ['BackCover', 'Baseboard', 'Coreboard', 'Shell', 'Screen', 'CameraModule']) {
    const o = root.getObjectByName(name);
    if (o) parts[name] = { obj: o, base: o.position.clone() };
  }
  ready = true;
  section.classList.add('ready');
  resize(); dirty = true;
}, undefined, fallback);

// ------------------------------------------------------------ scroll -> openness (smoothed)
let target = FORCE !== null ? +FORCE : (reduce ? 1 : 0), open = target, dirty = true, visible = FORCE !== null;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (x) => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;

function readScroll() {
  if (reduce || FORCE !== null) return;
  const r = section.getBoundingClientRect();
  const span = section.offsetHeight - innerHeight;
  const p = clamp(-r.top / span);
  target = ease(clamp((p - 0.06) / 0.62));
}
addEventListener('scroll', readScroll, { passive: true });
if (lenis) lenis.on('scroll', readScroll);

new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) dirty = true; }, { rootMargin: '200px' }).observe(section);

// ------------------------------------------------------------ layout
let W = 1, H = 1;
function resize() {
  const r = stage.getBoundingClientRect();
  W = Math.max(1, r.width); H = Math.max(1, r.height);
  renderer.setSize(W, H, false);
  camera.aspect = W / H; camera.updateProjectionMatrix();
  dirty = true;
}
addEventListener('resize', resize);
resize();

// ------------------------------------------------------------ frame
const v = new THREE.Vector3();
const narrow = () => W < 760;
let last = performance.now();

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  const k = 1 - Math.exp(-dt * 7.5);              // critically damped follow -> buttery motion
  const before = open;
  open += (target - open) * k;
  if (Math.abs(open - before) > 1e-5) dirty = true;
  if (!ready || !visible || !dirty || section.classList.contains('frames')) return;
  dirty = false;

  // parts
  for (const [name, p] of Object.entries(parts)) {
    if (name === 'CameraModule') {
      const e = ease(clamp(open * 1.15));
      p.obj.position.set(p.base.x - 4.6 * e, p.base.y + 2.4 * e, p.base.z + 1.2 * e);
      continue;
    }
    const e = ease(clamp((open - STAGGER[name]) / (1 - STAGGER[name])));
    p.obj.position.set(p.base.x, p.base.y + LIFT[name] * e, p.base.z);
  }

  // device turns a little and the camera pulls back to keep everything in frame
  rig.rotation.y = THREE.MathUtils.degToRad(-32 - 10 * open);
  const dist = narrow() ? 62 + 16 * open : 25 + 22 * open;
  const lookY = narrow() ? -0.6 + 3.2 * open : 0.6 + 4.6 * open;
  camera.position.set(dist * 0.18, lookY + dist * 0.62, dist * 0.76);
  camera.lookAt(0, lookY, 0);

  renderer.render(scene, camera);

  // labels follow their parts; each side keeps a minimum gap so they never overlap
  const show = clamp((open - 0.62) / 0.3);
  const placed = { l: [], r: [] };
  for (const el of labels) {
    const p = parts[el.dataset.part];
    if (!p) continue;
    p.obj.getWorldPosition(v);
    v.y += +(el.dataset.dy || 0);
    v.project(camera);
    placed[el.classList.contains('l') ? 'l' : 'r'].push({ el, y: (-v.y * 0.5 + 0.5) * H });
  }
  if (CAPTURE) document.body.dataset.labels = JSON.stringify(Object.fromEntries(Object.entries(placed).map(([k, l]) => [k, l.map((o) => [o.el.dataset.part, +(o.y / H).toFixed(4)])])));
  if (narrow()) {  // phones: labels sit in a list under the model
    for (const el of labels) { el.style.transform = 'none'; el.style.opacity = show.toFixed(3); }
    return;
  }
  const GAP = 84;
  for (const side of ['l', 'r']) {
    const list = placed[side].sort((a, b) => a.y - b.y);
    for (let i = 1; i < list.length; i++) list[i].y = Math.max(list[i].y, list[i - 1].y + GAP);
    for (const { el, y } of list) {
      el.style.transform = `translate3d(0, ${y.toFixed(1)}px, 0) translateY(-50%)`;
      el.style.opacity = show.toFixed(3);
    }
  }
}
requestAnimationFrame(frame);

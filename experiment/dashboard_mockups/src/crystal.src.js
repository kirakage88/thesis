// The logo as an ice crystal. Its light shows the unit's status; it opens up as the status gets worse.
// Source for crystal.js. Rebuild: npx esbuild crystal.src.js --bundle --minify --outfile=crystal.js (needs the "three" package)
import * as THREE from 'three';

const canvas = document.getElementById('crystal'), flat = document.getElementById('flat');
const LOOK = {
  normal: { c: 0x2db3a2, open: 0, spin: 1 },
  watch: { c: 0x8580e6, open: 0.5, spin: 1 },
  alert: { c: 0xd4457c, open: 1, spin: 1 },
  offline: { c: 0x5c6678, open: 0, spin: 0 },
};
const calm = matchMedia('(prefers-reduced-motion: reduce)');

function start() {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 50);
  camera.position.z = 9.4;

  // Studio: a dark room with a few cold light panels, so the facets have something to reflect.
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x1b2029);
  const panel = (color, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m);
  };
  panel(0xf0f7fc, 9, 5, 2, 0, 6, 3); panel(0xa9cfdb, 6, 2, 7, -6, 1, 2); panel(0xd3e5eb, 5, 1.4, 6, 6, -1, 3); panel(0x4f8aa0, 4, 6, 2, 0, -6, 1); panel(0xf7f9fc, 3, 1, 5, 2.5, 1, 7);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(room, 0.02).texture;

  const ice = new THREE.MeshPhysicalMaterial({ color: 0xc9e4ee, roughness: 0.16, metalness: 0.12, clearcoat: 1, clearcoatRoughness: 0.08, ior: 1.31, flatShading: true, emissive: 0x2db3a2, emissiveIntensity: 0.1, envMapIntensity: 1.15 });
  const core = new THREE.MeshStandardMaterial({ color: 0x11151b, emissive: 0x2db3a2, emissiveIntensity: 1.5, roughness: 0.35, flatShading: true });

  // Strokes measured from the logo (512 px square, centre 256), scaled to scene units.
  const S = 1 / 82, R = 0.115, crystal = new THREE.Group(), quarters = [];
  const V = (x, y) => new THREE.Vector3(x * S, y * S, 0);
  // Ice grows as six-sided rods, so each stroke is a hexagonal rod with pointed ends.
  const rod = (a, b, r = R) => {
    const len = a.distanceTo(b), t = r * 1.1;
    const g = new THREE.LatheGeometry([[0, -len / 2 - t], [r, -len / 2], [r, len / 2], [0, len / 2 + t]].map(p => new THREE.Vector2(...p)), 6);
    const m = new THREE.Mesh(g, ice);
    m.position.copy(a).add(b).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    return m;
  };
  for (let q = 0; q < 4; q++) {
    const turn = new THREE.Group(), arm = new THREE.Group(), dash = new THREE.Group();
    turn.rotation.z = q * Math.PI / 2;
    arm.add(rod(V(0, 50), V(0, 154)), rod(V(0, 66), V(47, 113)), rod(V(0, 66), V(-47, 113)));
    dash.add(rod(V(49, 49), V(74, 74)));
    turn.add(rod(V(0, 46), V(46, 0)), arm, dash);
    crystal.add(turn); quarters.push({ arm, dash });
  }
  const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.27), core);
  crystal.add(gem);
  const glow = new THREE.PointLight(0x2db3a2, 7, 5); glow.position.z = 0.7;
  const key = new THREE.DirectionalLight(0xf0f7fc, 1.6); key.position.set(-3, 5, 6);
  scene.add(crystal, glow, key);

  let want = LOOK.normal, open = 0, angle = 0.35, last = 0, raf = 0, seen = true, grow = calm.matches ? 1 : 0;
  const colour = new THREE.Color(want.c), goal = new THREE.Color(want.c), aim = { x: 0, y: 0 }, tilt = { x: 0, y: 0 };

  const ground = () => { scene.background = new THREE.Color(getComputedStyle(canvas.parentElement).backgroundColor); };
  const size = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.position.z = 9.4 * Math.max(1, 0.95 / camera.aspect); camera.updateProjectionMatrix();
  };
  const paint = (t, dt) => {
    const k = calm.matches ? 1 : 1 - Math.exp(-dt * 5);
    colour.lerp(goal, k); open += (want.open - open) * k;
    grow += (1 - grow) * (calm.matches ? 1 : 1 - Math.exp(-dt * 2.6));
    tilt.x += (aim.x - tilt.x) * k; tilt.y += (aim.y - tilt.y) * k;
    if (!calm.matches) angle += dt * 0.45 * want.spin;
    ice.emissive.copy(colour); core.emissive.copy(colour); glow.color.copy(colour);
    crystal.rotation.set(-0.12 + tilt.y * 0.35, Math.sin(angle) * 0.62 + tilt.x * 0.45, 0);
    quarters.forEach(({ arm, dash }, i) => {
      const side = i % 2 ? 1 : -1;
      arm.position.y = open * 0.2 - (1 - grow) * 0.9; arm.scale.setScalar(0.25 + 0.75 * grow); arm.rotation.y = open * 0.55 * side;
      dash.position.set(open * 0.13, open * 0.13, open * 0.3 * side); dash.scale.setScalar(Math.max(grow, 0.01));
    });
    gem.rotation.y = angle * 1.6;
    renderer.render(scene, camera);
  };
  const loop = t => { raf = 0; const dt = Math.min((t - last) / 1000, 0.05); last = t; paint(t, dt); run(); };
  const run = () => { if (!raf && seen && !document.hidden && !calm.matches) raf = requestAnimationFrame(loop); };
  const still = () => { if (!raf) paint(0, 1); run(); };

  window.setCrystal = s => { want = LOOK[s]; goal.set(want.c); if (calm.matches) paint(0, 1); };
  canvas.hidden = false; flat.style.visibility = 'hidden';
  canvas.parentElement.addEventListener('pointermove', e => { const b = canvas.getBoundingClientRect(); aim.x = (e.clientX - b.left) / b.width * 2 - 1; aim.y = (e.clientY - b.top) / b.height * 2 - 1; });
  canvas.parentElement.addEventListener('pointerleave', () => { aim.x = aim.y = 0; });
  new ResizeObserver(() => { size(); still(); }).observe(canvas);
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; run(); }).observe(canvas);
  document.addEventListener('visibilitychange', run);
  calm.addEventListener('change', still);
  addEventListener('themechange', () => { setTimeout(() => { ground(); still(); }, 380); });
  ground(); size(); still();
}
// Without WebGL the flat logo stays in place.
try { start(); } catch (e) { canvas.hidden = true; flat.style.visibility = ''; }

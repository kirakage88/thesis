// The logo as an ice crystal. Its light shows the unit's status; it opens up as the status gets worse.
import * as THREE from 'three';
import type { Status } from './status';

const LOOK: Record<Status, { color: number; open: number; spin: number }> = {
  normal: { color: 0x2db3a2, open: 0, spin: 1 },
  watch: { color: 0x8580e6, open: 0.5, spin: 1 },
  alert: { color: 0xd4457c, open: 1, spin: 1 },
  unscored: { color: 0x7fb3c4, open: 0, spin: 1 },
  offline: { color: 0x5c6678, open: 0, spin: 0 },
};

export interface Crystal { setStatus(status: Status): void; dispose(): void }

/** Draws into `host`. Throws when WebGL is not available. */
export function createCrystal(host: HTMLElement, first: Status): Crystal {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true }); // clear canvas: the card's colour shows through
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const canvas = renderer.domElement;
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%';
  host.append(canvas);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 50);

  // A dark room with a few cold light panels, so the facets have something to reflect.
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x1b2029);
  const panel = (color: number, power: number, w: number, h: number, x: number, y: number, z: number) => {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    mesh.position.set(x, y, z);
    mesh.lookAt(0, 0, 0);
    room.add(mesh);
  };
  panel(0xf0f7fc, 9, 5, 2, 0, 6, 3);
  panel(0xa9cfdb, 6, 2, 7, -6, 1, 2);
  panel(0xd3e5eb, 5, 1.4, 6, 6, -1, 3);
  panel(0x4f8aa0, 4, 6, 2, 0, -6, 1);
  panel(0xf7f9fc, 3, 1, 5, 2.5, 1, 7);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(room, 0.02);
  scene.environment = env.texture;

  const ice = new THREE.MeshPhysicalMaterial({
    color: 0xc9e4ee, roughness: 0.16, metalness: 0.12, clearcoat: 1, clearcoatRoughness: 0.08, ior: 1.31,
    flatShading: true, emissiveIntensity: 0.1, envMapIntensity: 1.15,
  });
  const core = new THREE.MeshStandardMaterial({ color: 0x11151b, emissiveIntensity: 1.5, roughness: 0.35, flatShading: true });

  // Strokes measured from the logo (512 px square, distances from its centre). Ice grows as six-sided rods.
  const at = (x: number, y: number) => new THREE.Vector3(x / 82, y / 82, 0);
  const rod = (a: THREE.Vector3, b: THREE.Vector3, r = 0.115) => {
    const half = a.distanceTo(b) / 2, tip = half + r * 1.1;
    const outline = [[0, -tip], [r, -half], [r, half], [0, tip]].map(([x, y]) => new THREE.Vector2(x, y));
    const mesh = new THREE.Mesh(new THREE.LatheGeometry(outline, 6), ice);
    mesh.position.copy(a).add(b).multiplyScalar(0.5);
    mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    return mesh;
  };
  const crystal = new THREE.Group();
  const quarters = [0, 1, 2, 3].map(q => {
    const quarter = new THREE.Group(), arm = new THREE.Group(), dash = new THREE.Group();
    quarter.rotation.z = q * Math.PI / 2;
    arm.add(rod(at(0, 50), at(0, 154)), rod(at(0, 66), at(47, 113)), rod(at(0, 66), at(-47, 113)));
    dash.add(rod(at(49, 49), at(74, 74)));
    quarter.add(rod(at(0, 46), at(46, 0)), arm, dash);
    crystal.add(quarter);
    return { arm, dash };
  });
  const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.27), core);
  crystal.add(gem);
  const glow = new THREE.PointLight(0xffffff, 7, 5);
  glow.position.z = 0.7;
  const key = new THREE.DirectionalLight(0xf0f7fc, 1.6);
  key.position.set(-3, 5, 6);
  scene.add(crystal, glow, key);

  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let look = LOOK[first], open = look.open, grow = calm.matches ? 1 : 0, angle = 0.35, last = 0, frame = 0, seen = true;
  const color = new THREE.Color(look.color), goal = new THREE.Color(look.color);
  const aim = { x: 0, y: 0 }, tilt = { x: 0, y: 0 };

  const draw = (dt: number) => {
    const ease = (speed: number) => calm.matches ? 1 : 1 - Math.exp(-dt * speed);
    color.lerp(goal, ease(5));
    open += (look.open - open) * ease(5);
    grow += (1 - grow) * ease(2.6);
    tilt.x += (aim.x - tilt.x) * ease(5);
    tilt.y += (aim.y - tilt.y) * ease(5);
    if (!calm.matches) angle += dt * 0.45 * look.spin;
    ice.emissive.copy(color);
    core.emissive.copy(color);
    glow.color.copy(color);
    crystal.rotation.set(-0.12 + tilt.y * 0.35, Math.sin(angle) * 0.62 + tilt.x * 0.45, 0);
    quarters.forEach(({ arm, dash }, i) => {
      const side = i % 2 ? 1 : -1;
      arm.position.y = open * 0.2 - (1 - grow) * 0.9;
      arm.scale.setScalar(0.25 + 0.75 * grow);
      arm.rotation.y = open * 0.55 * side;
      dash.position.set(open * 0.13, open * 0.13, open * 0.3 * side);
      dash.scale.setScalar(Math.max(grow, 0.01));
    });
    gem.rotation.y = angle * 1.6;
    renderer.render(scene, camera);
  };
  const loop = (t: number) => {
    frame = 0;
    const dt = Math.min((t - last) / 1000, 0.05);
    last = t;
    draw(dt);
    run();
  };
  const run = () => { if (!frame && seen && !document.hidden && !calm.matches) frame = requestAnimationFrame(loop); };

  const resize = new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = host;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.position.z = 9.4 * Math.max(1, 0.95 / camera.aspect);
    camera.updateProjectionMatrix();
    draw(0);
    run();
  });
  resize.observe(host);
  const visible = new IntersectionObserver(([e]) => { seen = e.isIntersecting; run(); });
  visible.observe(host);

  const off = new AbortController(), { signal } = off;
  host.addEventListener('pointermove', e => {
    const box = host.getBoundingClientRect();
    aim.x = (e.clientX - box.left) / box.width * 2 - 1;
    aim.y = (e.clientY - box.top) / box.height * 2 - 1;
  }, { signal });
  host.addEventListener('pointerleave', () => { aim.x = aim.y = 0; }, { signal });
  document.addEventListener('visibilitychange', run, { signal });
  calm.addEventListener('change', () => { draw(0); run(); }, { signal });

  return {
    setStatus(status) {
      look = LOOK[status];
      goal.set(look.color);
      if (calm.matches) draw(0);
    },
    dispose() {
      cancelAnimationFrame(frame);
      seen = false;
      off.abort();
      resize.disconnect();
      visible.disconnect();
      for (const s of [scene, room]) s.traverse(o => { if (o instanceof THREE.Mesh) { o.geometry.dispose(); o.material.dispose(); } });
      env.dispose();
      pmrem.dispose();
      renderer.dispose();
      canvas.remove();
    },
  };
}

// The campus in 3D: the street, and inside each building its floors. One world in metres; opening a building lifts its
// outside away and flies the camera to the plan that stands in the same place. Going up a floor lowers the next plan
// onto the walls below, at its real place, with the stairs between them.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Status } from '../../shared/status';
import { BLOCKS, BUILDINGS, type BuildingId, CIRCLE, FIELD, LANES, MIDDLE, PARKING, type Place, PLACES, PLANS, type Point, ROADS, SCALE } from './campus';

const FLOOR = 3.4, WALL = 1.8, SECONDS = 0.9, STEP_SECONDS = 1.3;
const COLORS = ['ground', 'road', 'lane', 'field', 'line', 'block', 'body', 'slab', 'floor', 'wall', 'glass', 'stair', 'name'] as const;
type ColorName = typeof COLORS[number];

export interface Campus {
  /** Shows or hides the names of the units. One with data-show="true" is always shown. */
  names(on: boolean): void;
  show(place: Place, floor: number): void;
  setStatus(of: Record<string, Status>): void;
  hover(id: string | null): void;
  dispose(): void;
}
interface Options {
  /** Holds the canvas and the labels: elements with data-at (a unit or building) and data-in (the place they belong to). */
  host: HTMLElement;
  place: Place;
  floor: number;
  status: Record<string, Status>;
  onPick: (id: string) => void;
  onHover: (id: string | null) => void;
}

/** Picture pixels to metres on the ground. */
const ground = ([x, y]: Point) => new THREE.Vector2((x - MIDDLE[0]) * SCALE, -(y - MIDDLE[1]) * SCALE);
const pairs = (flat: number[]) => Array.from({ length: flat.length / 2 }, (_, i) => new THREE.Vector2(flat[i * 2], flat[i * 2 + 1]));
const shapeOf = (ring: THREE.Vector2[], holes: THREE.Vector2[][] = []) => {
  const shape = new THREE.Shape(ring);
  shape.holes.push(...holes.map(h => new THREE.Path(h)));
  return shape;
};
/** A shape drawn on the ground, raised to `height`. `lip` makes it stick out on all sides. */
function raise(shape: THREE.Shape, height: number, base = 0, lip = 0) {
  const g = height ? new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: lip > 0, bevelSize: lip, bevelThickness: 0.01, bevelSegments: 1, curveSegments: 24 }) : new THREE.ShapeGeometry(shape, 32);
  return g.rotateX(-Math.PI / 2).translate(0, base, 0);
}
/** A road: one strip per piece and a disc at every bend. */
function strips(lines: { width: number; points: Point[] }[], y: number) {
  const parts: THREE.BufferGeometry[] = [];
  for (const { width, points } of lines) {
    const w = width * SCALE, at = points.map(ground);
    at.forEach((p, i) => {
      parts.push(new THREE.CircleGeometry(w / 2, 20).translate(p.x, p.y, 0));
      const q = at[i + 1];
      if (q) parts.push(new THREE.PlaneGeometry(p.distanceTo(q), w).rotateZ(Math.atan2(q.y - p.y, q.x - p.x)).translate((p.x + q.x) / 2, (p.y + q.y) / 2, 0));
    });
  }
  return mergeGeometries(parts).rotateX(-Math.PI / 2).translate(0, y, 0);
}
type Stair = typeof PLANS[BuildingId]['stairs'][number];
/** Steps from one floor to the next, around their own middle. They run to the east and are then turned the right way. */
function steps({ w, d, up, turns }: Stair) {
  const [long, wide] = up === 'e' ? [w, d] : [d, w], count = 20, parts: THREE.BufferGeometry[] = [];
  const landing = turns ? 1.3 : 0, run = long - landing, half = turns ? count / 2 : count, tread = run / half;
  for (let i = 0; i < count; i++) {
    const back = i >= half, x = -long / 2 + tread * (back ? count - i - 0.5 : i + 0.5);
    parts.push(new THREE.BoxGeometry(tread, 0.2, (turns ? wide / 2 : wide) - 0.08).translate(x, (i + 1) / count * FLOOR - 0.1, turns ? (back ? -1 : 1) * wide / 4 : 0));
  }
  if (turns) parts.push(new THREE.BoxGeometry(landing, 0.2, wide - 0.08).translate((long - landing) / 2, FLOOR / 2 - 0.1, 0));
  return mergeGeometries(parts).rotateY({ e: 0, n: Math.PI / 2, s: -Math.PI / 2 }[up] ?? 0);
}
const part = (v: number) => Math.min(1, Math.max(0, v));
const smooth = (t: number) => t * t * (3 - 2 * t);

/** Throws when WebGL is not available. */
export function createCampus({ host, onPick, onHover, ...first }: Options): Campus {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // only when something moved
  const canvas = renderer.domElement;
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;touch-action:none';
  // One line from each label to its place, under all labels
  const lines = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  lines.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;fill:none;stroke:var(--panel);stroke-width:2';
  const stems = lines.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'path'));
  host.prepend(canvas, lines);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(28, 1, 1, 900);
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(-60, 110, 50);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.radius = 3;
  sun.shadow.normalBias = 0.25;
  Object.assign(sun.shadow.camera, { left: -95, right: 95, top: 80, bottom: -80, near: 1, far: 260 });
  const sky = new THREE.HemisphereLight(0xffffff, 0xb8c4d0, 1.75);
  scene.add(sun, sky);

  const mats = Object.fromEntries(COLORS.map(c => [c, new THREE.MeshLambertMaterial()])) as Record<ColorName, THREE.MeshLambertMaterial>;
  mats.block.transparent = true;
  mats.glass.transparent = true;
  mats.glass.opacity = 0.55;
  const add = (to: THREE.Object3D, g: THREE.BufferGeometry, m: THREE.Material, casts = false) => {
    const mesh = new THREE.Mesh(g, m);
    mesh.castShadow = casts;
    mesh.receiveShadow = true;
    to.add(mesh);
    return mesh;
  };

  // The street
  add(scene, new THREE.CircleGeometry(420, 48).rotateX(-Math.PI / 2), mats.ground);
  add(scene, raise(shapeOf(FIELD.map(ground)), 0, 0.03), mats.field);
  add(scene, raise(shapeOf(PARKING.map(ground)), 0, 0.03), mats.lane);
  add(scene, strips(LANES, 0.05), mats.lane);
  add(scene, strips(ROADS, 0.07), mats.road);
  const circle = ground(CIRCLE.at);
  add(scene, new THREE.RingGeometry(CIRCLE.inner * SCALE, CIRCLE.outer * SCALE, 40).rotateX(-Math.PI / 2).translate(circle.x, 0.08, -circle.y), mats.road);
  { // Soccer field lines
    const lines = new THREE.Group(), w = 66, d = 40, centre = ground([262, 424]);
    const bar = (a: number, b: number, x: number, z: number) => add(lines, new THREE.PlaneGeometry(a, b).rotateX(-Math.PI / 2).translate(x, 0, z), mats.line);
    bar(w, 0.4, 0, -d / 2); bar(w, 0.4, 0, d / 2); bar(0.4, d, -w / 2, 0); bar(0.4, d, w / 2, 0); bar(0.4, d, 0, 0);
    add(lines, new THREE.RingGeometry(6, 6.4, 48).rotateX(-Math.PI / 2), mats.line);
    lines.position.set(centre.x, 0.06, -centre.y);
    lines.rotation.y = -THREE.MathUtils.degToRad(13.4);
    scene.add(lines);
  }
  const blocks = add(scene, mergeGeometries(BLOCKS.map(b => raise(shapeOf(b.points.map(ground)), b.height))), mats.block, true);

  // The two buildings
  /** A copy of a map colour that can fade on its own. */
  const copies: [ColorName, THREE.MeshLambertMaterial][] = [];
  const fading = (name: ColorName) => { const m = mats[name].clone(); m.transparent = true; copies.push([name, m]); return m; };
  const picks: THREE.Mesh[] = [];
  const unitMeshes = new Map<string, THREE.Mesh<THREE.BufferGeometry, THREE.MeshLambertMaterial>>();
  const anchors = new Map<string, THREE.Vector3>();
  const names: { mesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>; text: string }[] = [];
  const buildings = new Map(PLACES.map(id => {
    const { anchor, at, turn, floors } = BUILDINGS[id], { floors: plans, stairs } = PLANS[id];
    const local = (flat: number[]) => pairs(flat).map(p => p.set(p.x - anchor[0], p.y - anchor[1]));
    const group = new THREE.Group(), spot = ground(at);
    group.position.set(spot.x, 0, -spot.y);
    group.rotation.y = -THREE.MathUtils.degToRad(turn);
    scene.add(group);
    group.updateMatrixWorld();
    const outlines = Array.from({ length: floors }, (_, i) => local(plans[Math.min(i, plans.length - 1)].floor));
    const solids = (list: number[][][], height: number) => mergeGeometries(list.map(([ring, ...holes]) => raise(shapeOf(local(ring), holes.map(local)), height)));

    const levels = outlines.map((outline, i) => {
      // Outside: a body and a slab
      const shell = new THREE.Group(), shellMats = [fading('body'), fading('slab')];
      for (const mesh of [add(shell, raise(shapeOf(outline), FLOOR - 0.4), shellMats[0], true), add(shell, raise(shapeOf(outline), 0.38, FLOOR - 0.4, 0.45), shellMats[1], true)]) {
        mesh.userData.id = id;
        picks.push(mesh);
      }
      // Inside: the floor, open above the stairs that come up from below, and the plan if we have one
      const [floorMat, wallMat, glassMat, stairMat] = [fading('floor'), fading('wall'), fading('glass'), fading('stair')];
      const deck = new THREE.Group(), inside = new THREE.Group(), upstairs = new THREE.Group();
      const wells = stairs.filter(s => s.from.includes(i)).map(({ x, y, w, d }) => local([x - w / 2, y - d / 2, x + w / 2, y - d / 2, x + w / 2, y + d / 2, x - w / 2, y + d / 2]));
      add(deck, raise(shapeOf(outline, wells), 0.2, 0, i ? 0.02 : 0.25), floorMat, i > 0);
      inside.position.y = upstairs.position.y = 0.2;
      deck.add(inside, upstairs);
      group.add(shell, deck);
      for (const s of stairs) if (s.from.includes(i + 1) && i + 1 < floors) add(upstairs, steps(s).translate(s.x - anchor[0], 0, -(s.y - anchor[1])), stairMat, true);

      const plan = plans[i], labels: THREE.MeshBasicMaterial[] = [], solid = [floorMat, wallMat, stairMat];
      if (plan) {
        add(inside, solids([...plan.walls, ...plan.columns], WALL), wallMat, true);
        add(inside, solids(plan.glass, WALL * 0.6), glassMat);
        for (const u of plan.units) {
          const x = u.x - anchor[0], z = -(u.y - anchor[1]);
          const mesh = new THREE.Mesh(new THREE.BoxGeometry(u.w + 0.1, 1.2, u.d + 0.1), new THREE.MeshLambertMaterial({ transparent: true }));
          solid.push(mesh.material);
          mesh.position.set(x, 1.3, z);
          mesh.castShadow = true;
          Object.assign(mesh.userData, { id: u.id, place: id, floor: i + 1 });
          inside.add(mesh);
          picks.push(mesh);
          unitMeshes.set(u.id, mesh);
          anchors.set(u.id, group.localToWorld(new THREE.Vector3(x, i * FLOOR + 2.2, z)));
        }
        for (const r of plan.rooms) {
          const mesh = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 1.31).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: write(r.name), transparent: true, depthTest: false }));
          mesh.renderOrder = 1; // never hidden by a wall
          mesh.position.set(r.x - anchor[0], 0.03, -(r.y - anchor[1]));
          inside.add(mesh);
          names.push({ mesh, text: r.name });
          labels.push(mesh.material);
        }
      }
      return { shell, shellMats, deck, inside, upstairs, labels, solid, glass: glassMat, planned: !!plan };
    });

    const box = new THREE.Box2().setFromPoints(outlines.flat()), centre = box.getCenter(new THREE.Vector2());
    /** The corners of the box around the building between two heights. */
    const corners = (low: number, top: number) => [box.min.x, box.max.x].flatMap(x => [box.min.y, box.max.y].flatMap(y => [low, top].map(h => group.localToWorld(new THREE.Vector3(x, h, -y)))));
    anchors.set(id, group.localToWorld(new THREE.Vector3(centre.x, floors * FLOOR + 0.5, -centre.y)));
    return [id, { group, levels, corners, floors }] as const;
  }));

  /** A room name on the floor. White letters, tinted by the material. */
  function write(text: string) {
    const c = document.createElement('canvas');
    c.width = 512; c.height = 160;
    const ctx = c.getContext('2d')!;
    ctx.font = '600 104px "Atkinson Hyperlegible Next Variable", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#fff';
    ctx.fillText(text, 256, 84);
    const texture = new THREE.CanvasTexture(c);
    texture.anisotropy = 8;
    return texture;
  }

  let place = first.place, floor = first.floor, status = first.status, hovered: string | null = null, named = true;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  const paint = () => {
    const style = getComputedStyle(host), color = (name: string) => style.getPropertyValue(name).trim();
    for (const c of COLORS) mats[c].color.set(color(`--map-${c}`));
    copies.forEach(([name, m]) => m.color.copy(mats[name].color));
    names.forEach(n => n.mesh.material.color.copy(mats.name.color));
    unitMeshes.forEach((mesh, id) => { mesh.material.color.set(color(`--${status[id] ?? 'offline'}`)); mesh.scale.setScalar(id === hovered ? 1.35 : 1); });
    buildings.forEach((b, id) => b.levels.forEach(l => l.shellMats.forEach(m => m.emissive.setScalar(id === hovered ? 0.16 : 0))));
  };

  // Camera
  const controls = new OrbitControls(camera, canvas);
  Object.assign(controls, { minPolarAngle: 0.15, maxPolarAngle: 1.3, enableDamping: false, zoomToCursor: true, screenSpacePanning: false,
    mouseButtons: { LEFT: THREE.MOUSE.PAN, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE }, touches: { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_ROTATE } });
  const tall = () => camera.aspect < 0.8;
  /** Where the camera stands so that the whole place is in view. Tall screens look along the buildings, so these stand upright. */
  const seat = (to: Place) => {
    const ground = to === 'campus' ? 0 : (floor - 1) * FLOOR;
    const points = to === 'campus' ? [...buildings.values()].flatMap(b => b.corners(0, b.floors * FLOOR + 4)) : buildings.get(to)!.corners(ground, ground + 4);
    const target = new THREE.Box3().setFromPoints(points).getCenter(new THREE.Vector3()).setY(ground);
    const turn = (to === 'campus' && !tall() ? 0 : buildings.get(to === 'campus' ? 'sbm' : to)!.group.rotation.y) - (tall() ? Math.PI / 2 : 0);
    const lift = to === 'campus' ? (tall() ? 0.95 : 0.8) : 1;
    const way = new THREE.Vector3(Math.sin(turn) * Math.cos(lift), Math.sin(lift), Math.cos(turn) * Math.cos(lift));
    const probe = camera.clone();
    let far = 20;
    for (; far < 600; far *= 1.03) {
      probe.position.copy(target).addScaledVector(way, far);
      probe.lookAt(target);
      probe.updateMatrixWorld();
      if (points.every(p => { const q = p.clone().project(probe); return Math.abs(q.x) < 0.93 && Math.abs(q.y) < 0.86; })) break;
    }
    return { position: probe.position, target, far, turn };
  };

  let from = { position: new THREE.Vector3(), target: new THREE.Vector3() }, goal = seat(place), time = 1, seconds = SECONDS, frame = 0, last = 0;
  // Per building: how far it is opened, how far its walls stand up, and the floor on top (between two floors while moving).
  type State = [open: number, walls: number, floor: number];
  const ends = (id: BuildingId): State => [place === 'campus' ? 0 : 1, Number(place === id), place === id ? floor : 1];
  const states = new Map(PLACES.map(id => [id, ends(id)])), starts = new Map(states);

  const pose = (t: number) => {
    const k = smooth(t);
    camera.position.lerpVectors(from.position, goal.position, k);
    controls.target.lerpVectors(from.target, goal.target, k);
    camera.lookAt(controls.target);
    buildings.forEach((b, id) => {
      const start = starts.get(id)!, end = ends(id), state = start.map((v, i) => v + (end[i] - v) * k) as State;
      states.set(id, state);
      const [open, walls, top] = state;
      b.levels.forEach((l, i) => {
        // `here`: this floor has arrived. `covered`: the floor above it has.
        const base = i * FLOOR, here = part(top - i), covered = part(top - 1 - i);
        const gone = open * (l.planned ? 1 : 1 - covered); // a floor without a plan stays a plain block under the ones above
        l.shell.position.y = base + gone * (6 + i * 5);
        l.shell.visible = gone < 0.99;
        l.shellMats.forEach(m => { m.opacity = 1 - gone; });
        l.deck.visible = here > 0.01 && (i === 0 || open > 0.01);
        l.deck.position.y = base + (1 - here) * 11;
        const seen = part(here * 3); // solid early, so that it is seen coming down
        l.solid.forEach(m => { m.opacity = seen; });
        l.glass.opacity = 0.55 * seen;
        l.labels.forEach(m => { m.opacity = seen * walls * part(1 - covered * 3); });
        l.inside.visible = l.upstairs.visible = walls > 0.01;
        // The walls are cut low to look inside; under another floor they reach up to it.
        l.inside.scale.y = Math.max(0.01, walls * (1 + covered * ((FLOOR - 0.2) / WALL - 1)));
        l.upstairs.scale.y = Math.max(0.01, walls);
      });
    });
    mats.block.opacity = fade + ((place === 'campus' ? 1 : 0) - fade) * k;
    blocks.visible = mats.block.opacity > 0.01;
    renderer.shadowMap.needsUpdate = true;
  };
  let fade = place === 'campus' ? 1 : 0;

  /** Puts the labels beside their places, each in the first free spot. */
  const label = () => {
    const w = host.clientWidth, h = host.clientHeight, taken = [[w - 64, 0, w, 116]]; // the corner buttons
    const shown: { el: HTMLElement; x: number; y: number }[] = [];
    host.querySelectorAll<HTMLElement>('[data-at]').forEach(el => {
      const p = anchors.get(el.dataset.at!)?.clone().project(camera);
      const on = !!p && el.dataset.in === place && time > 0.7 && Math.abs(p.x) < 1.02 && Math.abs(p.y) < 1.02;
      el.dataset.on = String(on);
      if (on && (named || place === 'campus' || el.dataset.show === 'true')) shown.push({ el, x: (p!.x + 1) / 2 * w, y: (1 - p!.y) / 2 * h });
    });
    // On a tall screen a building stands upright, so its labels go to the left of it; otherwise they go above.
    const beside = tall() && place !== 'campus';
    let path = '';
    for (const { el, x, y } of shown.sort((a, b) => b.y - a.y || a.x - b.x)) {
      const dx = el.offsetWidth / 2 + 3, dy = el.offsetHeight / 2 + 3;
      const spots: Point[] = [];
      if (beside) for (let d = 0; d <= 72; d += 6) spots.push([x - dx - 14, y - d], [x - dx - 14, y + d]);
      for (let d = 12; d <= 200; d += 6) { spots.push([x, y - dy - d]); if (beside) spots.push([x, y + dy + d]); }
      const inside = ([cx, cy]: Point): Point => [Math.min(w - dx, Math.max(dx, cx)), Math.min(h - dy, Math.max(dy, cy))];
      const free = ([cx, cy]: Point) => !taken.some(([l, t, r, b]) => cx + dx > l && cx - dx < r && cy + dy > t && cy - dy < b);
      const [cx, cy] = spots.find(s => inside(s)[0] === s[0] && inside(s)[1] === s[1] && free(s)) ?? spots.map(inside).find(free) ?? inside(spots[0]);
      taken.push([cx - dx, cy - dy, cx + dx, cy + dy]);
      el.style.transform = `translate(${cx.toFixed(1)}px, ${cy.toFixed(1)}px) translate(-50%, -50%)`;
      path += `M${cx.toFixed(1)} ${cy.toFixed(1)}L${x.toFixed(1)} ${y.toFixed(1)}`;
    }
    stems.setAttribute('d', path);
  };
  const draw = () => { renderer.render(scene, camera); label(); };
  const loop = (now: number) => {
    frame = 0;
    if (time < 1) {
      time = Math.min(1, time + Math.min((now - last) / 1000, 0.25) / seconds);
      last = now;
      pose(time);
      if (time >= 1) settle();
    }
    draw();
    if (time < 1) ask();
  };
  const ask = () => { if (!frame) frame = requestAnimationFrame(loop); };
  const settle = () => {
    Object.assign(controls, { enabled: true, minDistance: goal.far * 0.2, maxDistance: goal.far * 1.4 });
    fade = place === 'campus' ? 1 : 0;
  };
  const turnNames = () => names.forEach(({ mesh }) => { mesh.rotation.y = tall() ? -Math.PI / 2 : 0; });

  const fly = (instantly: boolean) => {
    from = { position: camera.position.clone(), target: controls.target.clone() };
    fade = mats.block.opacity;
    states.forEach((state, id) => starts.set(id, state));
    const step = place !== 'campus' && states.get(place)![0] === 1 && states.get(place)![1] === 1;
    seconds = step ? STEP_SECONDS : SECONDS;
    goal = seat(place);
    controls.enabled = false;
    last = performance.now();
    time = instantly || calm.matches ? 1 : 0;
    if (time === 1) { pose(1); settle(); }
    ask();
  };
  const low = new THREE.Vector3(-80, 0, -65), high = new THREE.Vector3(80, 20, 65), kept = new THREE.Vector3();
  controls.addEventListener('change', () => { // The campus cannot be dragged out of sight.
    kept.copy(controls.target).clamp(low, high).sub(controls.target);
    if (kept.lengthSq() > 1e-6 && time >= 1) { controls.target.add(kept); camera.position.add(kept); }
    ask();
  });

  const resize = new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = host;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    turnNames();
    fly(true);
    draw(); // at once: resizing clears the canvas
  });
  resize.observe(host);
  const theme = new MutationObserver(() => { paint(); ask(); });
  theme.observe(document.documentElement, { attributeFilter: ['data-theme'] });
  document.fonts.ready.then(() => { // the names were drawn before the font arrived
    for (const { mesh: { material: m }, text } of names) {
      m.map?.dispose();
      m.map = write(text);
    }
    ask();
  });

  // Pointer: a click is a press that hardly moved.
  const off = new AbortController(), { signal } = off, ray = new THREE.Raycaster();
  const hit = (e: PointerEvent) => {
    const r = canvas.getBoundingClientRect();
    ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera);
    const can = picks.filter(m => (place === 'campus' ? m.userData.id in BUILDINGS : m.userData.place === place && m.userData.floor === floor));
    return (ray.intersectObjects(can, false)[0]?.object.userData.id as string | undefined) ?? null;
  };
  let down: [number, number] | null = null;
  canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; }, { signal });
  canvas.addEventListener('pointermove', e => {
    if (e.buttons || time < 1) return;
    const id = hit(e);
    canvas.style.cursor = id ? 'pointer' : 'grab';
    if (id !== hovered) onHover(id);
  }, { signal });
  canvas.addEventListener('pointerleave', () => onHover(null), { signal });
  canvas.addEventListener('pointerup', e => {
    const still = down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 6;
    down = null;
    const id = still && time >= 1 ? hit(e) : null;
    if (id) onPick(id);
  }, { signal });

  paint();
  return {
    show(next, level) {
      place = next;
      floor = level;
      hovered = null;
      paint();
      fly(false);
    },
    setStatus(of) { status = of; paint(); ask(); },
    hover(id) { hovered = id; paint(); ask(); },
    names(on) { named = on; ask(); },
    dispose() {
      cancelAnimationFrame(frame);
      off.abort();
      resize.disconnect();
      theme.disconnect();
      controls.dispose();
      scene.traverse(o => {
        if (!(o instanceof THREE.Mesh)) return;
        o.geometry.dispose();
        (o.material as THREE.MeshBasicMaterial).map?.dispose();
        o.material.dispose();
      });
      sun.dispose();
      renderer.dispose();
      canvas.remove();
      lines.remove();
    },
  };
}

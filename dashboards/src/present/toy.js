// Illustrations of how each model works, on made-up 2D points. They are not the trained models.
const win = 0, spot = () => ODD, marks = () => '', near2 = () => 0;
let seed = 7;
const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
const cloud = (cx, cy, sx, sy, n) => Array.from({ length: n }, () => { const r = Math.sqrt(-2 * Math.log(rnd())), a = 2 * Math.PI * rnd(); return [cx + sx * r * Math.cos(a), cy + sy * r * Math.sin(a)]; });
const HEALTHY = [...cloud(340, 195, 48, 34, 30), ...cloud(540, 150, 44, 30, 24)];
const ODD = [770, 60];
const dot = ([x, y], r = 6, fill = 'var(--deep)') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const say = (x, y, text) => `<text x="${x}" y="${y}">${text}</text>`;
function cuts(target, salt) {
  seed = 100 + salt * 37;
  let box = [40, 20, 860, 310], left = [...HEALTHY, ...(HEALTHY.includes(target) ? [] : [target])]; const lines = [], path = [];
  while (left.length > 1 && lines.length < 16) {
    const axis = rnd() < .5 ? 0 : 1, v = left.map(p => p[axis]), at_ = Math.min(...v) + rnd() * (Math.max(...v) - Math.min(...v)), low = target[axis] < at_;
    lines.push(axis ? [box[0], at_, box[2], at_] : [at_, box[1], at_, box[3]]);
    box[axis + (low ? 2 : 0)] = at_;
    path.push({ axis, low });
    left = left.filter(p => (p[axis] < at_) === low);
  }
  return { lines, path };
}
/* The same cuts as one tree: each cut is a split, the followed point goes left (below the cut) or right (above). */
function tree(path, n, title = true) {
  const small = (x, y, text) => `<text x="${x}" y="${y}" text-anchor="middle" style="font-size:12px">${text}</text>`;
  const link = (x, y, u, v, on) => `<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${on ? 'var(--test)' : 'var(--line)'}" stroke-width="${on ? 3 : 2}"/>`;
  const node = (x, y, axis) => `<circle cx="${x}" cy="${y}" r="8" fill="var(--frost)" stroke="var(--deep)" stroke-width="1.5"/>` + small(x, y + 4, axis ? 'B' : 'A');
  let x = 705, y = 36, links = '', nodes = '';
  path.slice(0, n).forEach(({ axis, low }) => {
    const next = Math.max(560, Math.min(850, x + (low ? -30 : 30))), other = next + (low ? 60 : -60);
    links += link(x, y, next, y + 17, true) + link(x, y, other, y + 17, false);
    nodes += dot([other, y + 17], 4, 'var(--line)') + node(x, y, axis);
    x = next; y += 17;
  });
  return (title ? small(705, 16, 'One tree: left = below the cut, right = above') : '') + links + nodes + dot([x, y], 8, 'var(--test)');
}
/* One tree, then the camera moves back to a forest, then the path lengths are averaged. 17 s for each point. */
const FOREST = 170, TREES = 12;
function forest(target, c, t, odd) {
  const paths = Array.from({ length: TREES }, (_, i) => cuts(target, c % 6 + i * 7).path);
  const k = Math.min(1, (t - 70) / 22), e = k * k * (3 - 2 * k), deepest = Math.max(...paths.map(p => p.length)), size = Math.min(.9, 100 / (17 * deepest)); /* as large as the longest tree allows */
  const slot = i => [75 + (i % 6) * 150, i < 6 ? 34 : 172];
  const trees = paths.map((path, i) => {
    const [cx, top] = slot(i), to = [cx - 705 * size, top - 36 * size];
    /* the first tree is the one just built: it shrinks into its place while the others fade in */
    const move = i ? `translate(${to[0]} ${to[1]}) scale(${size})` : `translate(${to[0] * e} ${to[1] * e}) scale(${1 - (1 - size) * e})`;
    return `<g transform="${move}" opacity="${i ? e : 1}">${tree(path, path.length, false)}</g>`;
  }).join('');
  const counted = t < 100 ? 0 : Math.min(TREES, Math.floor((t - 100) / 2) + 1);
  const lengths = paths.slice(0, counted).map((path, i) => `<text x="${slot(i)[0]}" y="${slot(i)[1] + 17 * path.length * size + 24}" text-anchor="middle">${path.length} cuts</text>`).join('');
  const mean = (paths.reduce((sum, p) => sum + p.length, 0) / TREES).toFixed(1);
  const result = t < 126 ? '' : `<text x="450" y="318" text-anchor="middle" style="font-weight:700">Average path length: ${mean} cuts — ${odd ? 'short, so a high anomaly score' : 'long, so a low anomaly score'}</text>`;
  return say(30, 18, t < 100 ? 'Zooming out: a forest, each tree with its own random cuts' : 'Each tree gives a path length; the forest averages them') + trees + lengths + result;
}
/* One-Class SVM in 3D: healthy points in the middle, unusual ones around them. Height = 1 - RBF similarity to the
   healthy points, so healthy points sit low and a flat plane can be laid between the two groups. */
const RBF = 170, TALL = 110;
const MIDDLE = (() => { seed = 41; return cloud(0, 0, 17, 17, 90).filter(([x, y]) => Math.hypot(x, y) < 42); })();
const AROUND = (() => { seed = 97; return Array.from({ length: 9 }, (_, i) => { const a = i * 2.39996 + rnd() * .4, r = 82 + rnd() * 60; return [r * Math.cos(a), r * Math.sin(a)]; }); })();
const similar = (x, y) => MIDDLE.reduce((sum, [a, b]) => sum + Math.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * 55 ** 2)), 0);
const PEAK = Math.max(similar(0, 0), ...MIDDLE.map(([x, y]) => similar(x, y)));
const height = (x, y) => TALL * (1 - Math.min(1, similar(x, y) / PEAK));
const CUT = MIDDLE.map(([x, y]) => height(x, y)).sort((a, b) => b - a)[3] + 1; /* about 5% of healthy stay above */
/* Where the plane's height is met, going outwards in every direction. */
const RING = Array.from({ length: 73 }, (_, i) => {
  const a = i / 72 * 2 * Math.PI; let low = 0, high = 200;
  for (let n = 0; n < 20; n++) { const r = (low + high) / 2; height(r * Math.cos(a), r * Math.sin(a)) < CUT ? low = r : high = r; }
  return [low * Math.cos(a), low * Math.sin(a)];
});
const smooth = v => { const k = Math.max(0, Math.min(1, v)); return k * k * (3 - 2 * k); };
/* A camera that starts straight above (tilt 0: an ordinary 2D plot) and swings down to look from the side. */
function camera(tilt, turn) {
  const pitch = 1.27 * tilt, size = 1.04 + .66 * tilt, mid = 175 + 50 * tilt;
  return (x, y, z) => {
    const u = x * Math.cos(turn) - y * Math.sin(turn), v = x * Math.sin(turn) + y * Math.cos(turn);
    const depth = v * Math.sin(pitch) + z * Math.cos(pitch), persp = 2200 / (2200 - depth * size * tilt);
    return [450 + u * size * persp, mid + (v * Math.cos(pitch) - z * Math.sin(pitch)) * size * persp, size * persp, depth];
  };
}
function lifted(t) {
  const u = t % RBF, home = smooth((u - 132) / 22);
  const tilt = smooth((u - 36) / 34) * (1 - home), rise = smooth((u - 30) / 36) * (1 - home);
  const turn = (-.55 * smooth((u - 36) / 34) + 1.1 * smooth((u - 82) / 50)) * (1 - home);
  const at = camera(tilt, turn), line = (p, q, width, stroke, extra = '') => `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="${stroke}" stroke-width="${width}" ${extra}/>`;
  const shape = (points, extra) => `<polygon points="${points.map(p => `${p[0]},${p[1]}`).join(' ')}" ${extra}/>`;
  const balls = list => list.map(([p, fill]) => `<circle cx="${p[0]}" cy="${p[1]}" r="${4.4 * p[2]}" fill="${fill}"/><circle cx="${p[0] - 1.5 * p[2]}" cy="${p[1] - 1.5 * p[2]}" r="${1.3 * p[2]}" fill="#fff" opacity=".55"/>`).join('');
  const all = [...MIDDLE.map(([x, y]) => [x, y, 'var(--deep)']), ...AROUND.map(([x, y]) => [x, y, 'var(--test)'])]
    .map(([x, y, fill]) => { const z = height(x, y); return { fill, over: z > CUT, p: at(x, y, z * rise) }; }).sort((a, b) => a.p[3] - b.p[3]);
  const corner = 135, floor = tilt > .02 ? shape([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => at(i * corner, j * corner, 0)), `fill="none" stroke="var(--line)" stroke-width="1.5" opacity="${tilt}"`) : '';
  /* the plane comes down from above and stops between the two groups */
  const drop = smooth((u - 80) / 22), seen = smooth((u - 80) / 8) * (1 - smooth((u - 146) / 10)), z = CUT + 80 * (1 - drop);
  const plane = seen > 0 ? shape([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => at(i * corner, j * corner, z)), `fill="var(--frost)" fill-opacity="${.72 * seen}" stroke="var(--ink)" stroke-opacity="${seen}" stroke-width="2"`) : '';
  const ring = drop >= 1 ? `<polyline points="${RING.map(([x, y]) => at(x, y, CUT * rise)).map(p => `${p[0]},${p[1]}`).join(' ')}" fill="none" stroke="var(--ink)" stroke-width="${2 + home}" stroke-dasharray="7 5"/>` : '';
  const arrow = tilt > .5 ? line([70, 250], [70, 90], 3, 'var(--ink)') + '<path d="M62 100L70 84L78 100Z" fill="var(--ink)"/><text x="70" y="72" text-anchor="middle">height</text>' : '';
  /* before the lift: a straight line that always leaves unusual points on both sides */
  const tryLine = u < 30 ? line(at(-200, 95 - 190 * smooth(u / 28), 0), at(200, -40 - 40 * smooth(u / 28), 0), 3, 'var(--ink)') : '';
  const painted = drop > 0 ? balls(all.filter(b => !b.over || z > CUT + 20).map(b => [b.p, b.fill])) + plane + ring + balls(all.filter(b => b.over && z <= CUT + 20).map(b => [b.p, b.fill]))
    : balls(all.map(b => [b.p, b.fill]));
  const [title, under] = u < 30 ? ['1. A straight line in 2D', 'No straight line can keep the healthy middle on one side and every unusual point on the other.']
    : u < 80 ? ['2. The RBF kernel lifts each point', 'Height = how far the point is from the healthy ones. Healthy points stay low.']
    : u < 132 ? ['3. A flat plane separates them', 'In 3D the boundary is flat: unusual points above it, healthy points below.']
    : ['4. Seen from above again', 'The flat plane is a closed curve around the healthy points.'];
  return floor + tryLine + painted + arrow + say(30, 22, title) + say(40, 340, under);
}
function network(mode, t) {
  const cycle = Math.floor(t / 40), w = win, odd = near2(spot(win)) > 6, stage = Math.floor((t % 40) / 6), layers = [8, 5, 3, 5, 8];
  const at_ = (l, i) => [70 + l * 125, 165 + (i - (layers[l] - 1) / 2) * 34];
  const links = layers.slice(1).map((n, l) => Array.from({ length: layers[l] }, (_, i) => Array.from({ length: n }, (_, j) => `<line x1="${at_(l, i)[0]}" y1="${at_(l, i)[1]}" x2="${at_(l + 1, j)[0]}" y2="${at_(l + 1, j)[1]}" stroke="${stage === l + 1 ? 'var(--deep)' : 'var(--line)'}" stroke-width="${stage === l + 1 ? 2 : 1}"/>`).join('')).join('')).join('');
  const nodes = layers.map((n, l) => Array.from({ length: n }, (_, i) => dot(at_(l, i), 11, stage === l ? 'var(--test)' : 'var(--deep)')).join('')).join('');
  const miss = mode === 'score' ? Math.min(60, 4 + near2(spot(w)) * 4) : Math.max(6, 50 - (cycle % 6) * 9);
  seed = 500 + (mode === 'score' ? w : 0);
  const bars = Array.from({ length: 8 }, (_, i) => { const v = 40 + rnd() * 150, r = v + (rnd() - .5) * 2 * miss, y = 40 + i * 32; return `<rect x="660" y="${y}" width="${v}" height="11" rx="5" fill="var(--deep)"/>` + (stage >= 4 ? `<rect x="660" y="${y + 13}" width="${Math.max(8, r)}" height="11" rx="5" fill="var(--test)"/>` : ''); }).join('');
  return links + nodes + bars + say(660, 24, 'Input and redraw') + say(40, 334, mode === 'score' ? `Window W${w + 1}: squeeze, redraw, ${stage >= 4 ? (odd ? 'large error' : 'small error') : 'compare'}` : 'Training: with each pass the redraw gets closer');
}
/* The autoencoder: the whole network, a zoom into one neuron, then the loss that training makes smaller. */
const AE = 270;
function neuron(u) {
  const inputs = [[130, 80, 7], [130, 165, 2], [130, 250, 4]], k = ((u - 80) % 24) / 24;
  const text = (x, y, words) => `<text x="${x}" y="${y}" text-anchor="middle">${words}</text>`;
  const wire = (x, y, v, w, width) => `<line x1="${x}" y1="${y}" x2="${v}" y2="${w}" stroke="var(--deep)" stroke-width="${width}"/>`;
  const pulse = (x, y, v, w) => dot([x + (v - x) * k, y + (w - y) * k], 7, 'var(--test)');
  const stage = u < 105 ? 0 : u < 128 ? 1 : u < 152 ? 2 : 3;
  const lines = inputs.map(([x, y, width], i) => wire(x, y, 390, 165, width) + dot([x, y], 20) + text(x - 52, y + 6, 'x' + '₁₂₃'[i]) + text((x + 390) / 2, (y + 165) / 2 + [-20, -10, 28][i], 'w' + '₁₂₃'[i])).join('');
  const moving = stage === 0 ? inputs.map(([x, y]) => pulse(x, y, 390, 165)).join('') : stage === 2 ? pulse(450, 165, 530, 165) : stage === 3 ? pulse(650, 165, 770, 165) : '';
  const sum = `<circle cx="420" cy="165" r="34" fill="var(--frost)" stroke="var(--ink)" stroke-width="${stage === 1 ? 6 : 2}"/>` + text(420, 174, '<tspan style="font-size:28px">Σ</tspan>') + text(420, 232, 'sum + bias');
  /* the ReLU function itself: flat at 0 for a negative z, then z unchanged */
  const relu = `<rect x="530" y="92" width="130" height="140" rx="10" fill="var(--panel)" stroke="var(--ink)" stroke-width="${stage === 2 ? 6 : 2}"/>` +
    '<path d="M540 190H650M595 222V102" stroke="var(--line)" stroke-width="2"/><path d="M542 190H595L645 112" fill="none" stroke="var(--test)" stroke-width="5"/>' +
    text(645, 210, 'z') + text(580, 114, 'a') + text(595, 252, 'ReLU(z) = max(0, z)');
  /* the whole node in two lines; the line of the step being shown is the heavy one */
  const equation = (y, on, words) => `<text x="390" y="${y}" text-anchor="middle" style="font-size:24px;font-weight:${on ? 700 : 400}">${words}</text>`;
  const maths = equation(286, stage < 2, 'z = w₁x₁ + w₂x₂ + w₃x₃ + b') + equation(314, stage >= 2, 'a = ReLU(z) = max(0, z)');
  const says = ['Each input is multiplied by its own weight. A thicker line is a larger weight.', 'The neuron adds the results, plus a bias of its own.',
    'ReLU: a negative sum becomes 0, a positive sum passes through.', 'The output is passed to the neurons of the next layer.'];
  return say(30, 22, 'One neuron (perceptron) up close') + lines + wire(454, 165, 530, 165, 4) + wire(650, 165, 770, 165, 4) + sum + relu + dot([790, 165], 22) + text(790, 232, 'output a') + moving + maths + say(40, 340, says[stage]);
}
function loss(u) {
  const value = [150, 90, 190, 120, 60, 170, 100, 140], off = [70, -45, -80, 55, 40, -60, 75, -50];
  const trained = smooth((u - 200) / 48), miss = p => off.map(o => o * (1 - .88 * p)), mean = p => miss(p).reduce((a, m) => a + m * m, 0) / off.length;
  const bars = value.map((v, i) => {
    const y = 40 + i * 33, r = v + miss(trained)[i];
    return `<rect x="90" y="${y}" width="${v}" height="11" rx="4" fill="var(--deep)"/><rect x="90" y="${y + 13}" width="${r}" height="11" rx="4" fill="var(--test)"/>` +
      `<rect x="${90 + Math.min(v, r)}" y="${y - 2}" width="${Math.abs(r - v)}" height="28" fill="none" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"/>`;
  }).join('');
  const x = p => 520 + 320 * p, y = p => 250 - 180 * mean(p) / mean(0);
  const curve = Array.from({ length: 41 }, (_, i) => i / 40 * trained).map((p, i) => `${i ? 'L' : 'M'}${x(p)} ${y(p)}`).join('');
  const chart = `<path d="M520 55V250H850" fill="none" stroke="var(--ink)" stroke-width="2"/><path d="${curve}" fill="none" stroke="var(--test)" stroke-width="4"/>` +
    dot([x(trained), y(trained)], 8, 'var(--test)') + say(528, 62, 'loss') + say(700, 274, 'training passes');
  const [title, under] = u < 200 ? ['Loss: how far is the redraw from the input?', 'Loss = the average of (input − redraw)² over the features. Dashed boxes are the gaps.']
    : u < 252 ? ['Training: the weights are nudged to lower the loss', 'Each pass moves every weight a little in the direction that shrinks the gaps.']
    : ['After training, the same error is the anomaly score', 'Healthy window: redrawn well, small score. Unusual window: redrawn badly, large score.'];
  return say(30, 22, title) + say(90, 318, 'input (top bar) and redraw (bottom bar)') + bars + chart + say(40, 340, under);
}
function autoencoder(mode, t) {
  const u = t % AE;
  if (u < 60) return network(mode, u);
  if (u < 80) { /* the camera moves into one neuron of the second layer while the rest fades */
    const k = smooth((u - 60) / 18);
    return `<g transform="translate(${195 + 225 * k} 165) scale(${1 + 5 * k}) translate(-195 -165)" opacity="${1 - k}">${network(mode, 59)}</g>` +
      `<circle cx="${195 + 225 * k}" cy="165" r="${11 + 23 * k}" fill="var(--frost)" stroke="var(--ink)" stroke-width="3"/>` + say(30, 22, 'Zooming into one neuron');
  }
  return u < 165 ? neuron(u) : loss(u);
}
const ANIM = [
  (mode, t) => { /* Isolation Forest */
    const c = Math.floor(t / FOREST), u = t % FOREST, w = win, target = mode === 'score' ? spot(w) : c % 2 ? HEALTHY[3] : ODD;
    const { lines, path } = cuts(target, c % 6), n = Math.min(lines.length, 1 + Math.floor(Math.min(u, 69) / Math.max(3, Math.floor(50 / lines.length)))); /* few cuts are drawn more slowly */
    const name = mode === 'score' ? 'Window W' + (w + 1) : c % 2 ? 'A typical point' : 'An odd point';
    if (u >= 70) return forest(target, c, u, target === ODD) + say(40, 340, name);
    return `<g transform="translate(0 70) scale(.56)">` + HEALTHY.map(p => dot(p, 9)).join('') + lines.slice(0, n).map(l => `<line x1="${l[0]}" y1="${l[1]}" x2="${l[2]}" y2="${l[3]}" stroke="var(--ink)" stroke-width="3"/>`).join('') + dot(target, 16, 'var(--test)') + '</g>' +
      say(30, 58, 'Feature A across, feature B down') + tree(path, n) +
      (mode === 'score' ? say(target[0] * .56 + 14, target[1] * .56 + 75, 'W' + (w + 1)) : '') +
      say(40, 334, `${mode === 'score' ? 'Window W' + (w + 1) : c % 2 ? 'A typical point' : 'An odd point'}: ${n} random cuts${n === lines.length ? ', now alone. Fewer cuts means more unusual.' : ''}`);
  },
  (mode, t) => lifted(t), /* One-Class SVM */
  (mode, t) => { /* GMM */
    const step = mode === 'score' ? GMM.length - 1 : Math.min(GMM.length - 1, Math.floor((t % 90) / 6));
    const rings = GMM[step].map(({ m, a, b, c }) => {
      const mid = (a + c) / 2, d = Math.hypot((a - c) / 2, b), angle = .5 * Math.atan2(2 * b, a - c) * 180 / Math.PI;
      return [1, 2].map(k => `<ellipse cx="${m[0]}" cy="${m[1]}" rx="${k * Math.sqrt(mid + d)}" ry="${k * Math.sqrt(Math.max(1, mid - d))}" transform="rotate(${angle} ${m[0]} ${m[1]})" fill="var(--frost)" fill-opacity=".25" stroke="var(--deep)" stroke-width="3"/>`).join('');
    }).join('');
    const out_ = ([x, y]) => GMM[step].every(({ m, a, b, c }) => { const dx = x - m[0], dy = y - m[1], det = a * c - b * b; return (c * dx * dx - 2 * b * dx * dy + a * dy * dy) / det > 6; });
    return rings + HEALTHY.map(p => dot(p)).join('') + (mode === 'score' ? marks(out_) + say(40, 334, 'Each window: how likely under the clusters') : say(40, 334, 'The clusters move until they fit the healthy points'));
  },
  (mode, t) => autoencoder(mode, t), /* Autoencoder */
];
/* The clusters are fitted here by real EM steps, from a poor start. */
const GMM = (() => {
  let parts = [[220, 90], [700, 270]].map(m => ({ m, a: 4000, b: 0, c: 4000, w: .5 }));
  const steps = [parts];
  for (let it = 0; it < 12; it++) {
    const share = HEALTHY.map(([x, y]) => { const p = parts.map(({ m, a, b, c, w }) => { const dx = x - m[0], dy = y - m[1], det = a * c - b * b; return w * Math.exp(-(c * dx * dx - 2 * b * dx * dy + a * dy * dy) / det / 2) / Math.sqrt(det) + 1e-12; }); return p.map(v => v / (p[0] + p[1])); });
    parts = [0, 1].map(k => {
      const n = share.reduce((s, r) => s + r[k], 0), m = [0, 1].map(d => HEALTHY.reduce((s, p, i) => s + share[i][k] * p[d], 0) / n);
      const cov = (u, v) => HEALTHY.reduce((s, p, i) => s + share[i][k] * (p[u] - m[u]) * (p[v] - m[v]), 0) / n;
      return { m, a: cov(0, 0) + 60, b: cov(0, 1), c: cov(1, 1) + 60, w: n / HEALTHY.length };
    });
    steps.push(parts);
  }
  return steps;
})();
export const toyFit = (model, tick) => ANIM[model]('fit', tick);

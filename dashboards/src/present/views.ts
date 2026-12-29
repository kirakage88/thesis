// What is inside each card: HTML made from the bundle and the page's state.
import { mark } from './input';
import { median, prepare, score, type Candidate, type Detail, type Projection } from './scoring';
import { h4Card, pmvCard, setupCard, signalsCard, timelineCard } from './story';
import { TABLE_CARDS } from './tables';
import { toyFit } from './toy';

export type Row = Record<string, number | string | null>;
export type Scores = { healthy: [number, number][]; nested: { tau: number; scores: number[] }[]; injected: [string, string, string | null, number, string][] };
export type Bundle = {
  simulated: boolean; pca_stale: boolean; features: string[]; units: string[]; best: string;
  scaler: { mean: number[]; sd: number[] };
  view: { mean: number[]; axes: number[][]; cloud: number[][] };
  candidates: Record<string, Candidate>;
  pca: (Candidate & { of: string; explained: number[]; pca: Projection }) | null;
  scores: Record<string, Scores>;
  recorded: { fault: string; phase: string; windows: number[][] }[];
  tables: { threshold: Row[] | null; auc: Row[] | null; summary: Row[] | null; wilcoxon: Row[] | null; h2b: Row[] | null };
  tuning: Record<string, (Record<string, number | string | boolean>)[] | null>;
  stale: string[];
  pmv: Candidate | null;
  signals: null | { trial: string; vib_axis: string; windows: number[][]; ambient_temp: number[]; ambient_rh: number[]; inlet: number[]; outlet: number[]; coil: number[]; current: number[]; airflow: number[]; vibration: number[] };
  h3: { results: Row[] | null; rates: Row[] | null };
  h4: { a: Row[] | null; units: Row[] | null; b: Row[] | null; visits: Row[] | null };
};

export type State = {
  bundle: Bundle;
  model: number; kind: 'fixed' | 'tuned';
  window: number; values: number[][]; filled: number[][]; source: string;
  pcaOn: boolean; dims: 2 | 3; angle: number;
  fold: number; step: number; tick: number; scaled: boolean; sorted: boolean;
  line: number | null; // the movable line of the TPR and AUC cards
  fault: string;
  warning: string;
  /** Windows animations are off: every card shows where its animation would end. */
  still: boolean;
  cut: number; // the window read out on the raw signals cards
  pmvOn: boolean;
  h4view: string;
};

export const MODELS = ['iforest', 'ocsvm', 'gmm', 'autoencoder'] as const;
export const MODEL_NAMES = ['Isolation Forest', 'One-Class SVM', 'GMM', 'Autoencoder'];
export const FAULTS: [string, string][] = [['blocked_return_air', 'Blocked return air'], ['reduced_fan_speed', 'Reduced fan speed'], ['blower_imbalance', 'Blower imbalance']];
export const LABELS: Record<string, string> = {
  ambient_temp_mean: 'Ambient temp mean', ambient_temp_std: 'Ambient temp std', ambient_rh_mean: 'RH mean', ambient_rh_std: 'RH std',
  inlet_temp_mean: 'Inlet mean', inlet_temp_std: 'Inlet std', outlet_temp_mean: 'Outlet mean', outlet_temp_std: 'Outlet std',
  coil_temp_mean: 'Coil mean', coil_temp_std: 'Coil std', delta_t_mean: 'Delta T mean', delta_t_std: 'Delta T std',
  current_mean: 'Current mean', current_std: 'Current std', current_slope: 'Current slope', vib_rms: 'Vibration RMS',
  vib_kurtosis: 'Kurtosis', vib_peak_freq: 'Peak frequency', airflow_mean: 'Airflow mean', airflow_std: 'Airflow std',
};

export const id = (s: State) => `${MODELS[s.model]}_${s.kind}`;
/** PCA is only tried on the best candidate (H2b). */
export const usesPca = (s: State) => s.pcaOn && s.bundle.pca?.of === id(s);
export const candidate = (s: State): Candidate => usesPca(s) ? s.bundle.pca! : s.bundle.candidates[id(s)];
export const scoresOf = (s: State): Scores => s.bundle.scores[usesPca(s) ? 'pca' : id(s)];

const label = (f: string) => LABELS[f] ?? f;
const esc = (t: string) => t.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
export const n = (v: number, d = 3) => Number.isFinite(v) ? (Math.abs(v) >= 1000 ? v.toFixed(0) : Math.abs(v) >= 100 ? v.toFixed(1) : v.toFixed(d)) : '–';
export const pct = (v: number) => (100 * v).toFixed(1) + '%';
export const seg = (name: string, items: [string, string][], on: string, what: string) =>
  `<div class="seg" role="group" aria-label="${what}">${items.map(([v, t]) => `<button data-${name}="${v}" aria-pressed="${v === on}">${t}</button>`).join('')}</div>`;
export const modelBar = (s: State, extra = '') => `<div class="tools">${seg('model', MODEL_NAMES.map((m, i) => [String(i), m]), String(s.model), 'Model')}${seg('kind', [['fixed', 'Fixed'], ['tuned', 'Tuned']], s.kind, 'Settings')}${extra}</div>`;
const windowBar = (s: State) => seg('win', [0, 1, 2, 3, 4, 5].map(w => [String(w), 'W' + (w + 1)]), String(s.window), 'Window');
export const pauseButton = '<button class="btn well" data-pause>Pause</button>';
export const note = (t: string) => `<p class="note">${t}</p>`;
const stale = (s: State) => s.bundle.pca_stale ? '<p class="note down">The PCA results were made on older data than the rest: run h2.py --from E1, then export again.</p>' : '';
export const chips = (a: string[]) => `<div class="chips">${a.map(x => `<span class="btn well">${x}</span>`).join('')}</div>`;
const mini = (a: string[]) => `<div class="mini">${a.map(x => `<span>${x}</span>`).join('<b>→</b>')}</div>`;
export const svg = (body: string, what: string, h = 345, cls = 'anim') => `<svg class="${cls}" viewBox="0 0 900 ${h}" role="img" aria-label="${what}">${body}</svg>`;
export const text = (x: number, y: number, t: string, anchor = 'start') => `<text x="${x}" y="${y}" text-anchor="${anchor}">${t}</text>`;
export const dot = (x: number, y: number, r: number, fill: string, extra = '') => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}" fill="${fill}" ${extra}/>`;
export const rect = (x: number, y: number, w: number, h: number, fill: string, extra = '') => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${Math.max(0, w).toFixed(1)}" height="${Math.max(0, h).toFixed(1)}" rx="4" fill="${fill}" ${extra}/>`;
export const vline = (x: number, y0: number, y1: number, t: string) => `<line x1="${x}" x2="${x}" y1="${y0}" y2="${y1}" stroke="var(--down)" stroke-width="4"/>` + text(x + 6, y0 + 14, t);

/** A number line from the smallest to the largest value shown. */
export function axis(values: number[], x0 = 60, x1 = 860) {
  const lo = Math.min(...values), hi = Math.max(...values), pad = (hi - lo) * .04 || 1;
  const map = (v: number) => x0 + (Math.min(hi + pad, Math.max(lo - pad, v)) - lo + pad) / (hi - lo + 2 * pad) * (x1 - x0);
  return { map, lo, hi, ticks: (y: number) => `<line x1="${x0}" x2="${x1}" y1="${y}" y2="${y}" stroke="var(--ink)" stroke-width="2"/>` + [lo, (lo + hi) / 2, hi].map(v => text(map(v), y + 22, n(v), 'middle')).join('') };
}

export function trialScores(s: State, c = candidate(s)) {
  const windows = s.values.map(w => score(c, w));
  const each = windows.map(w => w.score);
  return { windows, each, trial: median(each) };
}

// ---- live cards --------------------------------------------------------------
function liveCard(s: State): string {
  const F = s.bundle.features;
  const options = `<button class="btn well" data-fill="random">Random</button><select data-preset aria-label="Pre-fill"><option value="">Pre-fill…</option></select><button class="btn well" data-fill="copy">Copy W${s.window + 1} to all</button><label class="btn well">Load file<input type="file" data-trialfile accept=".csv,.json" hidden></label><button class="btn well" data-fill="reset">Reset</button>`;
  const rows = F.map((f, r) => `<tr><th>${label(f)}</th>${[0, 1, 2, 3, 4, 5].map(w => `<td class="${w === s.window ? 'sel' : ''}"><input data-w="${w}" data-f="${r}" inputmode="decimal" aria-label="${label(f)}, window ${w + 1}" value="${round(s.values[w][r])}"></td>`).join('')}</tr>`).join('');
  return `<div class="chips">${options}</div><div class="scroll"><table class="input"><tr><th>Feature</th>${[0, 1, 2, 3, 4, 5].map(w => `<th><button data-win="${w}" aria-pressed="${w === s.window}">W${w + 1}</button></th>`).join('')}</tr>${rows}</table></div>${note(`Filled from: ${esc(s.source)}. ▲ green: higher than filled. ▼ red: lower. <span data-problem></span>`)}`;
}
export const round = (v: number) => String(Math.round(v * 10000) / 10000);
export const cellClass = (s: State, w: number, f: number) => mark(s.values[w][f], s.filled[w][f]);

function scaleCard(s: State): string {
  const F = s.bundle.features, c = candidate(s), raw = s.values[s.window];
  const ruler = (y: number, feature: string, colour: string, width: number) => {
    const f = F.indexOf(feature), mean = c.mean[f], sd = c.sd[f];
    const z = s.values.map(w => (w[f] - mean) / sd), reach = Math.max(3, ...z.map(Math.abs));
    const w = s.scaled ? 380 : width, x = (k: number) => 450 + k / reach * w;
    const tick = (k: number) => `<g class="move" style="transform:translateX(${x(k) - 450}px)"><line x1="450" x2="450" y1="-10" y2="10" stroke="var(--ink)" stroke-width="3"/>${text(450, 30, s.scaled ? (k > 0 ? '+' : '') + Math.round(k) : n(mean + k * sd, 2), 'middle')}</g>`;
    return `<g transform="translate(0 ${y})">${text(70, -18, label(feature))}<line class="move" x1="70" x2="830" y1="0" y2="0" stroke="var(--ink)" stroke-width="3" style="transform-origin:450px 0;transform:scaleX(${w / 380})"/>${[-reach, 0, reach].map(tick).join('')}${z.map((k, i) => `<g class="move" style="transform:translateX(${x(k) - 450}px)">${dot(450, 0, i === s.window ? 11 : 7, colour, i === s.window ? 'stroke="var(--ink)" stroke-width="3"' : '')}</g>`).join('')}</g>`;
  };
  const z = prepare(raw, c.mean, c.sd);
  const half = (from: number) => `<table><tr><th>Feature (W${s.window + 1})</th><th>value</th><th>mean</th><th>SD</th><th>z</th></tr>${F.slice(from, from + 10).map((f, i) => `<tr><th>${label(f)}</th><td>${n(raw[from + i])}</td><td>${n(c.mean[from + i])}</td><td>${n(c.sd[from + i])}</td><td class="${Math.abs(z[from + i]) > 3 ? 'down' : ''}"><b>${n(z[from + i], 2)}</b></td></tr>`).join('')}</table>`;
  return `<div class="tools">${windowBar(s)}${seg('scaled', [['0', 'Own units'], ['1', 'Standardized']], s.scaled ? '1' : '0', 'Axes')}</div>` +
    svg(ruler(40, 'ambient_rh_mean', 'var(--deep)', 380) + ruler(125, 'current_mean', 'var(--test)', 170), 'RH mean and current mean of the six windows, before and after standardizing', 175, 'scale') +
    `<div class="row">${half(0)}${half(10)}</div>`;
}

/** PC1, PC2 (and PC3 when 3D, turned by s.angle) of a scaled window, on the picture. */
function projector(s: State, points: number[][]) {
  const turn = s.dims === 3 ? s.angle : 0, cos = Math.cos(turn), sin = Math.sin(turn);
  const flat = (p: number[]) => [p[0] * cos + (s.dims === 3 ? p[2] * sin : 0), p[1] + (s.dims === 3 ? (p[2] * cos - p[0] * sin) * .25 : 0)];
  const all = points.map(flat), xs = all.map(p => p[0]), ys = all.map(p => p[1]);
  const reachX = Math.max(1, ...xs.map(Math.abs)), reachY = Math.max(1, ...ys.map(Math.abs));
  return (p: number[]) => { const [x, y] = flat(p); return [450 + x / reachX * 400, 160 - y / reachY * 135]; };
}
export function cloud(s: State, h = 345): string {
  const v = s.bundle.view;
  const mine = s.values.map(w => { const z = prepare(w, s.bundle.scaler.mean, s.bundle.scaler.sd).map((x, i) => x - v.mean[i]); return v.axes.map(a => a.reduce((t, k, i) => t + k * z[i], 0)); });
  const at = projector(s, [...v.cloud, ...mine]);
  return svg(v.cloud.map(p => { const [x, y] = at(p); return dot(x, y, 3.5, 'var(--deep)', 'opacity=".45"'); }).join('') +
    mine.map((p, w) => { const [x, y] = at(p); return `<g data-win="${w}" style="cursor:pointer">${dot(x, y, w === s.window ? 11 : 7, 'var(--test)', w === s.window ? 'stroke="var(--ink)" stroke-width="3"' : '')}${text(x + 13, y + 5, 'W' + (w + 1))}</g>`; }).join('') +
    text(20, h - 10, `Blue: healthy windows. Orange: your six. A ${s.dims}D projection (principal components), not the space the score is computed in.`), 'Healthy windows and the six typed windows on the first principal components', h);
}
const dimBar = (s: State) => seg('dims', [['2', '2D'], ['3', '3D']], String(s.dims), 'View');

function pcaCard(s: State): string {
  const p = s.bundle.pca;
  if (!p) return note('No PCA model in this bundle: run h2.py --from E1.');
  const F = s.bundle.features, k = p.pca.components.length, cw = 640 / k;
  const heat = F.map((f, r) => text(146, 14 + r * 15.6, label(f), 'end') + p.pca.components.map((c, j) => rect(154 + j * cw, 3 + r * 15.6, cw - 2, 14, c[r] >= 0 ? 'var(--deep)' : 'var(--test)', `opacity="${Math.min(1, Math.abs(c[r]) * 1.8).toFixed(2)}"`)).join('')).join('') +
    p.pca.components.map((_, j) => text(154 + j * cw + cw / 2, 330, String(j + 1), 'middle')).join('');
  const kept = p.explained.slice(0, k).reduce((a, b) => a + b, 0);
  const toggle = seg('pca', [['0', 'PCA off'], ['1', 'PCA on']], s.pcaOn ? '1' : '0', 'PCA');
  return stale(s) + `<div class="tools">${toggle}${seg('pcaview', [['weights', 'Eigenvectors'], ['cloud', 'Windows']], s.sorted ? 'cloud' : 'weights', 'Picture')}${dimBar(s)}${pauseButton}</div>` +
    (s.sorted ? cloud(s) : svg(heat, 'Weight of each feature in each component', 340)) +
    note(`${k} components keep ${pct(kept)} of the variance. PCA is tried only on the best candidate (${MODEL_NAMES[MODELS.indexOf(p.model)]}, ${p.of.split('_')[1]})${usesPca(s) ? ': it is scoring with PCA now.' : '.'}`);
}

/** How the chosen window gets its score, in the model's own terms. */
function working(s: State, d: Detail, value: number): string {
  const F = s.bundle.features;
  if (d.model === 'iforest') {
    const top = Math.max(...d.depths), bins = Array.from({ length: 16 }, (_, i) => d.depths.filter(x => Math.min(15, Math.floor(x / top * 16)) === i).length), most = Math.max(...bins);
    const mean = d.depths.reduce((a, b) => a + b, 0) / d.depths.length;
    const walk = d.path.slice(0, 9).map((p, i) => text(20, 40 + i * 28, `${i + 1}. ${usesPca(s) ? 'PC' + (p.feature + 1) : label(F[p.feature])}: z ${n(p.value, 2)} ${p.left ? '≤' : '&gt;'} ${n(p.threshold, 2)} → ${p.left ? 'left' : 'right'}`)).join('') + (d.path.length > 9 ? text(20, 40 + 9 * 28, `… ${d.path.length - 9} more splits`) : '');
    return svg(text(20, 16, `The window’s way down tree 1 of ${d.depths.length}`) + walk + text(520, 16, 'Path length in every tree') +
      bins.map((v, i) => rect(520 + i * 22, 280 - v / most * 240, 20, v / most * 240, 'var(--deep)')).join('') + text(520, 302, '0') + text(872, 302, n(top, 0), 'end') +
      text(520, 332, `Average ${n(mean, 2)} splits. Shorter = easier to cut off = more unusual.`), 'The path through one tree and the path lengths in all trees');
  }
  if (d.model === 'ocsvm') {
    const most = Math.max(...d.nearest.map(v => v.kernel * v.weight)) || 1;
    return svg(text(20, 16, 'The support vectors that count most for this window (weight × similarity)') +
      d.nearest.map((v, i) => text(120, 46 + i * 21, `vector ${i + 1}`, 'end') + rect(130, 34 + i * 21, 560 * v.kernel * v.weight / most, 15, 'var(--deep)') + text(700, 46 + i * 21, `similarity ${n(v.kernel, 3)}`)).join('') +
      text(20, 312, `All vectors add up to ${n(d.sum, 3)}. Score = −(sum + offset ${n(d.intercept, 3)}) = ${n(value, 3)}.`) + text(20, 335, 'Few similar healthy windows = small sum = high score.'), 'Similarity to the support vectors');
  }
  if (d.model === 'gmm') {
    const far = Math.max(...d.parts.map(p => Math.log10(1 + p.distance))) || 1;
    return svg(text(20, 16, `Distance from this window to each of the ${d.parts.length} clusters (log scale)`) +
      d.parts.map((p, i) => { const h = Math.min(40, 270 / d.parts.length); return text(100, 46 + i * h, `cluster ${i + 1}`, 'end') + rect(110, 34 + i * h, 600 * Math.log10(1 + p.distance) / far, h - 6, 'var(--deep)') + text(720, 46 + i * h, `${n(p.distance, 1)}`); }).join('') +
      text(20, 335, `Score = −log of how likely the window is under all the clusters = ${n(value, 2)}. Far from every cluster = high.`), 'Distance to each cluster');
  }
  const reach = Math.max(1, ...d.input.map(Math.abs), ...d.rebuilt.map(Math.abs));
  const names = usesPca(s) ? d.input.map((_, i) => 'PC' + (i + 1)) : F.map(label);
  const bar = (v: number, x: number, y: number, fill: string) => rect(Math.min(x, x + v / reach * 130), y, Math.abs(v) / reach * 130, 6, fill);
  const per = Math.ceil(names.length / 2);
  return svg(text(20, 14, 'Blue: the window (z). Orange: what the network redraws from 6 numbers.') +
    names.map((name, i) => { const col = i < per ? 0 : 1, y = 30 + (i % per) * 28, x = 300 + col * 440; return text(x - 140, y + 12, name, 'end') + bar(d.input[i], x, y, 'var(--deep)') + bar(d.rebuilt[i], x, y + 8, 'var(--test)'); }).join('') +
    text(20, 335, `Score = average squared gap between the two = ${n(value, 3)}. A poor redraw = high.`), 'The input and the rebuilt input, feature by feature');
}

function scoreCard(s: State): string {
  const c = candidate(s), t = trialScores(s, c), w = t.windows[s.window];
  const view = s.sorted ? cloud(s, 300) : working(s, w.detail, w.score);
  return modelBar(s, seg('pcaview', [['weights', 'How it scores'], ['cloud', 'Map']], s.sorted ? 'cloud' : 'weights', 'Picture') + (s.sorted ? dimBar(s) : '')) +
    `<div class="tools">${windowBar(s)}<b>W${s.window + 1} score ${n(w.score)}</b>${pauseButton}</div>${view}` +
    `<div class="chips">${t.each.map((v, i) => `<button class="btn well" data-win="${i}" aria-pressed="${i === s.window}">W${i + 1}: ${n(v)}</button>`).join('')}${usesPca(s) ? '<span class="btn well">with PCA</span>' : ''}</div>`;
}

function medianCard(s: State, sorted: boolean): string {
  const t = trialScores(s), order = t.each.map((v, i) => [v, i]).sort((a, b) => a[0] - b[0]).map(p => p[1]);
  const lo = Math.min(...t.each, 0), hi = Math.max(...t.each);
  const height = (v: number) => 30 + 200 * (v - lo) / (hi - lo || 1);
  const bars = t.each.map((v, i) => { const place = sorted ? order.indexOf(i) : i, mid = sorted && (place === 2 || place === 3);
    return `<g class="move" style="transform:translateX(${place * 140}px)" data-win="${i}">${rect(40, 280 - height(v), 110, height(v), mid ? 'var(--button)' : 'var(--frost)', i === s.window ? 'stroke="var(--test)" stroke-width="4"' : '')}${text(95, 300, 'W' + (i + 1), 'middle')}${text(95, 270 - height(v), n(v), 'middle')}</g>`; }).join('');
  return modelBar(s) + svg(bars + text(40, 335, sorted ? `Sorted. Trial score = average of the middle two = ${n(t.trial)}` : 'Six window scores'), 'Six window scores and their median', 345);
}

const flagged = (value: number, tau: number) => value > tau;
function compareCard(s: State): string {
  const rows = MODEL_NAMES.map((name, i) => {
    const one = { ...s, model: i }, c = candidate(one), t = trialScores(one, c), healthy = scoresOf(one).healthy.map(h => h[1]);
    const a = axis([...healthy, t.trial, c.tau95], 190, 700), y = 30 + i * 80, odd = flagged(t.trial, c.tau95);
    return text(10, y + 26, name) + healthy.filter((_, k) => k % 3 === 0).map((v, k) => dot(a.map(v), y + 14 + (k % 7) * 4, 2.5, 'var(--deep)', 'opacity=".5"')).join('') +
      vline(a.map(c.tau95), y, y + 46, '') + `<path d="M${a.map(t.trial)} ${y + 6} l10 16 -10 16 -10 -16z" fill="var(--test)" stroke="var(--ink)" stroke-width="2"/>` +
      text(720, y + 20, `score ${n(t.trial)}`) + text(720, y + 42, `${odd ? '▲ above' : '▼ below'} ${n(c.tau95)}`);
  }).join('');
  return modelBar(s) + svg(rows + '', 'Your trial against the line, for each model') +
    note('Dots: healthy trial scores, each from a model that never saw that unit. Red: the line. Diamond: your trial. Scales differ by model.');
}

function verdictCard(s: State): string {
  const c = candidate(s), t = trialScores(s, c), odd = flagged(t.trial, c.tau95);
  const all = MODEL_NAMES.map((name, i) => { const one = { ...s, model: i }, k = candidate(one), v = trialScores(one, k).trial;
    return `<tr><th>${name}</th><td>${n(v)}</td><td>${n(k.tau95)}</td><td class="${v > k.tau95 ? 'down' : 'up'}">${v > k.tau95 ? '▲ Anomaly' : '✓ Normal'}</td></tr>`; }).join('');
  return modelBar(s) + `<div class="verdict ${odd ? 'down' : 'up'}">${odd ? '▲ Anomaly' : '✓ Normal'}<small>trial score ${n(t.trial)} ${odd ? 'is above' : 'is not above'} the line ${n(c.tau95)}</small></div><table class="big-table"><tr><th>Model (${s.kind})</th><th>score</th><th>line</th><th>result</th></tr>${all}</table>` +
    note('One trial has no before and after, so no test is made on it.');
}

// ---- training cards ----------------------------------------------------------
const unitCells = (classes: (i: number) => string, units: string[]) => `<div class="cells">${units.map((u, i) => `<i class="${classes(i)}" title="${esc(u)}">Unit ${i + 1}</i>`).join('')}</div>`;
export const pairOf = (step: number, units: number) => { const locked = Math.floor(step / (units - 1)) % units, inner = step % (units - 1); return { locked, inner, testing: inner + (inner >= locked ? 1 : 0) }; };
const key = (items: [string, string][]) => `<p>${items.map(([c, t]) => `<span class="key"><i class="${c}"></i>${t}</span>`).join('')}</p>`;
const pairHead = (s: State) => { const p = pairOf(s.step, s.bundle.units.length), u = s.bundle.units.length; return `<div class="tools"><h3 class="fold">Level 1 fold ${p.locked + 1} of ${u} (Unit ${p.locked + 1} locked) · Level 2 fold ${p.inner + 1} of ${u - 1}</h3>${pauseButton}</div>`; };

function trainCard(s: State): string {
  const u = s.bundle.units.length, fold = s.fold % u;
  return key([['', `Training: ${u - 1} units`], ['test', 'Testing: 1 unit']]) + `<div class="tools"><h3 class="fold">Fold ${fold + 1} of ${u}</h3>${pauseButton}</div>` + unitCells(i => i === fold ? 'test' : '', s.bundle.units) + note('Every unit is tested once, by a model that never saw it.');
}

/** A column of dots per unit: the held-out trial scores. */
function unitDots(s: State, shown: number, tau: number | null): string {
  const c = scoresOf(s), units = s.bundle.units.length, a = axis([...c.healthy.map(h => h[1]), candidate(s).tau95], 30, 300);
  const y = (v: number) => 330 - a.map(v), w = 830 / units;
  return svg(c.healthy.filter(h => h[0] < shown).map((h, i) => dot(48 + h[0] * w + (i % 5) * 4, y(h[1]), 3, 'var(--deep)', 'opacity=".55"')).join('') +
    Array.from({ length: units }, (_, i) => text(56 + i * w, 340, String(i + 1), 'middle')).join('') + [a.lo, a.hi].map(v => text(2, y(v) + 4, n(v, 2))).join('') +
    (tau === null ? '' : `<line x1="40" x2="880" y1="${y(tau)}" y2="${y(tau)}" stroke="var(--down)" stroke-width="3"/>` + text(878, y(tau) - 8, `line ${n(tau)}`, 'end')), 'Held-out trial scores, one column per unit');
}
function hs1Card(s: State): string {
  const u = s.bundle.units.length, shown = Math.min(u, s.still ? u : s.tick % (u + 8) + 1);
  return modelBar(s, pauseButton) + unitDots(s, shown, shown === u ? candidate(s).tau95 : null) + note(`Scores of unit 1 to ${shown}, each from the model trained on the other ${u - 1}.`);
}
function thrCard(s: State): string {
  const values = scoresOf(s).healthy.map(h => h[1]).sort((x, y) => x - y), c = candidate(s), a = axis(values);
  const bins = Array.from({ length: 40 }, () => 0);
  values.forEach(v => bins[Math.min(39, Math.floor((v - a.lo) / (a.hi - a.lo || 1) * 40))]++);
  const most = Math.max(...bins), grow = s.still ? 1 : Math.min(1, (s.tick % 30) / 12);
  return modelBar(s, pauseButton) + svg(bins.map((v, i) => rect(a.map(a.lo + i * (a.hi - a.lo) / 40), 300 - v / most * 260 * grow, 17, v / most * 260 * grow, 'var(--frost)')).join('') + a.ticks(302) + vline(a.map(c.tau95), 20, 300, `95th percentile = ${n(c.tau95)}`), 'Histogram of the held-out healthy trial scores with the line') +
    note(`${values.length} healthy trial scores. 95% of them lie below the line.`);
}
function outerCard(s: State): string {
  const p = pairOf(s.step, s.bundle.units.length), u = s.bundle.units.length;
  return key([['', `Passed to level 2: ${u - 1} units`], ['test', 'Locked away: 1 unit']]) + pairHead(s) + unitCells(i => i === p.locked ? 'test' : '', s.bundle.units);
}
function train2Card(s: State): string {
  const p = pairOf(s.step, s.bundle.units.length), u = s.bundle.units.length;
  return key([['', `Training: ${u - 2} units`], ['test', 'Testing: 1 unit'], ['held', 'Locked away by level 1']]) + pairHead(s) + unitCells(i => i === p.locked ? 'held' : i === p.testing ? 'test' : '', s.bundle.units);
}
function train19Card(s: State): string {
  const p = pairOf(s.step, s.bundle.units.length), u = s.bundle.units.length;
  return key([['', `Training: ${u - 1} units`], ['held', 'Locked away']]) + pairHead(s) + unitCells(i => i === p.locked ? 'held' : '', s.bundle.units) + note('This model never saw the locked unit. It scores it next.');
}
function hs2Card(s: State): string {
  const p = pairOf(s.step, s.bundle.units.length), u = s.bundle.units.length;
  return pairHead(s) + unitCells(i => i === p.locked ? 'held' : s.still ? (i === p.locked ? '' : 'test') : i < p.testing ? 'test' : '', s.bundle.units) + note(`Each of the ${u - 1} units is scored by a model that saw neither it nor Unit ${p.locked + 1}. Their scores give this fold its own line (next card). These level 2 scores are not saved, only the line.`);
}
function thr2Card(s: State): string {
  const c = scoresOf(s), p = pairOf(s.step, s.bundle.units.length), taus = c.nested.map(f => f.tau), a = axis(taus);
  return modelBar(s, pauseButton) + pairHead(s) + svg(a.ticks(200) + taus.map((v, i) => dot(a.map(v), 180 - (i % 6) * 18, i === p.locked ? 11 : 6, i === p.locked ? 'var(--test)' : 'var(--deep)')).join('') + vline(a.map(taus[p.locked]), 30, 200, `line without Unit ${p.locked + 1}: ${n(taus[p.locked])}`), 'The line of every level 1 fold', 240) +
    note('One line per locked unit, each made without that unit. They differ a little.');
}
function hsoutCard(s: State): string {
  const c = scoresOf(s), p = pairOf(s.step, s.bundle.units.length), f = c.nested[p.locked], a = axis([...f.scores, f.tau]);
  const over = f.scores.filter(v => v > f.tau).length;
  return modelBar(s, pauseButton) + pairHead(s) + svg(a.ticks(200) + f.scores.map((v, i) => dot(a.map(v), 180 - (i % 8) * 15, 6, v > f.tau ? 'var(--down)' : 'var(--deep)')).join('') + vline(a.map(f.tau), 30, 200, 'its line'), 'The locked unit’s trials against its own line', 240) +
    note(`Unit ${p.locked + 1}: ${over} of ${f.scores.length} healthy trials above the line (false alarms).`);
}
function fprCard(s: State): string {
  const c = scoresOf(s), p = pairOf(s.step, s.bundle.units.length), units = s.bundle.units.length;
  const counts = c.nested.map(f => f.scores.filter(v => v > f.tau).length), total = c.nested.reduce((t, f) => t + f.scores.length, 0), last = s.still ? units - 1 : p.locked, so = counts.slice(0, last + 1).reduce((x, y) => x + y, 0), all = counts.reduce((x, y) => x + y, 0), most = Math.max(1, ...counts);
  return modelBar(s, pauseButton) + svg(counts.map((v, i) => rect(30 + i * (840 / units), 260 - v / most * 220, 840 / units - 6, v / most * 220, i <= last ? 'var(--test)' : 'var(--frost)') + text(30 + i * (840 / units) + 18, 282, String(i + 1), 'middle') + text(30 + i * (840 / units) + 18, 250 - v / most * 220, String(v), 'middle')).join('') +
    text(30, 320, `False alarms so far (units 1 to ${last + 1}): ${so}. All ${units} units: ${all} of ${total} = ${pct(all / total)}. Limit: 15%.`), 'False alarms per locked unit', 345);
}

// ---- injected and results ----------------------------------------------------
function iscoreCard(s: State): string {
  const rows = scoresOf(s).injected, c = candidate(s), a = axis([...rows.map(r => r[3]), c.tau95], 200, 860);
  return modelBar(s) + svg(FAULTS.map(([f, name], i) => ['pre', 'post'].map((phase, j) => { const y = 30 + i * 95 + j * 36;
    return (j ? '' : text(10, y + 20, name)) + text(190, y + 8, phase === 'pre' ? 'before' : 'after', 'end') + rows.filter(r => r[0] === f && r[1] === phase).map((r, k) => dot(a.map(r[3]), y + (k % 5) * 5 - 6, 3.5, phase === 'pre' ? 'var(--deep)' : 'var(--test)', 'opacity=".7"')).join(''); }).join('')).join('') +
    vline(a.map(c.tau95), 8, 310, 'line') + a.ticks(312), 'Injected trial scores before and after each fault', 345) + note('The final model scores the injected trials with the healthy mean and SD, never their own.');
}

const injectedSplit = (s: State) => { const r = scoresOf(s).injected; return { pre: r.filter(x => x[1] === 'pre').map(x => x[3]), post: r.filter(x => x[1] === 'post').map(x => x[3]) }; };
export function lineRange(s: State) { const { pre, post } = injectedSplit(s); const a = axis([...pre, ...post, candidate(s).tau95]); return { lo: a.lo, hi: a.hi, value: s.line ?? candidate(s).tau95 }; }
const slider = (s: State) => { const r = lineRange(s); return `<div class="tools"><label class="grow">Move the line <input type="range" data-line min="${r.lo}" max="${r.hi}" step="${(r.hi - r.lo) / 500}" value="${r.value}"></label><button class="btn well" data-resetline>Back to the 95th percentile</button></div>`; };

function tprCard(s: State): string {
  const { post } = injectedSplit(s), healthy = scoresOf(s).healthy.map(h => h[1]), t = lineRange(s).value, a = axis([...post, ...healthy, t]);
  const row = (values: number[], y: number, colour: string) => values.map((v, i) => dot(a.map(v), y + (i % 11) * 6, 3.5, v > t ? colour : 'var(--muted)', 'opacity=".65"')).join('');
  const tpr = post.filter(v => v > t).length, fa = healthy.filter(v => v > t).length;
  const rates = candidate(s);
  return modelBar(s) + slider(s) + svg(text(20, 18, `Fault trials flagged: ${tpr} of ${post.length} = ${pct(tpr / post.length)} (TPR)`) + row(post, 30, 'var(--test)') +
    text(20, 140, `Healthy held-out trials above this line: ${fa} of ${healthy.length} = ${pct(fa / healthy.length)}`) + row(healthy, 155, 'var(--down)') + vline(a.map(t), 24, 250, '') + a.ticks(258), 'Fault and healthy trial scores against a movable line', 290) +
    note(`Reported: TPR ${pct(rates.tpr95)} at the 95th percentile (needed: 80%). The reported false alarm rate is the two-level one: ${pct(rates.fpr95)}.`);
}

function aucCard(s: State): string {
  const { pre, post } = injectedSplit(s), t = lineRange(s).value;
  const cuts = [Infinity, ...[...pre, ...post].sort((x, y) => y - x), -Infinity];
  const point = (c: number) => [40 + 280 * pre.filter(v => v > c).length / pre.length, 300 - 280 * post.filter(v => v > c).length / post.length];
  const path = cuts.map((c, i) => `${i ? 'L' : 'M'}${point(c).map(v => v.toFixed(1)).join(' ')}`).join('');
  const [px, py] = point(t);
  const listed = (s.bundle.tables.auc ?? []).filter(r => r.unit_id === 'pooled').sort((x, y) => Number(y.auc) - Number(x.auc));
  const found = s.bundle.tables.threshold ?? [];
  const table = `<table><tr><th>Candidate</th><th>AUC</th><th>95% interval</th><th>best line</th><th>percentile</th></tr>${listed.map(r => { const best = found.find(f => f.model === r.model);
    return `<tr><th>${String(r.model).replace('_', ', ')}${r.model === s.bundle.best ? ' ★' : ''}</th><td class="${r.model === id(s) ? 'sel' : ''}">${n(Number(r.auc))}</td><td>${n(Number(r.lower95))} to ${n(Number(r.upper95))}</td><td>${best ? n(Number(best.threshold)) : '–'}</td><td>${best ? n(Number(best.percentile), 1) : '–'}</td></tr>`; }).join('')}</table>`;
  const mine = found.find(f => f.model === id(s));
  const both = mine ? `<table><tr><th><button class="btn well" data-bestline>Move the line to the best one</button></th><th>line</th><th>healthy percentile</th><th>after flagged</th><th>before flagged</th></tr><tr><th>Best on the ROC curve</th><td>${n(Number(mine.threshold))}</td><td>${n(Number(mine.percentile), 1)}</td><td>${pct(Number(mine.tpr))}</td><td>${pct(Number(mine.pre_share))}</td></tr><tr><th>Used by H2a</th><td>${n(Number(mine.tau95))}</td><td>95</td><td>${pct(Number(mine.tpr95))}</td><td>${pct(Number(mine.pre_share95))}</td></tr></table>` : note('No best threshold in this bundle: run h2.py --from D3, then export.');
  return modelBar(s) + slider(s) + both + `<div class="row"><div>${svg(`<rect x="40" y="20" width="280" height="280" fill="none" stroke="var(--line)"/><line x1="40" y1="300" x2="320" y2="20" stroke="var(--line)" stroke-dasharray="6 6"/><path d="${path}" fill="none" stroke="var(--deep)" stroke-width="4"/>${dot(px, py, 9, 'var(--test)')}${text(180, 325, 'healthy (before) flagged →', 'middle')}${text(330, 40, '↑ fault trials')}${text(330, 60, 'flagged')}`, 'ROC curve', 335).replace('viewBox="0 0 900', 'viewBox="0 0 440')}</div><div>${table}</div></div>` +
    note('AUC needs no line. ★ highest AUC. The best line is found with the fault trials, so it is shown for comparison only: H2a keeps the 95th percentile of healthy data.');
}

function wilcoxCard(s: State): string {
  const rows = scoresOf(s).injected.filter(r => r[0] === s.fault);
  const pairs = rows.filter(r => r[1] === 'pre').map(b => [b[3], rows.find(a => a[1] === 'post' && a[2] === b[2] && a[4] === b[4])?.[3]]).filter((p): p is [number, number] => p[1] !== undefined);
  const a = axis(pairs.flat(), 30, 300), y = (v: number) => 330 - a.map(v);
  const found = (s.bundle.tables.wilcoxon ?? []).find(r => r.model === id(s) && r.fault_type === s.fault);
  const up = pairs.filter(p => p[1] > p[0]).length;
  return modelBar(s) + seg('fault', FAULTS, s.fault, 'Fault') + svg(pairs.map(p => `<line x1="230" y1="${y(p[0])}" x2="630" y2="${y(p[1])}" stroke="${p[1] > p[0] ? 'var(--test)' : 'var(--deep)'}" stroke-width="1.5" opacity=".6"/>`).join('') + text(230, 345, 'before', 'middle') + text(630, 345, 'after', 'middle') + [a.lo, a.hi].map(v => text(200, y(v) + 4, n(v), 'end')).join(''), 'Each pair of scores before and after the fault', 350) +
    note(`${up} of ${pairs.length} pairs went up. ${found ? `Paired one-sided Wilcoxon, Holm over 24 tests: adjusted p = ${Number(found.p_holm).toExponential(1)} (${Number(found.p_holm) < .05 ? 'significant' : 'not significant'}).` : 'No saved test for this candidate.'}`);
}

function passCard(s: State): string {
  const { summary, wilcoxon, auc, h2b } = s.bundle.tables;
  if (!summary || !wilcoxon) return note('No result tables in this bundle: run h2.py to step D4.');
  let any = false;
  const rows = summary.map(r => {
    const significant = wilcoxon.filter(w => w.model === r.model && Number(w.p_holm) < .05).length;
    const ok = [significant >= 1, Number(r.tpr95) >= .8, Number(r.fpr95) <= .15], pass = ok.every(Boolean);
    any ||= pass;
    const cell = (good: boolean, t: string) => `<td class="${good ? 'up' : 'down'}">${good ? '✓' : '✗'} ${t}</td>`;
    const area = (auc ?? []).find(a => a.model === r.model && a.unit_id === 'pooled');
    return `<tr><th>${String(r.model).replace('_', ', ')}${r.model === s.bundle.best ? ' ★' : ''}</th>${cell(ok[0], `${significant} of 3`)}${cell(ok[1], pct(Number(r.tpr95)))}${cell(ok[2], pct(Number(r.fpr95)))}<td>${area ? n(Number(area.auc)) : '–'}</td><td class="${pass ? 'up' : 'down'}">${pass ? 'passes' : 'fails'}</td></tr>`;
  }).join('');
  const b = h2b?.[0];
  return `<table class="big-table"><tr><th>Candidate</th><th>Faults significant</th><th>TPR ≥ 80%</th><th>FPR ≤ 15%</th><th>AUC</th><th>H2a</th></tr>${rows}</table><h3>H2a: ${any ? 'supported' : 'not supported'}</h3>` +
    (b ? `<p>H2b (PCA against all features, ${String(b.model).replace('_', ', ')}): ΔAUC ${n(Number(b.delta_auc))}, 90% bootstrap interval ${n(Number(b.lower90))} to ${n(Number(b.upper90))}, margin −0.03: <b>${String(b.verdict).toLowerCase()}</b></p>${stale(s)}` : '') +
    note('★ highest AUC. H1 is not in this chart.');
}

// ---- grid search -------------------------------------------------------------
const GRID: [string, string, string, string, string][] = [['samples', 'samples per tree', 'trees', 'number of trees', 'false alarms closest to 5%'],
  ['gamma_times', 'gamma (× default)', 'nu', 'nu', 'false alarms closest to 5%'], ['components', 'number of clusters', 'covariance', 'cluster shape', 'healthy data most likely'], ['middle', 'middle layer size', 'weight_decay', 'weight decay', 'smallest redraw error']];
function gridCard(s: State): string {
  const rows = s.bundle.tuning[MODELS[s.model]];
  const bar = `<div class="tools">${seg('model', MODEL_NAMES.map((m, i) => [String(i), m]), String(s.model), 'Model')}${pauseButton}</div>`;
  if (!rows) return bar + note('No tuning table in this bundle.');
  const [xk, xName, yk, yName, rule] = GRID[s.model];
  const xs = [...new Set(rows.map(r => r[xk]))], ys = [...new Set(rows.map(r => r[yk]))], nx = xs.length, ny = ys.length, total = rows.length;
  const k = s.still ? total : Math.floor((s.tick % (total * 3 + 40)) / 3), w = Math.min(96, 480 / nx), h = Math.min(80, 232 / ny), x0 = 130, base = 16 + ny * h;
  const chosen = rows.find(r => r.chosen)!;
  const cells = rows.map((r, i) => { const x = x0 + xs.indexOf(r[xk]) * w, y = 16 + (ny - 1 - ys.indexOf(r[yk])) * h, seen = i <= k, won = k >= total && r.chosen;
    return rect(x, y, w - 6, h - 6, !seen ? 'var(--panel)' : Number(r.gap) <= .05 + 1e-12 ? 'var(--frost)' : 'var(--test)', `stroke="${won || i === k ? 'var(--ink)' : 'var(--line)'}" stroke-width="${won ? 7 : i === k ? 4 : 1}"`) + (seen ? text(x + (w - 6) / 2, y + h / 2 + 2, (100 * Number(r.gap)).toFixed(1), 'middle') : ''); }).join('');
  const values = xs.map((v, i) => text(x0 + i * w + (w - 6) / 2, base + 18, String(v), 'middle')).join('') + ys.map((v, i) => text(x0 - 10, 16 + (ny - 1 - i) * h + h / 2 + 3, String(v), 'end')).join('');
  const legend = (y: number, fill: string, t: string, width = 1) => `<rect x="640" y="${y - 14}" width="18" height="18" rx="5" fill="${fill}" stroke="var(--ink)" stroke-width="${width}"/>` + text(668, y, t);
  return bar + svg(cells + values + text(x0, base + 44, xName + ' →') + `<text transform="translate(26 ${16 + ny * h / 2}) rotate(-90)" text-anchor="middle">${yName} →</text>` +
    legend(50, 'var(--frost)', 'gap within 5 points') + legend(84, 'var(--test)', 'gap too large') + legend(118, 'var(--panel)', 'chosen', 5) + (rows.some(r => Number(r.gap) <= .05 + 1e-12) ? text(640, 170, 'Among the passing:') + text(640, 194, rule) + text(640, 218, '(simplest within one SE)') : text(640, 170, 'None passes:') + text(640, 194, 'the smallest gap is taken')) +
    text(x0, base + 72, k < total ? `Trying ${k + 1} of ${total}` : `Chosen: ${xName} ${chosen[xk]}, ${yName} ${chosen[yk]}`), 'Every combination of the two tuned settings') +
    note('The numbers in the squares are the gap in points: false alarm rate on units not trained on, minus on the training units. 5 groups of units.');
}

// ---- the rest ----------------------------------------------------------------
function finalCard(s: State): string {
  const about = ['Random splits cut a point off', 'A flat plane in a higher space, a curve in the raw values', 'Clusters drawn as ellipses', 'Squeeze, redraw, and compare the error'];
  return modelBar(s, pauseButton) + svg(toyFit(s.model, s.still ? [165, 120, 69, 260][s.model] : s.tick), `${MODEL_NAMES[s.model]}: ${about[s.model]} (illustration)`) + note(`${about[s.model]}. An illustration on made-up points; the Scoring card shows the real model.${s.model === 0 ? ' The real model builds many such trees on the 20 features and averages the path length: shorter = more unusual.' : ''}`);
}

const CARDS: Record<string, (s: State) => string> = {
  live: liveCard, scale: scaleCard, pca: pcaCard, score: scoreCard, median: s => medianCard(s, s.still || s.tick > 12), cmp: compareCard, verdict: verdictCard,
  hdata: s => chips([`${s.bundle.units.length} healthy units`, '2 sites', 'Rounds of visits', '20 trials per visit']) + mini(['Healthy units', '60-second trials', 'Raw signals']) + note('No fault is added to these units. The models learn only what normal looks like.'),
  setup: setupCard, hfeat: s => signalsCard(s, false), ifeat: s => signalsCard(s, true), idata: timelineCard, pmv: pmvCard, h4: h4Card,
  grid: gridCard, train: trainCard, hs1: hs1Card, thr: thrCard, outer: outerCard, train2: train2Card, hs2: hs2Card, thr2: thr2Card, train19: train19Card, hsout: hsoutCard, fpr: fprCard,
  final: finalCard, iscore: iscoreCard, tpr: tprCard, auc: aucCard, wilcox: wilcoxCard, pass: passCard,
};
export const card = (name: string, s: State) => (CARDS[name] ?? TABLE_CARDS[name])(s);

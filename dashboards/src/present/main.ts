// The Chapter 3 presentation: the chart, the state behind the cards, and what the controls do.

// Plan: documents/plans/2026-12-30_chapter3_presentation_demo.md
import './present.css';
import { player, SCRIPT, type Player } from './autoplay';
import { redraw } from './morph';
import { makeChart, type Nodes } from './chart';
import { followDeltaT, parsePca, parseScaler, parseTrial, presets, randomTrial } from './input';
import built from './present_bundle.json';
import { card, cellClass, MODELS, round, type Bundle, type State } from './views';

const NODES: Nodes = {
  traw: ['tables', 4, 'Raw files', 'What the laptop saves for one trial'],
  tcal: ['tables', 5, 'Calibrated values', 'Each signal in its own unit and rate'],
  twin: ['tables', 6, 'Windows', 'The trial is cut into six'],
  tfeat: ['tables', 7, 'Feature table', '20 numbers per window'],
  tz: ['tables', 8, 'Scaled table', 'z = (value − mean) ÷ SD'],
  tpca: ['tables', 9, 'PCA table', 'Optional'],
  tscore: ['tables', 10, 'Window scores', 'One score per window and model'],
  ttrial: ['tables', 11, 'Trial score', 'The median, then the line'],
  live: ['live', 4, 'Live demo data', '20 features for six windows: type, or fill'],
  scale: ['live', 5, 'Scaling', 'z = (value − healthy mean) ÷ healthy SD'],
  pca: ['live', 6, 'PCA', 'On or off'],
  score: ['live', 7, 'Scoring', 'The chosen window through the trained model'],
  median: ['live', 8, 'Median', 'Six window scores become one trial score'],
  cmp: ['live', 9, 'Compare with threshold', 'The line comes from healthy training'],
  verdict: ['live', 10, 'Result', 'Normal or anomaly'],
  setup: ['healthy', -1, 'Set-up', 'One indoor unit, four sensor nodes, one receiver'],
  hdata: ['healthy', 0, 'Healthy dataset', '20 units, rounds of visits, 60-second trials'],
  hfeat: ['healthy', 1, 'Raw signals to features', 'Healthy trials become 20 features'],
  grid: ['healthy', 2, 'Grid search', 'Once, before both branches. Tuned candidates only'],
  train: ['healthy', 3, 'Training', '20 folds: scale and fit on 19 units'],
  hs1: ['healthy', 4, 'Score', 'Each unit is scored by the model that never saw it'],
  thr: ['healthy', 5, 'Threshold', '95th percentile of the held-out healthy trial scores'],
  final: ['healthy', 6, 'Final models', 'Fit on all 20 healthy units: 4 with fixed and 4 with tuned settings'],
  iscore: ['healthy', 7, 'Score the injected trials', 'With the final model and its healthy scaling'],
  tpr: ['healthy', 8, 'TPR', 'Share of fault trials above the line'],
  wilcox: ['wide', 8, 'Wilcoxon test', 'Are scores higher after the fault? Paired, per fault'],
  auc: ['side', 8, 'AUC', 'The best of the eight candidates has the highest AUC'],
  pass: ['healthy', 9, 'Pass or fail', 'All three are needed'],
  idata: ['injected', 5, 'Fault injection', 'Three units: before, during and after each fault'],
  ifeat: ['injected', 6, 'Raw signals to features', 'Scaled with the healthy mean and SD'],
  outer: ['fpr', 3, 'Lock one unit away', 'Level 1: 20 folds, one unit kept out of everything below'],
  train2: ['fpr', 4, 'Training', 'Level 2: 19 folds, scale and fit on 18 units'],
  hs2: ['fpr', 5, 'Score', 'Level 2: held-out scores of the 19 units'],
  thr2: ['fpr', 6, 'Threshold', 'Its own line, from the 19 units only'],
  train19: ['fpr', 7, 'Train on all 19', 'Level 1: every unit except the locked one'],
  hsout: ['fpr', 8, 'Score the locked unit', 'Against that fold’s line'],
  fpr: ['fpr', 9, 'FPR', 'Healthy trials flagged, over all left-out units'],
  pmv: ['healthy', 10, 'H3: PMV', 'One comfort value in place of the four ambient features'],
  h4: ['fpr', 10, 'H4: other units', 'False alarms on unseen units, and what else moves the score'],
};
const EDGES: [string, string, string?][] = [['traw', 'tcal'], ['tcal', 'twin'], ['twin', 'tfeat'], ['tfeat', 'tz'], ['tz', 'tpca'], ['tpca', 'tscore'], ['tscore', 'ttrial'], ['setup', 'hdata'], ['pass', 'pmv', 'best candidate'], ['fpr', 'h4'], ['hdata', 'hfeat'], ['hfeat', 'grid'], ['grid', 'train', 'threshold'], ['grid', 'outer', 'FPR, same settings'],
  ['train', 'hs1'], ['hs1', 'thr'], ['thr', 'final'], ['thr', 'tpr', 'the line'], ['thr', 'cmp', 'the line'],
  ['outer', 'train2'], ['train2', 'hs2'], ['hs2', 'thr2'], ['thr2', 'train19'], ['train19', 'hsout'], ['hsout', 'fpr'], ['fpr', 'pass'],
  ['final', 'iscore'], ['final', 'score', 'the models'], ['idata', 'ifeat'], ['ifeat', 'iscore'],
  ['iscore', 'tpr'], ['iscore', 'wilcox'], ['iscore', 'auc'], ['tpr', 'pass'], ['wilcox', 'pass'], ['auc', 'grid', 'repeat for each model'],
  ['live', 'scale'], ['scale', 'pca'], ['pca', 'score'], ['score', 'median'], ['median', 'cmp'], ['cmp', 'verdict']];

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const clone = (w: number[][]) => w.map(r => [...r]);
const motion = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)');

let s: State;
let paused = false;
function start(bundle: Bundle) {
  const first = presets(bundle.features, bundle.recorded)[0];
  const values = first ? clone(first.windows) : Array.from({ length: 6 }, () => [...bundle.scaler.mean]);
  s = { bundle, model: Math.max(0, ['iforest', 'ocsvm', 'gmm', 'autoencoder'].indexOf(bundle.best?.split('_')[0])), kind: bundle.best?.endsWith('_tuned') ? 'tuned' : 'fixed',
    window: 0, values, filled: clone(values), source: first?.label ?? 'the healthy means', pcaOn: false, dims: 2, angle: .6,
    fold: 0, step: 0, tick: 0, scaled: false, sorted: false, line: null, fault: 'blocked_return_air', warning: '', still: motion?.matches ?? false, cut: 0, pmvOn: false, h4view: 'a' };
  $('badge').textContent = bundle.simulated ? 'Models trained on simulated data' : 'Models trained on recorded data';
}
start(built as unknown as Bundle);

const chart = makeChart({
  nodes: NODES, edges: EDGES,
  frames: [['Threshold: 20 folds', ['train', 'hs1', 'thr'], 100], ['FPR: 1st level', ['outer', 'train2', 'hs2', 'thr2', 'train19', 'hsout'], 200], ['2nd level: its own line', ['train2', 'hs2', 'thr2'], 100]],
  columns: { tables: -2900, live: -1300, side: 200, healthy: 1500, wide: 2800, injected: 3000, fpr: 5000 },
  colNames: [['tables', 4, 'Raw data to score'], ['live', 4, 'Live demo'], ['healthy', -1, 'Training: healthy'], ['injected', 5, 'Testing: injected']],
  labels: { train: 'Training (threshold)', outer: 'Lock one unit away (FPR)' },
  onEnter: entered,
  onPause: () => pause(!paused),
});

/** Draws one card again. The pre-fill list is filled here, because it depends on the bundle. */
function draw(id: string) {
  const body = chart.body(id);
  const scroll = body.querySelector('.scroll')?.scrollTop ?? 0;
  redraw(body, card(id, s), draft => {
    const list = draft.querySelector<HTMLSelectElement>('[data-preset]');
    if (list) for (const p of presets(s.bundle.features, s.bundle.recorded)) list.add(new Option(p.label, p.id));
    draft.querySelectorAll('[data-pause]').forEach(b => b.textContent = paused ? 'Play' : 'Pause');
  });
  const area = body.querySelector('.scroll');
  if (area) area.scrollTop = scroll;
  if (id === 'live') marks(body);
}
const drawAll = () => Object.keys(NODES).forEach(draw);
/** Green and red on the typed table. */
function marks(body: HTMLElement) {
  body.querySelectorAll<HTMLInputElement>('input[data-w]').forEach(i => {
    const m = cellClass(s, +i.dataset.w!, +i.dataset.f!);
    i.className = m;
    i.parentElement!.dataset.mark = m === 'up' ? '▲' : m === 'down' ? '▼' : '';
  });
}
function pause(on: boolean) {
  paused = on;
  document.body.classList.toggle('paused', on);
  document.querySelectorAll('[data-pause]').forEach(b => b.textContent = on ? 'Play' : 'Pause');
}
function entered(id: string) {
  s.tick = 0;
  if (id === 'train') s.fold = 0;
  if (id === 'scale') s.scaled = false;
  s.sorted = false;
  if (s.still && id === 'scale') s.scaled = true;
  pause(false);
  draw(id);
}

// The one clock. Only the card on screen moves.
motion?.addEventListener('change', () => { s.still = motion.matches; drawAll(); });
const PAIR = ['outer', 'train2', 'hs2', 'train19'], FOLD = ['thr2', 'hsout', 'fpr'];
setInterval(() => {
  const at = chart.at();
  if (paused || s.still || (chart.isOut() && !PAIR.includes(at))) return;
  s.tick++;
  const units = s.bundle.units.length;
  if (at === 'train') { if (s.tick % 7) return; s.fold = (s.fold + 1) % units; }
  else if (PAIR.includes(at)) { if (s.tick % 7) return; s.step++; if (chart.isOut()) return PAIR.forEach(draw); }
  else if (FOLD.includes(at)) { if (s.tick % 15) return; s.step += units - 1; }
  else if (at === 'scale') { if (s.tick !== 22) return; s.scaled = true; return rescale(); }
  else if (at === 'median') { if (s.tick !== 16) return; s.tick = 16; }
  else if ((at === 'pca' && s.sorted || at === 'score' && s.sorted) && s.dims === 3) s.angle += .03;
  else if (at === 'hfeat' || at === 'ifeat') { if (s.tick % 5) return; if (s.tick > 30 && s.tick % 25 === 0) s.cut = (s.cut + 1) % 6; }
  else if (!['final', 'grid', 'hs1', 'thr', 'setup', 'idata'].includes(at)) return;
  draw(at);
}, 100);

/** Moves the scaling picture without rebuilding it, so that the axes glide. */
function rescale() {
  const next = document.createElement('div');
  next.innerHTML = card('scale', s);
  const now = chart.body('scale').querySelectorAll<SVGElement>('.scale .move'), to = next.querySelectorAll<SVGElement>('.scale .move');
  now.forEach((el, i) => { el.style.transform = to[i].style.transform; const t = el.querySelector('text'); if (t) t.textContent = to[i].querySelector('text')!.textContent; });
  chart.body('scale').querySelectorAll<HTMLElement>('[data-scaled]').forEach(b => b.setAttribute('aria-pressed', String(!!+b.dataset.scaled! === s.scaled)));
}

/** A new trial in the form. */
function fill(values: number[][], source: string) {
  s.values = clone(values); s.filled = clone(values); s.source = source;
  drawAll();
}
function choose(el: HTMLElement) {
  const d = el.dataset;
  if (d.pause !== undefined) return pause(!paused);
  if (d.win !== undefined) s.window = +d.win;
  else if (d.model !== undefined) { s.model = +d.model; s.line = null; }
  else if (d.kind !== undefined) { s.kind = d.kind as State['kind']; s.line = null; }
  else if (d.dims !== undefined) s.dims = +d.dims as 2 | 3;
  else if (d.pca !== undefined) {
    s.pcaOn = d.pca === '1';
    // PCA only exists for the best candidate, so turning it on selects that one.
    if (s.pcaOn && s.bundle.pca) { const [m, k] = s.bundle.pca.of.split('_'); s.model = ['iforest', 'ocsvm', 'gmm', 'autoencoder'].indexOf(m); s.kind = k as State['kind']; }
  }
  else if (d.pcaview !== undefined) s.sorted = d.pcaview === 'cloud';
  else if (d.scaled !== undefined) { s.scaled = d.scaled === '1'; s.tick = 100; return rescale(); }
  else if (d.fault !== undefined) s.fault = d.fault;
  else if (d.cut !== undefined) { s.cut = +d.cut; pause(true); }
  else if (d.pmv !== undefined) s.pmvOn = d.pmv === '1';
  else if (d.h4 !== undefined) s.h4view = d.h4;
  else if (d.resetline !== undefined) s.line = null;
  else if (d.bestline !== undefined) s.line = Number(s.bundle.tables.threshold?.find(r => r.model === `${MODELS[s.model]}_${s.kind}`)?.threshold ?? s.line);
  else if (d.fill === 'random') return fill(randomTrial(s.bundle.features, s.bundle.recorded), 'random healthy-looking values (from one unit’s pre trials)');
  else if (d.fill === 'reset') return fill(s.filled, s.source);
  else if (d.fill === 'copy') { s.values = s.values.map(() => [...s.values[s.window]]); }
  else return;
  drawAll();
}

const world = $('world');
world.addEventListener('click', e => {
  const el = (e.target as Element).closest<HTMLElement>('[data-pause],[data-win],[data-model],[data-kind],[data-dims],[data-pca],[data-pcaview],[data-scaled],[data-fault],[data-resetline],[data-bestline],[data-fill],[data-pmv],[data-h4]');
  if (el && !(el instanceof SVGElement)) choose(el);
});
// Pictures are redrawn while they move, so a dot is picked on press, not on click.
world.addEventListener('pointerdown', e => {
  const cut = e.button === 0 ? (e.target as Element).closest<SVGElement>('svg [data-cut]') : null;
  if (cut) choose(cut as unknown as HTMLElement);
  const dot = e.button === 0 ? (e.target as Element).closest<SVGElement>('svg [data-win]') : null;
  if (dot) { s.window = +dot.dataset.win!; drawAll(); }
});
world.addEventListener('input', e => {
  const el = e.target as HTMLInputElement, d = el.dataset;
  if (d.line !== undefined) {
    s.line = +el.value;
    return draw(el.closest<HTMLElement>('[data-node]')!.dataset.node!);
  }
  if (d.w === undefined) return;
  const v = Number(el.value), problem = chart.body('live').querySelector('[data-problem]')!;
  if (el.value.trim() === '' || !Number.isFinite(v)) { el.classList.add('bad'); problem.textContent = 'Not a number: the last good value is still used.'; return; }
  problem.textContent = '';
  const w = +d.w, f = +d.f!;
  s.values[w][f] = v;
  if (['inlet_temp_mean', 'outlet_temp_mean'].includes(s.bundle.features[f])) {
    const delta = s.bundle.features.indexOf('delta_t_mean');
    s.values[w] = followDeltaT(s.bundle.features, [s.values[w]])[0];
    chart.body('live').querySelector<HTMLInputElement>(`input[data-w="${w}"][data-f="${delta}"]`)!.value = round(s.values[w][delta]);
  }
  marks(chart.body('live'));
  Object.keys(NODES).filter(id => id !== 'live').forEach(draw);
});
world.addEventListener('change', async e => {
  const el = e.target as HTMLInputElement;
  if (el.dataset.preset !== undefined) {
    const p = presets(s.bundle.features, s.bundle.recorded).find(p => p.id === el.value);
    if (p) fill(p.windows, p.label);
  }
  if (el.dataset.trialfile !== undefined && el.files?.[0]) {
    try { fill(parseTrial(await el.files[0].text(), s.bundle.features), el.files[0].name); }
    catch (error) { chart.body('live').querySelector('[data-problem]')!.textContent = (error as Error).message; }
  }
});

// ---- Auto-play ---------------------------------------------------------------
let auto: Player | null = null;
function play(on: boolean) {
  document.body.classList.toggle('auto', on);
  $('auto').textContent = on ? 'Stop' : 'Auto-play';
  $('auto').setAttribute('aria-pressed', String(on));
  if (!on) { auto = null; pause(false); return; }
  if ($('zoom').getAttribute('aria-pressed') !== 'true') $('zoom').click();
  // Every run starts from the same choices, so that two recordings look alike. The typed trial stays.
  const [best, kind] = (s.bundle.best ?? 'iforest_fixed').split('_');
  Object.assign(s, { model: Math.max(0, ['iforest', 'ocsvm', 'gmm', 'autoencoder'].indexOf(best)), kind, window: 0, pcaOn: false,
    pmvOn: false, h4view: 'a', fault: 'blocked_return_air', line: null, cut: 0, step: 0, fold: 0 });
  drawAll();
  auto = player(SCRIPT, {
    go: id => chart.go(id),
    // One step out when the next card follows this one on the chart, the whole chart for a jump.
    out: next => EDGES.some(([a, b]) => a === chart.at() && b === next) ? chart.peek() : chart.overview(),
    press: (id, selector) => chart.body(id).querySelector<HTMLElement>(selector)?.dispatchEvent(new MouseEvent('click', { bubbles: true })),
    end: () => { play(false); chart.overview(); },
  });
}
$('auto').onclick = () => play(!auto);
setInterval(() => { if (!paused) auto?.tick(.1); }, 100);
for (const type of ['pointerdown', 'wheel', 'keydown', 'touchstart'])
  addEventListener(type, e => {
    if (auto && (e as KeyboardEvent).code !== 'Space' && e.target !== $('auto')) play(false);
  }, { capture: true, passive: true });

// ---- Reset and the list of keys ---------------------------------------------
/** Plays every animation from its start. The card on screen, the choices and the typed values stay. */
function reset() {
  play(false);
  Object.assign(s, { tick: 0, step: 0, fold: 0, cut: 0, angle: .6, scaled: s.still, sorted: false });
  pause(false);
  drawAll();
}
$('reset').onclick = reset;
$('keysBtn').onclick = () => $<HTMLDialogElement>('keys').showModal();
addEventListener('keydown', e => {
  // Not with Ctrl (Ctrl + R reloads the page), and not while something is being typed or chosen.
  const t = e.target as Element;
  if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || document.querySelector('dialog[open]') || t.matches?.('input:not([type=range]), select, textarea')) return;
  if (e.key.toLowerCase() === 'r') reset();
  if (e.key === '?') $<HTMLDialogElement>('keys').showModal();
});

// ---- Setup ------------------------------------------------------------------
function warn(text: string) {
  s.warning = text;
  $('warning').textContent = text;
  $('warning').hidden = !text;
}
async function load(input: HTMLInputElement) {
  const file = input.files?.[0];
  if (!file) return;
  const said = $('setupSaid');
  try {
    const text = await file.text(), F = s.bundle.features;
    if (input.id === 'bundleFile') {
      const bundle = JSON.parse(text) as Bundle;
      if (!bundle.candidates || !bundle.features || Object.keys(bundle.candidates).length !== 8) throw new Error('This is not a presentation bundle (export_present.py makes one).');
      start(bundle); warn('');
    } else if (input.id === 'scalerFile') {
      const { mean, sd } = parseScaler(text, F);
      const differs = mean.some((v, i) => Math.abs(v - s.bundle.scaler.mean[i]) > 1e-9) || sd.some((v, i) => Math.abs(v - s.bundle.scaler.sd[i]) > 1e-9);
      for (const c of Object.values(s.bundle.candidates)) { c.mean = mean; c.sd = sd; }
      if (s.bundle.pca) { s.bundle.pca.mean = mean; s.bundle.pca.sd = sd; }
      if (differs) warn('The loaded mean and SD differ from the ones the models were trained with.');
    } else {
      if (!s.bundle.pca) throw new Error('This bundle has no PCA model.');
      const components = parsePca(text, F, s.bundle.pca.pca.components.length);
      const differs = components.some((c, k) => c.some((v, i) => Math.abs(v - s.bundle.pca!.pca.components[k][i]) > 1e-9));
      s.bundle.pca.pca.components = components;
      if (differs) warn('The loaded eigenvectors differ from the ones the PCA model was trained with.');
    }
    said.textContent = `Loaded ${file.name}.`;
    drawAll();
  } catch (error) { said.textContent = `Not loaded: ${(error as Error).message}`; }
  input.value = '';
}
for (const id of ['bundleFile', 'scalerFile', 'pcaFile']) $<HTMLInputElement>(id).addEventListener('change', e => void load(e.target as HTMLInputElement));
$('setupBtn').onclick = () => $<HTMLDialogElement>('settings').showModal();
$('theme').onclick = () => document.documentElement.dataset.theme = document.documentElement.dataset.theme === 'dark' ? '' : 'dark';

drawAll();
chart.render();

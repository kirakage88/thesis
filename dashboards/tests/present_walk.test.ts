// The typed trial, the Setup files and every card, without a browser.
import { describe, expect, it } from 'vitest';
import built from '../src/present/present_bundle.json';
import { followDeltaT, mark, parsePca, parseScaler, parseTrial, presets, randomTrial } from '../src/present/input';
import { card, trialScores, type Bundle, type State } from '../src/present/views';

const bundle = built as unknown as Bundle;
const F = bundle.features;
const first = presets(F, bundle.recorded)[0];
const state = (model = 0, kind: State['kind'] = 'fixed'): State => ({
  bundle, model, kind, window: 0, values: first.windows.map(r => [...r]), filled: first.windows.map(r => [...r]), source: first.label,
  still: false, cut: 0, pmvOn: false, h4view: 'a', pcaOn: false, dims: 2, angle: .6, fold: 3, step: 40, tick: 20, scaled: true, sorted: false, line: null, fault: 'blocked_return_air', warning: '',
});
const CARDS = ['traw', 'tcal', 'twin', 'tfeat', 'tz', 'tpca', 'tscore', 'ttrial', 'setup', 'pmv', 'h4', 'live', 'scale', 'pca', 'score', 'median', 'cmp', 'verdict', 'hdata', 'hfeat', 'ifeat', 'idata', 'grid', 'train', 'hs1', 'thr',
  'outer', 'train2', 'hs2', 'thr2', 'train19', 'hsout', 'fpr', 'final', 'iscore', 'tpr', 'auc', 'wilcox', 'pass'];

describe('the typed trial', () => {
  const d = F.indexOf('delta_t_mean'), i = F.indexOf('inlet_temp_mean'), o = F.indexOf('outlet_temp_mean');

  it('random values keep spreads at 0 or above and delta T = inlet - outlet', () => {
    for (let k = 0; k < 20; k++) for (const row of randomTrial(F, bundle.recorded)) {
      expect(row).toHaveLength(20);
      expect(row[d]).toBeCloseTo(row[i] - row[o], 9);
      F.forEach((f, n) => f.endsWith('_std') && expect(row[n]).toBeGreaterThanOrEqual(0));
    }
  });
  it('offers recorded trials and a blower imbalance that says it is made up', () => {
    const all = presets(F, bundle.recorded);
    expect(all.map(p => p.id)).toEqual(['pre', 'blocked_return_air', 'reduced_fan_speed', 'blower_imbalance']);
    expect(all[3].label).toContain('made up');
  });
  it('marks the direction of a change only', () => {
    expect([mark(2, 1), mark(0, 1), mark(1, 1)]).toEqual(['up', 'down', '']);
    const row = [...first.windows[0]];
    row[i] += 1;
    expect(followDeltaT(F, [row])[0][d]).toBeCloseTo(row[i] - row[o], 9);
  });
  it('reads a trial from CSV and JSON and refuses a short one', () => {
    const csv = [F.join(','), ...first.windows.map(r => r.join(','))].join('\n');
    expect(parseTrial(csv, F)).toEqual(first.windows);
    expect(parseTrial(JSON.stringify(first.windows), F)).toEqual(first.windows);
    expect(() => parseTrial(JSON.stringify(first.windows.slice(1)), F)).toThrow(/six windows/);
  });
});

describe('the Setup files', () => {
  it('reads mean and SD by feature name and refuses a wrong order', () => {
    const lines = F.map((f, k) => `${f},${bundle.scaler.mean[k]},${bundle.scaler.sd[k]}`);
    expect(parseScaler(['feature,healthy_mean,healthy_sd', ...lines].join('\n'), F)).toEqual(bundle.scaler);
    expect(() => parseScaler(['feature,healthy_mean,healthy_sd', ...[...lines].reverse()].join('\n'), F)).toThrow(/order/);
  });
  it('reads eigenvectors and skips the explained variance row', () => {
    const csv = ['feature,PC1,PC2', ...F.map((f, k) => `${f},${k},${-k}`), 'explained_variance,0.3,0.2'].join('\n');
    const two = parsePca(csv, F, 2);
    expect(two[0][5]).toBe(5);
    expect(two[1][5]).toBe(-5);
  });
});

describe('the cards', () => {
  it('draws every card for every candidate without a missing number', () => {
    for (let model = 0; model < 4; model++) for (const kind of ['fixed', 'tuned'] as const) for (const name of CARDS) {
      const html = card(name, state(model, kind));
      expect(html.length, name).toBeGreaterThan(40);
      expect(html, `${name} ${model} ${kind}`).not.toMatch(/NaN|undefined|Infinity/);
    }
  });
  it('with animations off, shows where each animation ends', () => {
    const s = { ...state(2), still: true, tick: 0, step: 0 };
    expect(card('median', s)).toContain('Sorted.');
    expect(card('thr', s)).not.toMatch(/height="0\.0" rx="4" fill="var\(--frost\)"(?![\s\S]*height="[1-9])/);
    expect(card('hs1', s)).toContain('Scores of unit 1 to 20');
    expect(card('grid', s)).toContain('Chosen: ');
    expect(card('fpr', s)).toContain('units 1 to 20');
    expect(card('hfeat', s)).toContain('The 20 features of window 1');
  });
  it('draws every H4 part and both H3 versions', () => {
    for (const h4view of ['a', 'temperature', 'rh', 'period', 'site']) expect(card('h4', { ...state(), h4view })).not.toMatch(/NaN|undefined|Infinity/);
    expect(card('pmv', { ...state(), pmvOn: true })).toContain('17 features');
  });
  it('goes from one tree to a forest to its average', () => {
    const at = (tick: number) => card('final', { ...state(0), tick });
    expect(at(10)).toContain('One tree');
    expect(at(85)).toContain('a forest');
    expect(at(165)).toContain('Average path length');
    expect(at(165)).toContain('high anomaly score');
    expect(at(335)).toContain('low anomaly score');
  });
  it('shows the RBF kernel in three steps', () => {
    const at = (tick: number) => card('final', { ...state(1), tick });
    expect(at(10)).toContain('1. A straight line');
    expect(at(60)).toContain('2. The RBF kernel');
    expect(at(120)).toContain('3. A flat plane');
    expect(at(160)).toContain('closed curve');
  });
  it('zooms from the network into one neuron, then shows the loss', () => {
    const at = (tick: number) => card('final', { ...state(3), tick });
    expect(at(70)).toContain('Zooming into one neuron');
    expect(at(120)).toContain('perceptron');
    expect(at(120)).toContain('z = w₁x₁ + w₂x₂ + w₃x₃ + b');
    expect(at(120)).toContain('ReLU(z) = max(0, z)');
    expect(at(180)).toContain('Loss: how far');
    expect(at(260)).toContain('anomaly score');
  });
  it('gives the best line of the AUC step beside the 95th percentile', () => {
    const html = card('auc', state(2));
    expect(html).toContain('Best on the ROC curve');
    expect(html).toContain('data-bestline');
  });
  it('a changed value changes the score', () => {
    const s = state(2), before = trialScores(s).trial;
    s.values.forEach(r => r[F.indexOf('current_mean')] *= 2);
    expect(trialScores(s).trial).toBeGreaterThan(before);
  });
  it('PCA applies only to the best candidate', () => {
    const [name, kind] = bundle.pca!.of.split('_');
    const s = state(['iforest', 'ocsvm', 'gmm', 'autoencoder'].indexOf(name), kind as State['kind']);
    s.pcaOn = true;
    expect(card('score', s)).toContain('with PCA');
    s.model = (s.model + 1) % 4;
    expect(card('score', s)).not.toContain('with PCA');
  });
});

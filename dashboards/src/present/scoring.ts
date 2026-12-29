// The four H2 models, computed in the page as scikit-learn and torch compute them. Higher = more abnormal.
// Each function also returns what happened on the way, which the Scoring screen draws.

export type Forest = { samples: number; trees: [number[], number[], number[], number[], number[]][] };
export type Svm = { vectors: number[][]; alpha: number[]; gamma: number; intercept: number };
export type Mixture = { weights: number[]; means: number[][]; factors: number[][][]; covariance: string };
export type Net = { layers: { weight: number[][]; bias: number[] }[] };
export type Projection = { mean: number[]; components: number[][] };

export type Candidate = {
  model: 'iforest' | 'ocsvm' | 'gmm' | 'autoencoder';
  mean: number[]; sd: number[]; tau95: number; tpr95: number; fpr95: number;
  params: Forest | Svm | Mixture | Net;
  pca?: Projection;
};

export type Split = { feature: number; value: number; threshold: number; left: boolean };
export type Detail =
  | { model: 'iforest'; depths: number[]; path: Split[] }
  | { model: 'ocsvm'; nearest: { kernel: number; weight: number }[]; sum: number; intercept: number }
  | { model: 'gmm'; parts: { distance: number; log: number }[] }
  | { model: 'autoencoder'; input: number[]; rebuilt: number[] };

const dot = (a: number[], b: number[]) => a.reduce((s, v, i) => s + v * b[i], 0);

/** z = (value - mean) / SD, then the principal components if there is a projection. */
export function prepare(window: number[], mean: number[], sd: number[], pca?: Projection | null): number[] {
  const z = window.map((v, i) => (v - mean[i]) / sd[i]);
  if (!pca) return z;
  const centred = z.map((v, i) => v - pca.mean[i]);
  return pca.components.map(c => dot(c, centred));
}

/** Average path length of an unsuccessful search among n points (scikit-learn's c(n)). */
function expected(n: number): number {
  if (n <= 1) return 0;
  if (n === 2) return 1;
  return 2 * (Math.log(n - 1) + 0.5772156649015329) - (2 * (n - 1)) / n;
}

function forest(f: Forest, x: number[]): { score: number; detail: Detail } {
  const single = x.map(Math.fround); // scikit-learn's trees read float32
  const depths: number[] = [];
  let path: Split[] = [];
  f.trees.forEach(([feature, threshold, left, right, size], i) => {
    let node = 0, edges = 0;
    const walked: Split[] = [];
    while (left[node] !== -1) {
      const k = feature[node], goLeft = single[k] <= threshold[node];
      if (i === 0) walked.push({ feature: k, value: single[k], threshold: threshold[node], left: goLeft });
      node = goLeft ? left[node] : right[node];
      edges++;
    }
    depths.push(edges + expected(size[node]));
    if (i === 0) path = walked;
  });
  const mean = depths.reduce((a, b) => a + b, 0) / depths.length;
  return { score: 2 ** (-mean / expected(f.samples)), detail: { model: 'iforest', depths, path } };
}

function svm(m: Svm, x: number[]): { score: number; detail: Detail } {
  const kernel = m.vectors.map(v => Math.exp(-m.gamma * v.reduce((s, a, i) => s + (a - x[i]) ** 2, 0)));
  const sum = dot(kernel, m.alpha);
  const nearest = kernel.map((k, i) => ({ kernel: k, weight: m.alpha[i] })).sort((a, b) => b.kernel * b.weight - a.kernel * a.weight).slice(0, 12);
  return { score: -(sum + m.intercept), detail: { model: 'ocsvm', nearest, sum, intercept: m.intercept } };
}

function mixture(m: Mixture, x: number[]): { score: number; detail: Detail } {
  const d = x.length;
  const parts = m.weights.map((w, k) => {
    const P = m.factors[k], mu = m.means[k];
    let distance = 0, half = 0;
    for (let j = 0; j < d; j++) {
      let y = 0;
      for (let i = 0; i < d; i++) y += (x[i] - mu[i]) * P[i][j];
      distance += y * y;
      half += Math.log(P[j][j]);
    }
    return { distance, log: Math.log(w) - 0.5 * (d * Math.log(2 * Math.PI) + distance) + half };
  });
  const top = Math.max(...parts.map(p => p.log));
  const total = top + Math.log(parts.reduce((s, p) => s + Math.exp(p.log - top), 0));
  return { score: -total, detail: { model: 'gmm', parts } };
}

function network(net: Net, x: number[]): { score: number; detail: Detail } {
  const input = x.map(Math.fround);
  let a = input;
  net.layers.forEach((l, i) => {
    a = l.weight.map((row, j) => dot(row, a) + l.bias[j]);
    if (i < net.layers.length - 1) a = a.map(v => Math.max(0, v));
  });
  const score = a.reduce((s, v, i) => s + (v - input[i]) ** 2, 0) / input.length;
  return { score, detail: { model: 'autoencoder', input, rebuilt: a } };
}

/** One window of 20 feature values, in the bundle's order. */
export function score(c: Candidate, window: number[]): { score: number; detail: Detail } {
  const x = prepare(window, c.mean, c.sd, c.pca);
  if (c.model === 'iforest') return forest(c.params as Forest, x);
  if (c.model === 'ocsvm') return svm(c.params as Svm, x);
  if (c.model === 'gmm') return mixture(c.params as Mixture, x);
  return network(c.params as Net, x);
}

export function median(values: number[]): number {
  const s = [...values].sort((a, b) => a - b), n = s.length >> 1;
  return s.length % 2 ? s[n] : (s[n - 1] + s[n]) / 2;
}

/** A trial: six windows. Its score is the median of the six window scores. */
export function trial(c: Candidate, windows: number[][]): { windows: number[]; score: number; anomaly: boolean } {
  const each = windows.map(w => score(c, w).score), middle = median(each);
  return { windows: each, score: middle, anomaly: middle > c.tau95 };
}

/** PMV by ISO 7730 with the constants of H3: 1.1 met, 0.7 clo, radiant = air temperature, 0.1 m/s. */
export function pmv(ta: number, rh: number, speed = 0.1): number {
  const vapour = rh * 10 * Math.exp(16.6536 - 4030.183 / (ta + 235));
  const clothing = 0.155 * 0.7, met = 1.1 * 58.15;
  const factor = clothing <= 0.078 ? 1 + 1.29 * clothing : 1.05 + 0.645 * clothing;
  const forced = 12.1 * Math.sqrt(speed), air = ta + 273, radiant = ((ta + 273) / 100) ** 4;
  const p1 = clothing * factor, p2 = p1 * 3.96, p3 = p1 * 100, p4 = p1 * air, p5 = 308.7 - 0.028 * met + p2 * radiant;
  const first = air + (35.5 - ta) / (3.5 * (6.45 * clothing + 0.1));
  let next = first / 100, last = first / 50, heat = forced;
  for (let i = 0; i < 200 && Math.abs(next - last) > 0.00015; i++) {
    last = (last + next) / 2;
    heat = Math.max(forced, 2.38 * Math.abs(100 * last - air) ** 0.25);
    next = (p5 + p4 * heat - p2 * last ** 4) / (100 + p3 * heat);
  }
  const surface = 100 * next - 273;
  const losses = 3.05e-3 * (5733 - 6.99 * met - vapour) + Math.max(0, 0.42 * (met - 58.15)) + 1.7e-5 * met * (5867 - vapour)
    + 0.0014 * met * (34 - ta) + 3.96 * factor * (next ** 4 - radiant) + factor * heat * (surface - ta);
  return (0.303 * Math.exp(-0.036 * met) + 0.028) * (met - losses);
}

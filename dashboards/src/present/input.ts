// The typed trial (6 windows x features) and the files the Setup page reads. No DOM here.

export type Recorded = { fault: string; phase: string; windows: number[][] };
export type Preset = { id: string; label: string; windows: number[][] };

const copy = (w: number[][]) => w.map(r => [...r]);

/** delta T follows inlet minus outlet, window by window. */
export function followDeltaT(features: string[], windows: number[][]): number[][] {
  const i = features.indexOf('inlet_temp_mean'), o = features.indexOf('outlet_temp_mean'), d = features.indexOf('delta_t_mean');
  return windows.map(row => row.map((v, f) => f === d ? row[i] - row[o] : v));
}

/** A recorded pre trial plus small noise. Spreads stay at 0 or above. */
export function randomTrial(features: string[], recorded: Recorded[], random: () => number = Math.random): number[][] {
  const pre = recorded.filter(r => r.phase === 'pre');
  const all = pre.flatMap(r => r.windows);
  const spread = features.map((_, f) => {
    const mean = all.reduce((s, w) => s + w[f], 0) / all.length;
    return Math.sqrt(all.reduce((s, w) => s + (w[f] - mean) ** 2, 0) / Math.max(1, all.length - 1));
  });
  const base = pre[Math.floor(random() * pre.length)].windows;
  const noisy = base.map(row => row.map((v, f) => {
    const x = v + (random() - 0.5) * 0.5 * spread[f];
    return features[f].endsWith('_std') ? Math.max(0, x) : x;
  }));
  return followDeltaT(features, noisy);
}

/** Recorded trials as they are, and one made-up blower imbalance (there is no recording of it yet). */
export function presets(features: string[], recorded: Recorded[]): Preset[] {
  const out: Preset[] = [];
  const first = (phase: string, fault?: string) => recorded.find(r => r.phase === phase && (!fault || r.fault === fault));
  const pre = first('pre');
  if (pre) out.push({ id: 'pre', label: 'Normal: a recorded pre trial', windows: copy(pre.windows) });
  for (const [fault, name] of [['blocked_return_air', 'Blocked return air'], ['reduced_fan_speed', 'Reduced fan speed']]) {
    const post = first('post', fault);
    if (post) out.push({ id: fault, label: `${name}: a recorded post trial`, windows: copy(post.windows) });
  }
  if (pre) {
    const factor: Record<string, number> = { vib_rms: 1.8, vib_kurtosis: 0.8, vib_peak_freq: 1.1 };
    out.push({ id: 'blower_imbalance', label: 'Blower imbalance: made up', windows: pre.windows.map(r => r.map((v, f) => v * (factor[features[f]] ?? 1))) });
  }
  return out;
}

export type Mark = 'up' | 'down' | '';
/** Higher than the filled value, lower, or the same. Direction only, not good or bad. */
export const mark = (now: number, filled: number): Mark => now > filled + 1e-9 ? 'up' : now < filled - 1e-9 ? 'down' : '';

function table(text: string): string[][] {
  return text.trim().split(/\r?\n/).map(line => line.split(',').map(c => c.trim().replace(/^"|"$/g, '')));
}
function number(value: unknown, what: string): number {
  const n = typeof value === 'number' ? value : typeof value === 'string' && value.trim() !== '' ? Number(value) : NaN;
  if (!Number.isFinite(n)) throw new Error(`${what} is not a number`);
  return n;
}
function sameNames(found: string[], features: string[]): void {
  if (found.length !== features.length || found.some((f, i) => f !== features[i]))
    throw new Error(`The ${features.length} features must be named and in this order: ${features.join(', ')}`);
}

/** CSV or JSON with the columns of A2_scaler.csv: feature, healthy_mean, healthy_sd. */
export function parseScaler(text: string, features: string[]): { mean: number[]; sd: number[] } {
  let rows: Record<string, unknown>[];
  if (text.trim().startsWith('[')) rows = JSON.parse(text);
  else {
    const [head, ...body] = table(text);
    rows = body.map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
  }
  sameNames(rows.map(r => String(r.feature)), features);
  const sd = rows.map(r => number(r.healthy_sd, `SD of ${r.feature}`));
  if (sd.some(v => v <= 0)) throw new Error('Every SD must be above 0');
  return { mean: rows.map(r => number(r.healthy_mean, `Mean of ${r.feature}`)), sd };
}

/** CSV or JSON with the columns of E1_pca_loadings.csv: feature, PC1, PC2, ... Returns component x feature. */
export function parsePca(text: string, features: string[], components: number): number[][] {
  let rows: Record<string, unknown>[];
  if (text.trim().startsWith('[')) rows = JSON.parse(text);
  else {
    const [head, ...body] = table(text);
    rows = body.map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
  }
  rows = rows.filter(r => r.feature !== 'explained_variance');
  sameNames(rows.map(r => String(r.feature)), features);
  return Array.from({ length: components }, (_, k) => rows.map(r => number(r[`PC${k + 1}`], `PC${k + 1} of ${r.feature}`)));
}

/** A trial from a file: CSV with the feature names as header and 6 rows, or JSON (6 arrays, or {feature: [6]}). */
export function parseTrial(text: string, features: string[]): number[][] {
  let rows: unknown[][];
  const t = text.trim();
  if (t.startsWith('[') || t.startsWith('{')) {
    const data = JSON.parse(t);
    rows = Array.isArray(data) ? data.map(r => Array.isArray(r) ? r : features.map(f => r[f]))
      : Array.from({ length: 6 }, (_, w) => features.map(f => data[f]?.[w]));
  } else {
    const [head, ...body] = table(t);
    const at = features.map(f => head.indexOf(f));
    if (at.includes(-1)) throw new Error(`Missing columns: ${features.filter((_, i) => at[i] < 0).join(', ')}`);
    rows = body.map(r => at.map(i => r[i]));
  }
  if (rows.length !== 6) throw new Error(`A trial has six windows, the file has ${rows.length}`);
  return rows.map((r, w) => {
    if (r.length !== features.length) throw new Error(`Window ${w + 1} has ${r.length} values, ${features.length} are needed`);
    return r.map((v, f) => number(v, `${features[f]} in window ${w + 1}`));
  });
}

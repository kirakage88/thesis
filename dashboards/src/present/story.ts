// The cards that tell the story around the models: set-up, raw signals, fault injection, H3 and H4.
import { pmv, score } from './scoring';
import { axis, dot, FAULTS, LABELS, modelBar, n, note, pauseButton, pct, rect, scoresOf, seg, svg, text, trialScores, vline, candidate, type Row, type State } from './views';

const line = (x1: number, y1: number, x2: number, y2: number, extra = 'stroke="var(--ink)" stroke-width="2"') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${extra}/>`;

const old = (s: State, h: string) => s.bundle.stale.includes(h) ? `<p class="note down">The ${h} results are older than the H2 results: run it again, then export.</p>` : '';

// ---- set-up ------------------------------------------------------------------
export function setupCard(s: State): string {
  const node = (x: number, y: number, w: number, name: string, what: string[]) =>
    rect(x, y, w, 26 + what.length * 19, 'var(--panel)', 'stroke="var(--deep)" stroke-width="2"') + `<text x="${x + 10}" y="${y + 19}" style="font-weight:700">${name}</text>` + what.map((t, i) => text(x + 10, y + 39 + i * 19, t)).join('');
  /* ESP-NOW: a dashed line from each node to the receiver, with a packet moving along it. */
  const radio = (x: number, y: number, k: number) => {
    const at = s.still ? .5 : ((s.tick + k * 7) % 25) / 25;
    return line(x, y, 690, 62, 'stroke="var(--deep)" stroke-width="2" stroke-dasharray="6 6"') + dot(x + (690 - x) * at, y + (62 - y) * at, 6, 'var(--test)');
  };
  const probe = (x: number, y: number, t: string, tx: number, ty: number) => dot(x, y, 7, 'var(--test)', 'stroke="var(--ink)" stroke-width="2"') + text(tx, ty, t);
  return svg(
    radio(150, 260, 0) + radio(455, 250, 1) + radio(470, 130, 2) + radio(720, 238, 3) +
    text(20, 22, 'Room: cooling, 20 °C, maximum fan, louver fixed, doors and windows closed') +
    rect(210, 62, 300, 100, 'var(--panel)', 'stroke="var(--ink)" stroke-width="2"') + text(360, 80, 'return air in', 'middle') +
    rect(232, 140, 256, 12, 'var(--well)', 'stroke="var(--ink)"') + text(360, 134, 'indoor unit (split type)', 'middle') +
    [270, 330, 390, 450].map(x => line(x, 160, x - 12, 188, 'stroke="var(--deep)" stroke-width="3" opacity=".6"')).join('') +
    probe(250, 70, 'C inlet', 262, 98) + probe(360, 115, 'B coil', 372, 119) + probe(262, 152, 'A outlet', 214, 182) +
    probe(505, 110, '', 0, 0) + probe(360, 192, '', 0, 0) + probe(62, 222, '', 0, 0) +
    node(20, 232, 190, 'Ambient node', ['BME280: 10 Hz', '3 × DS18B20: 1 Hz', 'left, half room height']) +
    node(290, 214, 170, 'Airflow node', ['anemometer: 10 Hz', 'within 0.5 m of louver']) +
    node(520, 108, 170, 'Vibration node', ['MPU6500: 100 Hz', 'right side of unit']) +
    node(650, 216, 180, 'Current node', ['SCT-013: 10 Hz', 'at the electrical panel']) +
    node(690, 34, 100, 'Receiver', ['ESP32-C3']) + line(790, 56, 830, 56) + text(836, 52, 'USB') + text(836, 72, 'laptop') +
    text(20, 340, 'Four nodes send over ESP-NOW to one receiver. The laptop saves one folder of CSV files per 60-s trial.'),
    'The indoor unit, the four sensor nodes with their sampling rates, and the ESP-NOW link to the receiver and laptop');
}

// ---- raw signals to features ------------------------------------------------
export function signalsCard(s: State, injected: boolean): string {
  const g = s.bundle.signals;
  if (!g) return note('No raw trial in this bundle: export_present.py reads it from experiment/data.');
  const x0 = 118, x1 = 620, step = (x1 - x0) / 6;
  /* The windows are cut one after another, then the features of the chosen one are read out. */
  const cuts = s.still ? 6 : Math.min(6, Math.floor(s.tick / 5));
  const rows: [string, [number[], string][]][] = [
    ['Room temp °C', [[g.ambient_temp, 'var(--deep)']]], ['Humidity %', [[g.ambient_rh, 'var(--deep)']]],
    ['Probes °C', [[g.inlet, 'var(--test)'], [g.coil, 'var(--down)'], [g.outlet, 'var(--deep)']]],
    ['Current A', [[g.current, 'var(--deep)']]], ['Vibration m/s²', [[g.vibration, 'var(--deep)']]], ['Airflow m/s', [[g.airflow, 'var(--deep)']]],
  ];
  const traces = rows.map(([name, series], i) => {
    const y = 22 + i * 49, all = series.flatMap(v => v[0]), lo = Math.min(...all), hi = Math.max(...all);
    const key = series.length > 1 ? `<text x="${x0 - 8}" y="${y + 41}" text-anchor="end" style="font-size:13px"><tspan style="fill:var(--test)">in</tspan> <tspan style="fill:var(--down)">coil</tspan> <tspan style="fill:var(--deep)">out</tspan></text>` : '';
    return text(x0 - 8, y + 25, name, 'end') + key + series.map(([values, colour]) => `<polyline fill="none" stroke="${colour}" stroke-width="1.4" points="${values.map((v, k) => `${(x0 + k / (values.length - 1) * (x1 - x0)).toFixed(1)},${(y + 42 - (v - lo) / (hi - lo || 1) * 40).toFixed(1)}`).join(' ')}"/>`).join('');
  }).join('');
  const bands = rect(x0 + s.cut * step, 14, step, 304, 'var(--frost)', `opacity="${cuts === 6 ? .55 : 0}"`);
  const marks = Array.from({ length: cuts }, (_, i) => line(x0 + i * step, 14, x0 + i * step, 318, 'stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 4"') + `<g data-cut="${i}" style="cursor:pointer">${rect(x0 + i * step + 4, 322, step - 8, 22, i === s.cut ? 'var(--button)' : 'var(--panel)')}<text x="${x0 + (i + .5) * step}" y="338" text-anchor="middle" style="fill:${i === s.cut ? 'var(--on-button)' : 'var(--ink)'}">W${i + 1}</text></g>`).join('');
  const values = cuts === 6 ? s.bundle.features.map((f, i) => `<g style="font-size:14px">${text(640, 32 + i * 15.4, LABELS[f] ?? f)}${text(890, 32 + i * 15.4, n(g.windows[s.cut][i], 3), 'end')}</g>`).join('') : '';
  return `<div class="tools"><h3 class="fold">60 s → 6 windows of 10 s → 20 features each</h3>${pauseButton}</div>` +
    svg(bands + traces + marks + text(640, 14, cuts === 6 ? `The 20 features of window ${s.cut + 1}` : 'Cutting into windows…') + values, 'The raw signals of one trial cut into six windows, and the features of one window', 350) +
    note(`A recorded pre trial (${g.trial.split('/')[0]}, an injected unit), calibrated. ${injected ? 'Injected trials take the same steps and are scaled with the healthy mean and SD, never their own.' : 'No scaling yet: it is fitted inside each fold, on the training units only.'}`);
}

// ---- fault injection ---------------------------------------------------------
const PHASES: [string, string][] = [['pre', 'Pre: normal'], ['post', 'Post: fault on'], ['recovery', 'Recovery: fault removed']];
export function timelineCard(s: State): string {
  const units = [...new Set(scoresOf(s).injected.map(r => r[4]))];
  const rows = scoresOf(s).injected.filter(r => r[0] === s.fault), c = candidate(s);
  const fault = { blocked_return_air: 'the return air intake is blocked', reduced_fan_speed: 'the fan is set below maximum', blower_imbalance: 'a 2.2 g weight goes on one end of the blower' }[s.fault];
  const at = s.still ? 1 : (s.tick % 90) / 75, x0 = 70, width = 260;
  const bar = PHASES.map(([, name], i) => rect(x0 + i * (width + 20), 10, width, 34, i === 1 ? 'var(--test)' : 'var(--deep)', 'opacity=".3"') + text(x0 + i * (width + 20) + width / 2, 32, `${name} (20 trials)`, 'middle')).join('') +
    dot(x0 + Math.min(1, at) * (3 * width + 40), 52, 8, 'var(--ink)') + text(x0 + width + 10, 68, '▲ fault added', 'middle') + text(x0 + 2 * width + 30, 68, '▲ removed', 'middle');
  const a = axis([...rows.map(r => r[3]), c.tau95], 90, 300);
  const y = (v: number) => 390 - a.map(v);
  const points = PHASES.map(([phase], i) => units.map((u, j) => rows.filter(r => r[1] === phase && r[4] === u).map((r, k, all) => {
    const x = x0 + i * (width + 20) + 6 + (k + .5) / all.length * (width - 12);
    return (s.still || (x - x0) / (3 * width + 40) <= at) ? dot(x, y(r[3]), 3.5, ['var(--deep)', 'var(--test)', 'var(--muted)'][j % 3]) : '';
  }).join('')).join('')).join('');
  return modelBar(s, pauseButton) + seg('fault', FAULTS, s.fault, 'Fault') +
    svg(bar + points + line(x0, y(c.tau95), x0 + 3 * width + 40, y(c.tau95), 'stroke="var(--down)" stroke-width="3"') + text(x0 - 6, y(c.tau95) + 4, 'line', 'end') +
      text(x0, 322, `Scores of the three units (${units.length} colours) in trial order. In the fault phase, ${fault}.`) + text(x0, 342, `3 units × 3 faults × 3 phases × 20 trials = ${units.length * 180} trials. 5-minute warm-up first.`),
      'Each injected unit is recorded before, during and after a fault', 350) +
    note('Three residential units, never used for training. The scores are simulated.');
}

// ---- H3: PMV in place of the four ambient features ---------------------------
const interval = (lo: number, mid: number, hi: number, limit: number, limitName: string, y: number, show: (v: number) => string) => {
  const a = axis([lo, hi, limit, 0], 90, 810);
  return a.ticks(y) + line(a.map(lo), y - 22, a.map(hi), y - 22, 'stroke="var(--deep)" stroke-width="6"') + dot(a.map(mid), y - 22, 9, 'var(--deep)') +
    vline(a.map(limit), y - 66, y, limitName) + text(a.map(mid), y - 36, show(mid), 'middle');
};
export function pmvValues(s: State, w: number[]): number[] {
  const F = s.bundle.features, value = pmv(w[F.indexOf('ambient_temp_mean')], w[F.indexOf('ambient_rh_mean')]);
  return [value, ...w.filter((_, i) => !F[i].startsWith('ambient_'))];
}
export function pmvCard(s: State): string {
  const F = s.bundle.features, c = s.bundle.pmv, result = s.bundle.h3.results?.[0];
  if (!c || !result) return note('No H3 results in this bundle: run h3.py after h2.py.');
  const best = s.bundle.best, raw = s.bundle.candidates[best];
  const use = s.pmvOn ? c : raw;
  const each = s.values.map(w => score(use, s.pmvOn ? pmvValues(s, w) : w).score);
  const trial = trialScores({ ...s, pcaOn: false, model: ['iforest', 'ocsvm', 'gmm', 'autoencoder'].indexOf(best.split('_')[0]), kind: best.split('_')[1] as State['kind'] }).trial;
  const shown = s.pmvOn ? [...each].sort((x, y) => x - y).slice(2, 4).reduce((x, y) => x + y) / 2 : trial;
  const cell = (w: number[], f: string) => n(w[F.indexOf(f)], 2);
  const table = `<table><tr><th></th>${[1, 2, 3, 4, 5, 6].map(i => `<th>W${i}</th>`).join('')}</tr>${['ambient_temp_mean', 'ambient_temp_std', 'ambient_rh_mean', 'ambient_rh_std'].map(f => `<tr${s.pmvOn ? ' class="gone"' : ''}><th>${LABELS[f]}</th>${s.values.map(w => `<td>${cell(w, f)}</td>`).join('')}</tr>`).join('')}<tr><th>PMV</th>${s.values.map(w => `<td><b>${s.pmvOn ? n(pmvValues(s, w)[0], 2) : '–'}</b></td>`).join('')}</tr></table>`;
  const supported = String(result.verdict);
  return old(s, 'H3') + `<div class="tools">${seg('pmv', [['0', '4 ambient features'], ['1', '1 PMV value']], s.pmvOn ? '1' : '0', 'Ambient features')}<b>${s.pmvOn ? 17 : 20} features · trial score ${n(shown)} · line ${n(use.tau95)} · ${shown > use.tau95 ? '▲ anomaly' : '✓ normal'}</b></div>` +
    table + svg(text(20, 18, 'H3: AUC with PMV minus AUC with the raw features, 95% bootstrap interval. Supported only if all of it is above 0.') +
      interval(Number(result.lower95), Number(result.delta_auc), Number(result.upper95), 0, '0', 120, v => n(v)) +
      text(20, 165, `AUC ${n(Number(result.auc_raw))} raw, ${n(Number(result.auc_pmv))} PMV: ${supported.toLowerCase()}`), 'The difference in AUC and its interval', 180) +
    note('ISO 7730 PMV from each window’s mean temperature and humidity: 1.1 met, 0.7 clo, radiant = air temperature, air speed 0.1 m/s. Best candidate only, on simulated data.');
}

// ---- H4: other units, and what else moves the score ---------------------------
const H4_VIEWS: [string, string][] = [['a', 'H4a: false alarms'], ['temperature', 'Temperature'], ['rh', 'Humidity'], ['period', 'Time of day'], ['site', 'Site']];
export function h4Card(s: State): string {
  const { a, units, b, visits } = s.bundle.h4;
  const bar = old(s, 'H4') + seg('h4', H4_VIEWS, s.h4view, 'H4 part');
  if (!a || !units || !b || !visits) return bar + note('No H4 results in this bundle: run h4.py after h2.py.');
  if (s.h4view === 'a') {
    const r = a[0], most = Math.max(1, ...units.map(u => Number(u.flagged_out)));
    const bars = units.map((u, i) => rect(30 + i * 42, 130 - Number(u.flagged_out) / most * 90, 34, Number(u.flagged_out) / most * 90 + 2, 'var(--test)') + text(47 + i * 42, 122 - Number(u.flagged_out) / most * 90, String(u.flagged_out), 'middle') + text(47 + i * 42, 150, String(i + 1), 'middle')).join('');
    return bar + svg(text(20, 18, 'False alarms per unit when that unit was not trained on') + bars +
      text(20, 185, `Unseen units ${pct(Number(r.fpr_out))} − its own units ${pct(Number(r.fpr_in))} = gap ${pct(Number(r.delta_fpr))}, 90% bootstrap interval over units`) +
      interval(100 * Number(r.lower90), 100 * Number(r.delta_fpr), 100 * Number(r.upper90), 5, '5 points', 290, v => n(v, 2)) +
      text(20, 340, `Supported if the whole interval is at or below 5 points: ${String(r.verdict).toLowerCase()}`), 'The gap in false alarm rate between unseen and seen units', 350) +
      note('Does the model work on a unit it has never seen? Simulated data.');
  }
  const found = b.filter(r => String(r.item).toLowerCase().includes({ temperature: 'temperature', rh: 'humidity', period: 'afternoon', site: 'sbm' }[s.h4view as 'rh']));
  const score95 = visits.map(v => Number(v.score)), sy = axis(score95, 50, 290), y = (v: number) => 340 - sy.map(v);
  let plot: string;
  if (s.h4view === 'temperature' || s.h4view === 'rh') {
    const xs = axis(visits.map(v => Number(v[s.h4view])), 90, 850);
    plot = visits.map(v => dot(xs.map(Number(v[s.h4view])), y(Number(v.score)), 6, 'var(--deep)', 'opacity=".75"')).join('') + xs.ticks(296);
  } else {
    const key = s.h4view as 'period' | 'site', groups = [...new Set(visits.map(v => String(v[key])))];
    plot = groups.map((g, i) => { const x = 250 + i * 400; return visits.filter(v => String(v[key]) === g).map((v, k) => dot(x + (k % 9) * 9 - 36, y(Number(v.score)), 5, 'var(--deep)', 'opacity=".7"')).join('') + text(x, 318, g, 'middle'); }).join('');
  }
  const said = (r: Row) => `${r.item}: ${n(Number(r.estimate), 2)} (95% interval ${n(Number(r.lower95), 2)} to ${n(Number(r.upper95), 2)})`;
  return bar + svg(plot + [sy.lo, sy.hi].map(v => text(4, y(v) + 4, n(v, 1))).join('') + text(4, 22, 'visit score') + found.map((r, i) => text(120, 22 + i * 20, said(r))).join(''), 'Visit scores of healthy units against one possible confound', 350) +
    note(`One dot per healthy visit (${visits.length}). Description only, no pass rule. Simulated data.`);
}

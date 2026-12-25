// The online dashboard: rows from Supabase -> what the pages show.
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { createCloud, type Rows } from '../src/dashboard/cloud';
import { Dashboard } from '../src/dashboard/Dashboard';
import { factsOf, when } from '../src/dashboard/Alerts';
import { plotsOf } from '../src/dashboard/Overview';
import { sampleData } from '../src/dashboard/sample';
import { source } from '../src/dashboard/source';
import { button, click, find, goTo, show, type } from './show';

const NOW = new Date(2027, 0, 8, 14, 0, 0).getTime(), iso = (ago: number) => new Date(NOW - ago * 1000).toISOString();
const seconds = (n: number, step = 1, from = 0) => Array.from({ length: n }, (_, i) => from + (n - 1 - i) * step);
const reading = (ago: number, more = {}) => ({ unit_id: 'S106-1', measured_at: iso(ago), room_temp: 24, humidity: 55, inlet_temp: 24, outlet_temp: 12, coil_temp: 8, current_amps: 5, vibration: 0.3, air_speed: 4, ...more });
const NAMES = ['ambient_temp_mean', 'outlet_temp_mean', 'current_std', 'current_slope', 'vib_rms', 'airflow_mean'];
const window = (ago: number, more = {}) => ({ unit_id: 'S106-1', started_at: iso(ago), ...Object.fromEntries(NAMES.map(n => [n, 1])), ...more });
const score = (ago: number, minute: number | null, model_id = 1) => ({ unit_id: 'S106-1', started_at: iso(ago), model_id, window_score: 30, minute_score: minute });
const units = ['S104-1', 'S106-1', 'E402-1'].map(id => ({ id }));
const models = [{ id: 1, name: 'Autoencoder', lowest_healthy: 10, alert_limit: 50 }, { id: 2, name: 'Gaussian Mixture', lowest_healthy: 0, alert_limit: 100 }];
const features = NAMES.map((name, i) => ({ name, sensor_group: (['ambient', 'thermal', 'current', 'current', 'vibration', 'airflow'] as const)[i], healthy_mean: name === 'outlet_temp_mean' ? -2 : 0.5, healthy_sd: 1, usual_low: 0, usual_high: 2 }));
const readings = seconds(60).map(ago => reading(ago));
/** The unit in the room, scored: 30 is halfway between the lowest healthy trial and the limit of the first model. */
const scored: Partial<Rows> = { units, models, features, seen: [{ unit_id: 'S106-1', measured_at: iso(0) }], readings, windows: seconds(12, 10, 10).map(a => window(a)), scores: seconds(12, 10, 10).flatMap(a => [score(a, 30), score(a, 30, 2)]), minutes: [{ unit_id: 'S106-1', model_id: 1, minute: iso(60), score: 30 }] };
const made = (rows: Partial<Rows>, model = 0, now = NOW) => { const c = createCloud(); c.add(rows, NOW); return c.data(model, true, now); };
const s106 = (d: ReturnType<typeof made>) => d.units.find(u => u.id === 'S106-1')!;

let hide = async () => {};
beforeEach(() => { localStorage.clear(); localStorage.setItem('guide', 'seen'); location.hash = ''; });
afterEach(async () => { await hide(); hide = async () => {}; vi.unstubAllGlobals(); source.set(sampleData()); });
const PAGES = ['overview', 'map', 'map/engg/2', 'units', 'alerts', 'history', 'setup'];
async function everyPage() { for (const page of PAGES) { await goTo(page); expect(find('main h1')).toBeTruthy(); expect(document.body.textContent).not.toMatch(/NaN|undefined|Infinity/); } }

test('without a connection every drawn unit is listed as offline, and nothing is made up', async () => {
  const data = createCloud().data(0, false);
  expect(data.units.length).toBe(16);
  expect(data.units.every(u => u.status === 'offline' && u.history.length === 0)).toBe(true);
  expect(data.notices).toEqual([]);
  source.set(data);
  hide = await show(<Dashboard />);
  expect(document.body.textContent).toContain('Not connected');
  expect(document.body.textContent).not.toContain('Sample data');
  await everyPage();
});

test('one unit is live and the others are offline', async () => {
  const data = made(scored), u = s106(data);
  expect(data.units.map(x => [x.id, x.status])).toEqual([['S104-1', 'offline'], ['S106-1', 'normal'], ['E402-1', 'offline']]);
  expect(data.ranked[0]).toBe(u);
  expect(u.live!.main.at(-1)).toBeCloseTo(0.5);
  expect(u.channels.ambient[0].values).toEqual(Array(60).fill(24));
  expect(u.figures.thermal[3].value).toBe(12);
  expect(u.figures.current[2].value).toBe(60); // per second -> per minute
  expect(u.distance.thermal).toBeCloseTo(3);
  expect(u.figures.ambient[0].trials).toHaveLength(2);
  source.set(data);
  hide = await show(<Dashboard />);
  expect(document.body.textContent).toContain('Live data');
  expect(find('main').textContent).toContain('S106-1'); // the live unit is shown first
  expect(document.body.textContent).toContain('No unit has an alert.');
  await everyPage();
});

test('each model has its own scale and limit', () => {
  expect(s106(made(scored, 1)).live!.main.at(-1)).toBeCloseTo(0.3);
  expect(s106(made({ ...scored, scores: seconds(12, 10, 10).map(a => score(a, 60)) })).status).toBe('alert');
});

test('without models there are readings but no score, and never "Normal"', async () => {
  const data = made({ units, features: features.map(f => ({ ...f, healthy_mean: null, healthy_sd: null, usual_low: null, usual_high: null })), seen: scored.seen, readings, windows: scored.windows });
  expect(s106(data).status).toBe('unscored');
  source.set(data);
  hide = await show(<Dashboard />);
  expect(find('main').textContent).toContain('No score yet');
  expect(find('main').textContent).toContain('24.0 °C');
  expect(find('main').textContent).not.toContain('SD');
  await everyPage();
});

test('a missing node shows dashes and gaps, and an old score does not count', async () => {
  const data = made({ ...scored, readings: seconds(60).map(a => reading(a, { vibration: null, current_amps: a % 2 ? 5 : null })), windows: seconds(6, 10, 10).map(a => window(a, { vib_rms: null })), scores: [score(120, 30)] });
  const u = s106(data);
  expect(u.status).toBe('unscored');
  expect(u.figures.vibration[0].value).toBeNaN();
  expect(u.figures.current[0].value).toBe(5);
  expect(plotsOf(u, 'current', false)[0].lines[0].values.filter(Number.isNaN)).toHaveLength(30);
  source.set(data);
  hide = await show(<Dashboard />);
  expect(find('main').textContent).toContain('It needs one minute of data from every sensor');
  await everyPage();
});

test('a unit goes offline when readings stop, whatever the clock of the phone says', () => {
  const cloud = createCloud(), late = NOW + 3_600_000; // the phone is an hour ahead
  cloud.add(scored, late);
  expect(s106(cloud.data(0, true, late)).status).toBe('offline');
  cloud.add({ readings: [reading(-1)] }, late + 1000);
  expect(s106(cloud.data(0, true, late + 1000)).status).toBe('normal');
  cloud.add({ readings: [reading(-1)] }, late + 15_000); // the same one again
  expect(s106(cloud.data(0, true, late + 25_000)).status).toBe('offline');
});

test('alerts show their scores, now and later', async () => {
  const alert = (id: string, from: number, to: number | null) => ({ id, unit_id: 'S106-1', model_id: 1, sensor_group: 'thermal' as const, started_at: iso(from), ended_at: to === null ? null : iso(to), highest_score: 90 });
  const data = made({ ...scored, scores: seconds(12, 10, 10).map(a => score(a, 90)), alerts: [alert('now', 60, null), alert('old', 90_000, 89_000), { ...alert('other', 60, null), model_id: 2 }] });
  expect(data.notices.map(n => n.id)).toEqual(['now', 'old']);
  expect(data.notices[0].high).toBeCloseTo(2);
  expect(data.notices[0].trace!.length).toBeGreaterThan(5);
  expect(Object.fromEntries(factsOf(data.notices[1]))).toMatchObject({ 'Highest score': '2.00', 'Furthest from normal': 'Thermal' });
  expect(when(data.notices[1])).toContain('7 Jan');
  source.set(data);
  hide = await show(<Dashboard />);
  await everyPage();
});

test('when the program is cut off, its unit stays on screen and its alert ends', async () => {
  const cloud = createCloud();
  cloud.add({ ...scored, alerts: [{ id: 'cut', unit_id: 'S106-1', model_id: 1, sensor_group: 'current', started_at: iso(30), ended_at: null, highest_score: 90 }] }, NOW);
  expect(cloud.data(0, true, NOW).notices[0].end).toBeNull();
  const data = cloud.data(0, true, NOW + 60_000);
  expect(data.notices[0].end!.getTime()).toBe(NOW);
  source.set(data);
  hide = await show(<Dashboard />);
  expect(find('main').textContent).toContain('S106-1');
  expect(document.body.textContent).toContain('Nothing is live now');
});

test('new rows join the old ones, and old rows go', () => {
  const cloud = createCloud();
  cloud.add(scored, NOW);
  cloud.add({ readings: seconds(5, 1, -4).map(a => reading(a, { room_temp: 30 })) }, NOW + 4000);
  const values = s106(cloud.data(0, true, NOW + 4000)).channels.ambient[0].values;
  expect([values.length, values.at(-1), values[0]]).toEqual([60, 30, 24]);
  cloud.add({ readings: [reading(-1000)] }, NOW + 1_000_000);
  expect(cloud.rows().readings).toHaveLength(1);
});

const simulated: Partial<Rows> = { ...scored, seen: [{ unit_id: 'S106-1', measured_at: iso(0), simulated: true }] };

test('simulated data is never called live data', async () => {
  source.set(made(simulated));
  hide = await show(<Dashboard />);
  expect(document.body.textContent).toContain('Simulated data');
  expect(document.body.textContent).not.toContain('Live data');
  await goTo('setup');
  expect(find('main').textContent).toContain('Simulated, not measured');
});

test('after a reset nothing of the unit is left', () => {
  const cloud = createCloud();
  cloud.add(simulated, NOW, true);
  expect(cloud.outdated()).toBe(false);
  cloud.add({ seen: [] }, NOW + 1000);
  expect(cloud.outdated()).toBe(true);
  cloud.add({ units, models: [], features, seen: [], readings: [], windows: [], scores: [], minutes: [], alerts: [] }, NOW + 2000, true);
  const data = cloud.data(0, true, NOW + 2000);
  expect([cloud.outdated(), data.live!.simulated, s106(data).status, s106(data).history.length]).toEqual([false, false, 'offline', 0]);
});

test('reset asks for the code and says what the database answered', async () => {
  const sent: unknown[] = [], answers = ['wrong', 'ok'];
  vi.stubGlobal('fetch', async (_: string, { body }: { body: string }) => { sent.push(JSON.parse(body)); return { ok: true, json: async () => answers.shift() }; });
  source.set(made(simulated));
  location.hash = 'setup';
  hide = await show(<Dashboard />);
  await click(button('Reset data'));
  expect(button('Delete').disabled).toBe(true);
  await type(find<HTMLInputElement>('dialog input[type=password]'), 'guess');
  await click(button('Delete'));
  expect(find('dialog [role=alert]').textContent).toBe('That is not the code.');
  await click([...document.querySelectorAll<HTMLElement>('dialog label')].find(l => l.textContent === 'Everything')!);
  await type(find<HTMLInputElement>('dialog input[type=password]'), 'right one');
  await click(button('Delete'));
  expect(find('dialog').textContent).toContain('The data is deleted');
  expect(sent).toEqual([{ code: 'guess', everything: false }, { code: 'right one', everything: true }]);
});

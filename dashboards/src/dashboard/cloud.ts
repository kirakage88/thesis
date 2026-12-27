// The online dashboard: real data from Supabase, written by codes/experiment/live/live_dashboard.py
// (or simulated data by simulate_live.py; then the page says so).
// The page only reads, with the public key. Every unit is listed; one without new readings is offline.
import { arrange, clock, type Data, daysTo, type Figure, type Group, LIMIT, mean, moment, type Notice, type Trial, type Unit } from './data';
import { FIGURES, KEYS, READINGS, share } from './kinds';
import { PLANS } from './map/campus';
import { chosenModel, onModel } from './model';
import { source } from './source';

// The rows, as in codes/experiment/live/supabase_setup.sql.
type Value = number | null;
export interface Reading { unit_id: string; measured_at: string; room_temp: Value; humidity: Value; inlet_temp: Value; outlet_temp: Value; coil_temp: Value; current_amps: Value; vibration: Value; air_speed: Value }
export interface Window { unit_id: string; started_at: string; [feature: string]: Value | string }
export interface Score { unit_id: string; started_at: string; model_id: number; window_score: number; minute_score: Value }
export interface Minute { unit_id: string; model_id: number; minute: string; score: number }
export interface Model { id: number; name: string; lowest_healthy: number; alert_limit: number }
export interface Feature { name: string; sensor_group: Group; healthy_mean: Value; healthy_sd: Value; usual_low: Value; usual_high: Value }
export interface Alert { id: string; unit_id: string; model_id: number; sensor_group: Group; started_at: string; ended_at: string | null; highest_score: number }
export interface Spectrum { unit_id: string; measured_at: string; amp: number[] }
export interface Rows {
  units: { id: string }[]; models: Model[]; features: Feature[]; seen: { unit_id: string; measured_at: string; simulated?: boolean }[];
  readings: Reading[]; windows: Window[]; scores: Score[]; minutes: Minute[]; alerts: Alert[];
  spectra: Spectrum[];
}

const READING_KEYS = ['room_temp', 'humidity', 'inlet_temp', 'outlet_temp', 'coil_temp', 'current_amps', 'vibration', 'air_speed'] as const;
// The features behind FIGURES, in the same order.
const FIGURE_KEYS = ['ambient_temp_mean', 'ambient_rh_mean', 'inlet_temp_mean', 'outlet_temp_mean', 'coil_temp_mean', 'delta_t_mean',
  'current_mean', 'current_std', 'current_slope', 'vib_rms', 'vib_kurtosis', 'vib_peak_freq', 'airflow_mean', 'airflow_std'];
const OFFLINE = 20_000;   // ms without a new reading
const SCORE_AGE = 45_000; // a score older than this, next to the newest reading, no longer counts
const TRACE = 600_000, AROUND = 60_000, MINUTE = 60_000, TRIALS = 20;
const ms = (time: string) => Date.parse(time);
const num = (v: Value | string | undefined) => (typeof v === 'number' ? v : NaN);
/** Newest rows win, oldest first, and only what lies within `keep` ms of the newest. */
function merge<T>(old: T[], more: T[], id: (row: T) => string, time: (row: T) => number, keep = Infinity) {
  if (!more.length) return old;
  const all = [...new Map([...old, ...more].map(r => [id(r), r])).values()].sort((a, b) => time(a) - time(b));
  const from = time(all[all.length - 1]) - keep;
  return all.filter(r => time(r) >= from);
}
const EMPTY: Rows = { units: [], models: [], features: [], seen: [], readings: [], windows: [], scores: [], minutes: [], alerts: [], spectra: [] };

/** Keeps the rows that arrived, and makes the pages' data from them for one model. */
export function createCloud() {
  let rows = EMPTY, days = daysTo(new Date());
  const newest = new Map<string, number>(), arrived = new Map<string, number>(); // per unit: time of its last reading, and when it came here
  const drawn = Object.values(PLANS).flatMap(b => b.floors.flatMap(f => f.units.map(u => u.id)));

  return {
    rows: () => rows,
    /** `now` is this device's clock. It only decides at the first load; after that, new readings arriving is what counts. */
    add(more: Partial<Rows>, now = Date.now(), whole = false) {
      if (whole) { // instead of the old rows, because some may have been deleted
        rows = EMPTY;
        for (const id of [...newest.keys()]) if (!more.seen?.some(s => s.unit_id === id)) { newest.delete(id); arrived.delete(id); }
      }
      rows = {
        units: more.units ?? rows.units, models: more.models ?? rows.models, features: more.features ?? rows.features, seen: more.seen ?? rows.seen,
        readings: merge(rows.readings, more.readings ?? [], r => r.unit_id + ms(r.measured_at), r => ms(r.measured_at), 3 * MINUTE),
        windows: merge(rows.windows, more.windows ?? [], r => r.unit_id + ms(r.started_at), r => ms(r.started_at), TRIALS * MINUTE),
        scores: merge(rows.scores, more.scores ?? [], r => `${r.unit_id}${ms(r.started_at)}/${r.model_id}`, r => ms(r.started_at), TRIALS * MINUTE),
        minutes: merge(rows.minutes, more.minutes ?? [], r => `${r.unit_id}${ms(r.minute)}/${r.model_id}`, r => ms(r.minute)),
        alerts: merge(rows.alerts, more.alerts ?? [], r => r.id, r => ms(r.started_at)),
        spectra: merge(rows.spectra, more.spectra ?? [], r => r.unit_id, r => ms(r.measured_at)),
      };
      for (const { unit_id: id, measured_at } of [...(newest.size ? [] : more.seen ?? []), ...(whole ? more.seen ?? [] : []), ...more.readings ?? []]) {
        const time = ms(measured_at), before = newest.get(id);
        if (before !== undefined && time <= before) continue;
        newest.set(id, time);
        if (before !== undefined || Math.abs(now - time) < OFFLINE) arrived.set(id, now);
      }
      if (days[days.length - 1].toDateString() !== new Date(now).toDateString()) days = daysTo(new Date(now));
    },
    /** A unit has no data any more: someone reset it. */
    outdated: () => [...newest.keys()].some(id => !rows.seen.some(s => s.unit_id === id)),
    data(place: number, connected: boolean, now = Date.now()): Data {
      const { models } = rows, model = models[place], healthy = new Map(rows.features.map(f => [f.name, f]));
      /** The model's own scores on one scale: 0 is the lowest healthy trial, 1 is the limit. */
      const scale = (v: Value) => (v === null || !model ? NaN : Math.max(0, (v - model.lowest_healthy) / (model.alert_limit - model.lowest_healthy)));
      const scoresOf = new Map<string, Score[]>();
      for (const s of rows.scores) if (s.model_id === model?.id) scoresOf.set(s.unit_id, [...scoresOf.get(s.unit_id) ?? [], s]);

      const ids = rows.units.length ? rows.units.map(u => u.id) : drawn;
      const units = ids.map((id): Unit => {
        const last = newest.get(id), live = last !== undefined && now - (arrived.get(id) ?? -Infinity) < OFFLINE;
        const scores = scoresOf.get(id) ?? [], score = scores.findLast(s => s.minute_score !== null);
        const scored = live && score !== undefined && last - ms(score.started_at) - 10_000 < SCORE_AGE, value = scale(score?.minute_score ?? null);
        const history = rows.minutes.filter(m => m.unit_id === id && m.model_id === model?.id).map((m): Trial => ({ time: new Date(m.minute), score: scale(m.score) }));

        // The last 60 seconds, with a gap where nothing came.
        const at = new Map(rows.readings.filter(r => r.unit_id === id).map(r => [Math.round((ms(r.measured_at) - (last ?? 0)) / 1000), r]));
        const seconds = Array.from({ length: 60 }, (_, i) => at.get(i - 59));
        const channels = share(READINGS, ([label, unit, digits], i) => ({ label, unit, digits, values: seconds.map(r => num(r?.[READING_KEYS[i]])) }));

        // One "trial" is a minute: six windows, counted back from the newest.
        const windows = rows.windows.filter(w => w.unit_id === id).reverse();
        const minutes = Array.from({ length: Math.min(TRIALS, Math.ceil(windows.length / 6)) }, (_, i) => windows.slice(i * 6, i * 6 + 6)).reverse();
        const average = (some: Window[] | undefined, key: string) => mean((some ?? []).map(w => num(w[key])));
        const [room, humidity] = channels.ambient, [inlet, outlet, coil] = channels.thermal;
        // These follow the readings every second; the others need whole windows.
        const now60: Record<string, number> = {
          ambient_temp_mean: mean(room.values), ambient_rh_mean: mean(humidity.values), inlet_temp_mean: mean(inlet.values), outlet_temp_mean: mean(outlet.values),
          coil_temp_mean: mean(coil.values), delta_t_mean: mean(inlet.values) - mean(outlet.values), current_mean: mean(channels.current[0].values),
          vib_rms: mean(channels.vibration[0].values), airflow_mean: mean(channels.airflow[0].values),
        };
        const figures = share(FIGURES, ([unit, digits, times = 1], i): Figure => {
          const key = FIGURE_KEYS[i], f = healthy.get(key), value = (now60[key] ?? average(minutes.at(-1), key)) * times;
          const usual = f && f.usual_low !== null && f.usual_high !== null ? [f.usual_low, f.usual_high].map(v => Number((v * times).toFixed(digits))) as [number, number] : null;
          return { unit, digits, value, usual, trials: minutes.map(m => average(m, key) * times).filter(Number.isFinite) };
        });
        const distance = Object.fromEntries(KEYS.map(g => [g, Math.sqrt(meanOfAll(rows.features.filter(f => f.sensor_group === g)
          .map(f => ((average(minutes.at(-1), f.name) - num(f.healthy_mean)) / num(f.healthy_sd)) ** 2)))])) as Unit['distance'];

        const recent = scores.filter(s => last !== undefined && last - ms(s.started_at) < TRACE);
        return {
          id, status: !live ? 'offline' : !scored ? 'unscored' : value > LIMIT ? 'alert' : 'normal', idle: !live,
          lastTrial: last === undefined ? '' : live ? clock(new Date(last)) : moment(new Date(last)),
          history, scores: history.slice(-TRIALS).map(t => t.score), distance, channels, figures,
          spectrum: rows.spectra.find(s => s.unit_id === id)?.amp,
          ...(live && { live: {
            time: new Date(last), at: recent.map(s => Math.min(0, Math.round((ms(s.started_at) + 10_000 - last) / 1000))),
            main: recent.map(s => scale(s.minute_score)), raw: recent.map(s => scale(s.window_score)),
          } }),
        };
      });

      const byId = new Map(units.map(u => [u.id, u]));
      const notices = rows.alerts.filter(a => a.model_id === model?.id && byId.has(a.unit_id)).map((a): Notice => {
        const unit = byId.get(a.unit_id)!, start = new Date(a.started_at), last = newest.get(a.unit_id);
        // A program that was cut off could not end its alert: it ends with the last reading.
        const end = a.ended_at !== null ? new Date(a.ended_at) : unit.idle && last ? new Date(Math.max(last, start.getTime())) : null;
        const near = (t: Trial) => t.time.getTime() >= start.getTime() - AROUND && (!end || t.time.getTime() <= end.getTime() + AROUND) && Number.isFinite(t.score);
        // Every 10 seconds while that is still here, every minute for older alerts.
        const fine = (scoresOf.get(a.unit_id) ?? []).map((s): Trial => ({ time: new Date(ms(s.started_at) + 10_000), score: scale(s.minute_score) })).filter(near);
        const trace = fine.length ? fine : unit.history.filter(near), high = scale(a.highest_score), final = unit.history.length - 1;
        return { id: a.id, unit, status: 'alert', start, end, from: final, to: final, high, group: a.sensor_group, trace: trace.length ? trace : [{ time: start, score: high }] };
      });
      const first = [...newest].sort((a, b) => b[1] - a[1])[0]?.[0]; // the unit that was measured last
      return { ...arrange(units, notices, days, true), first, live: { connected, models: models.map(m => m.name), model: place, real: true, simulated: rows.seen.some(s => s.simulated) } };
    },
  };
}
/** Unlike `mean`: without one of the values there is no answer. */
const meanOfAll = (v: number[]) => (v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN);

// ---- fetching
const URL = (import.meta.env.VITE_SUPABASE_URL as string | undefined)?.replace(/\/$/, ''), KEY = import.meta.env.VITE_SUPABASE_KEY as string | undefined;
async function get<T>(query: string): Promise<T[]> {
  const answer = await fetch(`${URL}/rest/v1/${query}`, { headers: { apikey: KEY! }, signal: AbortSignal.timeout(10_000) });
  if (!answer.ok) throw new Error(`Supabase: ${answer.status}`);
  return answer.json() as Promise<T[]>;
}
/** A request gives 1,000 rows at most. */
async function getAll<T>(query: string) {
  const all: T[] = [];
  for (let page = 0; page < 20; page++) {
    const some = await get<T>(`${query}&limit=1000&offset=${page * 1000}`);
    all.push(...some);
    if (some.length < 1000) break;
  }
  return all;
}
/** A database made before 2026-12-27 has no spectra: the rest of the page must still work. */
const spectra = () => get<Spectrum>('spectra?select=unit_id,measured_at,amp').catch((): Spectrum[] => []);
const since = (time: number) => encodeURIComponent(new Date(time).toISOString());

export async function loadAll(): Promise<Rows> {
  const [units, models, features, seen, alerts, minutes] = await Promise.all([
    get<Rows['units'][0]>('units?select=id&order=building_id,id'), get<Model>('models?select=*&order=id'), get<Feature>('features?select=*&order=id'),
    get<Rows['seen'][0]>('last_seen?select=*'), get<Alert>('alerts?select=*&order=started_at.desc&limit=300'),
    getAll<Minute>(`minute_scores?select=*&minute=gte.${since(Date.now() - 359 * 86_400_000)}&order=minute.desc,unit_id,model_id`),
  ]);
  const last = Math.max(0, ...seen.map(s => ms(s.measured_at)));
  const [readings, windows, scores, shakes] = await Promise.all([
    getAll<Reading>(`readings?select=*&measured_at=gte.${since(last - MINUTE)}&order=measured_at,unit_id`),
    getAll<Window>(`windows?select=*&started_at=gte.${since(last - TRIALS * MINUTE)}&order=started_at,unit_id`),
    getAll<Score>(`window_scores?select=*&started_at=gte.${since(last - TRIALS * MINUTE)}&order=started_at,unit_id,model_id`),
    spectra(),
  ]);
  return { units, models, features, seen, alerts, minutes, readings, windows, scores, spectra: shakes };
}
/** What is new. Rows may arrive a little late, so it looks back a few seconds. */
export async function loadNew(have: Rows, whole: boolean): Promise<Partial<Rows>> {
  const last = (times: string[], back: number) => since(Math.max(0, ...times.map(ms)) - back);
  const readings = get<Reading>(`readings?select=*&measured_at=gt.${last([...have.seen, ...have.readings].map(r => r.measured_at), 5000)}&order=measured_at.desc`);
  if (!whole) return { readings: await readings };
  const windowsFrom = last(have.windows.length ? have.windows.map(w => w.started_at) : have.seen.map(s => s.measured_at), 30_000);
  const [seen, windows, scores, minutes, alerts, shakes] = await Promise.all([
    get<Rows['seen'][0]>('last_seen?select=*'),
    get<Window>(`windows?select=*&started_at=gt.${windowsFrom}&order=started_at.desc`),
    get<Score>(`window_scores?select=*&started_at=gt.${windowsFrom}&order=started_at.desc`),
    get<Minute>(`minute_scores?select=*&minute=gte.${last(have.minutes.length ? have.minutes.map(m => m.minute) : have.seen.map(s => s.measured_at), 2 * MINUTE)}&order=minute.desc`),
    get<Alert>('alerts?select=*&order=started_at.desc&limit=20'),
    spectra(),
  ]);
  return { readings: await readings, seen, windows, scores, minutes, alerts, spectra: shakes };
}

let again = false; // everything has to be loaded again
export type Answer = 'ok' | 'wrong' | 'wait' | 'not set' | 'failed';
/** Deletes what is in the database, when the code is right. The database checks the code (reset_data in supabase_setup.sql). */
export async function resetData(code: string, everything: boolean): Promise<Answer> {
  try {
    const answer = await fetch(`${URL}/rest/v1/rpc/reset_data`, {
      method: 'POST', headers: { apikey: KEY!, 'Content-Type': 'application/json' }, body: JSON.stringify({ code, everything }), signal: AbortSignal.timeout(20_000),
    });
    if (!answer.ok) return 'failed';
    const said = await answer.json() as Answer;
    if (said === 'ok') again = true;
    return said;
  } catch { return 'failed'; }
}

const wait = (time: number) => new Promise(done => setTimeout(done, time));
const seen = () => (document.hidden ? new Promise<void>(done => document.addEventListener('visibilitychange', () => done(), { once: true })) : null);

/** Asks for new rows every second while the page is on screen. */
export async function startCloud() {
  const cloud = createCloud();
  let connected = false;
  const show = () => source.set(cloud.data(chosenModel(cloud.rows().models.length), connected));
  onModel(show);
  show();
  if (!URL || !KEY) return;
  for (let turn = 0, whole = true; ; turn++) {
    if (document.hidden) { await seen(); whole = true; } // it may have slept for hours
    const began = Date.now();
    if (again) { again = false; whole = true; }
    try {
      if (whole) cloud.add(await loadAll(), Date.now(), true);
      else cloud.add(await loadNew(cloud.rows(), turn % 5 === 0));
      connected = true;
      whole = turn % 300 === 299 || cloud.outdated(); // units and models may have changed
    } catch {
      connected = false;
      whole = true;
      await wait(2000);
    }
    show();
    await wait(Math.max(100, 1000 - (Date.now() - began)));
  }
}

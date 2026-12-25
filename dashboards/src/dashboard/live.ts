// Demo mode (`/dashboard/?demo`): turns the messages of the demo program into what the pages show, once a second.
import { followDemo, type Hello, type Tick } from '../shared/demoFeed';
import { ONLINE } from '../shared/online';
import { arrange, type Channel, clock, type Data, type Figure, type Group, GROUPS, LIMIT, type Notice, type Trial, type Unit } from './data';
import { sampleData } from './sample';
import { source } from './source';

export const DEMO = new URLSearchParams(location.search).has('demo');
/** Neither the online build nor the demo program has the logger. */
export const NO_LOGGER = ONLINE || DEMO;

const KEYS = Object.keys(GROUPS) as Group[];
// Unit of measure, decimals, and what to multiply by, in the order of the program's FIGURES and READINGS.
type Kind = [unit: string, digits: number, times?: number];
const FIGURES: Record<Group, Kind[]> = {
  ambient: [['°C', 1], ['%', 0]], thermal: [['°C', 1], ['°C', 1], ['°C', 1], ['°C', 1]],
  current: [['A', 2], ['A', 3], ['A/min', 2, 60]], vibration: [['m/s²', 2], ['', 1], ['Hz', 1]], airflow: [['m/s', 1], ['m/s', 2]],
};
const READINGS: Record<Group, [label: string, ...Kind][]> = {
  ambient: [['Room temperature', '°C', 1], ['Humidity', '%', 0]], thermal: [['Inlet', '°C', 1], ['Outlet', '°C', 1], ['Coil', '°C', 1]],
  current: [['Current', 'A', 2]], vibration: [['Vibration', 'm/s²', 2]], airflow: [['Air speed', 'm/s', 1]],
};
const TRACE = 180, AROUND = 60, AFTER = 30, LONGEST = 900; // seconds
/** Gives every group its share of a flat list. */
function share<T, R>(kinds: Record<Group, T[]>, make: (kind: T, place: number) => R) {
  let place = 0;
  return Object.fromEntries(KEYS.map(g => [g, kinds[g].map(k => make(k, place++))])) as Record<Group, R[]>;
}

/** Keeps what the messages added up to, and makes the pages' data from it for one model. */
export function createLive(first: Hello) {
  // The year before today is the made-up one of the sample, without anything going on now.
  const past = sampleData(new Date(first.time * 1000), true), old = new Map(past.units.map(u => [u.id, u]));
  const ids = Object.keys(first.units);
  const kept = Object.fromEntries(ids.map(id => { const { main, raw, r } = first.before[id]; return [id, { main: [...main], raw: [...raw], r: [...r] }]; }));
  const traces = new Map<string, Trial[]>(); // the scores around each alert
  let now: Tick = first;

  const follow = () => {
    for (const a of now.alerts) {
      const score = now.units[a.unit].s[a.model], trace = traces.get(a.id);
      if (!trace) {
        const recent = kept[a.unit].main.slice(-Math.max(AROUND, now.time - a.start + AROUND));
        traces.set(a.id, recent.map((s, i) => ({ time: new Date((now.time - recent.length + 1 + i) * 1000), score: s[a.model] })));
      } else if (trace.length < LONGEST && (a.end === null || now.time - a.end <= AFTER)) traces.set(a.id, [...trace, { time: new Date(now.time * 1000), score }]);
    }
  };
  follow();

  return {
    models: first.models,
    add(tick: Tick) {
      now = tick;
      for (const id of ids) {
        const k = kept[id], u = tick.units[id];
        k.main = [...k.main.slice(1 - TRACE), u.s]; k.raw = [...k.raw.slice(1 - TRACE), u.w]; k.r = [...k.r.slice(-59), u.r];
      }
      follow();
    },
    data(model: number, connected = true): Data {
      const time = new Date(now.time * 1000);
      const units = ids.map((id): Unit => {
        const { s, d, f } = now.units[id], before = first.before[id], k = kept[id], year = old.get(id)!.history;
        const scores = [...before.s.map(v => v[model]), s[model]], start = year.length - scores.length;
        return {
          id, status: s[model] > LIMIT ? 'alert' : 'normal', lastTrial: clock(time), scores,
          history: year.map((t, i) => (i < start ? t : { time: i === year.length - 1 ? time : t.time, score: scores[i - start] })),
          distance: Object.fromEntries(KEYS.map((g, i) => [g, d[i]])) as Unit['distance'],
          channels: share(READINGS, ([label, unit, digits], i): Channel => ({ label, unit, digits, values: k.r.map(r => r[i]) })),
          figures: share(FIGURES, ([unit, digits, times = 1], i): Figure => {
            const usual = first.usual[i].map(v => Number((v * times).toFixed(digits)));
            return { unit, digits, value: f[i] * times, usual: [usual[0], usual[1]], trials: [...before.f.map(v => v[i] * times), f[i] * times] };
          }),
          live: { time, main: k.main.map(v => v[model]), raw: k.raw.map(v => v[model]) },
        };
      });
      const byId = new Map(units.map(u => [u.id, u]));
      const notices = [
        ...past.notices.map(n => ({ ...n, unit: byId.get(n.unit.id)! })),
        ...now.alerts.filter(a => a.model === model).map((a): Notice => {
          const unit = byId.get(a.unit)!, last = unit.history.length - 1;
          return { id: a.id, unit, status: 'alert', start: new Date(a.start * 1000), end: a.end === null ? null : new Date(a.end * 1000), from: last, to: last, high: a.high, group: a.group as Group, trace: traces.get(a.id) };
        }),
      ];
      return { ...arrange(units, notices, past.days, true), live: { connected, models: first.models, model } };
    },
  };
}

const NOTHING: Data = { units: [], ranked: [], notices: [], days: [], live: { connected: false, models: [], model: 0 } };
const saved = () => { try { return Number(localStorage.getItem('model')) || 0; } catch { return 0; } };
let live: ReturnType<typeof createLive> | null = null, model = saved(), connected = false;
const show = () => { if (live) source.set(live.data(model < live.models.length ? model : 0, connected)); };

export function chooseModel(next: number) {
  model = next;
  try { localStorage.setItem('model', String(next)); } catch { /* the choice just isn't remembered */ }
  show();
}

export function startDemo() {
  source.set(NOTHING);
  return followDemo({
    hello: h => { live = createLive(h); connected = true; show(); },
    tick: t => { live?.add(t); show(); },
    lost: () => { connected = false; show(); },
  });
}

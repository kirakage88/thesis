// Made-up numbers for looking at the layout. The unit names are real (documents/floorplan/), the values are not:
// nothing here was measured; replaced by source.ts when real scores exist.
import type { Status } from '../shared/status';

export type Group = 'ambient' | 'thermal' | 'current' | 'vibration' | 'airflow';
export const GROUPS: Record<Group, string> = { ambient: 'Ambient', thermal: 'Thermal', current: 'Current', vibration: 'Vibration', airflow: 'Airflow' };
/** The names of each group's `figures`, in order. */
export const FEATURES: Record<Group, string[]> = {
  ambient: ['Room temperature', 'Humidity'],
  thermal: ['Inlet', 'Outlet', 'Coil', 'Inlet − outlet'],
  current: ['Average', 'Variation', 'Trend'],
  vibration: ['Strength', 'Sharpness', 'Peak frequency'],
  airflow: ['Average', 'Variation'],
};
export const LIMIT = 1;

/** One reading per second of the latest trial. */
export interface Channel { label: string; unit: string; digits: number; values: number[] }
/** One number per trial; the last one is the latest trial. */
export interface Figure { value: number; unit: string; digits: number; usual: readonly [number, number]; trials: number[] }
export interface Trial { time: Date; score: number }
export interface Unit {
  id: string; status: Status; lastTrial: string;
  /** Every trial of the year, oldest first. */
  history: Trial[];
  /** The last 20 of them. */
  scores: number[];
  distance: Record<Group, number>;
  channels: Record<Group, Channel[]>;
  figures: Record<Group, Figure[]>;
}

const NORMAL = {
  room: 26.4, humidity: 52, inlet: 25.6, outlet: 14.4, coil: 11.2, current: 4.62, currentNoise: 0.035, currentSlope: 0.02,
  vibration: 0.31, sharpness: 3.1, peak: 24.6, air: 3.4, airNoise: 0.14,
};
/** `last` is day, hour and minute in December 2026. `past` lists earlier rises that went away again, as [month, day]. */
interface Rise { from: [number, number]; to: [number, number]; group: Group }
interface Recipe { id: string; status: Status; last: [number, number, number]; score: number; past?: Rise[]; distance: [number, number, number, number, number]; change?: Partial<typeof NORMAL> }

// Distances are in the order of GROUPS.
const RECIPES: Recipe[] = [
  { id: 'S104-1', status: 'normal', last: [25, 14, 40], score: 0.46, past: [{ from: [5, 18], to: [5, 27], group: 'thermal' }, { from: [12, 8], to: [12, 10], group: 'thermal' }], distance: [0.6, 0.8, 0.5, 0.7, 0.4] },
  { id: 'S106-1', status: 'alert', last: [25, 13, 55], score: 1.42, past: [{ from: [3, 9], to: [3, 14], group: 'airflow' }], distance: [0.9, 3.4, 1.8, 0.8, 1.6], change: { outlet: 18.9, coil: 15.8, current: 4.31, air: 2.9 } },
  { id: 'E102-1', status: 'alert', last: [25, 11, 20], score: 1.17, distance: [0.5, 1.7, 1.1, 0.9, 2.9], change: { air: 1.7, airNoise: 0.31, outlet: 12.6, coil: 9.4 } },
  { id: 'S105-1', status: 'watch', last: [25, 10, 35], score: 0.94, past: [{ from: [8, 3], to: [8, 12], group: 'vibration' }, { from: [12, 1], to: [12, 2], group: 'airflow' }], distance: [0.7, 0.9, 0.6, 2.3, 0.5], change: { vibration: 0.52, sharpness: 4.6, peak: 31.2 } },
  { id: 'E103-2', status: 'watch', last: [25, 9, 50], score: 0.88, distance: [0.8, 1.0, 2.1, 0.6, 0.7], change: { current: 5.38, currentNoise: 0.09, currentSlope: 0.11 } },
  { id: 'E101-1', status: 'offline', last: [24, 14, 10], score: 0.5, distance: [0, 0, 0, 0, 0] },
  { id: 'S107-1', status: 'normal', last: [25, 13, 15], score: 0.41, past: [{ from: [6, 22], to: [7, 3], group: 'current' }], distance: [0.4, 0.6, 0.7, 0.3, 0.5] },
  { id: 'E103-1', status: 'normal', last: [25, 14, 5], score: 0.52, distance: [0.8, 0.5, 0.6, 0.9, 0.7] },
  { id: 'S205-1', status: 'normal', last: [25, 12, 30], score: 0.48, distance: [0.5, 0.7, 0.4, 0.6, 0.8] },
  { id: 'E204-1', status: 'normal', last: [25, 14, 25], score: 0.44, distance: [0.6, 0.5, 0.7, 0.4, 0.5] },
  { id: 'E204-2', status: 'alert', last: [25, 12, 45], score: 1.24, distance: [0.7, 1.4, 3.1, 1.0, 0.8], change: { current: 5.71, currentNoise: 0.11, currentSlope: 0.14, outlet: 16.2 } },
  { id: 'E204-3', status: 'watch', last: [25, 13, 40], score: 0.91, distance: [0.9, 2.2, 0.8, 0.7, 1.1], change: { outlet: 17.4, coil: 13.9 } },
  { id: 'E204-4', status: 'normal', last: [25, 10, 15], score: 0.39, distance: [0.3, 0.6, 0.5, 0.4, 0.6] },
  { id: 'E204-5', status: 'normal', last: [25, 11, 10], score: 0.55, past: [{ from: [12, 15], to: [12, 16], group: 'airflow' }], distance: [0.7, 0.8, 0.4, 0.6, 0.9] },
  { id: 'E204-6', status: 'normal', last: [25, 9, 30], score: 0.47, distance: [0.5, 0.4, 0.8, 0.5, 0.6] },
  { id: 'E204-7', status: 'normal', last: [25, 14, 35], score: 0.5, distance: [0.6, 0.9, 0.5, 0.7, 0.4] },
];

/** Repeatable random numbers, so the page looks the same after every reload. */
function randomFrom(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}
export const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
const spread = (v: number[]) => { const m = mean(v); return Math.sqrt(mean(v.map(x => (x - m) ** 2))); };

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const day = (d: Date) => `${d.getDate()} ${MONTHS[d.getMonth()]}`;
export const moment = (d: Date) => `${day(d)}, ${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'AM' : 'PM'}`;

/** The days of the last 12 months up to today, oldest first. */
export const DAYS = Array.from({ length: 359 }, (_, i) => new Date(2026, 0, 1 + i));

/** No trials on Sundays, at New Year and in Holy Week. */
const closed = (d: Date) => d.getDay() === 0 || (d.getMonth() === 0 && d.getDate() < 5) || (d.getMonth() === 3 && d.getDate() >= 2 && d.getDate() <= 4);
const covers = ({ from, to }: Rise, d: Date) => d >= new Date(2026, from[0] - 1, from[1]) && d < new Date(2026, to[0] - 1, to[1] + 1);
/** Four trials a day, two hours apart, up to the last trial. */
function trialTimes(last: Date) {
  const first = last.getHours() % 2 ? 9 : 8;
  return DAYS.filter(d => !closed(d))
    .flatMap(d => [0, 2, 4, 6].map(h => new Date(d.getFullYear(), d.getMonth(), d.getDate(), first + h, last.getMinutes())))
    .filter(t => t <= last);
}

function build({ id, status, last, score, past, distance, change }: Recipe, seed: number): Unit {
  const time = new Date(2026, 11, ...last);
  const at = { ...NORMAL, ...change };
  const random = randomFrom(seed + 1);
  const noise = () => random() + random() + random() - 1.5;
  /** 20 trials that move from `from` to `to` over the second half and end exactly on `to`. */
  const trials = (from: number, to: number, size: number) => Array.from({ length: 20 }, (_, i) =>
    i === 19 ? to : from + (to - from) * Math.min(1, Math.max(0, (i - 8) / 9)) + noise() * size);
  const second = (label: string, unit: string, digits: number, base: number, size: number, wave = 0, slope = 0): Channel => ({
    label, unit, digits, values: Array.from({ length: 60 }, (_, t) => base + noise() * size + Math.sin(t / 9 + base) * wave + slope * (t - 30) / 60),
  });
  const figure = (value: number, normal: number, unit: string, digits: number, usual: readonly [number, number]): Figure =>
    ({ value, unit, digits, usual, trials: trials(normal, value, (usual[1] - usual[0]) / 5) });

  const channels: Unit['channels'] = {
    ambient: [second('Room temperature', '°C', 1, at.room, 0.04, 0.12), second('Humidity', '%', 0, at.humidity, 0.25, 0.7)],
    thermal: [second('Inlet', '°C', 1, at.inlet, 0.08, 0.12), second('Outlet', '°C', 1, at.outlet, 0.1, 0.3), second('Coil', '°C', 1, at.coil, 0.1, 0.35)],
    current: [second('Current', 'A', 2, at.current, at.currentNoise, 0.02, at.currentSlope)],
    vibration: [second('Vibration', 'm/s²', 2, at.vibration, at.vibration * 0.09, 0.01)],
    airflow: [second('Air speed', 'm/s', 1, at.air, at.airNoise, at.airNoise / 2)],
  };
  const [room, humidity] = channels.ambient.map(c => mean(c.values));
  const [inlet, outlet, coil] = channels.thermal.map(c => mean(c.values));
  const current = channels.current[0].values, air = channels.airflow[0].values;
  const scores = trials(0.45, score, 0.12).map(v => (status === 'alert' ? v : Math.min(v, 0.97)));
  const times = trialTimes(time);
  const older = randomFrom(seed + 101);
  const history = times.map((t, i) => {
    const recent = i - (times.length - 20), warm = (1 + Math.cos((t.getMonth() + t.getDate() / 31 - 3.8) / 6 * Math.PI)) / 2; // highest in late April
    const raised = past?.some(r => covers(r, t)), ofDay = (randomFrom(seed * 1000 + t.getMonth() * 31 + t.getDate())() - 0.5) * 0.36; // some days are higher than others
    return { time: t, score: recent >= 0 ? scores[recent] : 0.4 + warm * 0.12 + (raised ? 0.72 : ofDay) + (older() - 0.5) * 0.24 };
  });
  return {
    id, status, lastTrial: moment(time), channels, history, scores,
    distance: Object.fromEntries((Object.keys(GROUPS) as Group[]).map((g, i) => [g, distance[i]])) as Unit['distance'],
    figures: {
      ambient: [figure(room, NORMAL.room, '°C', 1, [24, 29]), figure(humidity, NORMAL.humidity, '%', 0, [42, 62])],
      thermal: [
        figure(inlet, NORMAL.inlet, '°C', 1, [23, 28]), figure(outlet, NORMAL.outlet, '°C', 1, [12, 17]),
        figure(coil, NORMAL.coil, '°C', 1, [9, 14]), figure(inlet - outlet, NORMAL.inlet - NORMAL.outlet, '°C', 1, [9, 13]),
      ],
      current: [
        figure(mean(current), NORMAL.current, 'A', 2, [4.2, 5]), figure(spread(current), 0.024, 'A', 3, [0.01, 0.04]),
        figure(at.currentSlope, NORMAL.currentSlope, 'A/min', 2, [-0.05, 0.05]),
      ],
      vibration: [
        figure(at.vibration, NORMAL.vibration, 'm/s²', 2, [0.2, 0.42]), figure(at.sharpness, NORMAL.sharpness, '', 1, [2.6, 3.8]),
        figure(at.peak, NORMAL.peak, 'Hz', 1, [21, 28]),
      ],
      airflow: [figure(mean(air), NORMAL.air, 'm/s', 1, [2.8, 4]), figure(spread(air), 0.1, 'm/s', 2, [0.05, 0.14])],
    },
  };
}

export const UNITS = RECIPES.map(build);

/** The sensor group furthest from normal. */
export const furthest = (u: Unit) => (Object.keys(GROUPS) as Group[]).reduce((a, b) => (u.distance[b] > u.distance[a] ? b : a));

const WORST: Status[] = ['alert', 'watch', 'offline', 'normal'];
/** Worst first; within a status, the highest score first. */
export const RANKED = [...UNITS].sort((a, b) => WORST.indexOf(a.status) - WORST.indexOf(b.status) || b.scores[19] - a.scores[19]);

/** One stretch of trials that needed attention. `end` is null while it goes on. */
export interface Notice {
  id: string; unit: Unit; status: 'alert' | 'watch' | 'offline';
  start: Date; end: Date | null;
  /** First and last trial, as places in `unit.history`. */
  from: number; to: number;
  high: number; group: Group | null;
}

function noticesOf(unit: Unit, { past }: Recipe): Notice[] {
  const { history, status } = unit, final = history.length - 1;
  const notice = (kind: Notice['status'], from: number, to: number, ended: boolean, group: Group | null): Notice => ({
    id: `${unit.id}-${kind}-${from}`, unit, status: kind, from, to, group,
    start: history[from].time, end: ended ? history[to].time : null, high: Math.max(...history.slice(from, to + 1).map(t => t.score)),
  });
  // Trials above the limit, joined when three or fewer normal trials lie between them.
  const runs: [number, number][] = [];
  history.forEach((t, i) => {
    if (t.score <= LIMIT) return;
    const run = runs.at(-1);
    if (run && i - run[1] <= 4) run[1] = i; else runs.push([i, i]);
  });
  const found = runs.map(([from, to]) => notice('alert', from, to, to !== final, to === final ? furthest(unit) : past?.find(r => covers(r, history[from].time))?.group ?? null));
  if (status === 'watch') found.push(notice('watch', history.findLastIndex(t => t.score < 0.7) + 1, final, false, furthest(unit)));
  if (status === 'offline') found.push(notice('offline', final, final, false, null));
  return found;
}
/** Still going first, in the same order as RANKED; then the newest. */
export const NOTICES = UNITS.flatMap((u, i) => noticesOf(u, RECIPES[i]))
  .sort((a, b) => Number(!!a.end) - Number(!!b.end) || (a.end ? b.start.getTime() - a.start.getTime() : RANKED.indexOf(a.unit) - RANKED.indexOf(b.unit)));

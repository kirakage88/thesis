// What the pages show, and small helpers for it. Where it comes from: source.ts.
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
/** One number per trial; the last one is the latest trial. `value` is NaN when its sensor sends nothing, `usual` null when it is not known yet. */
export interface Figure { value: number; unit: string; digits: number; usual: readonly [number, number] | null; trials: number[] }
export interface Trial { time: Date; score: number }
export interface Unit {
  id: string; status: Status;
  /** Empty when there never was one. */
  lastTrial: string;
  /** Offline because nothing is being measured there now, not because something is wrong. */
  idle?: boolean;
  /** Every trial of the year, oldest first. */
  history: Trial[];
  /** The last 20 of them, or fewer for a new unit. */
  scores: number[];
  /** NaN when it is not known. */
  distance: Record<Group, number>;
  channels: Record<Group, Channel[]>;
  figures: Record<Group, Figure[]>;
  /** Vibration spectrum of 10 s: m/s² at 0.1, 0.2 … 50 Hz. Missing when none was sent. */
  spectrum?: number[];
  /** Only while data arrives every second: its last scores. `raw` covers 10 s, `main` is the score.
   *  `at`: seconds before `time`, 0 or less; without it there is one score every second. */
  live?: { time: Date; main: number[]; raw: number[]; at?: number[] };
}

/** A MADE-UP spectrum for the pages with made-up numbers: a floor and one peak at `peak` Hz. */
export const pretendSpectrum = (rms: number, peak: number) => Array.from({ length: 500 }, (_, i) =>
  rms * Math.SQRT2 * (0.03 + 0.02 * Math.abs(Math.sin(1.7 * i)) + 0.95 * Math.exp(-((((i + 1) / 10 - peak) / 0.25) ** 2))));

/** Leaves out what is missing (NaN); NaN when nothing is left. */
export const mean = (v: number[]) => { const have = v.filter(Number.isFinite); return have.reduce((a, b) => a + b, 0) / have.length; };
/** A number as text, or a dash when it is missing. */
export const text = (v: number, digits: number, unit = '') => (Number.isFinite(v) ? `${v.toFixed(digits)}${unit && ` ${unit}`}` : '–');
export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const day = (d: Date) => `${d.getDate()} ${MONTHS[d.getMonth()]}`;
export const moment = (d: Date) => `${day(d)}, ${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'AM' : 'PM'}`;
/** Time of day with seconds. */
export const clock = (d: Date) => `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')} ${d.getHours() < 12 ? 'AM' : 'PM'}`;

/** The sensor group furthest from normal, or null when no distance is known. */
export const furthest = (u: Unit) => (Object.keys(GROUPS) as Group[]).reduce<Group | null>((a, b) => (u.distance[b] > (a ? u.distance[a] : -1) ? b : a), null);
export const furthestName = (u: Unit) => { const g = furthest(u); return g ? GROUPS[g] : '–'; };
export const needsAttention = (u: Unit) => u.status === 'alert' || u.status === 'watch' || (u.status === 'offline' && !u.idle);
export const noData = (u: Unit) => (u.lastTrial ? `No data since ${u.lastTrial}` : 'No data yet');
/** The newest score, or a dash when there is none. */
export const latest = (u: Unit) => (u.status === 'offline' || u.status === 'unscored' ? '–' : u.scores.at(-1)?.toFixed(2) ?? '–');

/** One stretch of trials that needed attention. `end` is null while it goes on. */
export interface Notice {
  id: string; unit: Unit; status: 'alert' | 'watch' | 'offline';
  start: Date; end: Date | null;
  /** First and last trial, as places in `unit.history`. */
  from: number; to: number;
  high: number; group: Group | null;
  /** Live only: the score of every second around it, instead of trials. */
  trace?: Trial[];
}

/** Everything on the pages at one moment. */
export interface Data {
  units: Unit[];
  /** The same units, worst first; within a status, the highest score first. */
  ranked: Unit[];
  /** Still going first, in the order of `ranked`; then the newest. */
  notices: Notice[];
  /** The days that History shows, oldest first. Keep the same array while the day is the same. */
  days: Date[];
  /** The unit to show until one is picked; otherwise the first of `units`. */
  first?: string;
  /** Only in demo mode, and with real live data (`real`). */
  live?: { connected: boolean; models: string[]; model: number; real?: true; /** Some of the online data was made up by simulate_live.py. */ simulated?: boolean };
}
/** The days of the last 12 months up to `today`, oldest first. */
export const daysTo = (today: Date) => Array.from({ length: 359 }, (_, i) => new Date(today.getFullYear(), today.getMonth(), today.getDate() - 358 + i));

const WORST: Status[] = ['alert', 'watch', 'offline', 'unscored', 'normal'];
const rank = (u: Unit) => (u.idle ? WORST.length : WORST.indexOf(u.status));
/** `steady` keeps units with the same status in their own order, so that lists do not jump every second. */
export function arrange(units: Unit[], notices: Notice[], days: Date[], steady = false): Data {
  const ranked = [...units].sort((a, b) => rank(a) - rank(b) || (steady ? 0 : (b.scores.at(-1) ?? 0) - (a.scores.at(-1) ?? 0)));
  const inOrder = [...notices].sort((a, b) => Number(!!a.end) - Number(!!b.end) || (a.end ? b.start.getTime() - a.start.getTime() : ranked.indexOf(a.unit) - ranked.indexOf(b.unit)));
  return { units, ranked, notices: inOrder, days };
}

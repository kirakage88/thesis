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
/** One number per trial; the last one is the latest trial. */
export interface Figure { value: number; unit: string; digits: number; usual: readonly [number, number]; trials: number[] }
export interface Trial { time: Date; score: number }
export interface Unit {
  id: string; status: Status; lastTrial: string;
  /** Every trial of the year, oldest first. */
  history: Trial[];
  /** The last 20 of them, or fewer for a new unit. */
  scores: number[];
  distance: Record<Group, number>;
  channels: Record<Group, Channel[]>;
  figures: Record<Group, Figure[]>;
  /** Only while data arrives every second: the scores of the last 3 minutes. `raw` covers 10 s, `main` is the score. */
  live?: { time: Date; main: number[]; raw: number[] };
}

export const mean = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const day = (d: Date) => `${d.getDate()} ${MONTHS[d.getMonth()]}`;
export const moment = (d: Date) => `${day(d)}, ${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')} ${d.getHours() < 12 ? 'AM' : 'PM'}`;
/** Time of day with seconds. */
export const clock = (d: Date) => `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')} ${d.getHours() < 12 ? 'AM' : 'PM'}`;

/** The sensor group furthest from normal. */
export const furthest = (u: Unit) => (Object.keys(GROUPS) as Group[]).reduce((a, b) => (u.distance[b] > u.distance[a] ? b : a));
/** The newest score, or a dash when there is none. */
export const latest = (u: Unit) => (u.status === 'offline' ? '–' : u.scores.at(-1)?.toFixed(2) ?? '–');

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
  /** Only in demo mode. */
  live?: { connected: boolean; models: string[]; model: number };
}
const WORST: Status[] = ['alert', 'watch', 'offline', 'normal'];
/** `steady` keeps units with the same status in their own order, so that lists do not jump every second. */
export function arrange(units: Unit[], notices: Notice[], days: Date[], steady = false): Data {
  const ranked = [...units].sort((a, b) => WORST.indexOf(a.status) - WORST.indexOf(b.status) || (steady ? 0 : (b.scores.at(-1) ?? 0) - (a.scores.at(-1) ?? 0)));
  const inOrder = [...notices].sort((a, b) => Number(!!a.end) - Number(!!b.end) || (a.end ? b.start.getTime() - a.start.getTime() : ranked.indexOf(a.unit) - ranked.indexOf(b.unit)));
  return { units, ranked, notices: inOrder, days };
}

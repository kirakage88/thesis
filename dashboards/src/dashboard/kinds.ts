// What the readings and figures of each sensor group are, for the demo and the real live data.
import { type Group, GROUPS } from './data';

export const KEYS = Object.keys(GROUPS) as Group[];
/** Unit of measure, decimals, and what to multiply by. */
export type Kind = [unit: string, digits: number, times?: number];
export const FIGURES: Record<Group, Kind[]> = {
  ambient: [['°C', 1], ['%', 0]], thermal: [['°C', 1], ['°C', 1], ['°C', 1], ['°C', 1]],
  current: [['A', 2], ['A', 3], ['A/min', 2, 60]], vibration: [['m/s²', 2], ['', 1], ['Hz', 1]], airflow: [['m/s', 1], ['m/s', 2]],
};
export const READINGS: Record<Group, [label: string, ...Kind][]> = {
  ambient: [['Room temperature', '°C', 1], ['Humidity', '%', 0]], thermal: [['Inlet', '°C', 1], ['Outlet', '°C', 1], ['Coil', '°C', 1]],
  current: [['Current', 'A', 2]], vibration: [['Vibration', 'm/s²', 2]], airflow: [['Air speed', 'm/s', 1]],
};
/** Gives every group its share of a flat list. */
export function share<T, R>(kinds: Record<Group, T[]>, make: (kind: T, place: number) => R) {
  let place = 0;
  return Object.fromEntries(KEYS.map(g => [g, kinds[g].map(k => make(k, place++))])) as Record<Group, R[]>;
}

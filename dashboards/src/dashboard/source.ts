// Where every page gets its data. It starts with the sample; in demo mode live.ts, and online cloud.ts, call
// `source.set` with new data once a second, and every page follows. The online build never shows the sample.
import { useSyncExternalStore } from 'react';
import { ONLINE } from '../shared/online';
import { arrange, type Data } from './data';
import { sampleData } from './sample';

export function createSource(first: Data) {
  const listeners = new Set<() => void>();
  let data = first;
  return {
    get: () => data,
    /** Replaces everything at once, so that units and alerts always belong together. */
    set(next: Data) { data = next; listeners.forEach(tell => tell()); },
    subscribe(tell: () => void) { listeners.add(tell); return () => { listeners.delete(tell); }; },
  };
}
export const source = createSource(ONLINE ? arrange([], [], []) : sampleData());
export const useData = () => useSyncExternalStore(source.subscribe, source.get);

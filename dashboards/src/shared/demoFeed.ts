// The messages of codes/experiment/demo/demo_server.py. Lists are in the order of `models`, GROUPS and FEATURES.
export interface DemoUnit {
  /** Score of the last 60 s, and of the last 10 s, one per model. */
  s: number[]; w: number[];
  /** Distance of each sensor group, the newest readings, and the features of the last 60 s. */
  d: number[]; r: number[]; f: number[];
  /** Seconds since each sensor group was destabilized; 0 when it was not. */
  on: number[];
}
export interface DemoAlert { id: string; unit: string; model: number; start: number; end: number | null; high: number; group: string }
export interface Tick { time: number; units: Record<string, DemoUnit>; alerts: DemoAlert[] }
export interface Hello extends Tick {
  models: string[]; usual: [number, number][];
  before: Record<string, { f: number[][]; s: number[][]; main: number[][]; raw: number[][]; r: number[][] }>;
}

/** Follows the demo. The browser connects again by itself; then a new `hello` arrives. */
export function followDemo({ hello, tick, lost }: { hello: (h: Hello) => void; tick: (t: Tick) => void; lost: () => void }) {
  const events = new EventSource('/api/demo/events');
  const read = <T,>(use: (value: T) => void) => (e: MessageEvent<string>) => use(JSON.parse(e.data) as T);
  events.addEventListener('hello', read(hello));
  events.addEventListener('tick', read(tick));
  // After an error page the browser gives up, so start again.
  let again = 0;
  events.onerror = () => {
    lost();
    if (events.readyState === EventSource.CLOSED && !again) again = window.setTimeout(() => { stop = followDemo({ hello, tick, lost }); }, 2000);
  };
  let stop = () => { clearTimeout(again); events.close(); };
  return () => stop();
}

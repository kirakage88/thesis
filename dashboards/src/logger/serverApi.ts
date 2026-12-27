import { EMPTY, type LoggerApi, type LoggerState } from './api';

const QUIET_MS = 5000; // the program sends something at least every 2 s
const RETRY_MS = 1000;

/** One request to the logger program. */
export async function ask(path: string, body?: object) {
  const reply = await fetch(path, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .catch(() => { throw new Error('The logger program does not answer.'); });
  const data = await reply.json().catch(() => null);
  if (!reply.ok) throw new Error(data?.error ?? 'The logger program does not answer.');
  return data;
}

/** Talks to logger_server.py. The page shows what the program says and never keeps a trial itself. */
export function createServerApi(): LoggerApi {
  const listeners = new Set<() => void>();
  let state = EMPTY;
  const set = (next: LoggerState) => { state = next; listeners.forEach(tell => tell()); };

  function connect() {
    const events = new EventSource('/api/events');
    let quiet: ReturnType<typeof setTimeout>;
    const heard = () => { clearTimeout(quiet); quiet = setTimeout(lost, QUIET_MS); };
    // Always start over with a new connection: the browser itself gives up after some errors.
    const lost = () => {
      clearTimeout(quiet);
      events.close();
      if (state.link !== 'server-lost') set({ ...state, link: 'server-lost', nodes: EMPTY.nodes, live: EMPTY.live });
      setTimeout(connect, RETRY_MS);
    };
    events.addEventListener('state', e => { heard(); set({ ...EMPTY, ...JSON.parse(e.data), link: 'ok' }); });
    events.addEventListener('signal', heard);
    events.onerror = lost;
    heard();
  }
  connect();

  const send = async (path: string, body: object = {}) => { await ask(path, body); };

  return {
    getState: () => state,
    subscribe(onChange) { listeners.add(onChange); return () => listeners.delete(onChange); },
    start: () => send('/api/trials'),
    stop: () => send('/api/abort'),
    undo: (name, reason) => send('/api/trials/undo', { name, reason }),
    refetch: name => send('/api/trials/refetch', { name }),
    checkNodes: () => send('/api/check'),
    acknowledge: () => send('/api/acknowledge'),
    watchLive: () => send('/api/live'),
    checkVibration: on => send('/api/vibration', { on }),
    getUnits: async () => (await ask('/api/units')).units,
    getSetup: unit => ask(`/api/setup?unit=${encodeURIComponent(unit)}`),
    saveSetup: setup => send('/api/setup', setup),
  };
}

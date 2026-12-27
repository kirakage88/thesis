import { EMPTY, type LoggerApi, type LoggerState, type NodeView, type Setup } from './api';

const SAMPLE: Setup = {
  unit_id: 'AC-07', unit_type: 'healthy', visit_id: '1', phase: 'normal', fault_type: 'none',
  location: 'SBM', setpoint_meta: '20', room_air_speed: '', room_air_speed_method: '',
};

/** A pretend logger for looking at the page without the logger program: /logger/?preview */
export function createPreviewApi(seconds = 5): LoggerApi {
  const TICK = 100;
  const listeners = new Set<() => void>();
  let state: LoggerState = { ...EMPTY, link: 'ok', mode: 'preview', stage: 'ready', setup: SAMPLE };
  let timer: ReturnType<typeof setInterval> | undefined;
  const set = (change: Partial<LoggerState>) => {
    state = { ...state, ...change };
    listeners.forEach(tell => tell());
  };
  const end = (change: Partial<LoggerState>) => { clearInterval(timer); set({ progress: 0, ...change }); };
  const all = (to: NodeView['state']) => state.nodes.map(({ id }) => ({ id, state: to }));
  const count = (saved: number) => ({ saved, undoable: saved ? { name: 'preview', time: 'now' } : null });

  return {
    getState: () => state,
    subscribe(onChange) { listeners.add(onChange); return () => listeners.delete(onChange); },
    async start() {
      if (state.stage === 'recording' || state.saved >= state.planned) return;
      const began = performance.now();
      set({ stage: 'recording', progress: 0, secondsLeft: 60 });
      timer = setInterval(() => {
        const progress = (performance.now() - began) / (seconds * 1000);
        if (progress < 1) return set({ progress, secondsLeft: 60 * (1 - progress) });
        const saved = state.saved + 1;
        end({ ...count(saved), stage: saved === state.planned ? 'complete' : 'saved' });
      }, TICK);
    },
    async stop() { if (state.stage === 'recording') end({ stage: 'stopped' }); },
    async undo() { if (state.saved) set({ ...count(state.saved - 1), invalid: state.invalid + 1, stage: 'undone' }); },
    async refetch() {},
    async checkNodes() {
      if (state.checking) return;
      set({ checking: true, nodes: all('checking') });
      state.nodes.forEach(({ id }, i) => setTimeout(() => {
        set({ nodes: state.nodes.map(n => n.id === id ? { id, state: 'connected' } : n), checking: i < state.nodes.length - 1 });
      }, 450 * (i + 1)));
    },
    async acknowledge() {},
    async watchLive() {
      set({ live: [
        { id: 1, state: 'ok', signal: -51, note: '', values: [['Temperature', '24.0 °C'], ['Humidity', '55 %'], ['A (outlet)', '12.0 °C'], ['B (coil)', '8.0 °C'], ['C (inlet)', '24.0 °C']] },
        { id: 2, state: 'ok', signal: -60, note: '', values: [['Current', '5.020 A'], ['Row age', '1 s']] },
        { id: 3, state: 'ok', signal: -53, note: '', values: [['X', '-1.000 g'], ['Y', '0.002 g'], ['Z', '-0.001 g']] },
        { id: 4, state: 'ok', signal: -54, note: '', values: [['Airspeed', '4.10 m/s'], ['Sensor', '0.350 V']] },
      ] });
    },
    async checkVibration(on) {
      const amp = Array.from({ length: 500 }, (_, i) => 0.002 + 0.001 * Math.abs(Math.sin(i * 1.7)) + (i === 199 ? 0.06 : 0));
      set({ vibration: on ? { running: true, seconds: 12, rms: 0.045, peak: 20, amp, note: '' } : state.vibration && { ...state.vibration, running: false } });
    },
    async getUnits() { return ['AC-07']; },
    async getSetup(unit) {
      const values = { ...SAMPLE, unit_id: unit };
      const sample = { visit: '1', phase: 'normal', fault: 'none', valid: 20, invalid: 0, days: ['2026-12-25'], values };
      return { unit, sessions: [sample], fresh: { ...values, visit_id: '2' } };
    },
    async saveSetup(setup) { set({ setup, ...count(0), invalid: 0, planned: setup.phase === 'recovery' ? 10 : 20, stage: 'ready' }); },
  };
}

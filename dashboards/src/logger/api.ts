// What the logger page needs from the backend. The page only knows this interface.
// serverApi.ts talks to logger_server.py; previewApi.ts plays a pretend one without it.
// Steps: documents/plans/2026-12-25_logger_build_phases.md

export const NODES = { 1: 'Ambient', 2: 'Current', 3: 'Vibration', 4: 'Airflow' } as const;
export type NodeId = keyof typeof NODES;

export type Link = 'connecting' | 'ok' | 'server-lost'; // the page's line to the logger program
export type Receiver = 'ok' | 'silent' | 'lost' | 'busy' | 'not-found'; // the program's line to the receiver
export type Stage =
  | 'setup' | 'ready' | 'starting' | 'recording' | 'finishing' | 'refetching'
  | 'saved' | 'incomplete' | 'stopped' | 'undone' | 'complete';

export interface NodeView {
  id: NodeId;
  state: 'unknown' | 'checking' | 'connected' | 'weak' | 'missing' | 'waiting' | 'receiving' | 'silent';
  got?: number; // packets, or samples for the current node
  want?: number;
  detail?: string; // latest reading and signal, after a node check
}

/** One node on the Live tab: raw readings, as [label, text]. */
export interface LiveNode { id: NodeId; state: 'waiting' | 'ok' | 'missing'; values: [string, string][]; signal: number | null; note: string }

/** The vibration check on the Live tab. amp is the spectrum of the last 10 s, 0.1 Hz apart, up to 50 Hz. */
export interface Vibration { running: boolean; seconds: number; rms: number | null; peak: number | null; amp: number[]; note: string }

/** The names are the ones saved in metadata.json. */
export interface Setup {
  unit_id: string; unit_type: string; visit_id: string; phase: string; fault_type: string;
  location: string; setpoint_meta: string; room_air_speed: string; room_air_speed_method: string;
}
/** Trials already saved with one visit, phase and fault. `values` fills the form to continue them. */
export interface Session { visit: string; phase: string; fault: string; valid: number; invalid: number; days: string[]; values: Setup }
export interface SetupOptions { unit: string; sessions: Session[]; fresh: Setup } // sessions: newest first
export interface TrialRef { name: string; time: string }

export interface LoggerState {
  link: Link;
  mode: 'real' | 'simulation' | 'preview' | null; // null: not known yet
  setup: Setup | null; // null: no unit chosen yet
  stage: Stage;
  progress: number; // 0 to 1, of the running trial
  secondsLeft: number;
  saved: number;
  invalid: number;
  planned: number;
  means: Partial<Record<NodeId, string>>; // raw mean per node of the last saved trial
  nodes: readonly NodeView[];
  problems: string[]; // about the last trial or node check
  message: string | null; // a problem with the receiver or the logger program
  undoable: TrialRef | null;
  refetch: TrialRef | null; // the last trial, when its current data may still arrive
  checking: boolean;
  receiver: Receiver;
  cutShort: boolean; // a trial was cut short and the researcher has not seen that yet
  live: readonly LiveNode[];
  vibration: Vibration | null; // null: not checked yet
}

/** A command that cannot be done rejects with a message for the page. */
export interface LoggerApi {
  getState(): LoggerState;
  subscribe(onChange: () => void): () => void;
  start(): Promise<void>;
  stop(): Promise<void>;
  undo(name: string, reason: string): Promise<void>;
  refetch(name: string): Promise<void>;
  checkNodes(): Promise<void>;
  acknowledge(): Promise<void>;
  watchLive(): Promise<void>; // the Live tab calls it about once a second
  checkVibration(on: boolean): Promise<void>;
  getUnits(): Promise<string[]>;
  getSetup(unit: string): Promise<SetupOptions>;
  saveSetup(setup: Setup): Promise<void>;
}

export const EMPTY: LoggerState = {
  link: 'connecting', mode: null, setup: null, stage: 'setup', progress: 0, secondsLeft: 60, saved: 0, invalid: 0, planned: 20, means: {},
  nodes: ([1, 2, 3, 4] as const).map(id => ({ id, state: 'unknown' })),
  problems: [], message: null, undoable: null, refetch: null, checking: false, receiver: 'ok', cutShort: false,
  live: ([1, 2, 3, 4] as const).map(id => ({ id, state: 'waiting', values: [], signal: null, note: '' })),
  vibration: null,
};

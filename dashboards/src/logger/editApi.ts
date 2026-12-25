// Editing saved trials, as trial_editor.py does. The logger program checks and writes; the page only asks.
import { ask } from './serverApi';

export const FIELDS = {
  phase: 'Phase', fault_type: 'Fault', location: 'Location', setpoint_meta: 'Set point (°C)',
  room_air_speed: 'Room air speed (m/s)', room_air_speed_method: 'Air speed method',
} as const;
export type FieldName = keyof typeof FIELDS;
export type Changes = Partial<Record<FieldName, string>>; // '' clears a field

interface Described {
  valid: number; invalid: number; days: string[];
  values: Record<FieldName, string | null>; // null: the trials differ
  shown: Record<FieldName, string>;
}
export interface TrialRow { name: string; time: string; invalid: boolean; pair: string }
export interface EditSession extends Described { id: string; trials: TrialRow[] }
export interface EditVisit extends Described { visit: string; sessions: EditSession[] }
export interface EditUnit { unit: string; visits: EditVisit[] }
export interface Selection { unit: string; visit: string; session: string | null } // null: all sessions of the visit
export interface Preview {
  trials: number;
  changes: { label: string; now: string; after: string }[];
  pairs: { visit: string; session: string; from: string; to: string }[];
  moved: number; // trials whose pair_id changes
  token: string | null; // saving needs it: the files must still be as previewed
}

export interface EditApi {
  getUnits(): Promise<string[]>;
  list(unit: string): Promise<EditUnit>;
  preview(chosen: Selection, changes: Changes): Promise<Preview>;
  save(chosen: Selection, changes: Changes, token: string): Promise<void>;
  invalidate(chosen: Selection, names: string[], reason: string): Promise<void>;
}

export const serverEditApi: EditApi = {
  getUnits: async () => (await ask('/api/units')).units,
  list: unit => ask(`/api/edit?unit=${encodeURIComponent(unit)}`),
  preview: (chosen, changes) => ask('/api/edit/preview', { ...chosen, changes }),
  save: (chosen, changes, token) => ask('/api/edit/save', { ...chosen, changes, token }),
  invalidate: (chosen, names, reason) => ask('/api/edit/invalidate', { ...chosen, names, reason }),
};

/** One made-up visit, for /logger/?preview. */
export function createPreviewEditApi(): EditApi {
  const values = { phase: 'normal', fault_type: 'none', location: 'SBM', setpoint_meta: '20', room_air_speed: '', room_air_speed_method: '' };
  const shown = { ...values, room_air_speed: 'blank', room_air_speed_method: 'blank' };
  const trials = Array.from({ length: 20 }, (_, i) => ({ name: `trial${i}`, time: `09:${String(i * 2).padStart(2, '0')}`, invalid: false, pair: String(i + 1) }));
  const group = { valid: 20, invalid: 0, days: ['2026-12-25'], values, shown };
  const nothing = async () => { throw new Error('Preview: nothing is saved.'); };
  return {
    getUnits: async () => ['AC-07'],
    list: async unit => ({ unit, visits: [{ ...group, visit: '1', sessions: [{ ...group, id: 'sample', trials }] }] }),
    preview: async (_, changes) => ({
      trials: 20, moved: 0, pairs: [], token: 'preview',
      changes: Object.entries(changes).map(([key, after]) => ({ label: FIELDS[key as FieldName], now: shown[key as FieldName], after: after || 'blank' })),
    }),
    save: nothing,
    invalidate: nothing,
  };
}

import { Check } from 'lucide-react';
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from 'react';
import type { LoggerApi, Setup, SetupOptions } from './api';
import { HideInvalid, useHideInvalid } from './HideInvalid';
import { Modal } from './Modal';
import css from './logger.module.css';

// The same lists as trial_editor.FIELDS; the logger program checks them again.
const PHASES = { normal: 'normal (healthy unit)', pre: 'pre (before the fault)', post: 'post (with the fault)', recovery: 'recovery (fault removed)' };
const FAULTS = { none: 'none (healthy unit)', blocked_return_air: 'blocked_return_air (F1)', reduced_fan_speed: 'reduced_fan_speed (F2)', loose_front_panel: 'loose_front_panel (F3)' };
// The two healthy sites and the injected units' homes. Fixed, so that H4b sees one spelling per site.
const LOCATIONS = { 'SBM-AVR': 'SBM-AVR', Engineering: 'Engineering', residential: 'residential' };
const METHODS = { thermal: 'thermal anemometer', vane: 'rotating vane', constant: 'constant 0.1 m/s' };

function Label({ text, children }: { text: string; children: ReactNode }) {
  return <label className={css.field}><span>{text}</span>{children}</label>;
}

function Choice({ text, value, options, onChange }: { text: string; value: string; options: Record<string, string>; onChange: (v: string) => void }) {
  return (
    <Label text={text}>
      <select className={css.input} value={value} onChange={e => onChange(e.target.value)}>
        <option value="">blank</option>
        {value && !(value in options) && <option value={value}>{value}</option>}
        {Object.entries(options).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
    </Label>
  );
}

/** The terminal logger's questions as one form. */
export function SetupDialog({ api, current, onClose }: { api: LoggerApi; current: Setup | null; onClose: () => void }) {
  const [unit, setUnit] = useState(current?.unit_id ?? '');
  const [units, setUnits] = useState<string[]>([]);
  const [options, setOptions] = useState<SetupOptions | null>(null);
  const [form, setForm] = useState<Setup | null>(current);
  const [error, setError] = useState('');
  const [hide, setHide] = useHideInvalid();

  useEffect(() => { api.getUnits().then(setUnits).catch(() => setUnits([])); }, [api]);

  // The logger program sends its state again and again; `current` is then a new object with the same content.
  // It must not start the lookup again, because that replaces what was typed.
  const now = useRef(current);
  now.current = current;

  // Look the unit up shortly after the typing stops.
  useEffect(() => {
    setOptions(null);
    if (!unit.trim()) return setForm(null);
    let gone = false;
    const timer = setTimeout(() => {
      api.getSetup(unit).then(found => {
        if (gone) return;
        setOptions(found);
        setError('');
        const was = now.current;
        setForm(was && was.unit_id === found.unit ? was : found.fresh);
      }).catch((e: Error) => { if (!gone) { setForm(null); setError(e.message); } });
    }, 300);
    return () => { gone = true; clearTimeout(timer); };
  }, [api, unit]);

  const change = (key: keyof Setup) => (value: string) => setForm(f => f && { ...f, [key]: value });
  const type = (key: keyof Setup) => (e: { target: { value: string } }) => change(key)(e.target.value);
  const pick = (from: Setup) => { setForm(from); setError(''); };
  // A row with only invalid trials has nothing left to show when they are hidden.
  const rows = options?.sessions.filter(s => !hide || s.valid > 0) ?? [];
  // The saved row that the form continues, if any.
  const picked = rows.findIndex(s => form && form.visit_id === s.values.visit_id
    && form.phase === s.values.phase && form.fault_type === s.values.fault_type);
  const simulated = api.getState().mode === 'simulation';
  const save = (e: FormEvent) => {
    e.preventDefault();
    if (!form || !options) return;
    api.saveSetup({ ...form, unit_id: options.unit }).then(onClose).catch((x: Error) => setError(x.message));
  };

  return (
    <Modal title="Unit and visit" onClose={onClose}>
      <form onSubmit={save} className={css.setup}>
        <Label text="Unit ID">
          <input className={css.input} value={unit} onChange={e => setUnit(e.target.value)} list="units" autoFocus autoComplete="off" placeholder="for example AC-07 or INJ-1" />
        </Label>
        <datalist id="units">{units.map(u => <option key={u} value={u} />)}</datalist>

        {options && options.sessions.length === 0 && (
          <p className="small">No trials saved for {options.unit} yet.{simulated && ' The simulation starts empty and does not show your real data.'}</p>
        )}
        {options && options.sessions.length > 0 && (
          <div className={css.saved}>
            <p>Saved visits. Choose one to continue it, or start a new one.</p>
            <HideInvalid hide={hide} onChange={setHide} />
            <ul>
              {rows.map((s, i) => (
                <li key={i}>
                  <button type="button" aria-pressed={i === picked} onClick={() => pick(s.values)}>
                    <b>Visit {s.visit}</b>
                    <span>{s.phase}{s.fault !== 'none' && s.fault !== '-' && ` · ${s.fault}`}</span>
                    <span>{s.valid} valid{!hide && s.invalid > 0 && `, ${s.invalid} invalid`} · {s.days.map(d => d.slice(5)).join(', ')}</span>
                  </button>
                </li>
              ))}
            </ul>
            <button type="button" className="button well" aria-pressed={picked < 0 && form?.visit_id === options.fresh.visit_id} onClick={() => pick(options.fresh)}>
              New visit {options.fresh.visit_id}
            </button>
          </div>
        )}

        {form && (
          <div className={css.answers} inert={!options}>{/* not until the unit is looked up: these may belong to the last one */}
            <Label text="Visit"><input className={css.input} value={form.visit_id} onChange={type('visit_id')} /></Label>
            <Choice text="Phase" value={form.phase} options={PHASES} onChange={change('phase')} />
            <Choice text="Fault" value={form.fault_type} options={FAULTS} onChange={change('fault_type')} />
            <Label text="Unit type"><input className={css.input} value={form.unit_type} onChange={type('unit_type')} /></Label>
            <Choice text="Location" value={form.location} options={LOCATIONS} onChange={change('location')} />
            <Label text="Set point (°C)"><input className={css.input} inputMode="decimal" value={form.setpoint_meta} onChange={type('setpoint_meta')} /></Label>
            <Label text="Room air speed (m/s)"><input className={css.input} inputMode="decimal" value={form.room_air_speed} onChange={type('room_air_speed')} /></Label>
            <Choice text="Air speed method" value={form.room_air_speed_method} options={METHODS} onChange={change('room_air_speed_method')} />
          </div>
        )}

        {error && <p role="alert">{error}</p>}
        <button className="button main" disabled={!form || !options}><Check size={20} />Use these</button>
      </form>
    </Modal>
  );
}

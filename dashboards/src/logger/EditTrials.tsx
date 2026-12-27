import { ArrowRight, Check, X } from 'lucide-react';
import { type ReactNode, useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import type { LoggerApi, Stage } from './api';
import { type Changes, type EditApi, type EditUnit, type FieldName, FIELDS, type Preview, type Selection } from './editApi';
import { HideInvalid, useHideInvalid } from './HideInvalid';
import { Modal } from './Modal';
import css from './logger.module.css';

// The same lists as trial_editor.FIELDS; the logger program checks them again.
const OPTIONS: Partial<Record<FieldName, readonly string[]>> = {
  phase: ['normal', 'pre', 'post', 'recovery'],
  fault_type: ['none', 'blocked_return_air', 'reduced_fan_speed', 'loose_front_panel'],
  room_air_speed_method: ['thermal', 'vane', 'constant'],
  location: ['SBM-AVR', 'Engineering', 'residential'],
};
const PER_SESSION: FieldName[] = ['phase', 'fault_type'];
const RUNNING: Stage[] = ['starting', 'recording', 'finishing', 'refetching'];
const KEEP = 'keep';

const counts = (x: { valid: number; invalid: number }, hide: boolean) => `${x.valid} valid${x.invalid && !hide ? `, ${x.invalid} invalid` : ''}`;
const dates = (days: string[]) => days.map(d => d.slice(5)).join(', ');

function PickList({ title, rows, picked, onPick, extra }: { title: string; rows: { id: string; text: ReactNode }[]; picked: string | null; onPick: (id: string) => void; extra?: ReactNode }) {
  const list = useRef<HTMLUListElement>(null);
  // The picked row may be far down a long list. Only the list scrolls, never the page.
  useEffect(() => {
    const box = list.current!, row = box.querySelector('[aria-pressed=true]')?.parentElement;
    if (row) box.scrollTop = Math.min(row.offsetTop - box.offsetTop, Math.max(box.scrollTop, row.offsetTop - box.offsetTop + row.offsetHeight - box.clientHeight));
  }, [picked, rows.length]);
  return (
    <section className={`card panel ${css.pick}`}>
      <header><h2>{title}</h2>{extra}</header>
      <ul ref={list}>
        {rows.map(r => <li key={r.id}><button aria-pressed={r.id === picked} onClick={() => onPick(r.id)}>{r.text}</button></li>)}
      </ul>
    </section>
  );
}

function InvalidateDialog({ count, onClose, onConfirm }: { count: number; onClose: () => void; onConfirm: (reason: string) => Promise<void> }) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  return (
    <Modal title="Mark as invalid" onClose={onClose}>
      <form className={css.setup} onSubmit={e => { e.preventDefault(); onConfirm(reason).then(onClose).catch((x: Error) => setError(x.message)); }}>
        <p>Move {count} trial{count > 1 && 's'} to INVALID? Nothing is deleted, but there is no button to bring them back.</p>
        <label className={css.field}><span>Why are they invalid?</span><input className={css.input} value={reason} onChange={e => setReason(e.target.value)} maxLength={200} autoFocus required /></label>
        {error && <p role="alert">{error}</p>}
        <button className="button main" disabled={!reason.trim()}>Move to INVALID</button>
      </form>
    </Modal>
  );
}

export function EditTrials({ api, edit }: { api: LoggerApi; edit: EditApi }) {
  const { link, stage, setup } = useSyncExternalStore(api.subscribe, api.getState);
  const [units, setUnits] = useState<string[]>([]);
  const [unit, setUnit] = useState<string | null>(setup?.unit_id ?? null);
  const [listed, setListed] = useState<EditUnit | null>(null);
  const [visitId, setVisitId] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null | undefined>(undefined); // undefined: the newest, null: all
  const [changes, setChanges] = useState<Changes>({});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [ticked, setTicked] = useState<ReadonlySet<string>>(new Set());
  const [confirming, setConfirming] = useState(false);
  const [note, setNote] = useState('');
  const [hide, setHide] = useHideInvalid();
  const connected = link === 'ok';
  const running = RUNNING.includes(stage);

  useEffect(() => {
    if (!connected) return;
    edit.getUnits().then(found => { setUnits(found); setUnit(u => u && found.includes(u) ? u : found[0] ?? null); })
      .catch((e: Error) => setNote(e.message));
  }, [edit, connected]);

  const load = useCallback(() => {
    if (!unit) return;
    edit.list(unit).then(setListed).catch((e: Error) => { setListed(null); setNote(e.message); });
  }, [edit, unit]);
  // Again after a trial: it adds to the lists.
  useEffect(() => { if (connected && !running) load(); }, [load, connected, running]);

  // Hidden: invalid trials, and the visits and sessions that hold nothing else.
  const shownRow = (x: { valid: number }) => !hide || x.valid > 0;
  const visits = listed && listed.unit === unit ? listed.visits.filter(shownRow) : [];
  const visit = visits.find(v => v.visit === visitId) ?? visits.at(-1);
  const sessions = visit?.sessions.filter(shownRow) ?? [];
  const session = sessionId === null ? null : sessions.find(s => s.id === sessionId) ?? sessions.at(-1);
  const group = session === null ? visit : session;
  const chosen: Selection | null = unit && visit && group ? { unit, visit: visit.visit, session: session ? session.id : null } : null;
  const key = JSON.stringify(chosen);

  const fresh = () => { setChanges({}); setTicked(new Set()); setNote(''); };

  // Ask what saving would do, shortly after the last change.
  useEffect(() => {
    setPreview(null);
    if (!chosen || running || Object.keys(changes).length === 0) return;
    let gone = false;
    const timer = setTimeout(() => {
      edit.preview(chosen, changes).then(p => { if (!gone) { setPreview(p); setNote(''); } })
        .catch((e: Error) => { if (!gone) setNote(e.message); });
    }, 300);
    return () => { gone = true; clearTimeout(timer); };
    // `key` stands for the chosen trials; `listed` asks again after the files were read again.
  }, [edit, key, changes, listed, running]);

  const set = (field: FieldName, value: string | undefined) => setChanges(c => {
    const next = { ...c, [field]: value };
    if (value === undefined) delete next[field];
    return next;
  });

  const save = () => {
    if (!chosen || !preview?.token) return;
    edit.save(chosen, changes, preview.token)
      .then(() => { setChanges({}); setNote(`Saved ${preview.trials} trials.`); load(); })
      .catch((e: Error) => { setNote(e.message); setPreview(null); load(); });
  };

  const valid = session ? session.trials.filter(t => !t.invalid) : [];
  const marked = valid.filter(t => ticked.has(t.name));
  const toMark = marked.length ? marked : valid;
  const invalidate = async (reason: string) => {
    if (!chosen) return;
    await edit.invalidate(chosen, toMark.map(t => t.name), reason);
    setTicked(new Set());
    setNote(`Moved ${toMark.length} to INVALID.`);
    load();
  };

  return (
    <div className={css.edit}>
      <div className={css.picks}>
        <PickList title="Unit" picked={unit} rows={units.map(u => ({ id: u, text: u }))} onPick={u => { setUnit(u); setVisitId(null); setSessionId(undefined); fresh(); }} />
        <PickList title="Visit" picked={visit?.visit ?? null} onPick={v => { setVisitId(v); setSessionId(undefined); fresh(); }}
          rows={visits.map(v => ({ id: v.visit, text: <><b>Visit {v.visit}</b><span>{counts(v, hide)}</span></> }))}
          extra={<HideInvalid hide={hide} onChange={next => { setHide(next); fresh(); }} />} />
        <PickList title="Session" picked={session === null ? 'all' : session ? `:${session.id}` : null}
          onPick={id => { setSessionId(id === 'all' ? null : id.slice(1)); fresh(); }}
          rows={!visit ? [] : [{ id: 'all', text: <b>All sessions</b> }, ...sessions.map(s => ({
            id: `:${s.id}`,
            text: <><b>{s.shown.phase} · {s.shown.fault_type}</b><span>{counts(s, hide)} · {dates(s.days)}</span></>,
          }))]} />
      </div>

      <section className={`card panel ${css.form}`}>
        <header>
          <h2>Trial details</h2>
          <p className="small">{group ? `${counts(group, hide)} chosen` : unit ? `No trials for ${unit} yet` : 'No units yet'}</p>
        </header>
        <div className={css.fields}>
          {(Object.keys(FIELDS) as FieldName[]).map(field => {
            const locked = !group || running || (session === null && PER_SESSION.includes(field));
            const now = group?.shown[field] ?? '';
            const options = OPTIONS[field];
            const value = changes[field];
            return (
              <label key={field} className={css.field}>
                <span>{FIELDS[field]}</span>
                {options ? (
                  <select className={css.input} disabled={locked} value={value ?? KEEP} onChange={e => set(field, e.target.value === KEEP ? undefined : e.target.value)}>
                    <option value={KEEP}>{group ? now.startsWith('mixed') ? 'Mixed' : now : ''}</option>
                    <option value="">clear it</option>
                    {options.map(o => <option key={o} value={o}>{o}</option>)}
                  </select>
                ) : (
                  <span className={css.clearable}>
                    <input className={css.input} disabled={locked} value={value ?? group?.values[field] ?? ''}
                      placeholder={value === '' ? 'will be cleared' : group?.values[field] === null ? 'Mixed' : group ? 'blank' : ''}
                      onChange={e => set(field, e.target.value)} />
                    {!locked && (value ?? now) !== '' && (value ?? now) !== 'blank' && (
                      <button type="button" aria-label={`Clear ${FIELDS[field]}`} title="Clear" onClick={() => set(field, '')}><X size={16} /></button>
                    )}
                  </span>
                )}
              </label>
            );
          })}
        </div>

        <div className={css.compare}>
          <div className="card">
            <h3>Now</h3>
            {preview?.changes.map(c => <p key={c.label}>{c.label}: <b>{c.now}</b></p>)}
          </div>
          <ArrowRight size={20} />
          <div className="card soft">
            <h3>After saving</h3>
            {!preview && !note && !running && Object.keys(changes).length > 0 && <p>Checking…</p>}
            {preview?.changes.map(c => <p key={c.label}>{c.label}: <b>{c.after}</b></p>)}
            {preview && preview.changes.length > 0 && (
              <p>{preview.moved ? `pair_id changes in ${preview.moved} trials of this unit:` : 'pair_id: no change'}</p>
            )}
            {preview?.pairs.map(p => <p key={`${p.visit}/${p.session}`} className="small">visit {p.visit}: {p.from} becomes {p.to}</p>)}
            {preview && preview.changes.length === 0 && <p>Nothing to change.</p>}
          </div>
        </div>

        {session && (
          <div className={css.trials}>
            <p className="small">Tick trials to mark only those as invalid.</p>
            <ul>
              {(hide ? valid : session.trials).map(t => (
                <li key={t.name}>
                  <button type="button" aria-pressed={ticked.has(t.name)} disabled={t.invalid || running} title={t.invalid ? 'Already invalid' : `pair ${t.pair}`}
                    onClick={() => setTicked(old => { const next = new Set(old); if (!next.delete(t.name)) next.add(t.name); return next; })}>{t.time}</button>
                </li>
              ))}
            </ul>
          </div>
        )}

        {(note || running) && <p role="status">{running ? 'A trial is running. Editing waits until it is saved.' : note}</p>}
        <div className={css.actions}>
          <button className="button main" onClick={save} disabled={!preview?.token || running || !connected}><Check size={20} />Save changes</button>
          <button className="button well" onClick={() => setConfirming(true)} disabled={!toMark.length || running || !connected}>
            {!session ? 'Choose a session to mark as invalid' : !valid.length ? 'All already invalid' : marked.length ? `Mark ${marked.length} ticked as invalid` : `Mark all ${valid.length} as invalid`}
          </button>
        </div>
      </section>

      {confirming && <InvalidateDialog count={toMark.length} onClose={() => setConfirming(false)} onConfirm={invalidate} />}
    </div>
  );
}

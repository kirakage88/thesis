import { Check, ListRestart, Play, RadioTower, Square, TriangleAlert, Undo2 } from 'lucide-react';
import { type CSSProperties, useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Logo } from '../shared/Logo';
import { type LoggerApi, NODES, type NodeView, type Stage, type TrialRef } from './api';
import { Field } from './Field';
import { SetupDialog } from './SetupDialog';
import { UndoDialog } from './UndoDialog';
import css from './logger.module.css';

const SAY: { [S in Stage]: string } = {
  setup: 'Choose a unit',
  ready: 'Ready to record',
  starting: 'Starting',
  recording: 'Recording',
  finishing: 'Finishing',
  refetching: 'Getting current data',
  saved: 'Trial saved',
  incomplete: 'Trial not complete',
  stopped: 'Trial stopped',
  undone: 'Last trial undone',
  complete: 'Visit complete',
};
const delay = (i: number) => ({ '--i': i }) as CSSProperties;
const icon = (Icon: typeof Check, label?: string) => <span><Icon size={16} strokeWidth={2.4} aria-label={label} /></span>;

function NodeStatus({ node: { state, got = 0, want }, bare }: { node: NodeView; bare: boolean }) {
  if (state === 'connected') return <span className="status" data-status="normal">{icon(Check, 'Connected')}</span>;
  if (state === 'weak') return <span className="status" data-status="watch">Weak{icon(TriangleAlert)}</span>;
  if (state === 'missing') return <span className="status" data-status="alert">Missing{icon(TriangleAlert)}</span>;
  if (state === 'silent') return <span className="status" data-status="alert">No data{icon(TriangleAlert)}</span>;
  if (state === 'receiving') return <span>{got} of {want}</span>;
  if (state === 'waiting') return <span>After the trial</span>;
  // `bare`: the row already shows a mean, so it needs no empty placeholder.
  return bare && state !== 'checking' ? null : <i className="blank" data-checking={state === 'checking'} />;
}

export function Record({ api }: { api: LoggerApi }) {
  const { link, setup, stage, progress, secondsLeft, saved, invalid, planned, means, nodes, problems, message, undoable, refetch, checking, receiver } =
    useSyncExternalStore(api.subscribe, api.getState);
  const [refused, setRefused] = useState('');
  const [choosing, setChoosing] = useState(false);
  const [undoing, setUndoing] = useState<TrialRef | null>(null);
  const began = useRef(0);
  const recording = stage === 'recording';
  const busy = recording || checking || stage === 'starting' || stage === 'finishing' || stage === 'refetching';
  const failed = (!busy || checking) && (stage === 'incomplete' || stage === 'stopped' || stage === 'undone'); // the last trial is in INVALID
  const connected = link === 'ok';
  const full = Boolean(setup) && saved >= planned;
  // Without a unit, or with a full visit, the main button opens the unit form instead.
  const choose = !busy && (!setup || full);
  const canGo = connected && (recording || choose || !busy);

  useEffect(() => { if (recording) began.current = performance.now(); }, [recording]);
  useEffect(() => { if (busy) { setChoosing(false); setUndoing(null); } }, [busy]);
  const run = (command: () => Promise<void>) => { setRefused(''); command().catch((e: Error) => setRefused(e.message)); };
  const open = () => { setRefused(''); setChoosing(true); };
  const go = () => {
    if (!canGo) return;
    if (choose) open();
    else if (!recording) run(api.start);
    // Start and Stop share a place: without this, a double click would stop the trial at once.
    else if (performance.now() - began.current > 1000) run(api.stop);
  };
  const silent = receiver === 'silent' && 'The receiver has sent nothing for a while. Check that it is plugged in.';
  const notes = [refused, silent, message, ...problems].filter(Boolean) as string[];
  const box = (label: string, width: number, value?: string) =>
    <Field label={label} width={width} value={value} onClick={open} disabled={!connected || busy} />;

  return (
    <div className={css.record}>
      <div className={`${css.fields} in`} style={delay(1)}>
        {box('Unit', 55, setup?.unit_id)}{box('Visit', 24, setup?.visit_id)}{box('Phase', 46, setup?.phase)}{box('Fault', 62, setup?.fault_type)}
      </div>

      <section className={`card frost in ${css.timer}`} style={delay(2)}>
        <div className={css.say}>
          <h2 aria-live="polite">{link === 'ok' ? SAY[stage] : link === 'connecting' ? 'Connecting' : 'Logger program not running'}</h2>
          {link === 'server-lost' && <p>Start logger_server.py again. This page connects by itself.</p>}
          {connected && recording && <p className={css.left}>{Math.ceil(secondsLeft)} s left</p>}
          {connected && stage === 'finishing' && <p>Getting the last data and saving. This can take a while if the current data is late.</p>}
          {connected && notes.map(p => <p key={p} role="alert">{p}</p>)}
        </div>
        <div className={css.actions}>
          <button className={`button main ${css.go}`} onClick={go} aria-disabled={!canGo}>
            {recording ? <><Square size={20} />Stop</> : choose ? <><ListRestart size={20} />{setup ? 'Next unit' : 'Choose unit'}</> : <><Play size={20} />Start trial</>}
          </button>
          <button className="button" onClick={() => setUndoing(undoable)} disabled={!connected || busy || !undoable}><Undo2 size={20} />Undo last</button>
          <button className="button" onClick={() => run(api.checkNodes)} disabled={!connected || busy}><RadioTower size={20} />Check nodes</button>
          {connected && !busy && refetch && (
            <button className="button" onClick={() => run(() => api.refetch(refetch.name))}>Get current data again ({refetch.time})</button>
          )}
        </div>
        <div className={css.dial}>
          <div className={css.ring} data-on={connected && (recording || stage === 'finishing')} style={{ '--p': progress } as CSSProperties}>
            <svg viewBox="0 0 300 300" aria-hidden="true"><circle cx="150" cy="150" r="140" /><circle cx="150" cy="150" r="140" /></svg>
            <Logo size="63%" />
          </div>
        </div>
      </section>

      <section className={`card panel in ${css.nodes}`} style={delay(3)}>
        <header><h2>Nodes</h2>{Object.keys(means).length > 0 && <p className="small">Last trial mean, raw</p>}</header>
        <ul>
          {nodes.map(n => (
            <li key={n.id}>
              <div>{NODES[n.id]}{n.detail && <p className="small" title={n.detail}>{n.detail}</p>}</div>
              {/* The program puts two spaces between readings; a line may break only there. */}
              {means[n.id] && <span className={css.mean}>{means[n.id]!.split('  ').map(part => <span key={part}>{part}</span>)}</span>}
              <NodeStatus node={n} bare={Boolean(means[n.id])} />
            </li>
          ))}
        </ul>
      </section>

      <section className={`card panel in ${css.visit}`} style={delay(4)}>
        <header><h2>Trials this visit</h2>{setup && <p className="small">{saved} of {planned}{invalid > 0 && `, ${invalid} invalid`}</p>}</header>
        <ol aria-label={`${saved} of ${planned} trials saved${failed ? ', the last one is invalid' : ''}`}>
          {Array.from({ length: planned }, (_, i) => (
            <li key={i} data-state={i < saved ? 'saved' : i > saved ? undefined : failed ? 'invalid' : busy && !checking ? 'now' : undefined}>
              {i < saved ? <Check size={20} /> : failed && i === saved && <TriangleAlert size={20} />}
            </li>
          ))}
        </ol>
      </section>

      {choosing && <SetupDialog api={api} current={setup} onClose={() => setChoosing(false)} />}
      {undoing && <UndoDialog api={api} trial={undoing} onClose={() => setUndoing(null)} />}
    </div>
  );
}

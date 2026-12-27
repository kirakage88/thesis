import { Check, TriangleAlert } from 'lucide-react';
import { type CSSProperties, useEffect, useState, useSyncExternalStore } from 'react';
import { Spectrum } from '../shared/Spectrum';
import { type LoggerApi, NODES, type Stage } from './api';
import css from './logger.module.css';

const RUNNING: Stage[] = ['starting', 'recording', 'finishing', 'refetching'];

/** The latest raw reading of each node, with no trial. Nothing is saved. */
export function Live({ api }: { api: LoggerApi }) {
  const { link, live, stage, checking, receiver, vibration } = useSyncExternalStore(api.subscribe, api.getState);
  const paused = checking || RUNNING.includes(stage);
  const [error, setError] = useState('');
  const shaking = link === 'ok' && !!vibration?.running;

  // The logger program reads the nodes only while this is being asked for.
  useEffect(() => {
    const ask = () => { if (document.visibilityState === 'visible') api.watchLive().catch(() => {}); };
    ask();
    const timer = setInterval(ask, 1000);
    return () => clearInterval(timer);
  }, [api]);

  return (
    <div className={css.live}>
      <p className="small" role="status">
        {paused ? 'Readings are paused while the logger is busy with a trial or a node check.'
          : receiver === 'silent' ? 'The receiver has sent nothing for a while. Check that it is plugged in.'
          : 'Raw readings, not calibrated. Nothing is saved.'}
      </p>
      {live.map((node, i) => {
        const shown = link === 'ok' && !paused ? node : undefined;
        return (
          <section key={node.id} className="card panel in" style={{ '--i': i + 1 } as CSSProperties}>
            <header>
              <h2>{NODES[node.id]}</h2>
              {shown?.signal != null && <span className="small">{shown.signal} dBm</span>}
              {shown?.state === 'ok' && <span className="status" data-status="normal"><span><Check size={16} strokeWidth={2.4} aria-label="Connected" /></span></span>}
              {shown?.state === 'missing' && <span className="status" data-status="alert"><span><TriangleAlert size={16} strokeWidth={2.4} aria-label="Problem" /></span></span>}
            </header>
            {shown?.note && <p>{shown.note}</p>}
            {shown && shown.values.length > 0
              ? <dl>{shown.values.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
              : !shown?.note && <i className="blank" style={{ width: '40%' }} />}
          </section>
        );
      })}
      {live.some(n => n.id === 3) && (
        <section className={`card panel ${css.wide}`}>
          <header>
            <h2>Vibration check</h2>
            <button className="button well" disabled={link !== 'ok' || (paused && !shaking)}
              onClick={() => { setError(''); api.checkVibration(!shaking).catch((e: Error) => setError(e.message)); }}>
              {shaking ? 'Stop' : 'Check vibration'}
            </button>
          </header>
          <p className="small">Spectrum of the last 10 seconds, updated every second until you press Stop or leave this tab. Not a trial: nothing is saved.</p>
          {error && <p role="alert">{error}</p>}
          {vibration?.note && <p>{vibration.note}</p>}
          {vibration && vibration.amp.length > 0
            ? <>
                <p>{shaking ? `${vibration.seconds} s` : 'Last check'} · RMS {vibration.rms?.toFixed(3)} m/s²</p>
                <Spectrum amp={vibration.amp} />
              </>
            : shaking && !vibration?.note && <p>Collecting the first seconds…</p>}
        </section>
      )}
    </div>
  );
}

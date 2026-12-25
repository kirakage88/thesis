// The demo's controls, for the presenter's own screen: destabilize a sensor group of a unit and watch the four models.
// Served by codes/experiment/demo/demo_server.py on this computer only.
import { AirVent, AudioWaveform, ExternalLink, RotateCcw, Thermometer, Wind, Zap } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { type Group, GROUPS, LIMIT } from '../dashboard/data';
import { type DemoUnit, followDemo, type Tick } from '../shared/demoFeed';
import { STATUS, StatusBadge } from '../shared/status';
import { ThemeButton } from '../shared/ThemeButton';
import css from './demo.module.css';

const KEYS = Object.keys(GROUPS) as Group[];
const ICONS: Record<Group, typeof Wind> = { ambient: Thermometer, thermal: AirVent, current: Zap, vibration: AudioWaveform, airflow: Wind };
const PLACES = [['SBM', 'S'], ['Engineering', 'E']] as const;
const TOP = 3; // the bars end at three times the limit

async function send(what: 'disturb' | 'reset', body: object) {
  const reply = await fetch(`/api/demo/${what}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  if (!reply.ok) throw new Error(((await reply.json()) as { error?: string }).error);
}
const stateOf = (u: DemoUnit) => (u.s.some(s => s > LIMIT) ? 'alert' : 'normal');

export function Presenter() {
  const [models, setModels] = useState<string[]>([]);
  const [now, setNow] = useState<Tick | null>(null);
  const [connected, setConnected] = useState(false);
  const [picked, setPicked] = useState('');
  const [problem, setProblem] = useState('');
  useEffect(() => followDemo({
    hello: h => { setModels(h.models); setNow(h); setConnected(true); setProblem(''); },
    tick: setNow, lost: () => setConnected(false),
  }), []);

  const id = now && picked in now.units ? picked : now ? Object.keys(now.units)[0] : '', unit = now?.units[id];
  const run = (what: Parameters<typeof send>[0], body: object) => { setProblem(''); send(what, body).catch(e => setProblem(e.message || 'The demo program did not answer.')); };
  const press = (i: number) => { if (unit && connected) run('disturb', { unit: id, group: KEYS[i], on: !unit.on[i] }); };

  // Keys 1 to 5 press the five buttons, so the presenter does not have to look for them.
  const latest = useRef(press);
  latest.current = press;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { const i = Number(e.key) - 1; if (KEYS[i] && !e.repeat && !e.ctrlKey && !e.altKey && !e.metaKey) latest.current(i); };
    addEventListener('keydown', onKey);
    return () => removeEventListener('keydown', onKey);
  }, []);

  if (!now || !unit) return <main className={css.waiting}><h1>Demo controls</h1><p>Waiting for the demo program.</p></main>;
  const busy = Object.values(now.units).some(u => u.on.some(Boolean));
  return (
    <main className={css.page}>
      <header className={css.head}>
        <div><h1>Demo controls</h1><p className="small" role="status">{connected ? 'Simulated data. Only this computer can open this page.' : 'Reconnecting to the demo program…'}</p></div>
        <button className="button" disabled={!connected} onClick={() => run('reset', {})}><RotateCcw size={20} />Reset all</button>
        <a className="button main" href="/dashboard/?demo" target="_blank" rel="noreferrer">Open the dashboard<ExternalLink size={20} /></a>
        <ThemeButton />
      </header>

      <nav className="card panel" aria-label="Units">
        {PLACES.map(([place, letter]) => (
          <section key={place}>
            <h2>{place}</h2>
            <ul>{Object.entries(now.units).filter(([name]) => name.startsWith(letter)).map(([name, u]) => {
              const { Icon, label } = STATUS[stateOf(u)], off = KEYS.filter((_, i) => u.on[i]);
              return (
                <li key={name}><button aria-pressed={name === id} onClick={() => setPicked(name)}>
                  <span className={css.dot} data-status={stateOf(u)}><Icon size={16} strokeWidth={2.4} aria-label={label} /></span>
                  <span>{name}{off.length > 0 && <span className="small">{off.map(g => GROUPS[g]).join(', ')}</span>}</span>
                </button></li>
              );
            })}</ul>
          </section>
        ))}
      </nav>

      <section className={`card panel ${css.unit}`} aria-label={`Unit ${id}`}>
        <header><h2>{id}</h2><StatusBadge status={stateOf(unit)} /></header>
        <p>{busy && unit.on.some(Boolean) ? 'Press again to let it recover.' : 'Press a sensor group to destabilize it. Keys 1 to 5 work too.'}</p>
        <div className={css.groups}>
          {KEYS.map((g, i) => {
            const Icon = ICONS[g], on = unit.on[i];
            return (
              <button key={g} aria-pressed={on > 0} disabled={!connected} onClick={() => press(i)}>
                <Icon size={28} /><b>{GROUPS[g]}</b>
                <span className="small">{on ? `Unstable for ${on} s` : `${unit.d[i].toFixed(1)} SD from normal`}</span>
              </button>
            );
          })}
        </div>
        {problem && <p role="alert">{problem}</p>}

        <h3>Score of each model</h3>
        <table className={css.models}>
          <thead><tr><th scope="col">Model</th><th scope="col">Limit {LIMIT.toFixed(2)}</th><th scope="col">Score</th><th scope="col">Last 10 s</th></tr></thead>
          <tbody>
            {models.map((name, m) => (
              <tr key={name} data-above={unit.s[m] > LIMIT}>
                <th scope="row">{name}</th>
                <td><i style={{ '--w': `${Math.min(1, unit.s[m] / TOP) * 100}%`, '--limit': `${(LIMIT / TOP) * 100}%` } as React.CSSProperties} /></td>
                <td>{unit.s[m].toFixed(2)}</td><td>{unit.w[m].toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="small">The score is the median of the last six 10-second windows, so an alert takes about 30 to 45 seconds. The last 10 seconds react first.</p>
      </section>
    </main>
  );
}

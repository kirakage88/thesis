// Choices for this browser, and what the numbers are based on. The receiver is set up in its own app.
import { STATUS } from '../shared/status';
import { type Choice, setTheme, useThemeChoice } from '../shared/theme';
import { SAYS } from './Alerts';
import { StatusDot, vars } from './cards';
import css from './pages.module.css';
import { LIMIT, type Notice } from './data';
import { chooseModel } from './model';
import { useData } from './source';

export type Notify = Record<Notice['status'], boolean>;
const THEMES: Record<Choice, string> = { light: 'Light', dark: 'Dark', system: 'System' };
const SENSORS = [
  ['Ambient', 'Room temperature and humidity', '10'],
  ['Ambient', 'Inlet, outlet and coil temperature', '1'],
  ['Current', 'Current draw', '10'],
  ['Vibration', 'Vibration of the indoor unit', '100'],
  ['Airflow', 'Air speed at the louver', '10'],
];

export function Setup({ notify, onNotify }: { notify: Notify; onNotify: (n: Notify) => void }) {
  const theme = useThemeChoice(), { live } = useData();
  return (
    <div className={css.setup}>
        <div>
          <section className="card in" style={vars({ '--i': 1 })}>
            <h2>Theme</h2>
            <div className={css.choices} role="radiogroup" aria-label="Theme">
              {(Object.keys(THEMES) as Choice[]).map(t => (
                <label key={t}><input type="radio" name="theme" checked={theme === t} onChange={() => setTheme(t)} />{THEMES[t]}</label>
              ))}
            </div>
          </section>
          {live && live.models.length > 0 && <section className="card in" style={vars({ '--i': 2 })}>
            <h2>Model</h2>
            <div className={css.choices} role="radiogroup" aria-label="Model">
              {live.models.map((name, i) => <label key={name}><input type="radio" name="model" checked={live.model === i} onChange={() => chooseModel(i)} />{name}</label>)}
            </div>
            <p className="small">All four score every unit. This chooses the one you see, with its own alerts.</p>
          </section>}
          <section className="card soft in" style={vars({ '--i': 3 })}>
            <h2>Scores</h2>
            <dl className={css.pairs}>
              <div><dt>Alert</dt><dd>Above {LIMIT.toFixed(2)}</dd></div>
              <div><dt>Watch</dt><dd>Rule not decided yet</dd></div>
              <div><dt>One trial</dt><dd>60 seconds</dd></div>
              <div><dt>Data</dt><dd>{live?.real && !live.simulated ? 'Measured by our sensors' : `${live ? 'Simulated' : 'Sample'}, not measured`}</dd></div>
            </dl>
          </section>
        </div>
        <div>
          <section className="card in" style={vars({ '--i': 2 })}>
            <h2>Notifications</h2>
            <p className="small">What the bell counts. The Alerts page always lists everything.</p>
            <ul className={css.switches}>
              {(Object.keys(notify) as Notice['status'][]).map(s => (
                <li key={s}><label><StatusDot status={s} /><span>{STATUS[s].label}<span className="small">{SAYS[s]}</span></span>
                  <input type="checkbox" role="switch" checked={notify[s]} onChange={e => onNotify({ ...notify, [s]: e.target.checked })} /></label></li>
              ))}
            </ul>
          </section>
          <section className="card in" style={vars({ '--i': 4 })}>
            <h2>Sensors</h2>
            <table className={css.sensors}>
              <thead><tr><th scope="col">Node</th><th scope="col">Measures</th><th scope="col">Per second</th></tr></thead>
              <tbody>{SENSORS.map(([node, what, rate]) => <tr key={what}><th scope="row">{node}</th><td>{what}</td><td>{rate}</td></tr>)}</tbody>
            </table>
          </section>
        </div>
    </div>
  );
}

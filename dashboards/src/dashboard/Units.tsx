// Every unit, worst first.
import { ArrowRight } from 'lucide-react';
import { useState } from 'react';
import { STATUS, type Status } from '../shared/status';
import { Tabs } from '../shared/Tabs';
import { StatusDot } from './cards';
import shell from './dashboard.module.css';
import css from './pages.module.css';
import { furthestName, latest, LIMIT, type Unit } from './data';

export type Filter = 'all' | Status;
export const filtersOf = (units: Unit[]) => (['all', 'alert', 'watch', 'normal', 'unscored', 'offline'] as Filter[]).flatMap(id => {
  if (id === 'unscored' && !units.some(u => u.status === id)) return [];
  const count = id === 'all' ? units.length : units.filter(u => u.status === id).length;
  return [{ id, label: `${id === 'all' ? 'All' : STATUS[id].label} ${count}` }];
});
const TOP = 1.6; // the same scale in every row, so the rows can be compared

export function Scores({ unit }: { unit: Unit }) {
  const y = (v: number) => 30 * (1 - v / TOP), last = Math.max(1, unit.scores.length - 1);
  return (
    <svg className={css.spark} viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true">
      <line x1="0" x2="100" y1={y(LIMIT)} y2={y(LIMIT)} />
      <polyline points={unit.scores.map((v, i) => `${(i / last) * 100},${y(v)}`).join(' ')} />
    </svg>
  );
}

/** `units`: worst first. */
export function Units({ units, unit, onPick, onOpen }: { units: Unit[]; unit: Unit; onPick: (u: Unit) => void; onOpen: (u: Unit) => void }) {
  const [filter, setFilter] = useState<Filter>('all');
  const rows = units.filter(u => filter === 'all' || u.status === filter);
  return (
    <>
      <div className={shell.head}><h1>Units</h1></div>
      <Tabs label="Status" tabs={filtersOf(units)} current={filter} onChange={setFilter} className={shell.tabs} />
      <div className={css.list} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${filter}`} tabIndex={0}>
        {rows.length === 0 ? <p className={css.empty}>No units with this status.</p> : (
          <table className={css.units}>
            <thead><tr><th scope="col">Unit</th><th scope="col">Score</th><th scope="col" className={css.wide}>Last 20 trials</th><th scope="col">Furthest from normal</th><th scope="col" className={css.widest}>Last trial</th><th><span className={css.sr}>Open</span></th></tr></thead>
            <tbody>
              {rows.map(u => {
                const off = u.status === 'offline';
                return (
                  <tr key={u.id} data-picked={u === unit} onClick={() => onPick(u)}>
                    <th scope="row"><button aria-pressed={u === unit}><StatusDot status={u.status} /><span>{u.id}<span className="small">{STATUS[u.status].label}</span></span></button></th>
                    <td>{latest(u)}</td>
                    <td className={css.wide}>{off ? <span className="small">No new data</span> : u.status === 'unscored' ? <span className="small">No score</span> : <Scores unit={u} />}</td>
                    <td>{off ? '–' : furthestName(u)}</td>
                    <td className={css.widest}>{u.lastTrial || '–'}</td>
                    <td><button className="round plain" aria-label={`Open ${u.id}`} title={`Open ${u.id}`} onClick={e => { e.stopPropagation(); onOpen(u); }}><ArrowRight size={20} /></button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}

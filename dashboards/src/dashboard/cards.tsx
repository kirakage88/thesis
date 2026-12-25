// What goes inside the lower cards.
import type { CSSProperties } from 'react';
import { STATUS, type Status, StatusBadge } from '../shared/status';
import css from './cards.module.css';
import { chooseModel } from './model';
import { useData } from './source';
import { FEATURES, type Figure, type Group, GROUPS, LIMIT, noData, text, type Unit } from './data';

const NONE = '–';
export const vars = (v: Record<`--${string}`, string | number>) => v as CSSProperties;

/** Says on every page whether the numbers are real. */
export function DataLabel({ className }: { className: string }) {
  const { live, units } = useData();
  const real = live?.simulated ? 'Simulated data' : !live?.connected ? 'Not connected' : units.some(u => !u.idle) ? 'Live data' : 'Nothing is live now';
  return <p className={className} role="status">{!live ? 'Sample data' : live.real ? real : live.connected ? 'Simulated data' : 'Reconnecting…'}</p>;
}

/** Live: all four models score every unit; this only changes which one is shown. */
export function ModelPicker() {
  const { live } = useData();
  if (!live?.models.length) return null;
  return (
    <label className={css.model}>Model
      <select value={live.model} onChange={e => chooseModel(Number(e.target.value))}>{live.models.map((name, i) => <option key={name} value={i}>{name}</option>)}</select>
    </label>
  );
}
/** What `unit.lastTrial` is the time of. */
export const lastOf = (u: Unit) => (u.live ? 'Updated' : u.idle ? 'Last data' : 'Last trial');

export function StatusDot({ status }: { status: Status }) {
  const { label, Icon } = STATUS[status];
  return <span className={css.dot} data-status={status}><Icon size={16} strokeWidth={2.4} aria-label={label} /></span>;
}

export function LatestReadings({ unit }: { unit: Unit }) {
  const { ambient, thermal, current, vibration, airflow } = unit.figures;
  const rows: [string, Figure][] = [['Room', ambient[0]], ['Inlet − outlet', thermal[3]], ['Current', current[0]], ['Vibration', vibration[0]], ['Air speed', airflow[0]]];
  return (
    <dl className={css.rows}>
      {rows.map(([name, f]) => <div key={name}><dt>{name}</dt><dd>{unit.status === 'offline' ? NONE : text(f.value, f.digits, f.unit)}</dd></div>)}
    </dl>
  );
}

export function UnitStatus({ unit, furthest }: { unit: Unit; furthest: string }) {
  if (unit.status === 'offline') return <><StatusBadge status="offline" /><p className={css.note}>{unit.idle ? noData(unit) : `Last trial ${unit.lastTrial}`}</p></>;
  const score = unit.status === 'unscored' ? undefined : unit.scores.at(-1);
  return (
    <>
      <StatusBadge status={unit.status} />
      <p>{unit.status === 'unscored' ? 'Its readings are live.' : score === undefined ? 'No score yet' : `Score ${score.toFixed(2)}, ${score > LIMIT ? 'above' : 'below'} the limit of ${LIMIT.toFixed(2)}`}</p>
      {furthest !== '–' && <p className={css.note}>Furthest from normal: {furthest}</p>}
    </>
  );
}

/** How far each sensor group is from its healthy average, in standard deviations. */
export function SensorGroups({ unit }: { unit: Unit }) {
  return (
    <ul className={css.rows} aria-label="Distance from normal, in standard deviations">
      {(Object.keys(GROUPS) as Group[]).map(g => {
        const d = unit.distance[g], off = unit.status === 'offline' || !Number.isFinite(d);
        return <li key={g} title={off ? undefined : `${d.toFixed(1)} SD from normal`}><span>{GROUPS[g]}</span><i className={css.bar} style={vars({ '--w': off ? '0%' : `${(d / 4) * 100}%` })} /><span>{off ? NONE : `${d.toFixed(1)} SD`}</span></li>;
      })}
    </ul>
  );
}

/** The features of the latest trial that left their usual range. */
export function Unusual({ unit }: { unit: Unit }) {
  if (unit.status === 'offline') return <p className={css.note}>{noData(unit)}</p>;
  if (!unit.figures.ambient[0].usual) return <p className={css.note}>The usual range is not known yet.</p>;
  const out = (Object.keys(GROUPS) as Group[]).flatMap(g => unit.figures[g].map((f, i) => ({ f, name: FEATURES[g][i], group: g })))
    .filter(({ f }) => f.usual && (f.value < f.usual[0] || f.value > f.usual[1]));
  if (!out.length) return <p className={css.note}>Every reading is in its usual range.</p>;
  return (
    <ul className={css.unusual} tabIndex={0}>
      {out.map(({ f, name, group }) => (
        <li key={group + name}>
          <p><span>{name}</span><span>{f.value.toFixed(f.digits)} {f.unit}</span></p>
          <p className="small"><span>{GROUPS[group]}</span><span>Usual {f.usual![0]} to {f.usual![1]}</span></p>
        </li>
      ))}
    </ul>
  );
}

/** One feature: the latest value, its usual range, and the last trials (20 at most). */
export function Reading({ figure: { value, unit, digits, usual, trials }, offline }: { figure: Figure; offline: boolean }) {
  if (offline || !Number.isFinite(value)) return <p className={css.value}>{NONE}</p>;
  const [low, high] = usual ?? [value, value], min = Math.min(low, ...trials), max = Math.max(high, ...trials);
  const y = (v: number) => 2 + 36 * (max - v) / (max - min || 1);
  return (
    <>
      <p className={css.value}>{value.toFixed(digits)}{unit && <span> {unit}</span>}</p>
      {usual && <p className={css.note}>{value > high ? 'High, usual ' : value < low ? 'Low, usual ' : 'Usual '}{low} to {high}</p>}
      <svg className={css.spark} viewBox="0 0 100 40" preserveAspectRatio="none" role="img" aria-label={`Last ${trials.length} trials`}>
        <title>Last {trials.length} trials</title>
        <polyline points={trials.map((v, i) => `${(i / Math.max(1, trials.length - 1)) * 100},${y(v)}`).join(' ')} />
      </svg>
    </>
  );
}

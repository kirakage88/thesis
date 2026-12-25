// One year of one unit: a square per day with the highest score of that day. Wide screens show the weeks side by side,
// phones show the months. Choosing a month shows its trials.
import { Map as MapIcon } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { StatusDot, vars } from './cards';
import css from './pages.module.css';
import { day, LIMIT, MONTHS, type Unit } from './data';

const LETTERS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const weekday = (d: Date) => (d.getDay() + 6) % 7; // weeks start on Monday

/** The days of History in months and weeks. A month is chosen by its place in `shown`. */
export function calendarOf(days: Date[]) {
  const shown = days.filter((d, i) => i === 0 || d.getDate() === 1); // the first day of each month
  const monthOf = (d: Date) => Math.max(0, shown.findLastIndex(m => m <= d));
  // Every week has a column. A month's name stands over the weeks that end in it, so over its first day.
  const start = weekday(days[0]), weeks = Math.ceil((start + days.length) / 7);
  const ends = Array.from({ length: weeks }, (_, w) => monthOf(days[Math.min(days.length - 1, w * 7 + 6 - start)]));
  return { days, shown, monthOf, start, weeks, spans: shown.map((_, m) => ends.filter(e => e === m).length), latest: shown.length - 1 };
}
export type Calendar = ReturnType<typeof calendarOf>;
export const monthName = ({ shown }: Calendar, i: number) => `${MONTHS[shown[i].getMonth()]} ${shown[i].getFullYear()}`;
export const trialsIn = ({ monthOf }: Calendar, u: Unit, month: number) => u.history.filter(t => monthOf(t.time) === month);

function highestPerDay(u: Unit, days: Date[]) {
  const high = new Map<string, number>();
  for (const t of u.history) { const d = t.time.toDateString(); high.set(d, Math.max(high.get(d) ?? 0, t.score)); }
  return days.map(d => high.get(d.toDateString()) ?? null);
}
const say = (high: number | null) => (high === null ? 'no trials' : `${high.toFixed(2)}${high > LIMIT ? ', above the limit' : ''}`);
const above = (highs: (number | null)[]) => { const n = highs.filter(h => h !== null && h > LIMIT).length; return `${n || 'No'} day${n === 1 ? '' : 's'} above the limit`; };
const Square = ({ high }: { high: number | null }) => <i data-kind={high === null ? 'none' : high > LIMIT ? 'above' : 'score'} style={vars({ '--s': `${Math.min(100, (high ?? 0) * 100)}%` })} />;

/** Shows the unit and opens the campus map to choose another one. */
export function UnitPicker({ unit, onChoose }: { unit: Unit; onChoose: () => void }) {
  return <a className={`button well ${css.picker}`} href="#map" title="Choose on the map" onClick={onChoose}><StatusDot status={unit.status} />{unit.id}<span className={css.sr}>, choose another unit on the map</span><MapIcon size={20} /></a>;
}

export function Key() {
  return (
    <ul className={css.key} aria-hidden="true">
      <li>0<i data-kind="ramp" />{LIMIT}</li><li><i data-kind="above" />Above the limit</li><li><i data-kind="none" />No trials</li>
    </ul>
  );
}

interface Props { unit: Unit; calendar: Calendar; month: number; onMonth: (i: number) => void }

export function YearOfWeeks({ unit, calendar, month, onMonth }: Props) {
  const { days, shown, monthOf, start, weeks, spans } = calendar, last = days[days.length - 1];
  const box = useRef<HTMLDivElement>(null);
  const [over, setOver] = useState<number | null>(null);
  const highs = useMemo(() => highestPerDay(unit, days), [unit, days]);
  // Where the year is wider than the card, start at the newest days.
  useEffect(() => { box.current!.scrollLeft = box.current!.scrollWidth; }, []);
  return (
    <>
      <header>
        <h2>Highest score each day</h2>
        <p className={css.over}>{over === null || !days[over] ? above(highs) : `${day(days[over])}: ${say(highs[over])}`}</p>
      </header>
      <div ref={box} className={css.year} onPointerLeave={() => setOver(null)} style={vars({ '--weeks': weeks })}>
        <table>
          <caption className={css.sr}>{unit.id}, {day(days[0])} to {day(last)} {last.getFullYear()}</caption>
          <thead><tr><td />{shown.map((first, m) => spans[m] > 0 && (
            <th key={m} scope="colgroup" colSpan={spans[m]}><button aria-pressed={m === month} aria-label={`Show the trials of ${monthName(calendar, m)}`} onClick={() => onMonth(m)}>{MONTHS[first.getMonth()]}</button></th>
          ))}</tr></thead>
          <tbody>
            {LETTERS.map((name, row) => (
              <tr key={name}>
                <th scope="row"><span className={row % 2 ? css.sr : undefined}>{name}</span></th>
                {Array.from({ length: weeks }, (_, w) => {
                  const i = w * 7 + row - start, d = days[i];
                  return d ? <td key={w} onPointerEnter={() => setOver(i)} onClick={() => onMonth(monthOf(d))}><Square high={highs[i]} /><span className={css.sr}>{day(d)}: {say(highs[i])}</span></td> : <td key={w} />;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export function YearOfMonths({ unit, calendar, month, onMonth }: Props) {
  const { days, shown, monthOf } = calendar;
  const highs = useMemo(() => highestPerDay(unit, days), [unit, days]);
  return (
    <>
      <header><h2>Highest score each day</h2><p className="small">{above(highs)}</p></header>
      <div className={css.months} role="group" aria-label="Month">
        {shown.map((first, m) => {
          const its = highs.filter((_, i) => monthOf(days[i]) === m);
          return (
            <button key={m} aria-pressed={m === month} aria-label={`${monthName(calendar, m)}: ${above(its)}`} onClick={() => onMonth(m)}>
              <b>{MONTHS[first.getMonth()]}</b>
              <span style={vars({ '--start': weekday(first) + 1 })}>{its.map((high, i) => <Square key={i} high={high} />)}</span>
            </button>
          );
        })}
      </div>
    </>
  );
}

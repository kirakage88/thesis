// One year of one unit: a square per day with the highest score of that day. Wide screens show the weeks side by side,
// phones show the months. Choosing a month shows its trials.
import { Map as MapIcon } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { StatusDot, vars } from './cards';
import css from './pages.module.css';
import { day, DAYS, LIMIT, MONTHS, type Unit } from './sample';

const LETTERS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const weekday = (d: Date) => (d.getDay() + 6) % 7; // weeks start on Monday
const FIRST = DAYS[0], LAST = DAYS[DAYS.length - 1];

/** The first day of each month shown, oldest first. A month is chosen by its place in this list. */
const SHOWN = DAYS.filter(d => d.getDate() === 1);
const monthOf = (d: Date) => SHOWN.findLastIndex(m => m <= d);
export const LATEST = SHOWN.length - 1;
export const monthName = (i: number) => `${MONTHS[SHOWN[i].getMonth()]} ${SHOWN[i].getFullYear()}`;
export const trialsIn = (u: Unit, month: number) => u.history.filter(t => monthOf(t.time) === month);

function highestPerDay(u: Unit) {
  const high = new Map<string, number>();
  for (const t of u.history) { const d = t.time.toDateString(); high.set(d, Math.max(high.get(d) ?? 0, t.score)); }
  return DAYS.map(d => high.get(d.toDateString()) ?? null);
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

interface Props { unit: Unit; month: number; onMonth: (i: number) => void }

// Every week has a column. A month's name stands over the weeks that end in it, so over its first day.
const START = weekday(FIRST), WEEKS = Math.ceil((START + DAYS.length) / 7);
const SPANS = SHOWN.map((_, m) => Array.from({ length: WEEKS }, (_, w) => DAYS[Math.min(DAYS.length - 1, w * 7 + 6 - START)]).filter(d => monthOf(d) === m).length);

export function YearOfWeeks({ unit, month, onMonth }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [over, setOver] = useState<number | null>(null);
  const highs = useMemo(() => highestPerDay(unit), [unit]);
  // Where the year is wider than the card, start at the newest days.
  useEffect(() => { box.current!.scrollLeft = box.current!.scrollWidth; }, []);
  return (
    <>
      <header>
        <h2>Highest score each day</h2>
        <p className={css.over}>{over === null ? above(highs) : `${day(DAYS[over])}: ${say(highs[over])}`}</p>
      </header>
      <div ref={box} className={css.year} onPointerLeave={() => setOver(null)} style={vars({ '--weeks': WEEKS })}>
        <table>
          <caption className={css.sr}>{unit.id}, {day(FIRST)} to {day(LAST)} {LAST.getFullYear()}</caption>
          <thead><tr><td />{SHOWN.map((_, m) => (
            <th key={m} scope="colgroup" colSpan={SPANS[m]}><button aria-pressed={m === month} aria-label={`Show the trials of ${monthName(m)}`} onClick={() => onMonth(m)}>{MONTHS[SHOWN[m].getMonth()]}</button></th>
          ))}</tr></thead>
          <tbody>
            {LETTERS.map((name, row) => (
              <tr key={name}>
                <th scope="row"><span className={row % 2 ? css.sr : undefined}>{name}</span></th>
                {Array.from({ length: WEEKS }, (_, w) => {
                  const i = w * 7 + row - START, d = DAYS[i];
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

export function YearOfMonths({ unit, month, onMonth }: Props) {
  const highs = useMemo(() => highestPerDay(unit), [unit]);
  return (
    <>
      <header><h2>Highest score each day</h2><p className="small">{above(highs)}</p></header>
      <div className={css.months} role="group" aria-label="Month">
        {SHOWN.map((first, m) => {
          const days = highs.filter((_, i) => monthOf(DAYS[i]) === m);
          return (
            <button key={m} aria-pressed={m === month} aria-label={`${monthName(m)}: ${above(days)}`} onClick={() => onMonth(m)}>
              <b>{MONTHS[first.getMonth()]}</b>
              <span style={vars({ '--start': weekday(first) + 1 })}>{days.map((high, i) => <Square key={i} high={high} />)}</span>
            </button>
          );
        })}
      </div>
    </>
  );
}

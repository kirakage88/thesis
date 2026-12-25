// What needed attention and when. A status and a sensor group, never a named fault.
import { ArrowRight, Check, Undo2 } from 'lucide-react';
import { useMemo, useRef, useState } from 'react';
import { StatusBadge } from '../shared/status';
import { Tabs } from '../shared/Tabs';
import { StatusDot } from './cards';
import { Chart, type Plot } from './Chart';
import shell from './dashboard.module.css';
import css from './pages.module.css';
import { clock, day, GROUPS, LIMIT, moment, type Notice, type Trial, type Unit } from './data';

export const SAYS = { alert: 'Above the limit', watch: 'Close to the limit', offline: 'No data' } as const;
export const when = ({ start, end, trace }: Notice) => {
  if (trace) {
    const at = start.toDateString() === new Date().toDateString() || !end ? clock(start) : moment(start);
    return end ? `${at} to ${clock(end)}` : `Since ${at}`;
  }
  if (!end) return `Since ${day(start)}`;
  return start.getMonth() === end.getMonth() ? `${start.getDate()} to ${day(end)}` : `${day(start)} to ${day(end)}`;
};

/** Scores over time, with one label per day under the first trial of that day. */
export function timePlot(title: string, trials: Trial[]): Plot {
  const x = trials.map((_, i) => i), date = (i: number) => day(trials[i].time);
  return {
    title, unit: '', digits: 2, x, tick: date, name: i => moment(trials[i].time), limit: LIMIT,
    ticks: x.filter(i => i > 0 && date(i) !== date(i - 1)), lines: [{ label: 'Score', values: trials.map(t => t.score) }],
  };
}

/** Up to 20 trials, with a few after the end so the return to normal shows. */
export function plotOf({ unit, to, trace }: Notice): Plot {
  if (trace) {
    const x = trace.map((_, i) => i), at = (i: number) => clock(trace[i].time), half = (i: number) => Math.floor(trace[i].time.getTime() / 30_000);
    return { title: `Score of ${unit.id}`, unit: '', digits: 2, x, tick: at, name: at, limit: LIMIT, ticks: x.filter(i => i > 0 && half(i) !== half(i - 1)), lines: [{ label: 'Score', values: trace.map(t => t.score) }] };
  }
  const stop = Math.min(unit.history.length, to + 5);
  return timePlot(`Score of ${unit.id}`, unit.history.slice(Math.max(0, stop - 20), stop));
}
export function factsOf({ unit, status, start, end, from, to, high, group, trace }: Notice): [string, string][] {
  if (status === 'offline') return [['Last data', moment(start)]];
  if (trace) {
    const seconds = Math.round(((end ?? trace[trace.length - 1].time).getTime() - start.getTime()) / 1000);
    return [
      ['Started', clock(start)], ...(end ? [['Ended', clock(end)] as [string, string]] : []), ['Highest score', high.toFixed(2)],
      ['Time above the limit', seconds < 60 ? `${seconds} s` : `${Math.floor(seconds / 60)} min ${seconds % 60} s`], ['Furthest from normal', group ? GROUPS[group] : '–'],
    ];
  }
  const above = unit.history.slice(from, to + 1).filter(t => t.score > LIMIT).length;
  return [
    ['Started', moment(start)], ...(end ? [['Ended', moment(end)] as [string, string]] : []),
    ['Highest score', high.toFixed(2)], ['Trials above the limit', String(above)], ['Furthest from normal', group ? GROUPS[group] : '–'],
  ];
}

function Detail({ notice, checked, onCheck, onOpen }: { notice: Notice; checked: boolean; onCheck: () => void; onOpen: (u: Unit) => void }) {
  const { unit, status, end } = notice;
  const plot = useMemo(() => plotOf(notice), [notice]);
  return (
    <div className={css.detail}>
      <section className={`card frost in ${shell.hero}`} aria-live="polite">
        <header>
          <div><h2>{unit.id}</h2><p>{SAYS[status]}</p></div>
          <StatusBadge status={status} />
        </header>
        <div className={`${shell.plots} ${css.full}`}><div><Chart plot={plot} bars={false} /></div></div>
      </section>
      <section className="card in">
        <dl className={css.facts}>{factsOf(notice).map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
        <div className={css.actions}>
          {end ? <p>Back below the limit</p> : (
            <button className={`button ${checked ? '' : 'main'}`} onClick={onCheck}>{checked ? <><Undo2 size={20} />Open again</> : <><Check size={20} />Mark as checked</>}</button>
          )}
          <button className="button" onClick={() => onOpen(unit)}>Open unit<ArrowRight size={20} /></button>
        </div>
      </section>
    </div>
  );
}

interface Props { notices: Notice[]; notice: Notice | null; checked: ReadonlySet<string>; isOpen: (n: Notice) => boolean; onPick: (n: Notice) => void; onCheck: (n: Notice) => void; onOpen: (u: Unit) => void }

type Side = 'open' | 'closed';

export function Alerts({ notices, notice, checked, isOpen, onPick, onCheck, onOpen }: Props) {
  const groups = { open: notices.filter(isOpen), closed: notices.filter(n => !isOpen(n)) };
  const side: Side = notice && !isOpen(notice) ? 'closed' : 'open', now = notice && notice.id + side;
  const [tab, setTab] = useState<Side>(side);
  // The tab follows the selected alert: when another one is picked elsewhere, and when it opens or closes.
  const [followed, setFollowed] = useState(now);
  if (followed !== now) { setFollowed(now); setTab(side); }
  const rows = groups[tab];
  const detail = useRef<HTMLDivElement>(null);
  // On a tablet the details are below the list.
  const pick = (n: Notice) => { onPick(n); if (matchMedia('(max-width: 900px)').matches) detail.current?.scrollIntoView({ block: 'start' }); };
  // After checking one, the next open alert is selected.
  const check = (n: Notice) => { const next = groups.open.find(x => x !== n); onCheck(n); if (isOpen(n) && next) onPick(next); };
  const tabs = [{ id: 'open', label: `Open ${groups.open.length}` }, { id: 'closed', label: `Closed ${groups.closed.length}` }] as const;
  return (
    <>
      <div className={shell.head}><h1>Alerts</h1></div>
      <Tabs label="Alerts" tabs={tabs} current={tab} onChange={id => { setTab(id); if (groups[id][0]) onPick(groups[id][0]); }} className={shell.tabs} />
      <div className={css.alerts} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${tab}`}>
        {rows.length === 0 ? <p className={css.empty}>{tab === 'open' ? 'No open alerts.' : 'No closed alerts.'}</p> : (
          <ol className={css.notices}>
            {rows.map(n => (
              <li key={n.id}>
                <button aria-pressed={n === notice} onClick={() => pick(n)}>
                  <StatusDot status={n.status} />
                  <span><b>{n.unit.id}</b><span>{SAYS[n.status]}</span><span className="small">{when(n)}{checked.has(n.id) && ', checked'}</span></span>
                </button>
              </li>
            ))}
          </ol>
        )}
        {notice && rows.includes(notice) && <div ref={detail} className={css.holder}><Detail key={notice.id} notice={notice} checked={checked.has(notice.id)} onCheck={() => check(notice)} onOpen={onOpen} /></div>}
      </div>
    </>
  );
}

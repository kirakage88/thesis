// One unit: its score, and the latest trial of each sensor group.
import { AudioWaveform, ChartColumn, ChartLine, Table2 } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Tabs } from '../shared/Tabs';
import { lastOf, LatestReadings, ModelPicker, Reading, SensorGroups, UnitStatus, vars } from './cards';
import { Chart, Legend, type Plot, PlotTable } from './Chart';
import css from './dashboard.module.css';
import { useData } from './source';
import { Spectrum } from '../shared/Spectrum';
import { clock, FEATURES, furthestName, type Group, GROUPS, LIMIT, mean, moment, type Unit } from './data';

const CHARTS = [['Line', ChartLine], ['Bars', ChartColumn], ['Table', Table2]] as const;

// What each tab shows: main card, widths of the lower cards, their titles.
export const VIEWS = {
  overview: { tab: 'Overview', main: 'Anomaly score', cols: '1.25fr 1fr 1fr', cards: ['Latest readings', 'Unit status', 'Sensor groups'] },
  ambient: { tab: GROUPS.ambient, main: 'Room conditions', cols: '1fr 1fr', cards: FEATURES.ambient },
  thermal: { tab: GROUPS.thermal, main: 'Coil and air temperatures', cols: 'repeat(4, 1fr)', cards: FEATURES.thermal },
  current: { tab: GROUPS.current, main: 'Current draw', cols: '1.4fr 1fr 1fr', cards: FEATURES.current },
  vibration: { tab: GROUPS.vibration, main: 'Vibration', cols: '1fr 1fr 1.4fr', cards: FEATURES.vibration },
  airflow: { tab: GROUPS.airflow, main: 'Air speed at the louver', cols: '1.6fr 1fr', cards: FEATURES.airflow },
};
type View = 'overview' | Group;
const TABS = (Object.keys(VIEWS) as View[]).map(id => ({ id, label: VIEWS[id].tab }));

/** The main card: scores per trial (live: every second, as a line), or the latest trial per second (line) and per 10-s window (bars and table). */
export function plotsOf(unit: Unit, view: View, windows: boolean): Plot[] {
  if (view === 'overview' && unit.live && !windows) {
    const { time, main, raw, at } = unit.live, x = at ?? main.map((_, i) => i - main.length + 1);
    return [{
      title: 'Anomaly score', unit: '', digits: 2, x, tick: t => (t ? `${-t} s ago` : 'now'), name: t => clock(new Date(time.getTime() + t * 1000)),
      lines: [{ label: 'Score', values: main }, { label: 'Last 10 seconds', values: raw, thin: true }], limit: LIMIT,
    }];
  }
  if (view === 'overview') {
    const x = unit.scores.map((_, i) => i + 1), times = unit.history.slice(-unit.scores.length);
    return [{ title: 'Anomaly score', unit: '', digits: 2, x, tick: String, name: t => `Trial ${t}, ${moment(times[t - 1].time)}`, lines: [{ label: 'Score', values: unit.scores }], limit: LIMIT }];
  }
  const channels = unit.channels[view].map(c => windows ? { ...c, values: [0, 1, 2, 3, 4, 5].map(w => mean(c.values.slice(w * 10, w * 10 + 10))) } : c);
  const x = channels[0].values.map((_, i) => i);
  const time = windows ? (w: number) => `${w * 10} to ${w * 10 + 10} s` : (t: number) => `${t} s`;
  const plot = (title: string, lines: typeof channels): Plot => ({ title, unit: lines[0].unit, digits: lines[0].digits, x, tick: time, name: time, lines });
  // Temperature and humidity have different units, so each gets its own chart.
  return view === 'ambient' ? channels.map(c => plot(`${c.label}, ${c.unit}`, [c])) : [plot(VIEWS[view].main, channels)];
}

/** What the chart of a view covers. */
export function coverOf(unit: Unit, view: View, windows: boolean) {
  if (view !== 'overview') return unit.live ? 'Last 60 seconds' : 'Latest trial';
  const long = Math.max(1, Math.round((unit.live?.at ? -(unit.live.at[0] ?? 0) : unit.live?.main.length ?? 0) / 60));
  return unit.live && !windows ? `Last ${long === 1 ? 'minute' : `${long} minutes`}` : `Last ${unit.scores.length} trials`;
}

/** Why there is no chart of scores, or null. */
export const noScore = (unit: Unit, models?: string[]) => (unit.status !== 'unscored' ? null
  : models?.length ? 'No score. It needs one minute of data from every sensor.' : 'No score yet. The models still have to learn from healthy units.');

export function Overview({ unit }: { unit: Unit }) {
  const [view, setView] = useState<View>('overview');
  const [chart, setChart] = useState<string>('Line');
  const { main, cols, cards } = VIEWS[view];
  // The spectrum is a chart of the vibration tab only.
  const spectrum = view === 'vibration' && chart === 'Spectrum';
  const charts = view === 'vibration' ? [...CHARTS, ['Spectrum', AudioWaveform] as const] : CHARTS;
  const offline = unit.status === 'offline', { live } = useData(), missing = view === 'overview' ? noScore(unit, live?.models) : null;
  const windows = chart === 'Bars' || chart === 'Table';
  const plots = useMemo(() => plotsOf(unit, view, windows), [unit, view, windows]);
  const covers = coverOf(unit, view, windows);
  const what = view === 'overview' ? covers
    : spectrum ? 'Latest 10 seconds, strength at each frequency'
    : `${covers}${plots.length > 1 ? '' : `, ${plots[0].unit}`}, ${!windows ? 'every second' : 'average of each 10 seconds'}`;
  const card = (i: number) => {
    if (view !== 'overview') return <Reading figure={unit.figures[view][i]} offline={offline} />;
    return [<LatestReadings unit={unit} />, <UnitStatus unit={unit} furthest={furthestName(unit)} />, <SensorGroups unit={unit} />][i];
  };

  return (
    <>
      <div className={css.head}>
        <h1>Unit health</h1>
        <dl className={css.figures}>
          <div><dt>Unit</dt><dd>{unit.id}</dd></div>
          <div><dt>{lastOf(unit)}</dt><dd>{unit.lastTrial || 'None yet'}</dd></div>
        </dl>
      </div>
      <Tabs label="Sensor groups" tabs={TABS} current={view} onChange={setView} className={css.tabs} />
      <div className={css.panel} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${view}`}>
        <section data-guide="score" className={`card frost in ${css.hero}`} style={vars({ '--i': 2 })}>
          <h2>{main}</h2>
          <div className={css.charts} role="group" aria-label="Chart view">
            {charts.map(([name, Icon]) => (
              <button key={name} className="round plain" aria-pressed={name === (chart === 'Spectrum' && view !== 'vibration' ? 'Line' : chart)} aria-label={name} title={name} onClick={() => setChart(name)}><Icon size={20} /></button>
            ))}
          </div>
          {offline ? <p className={css.none}>{unit.lastTrial ? `No data from ${unit.id} since ${unit.lastTrial}` : `No data from ${unit.id} yet`}</p> : missing ? <p className={css.none}>{missing}</p> : <>
            <div className={css.about}><p>{what}</p>{view === 'overview' && <ModelPicker />}{!spectrum && plots[0].lines.length > 1 && <Legend lines={plots[0].lines} />}</div>
            <div className={css.plots}>
              {spectrum ? (unit.spectrum ? <div><Spectrum key={unit.id} amp={unit.spectrum} /></div> : <p>No spectrum yet.</p>) : chart === 'Table' ? <PlotTable key={view + unit.id} plots={plots} head={view === 'overview' ? 'Trial' : 'Time'} newestFirst={view === 'overview'} /> : plots.map(p => (
                <div key={p.title}>{plots.length > 1 && <h3>{p.title}</h3>}<Chart plot={p} bars={chart === 'Bars'} /></div>
              ))}
            </div>
          </>}
        </section>
        <div className={css.lower} style={vars({ '--cols': cols })}>
          {cards.map((title, i) => (
            <article key={i} data-guide={view === 'overview' && i === 2 ? 'groups' : undefined} className={`card in ${i === 1 ? 'soft' : ''}`} style={{ ...vars({ '--i': i + 3 }), viewTransitionName: `card-${i}` }}><h3>{title}</h3>{card(i)}</article>
          ))}
        </div>
      </div>
    </>
  );
}

// The phone layout: one column, a menu that floats at the bottom, and details that open in place.
import { AirVent, ArrowLeft, ArrowRight, Bell, Check, ChevronDown, ChevronRight, CircleQuestionMark, ClipboardList, History as HistoryIcon, House, Map as MapIcon, MapPin, Repeat2, Search, Settings, Table2, Undo2, ChartLine } from 'lucide-react';
import { type ReactNode, useMemo, useState } from 'react';
import { StatusBadge } from '../../shared/status';
import { StatusCrystal } from '../../shared/StatusCrystal';
import { Tabs } from '../../shared/Tabs';
import { factsOf, plotOf, SAYS, timePlot, when } from '../Alerts';
import { DataLabel, lastOf, ModelPicker, Reading, StatusDot, vars } from '../cards';
import { Chart, Legend, PlotTable } from '../Chart';
import { NO_LOGGER } from '../live';
import { spotOf } from '../map/campus';
import { CampusMap, matches } from '../map/CampusMap';
import { coverOf, noScore, plotsOf, VIEWS } from '../Overview';
import { FEATURES, furthestName, type Group, GROUPS, latest, LIMIT, needsAttention, noData, type Notice, text, type Unit } from '../data';
import { ResetData } from '../ResetData';
import { Setup } from '../Setup';
import { go, type Page, type State } from '../state';
import { type Filter, filtersOf, Scores } from '../Units';
import { Key, monthName, trialsIn, UnitPicker, YearOfMonths } from '../Year';
import css from './phone.module.css';

const MENU = [['overview', 'Home', House], ['units', 'Units', AirVent], ['alerts', 'Alerts', Bell], ['history', 'History', HistoryIcon]] as const;
const isGroup = (name: string): name is Group => name in GROUPS;

function Head({ title, back, children }: { title: string; back?: () => void; children?: ReactNode }) {
  return (
    <header className={css.head}>
      {back && <button className="round" aria-label="Back" onClick={back}><ArrowLeft size={20} /></button>}
      <h1>{title}</h1>
      <DataLabel className={css.sample} />
      {children}
    </header>
  );
}

/** The number that says most about a sensor group. */
function mainReading(u: Unit, g: Group) {
  const i = g === 'thermal' ? 3 : 0, f = u.figures[g][i];
  return `${FEATURES[g][i]} ${text(f.value, f.digits, f.unit)}`;
}

function Home({ data, unit, pickUnit }: State) {
  const attention = data.ranked.filter(needsAttention);
  const [table, setTable] = useState(false);
  const plots = useMemo(() => plotsOf(unit, 'overview', table), [unit, table]);
  const off = unit.status === 'offline', missing = noScore(unit, data.live?.models), at = spotOf(unit.id);
  return (
    <>
      <Head title="Unit health"><a className="round" href="#setup" aria-label="Setup"><Settings size={20} /></a></Head>
      <section data-guide="unit" className={`card night in ${css.unit}`} aria-label="Selected unit">
        <header aria-live="polite"><h2>{unit.id}</h2><StatusBadge status={unit.status} /></header>
        <div className={css.score}>
          <p><b>{latest(unit)}</b><span>{off || missing ? 'No new score' : `Score, limit ${LIMIT.toFixed(2)}`}</span></p>
          <StatusCrystal status={unit.status} />
        </div>
        <nav aria-label={`More about ${unit.id}`}>
          <a href={at ? `#map/${at.building}/${at.floor}` : '#map'}><MapPin size={22} />On the map</a>
          <a href="#history"><HistoryIcon size={22} />Its history</a>
          <a href="#units"><Repeat2 size={22} />Change unit</a>
        </nav>
        <dl>
          <div><dt>Furthest group</dt><dd>{off ? '–' : furthestName(unit)}</dd></div>
          <div><dt>{lastOf(unit)}</dt><dd>{unit.lastTrial || 'None yet'}</dd></div>
        </dl>
      </section>

      <section data-guide="score" className="card frost in" style={vars({ '--i': 1 })}>
        <header className={css.row}>
          <div><h2>Anomaly score</h2>{!off && !missing && <p className={css.what}>{coverOf(unit, 'overview', table)}</p>}</div>
          {!off && !missing && <button className="round" aria-pressed={table} aria-label="Show as a table" onClick={() => setTable(!table)}>{table ? <ChartLine size={20} /> : <Table2 size={20} />}</button>}
        </header>
        <ModelPicker />
        {off || missing ? <p>{off ? noData(unit) : missing}</p> : (
          <div className={css.plot} data-table={table}>{table ? <PlotTable key={unit.id} plots={plots} head="Trial" newestFirst /> : <Chart plot={plots[0]} bars={false} />}</div>
        )}
      </section>

      <section data-guide="groups" className="card panel in" style={vars({ '--i': 2 })}>
        <h2>Sensor groups</h2>
        <ul className={css.groups}>
          {(Object.keys(GROUPS) as Group[]).map(g => (
            <li key={g}><a href={`#overview/${g}`}>
              <span>{GROUPS[g]}<span className="small">{off ? 'No new data' : mainReading(unit, g)}</span></span>
              <span>{off ? '–' : text(unit.distance[g], 1, 'SD')}{!off && Number.isFinite(unit.distance[g]) && <i style={vars({ '--w': `${(unit.distance[g] / 4) * 100}%` })} />}</span>
              <ChevronRight size={20} />
            </a></li>
          ))}
        </ul>
        <p className="small">SD: distance from this kind of reading when units are healthy</p>
      </section>

      <section className={css.near}>
        <header className={css.row}><h2>Needs attention</h2><a href="#units">See all</a></header>
        <ul>
          {attention.map(u => (
            <li key={u.id}><button aria-pressed={u === unit} onClick={() => { pickUnit(u); scrollTo({ top: 0, behavior: 'smooth' }); }}>
              <StatusDot status={u.status} /><b>{u.id}</b><span>{u.status === 'offline' ? 'Offline' : furthestName(u)}</span><span>{latest(u)}</span>
            </button></li>
          ))}
          {attention.length === 0 && <li>{data.units.every(u => u.status === 'normal') ? 'Every unit is normal.' : 'No unit has an alert.'}</li>}
        </ul>
      </section>
    </>
  );
}

function GroupPage({ unit, group }: { unit: Unit; group: Group }) {
  const plots = useMemo(() => plotsOf(unit, group, false), [unit, group]);
  const off = unit.status === 'offline';
  return (
    <>
      <Head title={GROUPS[group]} back={() => go('overview')} />
      <p className={css.under}><StatusDot status={unit.status} />{unit.id}{!off && Number.isFinite(unit.distance[group]) && `, ${unit.distance[group].toFixed(1)} SD from normal`}</p>
      <section className={`card frost in ${css.lines}`}>
        <h2>{VIEWS[group].main}</h2>
        {off ? <p>{noData(unit)}</p> : <>
          <p className={css.what}>{coverOf(unit, group, false)}{plots.length === 1 && `, ${plots[0].unit}`}, every second</p>
          {plots[0].lines.length > 1 && <Legend lines={plots[0].lines} />}
          {plots.map(p => <div key={p.title}>{plots.length > 1 && <h3>{p.title}</h3>}<div className={css.plot}><Chart plot={p} bars={false} /></div></div>)}
        </>}
      </section>
      <div className={css.pair}>
        {FEATURES[group].map((name, i) => <article key={name} className="card panel in" style={vars({ '--i': i + 1 })}><h3>{name}</h3><Reading figure={unit.figures[group][i]} offline={off} /></article>)}
      </div>
    </>
  );
}

function UnitsPage({ data: { ranked }, unit, openUnit }: State) {
  const [filter, setFilter] = useState<Filter>('all');
  const rows = ranked.filter(u => filter === 'all' || u.status === filter);
  return (
    <>
      <Head title="Units" />
      <Tabs label="Status" tabs={filtersOf(ranked)} current={filter} onChange={setFilter} className={css.tabs} />
      <ul className={css.units} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${filter}`}>
        {rows.map(u => (
          <li key={u.id}><button aria-current={u === unit} onClick={() => openUnit(u)}>
            <StatusDot status={u.status} />
            <span><b>{u.id}</b><span className="small">{u.status === 'offline' ? noData(u) : furthestName(u)}</span></span>
            {u.status !== 'offline' && u.status !== 'unscored' && <Scores unit={u} />}
            <span>{latest(u)}</span>
          </button></li>
        ))}
        {rows.length === 0 && <li>No units with this status.</li>}
      </ul>
    </>
  );
}

function AlertCard({ notice: n, open, state }: { notice: Notice; open: boolean; state: State }) {
  const plot = useMemo(() => plotOf(n), [n]);
  const [shut, setShut] = useState(false);
  const shown = open && !shut, checked = state.checked.has(n.id);
  return (
    <li className="card panel" data-open={shown}>
      <button className={css.fold} aria-expanded={shown} onClick={() => { setShut(shown); state.pickNotice(n); }}>
        <StatusDot status={n.status} />
        <span><b>{n.unit.id}</b><span>{SAYS[n.status]}</span><span className="small">{when(n)}{checked && ', checked'}</span></span>
        <ChevronDown size={20} />
      </button>
      {shown && <div className={css.inside}>
        <div className={css.plot}><Chart plot={plot} bars={false} /></div>
        <dl>{factsOf(n).map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
        <div className={css.actions}>
          {!n.end && <button className={`button ${checked ? 'well' : 'main'}`} onClick={() => state.check(n)}>{checked ? <><Undo2 size={20} />Open again</> : <><Check size={20} />Mark as checked</>}</button>}
          <button className="button well" onClick={() => state.openUnit(n.unit)}>Open unit<ArrowRight size={20} /></button>
        </div>
      </div>}
    </li>
  );
}

function AlertsPage(state: State) {
  const { data: { notices }, isOpen, notice } = state;
  const groups = { open: notices.filter(isOpen), closed: notices.filter(n => !isOpen(n)) };
  const [tab, setTab] = useState<keyof typeof groups>(notice && !isOpen(notice) ? 'closed' : 'open');
  const tabs = [{ id: 'open', label: `Open ${groups.open.length}` }, { id: 'closed', label: `Closed ${groups.closed.length}` }] as const;
  return (
    <>
      <Head title="Alerts" />
      <Tabs label="Alerts" tabs={tabs} current={tab} onChange={setTab} className={css.tabs} />
      <ul className={css.list} role="tabpanel" id="tabpanel" aria-labelledby={`tab-${tab}`}>
        {groups[tab].map(n => <AlertCard key={n.id} notice={n} open={n === notice} state={state} />)}
        {groups[tab].length === 0 && <li>{tab === 'open' ? 'No open alerts.' : 'No closed alerts.'}</li>}
      </ul>
    </>
  );
}

function HistoryPage({ data, unit, calendar, month, setMonth, chooseForHistory, openNotice }: State) {
  const name = monthName(calendar, month);
  const plot = useMemo(() => timePlot(`Every trial of ${unit.id} in ${name}`, trialsIn(calendar, unit, month)), [unit, calendar, month, name]);
  const own = data.notices.filter(n => n.unit === unit);
  return (
    <>
      <Head title="History" />
      <div className={css.unitPicker}><UnitPicker unit={unit} onChoose={chooseForHistory} /></div>
      <section className={`card panel in ${css.year}`}>
        <YearOfMonths unit={unit} calendar={calendar} month={month} onMonth={setMonth} />
        <Key />
      </section>
      <section className="card frost">
        <h2>{name}, every trial</h2>
        {plot.x.length > 0 ? <div className={css.plot}><Chart plot={plot} bars={false} /></div> : <p>No trials in {name}</p>}
      </section>
      <section className={css.near}>
        <h2>Its alerts</h2>
        <ul className={css.list}>
          {own.map(n => (
            <li key={n.id} className="card panel">
              <button className={css.fold} onClick={() => openNotice(n)}>
                <StatusDot status={n.status} />
                <span><b>{SAYS[n.status]}</b><span className="small">{when(n)}{n.status !== 'offline' && `, highest ${n.high.toFixed(2)}`}</span></span>
                <ChevronRight size={20} />
              </button>
            </li>
          ))}
          {own.length === 0 && <li>None in the last 12 months.</li>}
        </ul>
      </section>
    </>
  );
}

function MapPage({ data: { ranked }, part, sub, unit, query, setQuery, choose, next }: State) {
  return (
    <CampusMap units={ranked} place={part} floor={Number(sub) || 1} unit={unit} query={query} onOpen={choose} next={next} head={(back, _, title) => <>
      <header className={css.head}>{back}<h1>{title}</h1><DataLabel className={css.sample} /></header>
      <form className={css.search} role="search" onSubmit={e => { e.preventDefault(); const [first] = matches(query, ranked); if (first) choose(first); }}>
        <Search size={20} /><input type="search" placeholder="Find a unit" aria-label="Find a unit" autoComplete="off" enterKeyHint="go" value={query} onChange={e => setQuery(e.target.value)} onKeyDown={e => { if (e.key === 'Escape') setQuery(''); }} />
      </form>
    </>} />
  );
}

export function Phone({ state }: { state: State }) {
  const { page, part, unit, news, notify, saveNotify, openAlerts } = state;
  const views: Record<Page, () => ReactNode> = {
    overview: () => (isGroup(part) ? <GroupPage unit={unit} group={part} /> : <Home {...state} />),
    units: () => <UnitsPage {...state} />,
    alerts: () => <AlertsPage {...state} />,
    history: () => <HistoryPage {...state} />,
    map: () => <MapPage {...state} />,
    setup: () => <>
      <Head title="Setup" back={() => go('overview')} />
      <Setup notify={notify} onNotify={saveNotify} />
      <button className={`button ${css.link}`} onClick={state.openGuide}><CircleQuestionMark size={20} />Show the guide</button>
      <ResetData className={`button ${css.link}`} />
      {!NO_LOGGER && <a className={`button ${css.link}`} href="/logger/"><ClipboardList size={20} />Trial logger</a>}
    </>,
  };
  return (
    <div className={css.phone} data-page={page}>
      <main key={page === 'map' ? page : page + part}>{views[page]()}</main>
      <nav className={css.menu} aria-label="Main">
        <div>
          {MENU.map(([id, label, Icon]) => (
            <a key={id} href={`#${id}`} data-guide={id} aria-current={page === id ? 'page' : undefined} onClick={id === 'alerts' ? openAlerts : undefined}>
              <span><Icon size={22} />{id === 'alerts' && news.length > 0 && <b aria-label={`${news.length} open`}>{news.length}</b>}</span>{label}
            </a>
          ))}
        </div>
        <a href="#map" data-guide="map" aria-label="Map" aria-current={page === 'map' ? 'page' : undefined}><MapIcon size={24} /></a>
      </nav>
    </div>
  );
}

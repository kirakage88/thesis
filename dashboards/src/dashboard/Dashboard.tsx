// The frame around every page: menu, search, notifications, the status of the selected unit.
import { AirVent, ArrowRight, Bell, CircleQuestionMark, ClipboardList, History as HistoryIcon, LayoutDashboard, Map as MapIcon, PanelLeftClose, PanelLeftOpen, Search, Settings } from 'lucide-react';
import { type ReactNode, useEffect, useRef, useState } from 'react';
import { Logo } from '../shared/Logo';
import { STATUS, type Status, StatusBadge } from '../shared/status';
import { StatusCrystal } from '../shared/StatusCrystal';
import { ThemeButton } from '../shared/ThemeButton';
import { Alerts, SAYS, when } from './Alerts';
import { DataLabel, SensorGroups, StatusDot, Unusual, vars } from './cards';
import css from './dashboard.module.css';
import { Guide } from './Guide';
import { History } from './History';
import { NO_LOGGER } from './live';
import { Overview } from './Overview';
import { CampusMap, matches } from './map/CampusMap';
import { Phone } from './phone/Phone';
import { furthest, GROUPS, latest, type Data, type Notice } from './data';
import { Setup } from './Setup';
import { useData } from './source';
import { go, type Page, PAGES, type State, useDashboard, usePhone } from './state';
import { Units } from './Units';

const MENU = [['overview', LayoutDashboard], ['map', MapIcon], ['units', AirVent], ['alerts', Bell], ['history', HistoryIcon]] as const;

/** A list of units or alerts in the right column. */
function Queue({ label, rows }: { label: string; rows: { key: string; status: Status; name: string; note: string; value: string; picked?: boolean; onClick: () => void }[] }) {
  return (
    <ol tabIndex={0} aria-label={label}>
      {rows.map(r => (
        <li key={r.key}>
          <button aria-pressed={r.picked} onClick={r.onClick}>
            <StatusDot status={r.status} /><span>{r.name}<span className="small">{r.note}</span></span><span>{r.value}</span>
          </button>
        </li>
      ))}
    </ol>
  );
}

export function Dashboard() {
  const data = useData();
  return data.units.length ? <Loaded data={data} /> : <main className={css.empty}><h1>Unit health</h1><p>{data.live ? 'Waiting for the demo program.' : 'No units yet.'}</p></main>;
}

function Loaded({ data }: { data: Data }) {
  const state = useDashboard(data);
  return <>{usePhone() ? <Phone state={state} /> : <Wide state={state} />}{state.guide && <Guide onClose={state.closeGuide} />}</>;
}

function Wide({ state }: { state: State }) {
  const { data: { ranked, notices }, page, part, sub, unit, notice, checked, query, setQuery, notify, news, isOpen, pickNotice, pickUnit, openUnit, openAlerts, check, saveNotify, choose, next } = state;
  const openMap = () => { if (page !== 'map') go('map'); }; // an open building stays open while searching
  const [named, setNamed] = useState(() => { try { return localStorage.getItem('menu') === 'names'; } catch { return false; } });
  const nameMenu = () => { setNamed(!named); try { localStorage.setItem('menu', named ? 'icons' : 'names'); } catch { /* the choice just isn't remembered */ } };
  const bell = useRef<HTMLDivElement>(null);
  useEffect(() => { bell.current?.hidePopover(); }, [page]);
  const openNotice = (n: Notice) => { state.openNotice(n); bell.current?.hidePopover(); };

  const wide = page === 'setup' || page === 'map';
  const own = notices.filter(n => n.unit === unit), queue = ranked.filter(u => u.status !== 'normal');

  const views: Record<Page, () => ReactNode> = {
    overview: () => <Overview unit={unit} />,
    map: () => <CampusMap units={ranked} place={part} floor={Number(sub) || 1} unit={unit} query={query} onOpen={choose} next={next} head={(back, title) => <div className={css.title}>{back}<h1>{title}</h1></div>} />,
    units: () => <Units units={ranked} unit={unit} onPick={pickUnit} onOpen={openUnit} />,
    alerts: () => <Alerts notices={notices} notice={notice} checked={checked} isOpen={isOpen} onPick={pickNotice} onCheck={check} onOpen={openUnit} />,
    history: () => <History {...state} />,
    setup: () => <><div className={css.head}><h1>Setup</h1><button className="button well" onClick={state.openGuide}><CircleQuestionMark size={20} />Show the guide</button></div><Setup notify={notify} onNotify={saveNotify} /></>,
  };
  // The second card of the right column goes with the page.
  const side: Record<Exclude<Page, 'setup' | 'map'>, () => ReactNode> = {
    overview: () => <>
      <header><h2>Needs attention</h2><span className="small">Score</span></header>
      {queue.length ? <Queue label="Units that need attention" rows={queue.map(u => (
        { key: u.id, status: u.status, name: u.id, note: u.status === 'offline' ? 'Offline' : GROUPS[furthest(u)], value: latest(u), picked: u === unit, onClick: () => pickUnit(u) }
      ))} /> : <p className="small">Every unit is normal.</p>}
    </>,
    units: () => <>
      <h2>Sensor groups</h2><SensorGroups unit={unit} />
      <button className={`button well ${css.open}`} onClick={() => openUnit(unit)}>Open {unit.id}<ArrowRight size={20} /></button>
    </>,
    alerts: () => <><h2>Outside usual range</h2><Unusual unit={unit} /></>,
    history: () => <>
      <header><h2>Its alerts</h2><span className="small">Highest</span></header>
      {own.length ? <Queue label={`Alerts of ${unit.id}`} rows={own.map(n => (
        { key: n.id, status: n.status, name: STATUS[n.status].label, note: when(n), value: n.status === 'offline' ? '–' : n.high.toFixed(2), onClick: () => openNotice(n) }
      ))} /> : <p className="small">None in the last 12 months.</p>}
    </>,
  };

  return (
    <div className={css.page} data-wide={wide} data-named={named}>
      <nav className={css.rail} aria-label="Main">
        <a className={css.logo} href="#overview" aria-label="Unit health"><Logo size="100%" /></a>
        <button className={`round plain ${css.names}`} aria-expanded={named} aria-label={named ? 'Hide the names' : 'Show the names'} onClick={nameMenu}>{named ? <PanelLeftClose size={20} /> : <PanelLeftOpen size={20} />}<span>{named ? 'Hide the names' : 'Show the names'}</span></button>
        {MENU.map(([id, Icon]) => (
          <a key={id} href={`#${id}`} className="round plain" aria-current={page === id ? 'page' : undefined} data-guide={id} onClick={id === 'alerts' ? openAlerts : undefined}><Icon size={20} /><span>{PAGES[id]}</span></a>
        ))}
        {!NO_LOGGER && <a className={`round plain ${css.push}`} href="/logger/" ><ClipboardList size={20} /><span>Trial logger</span></a>}
        <a className={`round plain ${NO_LOGGER ? css.push : ''}`} href="#setup" aria-current={page === 'setup' ? 'page' : undefined} ><Settings size={20} /><span>Setup</span></a>
      </nav>

      <header className={css.bar}>
        <form className={css.search} role="search" onSubmit={e => { e.preventDefault(); const [first] = matches(query, ranked); if (first) choose(first); }}>
          <Search size={20} />
          <input id="find" type="search" placeholder="Find a unit" aria-label="Find a unit" autoComplete="off" value={query}
            onClick={openMap} onChange={e => { setQuery(e.target.value); openMap(); }} onKeyDown={e => { if (e.key === 'Escape') setQuery(''); }} />
        </form>
        <DataLabel className={css.sample} />
        <ThemeButton />
        <button className={`round ${css.bell}`} popoverTarget="news" aria-label={`Notifications, ${news.length} open`} title="Notifications"><Bell size={20} />{news.length > 0 && <span>{news.length}</span>}</button>
        <div ref={bell} id="news" popover="auto" className={`card panel ${css.news} ${css.queue}`}>
          <header><h2>Notifications</h2><a className="small" href="#setup" onClick={() => bell.current?.hidePopover()}>Choose</a></header>
          {news.length ? <Queue label="Open alerts" rows={news.map(n => ({ key: n.id, status: n.status, name: n.unit.id, note: SAYS[n.status], value: '', onClick: () => openNotice(n) }))} />
            : <p>Nothing new.</p>}
        </div>
      </header>

      <main className={`${css.stage} in`}>{views[page]()}</main>

      <aside className={css.side}>
        <section data-guide="unit" className={`card night in ${css.crystal}`} style={vars({ '--i': 4 })} aria-label="Status of the selected unit">
          <StatusCrystal status={unit.status} />
          <div className={css.now} aria-live="polite"><h2>{unit.id}</h2><StatusBadge status={unit.status} /></div>
          <div className={css.states} role="group" aria-label="Show a unit with this status">
            {(Object.keys(STATUS) as Status[]).map(s => {
              const { label, Icon } = STATUS[s];
              // Alerts can only show a unit that had one.
              const first = ranked.find(u => u.status === s && (page !== 'alerts' || notices.some(n => n.unit === u)));
              return <button key={s} data-status={s} aria-pressed={s === unit.status} aria-label={label} title={label} disabled={!first} onClick={() => first && pickUnit(first)}><Icon size={20} /></button>;
            })}
          </div>
        </section>
        {!wide && <section key={page} className={`card panel in ${css.queue}`} style={vars({ '--i': 1 })}>{side[page]()}</section>}
      </aside>
    </div>
  );
}

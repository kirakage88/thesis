// What the wide layout and the phone layout share: the page, the selected unit and alert, and what was checked.
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import type { Data, Notice, Unit } from './data';
import type { Notify } from './Setup';
import { calendarOf } from './Year';

export const PAGES = { overview: 'Overview', map: 'Map', units: 'Units', alerts: 'Alerts', history: 'History', setup: 'Setup' };
export type Page = keyof typeof PAGES;

// The page is the part of the address after #, so the back button and reloading work.
// After a slash comes what is open on that page: a building and floor on the map, a sensor group on the phone.
const listen = (tell: () => void) => { addEventListener('hashchange', tell); return () => removeEventListener('hashchange', tell); };
const address = () => location.hash.slice(1);
/** `instead` replaces the current address, so that Back does not stop at it. */
export const go = (page: Page, part = '', instead = false) => { const to = part ? `#${page}/${part}` : `#${page}`; if (instead) location.replace(to); else location.hash = to; };

const PHONE = matchMedia('(max-width: 700px)');
const listenSize = (tell: () => void) => { PHONE.addEventListener('change', tell); return () => PHONE.removeEventListener('change', tell); };
export const usePhone = () => useSyncExternalStore(listenSize, () => PHONE.matches);

const EVERYTHING: Notify = { alert: true, watch: true, offline: true };
const savedNotify = (): Notify => { try { return { ...EVERYTHING, ...JSON.parse(localStorage.getItem('notify') ?? '{}') }; } catch { return EVERYTHING; } };

const keepChecked = (ids: ReadonlySet<string>) => { try { localStorage.setItem('checked', JSON.stringify([...ids].slice(-300))); } catch { /* it just isn't remembered */ } };
const savedChecked = (): ReadonlySet<string> => { try { return new Set(JSON.parse(localStorage.getItem('checked') ?? '[]') as string[]); } catch { return new Set(); } };

/** `data` must have at least one unit. The selected unit and alert are kept by id, because new data brings new objects. */
export function useDashboard(data: Data) {
  const [name, part = '', sub = ''] = useSyncExternalStore(listen, address).split('/');
  const page: Page = name in PAGES ? name as Page : 'overview';
  const { units, notices } = data;
  const [unitId, setUnit] = useState<string>(); // until one is picked: `data.first`
  const [noticeId, setNotice] = useState<string>(); // until one is picked: the first
  const notice = notices.find(n => n.id === noticeId) ?? notices.at(0) ?? null;
  const unit = (page === 'alerts' && notice?.unit) || (units.find(u => u.id === (unitId ?? data.first)) ?? units[0]);
  const [checked, setChecked] = useState(savedChecked);
  const [query, setQuery] = useState('');
  const [notify, setNotify] = useState(savedNotify);
  const calendar = useMemo(() => calendarOf(data.days), [data.days]);
  const [month, setMonth] = useState<number | null>(null); // null: the newest
  // The page that a unit picked on the map opens. History sends people there to choose its unit, and gets them back.
  const [next, setNext] = useState<Page>('overview');
  // In demo mode the guide opens by itself once; Setup can open it again.
  const [guide, setGuide] = useState(() => !!data.live && page === 'overview' && !part && !guideSeen());

  useEffect(() => {
    document.title = `${PAGES[page]} | Unit health`;
    if (page !== 'map') { setQuery(''); setNext('overview'); }
    scrollTo(0, 0);
  }, [page, part]);

  // When the clicked button went away with its page, the keyboard goes on from the title of the new page.
  const shown = useRef(page + part);
  useEffect(() => {
    if (shown.current === page + part) return;
    shown.current = page + part;
    if (document.activeElement && document.activeElement !== document.body) return;
    const title = document.querySelector<HTMLElement>('main h1');
    if (title) { title.tabIndex = -1; title.focus({ preventScroll: true }); }
  }, [page, part]);

  const isOpen = (n: Notice) => !n.end && !checked.has(n.id);
  // Picking an alert also picks its unit, and picking a unit also picks its first alert.
  const pickNotice = (n: Notice) => { setNotice(n.id); setUnit(n.unit.id); };
  const pickUnit = (u: Unit) => { setUnit(u.id); const n = notices.find(x => x.unit === u); if (n) setNotice(n.id); };
  return {
    data, page, part, sub, unit, notice, checked, query, setQuery, notify, isOpen, pickNotice, pickUnit,
    news: notices.filter(n => isOpen(n) && notify[n.status]),
    openUnit: (u: Unit) => { pickUnit(u); go('overview'); },
    calendar, month: Math.min(month ?? calendar.latest, calendar.latest), setMonth, next,
    guide, openGuide: () => { go('overview'); setGuide(true); },
    closeGuide: () => { setGuide(false); try { localStorage.setItem('guide', 'seen'); } catch { /* it opens again next time */ } },
    /** Before showing the map from History. */
    chooseForHistory: () => setNext('history'),
    /** A unit picked on the map. */
    choose: (u: Unit) => { pickUnit(u); go(next); },
    openNotice: (n: Notice) => { pickNotice(n); go('alerts'); },
    /** Before showing Alerts: select an open alert, of the selected unit if it has one. */
    openAlerts: () => { if (!notice || !isOpen(notice) || notice.unit !== unit) { const n = notices.find(isOpen); if (n) pickNotice(n); } },
    check: (n: Notice) => setChecked(old => { const next = new Set(old); if (!next.delete(n.id)) next.add(n.id); keepChecked(next); return next; }),
    saveNotify: (n: Notify) => { setNotify(n); try { localStorage.setItem('notify', JSON.stringify(n)); } catch { /* the choice just isn't remembered */ } },
  };
}
/** Whether the first-visit guide was finished or skipped in this browser. */
const guideSeen = () => { try { return localStorage.getItem('guide') === 'seen'; } catch { return true; } };
export type State = ReturnType<typeof useDashboard>;

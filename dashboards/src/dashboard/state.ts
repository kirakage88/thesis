// What the wide layout and the phone layout share: the page, the selected unit and alert, and what was checked.
import { useEffect, useState, useSyncExternalStore } from 'react';
import { type Notice, NOTICES, type Unit, UNITS } from './sample';
import type { Notify } from './Setup';
import { LATEST } from './Year';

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

export function useDashboard() {
  const [name, part = '', sub = ''] = useSyncExternalStore(listen, address).split('/');
  const page: Page = name in PAGES ? name as Page : 'overview';
  const [picked, setUnit] = useState(UNITS[0]);
  const [notice, setNotice] = useState(NOTICES[0]);
  const unit = page === 'alerts' ? notice.unit : picked;
  const [checked, setChecked] = useState<ReadonlySet<string>>(new Set());
  const [query, setQuery] = useState('');
  const [notify, setNotify] = useState(savedNotify);
  const [month, setMonth] = useState(LATEST);
  // The page that a unit picked on the map opens. History sends people there to choose its unit, and gets them back.
  const [next, setNext] = useState<Page>('overview');

  useEffect(() => {
    document.title = `${PAGES[page]} | Unit health`;
    if (page !== 'map') { setQuery(''); setNext('overview'); }
    scrollTo(0, 0);
  }, [page, part]);

  const isOpen = (n: Notice) => !n.end && !checked.has(n.id);
  // Picking an alert also picks its unit, and picking a unit also picks its first alert.
  const pickNotice = (n: Notice) => { setNotice(n); setUnit(n.unit); };
  const pickUnit = (u: Unit) => { setUnit(u); const n = NOTICES.find(x => x.unit === u); if (n) setNotice(n); };
  return {
    page, part, sub, unit, notice, checked, query, setQuery, notify, isOpen, pickNotice, pickUnit,
    news: NOTICES.filter(n => isOpen(n) && notify[n.status]),
    openUnit: (u: Unit) => { pickUnit(u); go('overview'); },
    month, setMonth, next,
    /** Before showing the map from History. */
    chooseForHistory: () => setNext('history'),
    /** A unit picked on the map. */
    choose: (u: Unit) => { pickUnit(u); go(next); },
    openNotice: (n: Notice) => { pickNotice(n); go('alerts'); },
    /** Before showing Alerts: select an open alert, of the selected unit if it has one. */
    openAlerts: () => { if (!isOpen(notice) || notice.unit !== unit) { const n = NOTICES.find(isOpen); if (n) pickNotice(n); } },
    check: (n: Notice) => setChecked(old => { const next = new Set(old); if (!next.delete(n.id)) next.add(n.id); return next; }),
    saveNotify: (n: Notify) => { setNotify(n); try { localStorage.setItem('notify', JSON.stringify(n)); } catch { /* the choice just isn't remembered */ } },
  };
}
export type State = ReturnType<typeof useDashboard>;

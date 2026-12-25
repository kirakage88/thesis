// The street, then a building's floor, then a unit. The labels are ordinary buttons placed over the 3D picture,
// so the map also works with a keyboard, and as a plain list when 3D is not available.
import { ArrowLeft, ChevronLeft, ChevronRight, LocateFixed, Tag } from 'lucide-react';
import { type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { StatusDot } from '../cards';
import { needsAttention, type Unit } from '../data';
import { BUILDINGS, type BuildingId, type Place, PLACES, PLANS, spotOf } from './campus';
import { go, type Page, PAGES } from '../state';
import css from './map.module.css';
import type { Campus } from './scene';

const unitsIn = (units: Unit[], b: BuildingId, floor?: number) => units.filter(u => { const at = spotOf(u.id); return at?.building === b && (!floor || at.floor === floor); });
const plain = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const savedNames = () => { try { return localStorage.getItem('map-names') !== 'off'; } catch { return true; } };
export const matches = (query: string, units: Unit[]) => (plain(query) ? units.filter(u => plain(u.id).includes(plain(query))) : []);

interface Props {
  /** Worst first. */
  units: Unit[];
  /** The open building; anything else is the campus. */
  place: string;
  /** The open floor. Like the building it is in the address, so Back returns to it. */
  floor: number;
  unit: Unit;
  query: string;
  onOpen: (u: Unit) => void;
  /** The page that opens with the unit, and one step above the street. */
  next: Page;
  /** Draws the title row around the back button and the title. */
  head: (back: ReactNode, title: string, short: string) => ReactNode;
}

export function CampusMap({ units, place: open, floor: asked, unit, query, onOpen, next, head }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const campus = useRef<Campus>(null);
  const place: Place = open in BUILDINGS ? open as BuildingId : 'campus';
  const [over, setOver] = useState<string | null>(null);
  const [flat, setFlat] = useState(false);
  const [names, setNames] = useState(savedNames);
  const found = useMemo(() => matches(query, units), [query, units]);
  const status = Object.fromEntries(units.map(u => [u.id, u.status])), statuses = JSON.stringify(status);
  const building = place === 'campus' ? null : BUILDINGS[place];
  const floor = Math.min(building?.floors ?? 1, Math.max(1, Math.round(asked)));

  const pick = (id: string) => { if (id in BUILDINGS) go('map', id); else { const u = units.find(x => x.id === id); if (u) onOpen(u); } };
  const back = () => { if (place === 'campus') go(next); else go('map'); };
  const step = (by: number) => { if (building && floor + by >= 1 && floor + by <= building.floors) go('map', `${place}/${floor + by}`, true); };

  // The scene and the key handler outlive a render, so they reach the newest functions through here.
  const now = useRef({ pick, back, step, place, floor, names, status });
  now.current = { pick, back, step, place, floor, names, status };

  useEffect(() => {
    let gone = false;
    import('./scene').then(({ createCampus }) => {
      if (gone || !host.current) return;
      const { place, floor, status } = now.current;
      campus.current = createCampus({ host: host.current, place, floor, status, onPick: id => now.current.pick(id), onHover: setOver });
      campus.current.names(now.current.names);
    }).catch(e => { console.warn('3D map not available:', e); if (!gone) setFlat(true); });
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || (e.target as HTMLElement).closest?.('dialog, [popover]')) return;
      if (e.altKey || e.ctrlKey || e.metaKey || e.target instanceof HTMLInputElement) return; // the browser's own keys, and typing
      if (e.key === 'Escape') now.current.back();
      else if (e.key === 'ArrowLeft') now.current.step(-1);
      else if (e.key === 'ArrowRight') now.current.step(1);
    };
    addEventListener('keydown', onKey);
    return () => { gone = true; removeEventListener('keydown', onKey); campus.current?.dispose(); campus.current = null; };
  }, []);
  useEffect(() => { setOver(null); campus.current?.show(place, floor); }, [place, floor]);
  useEffect(() => { campus.current?.hover(over); }, [over]);
  useEffect(() => { campus.current?.names(names); }, [names, query]);
  useEffect(() => { campus.current?.setStatus(now.current.status); }, [statuses]);
  // When everything found is in one building, go there, to the floor of the first one. Only after typing, not with new data.
  useEffect(() => {
    const at = found[0] && spotOf(found[0].id);
    if (at && found.every(u => spotOf(u.id)?.building === at.building)) go('map', `${at.building}/${at.floor}`);
  }, [query]);

  const dim = (ids: string[]) => found.length > 0 && !ids.some(id => found.some(u => u.id === id));
  const turnNames = () => {
    setNames(!names);
    try { localStorage.setItem('map-names', names ? 'off' : 'on'); } catch { /* the choice just isn't remembered */ }
  };
  const point = (id: string, units = [id]) => ({ 'data-at': id, 'data-over': over === id, 'data-dim': dim(units), 'data-show': over === id || (found.length > 0 && !dim(units)), onPointerEnter: () => setOver(id), onPointerLeave: () => setOver(null), onFocus: () => setOver(id), onBlur: () => setOver(null) });

  return (
    <>
      {head(
        <button className={`round ${css.back}`} aria-label={building ? 'Back to the campus' : `Back to ${PAGES[next]}`} title="Back" onClick={back}><ArrowLeft size={20} /></button>,
        building?.name ?? 'Campus', building?.short ?? 'Campus',
      )}
      <div ref={host} className={css.map} data-flat={flat} data-names={names}>
        {place === 'campus' ? PLACES.map(b => {
          const its = unitsIn(units, b), busy = its.filter(needsAttention).length, live = its.filter(u => u.status !== 'offline').length;
          return (
            <button key={b} className={css.pin} data-in="campus" {...point(b, its.map(u => u.id))} onClick={() => go('map', b)}>
              {its[0] && <StatusDot status={its[0].status} />}
              <span>{BUILDINGS[b].name}<span className="small">{its.length} units, {busy ? `${busy} need attention` : its.every(u => u.status === 'normal') ? 'all normal' : live ? `${live} live` : 'none live'}</span></span>
            </button>
          );
        }) : unitsIn(units, place, floor).map(u => (
          <button key={u.id} className={css.pin} data-in={place} data-now={u === unit} {...point(u.id)} onClick={() => onOpen(u)}><StatusDot status={u.status} />{u.id}</button>
        ))}
        {place !== 'campus' && floor > PLANS[place].floors.length && <p className={css.note}>The plan of this floor is not added yet.</p>}
        {query.trim() !== '' && found.length === 0 && <p className={css.note}>No unit matches “{query.trim()}”.</p>}
        {!flat && <div className={css.tools}>
          <button className="round" aria-label="Show the whole view" title="Show the whole view" onClick={() => campus.current?.show(place, floor)}><LocateFixed size={20} /></button>
          {building && <button className="round" aria-label="Unit names" aria-pressed={names} title={names ? 'Hide unit names' : 'Show unit names'} onClick={turnNames}><Tag size={20} /></button>}
        </div>}
      </div>
      <div className={css.under}>
        {building ? <>
          <button className="round" aria-label="One floor down" title="One floor down" disabled={floor === 1} onClick={() => step(-1)}><ChevronLeft size={20} /></button>
          <p aria-live="polite">Floor {floor} of {building.floors}</p>
          <button className="round" aria-label="One floor up" title="One floor up" disabled={floor === building.floors} onClick={() => step(1)}><ChevronRight size={20} /></button>
        </> : <p>Choose a building{next === 'history' && ', then the unit for History'}</p>}
      </div>
    </>
  );
}

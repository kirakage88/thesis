// The first-visit guide: five short notes, each beside the part of the page it is about.
import { useEffect, useRef, useState } from 'react';
import css from './guide.module.css';
import { LIMIT } from './data';

const STEPS = [
  { at: 'unit', title: 'One aircon unit', text: 'You see one unit at a time. The crystal and the word beside its name show how it is doing.' },
  { at: 'score', title: 'Its anomaly score', text: `The score says how unusual the unit behaves. Above ${LIMIT.toFixed(2)} it gets an alert.` },
  { at: 'groups', title: 'What changed', text: 'Five groups of sensors watch the unit. The longer the bar, the further that group is from normal.' },
  { at: 'map', title: 'Other units', text: 'Open the map to choose a unit in the two buildings.' },
  { at: 'alerts', title: 'Alerts', text: 'Units above the limit are listed here, with the time it started.' },
];
const GAP = 14, EDGE = 12;
/** The part a step is about. Missing parts are left out of the guide. */
const partOf = (at: string) => document.querySelector<HTMLElement>(`[data-guide="${at}"]`);

export function Guide({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null), light = useRef<HTMLDivElement>(null), note = useRef<HTMLDivElement>(null);
  const main = useRef<HTMLButtonElement>(null);
  const [steps, setSteps] = useState(STEPS);
  const [i, setI] = useState(0);
  const step = steps[i];

  useEffect(() => {
    const el = dialog.current!;
    setSteps(STEPS.filter(s => partOf(s.at)));
    if (!el.open) el.showModal();
    return () => el.close();
  }, []);

  // Cards slide in and the page scrolls, so the light follows its part for as long as the step is shown.
  useEffect(() => {
    if (!step) return onClose();
    main.current?.focus();
    partOf(step.at)?.scrollIntoView({ block: 'center' });
    let frame = 0;
    const follow = () => {
      frame = requestAnimationFrame(follow);
      const part = partOf(step.at)?.getBoundingClientRect(), box = note.current, spot = light.current;
      if (!part || !box || !spot) return;
      const { offsetWidth: w, offsetHeight: h } = box, right = innerWidth - EDGE - w, bottom = innerHeight - EDGE - h;
      const keep = (v: number, max: number) => Math.max(EDGE, Math.min(max, v));
      const middleX = keep(part.left + part.width / 2 - w / 2, right), middleY = keep(part.top + part.height / 2 - h / 2, bottom);
      // Below, above, right or left of the part, whichever has room; otherwise at the bottom of the screen.
      const [x, y] = [
        [middleX, part.bottom + GAP], [middleX, part.top - GAP - h], [part.right + GAP, middleY], [part.left - GAP - w, middleY],
      ].find(([x, y]) => x >= EDGE && x <= right && y >= EDGE && y <= bottom) ?? [middleX, bottom];
      box.style.translate = `${Math.round(x)}px ${Math.round(y)}px`;
      Object.assign(spot.style, { left: `${part.left - 6}px`, top: `${part.top - 6}px`, width: `${part.width + 12}px`, height: `${part.height + 12}px` });
    };
    follow();
    return () => cancelAnimationFrame(frame);
  }, [step]);

  if (!step) return null;
  const last = i === steps.length - 1;
  return (
    <dialog ref={dialog} className={css.guide} aria-labelledby="guide-title" onCancel={e => { e.preventDefault(); onClose(); }}>
      <div ref={light} className={css.light} />
      <div ref={note} className={`card panel ${css.note}`}>
        <div aria-live="polite"><p className="small">{i + 1} of {steps.length}</p><h2 id="guide-title">{step.title}</h2><p>{step.text}</p></div>
        <div className={css.buttons}>
          {!last && <button className="button" onClick={onClose}>Skip</button>}
          {i > 0 && <button className="button well" onClick={() => setI(i - 1)}>Back</button>}
          <button ref={main} className="button main" onClick={() => (last ? onClose() : setI(i + 1))}>{last ? 'Done' : 'Next'}</button>
        </div>
      </div>
    </dialog>
  );
}

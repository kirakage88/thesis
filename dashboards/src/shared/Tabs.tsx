import type { KeyboardEvent, ReactNode } from 'react';
import { flushSync } from 'react-dom';

export interface Tab<Id extends string> { id: Id; label: string; icon?: ReactNode }

interface Props<Id extends string> {
  label: string;
  tabs: readonly Tab<Id>[];
  current: Id;
  onChange: (id: Id) => void;
  className?: string;
}

/** Runs a state change so that named elements glide to their new place. */
function glide(change: () => void) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || calm) change();
  else document.startViewTransition(() => flushSync(change)).ready.catch(() => { /* a newer change took over */ });
}

export function Tabs<Id extends string>({ label, tabs, current, onChange, className = '' }: Props<Id>) {
  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    const i = tabs.findIndex(t => t.id === current);
    const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    const n = (next + tabs.length) % tabs.length;
    (e.currentTarget.children[n] as HTMLElement).focus();
    glide(() => onChange(tabs[n].id));
  };
  return (
    <div className={`tabs ${className}`} role="tablist" aria-label={label} onKeyDown={onKeyDown}>
      {tabs.map(t => (
        <button key={t.id} id={`tab-${t.id}`} className="tab" role="tab" aria-controls="tabpanel" aria-selected={t.id === current}
          tabIndex={t.id === current ? 0 : -1} onClick={() => t.id !== current && glide(() => onChange(t.id))}>
          {t.icon}{t.label}
        </button>
      ))}
    </div>
  );
}

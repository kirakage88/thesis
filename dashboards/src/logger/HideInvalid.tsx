import { useState } from 'react';
import css from './logger.module.css';

const KEY = 'logger.hideInvalid';

/** Whether the lists leave out invalid trials. One choice for Record and Edit, kept in this browser. */
export function useHideInvalid() {
  const [hide, setHide] = useState(() => localStorage.getItem(KEY) === '1');
  return [hide, (next: boolean) => { localStorage.setItem(KEY, next ? '1' : '0'); setHide(next); }] as const;
}

export function HideInvalid({ hide, onChange }: { hide: boolean; onChange: (hide: boolean) => void }) {
  return (
    <label className={css.hide}>
      <input type="checkbox" checked={hide} onChange={e => onChange(e.target.checked)} />Hide invalid
    </label>
  );
}

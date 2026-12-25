import { useSyncExternalStore } from 'react';

export type Choice = 'light' | 'dark' | 'system';
const root = document.documentElement;
const system = matchMedia('(prefers-color-scheme: dark)');

/** Light until something else is chosen. */
const saved = (): Choice => {
  try { const t = localStorage.getItem('theme'); return t === 'dark' || t === 'system' ? t : 'light'; } catch { return 'light'; }
};
export function setTheme(choice: Choice) {
  try { localStorage.setItem('theme', choice); } catch { /* the choice just isn't remembered */ }
  root.dataset.theme = choice !== 'system' ? choice : system.matches ? 'dark' : 'light';
}
system.addEventListener('change', () => { if (saved() === 'system') setTheme('system'); });

function subscribe(tell: () => void) {
  const watch = new MutationObserver(tell);
  watch.observe(root, { attributeFilter: ['data-theme'] });
  return () => watch.disconnect();
}
/** The theme on screen. */
export const useTheme = () => useSyncExternalStore(subscribe, () => root.dataset.theme);
/** What was chosen, which can be to follow the system. */
export const useThemeChoice = () => useSyncExternalStore(subscribe, saved);

import { SunMoon } from 'lucide-react';
import { setTheme, useTheme } from './theme';

export function ThemeButton() {
  const dark = useTheme() === 'dark';
  return <button className="round" style={{ transition: 'none' }} role="switch" aria-checked={dark} aria-label="Dark theme" title="Dark theme" onClick={() => setTheme(dark ? 'light' : 'dark')}><SunMoon size={20} /></button>;
}

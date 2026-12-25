import { SunMoon } from 'lucide-react';
import { setTheme, useTheme } from './theme';

export function ThemeButton() {
  const dark = useTheme() === 'dark';
  return <button className="round" style={{ transition: 'none' }} aria-label="Dark theme" title="Dark theme" onClick={() => setTheme(dark ? 'light' : 'dark')}><SunMoon size={20} /></button>;
}

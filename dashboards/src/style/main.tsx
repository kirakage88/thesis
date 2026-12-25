import { ClipboardList, LayoutDashboard } from 'lucide-react';
import type { CSSProperties } from 'react';
import { Logo } from '../shared/Logo';
import { start } from '../shared/start';
import { type Status, StatusBadge } from '../shared/status';
import { ThemeButton } from '../shared/ThemeButton';
import css from './style.module.css';

const LIGHT = '#F7F9FC', DARK = '#2A303C';
const COLORS = {
  Graphite: [['Deep', '#1E232C', LIGHT], ['Graphite', '#2A303C', LIGHT], ['Slate', '#535E70', LIGHT], ['Mist', '#DCE4EC', DARK], ['Ghost white', '#F7F9FC', DARK]],
  Frost: [['Deep water', '#2C687D', LIGHT], ['Night frost', '#3E6A7A', LIGHT], ['Ice', '#93C7D6', DARK], ['Frost', '#A9CFDB', DARK], ['Soft frost', '#D3E5EB', DARK]],
};
const STATUSES: [Status, string, string][] = [['normal', '#10A08F', '#2DB3A2'], ['watch', '#7A74DE', '#8580E6'], ['alert', '#A81C55', '#D4457C'], ['offline', '#758195', '#8A95A8']];
const HEAD: CSSProperties = { fontFamily: 'var(--head)', fontWeight: 'var(--heading)' as never };
const READING: CSSProperties = { fontWeight: 'var(--reading)' as never };
const SCALE: [string, number, string, CSSProperties][] = [
  ['Display', 7, '57.33', HEAD], ['Page title', 6, '47.78', HEAD], ['Large reading 0123', 5, '39.81', READING], ['Reading 0123', 4, '33.18', READING],
  ['Logger title', 3, '27.65', HEAD], ['Card title', 2, '23.04', HEAD], ['Small card title', 1, '19.2', HEAD], ['Body text and buttons', 0, '16', {}], ['Notes and units', -1, '13.33', {}],
];
const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 0123456789';

function StyleSheet() {
  return (
    <main className={css.page}>
      <header className={css.top}>
        <Logo size={64} /><h1>Style sheet</h1>
        <a className="button main" href="/dashboard/"><LayoutDashboard size={20} />Dashboard</a>
        <a className="button" href="/logger/"><ClipboardList size={20} />Logger</a>
        <ThemeButton />
      </header>
      <section className="card panel">
        <h2>Headings and text</h2>
        <div className={css.pair}>
          <div><p style={{ ...HEAD, fontSize: 'var(--t6)', lineHeight: 1.1 }}>Familjen Grotesk</p><p className="small">Headings, bold 700</p><p style={{ ...HEAD, fontSize: 'var(--t1)' }}>{LETTERS}</p></div>
          <div><p style={{ ...READING, fontSize: 'var(--t6)', lineHeight: 1.1 }}>Atkinson Next</p><p className="small">Text, regular 400. Large readings, light 300</p><p style={{ fontSize: 'var(--t1)' }}>{LETTERS} °C % m/s² Hz</p></div>
        </div>
      </section>
      <section className="card panel">
        <h2>Type scale, Minor Third (× 1.2)</h2>
        <ul className={css.scale}>{SCALE.map(([name, step, px, look]) => <li key={name}><span style={{ ...look, fontSize: `var(--t${step})` }}>{name}</span><span className="small">{px} px</span></li>)}</ul>
      </section>
      {Object.entries(COLORS).map(([name, steps]) => (
        <section key={name} className="card panel">
          <h2>{name}</h2>
          <ul className={css.colors}>{steps.map(([label, bg, fg]) => <li key={label} style={{ background: bg, color: fg }}>{label}<br />{bg}</li>)}</ul>
        </section>
      ))}
      <section className="card panel">
        <h2>Status</h2>
        <div className={css.statuses}>{STATUSES.map(([s, light, dark]) => <div key={s}><StatusBadge status={s} /><p className="small">{light} light<br />{dark} dark</p></div>)}</div>
      </section>
    </main>
  );
}

start(<StyleSheet />);

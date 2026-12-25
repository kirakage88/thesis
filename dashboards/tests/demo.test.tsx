// Demo mode: messages of the demo program -> what the pages show.
import { act } from 'react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { Dashboard } from '../src/dashboard/Dashboard';
import { type Group, GROUPS } from '../src/dashboard/data';
import { createLive } from '../src/dashboard/live';
import { sampleData } from '../src/dashboard/sample';
import { source } from '../src/dashboard/source';
import { Presenter } from '../src/demo/Presenter';
import type { DemoAlert, Hello, Tick } from '../src/shared/demoFeed';
import { button, click, find, goTo, show } from './show';

const START = new Date(2027, 0, 8, 14, 0, 0).getTime() / 1000;
const MODELS = ['Autoencoder', 'Gaussian Mixture', 'One-Class SVM', 'Isolation Forest'];
const ids = sampleData().units.map(u => u.id);
const flat = (n: number, v: number) => Array.from({ length: n }, () => v);
/** Every unit at 0.2; S104-1 gets `score` for each model. */
const tick = (time: number, score = [0.2, 0.2, 0.2, 0.2], alerts: DemoAlert[] = []): Tick => ({
  time, alerts, units: Object.fromEntries(ids.map(id => [id, {
    s: id === 'S104-1' ? score : flat(4, 0.2), w: flat(4, 0.3), d: [0.5, id === 'S104-1' && score[0] > 1 ? 4 : 0.6, 0.5, 0.5, 0.5], r: flat(8, 2), f: flat(14, 2), on: flat(5, 0),
  }])),
});
const hello = (time = START): Hello => ({
  ...tick(time), models: MODELS, usual: Array.from({ length: 14 }, () => [1, 3]),
  before: Object.fromEntries(ids.map(id => [id, { f: Array.from({ length: 19 }, () => flat(14, 2)), s: Array.from({ length: 19 }, () => [0.1, 0.2, 0.3, 0.4]), main: Array.from({ length: 180 }, () => flat(4, 0.2)), raw: Array.from({ length: 180 }, () => flat(4, 0.3)), r: Array.from({ length: 60 }, () => flat(8, 2)) }])),
});
const alert = (start: number, end: number | null = null, model = 0): DemoAlert => ({ id: `S104-1-${model}-${start}`, unit: 'S104-1', model, start, end, high: 2, group: 'thermal' });
const s104 = (data: ReturnType<ReturnType<typeof createLive>['data']>) => data.units.find(u => u.id === 'S104-1')!;

let hide = async () => {};
beforeEach(() => { localStorage.clear(); localStorage.setItem('guide', 'seen'); location.hash = ''; });
afterEach(async () => { await hide(); hide = async () => {}; vi.unstubAllGlobals(); source.set(sampleData()); });

test('the calm year has no open alerts and ends today', () => {
  const today = new Date(2027, 0, 8, 14), { units, notices, days } = sampleData(today, true);
  expect(units.every(u => u.status === 'normal' && u.scores.every(s => s < 1))).toBe(true);
  expect(notices.length > 0 && notices.every(n => n.end)).toBe(true);
  expect(days.at(-1)!.toDateString()).toBe(today.toDateString());
});

test('a rising score becomes an alert, only for its model and unit', () => {
  const live = createLive(hello());
  expect(live.data(0).units.every(u => u.status === 'normal')).toBe(true);
  live.add(tick(START + 1, [1.5, 0.4, 0.4, 0.4], [alert(START + 1)]));
  const first = live.data(0), other = live.data(1);
  expect([first.ranked[0].id, first.ranked[0].status]).toEqual(['S104-1', 'alert']);
  expect(first.notices.filter(n => !n.end).map(n => [n.unit.id, n.group])).toEqual([['S104-1', 'thermal' satisfies Group]]);
  expect(first.notices[0].trace!.at(-1)!.score).toBe(1.5);
  expect(other.units.every(u => u.status === 'normal') && other.notices.every(n => n.end)).toBe(true);
  expect(s104(first).live!.main).toHaveLength(180);
  expect(s104(first).scores).toHaveLength(20);
  expect(s104(first).history.at(-1)!.score).toBe(1.5);
  expect(Object.keys(s104(first).figures)).toEqual(Object.keys(GROUPS));
});

test('the trace of an alert goes on for a while after its end, then stops', () => {
  const live = createLive(hello());
  live.add(tick(START + 1, [1.5, 0, 0, 0], [alert(START + 1)]));
  const before = live.data(0).notices[0].trace!.length;
  for (let s = 2; s <= 60; s++) live.add(tick(START + s, [0.2, 0, 0, 0], [alert(START + 1, START + 2)]));
  const { trace } = live.data(0).notices.find(n => n.trace)!;
  expect(trace!.length - before).toBe(31);
});

test('normal units keep their places while scores change', () => {
  const live = createLive(hello());
  const order = live.data(0).ranked.map(u => u.id);
  live.add(tick(START + 1, [0.9, 0, 0, 0]));
  expect(live.data(0).ranked.map(u => u.id)).toEqual(order);
});

test('the dashboard shows simulated data, a chosen model and a lost connection', async () => {
  const live = createLive(hello());
  source.set(live.data(0));
  hide = await show(<Dashboard />);
  expect(document.body.textContent).toContain('Simulated data');
  expect(document.body.textContent).toContain('Last 3 minutes');
  expect(find<HTMLSelectElement>('select').value).toBe('0');
  live.add(tick(START + 1, [0.2, 1.7, 0.2, 0.2], [alert(START + 1, null, 1)]));
  await act(async () => source.set(live.data(1)));
  expect(find<HTMLSelectElement>('select').value).toBe('1');
  expect(document.body.textContent).toContain('Score 1.70, above the limit');
  await goTo('alerts');
  expect(document.body.textContent).toContain('Time above the limit');
  await act(async () => source.set(live.data(1, false)));
  expect(document.body.textContent).toContain('Reconnecting');
});

test('checked alerts are still checked after a reload', async () => {
  hide = await show(<Dashboard />);
  await goTo('alerts');
  const open = () => button('Open ').textContent;
  expect(open()).toBe('Open 7');
  await click(button('Mark as checked'));
  await hide();
  hide = await show(<Dashboard />);
  expect(open()).toBe('Open 6');
});

test('the guide opens once in demo mode and can be opened from Setup', async () => {
  localStorage.clear();
  source.set(createLive(hello()).data(0));
  hide = await show(<Dashboard />);
  expect(find('dialog h2').textContent).toBe('One aircon unit');
  await click(button('Next'));
  expect(find('dialog h2').textContent).toBe('Its anomaly score');
  await click(button('Skip'));
  expect(find('dialog')).toBeNull();
  await hide();
  hide = await show(<Dashboard />);
  expect(find('dialog')).toBeNull();
  await goTo('setup');
  await click(button('Show the guide'));
  expect(find('dialog')).not.toBeNull();
});

test('without the demo there is no guide by itself and no model choice', async () => {
  localStorage.clear();
  hide = await show(<Dashboard />);
  expect(find('dialog')).toBeNull();
  expect(find('select')).toBeNull();
  expect(document.body.textContent).toContain('Sample data');
});

test('the controls send what was pressed, by click and by key', async () => {
  const sent: [string, unknown][] = [], listeners: Record<string, (e: { data: string }) => void> = {};
  vi.stubGlobal('EventSource', class { readyState = 1; close() {} addEventListener(name: string, f: (e: { data: string }) => void) { listeners[name] = f; } });
  vi.stubGlobal('fetch', async (url: string, { body }: { body: string }) => { sent.push([url, JSON.parse(body)]); return { ok: true }; });
  hide = await show(<Presenter />);
  await act(async () => listeners.hello({ data: JSON.stringify(hello()) }));
  await click(button('E204-3'));
  await click(button('Thermal'));
  await act(async () => { dispatchEvent(new KeyboardEvent('keydown', { key: '5' })); });
  await click(button('Reset all'));
  expect(sent).toEqual([
    ['/api/demo/disturb', { unit: 'E204-3', group: 'thermal', on: true }], ['/api/demo/disturb', { unit: 'E204-3', group: 'airflow', on: true }], ['/api/demo/reset', {}],
  ]);
});

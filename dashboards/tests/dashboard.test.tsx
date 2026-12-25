import { act } from 'react';
import uPlot from 'uplot';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { Dashboard } from '../src/dashboard/Dashboard';
import { arrange, type Data, type Unit } from '../src/dashboard/data';
import { sampleData } from '../src/dashboard/sample';
import { source } from '../src/dashboard/source';
import { calendarOf } from '../src/dashboard/Year';
import { Guard } from '../src/shared/Guard';
import { button, click, find, goTo, show, type } from './show';

let leave: () => Promise<void>;
const give = (data: Data) => act(async () => source.set(data));
const PAGES = ['overview', 'map', 'map/sbm/1', 'units', 'alerts', 'history', 'setup'];
/** The sample with every unit changed, as new objects, the way live data arrives. */
const changed = (by: (u: Unit) => Partial<Unit>) => { const { units, days } = sampleData(); return arrange(units.map(u => ({ ...u, ...by(u) })), [], days); };

beforeEach(async () => { location.hash = 'overview'; source.set(sampleData()); vi.mocked(uPlot).mockClear(); leave = await show(<Dashboard />); });
afterEach(() => leave());

test('every page works when every unit is normal', async () => {
  await give(changed(() => ({ status: 'normal' })));
  expect(button('Alert').disabled).toBe(true);
  await click(button('Alert'));
  expect(find('main').textContent).toContain('Unit health');
  expect(document.body.textContent).toContain('Every unit is normal.');
  for (const page of PAGES) { await goTo(page); expect(find('main h1')).toBeTruthy(); }
});

test.each([0, 1, 5])('every page works when units have %i trials', async n => {
  await give(changed(u => ({ history: n ? u.history.slice(-n) : [], scores: n ? u.scores.slice(-n) : [] })));
  for (const page of PAGES) { await goTo(page); expect(find('main h1')).toBeTruthy(); }
});

test('no units at all', async () => {
  await give(arrange([], [], []));
  expect(document.body.textContent).toContain('No units yet');
});

test('new data shows at once and keeps the chosen unit', async () => {
  await click([...document.querySelectorAll<HTMLElement>('aside ol button')].find(b => b.textContent!.includes('S106-1'))!);
  await give(changed(() => ({ status: 'normal', scores: [0.33] })));
  expect(find('main').textContent).toContain('S106-1');
  expect(find('main').textContent).toContain('0.33');
});

test('new values go into the chart that is already there', async () => {
  const before = vi.mocked(uPlot).mock.instances.length;
  expect(before).toBeGreaterThan(0);
  await give(changed(u => ({ scores: u.scores.map(s => s / 2) })));
  expect(vi.mocked(uPlot).mock.instances.length).toBe(before);
  const chart = vi.mocked(uPlot).mock.results.at(-1)!.value as uPlot;
  expect(chart.setData).toHaveBeenCalledTimes(1);
});

test('the open tab always has the alert that is shown', async () => {
  await goTo('alerts');
  const picked = () => find('main ol [aria-pressed=true]')?.textContent;
  const tab = () => find('[role=tab][aria-selected=true]').textContent;
  const shown = () => find('main h2').textContent!;
  await click(button('Normal'));
  expect(tab()).toMatch(/^Closed/);
  expect(picked()).toContain(shown());

  await click([...document.querySelectorAll<HTMLElement>('[role=tab]')][0]);
  const first = shown(), open = Number(tab()!.match(/\d+/)![0]);
  await click(button('Mark as checked'));
  expect(tab()).toBe(`Open ${open - 1}`);
  expect(shown()).not.toBe(first);
  expect(picked()).toContain(shown());

  for (let i = open - 1; i > 0; i--) await click(button('Mark as checked'));
  expect(tab()).toMatch(/^Closed/);
  expect(picked()).toContain(shown());
  await click([...document.querySelectorAll<HTMLElement>('[role=tab]')][0]);
  expect(find('main').textContent).toContain('No open alerts.');
  expect(find('main h2')).toBeNull();
});

test('on the map, typing and browser keys do not move the map', async () => {
  await goTo('map/engg/2');
  const press = (on: EventTarget, key: string, more = {}) => act(async () => { on.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...more })); });
  await press(document.body, 'ArrowLeft', { altKey: true });
  expect(location.hash).toBe('#map/engg/2');
  const field = find<HTMLInputElement>('#find');
  await type(field, 'e2');
  await press(field, 'Escape');
  expect(field.value).toBe('');
  expect(location.hash).toBe('#map/engg/2');
  await press(document.body, 'Escape');
  expect(location.hash).toBe('#map');
});

test('new data does not send the map back to the floor of a search', async () => {
  await goTo('map');
  await type(find<HTMLInputElement>('#find'), 'E204');
  expect(location.hash).toBe('#map/engg/2');
  await goTo('map/engg/1');
  await give(changed(() => ({ status: 'normal' })));
  expect(location.hash).toBe('#map/engg/1');
});

test('the keyboard goes on from the title when the clicked button is gone', async () => {
  await goTo('units');
  const open = button('Open S107-1');
  open.focus();
  await click(open);
  await goTo('overview');
  expect(document.activeElement).toBe(find('main h1'));
});

test('charts are described in words', () => {
  expect(find('main [role=img]').getAttribute('aria-label')).toMatch(/^Anomaly score\. Highest \d\.\d\d, latest \d\.\d\d\. Limit 1\.00\.$/);
});

test('a calendar over two years, starting in the middle of a month', () => {
  const days = Array.from({ length: 365 }, (_, i) => new Date(2026, 0, 9 + i)), calendar = calendarOf(days);
  expect(calendar.shown.length).toBe(13);
  expect(calendar.spans.reduce((a, b) => a + b)).toBe(calendar.weeks);
  expect(calendar.monthOf(new Date(2027, 0, 5))).toBe(calendar.latest);
});

test('an error shows a message instead of a blank page', async () => {
  const quiet = vi.spyOn(console, 'error').mockImplementation(() => {});
  const Broken = () => { throw new Error('test'); };
  const away = await show(<Guard><Broken /></Guard>);
  expect(document.body.textContent).toContain('Something went wrong');
  await away();
  quiet.mockRestore();
});

import { act } from 'react';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import type { Setup } from '../src/logger/api';
import { createPreviewApi } from '../src/logger/previewApi';
import { SetupDialog } from '../src/logger/SetupDialog';
import { find, show, type } from './show';

const current: Setup = {
  unit_id: 'AC-07', unit_type: 'healthy', visit_id: '3', phase: 'normal', fault_type: 'none',
  location: 'SBM', setpoint_meta: '20', room_air_speed: '', room_air_speed_method: '',
};
const field = (label: string) => [...document.querySelectorAll('label')].find(l => l.textContent!.startsWith(label))!.querySelector('input')!;
const wait = (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms); });

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

test('a state message from the logger program keeps what was typed', async () => {
  const api = createPreviewApi();
  let again = () => {};
  const { useState } = await import('react');
  const Page = () => { const [now, set] = useState(current); again = () => set({ ...current }); return <SetupDialog api={api} current={now} onClose={() => {}} />; };
  const leave = await show(<Page />);
  await wait(400);
  expect(field('Visit').value).toBe('3');
  await type(field('Set point'), '18');
  await act(async () => again());
  await wait(400);
  expect(field('Set point').value).toBe('18');
  await leave();
});

test('another unit never keeps the visit of the last one', async () => {
  const leave = await show(<SetupDialog api={createPreviewApi()} current={current} onClose={() => {}} />);
  await wait(400);
  await type(field('Unit ID'), 'S104-1');
  expect(field('Visit').closest('[inert]')).toBeTruthy();
  expect(find<HTMLButtonElement>('form > .button.main').disabled).toBe(true);
  await wait(400);
  expect(field('Visit').value).toBe('2');
  expect(field('Visit').closest('[inert]')).toBeNull();
  await leave();
});

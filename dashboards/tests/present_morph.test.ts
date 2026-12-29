// A redraw must keep the slider and the buttons that are already there.
import { describe, expect, it } from 'vitest';
import { redraw } from '../src/present/morph';

const html = (line: number, label: string) => `<div><button data-model="0">IF</button></div><div><label>Line <input type="range" min="0" max="10" value="${line}"></label></div><svg><circle r="${line}"></circle></svg><p>${label}</p>`;

describe('redraw', () => {
  it('keeps the same slider and button while their surroundings change', () => {
    const host = document.createElement('div');
    redraw(host, html(2, 'two'));
    const slider = host.querySelector('input')!, button = host.querySelector('button')!;
    redraw(host, html(7, 'seven'));
    expect(host.querySelector('input')).toBe(slider);
    expect(host.querySelector('button')).toBe(button);
    expect(slider.value).toBe('7');
    expect(host.querySelector('p')!.textContent).toBe('seven');
    expect(host.querySelector('circle')!.getAttribute('r')).toBe('7');
  });
  it('sets a used field back to the drawn value, and replaces a part whose shape changed', () => {
    const host = document.createElement('div');
    redraw(host, html(2, 'two'));
    host.querySelector('input')!.value = '9';
    redraw(host, html(2, 'two'));
    expect(host.querySelector('input')!.value).toBe('2');
    redraw(host, '<p>only this</p>');
    expect(host.innerHTML).toBe('<p>only this</p>');
  });
});

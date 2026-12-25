import { act, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';

/** Puts something on an empty page and returns how to take it away. */
export async function show(what: ReactNode) {
  document.body.innerHTML = '<div id="root"></div>';
  const root = createRoot(document.getElementById('root')!);
  await act(async () => root.render(what));
  return () => act(async () => root.unmount());
}
export const find = <T extends HTMLElement = HTMLElement>(css: string) => document.querySelector<T>(css)!;
export const button = (text: string) => [...document.querySelectorAll('button')].find(b => (b.getAttribute('aria-label') ?? b.textContent)!.includes(text))!;
export const click = (what: HTMLElement) => act(async () => what.click());
export const goTo = (hash: string) => act(async () => { location.hash = hash; dispatchEvent(new HashChangeEvent('hashchange')); });
export function type(field: HTMLInputElement, text: string) {
  return act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(field, text);
    field.dispatchEvent(new Event('input', { bubbles: true }));
  });
}
